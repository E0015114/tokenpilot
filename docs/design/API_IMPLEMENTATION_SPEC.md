# API Implementation Specification — TokenPilot

**Document ID:** TDS-TP-007  
**Phase:** Phase 3 — Technical Design & Repository Preparation  
**Authoritative BRD:** [BUSINESS_REQUIREMENTS.md](file:///c:/Projects/AntiGravity/tokenpilot/docs/BUSINESS_REQUIREMENTS.md) (Version 1.2 — *Draft — Pending Stakeholder Sign-Off*)  
**Frozen Architecture Baseline:** `docs/architecture/` (*Approved, Frozen Implementation Baseline*)  
**Protocol:** REST / JSON over HTTP (FastAPI + Pydantic v2, OpenAPI 3.1)  
**Date:** 2026-12-28  
**Status:** Ready for Implementation Gate Review *(Implementation contract only — zero FastAPI routers or endpoint code created in Phase 3)*

---

## 1. Purpose & Reuse Boundary

This document defines the endpoint-by-endpoint implementation contract for Phase 4 backend development (`backend/app/api/v1/` and `backend/app/schemas/`), bridging the frozen contracts in [API_DESIGN.md](file:///c:/Projects/AntiGravity/tokenpilot/docs/architecture/API_DESIGN.md) and module interfaces in [COMPONENT_DESIGN.md](file:///c:/Projects/AntiGravity/tokenpilot/docs/architecture/COMPONENT_DESIGN.md).

- **No Duplication:** Illustrative full JSON payload examples remain canonical in [API_DESIGN.md](file:///c:/Projects/AntiGravity/tokenpilot/docs/architecture/API_DESIGN.md#L101-L426); canonical enum values and deterministic formulas remain in [TECHNICAL_DESIGN_SPEC.md](file:///c:/Projects/AntiGravity/tokenpilot/docs/design/TECHNICAL_DESIGN_SPEC.md).

---

## 2. Cross-Cutting Contract Standards

### 2.1 Common Response Envelope (`schemas/common.py`)
Every `/api/v1/*` operational/analytical response (except `/health`, `/api/v1/meta/capabilities`, and raw CSV file downloads) wraps its payload in `ApiResponse[T]`:
- `meta: MetaEnvelope`
  - `telemetry_source: TelemetrySource | None` *(non-null on every provenance-scoped endpoint; `None` only on global catalog/policy/fixture endpoints)*
  - `provenance_segregated: Literal[True]`
  - `cost_basis_disclaimer: str` = `"Estimated inference cost based on configured versioned rate card — not reconciled vendor invoices."`
  - `metadata_only_captured: bool` *(present on capture/execution endpoints; always `true` in Phase 1)*
  - `request_id: UUID` *(mirrors `X-Request-ID` HTTP response header)*
- `data: T`
- `pagination: PaginationMeta | None` *(present on paginated list endpoints)*

### 2.2 Monetary & Numeric Serialization (`NFR-007`)
- All `Decimal` cost fields serialize as **exact 8-decimal JSON strings** (`"0.00730000"`) using Pydantic `PlainSerializer` (`format(v, ".8f")`) so JavaScript/JSON parsers never introduce IEEE-754 float drift.
- Missing/inapplicable costs (`PARTIAL_ESTIMATED.estimated_total_cost`, `UNPRICED`, `UNKNOWN_USAGE`, `human_approval_rate_live_pct` during simulated reviews) serialize strictly as JSON `null`.

### 2.3 Pagination, Filtering & Sorting Standard
| Parameter | Type | Default | Bounds / Rules | Applies To |
| :--- | :--- | :--- | :--- | :--- |
| `page` | `int` | `1` | `>= 1` (`422` otherwise) | `/usage-records`, `/recommendations`, `/evaluations`, `/budgets/alerts`, `/guardrails/events` |
| `page_size` | `int` | `50` | `1 <= page_size <= 200` (`422` otherwise) | Same paginated list endpoints |
| `start_at`, `end_at` | ISO-8601 `TIMESTAMPTZ` (UTC) | `NULL` (unbounded) | If both provided, `start_at <= end_at` (else HTTP `400 INVALID_FILTER_RANGE`) | `/analytics/*`, `/usage-records`, `/guardrails/events` |
| `sort_by` | `str` (strict enum allow-list) | Endpoint-specific | Never interpolated raw into SQL; invalid value returns `422 VALIDATION_ERROR` | Paginated list & breakdown endpoints |
| `sort_order` | `'asc' \| 'desc'` | `'desc'` | Case-sensitive allow-list | Paginated list & breakdown endpoints |

`PaginationMeta` fields: `page: int`, `page_size: int`, `total_items: int`, `total_pages: int`, `has_next: bool`, `has_prev: bool`.

---

## 3. Provenance Parameter Matrix (`FR-003`, `FR-004`, `TKPI-02`)

| Endpoint Group | `telemetry_source` Supply Mechanism | Default Allowed? | Enforcement Rule |
| :--- | :--- | :--- | :--- |
| `POST /api/v1/demo/execute` | Server-assigned (`DETERMINISTIC_SIMULATION`) | N/A (immutable) | Rejects any caller attempt to spoof `LIVE_PROVIDER` or `HISTORICAL_DEMO_DATASET`. |
| `POST /api/v1/demo/seed` | Server-assigned (`HISTORICAL_DEMO_DATASET`) | N/A (immutable) | Always tags seeded historical records `HISTORICAL_DEMO_DATASET`. |
| `GET /api/v1/analytics/*`, `GET /api/v1/usage-records` | **Required query param** `?telemetry_source=...` | **No** (`422` if omitted) | Single enum value only; no `"ALL"` or comma-separated list. |
| `POST /api/v1/recommendations/analyze`, `POST /what-if` | **Required body field** `telemetry_source` | **No** (`422` if omitted) | Detection & counterfactuals run strictly within one provenance scope. |
| `GET /api/v1/recommendations`, `/{id}`, `PATCH /{id}/disposition` | **Required query param** `?telemetry_source=...` | **No** (`422` if omitted) | `/{id}` returns `404` if record exists under a different provenance scope (prevents cross-source leakage). |
| `GET /api/v1/evaluations`, `/{run_id}`, `POST /{run_id}/ratings`, `POST /{run_id}/finalize` | **Required query param** `?telemetry_source=...` | **No** (`422` if omitted) | Scopes parent `evaluation_runs` AND parent-joined child tables (`evaluation_sample_results`, `evaluation_human_ratings`); returns `404` on mismatch. |
| `POST /api/v1/evaluations/run` | **Required body fields:** `telemetry_source` + `execution_source` | `execution_source` defaults to `DETERMINISTIC_SIMULATION`; `telemetry_source` has **no default** | If `recommendation_id` is supplied, `telemetry_source` MUST match `recommendation.telemetry_source` (else `422 PROVENANCE_MISMATCH`); if standalone, `telemetry_source` MUST equal `execution_source`. Any emitted `usage_records` use `execution_source`. |
| `GET/POST/PATCH /api/v1/budgets*`, `GET /api/v1/guardrails/events` *(Tier 2)* | **Required query param** (reads) or **required body field** (creates) | **No** (`422` if omitted) | Budgets, alerts, and guardrail events bind strictly to one provenance scope; hard caps allowed only on `DETERMINISTIC_SIMULATION`. |
| Global Config (`/health`, `/meta/capabilities`, `/demo/workloads`, `/pricing/versions`, `/optimization/policies`, `/evaluations/fixtures`) | Not provenance-scoped | N/A | Shared reference data / system metadata. |

---

## 4. Endpoint-by-Endpoint Implementation Specification

### 4.1 System & Metadata (`Tier 1 Must`)

| Method & Path | Request Schema / Query Params | Success Response & Status | Validation & Error Codes |
| :--- | :--- | :--- | :--- |
| `GET /health` | None | `200 OK` — `HealthResponse` (`status: "ok"`, `db_connected: bool`, `timestamp_utc`) | `500 INTERNAL_ERROR` if DB ping fails (never leaks DSN). |
| `GET /api/v1/meta/capabilities` | None | `200 OK` — `CapabilitiesResponse` (`api_version: "v1"`, `allow_raw_usage_payloads: false`, `tier2_guardrails_enabled: bool`, `live_provider_enabled: false`, `supported_telemetry_sources: [...]`) | Read-only from `Settings`. |

### 4.2 Demo Mode Execution & Seeding (`Tier 1 Must` — `api/v1/demo.py`)

| Method & Path | Request Schema / Params | Success Response & Status | Validation Rules & Error Codes |
| :--- | :--- | :--- | :--- |
| `GET /api/v1/demo/workloads` | None | `200 OK` — `ApiResponse[list[DemoWorkloadDTO]]` (Support, KM, Ops profiles + default attribution & task category) | None. |
| `POST /api/v1/demo/execute` | Body: `DemoExecuteRequest` (`workload_code`, `count: int = 1`, optional 5 dims, `task_category`, `context_chunk_count`, `simulate_edge_case`) | - `count = 1` allowed/fallback: **`201 Created`** `ApiResponse[DemoExecutionData]` (`guardrail: null` when Tier 2 disabled; populated for `ALLOWED`/`FALLBACK_ROUTED`).<br>- `count > 1`: **`200 OK`** `ApiResponse[DemoBatchExecutionData]` (`total_requested`, `executed_count`, `fallback_count`, `blocked_count`, `items[]`). | - `count` ∈ `[1, 100]` (`422 VALIDATION_ERROR`).<br>- Rejects unknown `workload_code` (`422`) and rejects any `prompt_text`/`response_text` fields (`extra="forbid"` enforces `DEC-08`).<br>- Single-request (`count = 1`) Tier 2 `BLOCK` returns **`429 Too Many Requests`** (`DEMO_BUDGET_CAP_EXCEEDED`, RFC 7807 + persisted `request_id` & `guardrail_result` per `API_DESIGN.md` §3.1.2). |
| `POST /api/v1/demo/seed` | Optional body: `DemoSeedRequest` (`reset_existing: bool = false`, `target_record_count: int = 25000`) | **`200 OK`** — `ApiResponse[DemoSeedResult]` (`pricing_versions_seeded`, `policies_seeded`, `fixtures_seeded`, `historical_records_seeded`, `idempotent_noop: bool`) | `target_record_count` ∈ `[1000, 50000]` (`422`). Idempotent: calling twice with `reset_existing=false` does not duplicate rows. |

### 4.3 Versioned Pricing Catalog (`Tier 1 Must` — `api/v1/pricing.py`)

| Method & Path | Request Schema / Params | Success Response & Status | Validation Rules & Error Codes |
| :--- | :--- | :--- | :--- |
| `GET /api/v1/pricing/versions` | Query: `provider_model?`, `active_only: bool = false`, `effective_at?: datetime` | **`200 OK`** — `ApiResponse[list[PricingVersionDTO]]` (sorted by `provider_model ASC, effective_from DESC`) | `active_only=true` resolves latest version with `effective_from <= effective_at` (defaults to `now()`). `effective_at` must be valid ISO-8601 UTC (`422`). |
| `POST /api/v1/pricing/versions` | Body: `CreatePricingVersionRequest` (`provider_model`, `model_tier`, `input_rate_per_1m`, `output_rate_per_1m`, `effective_from`, `currency = "USD"`, `extension_rates_json?`) | **`201 Created`** — `ApiResponse[PricingVersionDTO]` | - Rates `>= 0` (`Decimal`, max 8 decimals), `currency == "USD"` (`422`).<br>- Future `effective_from` permitted (isolated from earlier timestamps).<br>- Duplicate `(provider_model, effective_from)` returns **`409 PRICING_VERSION_DUPLICATE`**. |

### 4.4 FinOps Dashboard, Usage Drill-Down & Export (`Tier 1 Must`; Export `Tier 2 Should` — `api/v1/analytics.py`)

| Method & Path | Request Schema / Params | Success Response & Status | Filtering, Sorting & Error Codes |
| :--- | :--- | :--- | :--- |
| `GET /api/v1/analytics/overview` | Required query: `telemetry_source`. Optional filters: `application`, `department_team`, `environment`, `provider_model`, `use_case`, `start_at`, `end_at`. | **`200 OK`** — `ApiResponse[OverviewAnalyticsDTO]` (`totals`, `unit_economics_bkpi_02`, `attribution_coverage_bkpi_01`, `data_quality_disclosures`) | Strictly sums `cost_status = 'ESTIMATED'` (+ `ZERO_BLOCKED` at `0`). Excludes `PARTIAL_ESTIMATED`/`UNPRICED`/`UNKNOWN_USAGE` from primary totals and discloses them separately. Missing provenance → `422`; `start_at > end_at` → `400 INVALID_FILTER_RANGE`. |
| `GET /api/v1/analytics/breakdown` | Required query: `telemetry_source`, `group_by` (`application` \| `department_team` \| `environment` \| `provider_model` \| `use_case`). Optional 5-dim + date filters, `sort_by` (`estimated_spend_usd` \| `request_count` \| `total_tokens` \| `eligible_unit_cost_usd`, default `estimated_spend_usd`), `sort_order`. | **`200 OK`** — `ApiResponse[BreakdownDTO]` (`group_by`, `buckets[]` with spend, tokens, avg latency, eligible unit cost, eligibility coverage) | Invalid `group_by` or `sort_by` → `422`. Empty provenance scope returns `200 OK` with `buckets: []` (zero fallback to demo data). |
| `GET /api/v1/analytics/timeseries` | Required query: `telemetry_source`. Optional `granularity` (`day` \| `hour`, default `day`), 5-dim + date filters. | **`200 OK`** — `ApiResponse[TimeSeriesDTO]` (`granularity`, `points[]` ordered `bucket_utc ASC`) | `granularity` allow-list (`422`); `start_at > end_at` → `400`. |
| `GET /api/v1/usage-records` | Required query: `telemetry_source`. Optional filters: 5 dims, `start_at`, `end_at`, `cost_status`, `execution_status`, `usage_completeness`. Pagination: `page`, `page_size`. Sorting: `sort_by` (`occurred_at` \| `estimated_total_cost` \| `total_tokens` \| `latency_ms`, default `occurred_at`), `sort_order`. | **`200 OK`** — `ApiResponse[list[UsageRecordDTO]]` + `PaginationMeta` | Metadata-only fields only (zero prompt/response keys in schema). Missing provenance → `422`. |
| `GET /api/v1/analytics/export` *(Tier 2 Should)* | Required query: `telemetry_source`, `format` (`csv` \| `json`). Optional 5-dim + date filters. | **`200 OK`** — `text/csv` (with `#` metadata comment header rows) or `application/json` (`ExportReportDTO`) with `Content-Disposition: attachment` | Embeds `telemetry_source`, `exported_at_utc`, applied filters, `pricing_version_ids[]`, full 8-decimal precision, and `cost_basis_disclaimer`. Invalid `format` → `422`. |

### 4.5 Optimization Policies & Explainable Recommendations (`Tier 1 Must`; Lifecycle `Tier 2 Should` — `api/v1/recommendations.py`)

| Method & Path | Request Schema / Params | Success Response & Status | Validation Rules & Error Codes |
| :--- | :--- | :--- | :--- |
| `GET /api/v1/optimization/policies` | Optional query: `rule_code`, `is_active` | **`200 OK`** — `ApiResponse[list[OptimizationPolicyDTO]]` | None. |
| `PUT /api/v1/optimization/policies/{policy_id}` | Path: `policy_id: UUID`. Body: `UpdatePolicyRequest` (`max_allowed_model_tier?`, `max_p90_input_tokens?`, `min_sample_size`, `min_cost_share_pct`, `is_active`) | **`200 OK`** — `ApiResponse[OptimizationPolicyDTO]` | `min_sample_size >= 1`, `0 <= min_cost_share_pct <= 100`, rule-specific threshold non-null (`422`); missing ID → `404 POLICY_NOT_FOUND`. |
| `POST /api/v1/recommendations/analyze` | Body: `AnalyzeRecommendationsRequest` (`telemetry_source`, `window_days: int = 30`) | **`200 OK`** — `ApiResponse[AnalyzeResultDTO]` (`generated_count`, `recommendations[]`) | `window_days` ∈ `[1, 365]` (`422`). Executes strictly `ModelTierPolicyRule` & `PromptBloatRule` within `telemetry_source`. Every returned card guarantees all 6 `FR-017` elements (`TKPI-06 = 100%`). |
| `GET /api/v1/recommendations` | Required query: `telemetry_source`. Optional: `status`, `rule_code`, `confidence_level`, `page`, `page_size`, `sort_by` (`projected_cost_delta_usd` \| `created_at` \| `sample_size_n`, default `created_at`), `sort_order`. | **`200 OK`** — `ApiResponse[list[RecommendationSummaryDTO]]` + `PaginationMeta` | Missing provenance or invalid enum filter → `422`. |
| `GET /api/v1/recommendations/{id}` | Path: `id: UUID`. Required query: `telemetry_source`. | **`200 OK`** — `ApiResponse[RecommendationDetailDTO]` (all 6 explainability elements + 3-factor confidence breakdown + sample `request_id`s) | Returns `404 RECOMMENDATION_NOT_FOUND` if ID does not exist or belongs to another `telemetry_source`. |
| `POST /api/v1/recommendations/what-if` | Body: `WhatIfRequest` (`telemetry_source`, `recommendation_id?` OR attribution slice filters, `candidate_provider_model?`, `target_input_token_reduction_pct?`, `target_context_chunks?`, `window_days = 30`) | **`200 OK`** — `ApiResponse[WhatIfProjectionDTO]` (`label: "Projected Estimate — Unvalidated"`, `formula`, `modeling_assumptions[]`, `baseline_estimated_spend_usd`, `projected_candidate_spend_usd`, `projected_delta_usd`, `projected_delta_pct`, `eligible_record_count`) | Must specify at least one parameter change (`candidate_provider_model`, `target_input_token_reduction_pct` ∈ `(0, 95]`, or `target_context_chunks >= 1`) else `422`. Unpriced candidate model → `422 CANDIDATE_MODEL_UNPRICED`. |
| `PATCH /api/v1/recommendations/{id}/disposition` *(Tier 2 Should)* | Path: `id: UUID`. Required query: `telemetry_source`. Body: `UpdateDispositionRequest` (`status`, `rationale`, `linked_evaluation_run_id?`) | **`200 OK`** — `ApiResponse[RecommendationDetailDTO]` | Non-empty `rationale` required (`422`); invalid transition → `400 INVALID_DISPOSITION_TRANSITION`; cross-source ID → `404`. |

### 4.6 Quality-Aware 4-Tier Evaluation Workspace (`Tier 1 Must`; Lock `Tier 2 Should` — `api/v1/evaluations.py`)

| Method & Path | Request Schema / Params | Success Response & Status | Validation Rules & Error Codes |
| :--- | :--- | :--- | :--- |
| `GET /api/v1/evaluations` | Required query: `telemetry_source`. Optional: `execution_source`, `recommendation_id`, `page`, `page_size`, `sort_by` (`created_at`, default), `sort_order`. | **`200 OK`** — `ApiResponse[list[EvaluationRunSummaryDTO]]` + `PaginationMeta` | Missing provenance → `422`. |
| `GET /api/v1/evaluations/fixtures` | Optional query: `use_case`, `application` | **`200 OK`** — `ApiResponse[list[EvaluationFixtureDTO]]` (all items carry `is_synthetic_only: true` + synthetic-data warning) | None. |
| `POST /api/v1/evaluations/run` | Body: `RunEvaluationRequest` (`telemetry_source`, `execution_source = "DETERMINISTIC_SIMULATION"`, `recommendation_id?`, `use_case`, `baseline_provider_model`, `candidate_provider_model`, `baseline_context_chunks?`, `candidate_context_chunks?`, `fixture_ids?`, `synthetic_data_acknowledged: Literal[True]`) | **`201 Created`** — `ApiResponse[EvaluationRunDetailDTO]` (includes `evidence_tiers`, `cost_comparison_bkpi_05`, `quality_metrics_bkpi_06`, `samples[]`) | - `synthetic_data_acknowledged` MUST be `true` (`422`).<br>- `execution_source == "LIVE_PROVIDER"` when `ENABLE_LIVE_PROVIDER=false` → **`422 LIVE_PROVIDER_DISABLED`**.<br>- `recommendation_id` provenance mismatch → `422 PROVENANCE_MISMATCH`.<br>- Standalone run where `telemetry_source != execution_source` → `422 PROVENANCE_MISMATCH`.<br>- Emits evaluation usage records strictly under `execution_source`. |
| `GET /api/v1/evaluations/{run_id}` | Path: `run_id: UUID`. Required query: `telemetry_source`. | **`200 OK`** — `ApiResponse[EvaluationRunDetailDTO]` | Parent-joined child sample & rating retrieval; returns `404 EVALUATION_NOT_FOUND` on ID or provenance mismatch. |
| `POST /api/v1/evaluations/{run_id}/ratings` | Path: `run_id: UUID`. Required query: `telemetry_source`. Body: `SubmitHumanRatingRequest` (`sample_result_id`, `reviewer_role`, `rating_verdict` [`Pass`\|`Borderline`\|`Fail`], `criteria_scores_json?`, `reviewer_notes?`) | **`201 Created`** — `ApiResponse[EvaluationRunDetailDTO]` (updated mutually exclusive `human_approval_rate_simulated_pct` or `_live_pct`) | - Verifies `sample_result_id` belongs to `(run_id, telemetry_source)` (else `404`).<br>- If `is_immutable == true` → **`409 EVALUATION_IMMUTABLE`**.<br>- Automatically tags `human_review_tier` from parent run. |
| `POST /api/v1/evaluations/{run_id}/finalize` *(Tier 2 Should)* | Path: `run_id: UUID`. Required query: `telemetry_source`. Body: `FinalizeEvaluationRequest` (`verdict`) | **`200 OK`** — `ApiResponse[EvaluationRunDetailDTO]` (`is_immutable: true`) | If already finalized → `409 EVALUATION_IMMUTABLE`; cross-source or missing → `404`. |

### 4.7 Budgets, Soft Alerts & Demo Circuit Breaker (`Tier 2 Should — Optional Post-M1` — `api/v1/budgets.py`)

| Method & Path | Request Schema / Params | Success Response & Status | Validation Rules & Error Codes |
| :--- | :--- | :--- | :--- |
| `GET /api/v1/budgets` | Required query: `telemetry_source`. Optional: `is_active`. | **`200 OK`** — `ApiResponse[list[BudgetStatusDTO]]` (config + live period `recorded_spend_usd` + `utilization_pct`) | Missing provenance → `422`. |
| `POST /api/v1/budgets` | Body: `CreateBudgetRequest` (`telemetry_source`, `period_type`, optional scope dims, `limit_usd`, `warning_threshold_pct = 70`, `critical_threshold_pct = 90`, `hard_cap_enabled = false`, `hard_cap_action?`, `fallback_provider_model?`, `max_output_tokens_bound = 512`) | **`201 Created`** — `ApiResponse[BudgetStatusDTO]` | - `limit_usd > 0`; `0 < warning < critical <= 100` (`422`).<br>- `hard_cap_enabled=true` requires `telemetry_source == "DETERMINISTIC_SIMULATION"` and valid `hard_cap_action` (+ `fallback_provider_model` if `FALLBACK_MODEL`), else `422 INVALID_GUARDRAIL_CONFIG`. |
| `PATCH /api/v1/budgets/{budget_id}` | Path: `budget_id: UUID`. Required query: `telemetry_source`. Body: `UpdateBudgetRequest` | **`200 OK`** — `ApiResponse[BudgetStatusDTO]` | Same threshold/guardrail validations (`422`); cross-source or missing → `404 BUDGET_NOT_FOUND`. |
| `GET /api/v1/budgets/alerts` | Required query: `telemetry_source`. Optional: `budget_id`, `severity`, `page`, `page_size`, `sort_by` (`triggered_at`, default), `sort_order`. | **`200 OK`** — `ApiResponse[BudgetAlertsOverviewDTO]` (`alerts[]`, `bkpi_03_metrics` [breach lead time + breach avoidance rate]) + `PaginationMeta` | Missing provenance → `422`. |
| `GET /api/v1/guardrails/events` | Required query: `telemetry_source`. Optional: `budget_id`, `action_taken`, `start_at`, `end_at`, `page`, `page_size`, `sort_by` (`occurred_at`, default), `sort_order`. | **`200 OK`** — `ApiResponse[list[GuardrailEventDTO]]` + `PaginationMeta` (`pre_request_estimated_cost`, `post_request_estimated_cost`, `pre_post_estimate_delta_usd`, `provider_reported_cost_usd: null` in Demo Mode) | Includes `guardrail_scope_notice` on every response clarifying rate-card estimate basis and single-node PoC guardrail scope. Missing provenance → `422`. |

*(Reserved Tier 3 endpoints — **not implemented** in Phase 1 baseline: `GET /api/v1/analytics/anomalies` [`FR-014`], `POST /api/v1/guardrails/dry-run` [`FR-027`].)*

---

## 5. Error Handling & HTTP Status Code Catalog

All `4xx` / `5xx` errors serialize via centralized FastAPI exception handlers as RFC 7807 `application/problem+json` (`type`, `title`, `status`, `detail`, `instance`, `request_id`, `error_code`, plus optional `field_errors[]` or `guardrail_result`).

| HTTP Status | `error_code` | Trigger Condition |
| :---: | :--- | :--- |
| `400` | `INVALID_FILTER_RANGE` | `start_at > end_at` on analytics/ledger/guardrail queries. |
| `400` | `INVALID_DISPOSITION_TRANSITION` | Disallowed recommendation status transition (`FR-019`). |
| `404` | `POLICY_NOT_FOUND`, `RECOMMENDATION_NOT_FOUND`, `EVALUATION_NOT_FOUND`, `SAMPLE_NOT_FOUND`, `BUDGET_NOT_FOUND` | Resource ID absent OR belongs to a different `telemetry_source` (prevents cross-source existence oracle). |
| `409` | `PRICING_VERSION_DUPLICATE` | Duplicate `(provider_model, effective_from)` insert on `pricing_catalog_versions`. |
| `409` | `EVALUATION_IMMUTABLE` | Rating submission or re-finalization attempted after `is_immutable = true` (`FR-024`). |
| `422` | `PROVENANCE_REQUIRED`, `PROVENANCE_MISMATCH`, `VALIDATION_ERROR`, `LIVE_PROVIDER_DISABLED`, `CANDIDATE_MODEL_UNPRICED`, `INVALID_GUARDRAIL_CONFIG` | Missing/invalid `telemetry_source`, Pydantic schema violation, extra raw-payload keys on capture, live execution requested while disabled, or invalid guardrail config. |
| `429` | `DEMO_BUDGET_CAP_EXCEEDED` | Single-request (`count = 1`) Demo circuit breaker `BLOCK` (`FR-028`); response carries persisted `request_id` (`ZERO_BLOCKED`) + `guardrail_result`. |
| `500` | `INTERNAL_ERROR` | Unhandled server exception (logged via `structlog` with `request_id`; stack trace and env vars never returned to client). |

---

## 6. Endpoint → Service → Repository Mapping

Strict unidirectional layering (`api/v1` → `services` → `repositories` → `db`): routers never import SQLAlchemy sessions or repositories directly.

| Router File (`api/v1/`) | Endpoint(s) | Domain Service (`services/`) | Repository (`repositories/`) |
| :--- | :--- | :--- | :--- |
| `demo.py` | `GET /demo/workloads`, `POST /demo/execute`, `POST /demo/seed` | `DemoExecutionService`, `TelemetryCaptureService`, `PricingService`, `AttributionService` *(+ optional `BudgetGuardrailService`)* | `UsageRepository`, `PricingRepository`, `PolicyRepository`, `EvaluationRepository` *(seed fixtures)*, *(+ optional `BudgetRepository`)* |
| `pricing.py` | `GET/POST /pricing/versions` | `PricingService` | `PricingRepository` *(INSERT-only)* |
| `analytics.py` | `GET /analytics/overview`, `/breakdown`, `/timeseries`, `/usage-records`, `/analytics/export` *(T2)* | `AnalyticsService`, `AttributionService` | `UsageRepository`, `PricingRepository` *(export version list)* |
| `recommendations.py` | `GET/PUT /optimization/policies`, `POST /recommendations/analyze`, `GET /recommendations*`, `POST /what-if`, `PATCH /disposition` *(T2)* | `OptimizationDetectionEngine`, `RecommendationService`, `PricingService` | `PolicyRepository`, `UsageRepository`, `PricingRepository`, `RecommendationRepository` |
| `evaluations.py` | `GET /evaluations*`, `POST /evaluations/run`, `POST /ratings`, `POST /finalize` *(T2)* | `EvaluationService`, `DemoExecutionService`, `PricingService` | `EvaluationRepository` *(parent-joined child queries)*, `RecommendationRepository`, `UsageRepository` |
| `budgets.py` *(T2)* | `GET/POST/PATCH /budgets*`, `GET /guardrails/events` | `BudgetGuardrailService`, `PricingService` | `BudgetRepository`, `UsageRepository` |

---

## 7. API Acceptance Test Checklist (`pytest` + `httpx`)

| Test ID | Target Suite (`backend/tests/integration/`) | Endpoints Covered | Acceptance Assertion |
| :--- | :--- | :--- | :--- |
| **`API-AC-01`** | `test_demo_execution.py` | `POST /demo/execute`, `GET /demo/workloads` | Returns `201` (`count=1`) & `200` (`count>1`) with `guardrail: null` in Tier 1; rejects raw `prompt_text` with `422`; identical inputs yield identical tokens & 8-decimal costs (`US-001`, `NFR-004`). |
| **`API-AC-02`** | `test_pricing_immutability_and_future_dates.py` | `GET/POST /pricing/versions`, `POST /demo/execute` | Duplicate `(provider_model, effective_from)` returns `409`; future `effective_from > T` does not affect earlier records; historical records keep original `pricing_version_id` (`FR-009`, `FR-011`). |
| **`API-AC-03`** | `test_tkpi03_decimal_and_edge_cases.py` | `POST /demo/execute`, `GET /usage-records`, `GET /analytics/overview` | All 5 `cost_status` states serialize exact 8-decimal strings or JSON `null`; `PARTIAL_ESTIMATED`/`UNPRICED`/`UNKNOWN_USAGE` excluded from `total_estimated_spend_usd` and `eligible_unit_cost_usd` (`FR-010`, `NFR-007`). |
| **`API-AC-04`** | `test_tkpi02_zero_leakage.py` | All provenance-scoped endpoints | Missing/invalid `telemetry_source` returns `422 PROVENANCE_REQUIRED`; mixed-provenance DB returns `0` cross-source records across overview, breakdown, recommendations, evaluations (and child samples/ratings), budgets, alerts, and exports; `LIVE_PROVIDER` returns empty state (`TKPI-02 = 0`). |
| **`API-AC-05`** | `test_confidence_matrix_and_tkpi06.py` | `POST /recommendations/analyze`, `GET /recommendations/{id}`, `POST /what-if` | All generated cards pass 6-element contract (`TKPI-06 = 100%`), match 3-factor $(N, C, D)$ matrix + `< 90%` `LOW` cap, and include What-If formula & modeling assumptions (`FR-016`–`FR-018`). |
| **`API-AC-06`** | `test_4tier_provenance_and_disclosures.py` | `POST /evaluations/run`, `GET /evaluations/{run_id}`, `POST /ratings` | Supports `HISTORICAL_DEMO_DATASET` recommendation evaluated with `execution_source=DETERMINISTIC_SIMULATION`; enforces `synthetic_data_acknowledged=true`, `422 LIVE_PROVIDER_DISABLED`, `404` on cross-source `run_id`, mutually exclusive simulated/live approval rates, and zero `HISTORICAL_DEMO_DATASET` writes to `usage_records` (`FR-020`–`FR-023`). |
| **`API-AC-07`** | `test_circuit_breaker_429_batch_fallback.py` *(Tier 2)* | `POST /budgets`, `POST /demo/execute`, `GET /budgets/alerts`, `GET /guardrails/events` | Single `BLOCK` returns `429 DEMO_BUDGET_CAP_EXCEEDED` with persisted `ZERO_BLOCKED` `request_id`; batch `count=10` returns `200 OK` with mid-batch cap trip; `FALLBACK_ROUTED` attributes/prices executed fallback model; `ALLOWED` populates `post_request_estimated_cost` & `pre_post_estimate_delta_usd` (`provider_reported_cost_usd: null`) with rate-card `guardrail_scope_notice`; uncapped scope returns `201` (`FR-025`, `FR-026`, `FR-028`, `TKPI-05 = 100%`). |
| **`API-AC-08`** | `test_export_and_lifecycle.py` *(Tier 2)* | `GET /analytics/export`, `PATCH /recommendations/{id}/disposition`, `POST /evaluations/{run_id}/finalize` | Export embeds provenance, filters, pricing versions, and 8-decimal precision (`FR-015`); finalized evaluation returns `409 EVALUATION_IMMUTABLE` on further rating edits (`FR-019`, `FR-024`). |
