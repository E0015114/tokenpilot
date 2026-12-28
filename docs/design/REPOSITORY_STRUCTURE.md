# Repository Structure & Engineering Standards — TokenPilot

**Document ID:** TDS-TP-002  
**Phase:** Phase 3 — Technical Design & Repository Preparation  
**Authoritative BRD:** [BUSINESS_REQUIREMENTS.md](file:///c:/Projects/AntiGravity/tokenpilot/docs/BUSINESS_REQUIREMENTS.md) (Version 1.2 — *Draft — Pending Stakeholder Sign-Off*)  
**Frozen Architecture Baseline:** `docs/architecture/` (*Approved, Frozen Implementation Baseline*)  
**Date:** 2026-12-28  
**Status:** Ready for Implementation Gate Review

---

## 1. Repository Layout Blueprint

The repository uses a clean, single-repo Modular Monolith + SPA layout (`NFR-011`) keeping documentation, backend, frontend, and local tooling cleanly separated.

> **Phase 3 Boundary Note:** During Phase 3 repository preparation, only root configuration templates (`README.md`, `.gitignore`, `.env.example`, `docker-compose.yml`), `docs/design/` documents, and empty top-level directory placeholders (`backend/.gitkeep`, `frontend/.gitkeep`, `scripts/.gitkeep`) are created. Application modules, Alembic migrations, package manifests, and tests listed below are **target Phase 4 paths** created only after implementation approval.

```text
tokenpilot/
├── .env.example                          # [Phase 3] Safe default env template (zero secrets)
├── .gitignore                            # [Phase 3] Python, Node/Vite, DB, IDE, test ignores
├── docker-compose.yml                    # [Phase 3] Local PostgreSQL 16 service only (ADR-003)
├── README.md                             # [Phase 3] Project overview, doc index & setup guide
├── docs/
│   ├── BUSINESS_REQUIREMENTS.md          # [Frozen] BRD v1.2 (Pending Stakeholder Sign-Off)
│   ├── architecture/                     # [Frozen] Approved 6-doc Architecture Baseline
│   │   ├── ARCHITECTURE_OVERVIEW.md
│   │   ├── COMPONENT_DESIGN.md
│   │   ├── DATA_ARCHITECTURE.md
│   │   ├── API_DESIGN.md
│   │   ├── TECHNOLOGY_DECISIONS.md
│   │   └── IMPLEMENTATION_PLAN.md
│   └── design/                           # [Phase 3] Technical Design & Delivery Prep
│       ├── TECHNICAL_DESIGN_SPEC.md
│       ├── DATABASE_DESIGN.md
│       ├── API_IMPLEMENTATION_SPEC.md
│       ├── TEST_STRATEGY.md
│       ├── REPOSITORY_STRUCTURE.md
│       ├── TRACEABILITY_MATRIX.md
│       ├── IMPLEMENTATION_BACKLOG.md
│       └── LOCAL_DEV_AND_TESTING_GUIDE.md
├── backend/                              # [Phase 4 Target] Python 3.12 + FastAPI Modular Monolith
│   ├── pyproject.toml
│   ├── alembic.ini
│   ├── alembic/
│   │   └── versions/                     # Ordered Tier 1 (001) & Tier 2 (002) migrations
│   ├── app/
│   │   ├── main.py                       # FastAPI factory, CORS, request_id & RFC 7807 middleware
│   │   ├── core/
│   │   │   ├── config.py                 # Typed Settings (safe defaults; env-only secrets)
│   │   │   ├── logging.py                # structlog JSON setup (zero raw payload logging)
│   │   │   ├── provenance.py             # Module 2: ProvenanceGuard & TelemetrySource enum
│   │   │   └── decimal_utils.py          # Exact 8-decimal ROUND_HALF_UP helpers
│   │   ├── db/
│   │   │   ├── session.py                # SQLAlchemy 2.0 engine & request-scoped session
│   │   │   └── models.py                 # Declarative ORM models + CHECK constraints/indexes
│   │   ├── schemas/                      # Pydantic v2 API request/response & disclosure DTOs
│   │   │   ├── common.py                 # MetaEnvelope, RFC7807Error, Pagination
│   │   │   ├── demo.py
│   │   │   ├── pricing.py
│   │   │   ├── analytics.py
│   │   │   ├── recommendations.py
│   │   │   ├── evaluations.py
│   │   │   └── budgets.py                # [Tier 2]
│   │   ├── repositories/                 # Module 11: Provenance-enforced SQLAlchemy repos
│   │   │   ├── usage_repo.py
│   │   │   ├── pricing_repo.py           # Strictly INSERT-only (no update methods)
│   │   │   ├── policy_repo.py
│   │   │   ├── recommendation_repo.py
│   │   │   ├── evaluation_repo.py        # Parent-joined child queries only
│   │   │   └── budget_repo.py            # [Tier 2]
│   │   ├── services/                     # Domain Services (Modules 1, 3-10)
│   │   │   ├── demo_execution_service.py # Module 1 + ModelExecutionPort
│   │   │   ├── capture_service.py        # Module 3 (metadata-only default)
│   │   │   ├── attribution_service.py    # Module 4 (5-dim + unattributed + BKPI-01a/b)
│   │   │   ├── pricing_service.py        # Module 5 (effective_from <= T + 5 cost_status)
│   │   │   ├── analytics_service.py      # Module 6 (BKPI-02 + disclosures + Tier 2 export)
│   │   │   ├── detection_engine.py       # Module 7 (2 Core Rules + OptimizationRule port)
│   │   │   ├── recommendation_service.py # Module 8 (6 elements + 3-factor matrix + What-If)
│   │   │   ├── evaluation_service.py     # Module 9 (Proxy checks + 4-tier human ratings)
│   │   │   └── budget_guardrail_service.py # Module 10 [Tier 2 Optional]
│   │   ├── api/v1/                       # Thin HTTP Routers delegating to Services
│   │   │   ├── router.py
│   │   │   ├── demo.py
│   │   │   ├── pricing.py
│   │   │   ├── analytics.py
│   │   │   ├── recommendations.py
│   │   │   ├── evaluations.py
│   │   │   └── budgets.py                # [Tier 2]
│   │   └── seeds/
│   │       ├── reference_pricing.py      # Initial INSERT-only rate card
│   │       ├── optimization_policies.py  # Default task-tier & p90 prompt budgets
│   │       ├── evaluation_fixtures.py    # Synthetic-only Support/KM/Ops prompts + rubrics
│   │       └── historical_dataset.py     # Deterministic 25k-30k HISTORICAL_DEMO_DATASET
│   └── tests/
│       ├── unit/                         # Pricing math, confidence matrix, proxies, attribution
│       ├── integration/                  # PG CHECK constraints, TKPI-02, 429/batch/fallback
│       └── benchmarks/
│           └── run_nfr001_benchmark.py   # 1,000 capture + 100 dashboard query p95 harness
├── frontend/                             # [Phase 4 Target] React 18 + TypeScript + Vite SPA
│   ├── package.json
│   ├── tsconfig.json                     # strict: true
│   ├── vite.config.ts                    # /api/v1 proxy to localhost:8000
│   ├── src/
│   │   ├── api/                          # Typed fetch client + provenance-enforced hooks
│   │   ├── context/
│   │   │   └── ProvenanceContext.tsx     # Global single-source selector & cache key root
│   │   ├── components/
│   │   │   ├── ProvenanceBanner.tsx      # Un-dismissible scope + estimated-cost banner
│   │   │   ├── DataQualityStrip.tsx      # PARTIAL_ESTIMATED/UNPRICED/UNKNOWN_USAGE bar
│   │   │   └── DisclosureBadge.tsx       # 4-tier evaluation & guardrail disclosures
│   │   ├── pages/
│   │   │   ├── DashboardPage.tsx         # [Tier 1] Overview, Recharts trends, 5-dim drilldown
│   │   │   ├── DemoConsolePage.tsx       # [Tier 1] Request runner & edge-case triggers
│   │   │   ├── PricingCatalogPage.tsx    # [Tier 1] Append-only pricing version UI
│   │   │   ├── RecommendationsPage.tsx   # [Tier 1] 6-element cards, confidence matrix, What-If
│   │   │   ├── EvaluationPage.tsx        # [Tier 1] Side-by-side 4-tier comparison & human ratings
│   │   │   └── BudgetsGuardrailsPage.tsx # [Tier 2 Optional] Budgets, alerts & circuit breaker
│   │   └── utils/
│   │       └── decimalFormat.ts          # String-safe USD formatting (no float math)
│   └── tests/
│       ├── unit/                         # Vitest + React Testing Library
│       └── e2e/                          # Playwright smoke specs (DEMO-01 to DEMO-05)
└── scripts/                              # [Phase 4 Target] Local helper & verification scripts
    └── verify_clean_start.ps1
```

---

## 2. Module Dependency & Layering Rules

| Rule | Allowed Direction | Prohibited Pattern |
| :--- | :--- | :--- |
| **Strict Layering** | `api/v1` → `services` → `repositories` → `db` | Routers importing SQLAlchemy sessions or repositories directly. |
| **Provenance Invariant** | All repositories require `telemetry_source: TelemetrySource` | Any default `telemetry_source=None` or `"ALL"` query branch. |
| **Child Evaluation Access** | `evaluation_repo` always joins child tables via `evaluation_runs` | Direct `SELECT` or `UPDATE` on `evaluation_sample_results` / `evaluation_human_ratings` without parent `telemetry_source` filter. |
| **Append-Only Pricing** | `pricing_repo` exposes only `insert_version`, `get_effective_at`, `list_versions` | Any `UPDATE` or `DELETE` method on `pricing_catalog_versions`. |
| **Metadata-Only Core** | `capture_service` discards raw text; `usage_records` has no text columns | Persisting raw prompt/response bodies inside `usage_records` or `structlog` output. |
| **Tier 2 Isolation** | `demo_execution_service` accepts `guardrail_service: BudgetGuardrailService \| None = None` | Hard-coupling Tier 1 startup or tests to Tier 2 tables or flags. |

---

## 3. Environment Configuration Contract (`.env.example`)

| Variable | Safe Default | Purpose | Security Rule |
| :--- | :--- | :--- | :--- |
| `APP_ENV` | `local_demo` | Runtime environment label | Non-secret |
| `DATABASE_URL` | `postgresql+psycopg://tokenpilot:tokenpilot@localhost:5432/tokenpilot` | Local PostgreSQL 16 connection | Local dev only; override in non-local envs |
| `CORS_ORIGINS` | `http://localhost:5173` | Allowed SPA origin | Restricted to localhost in Phase 1 |
| `LOG_LEVEL` | `INFO` | `structlog` verbosity | Never log raw prompts or credentials |
| `ALLOW_RAW_USAGE_PAYLOADS` | `false` | Enforces metadata-only capture (`DEC-08`) | Must stay `false` in Phase 1 |
| `ENABLE_TIER2_GUARDRAILS` | `false` | Toggles Tier 2 pre-request Demo circuit breaker | Disabled during Tier 1; enabled in Phase 4 (`DEMO-05`) |
| `ENABLE_LIVE_PROVIDER` | `false` | Toggles optional Tier 3 `FR-031` adapter | Disabled by default; never required for Demo Mode |
| `LIVE_PROVIDER_API_KEY` | *(empty)* | Optional user-supplied credential (Tier 3 only) | Never committed; `.env` is gitignored (`NFR-010`) |

---

## 4. Code Quality, Tooling & Git Workflow Conventions

- **Backend Tooling:** `ruff` (lint + formatting, line length 100), `mypy --strict` (enforcing `Decimal` & `TelemetrySource` types), `pytest` with coverage tracking.
- **Frontend Tooling:** `TypeScript` (`strict: true`, `noUncheckedIndexedAccess: true`), `ESLint`, `Prettier`, `Vitest`, `Playwright`.
- **Git Branching & Commits:** Conventional Commits (`feat:`, `fix:`, `docs:`, `test:`, `chore:`); feature branches per backlog milestone (`feat/tier1-foundation`, `feat/tier1-analytics-opt-eval`, `feat/tier1-spa`, `feat/tier2-guardrails`) merged cleanly after passing milestone exit tests.
- **Frozen Document Protection:** Any commit modifying `docs/BUSINESS_REQUIREMENTS.md` or `docs/architecture/*` requires explicit human approval.
