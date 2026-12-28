# Prioritised Implementation Backlog — TokenPilot

**Document ID:** TDS-TP-004  
**Phase:** Phase 3 — Technical Design & Repository Preparation  
**Authoritative BRD:** [BUSINESS_REQUIREMENTS.md](file:///c:/Projects/AntiGravity/tokenpilot/docs/BUSINESS_REQUIREMENTS.md) (Version 1.2 — *Draft — Pending Stakeholder Sign-Off*)  
**Frozen Architecture Baseline:** `docs/architecture/` (*Approved Baseline for Implementation Planning*)  
**Staffing & Horizon:** 1 Senior Full-Stack / AI Platform Engineer — 15 Working Days (~3 Weeks)  
**Date:** 2026-12-28  
**Status:** Ready for Implementation Gate Review

---

## 1. Backlog Governance & Scope Protection Rules

1. **Tier 1 First (`TP-001`–`TP-023`, Days 1–10):** No Tier 2 ticket (`TP-024`–`TP-030`) may start until **Milestone M1 (Tier 1 Exit Gate)** passes completely (`DEMO-01`, `DEMO-02` core, `DEMO-03` core, `DEMO-04`, `TKPI-02 = 0`, `TKPI-03 = 0.00000000`, `TKPI-06 = 100%`).
2. **Tier 2 Optionality Under Schedule Pressure (`TP-024`–`TP-030`, Days 11–13):** If Tier 1 defect closure extends into Days 11–12, Tier 2 is trimmed or deferred in reverse priority order: defer `TP-029` (disposition/eval lock) first, then `TP-028` (CSV/JSON export), preserving `TP-024`–`TP-027` (`DEMO-05` budgets/alerts/Demo circuit breaker) if days remain—or skipping Tier 2 entirely rather than compromising Tier 1 quality or exceeding 15 working days.
3. **Tier 3 Strictly Deferred (`TP-D01`–`TP-D05`):** Zero effort allocated within the 15-day baseline.

---

## 2. Track A — Tier 1 Mandatory Core MVP (`Must` — Days 1–10)

### Phase 1: Foundation, Persistence, Demo Execution & Pricing Engine (Days 1–3)

| Ticket | Title | Day(s) | Est. | Deps | BRD Refs | Definition of Done (Testable) |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **`TP-001`** | Bootstrap FastAPI backend & PostgreSQL 16 local config | D1 | 3h | — | `NFR-010`, `NFR-011` | `backend/pyproject.toml`, `app/main.py`, `app/core/config.py`, `app/core/logging.py`, `/health`, `/api/v1/meta/capabilities` running locally against Docker PostgreSQL 16 with safe defaults (`ENABLE_LIVE_PROVIDER=false`, `ALLOW_RAW_USAGE_PAYLOADS=false`, `ENABLE_TIER2_GUARDRAILS=false`). |
| **`TP-002`** | Implement `ProvenanceGuard`, decimal utils & RFC 7807 error middleware | D1 | 3h | `TP-001` | `FR-003`, `FR-004`, `NFR-002`, `NFR-003`, `NFR-006`, `NFR-007` | `TelemetrySource` enum, `ProvenanceGuard` rejecting missing/invalid provenance with HTTP `422` RFC 7807 JSON, `QUANT_8` `ROUND_HALF_UP` helpers, `MetaEnvelope` builder, `X-Request-ID` middleware. |
| **`TP-003`** | Author Tier 1 SQLAlchemy models & Alembic migration `001_tier1_core` | D1–D2 | 5h | `TP-002` | `FR-005`, `FR-006`, `FR-009`–`FR-011`, `FR-023`, `NFR-001`, `NFR-004` | Migration creates `pricing_catalog_versions` (INSERT-only, `UNIQUE (provider_model, effective_from)`), `usage_records` (zero text cols, 4 composite indexes, `usage_completeness` & `cost_status` `CHECK` constraints), `optimization_policies`, `optimization_recommendations`, `evaluation_prompt_fixtures` (`is_synthetic_only=TRUE`), `evaluation_runs` (orthogonal `telemetry_source`, `execution_source`, `human_review_tier`, mutually exclusive simulated/live approval cols), `evaluation_sample_results`, `evaluation_human_ratings`. Clean `alembic upgrade head` & downgrade verified. |
| **`TP-004`** | Implement INSERT-only `PricingCostEngine` & `PricingRepository` + API | D2 | 5h | `TP-003` | `FR-009`, `FR-010`, `FR-011`, `NFR-007`, `TKPI-03`, `US-003` | `GET/POST /api/v1/pricing/versions`; effective-date lookup selecting greatest `effective_from <= T` (future-dated versions isolated); exact 8-decimal `ROUND_HALF_UP`; all 5 `cost_status` states (`ESTIMATED`, `PARTIAL_ESTIMATED` with `NULL` total, `ZERO_BLOCKED`, `UNPRICED`, `UNKNOWN_USAGE`); golden fixture test passes with `0.00000000` USD variance. |
| **`TP-005`** | Implement `AttributionService` (`unattributed`/`unknown_model` + `BKPI-01a/b`) | D2 | 3h | `TP-003` | `FR-006`, `FR-007`, `BKPI-01`, `US-004` | Missing organizational dims normalize to `'unattributed'`; missing model normalizes to `'unknown_model'` (`UNPRICED`); unit tests verify `BKPI-01a` (Request-Weighted across all records) and `BKPI-01b` (Spend-Weighted on `ESTIMATED` records + excluded counts). |
| **`TP-006`** | Implement metadata-only `TelemetryCaptureService` & `UsageRepository` | D2–D3 | 4h | `TP-004`, `TP-005` | `FR-003`, `FR-005`, `NFR-004`, `TKPI-01`, `US-001`, `US-016` | Normalizes `COMPLETE`/`PARTIAL`/`MISSING_TOKENS`, strips any raw prompt/response text, persists immutable `usage_records` row, enforces mandatory `telemetry_source` on every repository query. |
| **`TP-007`** | Implement `DemoExecutionEngine` (`ModelExecutionPort`) & Demo API | D3 | 4h | `TP-006` | `FR-001`, `FR-002`, `FR-005`, `FR-010`, `NFR-005`, `US-001` | Deterministic SHA-256 seeded simulator for Support, KM, and Ops; single (`201`) & sequential batch (`200`) on `POST /api/v1/demo/execute` returning `"guardrail": null` while Tier 2 inactive; `GET /api/v1/demo/workloads`; deterministic edge-case triggers (`PARTIAL_TOKENS`, `UNPRICED_MODEL`, `MISSING_ATTRIBUTION`, `MISSING_TOKENS`). |
| **`TP-008`** | Build idempotent Reference Pricing, Policies & `HISTORICAL_DEMO_DATASET` Seeder | D3 | 4h | `TP-007` | `FR-002`, `FR-008`, `NFR-005`, `US-005`, `DEMO-02`, `DEMO-03` | `POST /api/v1/demo/seed` idempotently seeds reference pricing, default policies, and ~25,000–30,000 reproducible 30-day `HISTORICAL_DEMO_DATASET` records (including intentional `unattributed`, `UNPRICED`, `PARTIAL_ESTIMATED`, `UNKNOWN_USAGE`, frontier over-provisioning on Support, and 15-chunk RAG bloat on KM). |
| **`TP-009`** | Phase 1 Backend Verification Suite (`TKPI-01`, `TKPI-03`, Privacy, Future Pricing) | D3 | 2h | `TP-008` | `TKPI-01`, `TKPI-03`, `NFR-004`, `FR-011` | All Phase 1 `pytest` unit & PostgreSQL integration tests green; zero raw text in DB; future-dated pricing isolation verified. |

### Phase 2: Analytics, 2 Core Optimization Rules & 4-Tier Evaluation Backend (Days 4–6)

| Ticket | Title | Day(s) | Est. | Deps | BRD Refs | Definition of Done (Testable) |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **`TP-010`** | Implement `DashboardAnalyticsService` & `/api/v1/analytics/*` + `/usage-records` | D4 | 6h | `TP-008` | `FR-004`, `FR-012`, `FR-013`, `BKPI-01`, `BKPI-02`, `NFR-001`, `US-002`, `US-005` | Overview (strictly `ESTIMATED` totals + separate `PARTIAL_ESTIMATED`/`UNPRICED`/`UNKNOWN_USAGE`/`unattributed` counts + aligned eligible `BKPI-02` & Eligibility Coverage), 5-dim breakdown, timeseries, paginated metadata drill-down; preliminary 50k-row query timing check < 2.0 s. |
| **`TP-011`** | Implement `OptimizationDetectionEngine` (2 Core Rules + Policies API) | D4–D5 | 5h | `TP-010` | `FR-016`, `NFR-009`, `US-006`, `DEMO-01`, `DEMO-03` | `GET/PUT /api/v1/optimization/policies`; `ModelTierPolicyRule` (task category + tier policy + volume/cost share; never claims short output proves quality) & `PromptBloatRule` (PostgreSQL `PERCENTILE_CONT(0.90)` + `context_chunk_count`) implementing `OptimizationRule` protocol. |
| **`TP-012`** | Implement `RecommendationEngine` (6 Elements + 3-Factor Confidence Matrix) | D5 | 5h | `TP-011` | `FR-017`, `TKPI-06`, `US-006` | `POST /api/v1/recommendations/analyze`, `GET /api/v1/recommendations`, `/{id}`; enforces all 6 explainability fields (`TKPI-06 = 100%`) and deterministic 3-factor min-band confidence ($N, C, D$) capping at `LOW` with *Incomplete Data Warning* when $D < 90\%$. |
| **`TP-013`** | Implement Counterfactual "What-If" Cost Projection (`POST /recommendations/what-if`) | D5 | 3h | `TP-012` | `FR-018`, `US-006`, `DEMO-03` | Projects model-swap and input-token/chunk reductions strictly across `ESTIMATED` rows, returning explicit formula, *Projected Estimate — Unvalidated* label, and modeling assumptions (e.g., uniform tokens/chunk + unvalidated recall caveat). |
| **`TP-014`** | Implement Synthetic Prompt Fixtures & `EvaluationRepository` (Parent-Joined) | D6 | 3h | `TP-008` | `FR-020`, `FR-023`, `NFR-004`, `US-007`, `US-016` | Seeds synthetic Support, KM, and Ops fixtures (`is_synthetic_only=TRUE`); `EvaluationRepository` enforces parent-joined `evaluation_runs.telemetry_source` scoping on all `evaluation_sample_results` and `evaluation_human_ratings` queries. |
| **`TP-015`** | Implement `EvaluationEngine` Side-by-Side Execution & 5 Deterministic Proxy Checks | D6 | 5h | `TP-014`, `TP-007` | `FR-020`, `FR-021`, `FR-023`, `BKPI-05`, `BKPI-06`, `US-007`, `DEMO-04` | `GET /api/v1/evaluations`, `/fixtures`, `/{run_id}`, `POST /api/v1/evaluations/run`; orthogonal `telemetry_source` + `execution_source` + `human_review_tier`; emits any evaluation usage records under `execution_source` only; runs 5 proxy checks (deterministic 2/5 JSON schema fail on Ops lightweight candidate); computes aligned eligible `BKPI-05` + coverage. |
| **`TP-016`** | Implement Human Rating Endpoint + Phase 2 Provenance/Invariant Suite (`TKPI-02`, `TKPI-06`) | D6 | 4h | `TP-015` | `FR-022`, `FR-023`, `BKPI-06`, `TKPI-02`, `TKPI-06`, `US-008` | `POST /api/v1/evaluations/{run_id}/ratings` populates mutually exclusive `human_approval_rate_simulated_pct` (or `_live_pct`); mixed-provenance API suite proves `TKPI-02 = 0` across all endpoints including `/evaluations/*` and verifies `LIVE_PROVIDER` disabled by default (`422`). |

### Phase 3: Tier 1 Frontend SPA & Hard Milestone M1 Exit Gate (Days 7–10)

| Ticket | Title | Day(s) | Est. | Deps | BRD Refs | Definition of Done (Testable) |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **`TP-017`** | Bootstrap React 18 + TS + Vite + Tailwind SPA, `ProvenanceContext` & Disclosure Chrome | D7 | 4h | `TP-016` | `FR-004`, `NFR-006`, `NFR-007`, `NFR-008`, `US-002` | Typed API client, provenance-keyed TanStack Query root, un-dismissible `ProvenanceBanner` (active `telemetry_source` + Estimated Cost Disclaimer), `DataQualityStrip`, string-safe `decimalFormat.ts` (zero float arithmetic). |
| **`TP-018`** | Build FinOps Overview Dashboard, Recharts Trends, 5-Dim Breakdown & Drill-Down | D7–D8 | 6h | `TP-017` | `FR-012`, `FR-013`, `BKPI-01`, `BKPI-02`, `US-004`, `US-005`, `DEMO-02` | Overview KPI cards, `BKPI-01a/b` & eligible `BKPI-02` + coverage, Recharts spend trend & 5-dim bar charts with 8-decimal tooltips, filter bar across all 5 dimensions + dates, metadata usage drill-down table, explicit empty state for `LIVE_PROVIDER`. |
| **`TP-019`** | Build Demo Mode Execution Console (`DemoConsolePage`) | D8 | 3h | `TP-017` | `FR-001`, `FR-002`, `US-001`, `US-016`, `DEMO-01` | Workload selector (Support/KM/Ops), attribution form, single/batch trigger, optional edge-case testing toggle, instant display of returned metadata-only record & 8-decimal estimated cost. |
| **`TP-020`** | Build Append-Only Pricing Catalog UI (`PricingCatalogPage`) | D8 | 3h | `TP-017` | `FR-009`, `FR-011`, `US-003` | View versioned standard input/output rates (including future-dated scheduled rates) and append a new effective-dated pricing version without editing past rows. |
| **`TP-021`** | Build Optimization Insights, 6-Element Cards & What-If Simulator (`RecommendationsPage`) | D9 | 5h | `TP-017`, `TP-013` | `FR-016`–`FR-018`, `US-006`, `DEMO-01`, `DEMO-03` | Trigger analysis, browse recommendations, expand full 6-element card with 3-factor Confidence Matrix visual & *Incomplete Data Warning*, interactive What-If form displaying formula and modeling assumptions, launch evaluation shortcut. |
| **`TP-022`** | Build 4-Tier Side-by-Side Evaluation & Human Rating Workspace (`EvaluationPage`) | D9–D10 | 6h | `TP-017`, `TP-016` | `FR-020`–`FR-023`, `BKPI-05`, `BKPI-06`, `US-007`, `US-008`, `DEMO-01`, `DEMO-04` | Side-by-side baseline vs. candidate outputs, cost/latency delta (`BKPI-05`), separate Heuristic Quality Proxy badges vs. Human Rating form (`Pass`/`Borderline`/`Fail` + notes), un-dismissible 4-tier simulation disclosure banner (`FR-023`). |
| **`TP-023`** | **MILESTONE M1 — Tier 1 Mandatory Exit Gate Verification** | D10 | 4h | `TP-018`–`TP-022` | `NFR-005`, `NFR-008`, `DEMO-01`–`DEMO-04` | Vitest UI disclosure tests pass; unassisted walkthrough passes `DEMO-01`, `DEMO-02` (core), `DEMO-03` (core), and `DEMO-04` end-to-end with zero paid API keys. **Hard Gate: Do not start Track B until M1 is green.** |

---

## 3. Track B — Tier 2 Optional High-Value Guardrails & Auditability (`Should` — Days 11–13, Post-M1 Only)

> **Schedule Protection:** Execute Track B **only after `TP-023` (Milestone M1) passes**. Trim in reverse order (`TP-029` → `TP-028` → all Track B) if Tier 1 stabilization requires extra days.

| Ticket | Title | Day(s) | Est. | Deps | BRD Refs | Definition of Done (Testable) |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **`TP-024`** | Author Tier 2 Alembic migration `002_tier2_budgets_guardrails` & `BudgetRepository` | D11 | 3h | `TP-023` | `FR-025`, `FR-026`, `FR-028` | Creates `budgets`, `budget_alerts`, `guardrail_events` (including `requested_provider_model`, `executed_provider_model`) strictly provenance-bound; clean upgrade/downgrade. |
| **`TP-025`** | Implement Scoped Budgets, Multi-Threshold Soft Alerts & `BKPI-03` | D11 | 4h | `TP-024` | `FR-025`, `FR-026`, `BKPI-03`, `US-009` | `GET/POST/PATCH /api/v1/budgets`, `GET /api/v1/budgets/alerts`; triggers 70%/90%/100% soft alerts with attribution context & computes Breach Lead Time + Breach Avoidance Rate. |
| **`TP-026`** | Implement Single-Node Pre-Request Demo Circuit Breaker (`ALLOWED`/`BLOCKED`/`FALLBACK_ROUTED`) | D11–D12 | 5h | `TP-025` | `FR-028`, `NFR-002`, `TKPI-05`, `US-010`, `DEMO-05` | Conditionally wired into `DemoExecutionEngine` when `ENABLE_TIER2_GUARDRAILS=true`: single-request `BLOCKED` persists `ZERO_BLOCKED` & returns HTTP `429` with `request_id` + `guardrail_result`; sequential batch (`count > 1`) checks each item and returns `200 OK` summary; `FALLBACK_ROUTED` attributes & prices executed fallback model; logs estimation variance & PoC-scope disclosure. |
| **`TP-027`** | Tier 2 Guardrail Integration Tests (`TKPI-05`, HTTP `429`, Batch Trip, Fallback, Scope Isolation) | D12 | 3h | `TP-026` | `TKPI-05`, `FR-028`, `US-010` | Automated tests verify `100%` cap interception, `ZERO_BLOCKED` persistence on `429`, mid-batch cap trip on `count=10`, fallback pricing/attribution, and uninterrupted uncapped scopes. |
| **`TP-028`** | Implement Provenance-Stamped CSV/JSON Attribution Export *(First Trimmable if Tight)* | D12 | 3h | `TP-023` | `FR-015`, `US-013`, `DEMO-02` | `GET /api/v1/analytics/export` outputs full 8-decimal precision CSV/JSON with embedded `telemetry_source`, export UTC timestamp, filters, pricing version IDs, and estimated-cost disclaimer. |
| **`TP-029`** | Implement Recommendation Lifecycle Dispositions & Evaluation Immutability Lock *(Trimmable)* | D13 | 3h | `TP-023` | `FR-019`, `FR-024`, `US-014` | `PATCH /api/v1/recommendations/{id}/disposition` & `POST /api/v1/evaluations/{id}/finalize` (`is_immutable=true`, HTTP `409` on subsequent rating edits). |
| **`TP-030`** | Build Tier 2 Frontend Controls (Budgets/Alerts/Guardrails Page, Export & Disposition UI) — **Milestone M2** | D13 | 5h | `TP-027`–`TP-029` | `US-009`, `US-010`, `US-013`, `US-014`, `DEMO-05` | `BudgetsGuardrailsPage.tsx` + export button + disposition/finalize controls; `DEMO-05` passes end-to-end via UI. |

---

## 4. Track C — Stabilization, Benchmarking & Demo Readiness (Days 14–15)

| Ticket | Title | Day(s) | Est. | Deps | BRD Refs | Definition of Done (Testable) |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **`TP-031`** | Implement & Run `NFR-001` / `TKPI-04` Performance Benchmark Suite | D14 | 4h | `TP-023` | `NFR-001`, `TKPI-04`, `ASM-08` | `run_nfr001_benchmark.py` executes 100 warm-up + 1,000 sequential capture runs and 10 warm-up + 100 randomized dashboard queries (20 × 5 patterns) on 25k–50k rows, recording hardware profile and nearest-rank p95 results against PoC targets (< 25 ms / < 2.0 s). |
| **`TP-032`** | Implement Playwright E2E Smoke Suite (`DEMO-01`–`DEMO-04` + optional `DEMO-05`) | D14 | 4h | `TP-023` *(M2 if built)* | `NFR-005`, `DEMO-01`–`DEMO-05` | Headless browser smoke suite passes with zero external API keys configured. |
| **`TP-033`** | Security, Privacy & Epistemic Disclosure Audit | D15 | 2h | `TP-032` | `NFR-004`, `NFR-006`, `NFR-010` | Secret scan = 0 hits; default metadata-only DB check = 0 raw prompt bodies; UI/API disclosure contract audit = 100% pass. |
| **`TP-034`** | Clean-Workstation Startup Verification Script (`scripts/verify_clean_start.ps1`) | D15 | 2h | `TP-032` | `NFR-011`, `NFR-005` | Fresh `docker compose up -d`, migrations, seed, backend, and frontend start cleanly from `.env.example` and pass smoke check. |
| **`TP-035`** | **MILESTONE M3 — Phase 1 PoC Sign-Off Package & Demo Rehearsal** | D15 | 2h | `TP-031`–`TP-034` | All Tier 1 (+ Tier 2) | Benchmark report, test summary, and rehearsed 15-minute stakeholder walkthrough ready. |

---

## 5. Track D — Tier 3 Explicitly Deferred Backlog (Unscheduled in 3-Week PoC)

| Deferred ID | Capability | BRD Ref | Architectural Seam Preserved |
| :--- | :--- | :--- | :--- |
| **`TP-D01`** | Spend & Token Anomaly Indicators | `FR-014`, `US-012` | `analytics_service.py` extension method + reserved `/api/v1/analytics/anomalies` |
| **`TP-D02`** | Non-Disruptive Policy Dry-Run Simulation | `FR-027`, `US-011` | `budget_guardrail_service.py` extension + reserved `/api/v1/guardrails/dry-run` |
| **`TP-D03`** | Lightweight Persona Focus Switcher | `FR-029`, `US-015` | Frontend navigation filter state only |
| **`TP-D04`** | Optional Live-Provider Execution & Live-Model Human Evaluation | `FR-031`, `US-017` | `ModelExecutionPort` (`LiveProviderAdapter`, disabled via `ENABLE_LIVE_PROVIDER=false`) + orthogonal `evaluation_runs.execution_source` |
| **`TP-D05`** | Secondary Optimization Rules (Normalized-Fingerprint Duplicates & Retry Waste) | `FR-032`, `US-018` | `OptimizationRule` protocol + nullable `usage_records.prompt_fingerprint` & `retry_attempt` columns |
