# VIGIL – AI Voice Agent Safety & Invariant Verification Platform

**Yubi Engineering Campus Challenge — Problem Statement 4**

VIGIL is a full-stack compliance auditing, invariant verification, and safety-gate remediation platform built for autonomous AI voice agents operating at a target scale of **100,000+ calls per day**.

---

## Architecture Overview

- **Backend (`backend/`)**: Python, FastAPI, Pydantic v2, SQLAlchemy 2.0 (SQLite local WAL / PostgreSQL-compatible), modular policy rules (`INV-TIME-001`, `INV-SEM-001`, `INV-LTL-002`, `INV-PCI-003`, `INV-CONSENT-004`, plus custom dynamic rules), proportional Safety Gate (`ALLOW`, `FLAG`, `REWRITE`, `ESCALATE`, `TERMINATE_CALL`), Remediation Service, SHA-256 hash-chained Audit Ledger, and live synthetic Benchmark Engine.
- **Frontend (`frontend/`)**: React 18, TypeScript, Vite, Tailwind CSS, Recharts, Lucide React — dark enterprise compliance dashboard wired 100% to live FastAPI endpoints.
- **Datasets & Reports (`datasets/`, `reports/`)**: Seeded labelled synthetic conversations (`sample_calls.json`, `ground_truth.json`) and measured benchmark JSON (`benchmark_results.json`).

---

## Quick Start (One-Command Docker Execution)

```bash
docker compose up --build
```

- **Dashboard UI**: http://localhost:5173
- **FastAPI Swagger Docs**: http://localhost:8000/docs

*(Single-container option: `docker build -t vigil-voice . && docker run -p 8000:8000 vigil-voice`)*

---

## Local Development Setup (Non-Docker)

### 1. Backend
```bash
pip install -r requirements.txt
cp .env.example .env
python -m backend.scripts.seed_dataset
uvicorn backend.app.main:app --reload --host 127.0.0.1 --port 8000
```

### 2. Frontend (separate terminal)
```bash
cd frontend
npm install
npm run dev
```
Open **http://localhost:5173** (or **http://127.0.0.1:8000** after `npm run build`, as FastAPI serves `frontend/dist` automatically when built).

### 3. Run Automated Tests
```bash
pytest backend/tests -v
```
