import csv, io, os
from typing import Literal
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from openpyxl import Workbook
from pydantic import BaseModel, Field
from sqlalchemy import delete, select
import scraper
from db import Base, Contractor, Session, engine, find_duplicate
from samples import sample_records

Base.metadata.create_all(engine)
app = FastAPI(title="Contractor Data API")
app.add_middleware(CORSMiddleware, allow_origins=[os.getenv("FRONTEND_ORIGIN", "http://localhost:3000")],
                   allow_methods=["*"], allow_headers=["*"])

class Edit(BaseModel):
    name: str = ""; company: str = ""; category: Literal["truck", "rail"] = "truck"
    phone: str = ""; email: str = ""; city: str = ""; state: str = ""
    vehicle_type: str = ""; service_type: str = ""; website: str = ""; source_url: str = ""
    status: Literal["Pending", "Verified", "Invalid"] = "Pending"

class Collect(BaseModel):
    keyword: str = ""; location: str = "Guwahati, Assam"
    category: Literal["truck", "rail"] = "truck"
    source: str = "urls"
    urls: list[str] = Field(default=[], max_length=10)

def seed():
    with Session() as db:
        added = 0
        for r in sample_records():
            if not find_duplicate(db, r):
                db.add(Contractor(**r)); db.flush(); added += 1
        db.commit()
    return {"added": added}

if os.getenv("DEMO_MODE", "true").lower() == "true": seed()

def rows(category=""):
    with Session() as db:
        q = select(Contractor).order_by(Contractor.created_at.desc(), Contractor.id.desc())
        if category: q = q.where(Contractor.category == category)
        return [r.dict() for r in db.scalars(q)]

@app.get("/api/contractors")
def list_contractors(): return rows()

@app.post("/api/demo")
def load_demo(): return seed()

@app.delete("/api/demo")
def clear_demo():
    with Session() as db:
        db.execute(delete(Contractor).where(Contractor.is_sample)); db.commit()
    return {"ok": True}

@app.put("/api/contractors/{cid}")
def update(cid: int, body: Edit):
    with Session() as db:
        row = db.get(Contractor, cid)
        if not row: raise HTTPException(404, "Contractor not found")
        if row.is_sample and body.status == "Verified":
            raise HTTPException(400, "Sample records cannot be marked Verified")
        dup = find_duplicate(db, body.model_dump(), cid)
        if dup: raise HTTPException(409, f"Duplicate of #{dup.id} {dup.company}")
        for k, v in body.model_dump().items(): setattr(row, k, v)
        db.commit()
        return row.dict()

@app.delete("/api/contractors/{cid}")
def remove(cid: int):
    with Session() as db:
        row = db.get(Contractor, cid)
        if not row: raise HTTPException(404, "Contractor not found")
        db.delete(row); db.commit()
    return {"ok": True}

@app.post("/api/collect")
def collect(body: Collect):
    if body.source not in scraper.SOURCES: raise HTTPException(400, "Unknown source")
    try: urls = scraper.SOURCES[body.source](body.keyword, body.location, body.urls)[:10]
    except Exception as e: raise HTTPException(400, str(e))
    if not urls: raise HTTPException(400, "No URLs to collect from")
    log = []
    for url in urls:
        try:
            final, html = scraper.fetch(url.strip())
            data = scraper.extract(final, html, body.category, body.location)
            with Session() as db:
                dup = find_duplicate(db, data)
                if dup: log.append({"url": url, "result": f"Skipped: duplicate of #{dup.id}"})
                elif not (data["phone"] or data["email"]): log.append({"url": url, "result": "Skipped: no public contact found"})
                else:
                    db.add(Contractor(**data)); db.commit()
                    log.append({"url": url, "result": "Added as Pending"})
        except Exception as e:
            log.append({"url": url, "result": f"Failed: {e}"})
    return log

def safe(v):
    s = str(v)
    return "'" + s if s.startswith(("=", "@", "\t")) or (s[:1] in "+-" and not s[1:].replace(" ", "").replace("-", "").isdigit()) else s

@app.get("/api/export/{fmt}")
def export(fmt: Literal["csv", "xlsx"], category: Literal["", "truck", "rail"] = ""):
    data = rows(category)
    head = [c.name for c in Contractor.__table__.columns]
    table = [head] + [[safe(r[h]) for h in head] for r in data]
    if fmt == "csv":
        out = io.StringIO(); csv.writer(out).writerows(table)
        content, mime = out.getvalue().encode("utf-8-sig"), "text/csv"
    else:
        wb = Workbook()
        for line in table: wb.active.append(line)
        out = io.BytesIO(); wb.save(out)
        content, mime = out.getvalue(), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    return Response(content, media_type=mime, headers={"Content-Disposition": f'attachment; filename="{category or "all"}-contractors.{fmt}"'})
