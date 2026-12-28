# TokenPilot — Enterprise LLM FinOps & Optimization Platform

TokenPilot is an internal Enterprise LLM FinOps & Optimization Platform Proof of Concept (Phase 1 target: ~3 weeks, single-engineer modular monolith) providing consolidated estimated inference cost transparency, five-dimensional enterprise cost attribution, evidence-based optimization discovery, quality-aware 4-tier evaluation, and practical Demo Mode spend guardrails across Customer Support, Internal Knowledge Management, and Business Operations.

> **Current Phase:** Phase 3 — Technical Design & Repository Preparation Complete (Awaiting explicit approval to begin Phase 4 application development. No application code, migrations, or feature endpoints exist yet.)

---

## Core Phase 1 MVP Spine (Tier 1 Mandatory)

```text
Demo Request Execution → Metadata-Only Usage Capture → Exact 8-Decimal Estimated Costing
  → 5-Dimension Attribution → FinOps Dashboard → 2 Core Optimization Rules & 6-Element Recommendations
  → 4-Tier Side-by-Side Evaluation
```

- **Zero Paid-API Dependency in Demo Mode:** Runs end-to-end without paid LLM API credentials.
- **Strict Telemetry Provenance Segregation:** Never silently combines `DETERMINISTIC_SIMULATION`, `HISTORICAL_DEMO_DATASET`, and optional `LIVE_PROVIDER` usage (`TKPI-02 = 0`).
- **Privacy-First Default:** Metadata-only usage capture by default (`ALLOW_RAW_USAGE_PAYLOADS=false`); opt-in synthetic evaluation prompts only.
- **Financial & Epistemic Honesty:** All Phase 1 costs are rate-card **Estimated Inference Costs** (exact 8-decimal `ROUND_HALF_UP`, never reconciled vendor invoices), `PARTIAL_ESTIMATED`/`UNPRICED`/`UNKNOWN_USAGE` never zero-fill into spend totals, and simulated outputs never claim real LLM semantic equivalence.

---

## Documentation Index

### Phase 1 — Business Requirements *(Draft — Pending Stakeholder Sign-Off)*
- [`docs/BUSINESS_REQUIREMENTS.md`](docs/BUSINESS_REQUIREMENTS.md) — BRD Version 1.2 *(Draft — Pending Stakeholder Sign-Off)*

### Phase 2 — Architecture Baseline *(Approved, Frozen Implementation Baseline)*
- [`docs/architecture/ARCHITECTURE_OVERVIEW.md`](docs/architecture/ARCHITECTURE_OVERVIEW.md) — System context, Tier 1/Tier 2 modular monolith diagram, security/privacy boundaries, and Requirements-to-Architecture Traceability Matrix.
- [`docs/architecture/COMPONENT_DESIGN.md`](docs/architecture/COMPONENT_DESIGN.md) — Responsibilities, interfaces, and dependencies for all 11 modules.
- [`docs/architecture/DATA_ARCHITECTURE.md`](docs/architecture/DATA_ARCHITECTURE.md) — Logical data model, Mermaid ER diagram, INSERT-only pricing, `CHECK` invariants, and orthogonal 3-discriminator evaluation provenance.
- [`docs/architecture/API_DESIGN.md`](docs/architecture/API_DESIGN.md) — Versioned `/api/v1` REST contracts, RFC 7807 errors, conditional Tier 2 guardrails, and JSON examples.
- [`docs/architecture/TECHNOLOGY_DECISIONS.md`](docs/architecture/TECHNOLOGY_DECISIONS.md) — Technology comparisons and ADRs (`ADR-001`–`ADR-007`).
- [`docs/architecture/IMPLEMENTATION_PLAN.md`](docs/architecture/IMPLEMENTATION_PLAN.md) — Target ~3-week (15-working-day) single-engineer roadmap protecting Tier 1 Exit Gate (M1) and isolating optional Tier 2.

### Phase 3 — Technical Design & Delivery Preparation
- [`docs/design/TECHNICAL_DESIGN_SPEC.md`](docs/design/TECHNICAL_DESIGN_SPEC.md) — Canonical enums, relational `CHECK` invariants, deterministic formulas, and frontend disclosure rules.
- [`docs/design/DATABASE_DESIGN.md`](docs/design/DATABASE_DESIGN.md) — Complete PostgreSQL 16 table definitions, constraints, keys/indexes, provenance inheritance, INSERT-only pricing lookup, and Alembic migration sequencing.
- [`docs/design/API_IMPLEMENTATION_SPEC.md`](docs/design/API_IMPLEMENTATION_SPEC.md) — Endpoint-by-endpoint FastAPI/Pydantic contract, provenance rules, validation/error codes, pagination/sorting, service/repository mapping, and API acceptance tests.
- [`docs/design/TEST_STRATEGY.md`](docs/design/TEST_STRATEGY.md) — Unit/integration/API/frontend/E2E strategy, financial & provenance invariants, privacy checks, Demo Mode reproducibility, `NFR-001` benchmark protocol, and Tier 1 exit criteria.
- [`docs/design/REPOSITORY_STRUCTURE.md`](docs/design/REPOSITORY_STRUCTURE.md) — Target directory blueprint, layering rules, env contract, and coding/Git conventions.
- [`docs/design/TRACEABILITY_MATRIX.md`](docs/design/TRACEABILITY_MATRIX.md) — End-to-end BRD-to-Implementation traceability (`FR-001`–`FR-032`, `NFR-001`–`NFR-012`, KPIs, User Stories, Demo Scenarios).
- [`docs/design/IMPLEMENTATION_BACKLOG.md`](docs/design/IMPLEMENTATION_BACKLOG.md) — Prioritised engineering backlog (`TP-001`–`TP-035` + deferred `TP-D01`–`TP-D05`), target schedule validation, simplifications, and Tier 2 contingency drop order.
- [`docs/design/LOCAL_DEV_AND_TESTING_GUIDE.md`](docs/design/LOCAL_DEV_AND_TESTING_GUIDE.md) — Local environment setup, PostgreSQL 16 container startup, test suites, and `NFR-001` benchmark commands.

---

## Local Infrastructure Quick Check (Phase 3 Prepared)

1. Copy `.env.example` to `.env` (keep safe defaults; do not commit `.env`).
2. Start the local PostgreSQL 16 container:
   ```powershell
   docker compose up -d db
   docker compose exec db pg_isready -U tokenpilot -d tokenpilot
   ```
3. See [`docs/design/LOCAL_DEV_AND_TESTING_GUIDE.md`](docs/design/LOCAL_DEV_AND_TESTING_GUIDE.md) for planned Phase 4 backend, frontend, test, and benchmark commands.
