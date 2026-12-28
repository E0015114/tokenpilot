# Component Design — TokenPilot

**Document ID:** ARCH-TP-004  
**Baseline BRD:** [BUSINESS_REQUIREMENTS.md](file:///c:/Projects/AntiGravity/tokenpilot/docs/BUSINESS_REQUIREMENTS.md) (Version 1.2)  
**Date:** 2026-12-28  
**Architectural Style:** Layered Modular Monolith (Python 3.12 / FastAPI)  
**Status:** Approved, Frozen Implementation Baseline *(Explicitly approved for implementation planning — Logical module design; no application code created in Phase 2)*

---

## 1. Module Structure & Dependency Rules

To keep the 3-week single-engineer build simple yet enterprise-grade, TokenPilot enforces strict unidirectional layering inside a single backend codebase:

```
API Routers (HTTP/Pydantic) → Application/Domain Services → Repositories (SQLAlchemy) → PostgreSQL
```

- **No cross-layer bypasses:** Routers never access SQLAlchemy sessions or repositories directly.
- **No silent provenance defaults:** Every query service receives an explicit `TelemetrySource` enum validated by `ProvenanceGuard`.
- **Clean extension ports:** Execution adapters (`ModelExecutionPort`), optimization rules (`OptimizationRule`), and quality proxy checks (`QualityProxyCheck`) use lightweight Python `Protocol` interfaces so Tier 3 / Phase 2 extensions drop in without modifying core services (`NFR-009`).

---

## 2. Detailed Module Specifications (All 11 Modules)

### Module 1: Demo Request Execution Engine (`Tier 1 Must`)
- **BRD Mapping:** `FR-001`, `FR-002`, `FR-005`, `FR-028` *(Tier 2 integration)*, `FR-031` *(Tier 3 seam)*, `NFR-005`, `UC-01`, `UC-06`
- **Responsibilities:**
  - Executes synthetic LLM requests deterministically in Demo Mode across the three named enterprise domains (**Customer Support** `ticket_summarization`, **Internal Knowledge Management** `policy_qa`, **Business Operations** `invoice_extraction`) with zero external API keys.
  - Produces repeatable synthetic outputs, token counts (`input_tokens`, `output_tokens`), and simulated latencies driven by seeded deterministic formulas (prompt hash + model tier + scenario profile).
  - **Conditional Tier 2 Guardrail Hook:** When Tier 2 guardrails are disabled (during Tier 1 or when `ENABLE_TIER2_GUARDRAILS=false`), execution proceeds directly to simulation and capture with `guardrail = None` in the result DTO. When Tier 2 guardrails are active and a hard-cap budget matches the request scope:
    - Calls `BudgetGuardrailService.evaluate_pre_request()` prior to simulation.
    - **`ALLOWED`:** Executes requested `provider_model`, captures usage, and records `post_request_estimated_cost` (rate-card basis) and `pre_post_estimate_delta_usd` (`provider_reported_cost_usd = NULL` in Demo Mode) in `guardrail_events`.
    - **`BLOCKED`:** Skips simulation, persists a `usage_records` row (`execution_status = blocked_by_policy`, `input_tokens = 0`, `output_tokens = 0`, `total_tokens = 0`, `cost_status = ZERO_BLOCKED`, `estimated_total_cost = 0.00000000`, `estimated_avoided_cost = pre_request_estimated_cost`) and a linked `guardrail_events` row (`action_taken = BLOCKED`), returning the persisted `request_id` and guardrail details so the API layer can emit HTTP `429` (single request) or an item-level blocked entry (batch).
    - **`FALLBACK_ROUTED`:** Substitutes `fallback_provider_model` and executes simulation against the fallback model. `usage_records.provider_model` records the **actually executed `fallback_provider_model`**, `PricingCostEngine` prices the call using the fallback model's effective pricing version, and `guardrail_events` records `action_taken = FALLBACK_ROUTED` with both `requested_provider_model` and `executed_provider_model`.
  - **Sequential Per-Item Batch Execution (`count > 1`):** Processes batch items strictly sequentially in a single-node loop; each item $i$ runs its own pre-request guardrail check against the updated recorded spend reflecting items $1..i-1$, persists its own `usage_records` row (and `guardrail_events` row if Tier 2 active), and aggregates per-item outcomes (`executed_count`, `fallback_count`, `blocked_count`).
  - Passes execution telemetry immediately to `TelemetryCaptureService.capture_usage()`, discarding raw prompt/response text unless invoked in an explicit opt-in synthetic evaluation run (`DEC-08`).
  - Isolates optional live-provider execution (`FR-031`, Tier 3) behind `ModelExecutionPort` (`DemoSimulationAdapter` active by default; `LiveProviderAdapter` disabled by default via `ENABLE_LIVE_PROVIDER=false`).
- **Key Interface:**
  - `execute_demo_request(cmd: DemoExecuteCommand) -> DemoExecutionResult`
  - `execute_demo_batch(cmd: DemoExecuteCommand) -> DemoBatchExecutionResult`
  - `list_demo_workloads() -> list[DemoWorkloadProfile]`
- **Dependencies:** `BudgetGuardrailService` *(optional Tier 2 hook)*, `TelemetryCaptureService`, `ModelExecutionPort`.

---

### Module 2: Provenance Management (`ProvenanceGuard`) (`Tier 1 Must`)
- **BRD Mapping:** `FR-003`, `FR-004`, `NFR-003`, `TKPI-02`
- **Responsibilities:**
  - Single source of truth for the `TelemetrySource` enum (`DETERMINISTIC_SIMULATION`, `HISTORICAL_DEMO_DATASET`, `LIVE_PROVIDER`).
  - Validates that every ingestion path assigns an immutable `telemetry_source` derived from the execution origin (callers cannot spoof `LIVE_PROVIDER` on Demo Mode endpoints).
  - Validates every incoming analytics, budget, recommendation, evaluation, and export request carries an explicit single `telemetry_source` (rejecting omitted or multi-source values with HTTP `422`).
  - Produces standardized `ProvenanceDisclosure` metadata embedded in every API response envelope and export header.
- **Key Interface:**
  - `require_valid_source(raw_source: str) -> TelemetrySource`
  - `assert_same_source(expected: TelemetrySource, records: Iterable[HasSource]) -> None`
  - `build_disclosure(source: TelemetrySource) -> ProvenanceDisclosure`
- **Dependencies:** None (core shared domain kernel).

---

### Module 3: Telemetry & Usage Capture Service (`Tier 1 Must`)
- **BRD Mapping:** `FR-003`, `FR-005`, `FR-008`, `NFR-004`, `NFR-002`, `TKPI-01`, `UC-01`
- **Responsibilities:**
  - Accepts normalized execution events (from Demo Execution Engine, idempotent Historical Seed Loader, or future live gateway/SDK port `OBQ-01`).
  - Enforces **metadata-only capture by default (`DEC-08`)**: strips/ignores any raw prompt or response text fields before persistence (`usage_records` contains no text columns).
  - Determines `usage_completeness`:
    - `COMPLETE`: both `input_tokens` and `output_tokens` present (or `blocked_by_policy` → `0, 0, 0`).
    - `PARTIAL`: exactly one of `input_tokens` or `output_tokens` present (`total_tokens = NULL`).
    - `MISSING_TOKENS`: neither token field present (`NULL` for all token fields).
  - Orchestrates `AttributionService.normalize()` and `PricingCostEngine.calculate_record_cost()`, persists the immutable `usage_records` row via `UsageRepository`, and triggers Tier 2 `BudgetGuardrailService.evaluate_post_request_alerts()` (fail-open for soft alert errors so telemetry capture is never lost per `NFR-002`).
- **Key Interface:**
  - `capture_usage(event: RawUsageEvent) -> UsageRecordDTO`
  - `ingest_historical_seed(dataset_id: str) -> SeedIngestionResult` *(strictly tags `HISTORICAL_DEMO_DATASET`; idempotent)*
- **Dependencies:** `ProvenanceGuard`, `AttributionService`, `PricingCostEngine`, `UsageRepository`, `BudgetGuardrailService` *(optional Tier 2 observer)*.

---

### Module 4: Attribution Service (`Tier 1 Must`)
- **BRD Mapping:** `FR-006`, `FR-007`, `BKPI-01` (`BKPI-01a` & `BKPI-01b`), `UC-01`
- **Responsibilities:**
  - Normalizes and validates all 5 mandatory enterprise dimensions (`application`, `department_team`, `environment`, `provider_model`, `use_case`).
  - Applies deterministic ingestion fallbacks without ever dropping a record:
    - Blank/missing organizational dimension → `'unattributed'`.
    - Blank/missing `provider_model` → `'unknown_model'` (which triggers `cost_status = UNPRICED` in `PricingCostEngine`).
  - Computes both attribution coverage metrics for any provenance-scoped filter:
    - **Primary `BKPI-01a` (Request-Weighted Coverage):** non-sentinel 5-dim count ÷ total persisted record count (includes `UNPRICED`, `UNKNOWN_USAGE`, `PARTIAL_ESTIMATED`, `ZERO_BLOCKED`).
    - **Secondary `BKPI-01b` (Spend-Weighted Coverage):** non-sentinel 5-dim `ESTIMATED` spend ÷ total `ESTIMATED` spend, returned alongside excluded counts of `PARTIAL_ESTIMATED`, `UNPRICED`, and `UNKNOWN_USAGE`.
- **Key Interface:**
  - `normalize_attribution(raw: AttributionInput) -> NormalizedAttribution`
  - `compute_coverage(source: TelemetrySource, filters: AnalyticsFilter) -> AttributionCoverageDTO`
- **Dependencies:** `ProvenanceGuard`, `UsageRepository`.

---

### Module 5: Pricing & Cost Calculation Engine (`Tier 1 Must`)
- **BRD Mapping:** `FR-009`, `FR-010`, `FR-011`, `NFR-007`, `TKPI-03`, `UC-01`
- **Responsibilities:**
  - Manages the strictly **INSERT-only, append-only** effective-dated standard input/output model pricing catalog (`pricing_catalog_versions`, unique on `(provider_model, effective_from)`, zero `UPDATE`s on existing rows). Future-dated pricing versions may be scheduled via `effective_from > now()`; for any request occurring at UTC timestamp $T$ (`occurred_at`), rate lookup selects the version with the **greatest `effective_from` satisfying `effective_from <= T`**, guaranteeing future-dated versions never affect earlier requests and historical costs remain permanently immutable (`FR-011`). If only future-dated versions exist at $T$, the record is marked `cost_status = UNPRICED` (`estimated_total_cost = NULL`).
  - Executes all monetary calculations strictly in Python `decimal.Decimal`, quantized to `Decimal("0.00000001")` using `ROUND_HALF_UP`:
    - `estimated_input_cost = (Decimal(input_tokens) / Decimal(1_000_000)) * input_rate_per_1m`
    - `estimated_output_cost = (Decimal(output_tokens) / Decimal(1_000_000)) * output_rate_per_1m`
  - Enforces the authoritative `cost_status` state rules (`DATA_ARCHITECTURE.md` Section 4.2):
    - `ZERO_BLOCKED`: `0.00000000`
    - `ESTIMATED`: valid pricing + `COMPLETE` → `estimated_total_cost = in + out`
    - `PARTIAL_ESTIMATED`: valid pricing + `PARTIAL` → only available component priced, `estimated_total_cost = NULL`, `estimated_partial_cost = available_component`
    - `UNPRICED`: missing pricing or `unknown_model` → all cost fields `NULL`
    - `UNKNOWN_USAGE`: `MISSING_TOKENS` → all cost fields `NULL`
  - Provides pre-request upper-bound estimation (`estimate_pre_request_cost`) for Tier 2 Demo circuit breaker (`FR-028`) and counterfactual rate lookups for `RecommendationEngine` (`FR-018`).
- **Key Interface:**
  - `create_pricing_version(cmd: CreatePricingVersionCommand) -> PricingVersionDTO`
  - `list_pricing_versions(provider_model: str | None = None) -> list[PricingVersionDTO]`
  - `calculate_record_cost(provider_model: str, occurred_at: datetime, status: ExecutionStatus, completeness: UsageCompleteness, input_tokens: int | None, output_tokens: int | None) -> CostCalculationResult`
  - `estimate_pre_request_cost(provider_model: str, estimated_input_tokens: int, max_output_tokens: int, at_time: datetime) -> PreRequestEstimate`
- **Dependencies:** `PricingRepository`.

---

### Module 6: Dashboard & Analytics Service (`Tier 1 Must`; Export `Tier 2 Should`; Anomalies `Tier 3 Could`)
- **BRD Mapping:** `FR-004`, `FR-012`, `FR-013`, `FR-014` *(Tier 3)*, `FR-015` *(Tier 2)*, `BKPI-01`, `BKPI-02`, `NFR-001`, `NFR-006`, `UC-02`
- **Responsibilities:**
  - Aggregates provenance-scoped estimated spend summaries strictly summing `cost_status = ESTIMATED` (plus `ZERO_BLOCKED` at `0.00000000`) — **never** merging `PARTIAL_ESTIMATED` into primary spend totals.
  - Returns separate, explicit data-quality disclosure blocks (`partial_estimated_count`, `partial_estimated_lower_bound_usd`, `unpriced_count`, `unknown_usage_count`, `unattributed_count`) and mandatory *Estimated Inference Cost (Rate-Card Basis)* disclosures.
  - Computes **Eligible Unit Cost (`BKPI-02`)** strictly over aligned Eligible Requests (`success` + `COMPLETE` + `ESTIMATED`) alongside **Eligibility Coverage %**.
  - Serves 5-dimensional breakdowns, daily time-series trends, and paginated metadata usage drill-downs within `NFR-001` targets (< 2.0 s p95 over 25k–50k rows).
  - *(Tier 2 `FR-015`)* Generates CSV/JSON exports containing full 8-decimal stored precision and embedded metadata headers (`telemetry_source`, export timestamp, filters, pricing version IDs, estimated-cost disclaimer).
- **Key Interface:**
  - `get_overview(source: TelemetrySource, filters: AnalyticsFilter) -> OverviewAnalyticsDTO`
  - `get_breakdown(source: TelemetrySource, group_by: AttributionDimension, filters: AnalyticsFilter) -> BreakdownDTO`
  - `get_timeseries(source: TelemetrySource, granularity: str, filters: AnalyticsFilter) -> TimeSeriesDTO`
  - `list_usage_records(source: TelemetrySource, filters: AnalyticsFilter, page: PageRequest) -> PaginatedUsageDTO`
  - `export_attribution_report(source: TelemetrySource, filters: AnalyticsFilter, fmt: ExportFormat) -> ExportArtifact` *(Tier 2)*
- **Dependencies:** `ProvenanceGuard`, `AttributionService`, `UsageRepository`.

---

### Module 7: Optimization Detection Engine (`Tier 1 Must`; Secondary Rules `Tier 3 Could`)
- **BRD Mapping:** `FR-016`, `FR-032` *(Tier 3 seam)*, `NFR-009`, `UC-03`
- **Responsibilities:**
  - Executes registered `OptimizationRule` evaluators strictly within one selected `telemetry_source` and analysis window.
  - **Tier 1 Core Rules (`FR-016` — 2 practical rules):**
    1. **`ModelTierPolicyRule`**: Joins `usage_records` slices against active `optimization_policies` (`task_category` → `max_allowed_model_tier`) and `pricing_catalog_versions.model_tier`. Flags slices where a lower-complexity `task_category` uses a higher tier than policy allows *and* meets configured minimum volume/cost-share thresholds. Never claims short output length proves quality equivalence.
    2. **`PromptBloatRule`**: Computes input-token percentiles (p50, p90 via PostgreSQL `PERCENTILE_CONT`), input-to-output token ratios, and average `context_chunk_count` metadata per attribution slice, flagging slices exceeding configured `max_p90_input_tokens` or baseline drift thresholds—operating purely on metadata (`DEC-08`).
  - **Tier 3 Extension Seam (`FR-032` — Deferred):** `DuplicateFingerprintRule` (salted one-way hashes) and `RetryWasteRule` (`execution_status IN ('error','retry')` + `retry_attempt`) conform to the same `OptimizationRule` protocol without altering `RecommendationEngine`.
- **Key Interface:**
  - `detect_inefficiencies(source: TelemetrySource, window_days: int) -> list[DetectionFinding]`
- **Dependencies:** `ProvenanceGuard`, `UsageRepository`, `PolicyRepository`, `PricingRepository`.

---

### Module 8: Recommendation Engine (`Tier 1 Must`; Lifecycle `Tier 2 Should`)
- **BRD Mapping:** `FR-017`, `FR-018`, `FR-019` *(Tier 2)*, `TKPI-06`, `UC-03`
- **Responsibilities:**
  - Converts each `DetectionFinding` into a schema-validated **6-Element Explainable Recommendation** (`TKPI-06 = 100%`): Observed Inefficiency, Proposed Alternative, Expected Cost Difference (*Projected Estimate — Unvalidated*, computed strictly over `ESTIMATED` records), Potential Quality & Latency Trade-Offs, Signal Confidence Level, and Supporting Evidence (sample `request_id`s, percentiles, pricing version, excluded counts, `telemetry_source`).
  - Implements the **Deterministic 3-Factor Confidence Matrix (`FR-017`)**:
    - Sample Size $N$ (`High ≥ 100`, `Medium 25–99`, `Low < 25`)
    - Threshold Consistency $C$ (`High ≥ 80%`, `Medium 50–79.9%`, `Low < 50%`)
    - Data Completeness $D$ (`High ≥ 98%`, `Medium 90–97.9%`, `Low < 90%` — caps at `Low` with *Incomplete Data Warning*)
    - Output = `min_band(N, C, D)` with mandatory disclosure that confidence measures usage/cost evidence strength only, never semantic quality.
  - Executes interactive **Counterfactual "What-If" Projections (`FR-018`)** returning explicit formula, modeling assumptions (e.g., `DEMO-03` chunk-token assumption + unvalidated recall caveat), and projected estimated cost delta.
  - *(Tier 2 `FR-019`)* Manages disposition transitions (`New`, `Under Evaluation`, `Validated – Workflow / Candidate Approved`, `Rejected`, `Deferred`) with auditable rationale and linked evaluation run ID.
- **Key Interface:**
  - `generate_recommendations(source: TelemetrySource, window_days: int) -> list[RecommendationDTO]`
  - `list_recommendations(source: TelemetrySource, status: str | None) -> list[RecommendationDTO]`
  - `run_what_if_projection(cmd: WhatIfProjectionCommand) -> WhatIfProjectionDTO`
  - `update_disposition(recommendation_id: UUID, cmd: UpdateDispositionCommand) -> RecommendationDTO` *(Tier 2)*
- **Dependencies:** `ProvenanceGuard`, `OptimizationDetectionEngine`, `PricingCostEngine`, `RecommendationRepository`, `UsageRepository`.

---

### Module 9: Evaluation Engine (`Tier 1 Must`; Immutable Record `Tier 2 Should`; Live Adapter `Tier 3 Could`)
- **BRD Mapping:** `FR-020`, `FR-021`, `FR-022`, `FR-023`, `FR-024` *(Tier 2)*, `FR-031` *(Tier 3)*, `BKPI-05`, `BKPI-06`, `UC-04`
- **Responsibilities:**
  - Enforces the orthogonal 3-discriminator evaluation provenance model (`DATA_ARCHITECTURE.md` Section 3.4):
    - Sets `evaluation_runs.telemetry_source` to preserve the originating analysis/recommendation provenance scope (matching `optimization_recommendations.telemetry_source` when `recommendation_id` is supplied, without duplicating recommendations; or matching `execution_source` for standalone ad-hoc runs).
    - Sets `execution_source` (`DETERMINISTIC_SIMULATION` vs. optional `LIVE_PROVIDER`) independently of `telemetry_source`—explicitly supporting evaluating a `HISTORICAL_DEMO_DATASET` recommendation with either `DETERMINISTIC_SIMULATION` or optional `LIVE_PROVIDER` (`FR-031`)—and derives `human_review_tier` strictly from `execution_source` (`SIMULATED_OUTPUT_REVIEW` vs. `LIVE_MODEL_REVIEW`).
    - Guarantees zero usage-record mixing: any `usage_records` emitted while running an evaluation are tagged with `usage_records.telemetry_source = evaluation_runs.execution_source` (`DETERMINISTIC_SIMULATION` or `LIVE_PROVIDER`), never `HISTORICAL_DEMO_DATASET`.
    - Enforces inherited child-record provenance: all reads and mutations on `evaluation_sample_results` and `evaluation_human_ratings` MUST join through parent `evaluation_runs` with `WHERE evaluation_runs.telemetry_source = :telemetry_source` (and optional `execution_source` filter).
  - Runs side-by-side Baseline vs. Candidate comparisons across opt-in synthetic fixtures (`evaluation_prompt_fixtures`, verifying `is_synthetic_only = TRUE` in Phase 1).
  - Executes deterministic **Heuristic Quality Proxy Checks (`FR-021`)** via pluggable `QualityProxyCheck` implementations: `JsonSchemaCheck`, `RequiredFieldsKeywordsCheck`, `LengthBoundsCheck`, `ErrorFreeCheck`, and `LatencySlaCheck`.
  - Records structured **Human Quality Ratings (`FR-022`)** (`Pass` / `Borderline` / `Fail`, criteria scores, reviewer notes) and populates the matching mutually exclusive column on `evaluation_runs` (`BKPI-06`):
    1. `heuristic_baseline_pass_pct` & `heuristic_candidate_pass_pct`
    2. `human_approval_rate_simulated_pct` *(populated only when `human_review_tier = SIMULATED_OUTPUT_REVIEW`; `human_approval_rate_live_pct = NULL`)*
    3. `human_approval_rate_live_pct` *(populated only when optional `FR-031` `LIVE_MODEL_REVIEW` runs; `human_approval_rate_simulated_pct = NULL`)*
  - Enforces **4-Tier Evidence Labeling (`FR-023`)** on every response so deterministic simulated outputs always carry the disclosure that they validate workflow/costing mechanics and **never** prove actual LLM semantic quality.
  - Computes aligned eligible `BKPI-05` Unit Cost Delta (with Eligibility Coverage) across the evaluated sample set.
  - *(Tier 2 `FR-024`)* Locks completed evaluation run summaries as immutable evidence records.
- **Key Interface:**
  - `run_evaluation(source: TelemetrySource, cmd: RunEvaluationCommand) -> EvaluationRunDTO`
  - `submit_human_rating(source: TelemetrySource, run_id: UUID, cmd: SubmitHumanRatingCommand) -> EvaluationRunDTO`
  - `finalize_evaluation(source: TelemetrySource, run_id: UUID, verdict: EvaluationVerdict) -> EvaluationRunDTO` *(Tier 2)*
  - `get_evaluation(source: TelemetrySource, run_id: UUID) -> EvaluationRunDTO`
- **Dependencies:** `ProvenanceGuard`, `DemoExecutionEngine`, `PricingCostEngine`, `EvaluationRepository`, `RecommendationRepository`.

---

### Module 10: Budget & Guardrail Module (`Tier 2 Should`; Dry-Run `Tier 3 Could`)
- **BRD Mapping:** `FR-025`, `FR-026`, `FR-027` *(Tier 3)*, `FR-028`, `BKPI-03`, `TKPI-05`, `NFR-002`, `UC-05`, `UC-06`
- **Responsibilities:**
  - Manages provenance-bound estimated spend budgets (`budgets`) scoped to any subset of the 5 attribution dimensions.
  - Evaluates cumulative `ESTIMATED` spend in the current budget period against warning (e.g., 70%), critical (e.g., 90%), and breached (100%) thresholds, persisting `budget_alerts` (avoiding duplicate alerts per period/severity) and computing `BKPI-03` (Breach Lead Time on breaching periods + Breach Avoidance Rate).
  - **Demo Mode Pre-Request Circuit Breaker (`FR-028`):** Active only when Tier 2 guardrails are enabled and a matching hard-cap budget exists in `DETERMINISTIC_SIMULATION`. Invoked synchronously before **every single request** (including each sequential item inside a batch):
    1. Queries `current_recorded_estimated_spend` (`ESTIMATED` rows in the current period for the matching budget scope).
    2. Requests `pre_request_estimated_cost` for the requested `provider_model` from `PricingCostEngine` using prompt input estimate + configured `max_output_tokens_bound`.
    3. **Within Cap (`current + pre_request <= limit_usd`):** Returns `ALLOWED`; after execution completes, writes a `guardrail_events` row with `requested_provider_model = executed_provider_model`, `post_request_estimated_cost` (rate-card estimate from captured tokens), `pre_post_estimate_delta_usd = post_request_estimated_cost - pre_request_estimated_cost`, and `provider_reported_cost_usd = NULL` (reserved strictly for future `LIVE_PROVIDER` provider-reported actuals).
    4. **Exceeds Cap & Action = `BLOCK`:** Returns `BLOCKED` with `budget_id`, `prior_recorded_spend_usd`, `pre_request_estimated_cost`, and `configured_cap_usd`. `DemoExecutionEngine` skips simulation, persists `usage_records` (`execution_status = blocked_by_policy`, `cost_status = ZERO_BLOCKED`, `estimated_total_cost = 0.00000000`, `estimated_avoided_cost = pre_request_estimated_cost`), and `BudgetGuardrailService` persists the linked `guardrail_events` row (`action_taken = BLOCKED`, `executed_provider_model = NULL`, `post_request_estimated_cost = 0.00000000`, `pre_post_estimate_delta_usd = NULL`, `provider_reported_cost_usd = NULL`).
    5. **Exceeds Cap & Action = `FALLBACK_MODEL`:** Returns `FALLBACK_ROUTED` with `fallback_provider_model`. `DemoExecutionEngine` runs and captures usage under the **actually executed `fallback_provider_model`** (priced via the fallback model's effective pricing version), and `BudgetGuardrailService` logs `guardrail_events` (`action_taken = FALLBACK_ROUTED`, `requested_provider_model`, `executed_provider_model = fallback_provider_model`, `post_request_estimated_cost`, `pre_post_estimate_delta_usd = NULL`, `provider_reported_cost_usd = NULL`).
    6. Every guardrail response carries the disclosure: *Practical Single-Node PoC Spending Guardrail — Not a Strict Distributed Production Financial Guarantee. Pre-request, post-request, and delta figures are rate-card estimates (not provider-reported actual costs or reconciled invoices).*
- **Key Interface:**
  - `create_budget(cmd: CreateBudgetCommand) -> BudgetDTO`
  - `list_budgets_with_status(source: TelemetrySource) -> list[BudgetStatusDTO]`
  - `evaluate_pre_request(req: GuardrailCheckInput) -> GuardrailDecision`
  - `record_guardrail_event(cmd: RecordGuardrailEventCommand) -> GuardrailEventDTO`
  - `evaluate_post_request_alerts(source: TelemetrySource, record: UsageRecordDTO) -> list[BudgetAlertDTO]`
  - `list_alerts(source: TelemetrySource) -> list[BudgetAlertDTO]`
  - `list_guardrail_events(source: TelemetrySource) -> list[GuardrailEventDTO]`
- **Dependencies:** `ProvenanceGuard`, `PricingCostEngine`, `BudgetRepository`, `UsageRepository`.

---

### Module 11: Data Access & Persistence Layer (`Tier 1 Must`)
- **BRD Mapping:** `NFR-001`, `NFR-003`, `NFR-004`, `NFR-007`, `NFR-011`, `NFR-012`
- **Responsibilities:**
  - Provides focused SQLAlchemy 2.0 repositories: `UsageRepository`, `PricingRepository`, `PolicyRepository`, `RecommendationRepository`, `EvaluationRepository`, `BudgetRepository`.
  - Guarantees every analytical/operational read method accepts a mandatory non-null `telemetry_source: TelemetrySource` parameter and applies `WHERE telemetry_source = :source` on root provenance tables (`usage_records`, `optimization_recommendations`, `evaluation_runs`, `budgets`, `budget_alerts`, `guardrail_events`), and joins through `evaluation_runs` (`WHERE evaluation_runs.telemetry_source = :source`) for all child evaluation queries (`evaluation_sample_results`, `evaluation_human_ratings`).
  - Manages database session lifecycle (FastAPI dependency-injected request-scoped unit of work) and Alembic schema migrations.
  - Uses parameterized SQLAlchemy Core queries for multi-dimensional `GROUP BY`, `PERCENTILE_CONT`, and exact PostgreSQL `NUMERIC(18, 8)` `SUM()` aggregations (`NFR-001`, `NFR-007`).
- **Dependencies:** SQLAlchemy 2.0, `psycopg` (PostgreSQL driver), Alembic.
