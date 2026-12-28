# Technical Design Specification — TokenPilot

**Document ID:** TDS-TP-001  
**Phase:** Phase 3 — Technical Design & Repository Preparation  
**Authoritative BRD:** [BUSINESS_REQUIREMENTS.md](file:///c:/Projects/AntiGravity/tokenpilot/docs/BUSINESS_REQUIREMENTS.md) (Version 1.2 — *Draft — Pending Stakeholder Sign-Off*)  
**Frozen Architecture Baseline:** `docs/architecture/` (*Approved, Frozen Implementation Baseline*)  
**Date:** 2026-12-28  
**Status:** Ready for Implementation Gate Review *(Design specification only — zero application code or migrations generated)*

---

## 1. Purpose & Design Scope

This specification translates the frozen six-document architecture baseline into concrete, unambiguous module contracts, canonical domain enums, deterministic algorithms, and frontend state rules so Phase 4 implementation proceeds cleanly with zero requirement drift. Dedicated companion specifications cover the complete PostgreSQL 16 schema and Alembic sequencing ([DATABASE_DESIGN.md](file:///c:/Projects/AntiGravity/tokenpilot/docs/design/DATABASE_DESIGN.md)), endpoint-by-endpoint REST contracts ([API_IMPLEMENTATION_SPEC.md](file:///c:/Projects/AntiGravity/tokenpilot/docs/design/API_IMPLEMENTATION_SPEC.md)), and verification/exit-gate protocols ([TEST_STRATEGY.md](file:///c:/Projects/AntiGravity/tokenpilot/docs/design/TEST_STRATEGY.md)).

- **Protected Tier 1 Core Spine (`Must`, Days 1–10):** Demo Request Execution → Metadata-Only Usage Capture → Exact 8-Decimal Estimated Costing → 5-Dimension Attribution → FinOps Dashboard → 2 Core Optimization Rules & 6-Element Recommendations → 4-Tier Side-by-Side Evaluation.
- **Separated Tier 2 Optional Capabilities (`Should`, Days 11–13, Post-M1):** Scoped Budgets, Soft Alerts (`BKPI-03`), Single-Node Demo Mode Pre-Request Circuit Breaker (`DEMO-05`), Provenance-Stamped Exports, Recommendation Lifecycle Dispositions, Immutable Evaluation Lock.
- **Deferred Tier 3 Capabilities (`Could`, Unscheduled):** `FR-014`, `FR-027`, `FR-029`, `FR-031`, `FR-032` — preserved strictly as clean interface seams.

---

## 2. Canonical Domain Enums & Type Contracts

Every backend Pydantic v2 schema, SQLAlchemy model, PostgreSQL constraint, and frontend TypeScript union MUST use identical string literals:

| Enum Name | Exact Allowed Values | Enforcement Scope |
| :--- | :--- | :--- |
| `TelemetrySource` | `DETERMINISTIC_SIMULATION`, `HISTORICAL_DEMO_DATASET`, `LIVE_PROVIDER` | Mandatory single-value parameter on every analytical, recommendation, evaluation, budget, and export call (`FR-003`, `FR-004`). No `"ALL"` literal exists. |
| `ExecutionSource` | `DETERMINISTIC_SIMULATION`, `LIVE_PROVIDER` | Evaluation output generation source on `evaluation_runs` (`FR-023`, `FR-031`). |
| `HumanReviewTier` | `SIMULATED_OUTPUT_REVIEW`, `LIVE_MODEL_REVIEW` | Derived strictly from `ExecutionSource` (`DETERMINISTIC_SIMULATION → SIMULATED_OUTPUT_REVIEW`; `LIVE_PROVIDER → LIVE_MODEL_REVIEW`). |
| `ExecutionStatus` | `success`, `error`, `retry`, `blocked_by_policy` | Outcome discriminator on `usage_records` (`FR-005`). |
| `UsageCompleteness` | `COMPLETE`, `PARTIAL`, `MISSING_TOKENS` | Token presence classifier on `usage_records` (`FR-005`). |
| `CostStatus` | `ESTIMATED`, `PARTIAL_ESTIMATED`, `ZERO_BLOCKED`, `UNPRICED`, `UNKNOWN_USAGE` | Accounting state on `usage_records` (`FR-010`). |
| `ModelTier` | `frontier`, `mid_tier`, `lightweight` | Policy tier classification on `pricing_catalog_versions` & `optimization_policies` (`FR-009`, `FR-016`). |
| `RuleCode` | `MODEL_TIER_OVERPROVISIONING`, `PROMPT_CONTEXT_BLOAT` *(Tier 3 reserved: `DUPLICATE_FINGERPRINT`, `RETRY_TOKEN_WASTE`)* | Optimization rule discriminator (`FR-016`). |
| `ConfidenceBand` | `HIGH`, `MEDIUM`, `LOW` | Deterministic 3-factor evidence strength band (`FR-017`). |
| `RecommendationStatus` | `NEW`, `UNDER_EVALUATION`, `VALIDATED_CANDIDATE_APPROVED`, `REJECTED`, `DEFERRED` | Lifecycle state (`FR-019`, Tier 2). |
| `GuardrailAction` | `ALLOWED`, `BLOCKED`, `FALLBACK_ROUTED` | Pre-request Demo Mode guardrail decision (`FR-028`, Tier 2). |

---

## 3. Relational Integrity & PostgreSQL `CHECK` Invariants

All monetary columns use exact `NUMERIC(18, 8)`. All timestamps use `TIMESTAMPTZ` (UTC).

### 3.1 `pricing_catalog_versions` (Strictly INSERT-Only, Zero `UPDATE`s)
- **Uniqueness:** `UNIQUE (provider_model, effective_from)`
- **Index:** `idx_pricing_lookup (provider_model, effective_from DESC)`
- **Constraints:** `input_rate_per_1m >= 0`, `output_rate_per_1m >= 0`, `currency = 'USD'` (Phase 1).
- **Effective-Date Lookup Formula (`FR-009`, `FR-011`):**
  For any request occurring at UTC timestamp $T$ (`usage_records.occurred_at`):
  ```sql
  SELECT * FROM pricing_catalog_versions
  WHERE provider_model = :provider_model AND effective_from <= :T
  ORDER BY effective_from DESC
  LIMIT 1
  ```
  - Future-dated rows (`effective_from > T`) are never returned for $T$.
  - If 0 rows satisfy `effective_from <= T`, `cost_status = 'UNPRICED'` and all cost columns are `NULL`.

### 3.2 `usage_records` (Metadata-Only Core Ledger)
- **Zero Payload Columns:** Strictly no `prompt_text` or `response_text` columns (`FR-005`, `NFR-004`, `DEC-08`).
- **Attribution Non-Null Invariant:** `application`, `department_team`, `environment`, `provider_model`, `use_case` are `NOT NULL` (missing incoming organizational fields normalize to `'unattributed'`; missing incoming model normalizes to `'unknown_model'`).
- **Token Completeness `CHECK` Invariants:**
  - `COMPLETE` → `input_tokens IS NOT NULL AND output_tokens IS NOT NULL AND total_tokens = input_tokens + output_tokens`
  - `PARTIAL` → `((input_tokens IS NOT NULL AND output_tokens IS NULL) OR (input_tokens IS NULL AND output_tokens IS NOT NULL)) AND total_tokens IS NULL`
  - `MISSING_TOKENS` → `input_tokens IS NULL AND output_tokens IS NULL AND total_tokens IS NULL`
- **Cost Status `CHECK` Invariants (Zero Silent Zero-Filling):**
  - `ESTIMATED` → `usage_completeness = 'COMPLETE' AND pricing_version_id IS NOT NULL AND estimated_input_cost IS NOT NULL AND estimated_output_cost IS NOT NULL AND estimated_total_cost IS NOT NULL AND estimated_partial_cost IS NULL`
  - `PARTIAL_ESTIMATED` → `usage_completeness = 'PARTIAL' AND pricing_version_id IS NOT NULL AND estimated_total_cost IS NULL AND estimated_partial_cost IS NOT NULL`
  - `ZERO_BLOCKED` → `execution_status = 'blocked_by_policy' AND input_tokens = 0 AND output_tokens = 0 AND total_tokens = 0 AND estimated_total_cost = 0`
  - `UNPRICED` → `pricing_version_id IS NULL AND estimated_input_cost IS NULL AND estimated_output_cost IS NULL AND estimated_total_cost IS NULL AND estimated_partial_cost IS NULL`
  - `UNKNOWN_USAGE` → `usage_completeness = 'MISSING_TOKENS' AND estimated_input_cost IS NULL AND estimated_output_cost IS NULL AND estimated_total_cost IS NULL AND estimated_partial_cost IS NULL`
- **Composite Indexes (`NFR-001`):**
  1. `(telemetry_source, occurred_at DESC)`
  2. `(telemetry_source, application, department_team, environment, use_case, provider_model)`
  3. `(telemetry_source, cost_status, execution_status)`
  4. `(telemetry_source, use_case, occurred_at DESC)`

### 3.3 `evaluation_runs` & Inherited Child Provenance
- **Orthogonal 3-Discriminator Model (`FR-023`):**
  - `telemetry_source` (`NOT NULL`) = originating analysis/recommendation scope (matches `optimization_recommendations.telemetry_source` when `recommendation_id IS NOT NULL`; equals `execution_source` when `recommendation_id IS NULL`).
  - `execution_source` (`NOT NULL`) = `DETERMINISTIC_SIMULATION` | `LIVE_PROVIDER` (orthogonal to `telemetry_source`, enabling evaluation of a `HISTORICAL_DEMO_DATASET` recommendation via either Demo Mode or optional `LIVE_PROVIDER` without duplicating recommendations).
  - `human_review_tier` (`NOT NULL`) `CHECK`: `(execution_source = 'DETERMINISTIC_SIMULATION' AND human_review_tier = 'SIMULATED_OUTPUT_REVIEW') OR (execution_source = 'LIVE_PROVIDER' AND human_review_tier = 'LIVE_MODEL_REVIEW')`.
- **Mutual-Exclusion Human Approval `CHECK` (`BKPI-06`):**
  - `(human_review_tier = 'SIMULATED_OUTPUT_REVIEW' AND human_approval_rate_live_pct IS NULL) OR (human_review_tier = 'LIVE_MODEL_REVIEW' AND human_approval_rate_simulated_pct IS NULL)`.
- **Inherited Child Provenance:** `evaluation_sample_results` and `evaluation_human_ratings` omit redundant `telemetry_source` columns and inherit provenance via non-null FK to `evaluation_runs`; every repository read/write on child rows joins through `evaluation_runs` enforcing `WHERE evaluation_runs.telemetry_source = :telemetry_source`.
- **Usage-Ledger Segregation:** Any `usage_records` emitted during an evaluation run MUST set `usage_records.telemetry_source = evaluation_runs.execution_source` (`DETERMINISTIC_SIMULATION` or `LIVE_PROVIDER`)—never `HISTORICAL_DEMO_DATASET`.

---

## 4. Core Deterministic Algorithms & Formulas

### 4.1 Exact 8-Decimal Cost Calculation (`PricingCostEngine`, `NFR-007`)
Using Python `decimal.Decimal` with `QUANT_8 = Decimal("0.00000001")` and `ROUND_HALF_UP`:
- `estimated_input_cost = ((Decimal(input_tokens) * input_rate_per_1m) / Decimal(1_000_000)).quantize(QUANT_8, rounding=ROUND_HALF_UP)`
- `estimated_output_cost = ((Decimal(output_tokens) * output_rate_per_1m) / Decimal(1_000_000)).quantize(QUANT_8, rounding=ROUND_HALF_UP)`
- `estimated_total_cost = (estimated_input_cost + estimated_output_cost).quantize(QUANT_8, rounding=ROUND_HALF_UP)` *(only for `COMPLETE` + priced → `ESTIMATED`)*.
- Aggregations sum exact stored `NUMERIC(18, 8)` values in PostgreSQL first and apply display rounding solely at UI presentation time (4–6 decimals for per-request views; 2 decimals for summary cards; full 8-decimal strings in JSON APIs, tooltips, and CSV exports).

### 4.2 Deterministic Demo Mode Simulator (`DemoExecutionEngine`, `FR-001`, `FR-002`)
- Seeded deterministically from `SHA-256(workload_code + ":" + provider_model + ":" + str(sequence_index))` (no external network calls, no paid keys, zero nondeterminism).
- Pre-configured synthetic domain workload profiles:
  1. **Customer Support (`support_ticket_summarization`):** `task_category = summarization`, typical input `750–1,200` tokens, output `140–240` tokens, `context_chunk_count = 3`.
  2. **Internal Knowledge Management (`km_policy_qa`):** `task_category = knowledge_qa`, baseline `context_chunk_count = 5` (~1,400 input tokens) vs. bloated `context_chunk_count = 15` (~3,900 input tokens, ~250 tokens/chunk), output `200–350` tokens.
  3. **Business Operations (`ops_invoice_extraction`):** `task_category = structured_extraction`, input `1,100–2,100` tokens, output `300–550` tokens, strict JSON schema rubric (synthetic lightweight candidate deterministically exhibits 2/5 schema failures + 1 subtle discount-allocation error to verify `DEMO-04`).
- **Historical Demo Dataset Generator (`FR-008`):** Idempotent seeded generator producing ~25,000–30,000 deterministic `HISTORICAL_DEMO_DATASET` rows across 30 days spanning all 3 domains, `production`/`staging`/`development` environments, intentional `unattributed` (~2.5%), `UNPRICED` (~0.4%), `PARTIAL_ESTIMATED` (~0.3%), and `UNKNOWN_USAGE` (~0.2%) records so `DEMO-02`, `DEMO-03`, and `NFR-001` benchmarks are 100% reproducible.

### 4.3 Core Optimization Detection Rules (`OptimizationDetectionEngine`, `FR-016`)
1. **`ModelTierPolicyRule`:**
   - Groups `usage_records` within active `telemetry_source` and analysis window (`default = 30d`) by `(application, department_team, environment, provider_model, use_case, task_category)`.
   - Joins active `optimization_policies` on `task_category` (or `use_case`) and `pricing_catalog_versions` (`model_tier` order: `lightweight < mid_tier < frontier`).
   - Triggers when `current_model_tier > policy.max_allowed_model_tier`, `estimated_record_count >= policy.min_sample_size`, and slice share of total `ESTIMATED` spend `>= policy.min_cost_share_pct`.
   - Proposes lowest-cost active model matching `policy.max_allowed_model_tier` and computes counterfactual spend strictly across `ESTIMATED` rows. Never cites short output length as proof of quality equivalence.
2. **`PromptBloatRule`:**
   - Computes PostgreSQL `PERCENTILE_CONT(0.50)` and `PERCENTILE_CONT(0.90)` of `input_tokens` and mean `context_chunk_count` per attribution slice (pure metadata, zero raw prompt text).
   - Triggers when `p90_input_tokens > policy.max_p90_input_tokens` and `estimated_record_count >= policy.min_sample_size`.
   - Projects counterfactual input-token reduction (explicitly disclosing modeling assumptions: uniform tokens/chunk, constant request volume & output tokens, unvalidated retrieval recall/completeness per `DEMO-03`).

### 4.4 Deterministic 3-Factor Signal Confidence Matrix (`FR-017`)
For each detected slice:
- $N$ = count of complete priced (`ESTIMATED`) records in slice: `HIGH` ($N \ge 100$), `MEDIUM` ($25 \le N \le 99$), `LOW` ($N < 25$).
- $C$ = `%` of analyzed `ESTIMATED` records triggering rule condition: `HIGH` ($C \ge 80\%$), `MEDIUM` ($50\% \le C < 80\%$), `LOW` ($C < 50\%$).
- $D$ = $\frac{\text{Count}(\texttt{ESTIMATED})}{\text{Total slice records excluding }\texttt{ZERO\_BLOCKED}} \times 100\%$: `HIGH` ($D \ge 98\%$), `MEDIUM` ($90\% \le D < 98\%$), `LOW` ($D < 90\%$).
- **Final Band:** `min_band(band(N), band(C), band(D))`. Whenever $D < 90\%$, confidence is capped at `LOW` and `incomplete_data_warning` lists exact `PARTIAL_ESTIMATED`, `UNPRICED`, and `UNKNOWN_USAGE` counts.

### 4.5 Deterministic Heuristic Quality Proxy Checks (`EvaluationEngine`, `FR-021`)
Each check implements `QualityProxyCheck.evaluate(output_text, latency_ms, rubric) -> ProxyCheckResult`:
1. `JsonSchemaCheck`: parses JSON and validates required keys/types from `fixture.proxy_rubric_json.required_json_fields`.
2. `RequiredFieldsKeywordsCheck`: verifies presence of required section headers, policy citations, or mandatory tokens.
3. `LengthBoundsCheck`: verifies `min_chars <= len(output_text) <= max_chars`.
4. `ErrorFreeCheck`: verifies `execution_status == 'success'` and non-empty response.
5. `LatencySlaCheck`: verifies `latency_ms <= rubric.max_latency_ms`.

### 4.6 Tier 2 Conditional Pre-Request Guardrail Algorithm (`BudgetGuardrailService`, `FR-028`)
- When `ENABLE_TIER2_GUARDRAILS=false` (Tier 1 default): skipped completely; API returns `"guardrail": null`.
- When enabled and a matching active `hard_cap_enabled = true` budget exists in `DETERMINISTIC_SIMULATION`:
  1. For batch `count > 1`, executes **sequentially item-by-item** ($i = 1..N$).
  2. Computes `prior_spend = SUM(estimated_total_cost)` for matching scope in current period (`cost_status = 'ESTIMATED'`).
  3. Computes `pre_req_est = PricingCostEngine.estimate_pre_request_cost(requested_model, est_input_tokens, budget.max_output_tokens_bound, now)`.
  4. If `prior_spend + pre_req_est <= budget.limit_usd` → `ALLOWED`; execute, capture, log `guardrail_events` with `post_request_estimated_cost` (rate-card estimate from captured tokens), `pre_post_estimate_delta_usd = post_request_estimated_cost - pre_request_estimated_cost`, and `provider_reported_cost_usd = NULL` (reserved exclusively for genuine provider-reported actual costs in future `LIVE_PROVIDER` phases).
  5. Else if `hard_cap_action == 'BLOCK'` → skip simulation; persist `usage_records` (`blocked_by_policy`, `ZERO_BLOCKED`, `0.00000000`, `estimated_avoided_cost = pre_req_est`) and `guardrail_events` (`BLOCKED`, `executed_provider_model = NULL`, `post_request_estimated_cost = 0.00000000`, `pre_post_estimate_delta_usd = NULL`, `provider_reported_cost_usd = NULL`); single-request API returns HTTP `429` with persisted `request_id` + `guardrail_result`; batch API records blocked item in `200 OK` summary.
  6. Else (`hard_cap_action == 'FALLBACK_MODEL'`) → substitute `budget.fallback_provider_model`, execute & price under fallback model, attribute `usage_records.provider_model = fallback_provider_model`, log `guardrail_events` (`FALLBACK_ROUTED`, `requested_provider_model`, `executed_provider_model = fallback_provider_model`, `post_request_estimated_cost`, `pre_post_estimate_delta_usd = NULL`, `provider_reported_cost_usd = NULL`).

---

## 5. Frontend State, Provenance & Epistemic Disclosure Rules

1. **Global Provenance Context:** Single top-level `ProvenanceProvider` holding `telemetrySource: TelemetrySource` (default: `'HISTORICAL_DEMO_DATASET'`). Changing the selector resets route filters and scopes every TanStack Query key to `['tokenpilot', telemetrySource, resource, filters]`, making stale cross-source cache bleed impossible.
2. **Un-Dismissible Disclosure Chrome (`NFR-006`):**
   - Persistent top banner showing active `telemetry_source` color-coded badge + *"Estimated Inference Costs (Rate-Card Basis — Not Reconciled Vendor Invoices)"*.
   - Dedicated Data Quality Disclosure Strip showing non-zero `PARTIAL_ESTIMATED`, `UNPRICED`, `UNKNOWN_USAGE`, and `unattributed` counts whenever present.
   - Evaluation Workspace renders explicit banners separating **Deterministic Simulation Results**, **Heuristic Quality Proxies**, and **Human Evaluation of Simulated Outputs** (explicitly noting live-model validation is required for real semantic quality claims).
   - Tier 2 Guardrail Event views (when built) label columns explicitly as **Pre-Request Estimated Cost**, **Post-Request Estimated Cost**, and **Pre/Post Estimate Delta (Rate-Card Basis)** — never "Actual Cost" — and display the mandatory `guardrail_scope_notice` distinguishing rate-card estimates from provider-reported actual costs and PoC guardrails from distributed production caps.
3. **Decimal Display Formatting (`NFR-007`):** Parse API decimal strings via lightweight display formatter (never convert to binary float for arithmetic); show 2 decimals on KPI cards, 4–6 decimals on unit/request rows, and exact 8-decimal strings in hover tooltips and exports.
