# Local Development & Testing Setup Guide — TokenPilot

**Document ID:** TDS-TP-005  
**Phase:** Phase 3 — Technical Design & Repository Preparation  
**Authoritative BRD:** [BUSINESS_REQUIREMENTS.md](file:///c:/Projects/AntiGravity/tokenpilot/docs/BUSINESS_REQUIREMENTS.md) (Version 1.2 — *Draft — Pending Stakeholder Sign-Off*)  
**Frozen Architecture Baseline:** `docs/architecture/` (*Approved, Frozen Implementation Baseline*)  
**Date:** 2026-12-28  
**Status:** Ready for Implementation Gate Review

---

## 1. Purpose & Phase Notice

This guide documents the local workstation setup, database startup, environment configuration, testing commands, and `NFR-001` benchmark workflow for TokenPilot Phase 1 PoC development. For the full test pyramid, financial/provenance invariant matrices, and Milestone M1 exit criteria, see [TEST_STRATEGY.md](file:///c:/Projects/AntiGravity/tokenpilot/docs/design/TEST_STRATEGY.md).

> **Phase 3 Preparation Note:** Repository configuration templates (`.env.example`, `docker-compose.yml`, `.gitignore`, `README.md`) are prepared now. Commands referencing `backend/` and `frontend/` code, Alembic migrations, and test suites become executable once Phase 4 application development is explicitly approved and implemented.

---

## 2. Workstation Prerequisites

| Requirement | Minimum Version | Purpose |
| :--- | :--- | :--- |
| **Python** | 3.12+ | Backend FastAPI modular monolith (`ADR-001`) |
| **Node.js & npm** | Node 20 LTS / npm 10+ | React 18 + TypeScript + Vite SPA (`ADR-002`) |
| **Docker Desktop** *(or native PostgreSQL 16)* | Docker Compose v2 / PostgreSQL 16 | Exact `NUMERIC(18, 8)` financial DB (`ADR-003`) |
| **Git** | 2.40+ | Version control |
| **Recommended Benchmark Hardware (`NFR-001`, `ASM-08`)** | ≥ 4 CPU cores, ≥ 16 GB RAM, local SSD | Standardized local workstation profile for p95 PoC targets |

---

## 3. Initial Repository & Environment Setup

### 3.1 Create Local `.env` From Template
Copy `.env.example` to `.env` (never commit `.env` to Git):

```powershell
Copy-Item .env.example .env
```

Verify safe PoC defaults in `.env`:
- `APP_ENV=local_demo`
- `DATABASE_URL=postgresql+psycopg://tokenpilot:tokenpilot@localhost:5432/tokenpilot`
- `CORS_ORIGINS=http://localhost:5173`
- `LOG_LEVEL=INFO`
- `ALLOW_RAW_USAGE_PAYLOADS=false` *(enforces metadata-only capture default per `DEC-08`)*
- `ENABLE_TIER2_GUARDRAILS=false` *(kept `false` during Tier 1; set `true` for Tier 2 `DEMO-05`)*
- `ENABLE_LIVE_PROVIDER=false` *(disabled by default; Demo Mode requires zero paid API keys)*
- `LIVE_PROVIDER_API_KEY=` *(leave blank)*

### 3.2 Start Local PostgreSQL 16 Container
```powershell
docker compose up -d db
docker compose ps
```

Verify database health:
```powershell
docker compose exec db pg_isready -U tokenpilot -d tokenpilot
```

To reset local data cleanly during development:
```powershell
docker compose down -v
docker compose up -d db
```

---

## 4. Planned Phase 4 Run Commands *(Active After Implementation Approval)*

### 4.1 Backend Setup & Startup (`backend/`)
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
alembic upgrade head
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```
- OpenAPI 3.1 Docs: `http://127.0.0.1:8000/docs`
- Health Check: `http://127.0.0.1:8000/health`
- Capabilities & Safe-Defaults Check: `http://127.0.0.1:8000/api/v1/meta/capabilities`

### 4.2 Frontend Setup & Startup (`frontend/`)
```powershell
cd frontend
npm ci
npm run dev
```
- Local SPA URL: `http://localhost:5173` (proxies `/api/v1` → `http://127.0.0.1:8000`)

### 4.3 Idempotent Seed Data Load
Once the backend is running, seed reference pricing, optimization policies, synthetic evaluation fixtures, and the repeatable 25k–30k `HISTORICAL_DEMO_DATASET`:
```powershell
Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:8000/api/v1/demo/seed"
```

---

## 5. Planned Testing & Quality Gate Commands

### 5.1 Backend Static Quality & Automated Tests
```powershell
cd backend
.\.venv\Scripts\Activate.ps1
ruff check app tests
mypy app
pytest tests/unit -v
pytest tests/integration -v
```

Key mandatory invariant suites verified automatically in CI/local runs:
- **`test_tkpi02_zero_leakage.py`:** Confirms 0 cross-provenance violations across dashboard, breakdown, drill-down, recommendations, evaluations (including parent-joined child tables), budgets, and exports.
- **`test_tkpi03_decimal_and_edge_cases.py`:** Confirms `0.00000000` USD variance across 8-decimal `ROUND_HALF_UP` fixtures plus `PARTIAL_ESTIMATED`, `UNPRICED`, `UNKNOWN_USAGE`, and `ZERO_BLOCKED` `CHECK` invariants.
- **`test_pricing_immutability_and_future_dates.py`:** Confirms strict INSERT-only pricing, `effective_from <= T` selection, and isolation of future-dated pricing versions.
- **`test_confidence_matrix_and_tkpi06.py`:** Confirms 3-factor min-band confidence ($N, C, D$) and automatic `LOW` cap with *Incomplete Data Warning* when $D < 90\%$.
- **`test_4tier_provenance_and_disclosures.py`:** Confirms orthogonal `telemetry_source` + `execution_source` + `human_review_tier`, mutually exclusive simulated/live approval rates, and zero mixing of historical/live `usage_records`.
- **`test_circuit_breaker_429_batch_fallback.py` *(Tier 2)*:** Confirms `"guardrail": null` when disabled, HTTP `429` + persisted `ZERO_BLOCKED` `request_id`, sequential batch mid-batch cap trip (`200 OK`), and `FALLBACK_ROUTED` fallback-model attribution/pricing.

### 5.2 Frontend Type-Check, Unit & E2E Smoke Tests
```powershell
cd frontend
npm run typecheck
npm run lint
npm run test:unit
npx playwright test
```

### 5.3 `NFR-001` / `TKPI-04` Local Performance Benchmark Protocol
Run on a quiet local workstation (no concurrent heavy workloads) against the seeded 25,000–50,000 record PostgreSQL fixture:
```powershell
cd backend
.\.venv\Scripts\Activate.ps1
python tests/benchmarks/run_nfr001_benchmark.py
```
The harness records workstation CPU/RAM/OS metadata and reports nearest-rank p95 (`sorted[ceil(0.95 * N) - 1]`) for:
1. **Capture & Costing Overhead:** 100 discarded warm-up runs + 1,000 sequential simulated requests (PoC target: `< 25 ms p95`).
2. **Dashboard Aggregation Queries:** 10 discarded warm-up runs + **100 timed query executions** (20 repetitions × 5 distinct query patterns in randomized order) over 25k–50k rows (PoC target: `< 2.0 s p95`).

---

## 6. Security & Privacy Hygiene Checklist
- Never commit `.env`, API keys, or real enterprise prompt transcripts.
- Never place real customer, employee, or financial PII inside synthetic evaluation fixtures (`evaluation_prompt_fixtures.is_synthetic_only = TRUE`).
- Confirm `GET /api/v1/meta/capabilities` returns `"allow_raw_usage_payloads": false` and `"live_provider_enabled": false` during all standard Demo Mode runs.
- Keep `docs/BUSINESS_REQUIREMENTS.md` v1.2 and `docs/architecture/*` untouched during implementation unless an explicit change request is approved.
