# 3-Week Implementation Plan — TokenPilot

**Document ID:** ARCH-TP-006  
**Baseline BRD:** [BUSINESS_REQUIREMENTS.md](file:///c:/Projects/AntiGravity/tokenpilot/docs/BUSINESS_REQUIREMENTS.md) (Version 1.2)  
**Date:** 2026-12-28  
**Staffing Assumption:** 1 Senior Full-Stack / AI Platform Engineer (~15 Working Days)  
**Status:** Draft — Pending Architecture Approval *(Planning deliverable only — no code or migrations generated)*

---

## 1. Execution Strategy & Scope Protection Rules

To support realistic target delivery of a genuinely functional PoC within ~3 weeks by a single engineer:

1. **Tier 1 (`Must`) Is Strictly Protected:** Days 1–10 are dedicated exclusively to completing the full end-to-end Tier 1 spine (`Demo Request Execution → Usage Capture → Cost Calculation → 5-Dim Attribution → FinOps Dashboard → 2 Core Optimization Rules & 6-Element Recommendations → 4-Tier Evaluation`) and passing the **Tier 1 Exit Gate** (`DEMO-01`, `DEMO-02` core, `DEMO-03` core, `DEMO-04`, plus `TKPI-02`/`TKPI-03`/`TKPI-06`).
2. **Tier 2 (`Should`) Starts Only After Tier 1 Exit Gate Passes:** Days 11–13 implement scoped budgets, soft alerts, the Demo Mode pre-request circuit breaker (`DEMO-05`), provenance-stamped exports, recommendation lifecycle tracking, and immutable evaluation lock.
3. **Tier 3 (`Could`) Remains Deferred:** `FR-014` (anomaly indicators), `FR-027` (dry-run policy simulation), `FR-029` (persona focus views), `FR-031` (optional live-provider execution), and `FR-032` (duplicate fingerprint & retry waste) are **not scheduled** in the 15-day plan and will only be considered if Days 14–15 stabilization finishes early with buffer remaining.

---

## 2. Workstreams Overview

| Workstream | Owner Focus | Primary Deliverables |
| :--- | :--- | :--- |
| **WS-1: Foundation & Persistence** | Backend / DB | Repo layout, Docker Compose PostgreSQL 16, SQLAlchemy 2.0 models, Alembic schema with `CHECK` invariants & indexes, `structlog` JSON logging, `ProvenanceGuard`. |
| **WS-2: Demo Execution, Capture & Pricing** | Backend Core | Deterministic multi-domain simulator, metadata-only capture service, 5-dim attribution + `unattributed`/`unknown_model` fallbacks, append-only 8-decimal `PricingCostEngine` with `ESTIMATED`/`PARTIAL_ESTIMATED`/`UNPRICED`/`UNKNOWN_USAGE`/`ZERO_BLOCKED`, idempotent `HISTORICAL_DEMO_DATASET` seeder. |
| **WS-3: Analytics, Optimization & Evaluation** | Backend Domain | Provenance-segregated analytics queries (`BKPI-01a/b`, `BKPI-02`, `BKPI-05`), 2 core optimization rules (`ModelTierPolicyRule`, `PromptBloatRule`), 6-element Recommendation Engine with deterministic 3-factor confidence matrix & What-If projector, Evaluation Engine with heuristic proxies & 4-tier human rating separation. |
| **WS-4: FinOps & Evaluation Web SPA** | Frontend | React + TypeScript + Vite SPA with persistent Provenance Scope Banner, Estimated Cost Disclaimer, Dashboard & 5-dim Attribution Explorer, Demo Execution runner, Optimization Insights & What-If panel, 4-Tier Side-by-Side Evaluation & Human Rating workspace. |
| **WS-5: Tier 2 Spend Guardrails & Auditability** | Full-Stack *(Post-Tier 1)* | Scoped budgets, multi-threshold soft alerts (`BKPI-03`), single-node Demo Mode pre-request circuit breaker with estimation-variance logging (`DEMO-05`), CSV/JSON provenance-stamped export, recommendation disposition transitions, evaluation immutability lock. |
| **WS-6: Verification, Benchmarking & Demo Readiness** | QA / Engineering | Automated invariant suites (`TKPI-01`–`TKPI-06`), `NFR-001` benchmark script (1,000 sequential requests + 100 randomized dashboard queries on 25k–50k rows), Playwright E2E smoke tests for `DEMO-01`–`DEMO-05`, clean-startup verification. |

---

## 3. Ordered Implementation Phases (15 Working Days)

```mermaid
flowchart LR
    P1["Phase 1 (Days 1-3)<br/>Foundation, Schema,<br/>Pricing & Capture"] --> P2["Phase 2 (Days 4-6)<br/>Analytics, 2 Core Rules &<br/>Evaluation Backend"]
    P2 --> P3["Phase 3 (Days 7-10)<br/>Tier 1 Web SPA &<br/>Tier 1 Exit Gate"]
    P3 --> G1{"Tier 1 Gate<br/>Pass?"}
    G1 -- "Yes" --> P4["Phase 4 (Days 11-13)<br/>Tier 2 Budgets, Alerts,<br/>Demo Circuit Breaker & Exports"]
    G1 -- "Fix Gaps First" --> P3
    P4 --> P5["Phase 5 (Days 14-15)<br/>NFR-001 Benchmarks,<br/>E2E Smoke & Demo Polish"]
```

### Phase 1: Foundation, Persistence, Demo Execution & Cost Engine (Days 1–3) — *Tier 1*
- **Dependencies:** Approved Phase 2 architecture documents.
- **Deliverables:**
  - Local Docker Compose (`PostgreSQL 16`), FastAPI app skeleton, `structlog` JSON logging, RFC 7807 error middleware, `ProvenanceGuard`.
  - Alembic migrations for Tier 1 entities (`pricing_catalog_versions`, `usage_records`, `optimization_policies`, `optimization_recommendations`, `evaluation_*`) with `NUMERIC(18, 8)`, `CHECK` constraints, and composite indexes.
  - `PricingCostEngine` (append-only versioning + exact 8-decimal `ROUND_HALF_UP` + all 5 `cost_status` states).
  - `AttributionService` (`unattributed` / `unknown_model` fallbacks + `BKPI-01a/b`).
  - `TelemetryCaptureService` (strict metadata-only default) + `DemoExecutionEngine` (Customer Support, Internal KM, Business Ops) + idempotent `HISTORICAL_DEMO_DATASET` seeder (25,000+ rows).
- **Phase 1 Exit Criteria:**
  - `pytest` passes golden 8-decimal fixture suite with `0.00000000` USD variance (`TKPI-03`).
  - Edge-case tests confirm `PARTIAL_ESTIMATED`, `UNPRICED`, and `UNKNOWN_USAGE` persist `estimated_total_cost = NULL` and zero raw prompt text is stored (`NFR-004`).
  - Seed loader reproducibly populates `HISTORICAL_DEMO_DATASET` across all 3 enterprise domains.

### Phase 2: Analytics, 2 Core Optimization Rules & Evaluation Backend (Days 4–6) — *Tier 1*
- **Dependencies:** Phase 1 exit gate.
- **Deliverables:**
  - `DashboardAnalyticsService` + `/api/v1/analytics/*` and `/api/v1/usage-records` endpoints (strictly summing `ESTIMATED` spend, separate data-quality disclosures, aligned eligible `BKPI-02` + Eligibility Coverage).
  - `OptimizationDetectionEngine` (`ModelTierPolicyRule` + `PromptBloatRule` using `PERCENTILE_CONT` and `context_chunk_count`).
  - `RecommendationEngine` (6-element contract, deterministic 3-factor confidence matrix $N/C/D$ with $D < 90\%$ cap, What-If counterfactual projector).
  - `EvaluationEngine` + synthetic prompt fixtures (`is_synthetic_only = TRUE`) + deterministic proxy checks (`JsonSchemaCheck`, `RequiredFieldsKeywordsCheck`, `LengthBoundsCheck`, `ErrorFreeCheck`, `LatencySlaCheck`) + human rating endpoints + 4-tier evidence disclosures (`FR-023`).
- **Phase 2 Exit Criteria:**
  - Mixed-provenance API test suite proves `0` cross-source leakage across every endpoint (`TKPI-02 = 0`).
  - Confidence matrix boundary tests pass all 3 factors and `< 90%` completeness cap; `TKPI-06 = 100%`.
  - Evaluation API returns strictly separated `heuristic_proxy_pass_rate`, `human_approval_rate_simulated`, `human_approval_rate_live: null`, and mandatory simulation disclosure.

### Phase 3: Tier 1 Frontend SPA & Tier 1 Exit Gate (Days 7–10) — *Tier 1*
- **Dependencies:** Phase 2 exit gate (stable `/api/v1` OpenAPI contracts).
- **Deliverables:**
  - React + TypeScript + Vite SPA with un-dismissible **Provenance Scope Selector & Banner**, **Estimated Cost Disclaimer**, and provenance-keyed TanStack Query hooks.
  - Views: (1) FinOps Overview Dashboard & 5-Dimension Recharts Breakdown + Data Quality Disclosure Bar + Metadata Drill-Down; (2) Demo Mode Request Execution Console; (3) Optimization Insights, 6-Element Explainability Card & Interactive What-If Panel; (4) Side-by-Side 4-Tier Evaluation & Human Rating Workspace.
- **Milestone M1 — Tier 1 Mandatory Exit Gate (End of Day 10):**
  - Unassisted UI walkthrough passes **`DEMO-01`**, **`DEMO-02` (core attribution & provenance)**, **`DEMO-03` (core prompt bloat)**, and **`DEMO-04` (quality rejection)** end-to-end with zero paid LLM API keys.
  - All `Must` user stories (`US-001`–`US-008`, `US-016`) pass automated and manual acceptance criteria.

### Phase 4: Tier 2 Spend Guardrails, Exports & Evidence Auditability (Days 11–13) — *Tier 2 Should*
- **Dependencies:** **Milestone M1 (Tier 1 Exit Gate) MUST pass first.**
- **Deliverables:**
  - Alembic migration for `budgets`, `budget_alerts`, `guardrail_events`.
  - `BudgetGuardrailService`: scoped budgets (`FR-025`), multi-threshold soft alerts + `BKPI-03` (`FR-026`), single-node Demo Mode pre-request circuit breaker with estimation-variance logging (`FR-028`).
  - Provenance-stamped CSV/JSON attribution export (`FR-015`), recommendation disposition transitions (`FR-019`), and immutable evaluation lock (`FR-024`).
  - Frontend views for Budgets, Soft Alerts, Demo Circuit-Breaker Event Log, and Export/Disposition controls.
- **Milestone M2 — Tier 2 Gate (End of Day 13):**
  - **`DEMO-05`** passes end-to-end (70%/90% alerts, 100% pre-request block/fallback with `ZERO_BLOCKED`, estimation variance disclosed, uncapped scope unaffected; `TKPI-05 = 100%`).
  - `US-009`, `US-010`, `US-013`, `US-014` pass all acceptance criteria.

### Phase 5: Benchmarking, End-to-End Verification & Demo Polish (Days 14–15) — *Stabilization*
- **Dependencies:** Milestone M2 (or M1 if Tier 2 is partially trimmed under schedule pressure).
- **Deliverables:**
  - Execute repeatable `NFR-001` / `TKPI-04` benchmark script (100 warm-up + 1,000 sequential requests; 10 warm-up + 100 randomized dashboard queries across 5 patterns on 25k–50k seeded rows) and record workstation profile + nearest-rank p95 results.
  - Playwright E2E smoke tests covering `DEMO-01`–`DEMO-05`.
  - Clean-environment startup check (`docker compose up` + backend + frontend with zero paid API keys) and README runbook.
- **Milestone M3 — Phase 1 PoC Sign-Off Readiness (End of Day 15):**
  - Full automated test suite green, benchmark results documented, stakeholder demo script rehearsed.

---

## 4. Comprehensive Testing Strategy

| Test Level | Tools | Scope & Mandatory Invariants Verified |
| :--- | :--- | :--- |
| **Unit Tests** | `pytest` | `PricingCostEngine` 8-decimal `ROUND_HALF_UP` & all 5 `cost_status` states (`TKPI-03`); `AttributionService` `unattributed`/`unknown_model` fallbacks; `ConfidenceMatrixCalculator` 3-factor boundaries & $D < 90\%$ cap (`FR-017`); deterministic `QualityProxyCheck` rules (`FR-021`); pre-request budget math (`FR-028`). |
| **API & DB Integration Tests** | `pytest` + `httpx` + PostgreSQL 16 | `TKPI-02` zero-violation provenance segregation across all endpoints; PostgreSQL `CHECK` constraint enforcement (`NULL` total cost on `PARTIAL_ESTIMATED`/`UNPRICED`/`UNKNOWN_USAGE`); append-only pricing immutability (`FR-011`); metadata-only persistence audit (`NFR-004`); RFC 7807 error contracts; `TKPI-01`, `TKPI-05`, `TKPI-06`. |
| **Frontend Component Tests** | `Vitest` + React Testing Library | Provenance Scope Banner visibility, Estimated Cost Disclaimer rendering, 4-tier evaluation disclosure banners (`FR-023`), data-quality exclusion counters (`PARTIAL_ESTIMATED`/`UNPRICED`/`UNKNOWN_USAGE`). |
| **End-to-End Smoke Tests** | `Playwright` | Automated browser verification of `DEMO-01`, `DEMO-02`, `DEMO-03`, `DEMO-04` (Tier 1 gate), and `DEMO-05` (Tier 2 gate) with zero external API keys (`NFR-005`). |
| **Performance Benchmark** | Python benchmark CLI | Exact `NFR-001` / `TKPI-04` protocol (100 warm-up + 1,000 capture runs; 10 warm-up + 100 dashboard queries across 5 patterns over 25k–50k rows; nearest-rank p95). |

---

## 5. Key Schedule Risks & Controls

| Risk | Likelihood | Impact | Practical Control |
| :--- | :--- | :--- | :--- |
| **Frontend UI Scope Overrun** | Medium | High | Reuse Tailwind utility components and minimal Recharts primitives; avoid custom design systems or drag-and-drop dashboard builders. |
| **Tier 2 Pulling Focus From Tier 1** | Medium | High | Hard gate at Day 10 (Milestone M1): no `budgets`/`guardrails` tables or UI work begins until `DEMO-01`–`DEMO-04` pass end-to-end. |
| **Slow Multi-Filter Queries at 50k Rows** | Low | Medium | Create the 4 composite indexes in Phase 1 (`DATA_ARCHITECTURE.md` Section 3.1) and run a preliminary query timing check on Day 5 rather than waiting until Day 14. |
| **Complex Seed Dataset Tuning** | Low | Medium | Generate seeded `HISTORICAL_DEMO_DATASET` via a deterministic Python generator using fixed random seeds so token distributions cleanly trigger both `FR-016` rules and showcase edge cases reproducibly. |
