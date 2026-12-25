# NE Freight Desk (prototype)
Contractor data collection for India's Northeast. Next.js -> FastAPI -> PostgreSQL.

## Run
1. `cp .env.example .env && docker compose up -d` (without a .env, a local SQLite file is used)
2. `cd backend && python -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt && uvicorn main:app --reload`
3. `cd frontend && npm install && npm run dev`, then open http://localhost:3000

On Windows activate with `.venv\Scripts\activate`. For JavaScript-only sites: `playwright install chromium`, set `USE_PLAYWRIGHT=1`.
API docs: http://localhost:8000/docs

## Demo mode
14 fictional `[SAMPLE]` records load when `DEMO_MODE=true`. They have no phone numbers and cannot be marked Verified.

## Schema
Table `contractors`: id, name, company, category, phone, email, city, state, vehicle_type, service_type,
website, source_url, status, is_sample, created_at (see `backend/db.py`).

## Collection
Paste public page URLs, or set `BRAVE_API_KEY` for keyword search. robots.txt is obeyed, requests are
rate limited and CAPTCHA pages are skipped. Check each site's terms yourself before collecting.
Add a source in `SOURCES` in `backend/scraper.py`.

## Limits
One record per page (multi-listing directories need their own parser). Duplicates match on any of phone,
company or website, so branches sharing a site are skipped. No login or migrations: run locally only.
