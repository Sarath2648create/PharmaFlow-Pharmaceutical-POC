# PharmaFlow – Pharmacovigilance POC

A demonstration-only case management application built with FastAPI, PostgreSQL, SQLAlchemy and HTML/CSS/JavaScript.

## Prerequisites
- Python 3.10+
- Docker Desktop with Docker Compose
- A web browser

## 1. Configure
Copy `.env.example` to `.env`.

Windows PowerShell:
```powershell
Copy-Item .env.example .env
```

macOS/Linux:
```bash
cp .env.example .env
```

## 2. Start PostgreSQL
```bash
docker compose up -d db
docker compose ps
```
Wait until the database health status is `healthy`.

## 3. Create and activate a virtual environment
Windows:
```powershell
py -m venv venv
venv\Scripts\activate
```

macOS/Linux:
```bash
python3 -m venv venv
source venv/bin/activate
```

## 4. Install dependencies and run
```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Open:
- UI: http://127.0.0.1:8000
- Swagger API docs: http://127.0.0.1:8000/docs
- Health check: http://127.0.0.1:8000/health

## 5. Try it
Use the dashboard's **New Case** button, or Swagger's `POST /api/pv/cases` endpoint.

Example request:
```json
{
  "reporter_name": "Demo Reporter",
  "reporter_email": "demo@example.com",
  "patient_reference": "DEMO-PAT-001",
  "drug_name": "Example Medicine",
  "reaction": "Skin rash",
  "event_date": "2026-12-10",
  "description": "Fictional demonstration report",
  "source": "Web Form"
}
```

## API endpoints
- `POST /api/pv/cases` – create a case
- `GET /api/pv/cases` – list cases (optional `status` and `search`)
- `GET /api/pv/cases/{case_id}` – get one case
- `PUT /api/pv/cases/{case_id}` – update case information/status
- `GET /api/pv/dashboard` – dashboard counts
- `GET /api/pv/cases/{case_id}/audit` – audit events
- `GET /health` – health check

Allowed workflow statuses: `NEW`, `UNDER_REVIEW`, `AWAITING_INFORMATION`, `CLOSED`.

## Stop services
```bash
# Stop PostgreSQL but retain its data
docker compose down

# Stop PostgreSQL and delete its local demo data
docker compose down -v
```

## Important safety and compliance boundary
This is a learning POC only. Use fictional data. It does not determine medical causality, seriousness, expectedness, reportability, regulatory timelines or clinical action. Qualified pharmacovigilance professionals must make those decisions. Do not connect real patient information or production systems. A production system would require security/privacy assessment, validated requirements and testing, access controls, controlled audit trails, backup/recovery, retention, SOPs and applicable regulatory review.
