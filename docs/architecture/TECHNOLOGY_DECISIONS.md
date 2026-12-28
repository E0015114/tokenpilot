# Technology Decisions — TokenPilot

**Document ID:** ARCH-TP-002  
**Baseline BRD:** [BUSINESS_REQUIREMENTS.md](file:///c:/Projects/AntiGravity/tokenpilot/docs/BUSINESS_REQUIREMENTS.md) (Version 1.2)  
**Date:** 2026-12-28  
**Target Delivery Horizon:** ~3-Week Single-Engineer Functional PoC  
**Status:** Approved, Frozen Implementation Baseline *(Explicitly approved for implementation planning)*

---

## 1. Selection Criteria

All technology choices for TokenPilot Phase 1 are evaluated against five BRD-anchored criteria:
1. **3-Week Single-Engineer Velocity**: Minimal boilerplate, strong tooling, fast edit-test feedback loops.
2. **Financial & Data Integrity (`NFR-003`, `NFR-007`)**: Native exact base-10 decimal arithmetic (8 decimal places, `ROUND_HALF_UP`), strict enums, and relational `CHECK` constraints.
3. **Enterprise AI Engineering Alignment (`NFR-009`, `NFR-012`)**: Familiar to MNC AI Engineering teams and cleanly extensible to Phase 2 LLM gateways, SDKs, and optional live providers (`FR-031`).
4. **Low PoC Infrastructure Footprint (`NFR-011`)**: Runnable locally on a single developer workstation without Kubernetes, message brokers, or paid cloud services.
5. **Testability & Reproducibility (`NFR-001`, `NFR-005`)**: Deterministic local execution, automated invariant tests (`TKPI-02`, `TKPI-03`), and clean benchmark instrumentation.

---

## 2. Category Comparisons & Architecture Decision Records (ADRs)

### 2.1 Backend Framework (`ADR-001`)

| Option | Strengths | Weaknesses / Risks for 3-Week PoC | Fit |
| :--- | :--- | :--- | :--- |
| **Python 3.12 + FastAPI + Pydantic v2 *(Recommended)*** | Native `decimal.Decimal` standard library (`NFR-007`); strict runtime validation and automatic OpenAPI 3.1 contract generation; native ecosystem for AI Engineering (future live adapters, tokenizers, evaluators); very fast single-engineer iteration. | Single-process concurrency requires attention for heavy CPU workloads (not an issue for Phase 1 PoC volumes). | **Best Fit** |
| **TypeScript + NestJS (Node.js)** | Shared language with React frontend; strong DI patterns. | JavaScript `number` is IEEE-754 float (requires third-party decimal libraries like `decimal.js` everywhere); higher NestJS boilerplate; less natural fit for MNC AI Engineering teams. | Moderate |
| **Python + Django / DRF** | Batteries-included ORM and admin panel. | Heavier framework conventions and serializer boilerplate than FastAPI + Pydantic v2; less ergonomic for API-first analytics and JSON contract envelopes. | Moderate |
| **Go + Gin / Echo** | High raw throughput and low memory overhead. | Slower 3-week velocity for complex FinOps reporting, statistical rules, and evaluation rubrics; weaker AI ecosystem alignment. | Low (Overkill for PoC) |

- **Decision (`ADR-001`):** Select **Python 3.12 + FastAPI + Pydantic v2**. Maps directly to `NFR-007` (exact decimal math), `NFR-009` (modular Python ports), and `NFR-011` (lightweight Uvicorn runtime).

---

### 2.2 Frontend Framework (`ADR-002`)

| Option | Strengths | Weaknesses / Risks for 3-Week PoC | Fit |
| :--- | :--- | :--- | :--- |
| **React 18 + TypeScript + Vite + Tailwind CSS + TanStack Query *(Recommended)*** | Compile-time TypeScript safety for provenance enums, 4-tier evaluation labels, and edge-case `cost_status` badges; instant Vite dev builds; TanStack Query keys cleanly isolate provenance scopes in client cache; realistic enterprise FinOps UX for side-by-side human ratings (`FR-020`–`FR-023`). | Requires maintaining a separate frontend build alongside FastAPI (mitigated cleanly via Vite dev proxy and static build). | **Best Fit** |
| **Next.js (App Router)** | Full-stack React with SSR and route handlers. | Introduces unnecessary SSR/BFF complexity and hydration edge cases for an internal SPA backed by FastAPI. | Moderate (Extra Complexity) |
| **Streamlit / Plotly Dash (Python)** | Ultra-fast initial prototype with zero JS/TS. | Poor layout precision for complex side-by-side baseline-vs-candidate evaluation forms, persistent provenance/disclosure banners, and clean enterprise UI state; hard to evolve into Phase 2 product UI. | Low (Mockup Risk) |
| **Vue 3 / Angular** | Mature ecosystems. | Smaller FinOps/charting component ecosystem than React (Vue) or significantly higher ceremony for a 3-week solo build (Angular). | Moderate / Low |

- **Decision (`ADR-002`):** Select **React 18 + TypeScript + Vite + Tailwind CSS + TanStack Query**. Directly supports `NFR-006` (strict UI disclosures), `NFR-008` (non-technical FinOps/App Owner usability), and `FR-004` (provenance-scoped query cache keys).

---

### 2.3 Database (`ADR-003`)

| Option | Strengths | Weaknesses / Risks for 3-Week PoC | Fit |
| :--- | :--- | :--- | :--- |
| **PostgreSQL 16 *(Recommended — single local Docker Compose container)*** | Native exact base-10 **`NUMERIC(18, 8)`** arithmetic in SQL `SUM()`/`AVG()` (zero IEEE-754 floating-point drift per `NFR-007`); native `CHECK` constraints enforcing `NULL` cost invariants (`FR-010`); native `PERCENTILE_CONT` for `FR-016` prompt-bloat p90 calculations; effortless < 100 ms multi-dimensional aggregations over 50k+ rows (`NFR-001`); zero migration rewrite for Phase 2 enterprise deployment (`NFR-012`). | Requires PostgreSQL running locally (1-command `docker compose up -d db` or local installer). | **Best Fit** |
| **SQLite 3 *(Documented Unit-Test / Zero-Docker Fallback Only)*** | Zero external daemon; single file. | **Critical Financial Pitfall:** SQLite converts `NUMERIC` values to IEEE-754 float during SQL `SUM()`/`AVG()`, risking drift against `NFR-007` unless every monetary column is encoded as `BIGINT` scaled by $10^8$; lacks `PERCENTILE_CONT`; limited concurrent write behavior for Phase 2. | Fallback Only (Unit Tests) |
| **DuckDB / ClickHouse (OLAP)** | Blazing analytical scan speed on millions of rows. | Poor fit for transactional OLTP mutations (human ratings, dispositions, append-only pricing versions, sequential circuit-breaker checks); premature complexity for 25k–50k PoC rows (`NFR-011`). | Low (Premature) |
| **MongoDB (NoSQL)** | Flexible document storage. | Weak relational integrity for pricing version foreign keys, `CHECK` constraints, and multi-dimensional FinOps aggregations. | Low |

- **Decision (`ADR-003`):** Select **PostgreSQL 16** (single local Docker Compose container) as the primary PoC and Phase 2 database. If an environment lacks Docker for rapid unit tests, repository tests may target a local PostgreSQL test database (recommended) or use pure-Python service unit tests with in-memory fakes; production-parity integration tests always run against PostgreSQL 16.

---

### 2.4 ORM & Data Access (`ADR-004`)

| Option | Strengths | Weaknesses / Risks for 3-Week PoC | Fit |
| :--- | :--- | :--- | :--- |
| **SQLAlchemy 2.0 (Core + ORM) + Alembic *(Recommended)*** | Industry-standard Python persistence; strict typed ORM mappings (`Mapped[Decimal]`) preserving exact `NUMERIC(18, 8)` precision; SQLAlchemy Core enables clean, optimized SQL `GROUP BY` and `PERCENTILE_CONT` aggregations for FinOps analytics; Alembic provides versioned, repeatable migrations. | Slightly steeper initial setup than SQLModel, offset by full control over complex analytics queries and `CHECK` constraints. | **Best Fit** |
| **SQLModel** | Combines Pydantic and SQLAlchemy models. | Leaks persistence concerns into API DTOs (violates clean separation between metadata-only DB models and API disclosure envelopes); slower updates for advanced SQLAlchemy 2.0 Core analytics constructs. | Moderate |
| **Raw `psycopg` SQL (No ORM)** | Full SQL control, zero ORM abstraction. | High manual boilerplate for CRUD, entity hydration, and migration management across 10+ tables within 3 weeks. | Moderate |

- **Decision (`ADR-004`):** Select **SQLAlchemy 2.0 + Alembic**, wrapped behind explicit **Repository classes** so domain services never import raw SQLAlchemy sessions directly and every repository query enforces a mandatory `telemetry_source` parameter (`AP-02`).

---

### 2.5 Charting Library (`ADR-005`)

| Option | Strengths | Weaknesses / Risks for 3-Week PoC | Fit |
| :--- | :--- | :--- | :--- |
| **Recharts *(Recommended)*** | Idiomatic React/TypeScript SVG components; trivial custom tooltip formatting (allowing 2-decimal axis labels with full 8-decimal precision on hover per `NFR-007`); covers all PoC chart types (time-series area/line, stacked attribution bars, token distribution histograms) cleanly. | Slower SVG rendering above ~10k individual visual DOM points (not an issue because backend aggregates by day/dimension before returning chart series). | **Best Fit** |
| **Apache ECharts** | High-performance canvas rendering, rich built-in zoom/export. | Verbose imperative configuration options; heavier TypeScript integration with React state. | Moderate |
| **Chart.js / react-chartjs-2** | Lightweight and fast. | Canvas tooltips are harder to customize for rich FinOps disclosures (e.g., `PARTIAL_ESTIMATED` footnotes and provenance badges). | Moderate |
| **D3.js (Direct)** | Unlimited customization. | Far too slow to build and maintain within a 3-week solo timeline. | Low |

- **Decision (`ADR-005`):** Select **Recharts** backed by backend-aggregated chart series (keeping DOM element counts low and p95 render times fast).

---

### 2.6 Testing Stack (`ADR-006`)

| Layer | Recommended Tools | Alternatives Considered | Purpose Mapped to BRD |
| :--- | :--- | :--- | :--- |
| **Backend Unit & API Integration** | **pytest + httpx (`TestClient`) + fixed-precision golden fixtures** | `unittest` (more verbose) | Verifies `TKPI-02` (0 cross-provenance violations), `TKPI-03` (`0.00000000` USD exact decimal invariance), `FR-010` (`PARTIAL_ESTIMATED`/`UNPRICED`/`UNKNOWN_USAGE`/`ZERO_BLOCKED`), `FR-017` 3-factor confidence matrix boundaries, `FR-028` pre-request guardrail accuracy (`TKPI-05`), and `NFR-004` metadata-only default. |
| **Performance Benchmark** | **Python benchmark runner (`pytest` / CLI script)** | Locust / k6 (overkill for single-user local PoC) | Executes exact `NFR-001` & `TKPI-04` protocol: 100 warm-up + 1,000 sequential simulated requests; 10 warm-up + 100 randomized dashboard queries (20 × 5 patterns) over 25k–50k rows with nearest-rank p95 output. |
| **Frontend Component & E2E** | **Vitest + React Testing Library + Playwright (targeted smoke)** | Jest (slower with Vite), Cypress (heavier setup) | Verifies persistent Provenance Scope Banner, 4-tier evaluation disclosure banners (`FR-023`), and end-to-end `DEMO-01`–`DEMO-05` flows. |

---

### 2.7 Logging & Observability (`ADR-007`)

| Option | Strengths | Weaknesses / Risks for 3-Week PoC | Fit |
| :--- | :--- | :--- | :--- |
| **`structlog` (Structured JSON Logging) + `request_id` Correlation *(Recommended)*** | Zero extra infrastructure (`NFR-011`); machine-readable JSON logs containing `request_id`, `telemetry_source`, `execution_status`, `cost_status`, and `duration_ms` (never logging raw prompts or API keys per `NFR-004`/`NFR-010`); directly consumable by corporate log aggregators / OpenTelemetry in Phase 2. | No built-in metrics dashboard UI (unnecessary for PoC since TokenPilot itself surfaces FinOps & benchmark metrics). | **Best Fit** |
| **Full Prometheus + Grafana + OpenTelemetry Stack** | Enterprise observability standard. | Adds 3+ Docker containers, dashboard maintenance, and zero user-facing BRD value during the 3-week PoC (`NFR-011` violation). | Low (Deferred to Phase 2) |

---

## 3. Consolidated Recommended Stack & 3-Week Fit Summary

| Component | Recommended Selection |
| :--- | :--- |
| **Runtime & Backend** | Python 3.12, FastAPI, Pydantic v2, Uvicorn |
| **Database & Migrations** | PostgreSQL 16 (single Docker Compose container), SQLAlchemy 2.0, Alembic |
| **Frontend** | React 18, TypeScript, Vite, Tailwind CSS, TanStack Query, Recharts |
| **Testing & Benchmarking** | pytest, httpx, Vitest, React Testing Library, Playwright (smoke), local Python benchmark script |
| **Logging & Telemetry** | `structlog` (JSON stdout), `request_id` middleware, zero raw payload logging |

**Why this stack fits a 3-week single-engineer PoC:**
- Eliminates floating-point financial bugs by pairing Python `Decimal` with PostgreSQL `NUMERIC(18, 8)`.
- Keeps operational footprint to **one** local database container plus one backend and one frontend process (`NFR-011`).
- Provides strict end-to-end contract typing (Pydantic v2 → OpenAPI 3.1 → TypeScript) so provenance isolation, 6-element recommendation explainability, and 4-tier quality disclosures are structurally enforced rather than ad-hoc.
- Leaves clean upgrade paths for Phase 2 enterprise scale (inline LLM gateway, async queue ingestion, OIDC/SSO, corporate OTel/Grafana, distributed budget reservation) without rewriting the core domain or database schema.
