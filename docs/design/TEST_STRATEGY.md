# Test & Verification Strategy — TokenPilot

**Document ID:** TDS-TP-008  
**Phase:** Phase 3 — Technical Design & Repository Preparation  
**Authoritative BRD:** [BUSINESS_REQUIREMENTS.md](file:///c:/Projects/AntiGravity/tokenpilot/docs/BUSINESS_REQUIREMENTS.md) (Version 1.2 — *Draft — Pending Stakeholder Sign-Off*)  
**Frozen Architecture Baseline:** `docs/architecture/` (*Approved, Frozen Implementation Baseline*)  
**Date:** 2026-12-28  
**Status:** Ready for Implementation Gate Review *(Verification blueprint only — zero test code generated in Phase 3)*

---

## 1. Purpose & Reuse Boundary

This strategy establishes the verification architecture, invariant test matrices, benchmark methodology, and Milestone Exit Gates for Phase 4 implementation, aligning `ADR-006` in [TECHNOLOGY_DECISIONS.md](file:///c:/Projects/AntiGravity/tokenpilot/docs/architecture/TECHNOLOGY_DECISIONS.md) with all BRD KPIs (`BKPI-01`–`BKPI-06`, `TKPI-01`–`TKPI-06`), `NFR-001`–`NFR-012`, and `DEMO-01`–`DEMO-05`.

- **No Duplication:** Local command invocations (`pytest`, `ruff`, `mypy`, `vitest`, `playwright`, benchmark CLI) remain canonical in [LOCAL_DEV_AND_TESTING_GUIDE.md](file:///c:/Projects/AntiGravity/tokenpilot/docs/design/LOCAL_DEV_AND_TESTING_GUIDE.md#L79-L115); endpoint acceptance criteria are cross-referenced from [API_IMPLEMENTATION_SPEC.md](file:///c:/Projects/AntiGravity/tokenpilot/docs/design/API_IMPLEMENTATION_SPEC.md#L168-L179).

---

## 2. Test Pyramid & Verification Layers

| Layer | Tools (`ADR-006`) | Target Path | Database / Isolation Policy | Primary Invariants Verified |
| :--- | :--- | :--- | :--- | :--- |
| **1. Backend Unit Tests** | `pytest` | `backend/tests/unit/` | Pure Python + in-memory repository fakes (fast, zero I/O). | 8-decimal `ROUND_HALF_UP` math, 5 `cost_status` transitions, attribution fallback normalization, 3-factor confidence matrix boundaries, 5 heuristic proxy checks, deterministic simulator repeatability, pre-request budget math. |
| **2. Backend Integration & DB Invariant Tests** | `pytest` + PostgreSQL 16 test DB | `backend/tests/integration/` | Real PostgreSQL 16 (mandatory for `NUMERIC(18, 8)` SQL `SUM()`, `PERCENTILE_CONT`, and `CHECK` constraints; **never** SQLite for financial/constraint tests per `ADR-003`). Transactional rollback or per-module clean DB reset. | Relational `CHECK` constraint rejection tests, INSERT-only pricing & future-date isolation, parent-joined child evaluation queries, `TKPI-01`, `TKPI-02`, `TKPI-03`, `TKPI-05`, `TKPI-06`. |
| **3. API Contract Tests** | `pytest` + `httpx` (`TestClient`) | `backend/tests/integration/test_api_*.py` | Full FastAPI app + PostgreSQL 16 test DB. | OpenAPI schema conformance, mandatory `MetaEnvelope` & epistemic disclosures, RFC 7807 error codes (`400`/`404`/`409`/`422`/`429`), exact 8-decimal string JSON serialization, pagination/filter/sort allow-lists. |
| **4. Frontend Component & State Tests** | `Vitest` + React Testing Library | `frontend/tests/unit/` | Mocked typed API responses via Vitest mocks. | Un-dismissible `ProvenanceBanner`, `DataQualityStrip`, 4-tier evaluation disclosure banners (`FR-023`), string-safe `decimalFormat.ts` (zero float rounding bugs), `ProvenanceContext` TanStack Query cache-key isolation on source switch. |
| **5. End-to-End Demo Smoke Tests** | `Playwright` | `frontend/tests/e2e/` | Full local stack (PostgreSQL 16 + Uvicorn + Vite) with **zero paid API keys**. | Unassisted browser walkthrough of `DEMO-01`, `DEMO-02` (core), `DEMO-03` (core), `DEMO-04` (Tier 1 gate), plus `DEMO-05` (Tier 2 optional gate). |
| **6. Performance Benchmark** | Python benchmark harness | `backend/tests/benchmarks/run_nfr001_benchmark.py` | Local PostgreSQL 16 seeded with 25,000–50,000 `HISTORICAL_DEMO_DATASET` rows. | `NFR-001` / `TKPI-04` nearest-rank p95 capture overhead (< 25 ms target) and dashboard query latency (< 2.0 s target). |

---

## 3. Financial Calculation Accuracy Verification (`FR-009`–`FR-011`, `NFR-007`, `TKPI-03`)

1. **Golden Reference Fixture Suite (`TKPI-03 = 0.00000000` USD):**
   - Execute 1,000+ synthetic fractional-cent requests spanning boundary rounding cases (e.g., midpoint `.000000005` verifying `ROUND_HALF_UP` → `.00000001`, very small 1-token calls, large 128k-token calls, zero-token calls).
   - Compare every per-record `estimated_input_cost`, `estimated_output_cost`, `estimated_total_cost` and the PostgreSQL `SUM(estimated_total_cost)` aggregate against an independent pure-Python `decimal.Decimal` golden fixture. Mandatory pass criterion: **0.00000000 USD variance**.
2. **All 5 `cost_status` Accounting States & Negative DB `CHECK` Tests:**
   - Positive tests verify every row in the `usage_completeness` × `cost_status` matrix (`DATABASE_DESIGN.md` §4.1.2).
   - Negative PostgreSQL integration tests attempt raw SQL `INSERT` of illegal combinations (e.g., `PARTIAL_ESTIMATED` with non-null `estimated_total_cost`, `UNPRICED` with `estimated_total_cost = 0.00000000`, `ZERO_BLOCKED` with non-zero tokens) and assert PostgreSQL raises `CheckViolation`.
3. **Complete-Spend & Unit-Cost Exclusion Integrity (`FR-010`, `FR-012`, `BKPI-02`, `BKPI-05`):**
   - Seed a controlled provenance slice containing known `ESTIMATED`, `PARTIAL_ESTIMATED`, `UNPRICED`, `UNKNOWN_USAGE`, and `ZERO_BLOCKED` records.
   - Assert `total_estimated_spend_usd` sums **strictly** `ESTIMATED` (+ `ZERO_BLOCKED` at `0`); `PARTIAL_ESTIMATED` appears solely in `partial_estimated_count` and `partial_estimated_lower_bound_usd`; `BKPI-02` divides strictly over `success + COMPLETE + ESTIMATED` and reports exact `eligibility_coverage_pct`.
4. **Pricing Immutability & Future-Dated Isolation (`FR-011`):**
   - Insert rate $R_1$ (`effective_from = T0`), capture request at `T1 > T0` (priced at $R_1$).
   - Insert future rate $R_2$ (`effective_from = T3 > T2`), capture request at `T2` → assert request at `T2` still selects $R_1$ (future rate ignored) and historical request at `T1` retains original `pricing_version_id` and cost.
   - Capture request for model having *only* a future rate (`effective_from > T`) → assert `cost_status = 'UNPRICED'` and `estimated_total_cost IS NULL`.
   - Attempt duplicate `(provider_model, effective_from)` → assert HTTP `409 PRICING_VERSION_DUPLICATE`.
5. **Guardrail Rate-Card Terminology & Cost Basis Separation (`FR-028`, Tier 2):**
   - Verify `ALLOWED` events persist exact 8-decimal `pre_request_estimated_cost`, `post_request_estimated_cost`, `pre_post_estimate_delta_usd = post_request_estimated_cost - pre_request_estimated_cost`, and `provider_reported_cost_usd IS NULL`.
   - Verify `BLOCKED` events persist `post_request_estimated_cost = 0.00000000`, `pre_post_estimate_delta_usd IS NULL`, and `provider_reported_cost_usd IS NULL`; `FALLBACK_ROUTED` persists fallback-model `post_request_estimated_cost`, `pre_post_estimate_delta_usd IS NULL`, and `provider_reported_cost_usd IS NULL`.
   - **Negative PostgreSQL `CHECK` Test (`ck_guardrail_provider_cost_live_only`):** Attempt raw SQL `INSERT` into `guardrail_events` with `telemetry_source = 'DETERMINISTIC_SIMULATION'` and non-null `provider_reported_cost_usd` → assert PostgreSQL raises `CheckViolation`.
   - **Frontend Disclosure Test (Vitest):** Assert Tier 2 guardrail views label values as *Pre-Request Estimated Cost*, *Post-Request Estimated Cost*, and *Pre/Post Estimate Delta (Rate-Card Basis)* (never *"Actual Cost"*) and render `guardrail_scope_notice`.

---

## 4. Provenance Isolation & Leakage Prevention (`FR-003`, `FR-004`, `NFR-003`, `TKPI-02`)

### 4.1 Mixed-Provenance Audit Matrix (`test_tkpi02_zero_leakage.py`)
Populate a single PostgreSQL test database simultaneously with distinct, recognizable sentinel values across all three provenance scopes:
- `DETERMINISTIC_SIMULATION`: spend `$11.11000000`, app `SimApp`, 1 recommendation, 1 evaluation run + samples + ratings, *(Tier 2)* 1 budget/alert/guardrail event.
- `HISTORICAL_DEMO_DATASET`: spend `$222.22000000`, app `HistApp`, 1 recommendation, 1 evaluation run (`execution_source = DETERMINISTIC_SIMULATION`) + samples + ratings, *(Tier 2)* 1 budget/alert.
- `LIVE_PROVIDER`: initially **0 records** (verifying empty-state behavior), then seeded with `$3333.33000000`, app `LiveApp` in a second phase.

| Assertion | Pass Criterion (`TKPI-02 = 0`) |
| :--- | :--- |
| Omitted or invalid `telemetry_source` (including `"ALL"` or comma-list) on every scoped endpoint | Returns HTTP `422 PROVENANCE_REQUIRED`; 0 records returned. |
| Dashboard overview, breakdown, timeseries, usage drill-down, recommendations, evaluations, budgets, alerts, guardrail events, export queried per single source | Every response contains **only** the queried source's sentinel totals/records and exact `meta.telemetry_source`. |
| Empty `LIVE_PROVIDER` query | Returns `200 OK` with `$0.00000000` / empty lists — never falls back to demo data (`US-002` AC3). |
| Cross-source direct ID lookup (`GET /recommendations/{hist_id}?telemetry_source=DETERMINISTIC_SIMULATION`, `GET /evaluations/{hist_run_id}?telemetry_source=DETERMINISTIC_SIMULATION`, `POST /evaluations/{hist_run_id}/ratings?telemetry_source=DETERMINISTIC_SIMULATION`) | Returns HTTP `404` (verifies parent-joined child-record isolation). |
| Evaluation run over `HISTORICAL_DEMO_DATASET` recommendation | Emits any capture rows in `usage_records` under `execution_source` (`DETERMINISTIC_SIMULATION`), **never** mutating `HISTORICAL_DEMO_DATASET` usage totals. |
| Frontend `ProvenanceContext` unit test | Switching provenance updates TanStack Query keys immediately and displays zero stale totals from the prior source. |

### 4.2 Cross-Table Provenance Integrity Tests (PostgreSQL Composite FKs & Service-Enforced Invariants)
Per [DATABASE_DESIGN.md](file:///c:/Projects/AntiGravity/tokenpilot/docs/design/DATABASE_DESIGN.md#L400-L413), automated PostgreSQL integration tests MUST explicitly verify both DB-enforced composite foreign keys and service-enforced invariants via negative test cases:

| Test Case | Target Relationship | Test Action | Mandatory Expected Outcome |
| :--- | :--- | :--- | :--- |
| **`PROV-FK-01`** *(Tier 1)* | `evaluation_runs → optimization_recommendations` | Attempt SQL `INSERT` of `evaluation_runs` referencing a `HISTORICAL_DEMO_DATASET` `recommendation_id` with `telemetry_source = 'DETERMINISTIC_SIMULATION'`. | PostgreSQL raises `ForeignKeyViolation` (`23503`) via `fk_eval_rec_provenance`. |
| **`PROV-FK-02`** *(Tier 1)* | `evaluation_runs` standalone (`MATCH SIMPLE`) | Insert `evaluation_runs` with `recommendation_id = NULL`, `telemetry_source = 'DETERMINISTIC_SIMULATION'`, `execution_source = 'DETERMINISTIC_SIMULATION'`. | Insert **succeeds** (`MATCH SIMPLE` skips composite FK when `recommendation_id IS NULL`; `ck_eval_standalone_provenance` holds). |
| **`PROV-FK-03`** *(Tier 2)* | `budget_alerts → budgets` | Attempt SQL `INSERT` of `budget_alerts` referencing a `HISTORICAL_DEMO_DATASET` `budget_id` with `telemetry_source = 'DETERMINISTIC_SIMULATION'`. | PostgreSQL raises `ForeignKeyViolation` (`23503`) via `fk_alert_budget_provenance`. |
| **`PROV-FK-04`** *(Tier 2)* | `guardrail_events → budgets` | Attempt SQL `INSERT` of `guardrail_events` referencing a `HISTORICAL_DEMO_DATASET` `budget_id` with `telemetry_source = 'DETERMINISTIC_SIMULATION'`; also verify `idx_guardrail_budget_provenance (budget_id, telemetry_source)` exists after `002` upgrade and is removed on `downgrade 001`. | PostgreSQL raises `ForeignKeyViolation` (`23503`) via `fk_guardrail_budget_provenance`; migration `002` upgrade/downgrade index lifecycle passes cleanly. |
| **`PROV-FK-05`** *(Tier 2)* | `guardrail_events → usage_records` | Attempt SQL `INSERT` of `guardrail_events` (`telemetry_source = 'DETERMINISTIC_SIMULATION'`) referencing a `HISTORICAL_DEMO_DATASET` `usage_records.request_id`. | PostgreSQL raises `ForeignKeyViolation` (`23503`) via `fk_guardrail_usage_provenance`. |
| **`PROV-SVC-01`** *(Tier 1 Negative)* | `evaluation_human_ratings` grandchild `human_review_tier` *(service-enforced)* | Call `EvaluationRepository` / `EvaluationService` attempting to persist a rating with `human_review_tier = 'LIVE_MODEL_REVIEW'` against a `SIMULATED_OUTPUT_REVIEW` parent run (or using a `sample_result_id` belonging to a different `telemetry_source`). | Service/repository rejects request (`404`/`422`) with **0** rows committed; persisted ratings always match parent `evaluation_runs.human_review_tier`. |
| **`PROV-SVC-02`** *(Tier 1 Negative)* | `evaluation_runs` → emitted `usage_records` *(service-enforced)* | Execute `POST /api/v1/evaluations/run` with `telemetry_source = 'HISTORICAL_DEMO_DATASET'` and `execution_source = 'DETERMINISTIC_SIMULATION'`. | Assert `HISTORICAL_DEMO_DATASET` `usage_records` count and total estimated spend remain **strictly unchanged**; emitted capture rows carry `usage_records.telemetry_source = 'DETERMINISTIC_SIMULATION'` only. |

---

## 5. Privacy & Metadata-Only Validation (`FR-005`, `NFR-004`, `NFR-010`, `DEC-08`)

1. **Schema & Persistence Inspection:** Query PostgreSQL `information_schema.columns` for `usage_records` in automated test and assert zero columns matching `*prompt*text*`, `*response*`, `*payload*`, or `*body*` exist (`prompt_fingerprint` is verified `NULL` across all Tier 1 rows).
2. **Capture API Rejection Test:** Send synthetic prompt/response fields to `POST /api/v1/demo/execute` and assert Pydantic `extra="forbid"` rejects them (`422`) and zero raw text reaches PostgreSQL.
3. **Structured Logging Hygiene (`ADR-007`):** Capture `structlog` JSON output during Demo execution, evaluation, and error paths; assert zero raw prompt strings, zero `LIVE_PROVIDER_API_KEY` values, and zero database passwords appear in logs.
4. **Opt-In Synthetic Evaluation Controls (`US-016`):**
   - Assert PostgreSQL `CHECK (is_synthetic_only = TRUE)` rejects any attempt to insert `is_synthetic_only = FALSE` into `evaluation_prompt_fixtures`.
   - Assert `POST /api/v1/evaluations/run` rejects calls unless `synthetic_data_acknowledged = true`.
   - Assert Frontend `EvaluationPage` renders the synthetic-data-only warning banner.
5. **Safe Defaults & Secret Hygiene (`NFR-010`):** Assert `GET /api/v1/meta/capabilities` reports `allow_raw_usage_payloads: false` and `live_provider_enabled: false`; assert `POST /api/v1/evaluations/run` with `execution_source = "LIVE_PROVIDER"` returns `422 LIVE_PROVIDER_DISABLED`; run repo-wide secret pattern scan before M1/M3 (0 hits).

---

## 6. Demo Mode Reproducibility Verification (`FR-001`, `FR-002`, `FR-008`, `NFR-005`)

1. **Zero Paid-API & Zero-Network Guarantee:** Execute full backend + Playwright test suites with `ENABLE_LIVE_PROVIDER=false`, `LIVE_PROVIDER_API_KEY=""`, and outbound HTTP client calls mocked/blocked to fail on any external host; verify 100% pass.
2. **Deterministic Simulation Repeatability (`US-001` AC3):** Execute identical `POST /api/v1/demo/execute` requests across two clean DB runs; assert exact equality of `input_tokens`, `output_tokens`, `latency_ms`, `pricing_version_id`, and `estimated_total_cost`.
3. **Idempotent Historical Seed Reproducibility (`FR-008`):**
   - Run `POST /api/v1/demo/seed` twice sequentially (`reset_existing=false`) → assert identical row count (zero duplication).
   - Reset DB and re-seed → assert identical aggregate spend, `BKPI-01a/b`, `BKPI-02`, and generated `FR-016` recommendations across runs.
4. **Playwright E2E Demo Smoke Specs (`frontend/tests/e2e/`):**
   - `demo01.spec.ts` *(Tier 1)*: Execute Support batch → inspect `DETERMINISTIC_SIMULATION` dashboard → open Model-Tier Over-Provisioning card → run side-by-side eval & submit simulated human `Pass` rating.
   - `demo02.spec.ts` *(Tier 1 core + Tier 2 export)*: Load `HISTORICAL_DEMO_DATASET` → filter 5 dims → verify `unattributed` & `UNPRICED` warnings → switch to `DETERMINISTIC_SIMULATION` & `LIVE_PROVIDER` empty state.
   - `demo03.spec.ts` *(Tier 1)*: Inspect KM `policy_qa` prompt bloat → open 6-element card → run What-If 15→5 chunk projection & verify modeling-assumption disclosures.
   - `demo04.spec.ts` *(Tier 1)*: Run Ops `invoice_extraction` evaluation → verify 2/5 heuristic JSON schema failures → record simulated human `Fail` on 3rd sample → confirm 4-tier banners.
   - `demo05.spec.ts` *(Tier 2 optional)*: Configure Demo hard cap → trigger 70%/90% alerts → trigger `429` `ZERO_BLOCKED` block & verify uncapped scope succeeds.

---

## 7. Evaluation & Recommendation Validation (`FR-016`–`FR-023`, `TKPI-06`)

### 7.1 Optimization Detection & 6-Element Contract
- **`ModelTierPolicyRule`:** Verify triggers when `model_tier > policy.max_allowed_model_tier` AND volume/cost-share thresholds met; verify negative test where a slice has short output tokens *within* allowed tier produces **0** false-positive recommendations.
- **`PromptBloatRule`:** Verify PostgreSQL `PERCENTILE_CONT(0.90)` calculation and `context_chunk_count` enrichment trigger strictly when `p90_input_tokens > max_p90_input_tokens` using metadata only.
- **6-Element Completeness (`TKPI-06 = 100%`):** Schema assertion on every generated recommendation verifying all 6 non-empty fields, *Projected Estimate — Unvalidated* label, `telemetry_source` qualifier, and evidence-only confidence scope disclaimer.

### 7.2 Deterministic 3-Factor Signal Confidence Matrix Boundary Tests (`FR-017`)
Unit tests must cover exact boundary values across all 3 factors ($N$, $C$, $D$):

| Test Case | Sample Size $N$ | Consistency $C$ (%) | Completeness $D$ (%) | Expected Band | Expected `incomplete_data_warning` |
| :--- | :---: | :---: | :---: | :---: | :--- |
| All High boundary | `100` | `80.00` | `98.00` | `HIGH` | `null` |
| $N$ drops to Medium | `99` | `95.00` | `99.50` | `MEDIUM` | `null` |
| $N$ Medium lower edge | `25` | `85.00` | `98.50` | `MEDIUM` | `null` |
| $N$ drops to Low | `24` | `100.00` | `100.00` | `LOW` | `null` |
| $C$ drops to Medium | `250` | `79.99` | `99.00` | `MEDIUM` | `null` |
| $C$ drops to Low | `250` | `49.99` | `99.00` | `LOW` | `null` |
| $D$ drops to Medium | `500` | `90.00` | `97.99` | `MEDIUM` | `null` |
| $D$ Medium lower edge | `500` | `90.00` | `90.00` | `MEDIUM` | `null` |
| **$D$ Hard-Cap Trigger** | `500` | `100.00` | `89.99` | **`LOW`** | **Non-null warning with exact excluded counts** |

### 7.3 4-Tier Evaluation & Heuristic Proxy Validation
- **5 Heuristic Proxy Checks (`FR-021`):** Dedicated unit tests for pass and fail cases of `JsonSchemaCheck`, `RequiredFieldsKeywordsCheck`, `LengthBoundsCheck`, `ErrorFreeCheck`, and `LatencySlaCheck`; integration test verifying Ops `invoice_extraction` synthetic lightweight candidate deterministically fails 2/5 JSON schema checks (`DEMO-04`).
- **4-Tier Evidence & Mutual-Exclusion Integrity (`FR-023`, `BKPI-06`):**
  - Negative PostgreSQL test asserting `CHECK` violation if `SIMULATED_OUTPUT_REVIEW` sets non-null `human_approval_rate_live_pct` (or `LIVE_MODEL_REVIEW` sets non-null `human_approval_rate_simulated_pct`).
  - Frontend Vitest assertion verifying `EvaluationPage` renders separate sections/badges for (1) Deterministic Simulation Results, (2) Heuristic Quality Proxy Pass Rate, and (3) Human Evaluation of Simulated Outputs—always displaying the disclosure that simulated outputs do **not** prove real LLM semantic quality.

---

## 8. Performance Benchmark Protocol (`NFR-001`, `TKPI-04`, `ASM-08`)

> **PoC Target Disclaimer:** Thresholds below are Phase 1 PoC performance targets measured on a standard local workstation, **not** formal production SLA guarantees.

- **Environment Baseline:** Single local developer workstation (≥ 4 CPU cores, ≥ 16 GB RAM, local SSD, single-user run with no background load generators); `run_nfr001_benchmark.py` captures and logs OS, CPU core count, RAM, PostgreSQL version, and seeded row count alongside results.
- **Nearest-Rank p95 Formula:** `sorted_samples[math.ceil(0.95 * N) - 1]` (zero interpolation ambiguity).
- **Benchmark 1 — Capture & Costing Overhead (`N = 1,000`):**
  - 100 warm-up simulated requests (discarded) → 1,000 sequential measured requests via `DemoExecutionEngine` / `POST /api/v1/demo/execute`.
  - Metric: `overhead_ms = total_duration_ms - simulated_inference_duration_ms`.
  - **PoC Target:** `< 25 ms` nearest-rank p95.
- **Benchmark 2 — Dashboard Query Latency (`N = 100` over 25,000–50,000 seeded rows):**
  - Seed `HISTORICAL_DEMO_DATASET` with ≥ 25,000 records (target 25k–50k).
  - 5 representative query patterns: (1) Overview KPIs & disclosures, (2) 5-dimension filtered breakdown, (3) Paginated attribution drill-down, (4) Provenance scope switch, (5) Optimization summary / `PERCENTILE_CONT` scan.
  - 10 warm-up queries (discarded) → **100 timed executions** (20 repetitions × 5 patterns in deterministic randomized order).
  - **PoC Target:** `< 2.0 s` nearest-rank p95 per pattern and overall.
- **Early Risk Mitigation:** Run a preliminary 5-pattern timing check on Day 5 immediately after `TP-010` (`EXPLAIN ANALYZE` confirming index usage on all 4 composite `usage_records` indexes) rather than waiting until Day 14 (`TP-031`).

---

## 9. Tier 1 Exit Criteria (Milestone M1 Hard Gate)

Tier 2 work (`TP-024`–`TP-030`) MUST NOT begin until **every** Tier 1 Exit Criterion below passes:

| Gate # | Criterion | Verification Method | Required Result |
| :---: | :--- | :--- | :--- |
| **M1-1** | **Static Quality & Types** | `ruff check`, `mypy app`, `npm run typecheck`, `npm run lint` | 0 errors |
| **M1-2** | **Telemetry Capture Completeness (`TKPI-01`)** | `pytest tests/integration/test_capture_outcomes_and_privacy.py` | `100%` captured across all outcomes |
| **M1-3** | **Zero Provenance Leakage (`TKPI-02`)** | `pytest tests/integration/test_tkpi02_zero_leakage.py` (`PROV-FK-01`/`02`, `PROV-SVC-01`/`02`) + Vitest `ProvenanceContext` | **`0` cross-source violations** (composite FK `fk_eval_rec_provenance`, parent-joined eval children, grandchild tier check, & empty `LIVE_PROVIDER` all verified) |
| **M1-4** | **Exact 8-Decimal Financial Parity (`TKPI-03`)** | `pytest tests/integration/test_tkpi03_decimal_and_edge_cases.py` + `test_pricing_immutability_and_future_dates.py` | **`0.00000000` USD variance**; all 5 `cost_status` & `CHECK` invariants pass; future-dated pricing isolated |
| **M1-5** | **Privacy & Metadata-Only Default (`NFR-004`, `NFR-010`)** | Schema audit + capture rejection test + log/secret scan + `GET /meta/capabilities` | 0 raw prompt columns/bodies; `allow_raw_usage_payloads=false`; `live_provider_enabled=false`; 0 secrets |
| **M1-6** | **Recommendation Explainability & Confidence (`TKPI-06`)** | `pytest tests/integration/test_confidence_matrix_and_tkpi06.py` | **`100%`** 6-element completeness; 3-factor $(N, C, D)$ boundary matrix & `< 90%` cap green |
| **M1-7** | **4-Tier Evaluation & Epistemic Disclosures (`FR-023`, `NFR-006`)** | `pytest tests/integration/test_4tier_provenance_and_disclosures.py` + Vitest UI disclosure tests | Mutual-exclusion DB checks green; all UI banners (Provenance, Estimated Cost, Data Quality, 4-Tier Simulation) verified |
| **M1-8** | **Zero-Paid-API Tier 1 Demo Walkthrough (`NFR-005`, `NFR-008`)** | Unassisted UI walkthrough + Playwright specs `demo01`–`demo04` | `DEMO-01`, `DEMO-02` (core), `DEMO-03` (core), `DEMO-04` pass end-to-end with zero paid API keys (`guardrail: null`) |

### Optional Milestone M2 (Tier 2 Gate — Post-M1 Only) & Milestone M3 (PoC Sign-Off)
- **M2 (Only if Tier 2 built):** `TKPI-05 = 100%` (`test_circuit_breaker_429_batch_fallback.py`: HTTP `429` persisted `ZERO_BLOCKED`, batch `200 OK` mid-batch trip, `FALLBACK_ROUTED` attribution/pricing, `post_request_estimated_cost` / `pre_post_estimate_delta_usd` / `provider_reported_cost_usd IS NULL` checks, `PROV-FK-03`/`04`/`05` composite provenance FK rejection, scope isolation), `BKPI-03` alert timing, provenance export header verification (if `TP-028` kept), evaluation immutability `409` (if `TP-029` kept), and `demo05.spec.ts` green.
- **M3 (PoC Sign-Off Readiness):** M1 green (+ M2 if built), `run_nfr001_benchmark.py` executed and documented (`TKPI-04`), clean-workstation startup script (`scripts/verify_clean_start.ps1`) passes from `.env.example`, and 15-minute stakeholder demo rehearsed.
