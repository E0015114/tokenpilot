# Prioritised Implementation Backlog & 3-Week Plan Validation — TokenPilot

**Document ID:** TDS-TP-004  
**Phase:** Phase 3 — Technical Design & Repository Preparation  
**Authoritative BRD:** [BUSINESS_REQUIREMENTS.md](file:///c:/Projects/AntiGravity/tokenpilot/docs/BUSINESS_REQUIREMENTS.md) (Version 1.2 — *Draft — Pending Stakeholder Sign-Off*)  
**Frozen Architecture Baseline:** `docs/architecture/` (*Approved, Frozen Implementation Baseline*)  
**Staffing & Horizon:** 1 Senior Full-Stack / AI Platform Engineer — **Target 15 Working Days (~3 Weeks; Target Schedule, Not Guaranteed)**  
**Date:** 2026-12-28  
**Status:** Ready for Implementation Gate Review

---

## 1. Three-Week Schedule Validation & Capacity Reality Check

> **Schedule Realism Statement:** Fifteen working days (~3 weeks) for a single engineer is an **ambitious delivery target, NOT a guaranteed commitment**. Attempting full unsimplified Tier 1 + full Tier 2 + full stabilization inside 15 working days creates a **~30-hour effort overrun** against realistic effective engineering capacity. Delivery within the ~3-week target depends on strict Tier 1 scope protection, applying the safe engineering simplifications in Section 4, preserving dedicated testing/stabilization time (Section 5), and exercising the ordered Tier 2 contingency drop sequence (Section 6) whenever checkpoints slip.

### 1.1 Effort vs. Single-Engineer Capacity Audit
Assuming **8.0 gross hours/day** (120h over 15 days) and **~7.0 effective productive engineering hours/day** (**105h effective capacity** after local environment friction, debugging, commit hygiene, and context switching):

| Track / Phase | Target Window | Nominal Effective Capacity (7h/d) | Raw Ticket Sum (`TP-*`) | Right-Sized Target (With §4 Simplifications) | Schedule Risk Finding |
| :--- | :---: | :---: | :---: | :---: | :--- |
| **Track A — Phase 1:** Foundation, Schema, Pricing, Capture, Seeder (`TP-001`–`TP-009`) | Days 1–3 | 21h *(24h gross)* | **33h** *(11.0h/d)* | **29h** *(target Days 1–4)* | **Overloaded in 3 days**; realistically requires ~4 working days (`TP-008` bulk-insert simplification saves ~2h; remaining 2h absorbs into Day 4). |
| **Track A — Phase 2:** Analytics, 2 Core Rules, 6-Element Recs, 4-Tier Eval (`TP-010`–`TP-016`) | Days 4–6 | 21h *(24h gross)* | **31h** *(10.3h/d)* | **28h** *(target Days 5–8)* | **Overloaded in 3 days** (Day 6 alone was 12h); realistically requires ~3.5–4 working days including Day 5/6 `EXPLAIN ANALYZE` timing check. |
| **Track A — Phase 3:** Tier 1 Frontend SPA & Milestone M1 Gate (`TP-017`–`TP-023`) | Days 7–10 | 28h *(32h gross)* | **31h** *(7.8h/d)* | **24h** *(target Days 9–11)* | **Achievable with §4 UI simplifications** (~7h saved across `TP-018`–`TP-022` with zero BRD requirement loss). |
| **Subtotal — Track A (Mandatory Tier 1)** | **Target D1–D10 *(Realistic D1–D11)*** | **70h** *(77h at D11)* | **95h** | **81h** | Fits realistic 10–11 working days **only with §4 simplifications**; leaves 2–3 days for Track C + minimal/no Tier 2 if M1 lands on Day 11. |
| **Track C — Testing, Benchmarks, Stabilization & Reserve (`TP-031`–`TP-035` + Reserve)** | **Days 14–15** *(Protected)* | **14h** *(16h gross)* | **14h + 0h reserve** | **14h + 6h reserve = 20h** | Original plan had **zero defect-fix reserve**; minimum 6h stabilization reserve MUST be protected ahead of Tier 2. |
| **Subtotal — Tier 1 + Protected Track C** | **Target 15 Days** | **105h** *(120h gross)* | **109h** *(+6h res = 115h)* | **101h** *(incl. 6h reserve)* | **Realistic ~15-day target for 100% Mandatory Tier 1 + Stabilization.** |
| **Track B — Optional Tier 2 (`TP-024`–`TP-030`)** | **Post-M1 Only** *(Buffer / Opt. D11–D13)* | **0–21h** *(contingency)* | **26h** *(8.7h/d)* | **16–22h** *(trimmed)* | **Contingency-funded only.** Full Track B + Tier 1 + Track C totals **127h** (right-sized) to **141h** (raw) — requires either trimming/dropping Track B (§6) or extending schedule by **+3 to +5 working days** if full Tier 2 is mandated. |

### 1.2 Dependency & Critical Path Audit
- **Critical Path (Tier 1):** `TP-001` → `TP-002` → `TP-003` (Tier 1 schema) → `TP-004` (Pricing) → `TP-006` (Capture) → `TP-007` (Demo Exec) → `TP-008` (Seeder) → `TP-009` (Phase 1 Gate) → `TP-010` (Analytics) → `TP-011` → `TP-012` → `TP-015` → `TP-016` (Phase 2 Gate) → `TP-017` → `TP-018`/`TP-021`/`TP-022` → `TP-023` (**Milestone M1**).
- **Dependency Corrections Applied:**
  1. `TP-010` and `TP-014` now explicitly depend on **`TP-009`** (Phase 1 Backend Verification Gate) rather than bypassing it via `TP-008`, preventing broken decimal/privacy invariants from propagating into Phase 2.
  2. `TP-030` (Tier 2 UI) is explicitly scoped **conditionally** to whichever Track B backend tickets (`TP-024`–`TP-029`) remain active after M1, so dropping `TP-029` or `TP-028` cleanly shrinks `TP-030`.
  3. `TP-031` (`NFR-001` benchmark) and `TP-032` (Playwright E2E) depend solely on **`TP-023` (M1)** — never blocked by Tier 2 deferral.

---

## 2. Mandatory Tier 1 Deliverables (Zero Silent Removals)

Every `Must` requirement in BRD v1.2 remains **100% intact** and mandatory in Track A (`TP-001`–`TP-023`). Nothing is silently removed:

- **BRD Functional Requirements (`Must`):** `FR-001`, `FR-002`, `FR-003`, `FR-004`, `FR-005`, `FR-006`, `FR-007`, `FR-008`, `FR-009`, `FR-010`, `FR-011`, `FR-012`, `FR-013`, `FR-016`, `FR-017`, `FR-018`, `FR-020`, `FR-021`, `FR-022`, `FR-023` (20 mandatory FRs).
- **BRD User Stories (`Must`):** `US-001`, `US-002`, `US-003`, `US-004`, `US-005`, `US-006`, `US-007`, `US-008`, `US-016` (9 mandatory stories).
- **Database & Migrations (`DATABASE_DESIGN.md`):** Alembic `001_tier1_core` creating all **8 Tier 1 tables** (`pricing_catalog_versions`, `usage_records`, `optimization_policies`, `optimization_recommendations`, `evaluation_prompt_fixtures`, `evaluation_runs`, `evaluation_sample_results`, `evaluation_human_ratings`) with all `CHECK` invariants and 4 composite `usage_records` indexes.
- **API Endpoints (`API_IMPLEMENTATION_SPEC.md`):** 2 system/meta endpoints (`/health`, `/api/v1/meta/capabilities`) + **17 mandatory Tier 1 endpoints** across Demo Execution/Seed, Pricing Catalog, Analytics/Usage, Optimization/Recommendations/What-If, and 4-Tier Evaluations.
- **Frontend Views:** `ProvenanceContext` + un-dismissible `ProvenanceBanner` & `DataQualityStrip` + **5 Tier 1 pages** (`DashboardPage`, `DemoConsolePage`, `PricingCatalogPage`, `RecommendationsPage`, `EvaluationPage`).
- **Demo Scenarios:** `DEMO-01`, `DEMO-02` (core attribution, edge cases & provenance switching), `DEMO-03` (core prompt bloat & What-If assumptions), and `DEMO-04` (quality rejection & 4-tier labeling) running with **zero paid LLM API credentials**.

---

## 3. Minimum Viable Tier 1 Acceptance Criteria (Milestone M1 Hard Gate)

Tier 1 is complete — and eligible to either enter Track B (if days remain) or proceed directly to Track C stabilization — **if and only if** all criteria below pass (full test assertions in [TEST_STRATEGY.md](file:///c:/Projects/AntiGravity/tokenpilot/docs/design/TEST_STRATEGY.md#L121-L137)):

1. **Zero Paid-API End-to-End Spine (`NFR-005`, `NFR-008`):** Unassisted UI walkthrough executes `DEMO-01`, `DEMO-02` (core), `DEMO-03` (core), and `DEMO-04` locally with `ENABLE_LIVE_PROVIDER=false` and empty `LIVE_PROVIDER_API_KEY`.
2. **Zero Provenance Leakage (`TKPI-02 = 0`):** Mixed-provenance API integration suite passes with 0 cross-source violations across every dashboard, usage drill-down, recommendation, and evaluation endpoint (including parent-joined child sample/rating queries and explicit empty state on `LIVE_PROVIDER`).
3. **Exact 8-Decimal Financial Accuracy (`TKPI-03 = 0.00000000`):** Golden 1,000-request fixture suite matches independent `Decimal` calculations with `0.00000000` USD variance; `PARTIAL_ESTIMATED`/`UNPRICED`/`UNKNOWN_USAGE` never zero-fill or enter primary spend totals; future-dated pricing versions never alter earlier costs.
4. **Metadata-Only Privacy Default (`NFR-004`, `NFR-010`):** Zero raw prompt/response columns on `usage_records`; `ALLOW_RAW_USAGE_PAYLOADS=false`; zero prompt text in `structlog` logs; `is_synthetic_only=TRUE` enforced on evaluation fixtures.
5. **100% Explainability & Confidence Fidelity (`TKPI-06 = 100%`):** Both `FR-016` rules fire deterministically; all 6 `FR-017` elements present; 3-factor $(N, C, D)$ confidence matrix and `< 90%` `LOW` cap pass boundary tests.
6. **Strict 4-Tier Evaluation & Epistemic Disclosures (`FR-023`, `NFR-006`):** Orthogonal `telemetry_source` + `execution_source` + `human_review_tier` enforced; mutually exclusive simulated vs. live approval columns enforced; un-dismissible Provenance, Estimated Cost, Data Quality, and Simulation Disclosure banners verified in Vitest + Playwright.
7. **Complete Capture (`TKPI-01 = 100%`) & Clean Static Checks:** `ruff`, `mypy`, `npm run typecheck`, `pytest` (unit + PostgreSQL integration), and `vitest` all green with 0 errors.

---

## 4. Tasks That Can Be Simplified Without Compromising Requirements

The following pragmatic simplifications save **~14–16 engineering hours** inside Tier 1 and Track C while preserving **100% of mandatory BRD requirements, database invariants, and API contracts**:

| Ticket(s) | Safe Simplification | Est. Time Saved | BRD Requirements Preserved (Zero Compromise) |
| :--- | :--- | :---: | :--- |
| **`TP-008`** (Historical Seeder) | Generate the deterministic minimum valid benchmark fixture (**25,000 rows** — lower bound of `NFR-001`'s 25k–50k spec) using direct batched SQLAlchemy Core `INSERT` with pre-computed `PricingCostEngine` math rather than row-by-row HTTP calls. | ~2h | `FR-002`, `FR-008`, `NFR-001` (25k–50k fixture), `DEMO-02`, `DEMO-03` |
| **`TP-011`** (Policies) | Keep `GET/PUT /api/v1/optimization/policies` in the backend API + seeded defaults, and skip building a separate frontend Policy Editor page in Tier 1 (policies are inspected/edited via OpenAPI `/docs` if needed). | ~1h | `FR-016`, `US-006`, `DEMO-01`, `DEMO-03` |
| **`TP-018`** (Dashboard UI) | Use **2 focused Recharts charts** (Daily Spend Area/Line + 5-Dimension Horizontal Bar) plus clean Tailwind KPI cards and a standard paginated HTML table — no custom design system, chart zoom plugins, or client-side pivot builders. | ~2h | `FR-012`, `FR-013`, `BKPI-01a/b`, `BKPI-02`, `NFR-006`, `NFR-008` |
| **`TP-019` & `TP-020`** (Demo Console & Pricing UI) | Implement single-page clean form + JSON/table result panels (no multi-step wizards, bulk CSV pricing upload, or inline chart previews). | ~2h | `FR-001`, `FR-002`, `FR-009`, `FR-011`, `US-001`, `US-003` |
| **`TP-021`** (Recommendations & What-If UI) | Use accordion/expandable recommendation cards + clean numeric/select What-If inputs (no interactive drag sliders or multi-scenario comparison matrix). | ~1.5h | `FR-016`–`FR-018`, `TKPI-06`, `US-006`, `DEMO-03` |
| **`TP-022`** (Evaluation Workspace UI) | Use a clean two-column side-by-side output grid with Pass/Fail proxy chips and inline `Pass`/`Borderline`/`Fail` radio buttons (no rich text diff engines or custom rubric builder UI). | ~2h | `FR-020`–`FR-023`, `BKPI-05`, `BKPI-06`, `US-007`, `US-008`, `DEMO-04` |
| **`TP-032`** (Playwright E2E) | Author 1 concise end-to-end smoke spec per required Demo scenario (`DEMO-01`–`04`, + `DEMO-05` if built) verifying critical flows and banners; rely on fast `pytest` + `Vitest` for exhaustive edge cases instead of slow browser permutation suites. | ~1.5h | `NFR-005`, `NFR-008`, `DEMO-01`–`DEMO-05` |
| **Schema & Boilerplate (`TP-001`, `TP-002`, `TP-017`)** | Consolidate frontend TypeScript API DTOs into a single shared `src/api/types.ts` file mirroring FastAPI Pydantic v2 schemas; avoid unnecessary abstract factory boilerplate. | ~2h | `NFR-006`, `NFR-007`, `NFR-012` |

**Total Safe Savings:** **~14 hours** — bringing Track A (Tier 1) from 95h down to **~81h** without removing a single mandatory BRD requirement.

---

## 5. Dedicated Testing, Benchmarking & Stabilization Time Allocation

Testing and stabilization are explicitly protected and MUST NOT be sacrificed to squeeze in Tier 2 features:

| Activity | Ticket(s) | Planned Window | Dedicated Hours | Purpose |
| :--- | :--- | :---: | :---: | :--- |
| **Phase 1 Invariant Suite** (`TKPI-01`, `TKPI-03`, Privacy, Future Pricing) | `TP-009` | End of Phase 1 | 2h | Blocks Phase 2 until financial math & privacy invariants pass on PostgreSQL 16. |
| **Preliminary `NFR-001` Index Timing Check** (`EXPLAIN ANALYZE` on 25k rows) | Embedded in `TP-010` | Mid Phase 2 | 1h *(incl. in `TP-010`)* | Early detection of slow multi-filter queries before frontend starts. |
| **Phase 2 Provenance & Eval Suite** (`TKPI-02`, `TKPI-06`, 4-Tier Checks) | `TP-016` | End of Phase 2 | 4h | Proves 0 cross-provenance leakage (including parent-joined eval children). |
| **Milestone M1 Tier 1 Gate Verification** (Vitest + Unassisted `DEMO-01`–`04`) | `TP-023` | End of Tier 1 | 4h | Hard pass/fail exit gate before any Tier 2 work is permitted. |
| **Tier 2 Guardrail Integration Suite** *(Only if Track B built)* | `TP-027` | Post-M1 *(Opt.)* | 3h *(Opt.)* | Verifies `TKPI-05 = 100%`, HTTP `429` `ZERO_BLOCKED`, batch trip, fallback, scope isolation. |
| **Formal `NFR-001` / `TKPI-04` Benchmark Execution** | `TP-031` | Day 14 | 4h | 100+1,000 capture runs + 10+100 randomized dashboard queries; records hardware profile & nearest-rank p95. |
| **Playwright E2E Smoke Suite** | `TP-032` | Day 14 | 4h *(2.5h simplified)* | Headless browser verification of `DEMO-01`–`04` (+ `DEMO-05` if built). |
| **Security, Privacy, Disclosure Audit & Clean-Start Verification** | `TP-033`, `TP-034`, `TP-035` | Day 15 | 6h | Secret scan, zero-raw-payload audit, clean `docker compose` startup, 15-min demo rehearsal. |
| **Protected Defect-Remediation & Stabilization Reserve** | **Reserved Buffer** | **Days 14–15** | **6–8h** | Dedicated fix time for M1/E2E/benchmark defects; funded ahead of all Tier 2 work. |

- **Total Mandatory Testing & Stabilization Allocation (Tier 1 + Track C):** **24h explicit test/verification tickets + 6–8h protected defect reserve = 30–32 hours (~28–30% of effective 15-day capacity)**, plus 3h if Tier 2 is built.

---

## 6. Ordered Tier 2 Drop Sequence & Contingency Triggers

If Tier 1 (`TP-001`–`TP-023`) slips past **Day 10** or defects threaten the **Days 14–15** stabilization window, Tier 2 (`Should`) items MUST be dropped in the exact reverse-value order below — **never** by cutting Tier 1 requirements or Track C testing:

| Drop Order | Dropped Scope | Ticket(s) Affected | Hours Reclaimed | Impact on BRD & Demos |
| :---: | :--- | :--- | :---: | :--- |
| **Drop 1 *(First)*** | **Recommendation Lifecycle Dispositions (`FR-019`) & Evaluation Immutability Lock (`FR-024`)** + corresponding UI controls in `TP-030` | `TP-029`, part of `TP-030` | **~4.5h** | Zero impact on `DEMO-01`–`05` core flows (`US-014` deferred to Phase 2). |
| **Drop 2** | **Provenance-Stamped CSV/JSON Attribution Export (`FR-015`)** + export button in `TP-030` | `TP-028`, part of `TP-030` | **~4.0h** | `DEMO-02` core attribution/provenance still passes 100%; optional export step (`US-013`) deferred. |
| **Drop 3** | **Dedicated `BudgetsGuardrailsPage` Polish** (replace full page with minimal budget/alert table + guardrail event badge on `DemoConsolePage`) | Part of `TP-030` | **~3.0h** | `DEMO-05` remains demonstrable via UI + OpenAPI without bespoke dashboard polish. |
| **Drop 4** | **`FALLBACK_MODEL` Routing Branch of Demo Circuit Breaker** (retain `BLOCK` / `ZERO_BLOCKED` HTTP `429` + sequential batch interception) | Part of `TP-026`, `TP-027` | **~2.5h** | Preserves `FR-028` compliance (*"blocking it with `blocked_by_policy` or routing to a configured fallback model"*) and `DEMO-05` / `TKPI-05 = 100%`. |
| **Drop 5 *(Full Tier 2 Deferral)*** | **Defer All Remaining Track B Budgets, Alerts & Demo Circuit Breaker (`FR-025`, `FR-026`, `FR-028`)** | `TP-024`–`TP-030` (All Track B) | **26.0h total** | Triggered automatically if **Milestone M1 (`TP-023`) passes after End of Day 11**. Protects 100% of Mandatory Tier 1 + Days 14–15 stabilization/benchmarking (`NFR-005` confirms Tier 2 never blocks Tier 1 completion). |

### 6.1 Checkpoint Governance & Schedule Contingency Triggers

| Checkpoint | Target Timing | Green Condition | Triggered Contingency Action If Behind |
| :--- | :--- | :--- | :--- |
| **CP-1: Phase 1 Gate (`TP-009`)** | End of Day 4 *(latest)* | `001_tier1_core`, Pricing (`TKPI-03`), Capture, Demo Exec & Seeder green. | If > 0.5 day late: immediately pre-authorize **Drop 1 & Drop 2** (`TP-029`, `TP-028`) to protect Tier 1 + `DEMO-05`. |
| **CP-2: Phase 2 Gate (`TP-016`)** | End of Day 7 *(latest)* | Analytics, 2 Core Rules, 6-Element Recs (`TKPI-06`), 4-Tier Eval & `TKPI-02 = 0` green. | If > 1 day late: apply all **§4 Frontend Simplifications** and pre-authorize **Drop 1–4**; notify Sponsor that Tier 2 is at risk. |
| **CP-3: Milestone M1 (`TP-023`)** | Target Day 10 *(Hard Cutoff Day 11)* | All §3 Minimum Viable Tier 1 Acceptance Criteria & `DEMO-01`–`04` green. | - **Pass by Day 10:** Execute Track B (prioritizing `TP-024`–`TP-027` `DEMO-05` first; apply Drop 1–2 if needed).<br>- **Pass on Day 11:** Execute **Drop 1–4** (lean `DEMO-05` only if ≤ 1.5 days available) OR execute **Drop 5**.<br>- **Pass on Day 12+:** Execute **Drop 5** automatically; dedicate remaining days exclusively to Track C stabilization & `NFR-001` benchmarks. |
| **Sponsor Schedule Option** | Any Checkpoint Slip | Sponsor requires full Tier 2 (`DEMO-05` + Exports + Dispositions) in Phase 1 PoC. | Explicitly extend target horizon by **+3 to +5 working days** (18–20 working days total) rather than compressing Track C testing or compromising Tier 1 invariants. |

---

## 7. Track A — Tier 1 Mandatory Core MVP (`Must` — Target Days 1–10; Realistic Days 1–11)

### Phase 1: Foundation, Persistence, Demo Execution & Pricing Engine (Target Days 1–3; Realistic Days 1–4)

| Ticket | Title | Target Day(s) | Est. | Deps | BRD Refs | Definition of Done (Testable) |
| :--- | :--- | :---: | :---: | :--- | :--- | :--- |
| **`TP-001`** | Bootstrap FastAPI backend & PostgreSQL 16 local config | D1 | 3h | — | `NFR-010`, `NFR-011` | `backend/pyproject.toml`, `app/main.py`, `app/core/config.py`, `app/core/logging.py`, `/health`, `/api/v1/meta/capabilities` running locally against Docker PostgreSQL 16 with safe defaults (`ENABLE_LIVE_PROVIDER=false`, `ALLOW_RAW_USAGE_PAYLOADS=false`, `ENABLE_TIER2_GUARDRAILS=false`). |
| **`TP-002`** | Implement `ProvenanceGuard`, decimal utils & RFC 7807 error middleware | D1 | 3h | `TP-001` | `FR-003`, `FR-004`, `NFR-002`, `NFR-003`, `NFR-006`, `NFR-007` | `TelemetrySource` enum, `ProvenanceGuard` rejecting missing/invalid provenance with HTTP `422` RFC 7807 JSON, `QUANT_8` `ROUND_HALF_UP` helpers, `MetaEnvelope` builder, `X-Request-ID` middleware. |
| **`TP-003`** | Author Tier 1 SQLAlchemy models & Alembic migration `001_tier1_core` | D1–D2 | 5h | `TP-002` | `FR-005`, `FR-006`, `FR-009`–`FR-011`, `FR-023`, `NFR-001`, `NFR-004` | Migration creates all 8 Tier 1 tables (`DATABASE_DESIGN.md` §4.1) with `NUMERIC(18, 8)`, all named `CHECK` constraints, unique constraints, FKs, and 4 composite `usage_records` indexes. Clean `alembic upgrade head` & downgrade verified. |
| **`TP-004`** | Implement INSERT-only `PricingCostEngine` & `PricingRepository` + API | D2 | 5h | `TP-003` | `FR-009`, `FR-010`, `FR-011`, `NFR-007`, `TKPI-03`, `US-003` | `GET/POST /api/v1/pricing/versions`; effective-date lookup selecting greatest `effective_from <= T` (future-dated versions isolated); exact 8-decimal `ROUND_HALF_UP`; all 5 `cost_status` states; golden fixture test passes with `0.00000000` USD variance. |
| **`TP-005`** | Implement `AttributionService` (`unattributed`/`unknown_model` + `BKPI-01a/b`) | D2 | 3h | `TP-003` | `FR-006`, `FR-007`, `BKPI-01`, `US-004` | Missing organizational dims normalize to `'unattributed'`; missing model normalizes to `'unknown_model'` (`UNPRICED`); unit tests verify `BKPI-01a` (Request-Weighted across all records) and `BKPI-01b` (Spend-Weighted on `ESTIMATED` records + excluded counts). |
| **`TP-006`** | Implement metadata-only `TelemetryCaptureService` & `UsageRepository` | D2–D3 | 4h | `TP-004`, `TP-005` | `FR-003`, `FR-005`, `NFR-004`, `TKPI-01`, `US-001`, `US-016` | Normalizes `COMPLETE`/`PARTIAL`/`MISSING_TOKENS`, strips any raw prompt/response text, persists immutable `usage_records` row, enforces mandatory `telemetry_source` on every repository query. |
| **`TP-007`** | Implement `DemoExecutionEngine` (`ModelExecutionPort`) & Demo API | D3 | 4h | `TP-006` | `FR-001`, `FR-002`, `FR-005`, `FR-010`, `NFR-005`, `US-001` | Deterministic SHA-256 seeded simulator for Support, KM, and Ops; single (`201`) & sequential batch (`200`) on `POST /api/v1/demo/execute` returning `"guardrail": null` while Tier 2 inactive; `GET /api/v1/demo/workloads`; deterministic edge-case triggers. |
| **`TP-008`** | Build idempotent Reference Pricing, Policies & `HISTORICAL_DEMO_DATASET` Seeder | D3–D4 | 4h *(2h simplified)* | `TP-007` | `FR-002`, `FR-008`, `NFR-005`, `US-005`, `DEMO-02`, `DEMO-03` | `POST /api/v1/demo/seed` idempotently bulk-inserts reference pricing, default policies, and ≥ 25,000 reproducible 30-day `HISTORICAL_DEMO_DATASET` records (including intentional `unattributed`, `UNPRICED`, `PARTIAL_ESTIMATED`, `UNKNOWN_USAGE`, frontier over-provisioning on Support, and 15-chunk RAG bloat on KM). |
| **`TP-009`** | **Phase 1 Backend Verification Gate** (`TKPI-01`, `TKPI-03`, Privacy, Future Pricing) | D3–D4 | 2h | `TP-008` | `TKPI-01`, `TKPI-03`, `NFR-004`, `FR-011` | All Phase 1 `pytest` unit & PostgreSQL integration tests green; zero raw text in DB; future-dated pricing isolation verified. |

### Phase 2: Analytics, 2 Core Optimization Rules & 4-Tier Evaluation Backend (Target Days 4–6; Realistic Days 5–8)

| Ticket | Title | Target Day(s) | Est. | Deps | BRD Refs | Definition of Done (Testable) |
| :--- | :--- | :---: | :---: | :--- | :--- | :--- |
| **`TP-010`** | Implement `DashboardAnalyticsService` & `/api/v1/analytics/*` + `/usage-records` | D4–D5 | 6h | **`TP-009`** | `FR-004`, `FR-012`, `FR-013`, `BKPI-01`, `BKPI-02`, `NFR-001`, `US-002`, `US-005` | Overview (strictly `ESTIMATED` totals + separate `PARTIAL_ESTIMATED`/`UNPRICED`/`UNKNOWN_USAGE`/`unattributed` counts + aligned eligible `BKPI-02` & Eligibility Coverage), 5-dim breakdown, timeseries, paginated metadata drill-down; preliminary `EXPLAIN ANALYZE` 25k+ row timing check < 2.0 s. |
| **`TP-011`** | Implement `OptimizationDetectionEngine` (2 Core Rules + Policies API) | D5 | 5h | `TP-010` | `FR-016`, `NFR-009`, `US-006`, `DEMO-01`, `DEMO-03` | `GET/PUT /api/v1/optimization/policies`; `ModelTierPolicyRule` (task category + tier policy + volume/cost share; never claims short output proves quality) & `PromptBloatRule` (PostgreSQL `PERCENTILE_CONT(0.90)` + `context_chunk_count`) implementing `OptimizationRule` protocol. |
| **`TP-012`** | Implement `RecommendationEngine` (6 Elements + 3-Factor Confidence Matrix) | D5–D6 | 5h | `TP-011` | `FR-017`, `TKPI-06`, `US-006` | `POST /api/v1/recommendations/analyze`, `GET /api/v1/recommendations`, `/{id}`; enforces all 6 explainability fields (`TKPI-06 = 100%`) and deterministic 3-factor min-band confidence ($N, C, D$) capping at `LOW` with *Incomplete Data Warning* when $D < 90\%$. |
| **`TP-013`** | Implement Counterfactual "What-If" Cost Projection (`POST /recommendations/what-if`) | D6 | 3h | `TP-012` | `FR-018`, `US-006`, `DEMO-03` | Projects model-swap and input-token/chunk reductions strictly across `ESTIMATED` rows, returning explicit formula, *Projected Estimate — Unvalidated* label, and modeling assumptions (e.g., uniform tokens/chunk + unvalidated recall caveat). |
| **`TP-014`** | Implement Synthetic Prompt Fixtures & `EvaluationRepository` (Parent-Joined) | D6–D7 | 3h | **`TP-009`** | `FR-020`, `FR-023`, `NFR-004`, `US-007`, `US-016` | Seeds synthetic Support, KM, and Ops fixtures (`is_synthetic_only=TRUE`); `EvaluationRepository` enforces parent-joined `evaluation_runs.telemetry_source` scoping on all `evaluation_sample_results` and `evaluation_human_ratings` queries. |
| **`TP-015`** | Implement `EvaluationEngine` Side-by-Side Execution & 5 Deterministic Proxy Checks | D7 | 5h | `TP-014`, `TP-007` | `FR-020`, `FR-021`, `FR-023`, `BKPI-05`, `BKPI-06`, `US-007`, `DEMO-04` | `GET /api/v1/evaluations`, `/fixtures`, `/{run_id}`, `POST /api/v1/evaluations/run`; orthogonal `telemetry_source` + `execution_source` + `human_review_tier`; emits evaluation usage records under `execution_source` only; runs 5 proxy checks (deterministic 2/5 JSON schema fail on Ops lightweight candidate); computes aligned eligible `BKPI-05` + coverage. |
| **`TP-016`** | **Phase 2 Gate:** Human Rating Endpoint + Provenance/Invariant Suite (`TKPI-02`, `TKPI-06`) | D7–D8 | 4h | `TP-015` | `FR-022`, `FR-023`, `BKPI-06`, `TKPI-02`, `TKPI-06`, `US-008` | `POST /api/v1/evaluations/{run_id}/ratings` populates mutually exclusive `human_approval_rate_simulated_pct` (or `_live_pct`); mixed-provenance API suite proves `TKPI-02 = 0` across all endpoints including `/evaluations/*` and verifies `LIVE_PROVIDER` disabled by default (`422`). |

### Phase 3: Tier 1 Frontend SPA & Hard Milestone M1 Exit Gate (Target Days 7–10; Realistic Days 8–11)

| Ticket | Title | Target Day(s) | Est. | Deps | BRD Refs | Definition of Done (Testable) |
| :--- | :--- | :---: | :---: | :--- | :--- | :--- |
| **`TP-017`** | Bootstrap React 18 + TS + Vite + Tailwind SPA, `ProvenanceContext` & Disclosure Chrome | D8 | 4h *(3h simplified)* | `TP-016` | `FR-004`, `NFR-006`, `NFR-007`, `NFR-008`, `US-002` | Typed API client, provenance-keyed TanStack Query root, un-dismissible `ProvenanceBanner` (active `telemetry_source` + Estimated Cost Disclaimer), `DataQualityStrip`, string-safe `decimalFormat.ts` (zero float arithmetic). |
| **`TP-018`** | Build FinOps Overview Dashboard, Recharts Trends, 5-Dim Breakdown & Drill-Down | D8–D9 | 6h *(4h simplified)* | `TP-017` | `FR-012`, `FR-013`, `BKPI-01`, `BKPI-02`, `US-004`, `US-005`, `DEMO-02` | Overview KPI cards, `BKPI-01a/b` & eligible `BKPI-02` + coverage, 2 focused Recharts views (spend trend + 5-dim bar) with 8-decimal tooltips, 5-dim + date filter bar, metadata usage drill-down table, explicit empty state for `LIVE_PROVIDER`. |
| **`TP-019`** | Build Demo Mode Execution Console (`DemoConsolePage`) | D9 | 3h *(2h simplified)* | `TP-017` | `FR-001`, `FR-002`, `US-001`, `US-016`, `DEMO-01` | Workload selector (Support/KM/Ops), attribution form, single/batch trigger, edge-case testing toggle, instant display of returned metadata-only record & 8-decimal estimated cost. |
| **`TP-020`** | Build Append-Only Pricing Catalog UI (`PricingCatalogPage`) | D9 | 3h *(2h simplified)* | `TP-017` | `FR-009`, `FR-011`, `US-003` | View versioned standard input/output rates (including future-dated scheduled rates) and append a new effective-dated pricing version without editing past rows. |
| **`TP-021`** | Build Optimization Insights, 6-Element Cards & What-If Simulator (`RecommendationsPage`) | D10 | 5h *(3.5h simplified)* | `TP-017`, `TP-013` | `FR-016`–`FR-018`, `US-006`, `DEMO-01`, `DEMO-03` | Trigger analysis, browse recommendations, expand full 6-element card with 3-factor Confidence Matrix & *Incomplete Data Warning*, What-If form displaying formula and modeling assumptions, launch evaluation shortcut. |
| **`TP-022`** | Build 4-Tier Side-by-Side Evaluation & Human Rating Workspace (`EvaluationPage`) | D10–D11 | 6h *(4h simplified)* | `TP-017`, `TP-016` | `FR-020`–`FR-023`, `BKPI-05`, `BKPI-06`, `US-007`, `US-008`, `DEMO-01`, `DEMO-04` | Side-by-side baseline vs. candidate outputs, cost/latency delta (`BKPI-05`), separate Heuristic Quality Proxy badges vs. Human Rating form (`Pass`/`Borderline`/`Fail` + notes), un-dismissible 4-tier simulation disclosure banner (`FR-023`). |
| **`TP-023`** | **MILESTONE M1 — Tier 1 Mandatory Exit Gate Verification** | D10–D11 | 4h | `TP-018`–`TP-022` | `NFR-005`, `NFR-008`, `DEMO-01`–`DEMO-04` | All §3 Minimum Viable Tier 1 Acceptance Criteria & `TEST_STRATEGY.md` §9 gates green; unassisted walkthrough passes `DEMO-01`, `DEMO-02` (core), `DEMO-03` (core), and `DEMO-04` with zero paid API keys. **Hard Gate: Do not start Track B until M1 is green.** |

---

## 8. Track B — Tier 2 Optional High-Value Guardrails & Auditability (`Should` — Post-M1 Contingency Only)

> **Schedule Protection:** Execute Track B **only after `TP-023` (Milestone M1) passes** and only if Track C (Days 14–15 + 6h reserve) remains fully protected. Shed scope strictly in §6 Drop Order (`Drop 1 → Drop 5`).

| Ticket | Title | Drop Priority | Est. | Deps | BRD Refs | Definition of Done (Testable) |
| :--- | :--- | :---: | :---: | :--- | :--- | :--- |
| **`TP-024`** | Author Tier 2 Alembic migration `002_tier2_budgets_guardrails` & `BudgetRepository` | Drop 5 *(Last)* | 3h | `TP-023` | `FR-025`, `FR-026`, `FR-028` | Creates `budgets`, `budget_alerts`, `guardrail_events` (`DATABASE_DESIGN.md` §4.2) with composite provenance FKs (`uq_budget_id_provenance`, `uq_usage_id_provenance`), child FK index `idx_guardrail_budget_provenance (budget_id, telemetry_source)`, rate-card estimate columns (`post_request_estimated_cost`, `pre_post_estimate_delta_usd`, reserved `provider_reported_cost_usd`), and clean `upgrade head` / `downgrade 001` (removing all Tier 2 tables, constraints, and indexes). |
| **`TP-025`** | Implement Scoped Budgets, Multi-Threshold Soft Alerts & `BKPI-03` | Drop 5 *(Last)* | 4h | `TP-024` | `FR-025`, `FR-026`, `BKPI-03`, `US-009` | `GET/POST/PATCH /api/v1/budgets`, `GET /api/v1/budgets/alerts`; triggers 70%/90%/100% soft alerts with attribution context & computes Breach Lead Time + Breach Avoidance Rate. |
| **`TP-026`** | Implement Single-Node Pre-Request Demo Circuit Breaker (`ALLOWED`/`BLOCKED`/`FALLBACK_ROUTED`) | Drop 4 *(`FALLBACK`)* / Drop 5 *(`BLOCK`)* | 5h *(3h if `BLOCK`-only)* | `TP-025` | `FR-028`, `NFR-002`, `TKPI-05`, `US-010`, `DEMO-05` | Conditionally wired into `DemoExecutionEngine` when `ENABLE_TIER2_GUARDRAILS=true`: single-request `BLOCKED` persists `ZERO_BLOCKED` & returns HTTP `429` with `request_id` + `guardrail_result`; sequential batch (`count > 1`) checks each item and returns `200 OK` summary; `FALLBACK_ROUTED` *(Drop 4)* attributes & prices executed fallback model; logs `post_request_estimated_cost`, `pre_post_estimate_delta_usd` (`provider_reported_cost_usd=NULL`) & rate-card PoC-scope disclosure. |
| **`TP-027`** | Tier 2 Guardrail Integration Tests (`TKPI-05`, HTTP `429`, Batch Trip, Fallback, Provenance FKs) | Drop 5 *(Last)* | 3h | `TP-026` | `TKPI-05`, `FR-028`, `US-010` | Automated tests verify `100%` cap interception, `ZERO_BLOCKED` persistence on `429`, mid-batch cap trip on `count=10`, fallback pricing/attribution (if kept), `provider_reported_cost_usd IS NULL` DB check, composite provenance FK rejection on cross-source budget/usage inserts, and uninterrupted uncapped scopes. |
| **`TP-028`** | Implement Provenance-Stamped CSV/JSON Attribution Export | **Drop 2** | 3h | `TP-023` | `FR-015`, `US-013`, `DEMO-02` | `GET /api/v1/analytics/export` outputs full 8-decimal precision CSV/JSON with embedded `telemetry_source`, export UTC timestamp, filters, pricing version IDs, and estimated-cost disclaimer. |
| **`TP-029`** | Implement Recommendation Lifecycle Dispositions & Evaluation Immutability Lock | **Drop 1 *(First)*** | 3h | `TP-023` | `FR-019`, `FR-024`, `US-014` | `PATCH /api/v1/recommendations/{id}/disposition` & `POST /api/v1/evaluations/{id}/finalize` (`is_immutable=true`, HTTP `409` on subsequent rating edits). |
| **`TP-030`** | Build Tier 2 Frontend Controls (Scoped strictly to shipped Track B APIs) — **Milestone M2** | **Drop 3 *(Polish)*** / Drop 5 | 5h *(2h minimal)* | `TP-027` *(+ `TP-028`/`TP-029` if kept)* | `US-009`, `US-010`, `US-013`, `US-014`, `DEMO-05` | UI controls for whichever Track B endpoints shipped; `DEMO-05` passes end-to-end via UI. |

---

## 9. Track C — Protected Stabilization, Benchmarking & Demo Readiness (Days 14–15)

| Ticket | Title | Target Day(s) | Est. | Deps | BRD Refs | Definition of Done (Testable) |
| :--- | :--- | :---: | :---: | :--- | :--- | :--- |
| **`TP-031`** | Implement & Run `NFR-001` / `TKPI-04` Performance Benchmark Suite | D14 | 4h | `TP-023` | `NFR-001`, `TKPI-04`, `ASM-08` | `run_nfr001_benchmark.py` executes 100 warm-up + 1,000 sequential capture runs and 10 warm-up + 100 randomized dashboard queries (20 × 5 patterns) on 25k–50k rows, recording hardware profile and nearest-rank p95 results against PoC targets (< 25 ms / < 2.0 s). |
| **`TP-032`** | Implement Playwright E2E Smoke Suite (`DEMO-01`–`DEMO-04` + optional `DEMO-05`) | D14 | 4h *(2.5h simplified)* | `TP-023` *(M2 if built)* | `NFR-005`, `DEMO-01`–`DEMO-05` | Headless browser smoke suite passes with zero external API keys configured. |
| **`TP-033`** | Security, Privacy & Epistemic Disclosure Audit | D15 | 2h | `TP-032` | `NFR-004`, `NFR-006`, `NFR-010` | Secret scan = 0 hits; default metadata-only DB check = 0 raw prompt bodies; UI/API disclosure contract audit = 100% pass. |
| **`TP-034`** | Clean-Workstation Startup Verification Script (`scripts/verify_clean_start.ps1`) | D15 | 2h | `TP-032` | `NFR-011`, `NFR-005` | Fresh `docker compose up -d`, migrations, seed, backend, and frontend start cleanly from `.env.example` and pass smoke check. |
| **`TP-035`** | **MILESTONE M3 — Phase 1 PoC Sign-Off Package & Demo Rehearsal** | D15 | 2h | `TP-031`–`TP-034` | All Tier 1 (+ Tier 2 if built) | Benchmark report, test summary, and rehearsed 15-minute stakeholder walkthrough ready. |
| **Reserve** | **Protected Defect-Remediation & Stabilization Buffer** | D14–D15 | **6–8h** | — | Quality Protection | Dedicated buffer for resolving M1/E2E/benchmark defects; cannot be consumed by Tier 2 expansion. |

---

## 10. Track D — Tier 3 Explicitly Deferred Backlog (Unscheduled in 3-Week PoC)

| Deferred ID | Capability | BRD Ref | Architectural Seam Preserved |
| :--- | :--- | :--- | :--- |
| **`TP-D01`** | Spend & Token Anomaly Indicators | `FR-014`, `US-012` | `analytics_service.py` extension method + reserved `/api/v1/analytics/anomalies` |
| **`TP-D02`** | Non-Disruptive Policy Dry-Run Simulation | `FR-027`, `US-011` | `budget_guardrail_service.py` extension + reserved `/api/v1/guardrails/dry-run` |
| **`TP-D03`** | Lightweight Persona Focus Switcher | `FR-029`, `US-015` | Frontend navigation filter state only |
| **`TP-D04`** | Optional Live-Provider Execution & Live-Model Human Evaluation | `FR-031`, `US-017` | `ModelExecutionPort` (`LiveProviderAdapter`, disabled via `ENABLE_LIVE_PROVIDER=false`) + orthogonal `evaluation_runs.execution_source` |
| **`TP-D05`** | Secondary Optimization Rules (Normalized-Fingerprint Duplicates & Retry Waste) | `FR-032`, `US-018` | `OptimizationRule` protocol + nullable `usage_records.prompt_fingerprint` & `retry_attempt` columns |
