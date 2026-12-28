# Database Design Specification — TokenPilot

**Document ID:** TDS-TP-006  
**Phase:** Phase 3 — Technical Design & Repository Preparation  
**Authoritative BRD:** [BUSINESS_REQUIREMENTS.md](file:///c:/Projects/AntiGravity/tokenpilot/docs/BUSINESS_REQUIREMENTS.md) (Version 1.2 — *Draft — Pending Stakeholder Sign-Off*)  
**Frozen Architecture Baseline:** `docs/architecture/` (*Approved, Frozen Implementation Baseline*)  
**Database Engine:** PostgreSQL 16 (`NUMERIC(18, 8)` exact base-10 arithmetic, per `ADR-003`)  
**Date:** 2026-12-28  
**Status:** Ready for Implementation Gate Review *(Schema design specification only — zero Alembic migrations or DDL scripts executed in Phase 3)*

---

## 1. Purpose & Reuse Boundary

This specification translates the logical data model in [DATA_ARCHITECTURE.md](file:///c:/Projects/AntiGravity/tokenpilot/docs/architecture/DATA_ARCHITECTURE.md) and the canonical enums in [TECHNICAL_DESIGN_SPEC.md](file:///c:/Projects/AntiGravity/tokenpilot/docs/design/TECHNICAL_DESIGN_SPEC.md) into implementation-ready PostgreSQL 16 table definitions, constraints, keys, indexes, provenance rules, pricing-lookup guarantees, and Alembic migration sequencing for Phase 4.

- **No Duplication:** The full Mermaid ER diagram remains canonical in [DATA_ARCHITECTURE.md](file:///c:/Projects/AntiGravity/tokenpilot/docs/architecture/DATA_ARCHITECTURE.md#L21-L185); canonical enum literal values remain defined in [TECHNICAL_DESIGN_SPEC.md](file:///c:/Projects/AntiGravity/tokenpilot/docs/design/TECHNICAL_DESIGN_SPEC.md#L18-L32).
- **Zero Financial Float Drift (`NFR-007`):** Every monetary amount uses PostgreSQL `NUMERIC(18, 8)` paired with Python `decimal.Decimal` (`ROUND_HALF_UP`). Every timestamp uses `TIMESTAMPTZ` stored in UTC. Every primary key is `UUID`.

---

## 2. Logical Entity Relationship Model

The schema consists of **11 tables** (8 mandatory Tier 1 tables + 3 optional Tier 2 tables) organized around three bounded aggregates: (1) **Pricing & Usage Ledger**, (2) **Optimization & 4-Tier Evaluation**, and (3) **Tier 2 Budgets & Demo Guardrails**.

| Parent Table | Child Table | Cardinality | Foreign Key Column(s) | `ON DELETE` Rule | Provenance Coupling |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `pricing_catalog_versions` | `usage_records` | `1 : 0..*` | `usage_records.pricing_version_id` | `RESTRICT` | Pricing catalog is global; `usage_records` snapshots immutable `pricing_version_id`. |
| `optimization_policies` | `optimization_recommendations` | `1 : 0..*` | `optimization_recommendations.policy_id` | `RESTRICT` | Policy is global; recommendation carries root `telemetry_source`. |
| `optimization_recommendations` | `evaluation_runs` | `0..1 : 0..*` | `(recommendation_id, telemetry_source)` *(composite FK, `MATCH SIMPLE`)* | `RESTRICT` | **DB-enforced** via `uq_rec_id_provenance`; allows `recommendation_id IS NULL` (standalone) and enforces exact provenance equality when non-null. |
| `evaluation_runs` | `evaluation_sample_results` | `1 : 1..*` | `evaluation_sample_results.evaluation_run_id` | `CASCADE` | Child omits `telemetry_source`; inherits provenance strictly via parent FK join. |
| `evaluation_prompt_fixtures` | `evaluation_sample_results` | `1 : 0..*` | `evaluation_sample_results.fixture_id` | `RESTRICT` | Synthetic fixtures (`is_synthetic_only = TRUE`) are reusable across runs. |
| `evaluation_sample_results` | `evaluation_human_ratings` | `1 : 0..*` | `evaluation_human_ratings.sample_result_id` | `CASCADE` | Child omits `telemetry_source`; inherits provenance via `sample_results → evaluation_runs`; grandchild `human_review_tier` equality is **service-enforced** (§6.2). |
| `budgets` *(Tier 2)* | `budget_alerts` *(Tier 2)* | `1 : 0..*` | `(budget_id, telemetry_source)` *(composite FK)* | `CASCADE` | **DB-enforced** via `uq_budget_id_provenance`; guarantees exact provenance equality. |
| `budgets` *(Tier 2)* | `guardrail_events` *(Tier 2)* | `1 : 0..*` | `(budget_id, telemetry_source)` *(composite FK)* | `RESTRICT` | **DB-enforced** via `uq_budget_id_provenance`; guarantees exact provenance equality. |
| `usage_records` | `guardrail_events` *(Tier 2)* | `1 : 0..1` | `(request_id, telemetry_source)` *(composite FK)* | `RESTRICT` | **DB-enforced** via `uq_usage_id_provenance` (added in Tier 2 migration `002`); guarantees exact provenance equality. |

---

## 3. Tier 1 Versus Tier 2 Table Classification

| Tier | Delivery Gate | Alembic Migration | Tables Included | Count |
| :--- | :--- | :--- | :--- | :---: |
| **Tier 1 (`Must`)** | Mandatory Core MVP Spine (Days 1–10, Milestone M1) | `001_tier1_core` | `pricing_catalog_versions`, `usage_records`, `optimization_policies`, `optimization_recommendations`, `evaluation_prompt_fixtures`, `evaluation_runs`, `evaluation_sample_results`, `evaluation_human_ratings` | **8** |
| **Tier 2 (`Should` — Optional Post-M1)** | Budgets, Soft Alerts & Demo Circuit Breaker (Days 11–13, Milestone M2) | `002_tier2_budgets_guardrails` | `budgets`, `budget_alerts`, `guardrail_events` | **3** |
| **Tier 3 (`Could` — Deferred)** | Unscheduled Post-MVP / Buffer Seams | *None (0 new tables in Phase 1)* | Nullable extension columns already reserved without breaking changes: `pricing_catalog_versions.extension_rates_json` (`OBQ-02`), `usage_records.prompt_fingerprint` & `retry_attempt` & `parent_request_id` (`FR-032`). | **0** |

---

## 4. Complete Table Definitions, Columns, Data Types & Constraints

### 4.1 Tier 1 Tables (`001_tier1_core`)

#### 4.1.1 `pricing_catalog_versions` *(INSERT-Only Append-Only Rate Card)*
- **BRD Refs:** `FR-009`, `FR-011`, `NFR-007`, `OBQ-02`
- **Columns:**

| Column | PostgreSQL Type | Nullability | Default | Notes / Constraints |
| :--- | :--- | :--- | :--- | :--- |
| `pricing_version_id` | `UUID` | `NOT NULL` | `gen_random_uuid()` | `PK` |
| `provider_model` | `VARCHAR(128)` | `NOT NULL` | — | Exact provider+model identifier (e.g., `frontier-chat-v1`); `<> ''` |
| `model_tier` | `VARCHAR(32)` | `NOT NULL` | — | `CHECK IN ('frontier', 'mid_tier', 'lightweight')` |
| `currency` | `VARCHAR(8)` | `NOT NULL` | `'USD'` | `CHECK (currency = 'USD')` in Phase 1 (`ASM-05`) |
| `input_rate_per_1m` | `NUMERIC(18, 8)` | `NOT NULL` | — | USD per 1M input tokens; `CHECK >= 0` |
| `output_rate_per_1m` | `NUMERIC(18, 8)` | `NOT NULL` | — | USD per 1M output tokens; `CHECK >= 0` |
| `effective_from` | `TIMESTAMPTZ` | `NOT NULL` | — | UTC timestamp when rate becomes active (past, current, or future) |
| `extension_rates_json` | `JSONB` | `NULL` | `NULL` | Reserved Phase 2 seam for cached/reasoning/batch rates (`OBQ-02`) |
| `created_at` | `TIMESTAMPTZ` | `NOT NULL` | `NOW()` | Immutable insertion timestamp (UTC) |

- **Unique & Check Constraints:**
  - `uq_pricing_model_effective`: `UNIQUE (provider_model, effective_from)`
  - `ck_pricing_non_negative`: `input_rate_per_1m >= 0 AND output_rate_per_1m >= 0`
  - `ck_pricing_model_non_empty`: `length(btrim(provider_model)) > 0`
- **Strict Immutability Rule:** No `effective_to` column exists; `PricingRepository` exposes zero `UPDATE` or `DELETE` methods.

---

#### 4.1.2 `usage_records` *(Metadata-Only Core Telemetry Ledger)*
- **BRD Refs:** `FR-003`, `FR-004`, `FR-005`, `FR-006`, `FR-007`, `FR-010`, `NFR-001`, `NFR-004`, `NFR-007`, `DEC-08`
- **Privacy Guarantee:** Contains **zero** prompt text or response text columns.
- **Columns:**

| Column | PostgreSQL Type | Nullability | Default | Notes / Constraints |
| :--- | :--- | :--- | :--- | :--- |
| `request_id` | `UUID` | `NOT NULL` | `gen_random_uuid()` | `PK` |
| `occurred_at` | `TIMESTAMPTZ` | `NOT NULL` | `NOW()` | Request execution UTC timestamp (anchors pricing lookup) |
| `telemetry_source` | `VARCHAR(32)` | `NOT NULL` | — | `CHECK IN ('DETERMINISTIC_SIMULATION', 'HISTORICAL_DEMO_DATASET', 'LIVE_PROVIDER')` |
| `execution_status` | `VARCHAR(32)` | `NOT NULL` | — | `CHECK IN ('success', 'error', 'retry', 'blocked_by_policy')` |
| `usage_completeness` | `VARCHAR(32)` | `NOT NULL` | — | `CHECK IN ('COMPLETE', 'PARTIAL', 'MISSING_TOKENS')` |
| `cost_status` | `VARCHAR(32)` | `NOT NULL` | — | `CHECK IN ('ESTIMATED', 'PARTIAL_ESTIMATED', 'ZERO_BLOCKED', 'UNPRICED', 'UNKNOWN_USAGE')` |
| `application` | `VARCHAR(128)` | `NOT NULL` | `'unattributed'` | Attribution Dim 1; `<> ''` |
| `department_team` | `VARCHAR(128)` | `NOT NULL` | `'unattributed'` | Attribution Dim 2; `<> ''` |
| `environment` | `VARCHAR(64)` | `NOT NULL` | `'unattributed'` | Attribution Dim 3; `<> ''` |
| `provider_model` | `VARCHAR(128)` | `NOT NULL` | `'unknown_model'` | Attribution Dim 4; `<> ''` |
| `use_case` | `VARCHAR(128)` | `NOT NULL` | `'unattributed'` | Attribution Dim 5; `<> ''` |
| `task_category` | `VARCHAR(64)` | `NULL` | `NULL` | Optional metadata for `ModelTierPolicyRule` (e.g., `summarization`) |
| `input_tokens` | `INTEGER` | `NULL` | `NULL` | `CHECK (input_tokens IS NULL OR input_tokens >= 0)` |
| `output_tokens` | `INTEGER` | `NULL` | `NULL` | `CHECK (output_tokens IS NULL OR output_tokens >= 0)` |
| `total_tokens` | `INTEGER` | `NULL` | `NULL` | `CHECK (total_tokens IS NULL OR total_tokens >= 0)` |
| `latency_ms` | `INTEGER` | `NOT NULL` | `0` | `CHECK (latency_ms >= 0)` |
| `context_chunk_count` | `INTEGER` | `NULL` | `NULL` | Optional RAG metadata for `PromptBloatRule`; `CHECK >= 0` |
| `retry_attempt` | `INTEGER` | `NULL` | `NULL` | Optional Tier 3 `FR-032` metadata; `CHECK >= 0` |
| `parent_request_id` | `UUID` | `NULL` | `NULL` | Optional Tier 3 `FR-032` retry linkage (logical self-ref, nullable) |
| `pricing_version_id` | `UUID` | `NULL` | `NULL` | `FK -> pricing_catalog_versions(pricing_version_id) ON DELETE RESTRICT` |
| `estimated_input_cost` | `NUMERIC(18, 8)` | `NULL` | `NULL` | `CHECK (>= 0)` when non-null |
| `estimated_output_cost` | `NUMERIC(18, 8)` | `NULL` | `NULL` | `CHECK (>= 0)` when non-null |
| `estimated_total_cost` | `NUMERIC(18, 8)` | `NULL` | `NULL` | **Strictly `NULL`** for `PARTIAL_ESTIMATED`, `UNPRICED`, `UNKNOWN_USAGE` |
| `estimated_partial_cost` | `NUMERIC(18, 8)` | `NULL` | `NULL` | Known lower-bound component for `PARTIAL_ESTIMATED` only |
| `estimated_avoided_cost` | `NUMERIC(18, 8)` | `NULL` | `NULL` | Optional avoided cost on `ZERO_BLOCKED` (never summed into spend) |
| `prompt_fingerprint` | `VARCHAR(128)` | `NULL` | `NULL` | Reserved `NULL` in Tier 1; salted one-way hash only if Tier 3 `FR-032` enabled |

- **Named Relational `CHECK` Invariants (Zero Silent Zero-Filling):**
  - `ck_usage_completeness_tokens`:
    - `(usage_completeness = 'COMPLETE' AND input_tokens IS NOT NULL AND output_tokens IS NOT NULL AND total_tokens = input_tokens + output_tokens)`
    - `OR (usage_completeness = 'PARTIAL' AND ((input_tokens IS NOT NULL AND output_tokens IS NULL) OR (input_tokens IS NULL AND output_tokens IS NOT NULL)) AND total_tokens IS NULL)`
    - `OR (usage_completeness = 'MISSING_TOKENS' AND input_tokens IS NULL AND output_tokens IS NULL AND total_tokens IS NULL)`
  - `ck_usage_cost_status_accounting`:
    - `(cost_status = 'ESTIMATED' AND execution_status <> 'blocked_by_policy' AND usage_completeness = 'COMPLETE' AND pricing_version_id IS NOT NULL AND estimated_input_cost IS NOT NULL AND estimated_output_cost IS NOT NULL AND estimated_total_cost IS NOT NULL AND estimated_partial_cost IS NULL)`
    - `OR (cost_status = 'PARTIAL_ESTIMATED' AND execution_status <> 'blocked_by_policy' AND usage_completeness = 'PARTIAL' AND pricing_version_id IS NOT NULL AND ((estimated_input_cost IS NOT NULL AND estimated_output_cost IS NULL) OR (estimated_input_cost IS NULL AND estimated_output_cost IS NOT NULL)) AND estimated_total_cost IS NULL AND estimated_partial_cost IS NOT NULL)`
    - `OR (cost_status = 'ZERO_BLOCKED' AND execution_status = 'blocked_by_policy' AND usage_completeness = 'COMPLETE' AND input_tokens = 0 AND output_tokens = 0 AND total_tokens = 0 AND estimated_input_cost = 0 AND estimated_output_cost = 0 AND estimated_total_cost = 0 AND estimated_partial_cost IS NULL)`
    - `OR (cost_status = 'UNPRICED' AND execution_status <> 'blocked_by_policy' AND usage_completeness IN ('COMPLETE', 'PARTIAL') AND pricing_version_id IS NULL AND estimated_input_cost IS NULL AND estimated_output_cost IS NULL AND estimated_total_cost IS NULL AND estimated_partial_cost IS NULL)`
    - `OR (cost_status = 'UNKNOWN_USAGE' AND execution_status <> 'blocked_by_policy' AND usage_completeness = 'MISSING_TOKENS' AND estimated_input_cost IS NULL AND estimated_output_cost IS NULL AND estimated_total_cost IS NULL AND estimated_partial_cost IS NULL)`

---

#### 4.1.3 `optimization_policies`
- **BRD Refs:** `FR-016`
- **Columns:**

| Column | PostgreSQL Type | Nullability | Default | Notes / Constraints |
| :--- | :--- | :--- | :--- | :--- |
| `policy_id` | `UUID` | `NOT NULL` | `gen_random_uuid()` | `PK` |
| `rule_code` | `VARCHAR(64)` | `NOT NULL` | — | `CHECK IN ('MODEL_TIER_OVERPROVISIONING', 'PROMPT_CONTEXT_BLOAT')` *(Tier 3 codes added via migration if built)* |
| `use_case` | `VARCHAR(128)` | `NULL` | `NULL` | Target `use_case` (`NULL` = applies by `task_category`) |
| `task_category` | `VARCHAR(64)` | `NULL` | `NULL` | Target `task_category` (e.g., `summarization`, `knowledge_qa`) |
| `max_allowed_model_tier` | `VARCHAR(32)` | `NULL` | `NULL` | Required for `MODEL_TIER_OVERPROVISIONING`; `CHECK IN ('lightweight', 'mid_tier', 'frontier')` |
| `max_p90_input_tokens` | `INTEGER` | `NULL` | `NULL` | Required for `PROMPT_CONTEXT_BLOAT`; `CHECK > 0` |
| `min_sample_size` | `INTEGER` | `NOT NULL` | `25` | Minimum `ESTIMATED` slice count; `CHECK >= 1` |
| `min_cost_share_pct` | `NUMERIC(5, 2)` | `NOT NULL` | `5.00` | Minimum % share of scope spend; `CHECK BETWEEN 0 AND 100` |
| `is_active` | `BOOLEAN` | `NOT NULL` | `TRUE` | Active rule toggle |
| `updated_at` | `TIMESTAMPTZ` | `NOT NULL` | `NOW()` | Last policy modification timestamp (UTC) |

- **Check Constraints:**
  - `ck_policy_rule_params`: `(rule_code = 'MODEL_TIER_OVERPROVISIONING' AND max_allowed_model_tier IS NOT NULL) OR (rule_code = 'PROMPT_CONTEXT_BLOAT' AND max_p90_input_tokens IS NOT NULL)`

---

#### 4.1.4 `optimization_recommendations`
- **BRD Refs:** `FR-016`, `FR-017`, `FR-018`, `FR-019` *(Tier 2 disposition updates)*, `TKPI-06`
- **Columns:**

| Column | PostgreSQL Type | Nullability | Default | Notes / Constraints |
| :--- | :--- | :--- | :--- | :--- |
| `recommendation_id` | `UUID` | `NOT NULL` | `gen_random_uuid()` | `PK` |
| `telemetry_source` | `VARCHAR(32)` | `NOT NULL` | — | Root provenance discriminator (`CHECK` 3 valid sources) |
| `rule_code` | `VARCHAR(64)` | `NOT NULL` | — | Rule that generated this recommendation |
| `policy_id` | `UUID` | `NOT NULL` | — | `FK -> optimization_policies(policy_id) ON DELETE RESTRICT` |
| `application` | `VARCHAR(128)` | `NOT NULL` | — | Slice Attribution Dim 1 |
| `department_team` | `VARCHAR(128)` | `NOT NULL` | — | Slice Attribution Dim 2 |
| `environment` | `VARCHAR(64)` | `NOT NULL` | — | Slice Attribution Dim 3 |
| `provider_model` | `VARCHAR(128)` | `NOT NULL` | — | Slice Attribution Dim 4 |
| `use_case` | `VARCHAR(128)` | `NOT NULL` | — | Slice Attribution Dim 5 |
| `status` | `VARCHAR(48)` | `NOT NULL` | `'NEW'` | `CHECK IN ('NEW', 'UNDER_EVALUATION', 'VALIDATED_CANDIDATE_APPROVED', 'REJECTED', 'DEFERRED')` |
| `confidence_level` | `VARCHAR(16)` | `NOT NULL` | — | `CHECK IN ('HIGH', 'MEDIUM', 'LOW')` |
| `sample_size_n` | `INTEGER` | `NOT NULL` | — | Complete priced (`ESTIMATED`) record count; `CHECK >= 0` |
| `threshold_consistency_pct` | `NUMERIC(5, 2)` | `NOT NULL` | — | Factor $C$; `CHECK BETWEEN 0 AND 100` |
| `data_completeness_pct` | `NUMERIC(5, 2)` | `NOT NULL` | — | Factor $D$; `CHECK BETWEEN 0 AND 100` |
| `excluded_incomplete_count` | `INTEGER` | `NOT NULL` | `0` | Count of `PARTIAL_ESTIMATED` + `UNPRICED` + `UNKNOWN_USAGE` excluded; `CHECK >= 0` |
| `observed_inefficiency` | `TEXT` | `NOT NULL` | — | Mandatory Explainability Element 1 (`<> ''`) |
| `proposed_alternative` | `TEXT` | `NOT NULL` | — | Mandatory Explainability Element 2 (`<> ''`) |
| `projected_cost_delta_usd` | `NUMERIC(18, 8)` | `NOT NULL` | — | Mandatory Element 3 (*Projected Estimate — Unvalidated*) |
| `projected_cost_delta_pct` | `NUMERIC(6, 2)` | `NOT NULL` | — | Percentage delta (`CHECK BETWEEN -100 AND 1000`) |
| `quality_latency_tradeoffs` | `TEXT` | `NOT NULL` | — | Mandatory Explainability Element 4 (`<> ''`) |
| `supporting_evidence_json` | `JSONB` | `NOT NULL` | — | Mandatory Element 6 (sample `request_id`s, percentiles, window, `pricing_version_ids`, excluded counts, `telemetry_source`) |
| `disposition_rationale` | `TEXT` | `NULL` | `NULL` | Populated via Tier 2 `PATCH /disposition` (`FR-019`) |
| `created_at` | `TIMESTAMPTZ` | `NOT NULL` | `NOW()` | UTC creation timestamp |
| `updated_at` | `TIMESTAMPTZ` | `NOT NULL` | `NOW()` | UTC last-updated timestamp |

- **Unique & Check Constraints:**
  - `uq_rec_id_provenance`: `UNIQUE (recommendation_id, telemetry_source)` — composite parent key referenced by `evaluation_runs.fk_eval_rec_provenance` to enforce cross-table provenance equality in PostgreSQL.
  - `ck_rec_incomplete_cap`: `NOT (data_completeness_pct < 90.00 AND confidence_level <> 'LOW')` — enforces the BRD `FR-017` hard rule at the database layer that $>10\%$ incomplete/unpriced/unknown-usage records MUST cap confidence at `LOW`.

---

#### 4.1.5 `evaluation_prompt_fixtures` *(Opt-In Synthetic Evaluation Prompts Only)*
- **BRD Refs:** `FR-020`, `FR-021`, `NFR-004`, `DEC-08`, `US-016`
- **Columns:**

| Column | PostgreSQL Type | Nullability | Default | Notes / Constraints |
| :--- | :--- | :--- | :--- | :--- |
| `fixture_id` | `UUID` | `NOT NULL` | `gen_random_uuid()` | `PK` |
| `application` | `VARCHAR(128)` | `NOT NULL` | — | Target enterprise app |
| `use_case` | `VARCHAR(128)` | `NOT NULL` | — | Target use case (`ticket_summarization`, `policy_qa`, `invoice_extraction`) |
| `domain_name` | `VARCHAR(64)` | `NOT NULL` | — | `Customer Support`, `Internal Knowledge Management`, `Business Operations` |
| `is_synthetic_only` | `BOOLEAN` | `NOT NULL` | `TRUE` | `CHECK (is_synthetic_only = TRUE)` in Phase 1 (`NFR-004`) |
| `prompt_text` | `TEXT` | `NOT NULL` | — | Synthetic PoC prompt text (isolated from `usage_records`) |
| `proxy_rubric_json` | `JSONB` | `NOT NULL` | — | Deterministic rubric (`required_json_fields`, `required_keywords`, `min_chars`, `max_chars`, `max_latency_ms`) |
| `created_at` | `TIMESTAMPTZ` | `NOT NULL` | `NOW()` | UTC creation timestamp |

---

#### 4.1.6 `evaluation_runs` *(Orthogonal 3-Discriminator Provenance & 4-Tier Evidence)*
- **BRD Refs:** `FR-020`, `FR-022`, `FR-023`, `FR-024` *(Tier 2 lock)*, `BKPI-05`, `BKPI-06`
- **Columns:**

| Column | PostgreSQL Type | Nullability | Default | Notes / Constraints |
| :--- | :--- | :--- | :--- | :--- |
| `evaluation_run_id` | `UUID` | `NOT NULL` | `gen_random_uuid()` | `PK` |
| `recommendation_id` | `UUID` | `NULL` | `NULL` | Nullable part of composite FK `fk_eval_rec_provenance (recommendation_id, telemetry_source) -> optimization_recommendations(recommendation_id, telemetry_source) ON DELETE RESTRICT` (`MATCH SIMPLE`) |
| `telemetry_source` | `VARCHAR(32)` | `NOT NULL` | — | Originating analysis/recommendation scope (`DETERMINISTIC_SIMULATION` \| `HISTORICAL_DEMO_DATASET` \| `LIVE_PROVIDER`) |
| `execution_source` | `VARCHAR(32)` | `NOT NULL` | — | How outputs were generated: `CHECK IN ('DETERMINISTIC_SIMULATION', 'LIVE_PROVIDER')` |
| `human_review_tier` | `VARCHAR(32)` | `NOT NULL` | — | `CHECK IN ('SIMULATED_OUTPUT_REVIEW', 'LIVE_MODEL_REVIEW')` |
| `baseline_provider_model` | `VARCHAR(128)` | `NOT NULL` | — | Baseline model identifier |
| `candidate_provider_model` | `VARCHAR(128)` | `NOT NULL` | — | Candidate model identifier |
| `baseline_context_chunks` | `INTEGER` | `NULL` | `NULL` | Optional baseline RAG chunk count (`CHECK >= 0`) |
| `candidate_context_chunks` | `INTEGER` | `NULL` | `NULL` | Optional candidate RAG chunk count (`CHECK >= 0`) |
| `sample_count` | `INTEGER` | `NOT NULL` | — | Number of evaluated fixtures (`CHECK >= 1`) |
| `baseline_estimated_cost_usd` | `NUMERIC(18, 8)` | `NOT NULL` | — | Sum of baseline eligible sample estimated costs (`CHECK >= 0`) |
| `candidate_estimated_cost_usd` | `NUMERIC(18, 8)` | `NOT NULL` | — | Sum of candidate eligible sample estimated costs (`CHECK >= 0`) |
| `heuristic_baseline_pass_pct` | `NUMERIC(5, 2)` | `NOT NULL` | — | `CHECK BETWEEN 0 AND 100` |
| `heuristic_candidate_pass_pct` | `NUMERIC(5, 2)` | `NOT NULL` | — | `CHECK BETWEEN 0 AND 100` |
| `human_approval_rate_simulated_pct` | `NUMERIC(5, 2)` | `NULL` | `NULL` | Populated ONLY for `SIMULATED_OUTPUT_REVIEW`; `CHECK BETWEEN 0 AND 100` |
| `human_approval_rate_live_pct` | `NUMERIC(5, 2)` | `NULL` | `NULL` | Populated ONLY for `LIVE_MODEL_REVIEW` (`FR-031`); `CHECK BETWEEN 0 AND 100` |
| `verdict` | `VARCHAR(48)` | `NULL` | `NULL` | `CHECK IN ('APPROVED_FOR_NEXT_STAGE', 'REJECTED_QUALITY_REGRESSION', 'INCONCLUSIVE')` when non-null |
| `is_immutable` | `BOOLEAN` | `NOT NULL` | `FALSE` | Locked to `TRUE` via Tier 2 `POST /finalize` (`FR-024`) |
| `created_at` | `TIMESTAMPTZ` | `NOT NULL` | `NOW()` | UTC creation timestamp |

- **Named Relational `CHECK` Invariants:**
  - `ck_eval_tier_from_execution`: `(execution_source = 'DETERMINISTIC_SIMULATION' AND human_review_tier = 'SIMULATED_OUTPUT_REVIEW') OR (execution_source = 'LIVE_PROVIDER' AND human_review_tier = 'LIVE_MODEL_REVIEW')`
  - `ck_eval_mutual_excl_approval`: `(human_review_tier = 'SIMULATED_OUTPUT_REVIEW' AND human_approval_rate_live_pct IS NULL) OR (human_review_tier = 'LIVE_MODEL_REVIEW' AND human_approval_rate_simulated_pct IS NULL)`
  - `ck_eval_standalone_provenance`: `(recommendation_id IS NOT NULL) OR (telemetry_source = execution_source)`

---

#### 4.1.7 `evaluation_sample_results` *(Child Table — Inherited Provenance)*
- **BRD Refs:** `FR-020`, `FR-021`, `FR-023`
- **Columns:**

| Column | PostgreSQL Type | Nullability | Default | Notes / Constraints |
| :--- | :--- | :--- | :--- | :--- |
| `sample_result_id` | `UUID` | `NOT NULL` | `gen_random_uuid()` | `PK` |
| `evaluation_run_id` | `UUID` | `NOT NULL` | — | `FK -> evaluation_runs(evaluation_run_id) ON DELETE CASCADE` (provenance parent) |
| `fixture_id` | `UUID` | `NOT NULL` | — | `FK -> evaluation_prompt_fixtures(fixture_id) ON DELETE RESTRICT` |
| `baseline_output_text` | `TEXT` | `NOT NULL` | — | Synthetic baseline output (isolated from `usage_records`) |
| `candidate_output_text` | `TEXT` | `NOT NULL` | — | Synthetic candidate output (isolated from `usage_records`) |
| `baseline_input_tokens` | `INTEGER` | `NOT NULL` | — | `CHECK >= 0` |
| `baseline_output_tokens` | `INTEGER` | `NOT NULL` | — | `CHECK >= 0` |
| `candidate_input_tokens` | `INTEGER` | `NOT NULL` | — | `CHECK >= 0` |
| `candidate_output_tokens` | `INTEGER` | `NOT NULL` | — | `CHECK >= 0` |
| `baseline_latency_ms` | `INTEGER` | `NOT NULL` | — | `CHECK >= 0` |
| `candidate_latency_ms` | `INTEGER` | `NOT NULL` | — | `CHECK >= 0` |
| `baseline_estimated_cost` | `NUMERIC(18, 8)` | `NOT NULL` | — | Exact 8-decimal baseline sample cost (`CHECK >= 0`) |
| `candidate_estimated_cost` | `NUMERIC(18, 8)` | `NOT NULL` | — | Exact 8-decimal candidate sample cost (`CHECK >= 0`) |
| `proxy_checks_json` | `JSONB` | `NOT NULL` | — | Structured array of per-rule Pass/Fail results (`JsonSchemaCheck`, etc.) |
| `baseline_proxies_passed` | `BOOLEAN` | `NOT NULL` | — | `TRUE` iff all configured proxies passed on baseline |
| `candidate_proxies_passed` | `BOOLEAN` | `NOT NULL` | — | `TRUE` iff all configured proxies passed on candidate |

- **Unique Constraint:** `uq_eval_sample_run_fixture`: `UNIQUE (evaluation_run_id, fixture_id)`

---

#### 4.1.8 `evaluation_human_ratings` *(Child Table — Inherited Provenance)*
- **BRD Refs:** `FR-022`, `FR-023`, `BKPI-06`
- **Columns:**

| Column | PostgreSQL Type | Nullability | Default | Notes / Constraints |
| :--- | :--- | :--- | :--- | :--- |
| `rating_id` | `UUID` | `NOT NULL` | `gen_random_uuid()` | `PK` |
| `sample_result_id` | `UUID` | `NOT NULL` | — | `FK -> evaluation_sample_results(sample_result_id) ON DELETE CASCADE` (provenance via parent run) |
| `reviewer_role` | `VARCHAR(64)` | `NOT NULL` | — | E.g., `Domain Application Owner`, `AI Engineering Lead` |
| `human_review_tier` | `VARCHAR(32)` | `NOT NULL` | — | `CHECK IN ('SIMULATED_OUTPUT_REVIEW', 'LIVE_MODEL_REVIEW')`; service enforces exact match with parent `evaluation_runs.human_review_tier` |
| `rating_verdict` | `VARCHAR(16)` | `NOT NULL` | — | `CHECK IN ('Pass', 'Borderline', 'Fail')` |
| `criteria_scores_json` | `JSONB` | `NULL` | `NULL` | Optional rubric sub-scores |
| `reviewer_notes` | `TEXT` | `NULL` | `NULL` | Reviewer qualitative rationale |
| `created_at` | `TIMESTAMPTZ` | `NOT NULL` | `NOW()` | UTC rating timestamp |

---

### 4.2 Tier 2 Tables (`002_tier2_budgets_guardrails` — Optional Post-M1)

#### 4.2.1 `budgets`
- **BRD Refs:** `FR-025`, `FR-026`, `FR-028`
- **Columns:**

| Column | PostgreSQL Type | Nullability | Default | Notes / Constraints |
| :--- | :--- | :--- | :--- | :--- |
| `budget_id` | `UUID` | `NOT NULL` | `gen_random_uuid()` | `PK` |
| `telemetry_source` | `VARCHAR(32)` | `NOT NULL` | — | Strictly single-source bound (`CHECK` 3 valid sources) |
| `period_type` | `VARCHAR(16)` | `NOT NULL` | — | `CHECK IN ('DAILY', 'WEEKLY', 'MONTHLY')` |
| `application` | `VARCHAR(128)` | `NULL` | `NULL` | Optional scope filter (`NULL` = wildcard within `telemetry_source`) |
| `department_team` | `VARCHAR(128)` | `NULL` | `NULL` | Optional scope filter |
| `environment` | `VARCHAR(64)` | `NULL` | `NULL` | Optional scope filter |
| `use_case` | `VARCHAR(128)` | `NULL` | `NULL` | Optional scope filter |
| `limit_usd` | `NUMERIC(18, 8)` | `NOT NULL` | — | `CHECK (limit_usd > 0)` |
| `warning_threshold_pct` | `NUMERIC(5, 2)` | `NOT NULL` | `70.00` | `CHECK (warning_threshold_pct > 0 AND warning_threshold_pct < critical_threshold_pct)` |
| `critical_threshold_pct` | `NUMERIC(5, 2)` | `NOT NULL` | `90.00` | `CHECK (critical_threshold_pct <= 100.00)` |
| `hard_cap_enabled` | `BOOLEAN` | `NOT NULL` | `FALSE` | Demo Mode pre-request circuit breaker toggle (`FR-028`) |
| `hard_cap_action` | `VARCHAR(32)` | `NULL` | `NULL` | `CHECK IN ('BLOCK', 'FALLBACK_MODEL')` when `hard_cap_enabled = TRUE` |
| `fallback_provider_model` | `VARCHAR(128)` | `NULL` | `NULL` | Required when `hard_cap_action = 'FALLBACK_MODEL'` |
| `max_output_tokens_bound` | `INTEGER` | `NOT NULL` | `512` | Upper-bound output tokens for pre-request estimate (`CHECK >= 1`) |
| `is_active` | `BOOLEAN` | `NOT NULL` | `TRUE` | Active toggle |
| `created_at` | `TIMESTAMPTZ` | `NOT NULL` | `NOW()` | UTC creation timestamp |

- **Unique & Check Constraints:**
  - `uq_budget_id_provenance`: `UNIQUE (budget_id, telemetry_source)` — composite parent key referenced by `budget_alerts.fk_alert_budget_provenance` and `guardrail_events.fk_guardrail_budget_provenance` to enforce parent-child provenance equality in PostgreSQL.
  - `ck_budget_hard_cap_config`: `(hard_cap_enabled = FALSE) OR (telemetry_source = 'DETERMINISTIC_SIMULATION' AND hard_cap_action IS NOT NULL AND (hard_cap_action <> 'FALLBACK_MODEL' OR fallback_provider_model IS NOT NULL))` — guarantees Demo Mode hard caps can only activate on `DETERMINISTIC_SIMULATION` in Phase 1.

---

#### 4.2.2 `budget_alerts`
- **BRD Refs:** `FR-026`, `BKPI-03`
- **Columns:**

| Column | PostgreSQL Type | Nullability | Default | Notes / Constraints |
| :--- | :--- | :--- | :--- | :--- |
| `alert_id` | `UUID` | `NOT NULL` | `gen_random_uuid()` | `PK` |
| `budget_id` | `UUID` | `NOT NULL` | — | Composite FK `fk_alert_budget_provenance (budget_id, telemetry_source) -> budgets(budget_id, telemetry_source) ON DELETE CASCADE` |
| `telemetry_source` | `VARCHAR(32)` | `NOT NULL` | — | DB-enforced equal to parent `budgets.telemetry_source` via `fk_alert_budget_provenance` |
| `severity` | `VARCHAR(16)` | `NOT NULL` | — | `CHECK IN ('WARNING', 'CRITICAL', 'BREACHED')` |
| `threshold_pct` | `NUMERIC(5, 2)` | `NOT NULL` | — | Triggered threshold (e.g., `70.00`, `90.00`, `100.00`) |
| `recorded_spend_usd` | `NUMERIC(18, 8)` | `NOT NULL` | — | Cumulative `ESTIMATED` spend at trigger time (`CHECK >= 0`) |
| `utilization_pct` | `NUMERIC(7, 2)` | `NOT NULL` | — | `recorded_spend_usd / limit_usd * 100` (`CHECK >= 0`) |
| `top_use_case` | `VARCHAR(128)` | `NULL` | `NULL` | Top cost-driving `use_case` in the budget scope |
| `triggered_at` | `TIMESTAMPTZ` | `NOT NULL` | `NOW()` | Exact UTC timestamp for `BKPI-03` Breach Lead Time |
| `period_start` | `TIMESTAMPTZ` | `NOT NULL` | — | Budget period start UTC |
| `period_end` | `TIMESTAMPTZ` | `NOT NULL` | — | Budget period end UTC (`CHECK (period_end > period_start)`) |

- **Unique Constraint:** `uq_budget_alert_period_severity`: `UNIQUE (budget_id, period_start, severity)` — prevents duplicate alerts for the same severity in the same budget period.

---

#### 4.2.3 `guardrail_events`
- **BRD Refs:** `FR-028`, `TKPI-05`, `UC-06`
- **Columns:**

| Column | PostgreSQL Type | Nullability | Default | Notes / Constraints |
| :--- | :--- | :--- | :--- | :--- |
| `event_id` | `UUID` | `NOT NULL` | `gen_random_uuid()` | `PK` |
| `budget_id` | `UUID` | `NOT NULL` | — | Composite FK `fk_guardrail_budget_provenance (budget_id, telemetry_source) -> budgets(budget_id, telemetry_source) ON DELETE RESTRICT` |
| `request_id` | `UUID` | `NOT NULL` | — | `UNIQUE`; composite FK `fk_guardrail_usage_provenance (request_id, telemetry_source) -> usage_records(request_id, telemetry_source) ON DELETE RESTRICT` |
| `telemetry_source` | `VARCHAR(32)` | `NOT NULL` | — | DB-enforced equal to both `budgets.telemetry_source` and `usage_records.telemetry_source`; `DETERMINISTIC_SIMULATION` for Phase 1 Demo caps |
| `action_taken` | `VARCHAR(32)` | `NOT NULL` | — | `CHECK IN ('ALLOWED', 'BLOCKED', 'FALLBACK_ROUTED')` |
| `requested_provider_model` | `VARCHAR(128)` | `NOT NULL` | — | Caller's originally requested model |
| `executed_provider_model` | `VARCHAR(128)` | `NULL` | `NULL` | `NULL` if `BLOCKED`; equals `fallback_provider_model` if `FALLBACK_ROUTED` |
| `prior_recorded_spend_usd` | `NUMERIC(18, 8)` | `NOT NULL` | — | Cumulative period `ESTIMATED` spend prior to request (`CHECK >= 0`) |
| `pre_request_estimated_cost` | `NUMERIC(18, 8)` | `NOT NULL` | — | Pre-request rate-card upper-bound estimate (`CHECK >= 0`) |
| `post_request_estimated_cost` | `NUMERIC(18, 8)` | `NOT NULL` | — | Post-execution rate-card estimated cost from captured tokens (`0.00000000` when `BLOCKED`; `CHECK >= 0`) |
| `pre_post_estimate_delta_usd` | `NUMERIC(18, 8)` | `NULL` | `NULL` | Rate-card estimate delta `post_request_estimated_cost - pre_request_estimated_cost` for `ALLOWED`; `NULL` for `BLOCKED` and `FALLBACK_ROUTED` |
| `provider_reported_cost_usd` | `NUMERIC(18, 8)` | `NULL` | `NULL` | Reserved future-phase column for genuine provider-reported actual costs (`CHECK >= 0` when non-null); strictly `NULL` in Demo Mode / Phase 1 |
| `configured_cap_usd` | `NUMERIC(18, 8)` | `NOT NULL` | — | Snapshot of `budgets.limit_usd` at check time (`CHECK > 0`) |
| `occurred_at` | `TIMESTAMPTZ` | `NOT NULL` | `NOW()` | UTC event timestamp |

- **Check Constraints:**
  - `ck_guardrail_action_semantics`:
    - `(action_taken = 'ALLOWED' AND executed_provider_model = requested_provider_model AND pre_post_estimate_delta_usd IS NOT NULL)`
    - `OR (action_taken = 'BLOCKED' AND executed_provider_model IS NULL AND post_request_estimated_cost = 0 AND pre_post_estimate_delta_usd IS NULL)`
    - `OR (action_taken = 'FALLBACK_ROUTED' AND executed_provider_model IS NOT NULL AND executed_provider_model <> requested_provider_model AND pre_post_estimate_delta_usd IS NULL)`
  - `ck_guardrail_provider_cost_live_only`: `provider_reported_cost_usd IS NULL OR telemetry_source = 'LIVE_PROVIDER'` — guarantees Demo Mode (`DETERMINISTIC_SIMULATION`) can never record a provider-reported actual cost, preserving a permanent structural boundary between rate-card estimates (`pre_request_estimated_cost`, `post_request_estimated_cost`, `pre_post_estimate_delta_usd`) and genuine provider-reported actuals if live-provider support is introduced later.

---

## 5. Primary Keys, Foreign Keys & Complete Indexing Plan

| Table | Index Name | Columns | Purpose / Performance Target |
| :--- | :--- | :--- | :--- |
| `pricing_catalog_versions` | `uq_pricing_model_effective` | `(provider_model, effective_from)` *(UNIQUE)* | Prevents duplicate timestamps; enforces INSERT-only ordering. |
| `pricing_catalog_versions` | `idx_pricing_lookup` | `(provider_model, effective_from DESC)` | Sub-millisecond `effective_from <= occurred_at` lookup (`NFR-001` < 25 ms capture). |
| `usage_records` | `idx_usage_prov_time` | `(telemetry_source, occurred_at DESC)` | Time-series dashboard & paginated recent drill-down (`NFR-001`). |
| `usage_records` | `idx_usage_prov_dims` | `(telemetry_source, application, department_team, environment, use_case, provider_model)` | 5-dimension `GROUP BY` and multi-filter breakdown (`NFR-001` < 2.0 s at 50k rows). |
| `usage_records` | `idx_usage_prov_cost_status` | `(telemetry_source, cost_status, execution_status)` | `ESTIMATED` spend sums, `BKPI-02`/`05` eligible counts, `PARTIAL_ESTIMATED`/`UNPRICED`/`UNKNOWN_USAGE` disclosure counts. |
| `usage_records` | `idx_usage_prov_usecase_time` | `(telemetry_source, use_case, occurred_at DESC)` | `FR-016` `ModelTierPolicyRule` & `PromptBloatRule` `PERCENTILE_CONT(0.90)` window scans. |
| `usage_records` *(Tier 2 mig `002`)* | `uq_usage_id_provenance` | `(request_id, telemetry_source)` *(UNIQUE)* | Composite FK target for `guardrail_events.fk_guardrail_usage_provenance`; added only in Tier 2 migration `002` (zero Tier 1 overhead). |
| `optimization_recommendations` | `uq_rec_id_provenance` | `(recommendation_id, telemetry_source)` *(UNIQUE)* | Composite FK target for `evaluation_runs.fk_eval_rec_provenance`. |
| `optimization_recommendations` | `idx_rec_prov_status_created` | `(telemetry_source, status, created_at DESC)` | Provenance-scoped recommendation listing & rule filtering. |
| `evaluation_prompt_fixtures` | `idx_fixture_usecase` | `(use_case, application)` | Fixture selection by domain & use case. |
| `evaluation_runs` | `idx_eval_prov_exec_created` | `(telemetry_source, execution_source, created_at DESC)` | Provenance-scoped evaluation history & parent-join anchor for child tables. |
| `evaluation_runs` | `idx_eval_recommendation` | `(recommendation_id)` | Recommendation-to-evaluation evidence linkage. |
| `evaluation_sample_results` | `idx_sample_eval_run` | `(evaluation_run_id)` | Accelerates parent-joined provenance reads (`evaluation_runs` → child samples). |
| `evaluation_human_ratings` | `idx_rating_sample` | `(sample_result_id)` | Accelerates parent-joined human rating aggregation (`BKPI-06`). |
| `budgets` *(Tier 2)* | `uq_budget_id_provenance` | `(budget_id, telemetry_source)` *(UNIQUE)* | Shared composite FK target for `budget_alerts` and `guardrail_events`. |
| `budgets` *(Tier 2)* | `idx_budgets_prov_active` | `(telemetry_source, is_active)` | Active budget resolution during pre-request check & post-request alerts. |
| `budget_alerts` *(Tier 2)* | `idx_alerts_prov_triggered` | `(telemetry_source, triggered_at DESC)` | Alert feed & `BKPI-03` lead-time calculations. |
| `guardrail_events` *(Tier 2)* | `idx_guardrail_prov_time` | `(telemetry_source, occurred_at DESC)` | Circuit-breaker event log & `TKPI-05` audit queries. |
| `guardrail_events` *(Tier 2)* | `idx_guardrail_budget_provenance` | `(budget_id, telemetry_source)` | Supports parent-side composite FK checks (`fk_guardrail_budget_provenance`), accelerates budget-scoped guardrail event lookups, and avoids unnecessary table scans as `guardrail_events` grows. |

---

## 6. Provenance Enforcement, Composite Foreign Keys & Child-Record Inheritance

### 6.1 Root Provenance & Inherited Child Provenance
1. **Root Provenance Tables:** `usage_records`, `optimization_recommendations`, `evaluation_runs`, `budgets`, `budget_alerts`, and `guardrail_events` all declare `telemetry_source VARCHAR(32) NOT NULL` constrained to the 3 canonical enum values. No repository query may omit `WHERE telemetry_source = :telemetry_source`.
2. **Inherited Child Provenance (`evaluation_sample_results`, `evaluation_human_ratings`):**
   - Child tables intentionally do **not** store a duplicated `telemetry_source` column, eliminating parent-child provenance drift by construction.
   - `EvaluationRepository` prohibits any direct `SELECT`, `INSERT`, or `UPDATE` on child tables without joining `evaluation_runs` and filtering `WHERE evaluation_runs.telemetry_source = :telemetry_source`.
   - On `POST /api/v1/evaluations/{run_id}/ratings`, the repository verifies the target `sample_result_id` belongs to an `evaluation_runs` row matching both `run_id` and the caller's `telemetry_source`, confirms `is_immutable = FALSE`, and copies `evaluation_runs.human_review_tier` onto the inserted `evaluation_human_ratings` row.
3. **Orthogonal Evaluation Provenance & Usage-Ledger Segregation:**
   - Evaluating a `HISTORICAL_DEMO_DATASET` recommendation records `evaluation_runs.telemetry_source = 'HISTORICAL_DEMO_DATASET'` (matching the recommendation) while `execution_source` records `'DETERMINISTIC_SIMULATION'` (or optional `'LIVE_PROVIDER'`).
   - Any `usage_records` emitted during that evaluation MUST set `usage_records.telemetry_source = evaluation_runs.execution_source`—**never** `'HISTORICAL_DEMO_DATASET'`—guaranteeing zero synthetic/live contamination of historical usage totals (`TKPI-02 = 0`).

### 6.2 Cross-Table Provenance Integrity Assessment (DB Composite FKs vs. Service-Enforced)

To prevent cross-provenance corruption even under direct SQL writes while avoiding unnecessary denormalization or trigger complexity, cross-table provenance relationships are enforced as follows:

| Relationship | Columns Checked | Enforcement Layer | PostgreSQL / Service Mechanism | Rationale & Trade-Off |
| :--- | :--- | :--- | :--- | :--- |
| **`evaluation_runs` → `optimization_recommendations`** | `(recommendation_id, telemetry_source)` | **PostgreSQL DB** (`001_tier1_core`) | `uq_rec_id_provenance` + `fk_eval_rec_provenance` (`MATCH SIMPLE`, `ON DELETE RESTRICT`) | **Practical & zero extra columns.** PostgreSQL default `MATCH SIMPLE` cleanly allows `recommendation_id IS NULL` for standalone runs (governed by `ck_eval_standalone_provenance`) while raising `ForeignKeyViolation` if a non-null `recommendation_id` has a mismatched `telemetry_source`. |
| **`budget_alerts` → `budgets`** *(Tier 2)* | `(budget_id, telemetry_source)` | **PostgreSQL DB** (`002_tier2_budgets_guardrails`) | `uq_budget_id_provenance` + `fk_alert_budget_provenance` (`ON DELETE CASCADE`) | Both columns are `NOT NULL` on small operational tables; enforces exact provenance equality at zero trigger complexity. |
| **`guardrail_events` → `budgets`** *(Tier 2)* | `(budget_id, telemetry_source)` | **PostgreSQL DB** (`002_tier2_budgets_guardrails`) | Reuses `uq_budget_id_provenance` + `fk_guardrail_budget_provenance` (`ON DELETE RESTRICT`), indexed on child by `idx_guardrail_budget_provenance (budget_id, telemetry_source)` | Zero additional parent index; prevents linking guardrail events to budgets in another provenance scope while supporting efficient parent-side FK checks and budget-scoped lookups. |
| **`guardrail_events` → `usage_records`** *(Tier 2)* | `(request_id, telemetry_source)` | **PostgreSQL DB** (`002_tier2_budgets_guardrails`) | `ALTER TABLE usage_records ADD CONSTRAINT uq_usage_id_provenance UNIQUE (request_id, telemetry_source)` + `fk_guardrail_usage_provenance` (`ON DELETE RESTRICT`) | **Added strictly in Tier 2 migration `002`** (zero Tier 1 index cost; cleanly dropped on `downgrade 001`). At PoC scale (25k–50k rows), the `(uuid, varchar)` B-tree adds ~2 MB and < 0.1 ms/insert (negligible vs. 25 ms `NFR-001` target) and guarantees cross-provenance request links remain impossible even when future `LIVE_PROVIDER` guardrails are added. *(If Phase 2 partitions `usage_records` by `occurred_at`, revisit unique key partitioning alongside `PK`.)* |
| **`evaluation_human_ratings` → `evaluation_sample_results` → `evaluation_runs`** (`human_review_tier` grandchild equality) | `evaluation_human_ratings.human_review_tier = evaluation_runs.human_review_tier` | **Service / Repository + Negative Integration Tests** | `EvaluationRepository` validates parent run inside the write transaction and derives `human_review_tier` strictly from `evaluation_runs` | Enforcing grandchild equality via composite FK would require denormalizing `human_review_tier` (or `evaluation_run_id`) onto the intermediate `evaluation_sample_results` table plus extra composite unique keys across two tables — unnecessary schema complexity. Verified via explicit negative integration tests in [TEST_STRATEGY.md](file:///c:/Projects/AntiGravity/tokenpilot/docs/design/TEST_STRATEGY.md#L74-L87). |
| **`evaluation_runs` → emitted `usage_records`** | `usage_records.telemetry_source = evaluation_runs.execution_source` (never `HISTORICAL_DEMO_DATASET`) | **Service + Negative Integration Tests** | `usage_records` intentionally has no FK to `evaluation_runs`; `EvaluationService` routes execution capture strictly under `execution_source` | Preserves `usage_records` as a cleanly decoupled append-only telemetry ledger while guaranteeing zero historical-dataset contamination. Verified via explicit negative integration tests in [TEST_STRATEGY.md](file:///c:/Projects/AntiGravity/tokenpilot/docs/design/TEST_STRATEGY.md#L74-L87). |

---

## 7. Pricing Immutability & Effective-Date Lookup

- **Append-Only Enforcement (`FR-011`):**
  - `pricing_catalog_versions` has no `effective_to` column and no mutable status flag. Adding a rate for an existing `provider_model` executes a single `INSERT` with a new `effective_from`. Duplicate `(provider_model, effective_from)` fails with PostgreSQL unique violation mapped to HTTP `409 PRICING_VERSION_DUPLICATE`.
- **Effective-Date Lookup & Future-Dated Isolation:**
  ```sql
  SELECT pricing_version_id, provider_model, model_tier, currency,
         input_rate_per_1m, output_rate_per_1m, effective_from
  FROM pricing_catalog_versions
  WHERE provider_model = :provider_model
    AND effective_from <= :occurred_at
  ORDER BY effective_from DESC
  LIMIT 1;
  ```
  - Backed by `idx_pricing_lookup (provider_model, effective_from DESC)` for an index-only / single-leaf lookup.
  - Versions scheduled with `effective_from > :occurred_at` are strictly ignored for `:occurred_at`. If no version satisfies `effective_from <= :occurred_at`, `PricingCostEngine` sets `pricing_version_id = NULL`, `cost_status = 'UNPRICED'`, and all cost columns `NULL`.
  - Existing `usage_records` retain their immutable `pricing_version_id` FK and calculated 8-decimal snapshot columns forever; inserting a new pricing version never triggers historical recalculation.

---

## 8. Alembic Migration Sequencing *(Phase 4 Target)*

> **Phase 3 Boundary:** No Alembic configuration or migration scripts are created during Phase 3. Migrations are authored strictly in Phase 4 per the sequence below.

| Revision | Filename | Track / Ticket | Scope | Upgrade / Downgrade Verification |
| :--- | :--- | :--- | :--- | :--- |
| **`001`** | `001_tier1_core.py` | Tier 1 (`TP-003`, Days 1–2) | Creates all 8 Tier 1 tables, named `CHECK` constraints, unique constraints (including `uq_rec_id_provenance`), composite FK `fk_eval_rec_provenance`, and all Tier 1 indexes (`idx_pricing_lookup`, 4 `usage_records` composite indexes, recommendation & evaluation indexes). Contains **zero** Tier 2 objects. | Must pass clean `alembic upgrade head`, `alembic downgrade base`, and re-upgrade on empty PostgreSQL 16 DB. |
| **`002`** | `002_tier2_budgets_guardrails.py` | Tier 2 (`TP-024`, Day 11 — **Post-M1 Only**) | Adds `uq_usage_id_provenance` on `usage_records` and creates the 3 Tier 2 tables (`budgets` with `uq_budget_id_provenance`, `budget_alerts`, `guardrail_events`), composite provenance FKs (`fk_alert_budget_provenance`, `fk_guardrail_budget_provenance`, `fk_guardrail_usage_provenance`), rate-card & live-only `CHECK` constraints, and Tier 2 indexes (including `idx_guardrail_budget_provenance (budget_id, telemetry_source)`). Depends on `down_revision = '001'`. | Must pass clean `alembic upgrade head` and `alembic downgrade 001` (dropping `idx_guardrail_budget_provenance`, the other Tier 2 indexes, the 3 Tier 2 tables, and `uq_usage_id_provenance` cleanly without altering any Tier 1 rows). |

- **Migration Safety Rules:**
  - Every `CHECK` constraint, `UNIQUE` constraint, and index uses explicit deterministic naming (`pk_`, `fk_`, `uq_`, `ck_`, `idx_`) via SQLAlchemy `MetaData(naming_convention=...)` so downgrades are 100% deterministic.
  - Seed data (`reference_pricing`, `optimization_policies`, `evaluation_fixtures`, `historical_dataset`) is **not** embedded inside Alembic schema migrations; seeding runs idempotently via `POST /api/v1/demo/seed` or CLI seed script so schema migrations stay fast and reproducible.
