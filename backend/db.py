import os, re
from datetime import datetime, timezone
from urllib.parse import urlparse
from dotenv import load_dotenv
from sqlalchemy import String, create_engine, select
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker

load_dotenv(); load_dotenv("../.env")
engine = create_engine(os.getenv("DATABASE_URL") or "sqlite:///demo.db")
Session = sessionmaker(engine, expire_on_commit=False)

class Base(DeclarativeBase): pass

def col(): return mapped_column(String(500), default="")

class Contractor(Base):
    __tablename__ = "contractors"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = col()
    company: Mapped[str] = col()
    category: Mapped[str] = mapped_column(String(10), index=True)  # truck | rail
    phone: Mapped[str] = col()
    email: Mapped[str] = col()
    city: Mapped[str] = col()
    state: Mapped[str] = col()
    vehicle_type: Mapped[str] = col()
    service_type: Mapped[str] = col()
    website: Mapped[str] = col()
    source_url: Mapped[str] = col()
    status: Mapped[str] = mapped_column(String(10), default="Pending")
    is_sample: Mapped[bool] = mapped_column(default=False)
    created_at: Mapped[datetime] = mapped_column(default=lambda: datetime.now(timezone.utc))

    def dict(self): return {c.name: getattr(self, c.name) for c in self.__table__.columns}

def keys(r: dict):
    """Normalised phone, company and website domain. Blank values never match."""
    phone = re.sub(r"\D", "", r.get("phone") or "")[-10:]
    company = re.sub(r"[^a-z0-9]|pvt|private|ltd|limited", "", (r.get("company") or "").lower())
    url = (r.get("website") or "").lower()
    site = urlparse(url if "//" in url else "//" + url).netloc.removeprefix("www.")
    return phone, company, site

def find_duplicate(db, data, ignore_id=None):
    new = keys(data)
    for row in db.scalars(select(Contractor)):
        if row.id != ignore_id and any(a and a == b for a, b in zip(new, keys(row.dict()))):
            return row
