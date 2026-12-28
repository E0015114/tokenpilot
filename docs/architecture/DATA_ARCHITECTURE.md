# Data Architecture — TokenPilot

**Document ID:** ARCH-TP-003  
**Baseline BRD:** [BUSINESS_REQUIREMENTS.md](file:///c:/Projects/AntiGravity/tokenpilot/docs/BUSINESS_REQUIREMENTS.md) (Version 1.2)  
**Date:** 2026-12-28  
**Database Engine:** PostgreSQL 16 (`NUMERIC(18, 8)` exact base-10 arithmetic, per `ADR-003`)  
**Status:** Approved, Frozen Implementation Baseline *(Explicitly approved for implementation planning — Logical Data Model only; no DDL migrations created in Phase 2)*

---

## 1. Data Architecture Principles

1. **Metadata-Only Core Telemetry (`FR-005`, `NFR-004`, `DEC-08`)**: The core `usage_records` entity stores **zero** raw prompt or response text columns. Synthetic evaluation text exists exclusively in isolated opt-in evaluation tables restricted to synthetic PoC fixtures.
2. **Immutable Telemetry Provenance (`FR-003`, `FR-004`, `TKPI-02`)**: Every **root** operational, analytical, recommendation, evaluation, and budget entity (`usage_records`, `optimization_recommendations`, `evaluation_runs`, `budgets`, `budget_alerts`, `guardrail_events`) carries a non-null `telemetry_source` discriminator (`DETERMINISTIC_SIMULATION`, `HISTORICAL_DEMO_DATASET`, `LIVE_PROVIDER`). **Child evaluation entities** (`evaluation_sample_results`, `evaluation_human_ratings`) inherit provenance strictly through their non-null parent FK to `evaluation_runs` (normalized design preventing redundant/divergent provenance columns on child rows), and every child query MUST join through `evaluation_runs` enforcing `WHERE evaluation_runs.telemetry_source = :telemetry_source`. Queries never silently aggregate across distinct provenance values.
3. **Strictly Append-Only Pricing & Exact Decimal Precision (`FR-009`–`FR-011`, `NFR-007`)**: All monetary amounts are stored as exact `NUMERIC(18, 8)` computed via `ROUND_HALF_UP`. `pricing_catalog_versions` is strictly **INSERT-only (zero `UPDATE`s on any column)** keyed by `(provider_model, effective_from)`; requests at timestamp $T$ select the version with the greatest `effective_from <= T` so future-dated versions never affect earlier requests, and `usage_records` stores an immutable snapshot of calculated costs and `pricing_version_id`.
4. **Explicit Edge-Case States — Zero Silent Zero-Filling (`FR-010`)**: Database-level logical invariants guarantee that `PARTIAL_ESTIMATED`, `UNPRICED`, and `UNKNOWN_USAGE` always store `estimated_total_cost IS NULL` (never silently `0.00`).
5. **Strict 4-Tier Evaluation Separation & Orthogonal Provenance (`FR-020`–`FR-023`)**: `evaluation_runs` separates three orthogonal non-null discriminators—`telemetry_source` (originating analysis/recommendation provenance scope), `execution_source` (how baseline/candidate outputs were actually generated: `DETERMINISTIC_SIMULATION` vs. `LIVE_PROVIDER`), and `human_review_tier` (derived strictly from `execution_source`: `SIMULATED_OUTPUT_REVIEW` vs. `LIVE_MODEL_REVIEW`)—plus mutually exclusive `human_approval_rate_simulated_pct` and `human_approval_rate_live_pct` columns. This allows a recommendation discovered in `HISTORICAL_DEMO_DATASET` to be evaluated via either `DETERMINISTIC_SIMULATION` or optional `LIVE_PROVIDER` without duplicating recommendations or mixing usage records.

---

## 2. Logical Entity-Relationship Diagram

```mermaid
erDiagram
    PRICING_CATALOG_VERSIONS ||--o{ USAGE_RECORDS : "prices (immutable FK)"
    OPTIMIZATION_POLICIES ||--o{ OPTIMIZATION_RECOMMENDATIONS : "triggers rule"
    OPTIMIZATION_RECOMMENDATIONS ||--o{ EVALUATION_RUNS : "validated by"
    EVALUATION_PROMPT_FIXTURES ||--o{ EVALUATION_SAMPLE_RESULTS : "supplies synthetic prompt"
    EVALUATION_RUNS ||--|{ EVALUATION_SAMPLE_RESULTS : "contains samples"
    EVALUATION_SAMPLE_RESULTS ||--o{ EVALUATION_HUMAN_RATINGS : "scored by reviewer"
    BUDGETS ||--o{ BUDGET_ALERTS : "raises soft alert"
    BUDGETS ||--o{ GUARDRAIL_EVENTS : "enforces Demo cap"
    USAGE_RECORDS ||--o| GUARDRAIL_EVENTS : "logs policy action"

    PRICING_CATALOG_VERSIONS {
        uuid pricing_version_id PK
        varchar provider_model
        varchar model_tier
        varchar currency
        numeric input_rate_per_1m
        numeric output_rate_per_1m
        timestamptz effective_from
        jsonb extension_rates_json
        timestamptz created_at
    }

    USAGE_RECORDS {
        uuid request_id PK
        timestamptz occurred_at
        varchar telemetry_source
        varchar execution_status
        varchar usage_completeness
        varchar cost_status
        varchar application
        varchar department_team
        varchar environment
        varchar provider_model
        varchar use_case
        varchar task_category
        integer input_tokens
        integer output_tokens
        integer total_tokens
        integer latency_ms
        integer context_chunk_count
        integer retry_attempt
        uuid parent_request_id
        uuid pricing_version_id FK
        numeric estimated_input_cost
        numeric estimated_output_cost
        numeric estimated_total_cost
        numeric estimated_partial_cost
        numeric estimated_avoided_cost
        varchar prompt_fingerprint
    }

    OPTIMIZATION_POLICIES {
        uuid policy_id PK
        varchar rule_code
        varchar use_case
        varchar task_category
        varchar max_allowed_model_tier
        integer max_p90_input_tokens
        integer min_sample_size
        numeric min_cost_share_pct
        boolean is_active
        timestamptz updated_at
    }

    OPTIMIZATION_RECOMMENDATIONS {
        uuid recommendation_id PK
        varchar telemetry_source
        varchar rule_code
        uuid policy_id FK
        varchar application
        varchar department_team
        varchar environment
        varchar provider_model
        varchar use_case
        varchar status
        varchar confidence_level
        integer sample_size_n
        numeric threshold_consistency_pct
        numeric data_completeness_pct
        integer excluded_incomplete_count
        text observed_inefficiency
        text proposed_alternative
        numeric projected_cost_delta_usd
        numeric projected_cost_delta_pct
        text quality_latency_tradeoffs
        jsonb supporting_evidence_json
        text disposition_rationale
        timestamptz created_at
        timestamptz updated_at
    }

    EVALUATION_PROMPT_FIXTURES {
        uuid fixture_id PK
        varchar application
        varchar use_case
        varchar domain_name
        boolean is_synthetic_only
        text prompt_text
        jsonb proxy_rubric_json
        timestamptz created_at
    }

    EVALUATION_RUNS {
        uuid evaluation_run_id PK
        uuid recommendation_id FK
        varchar telemetry_source
        varchar execution_source
        varchar human_review_tier
        varchar baseline_provider_model
        varchar candidate_provider_model
        integer baseline_context_chunks
        integer candidate_context_chunks
        integer sample_count
        numeric baseline_estimated_cost_usd
        numeric candidate_estimated_cost_usd
        numeric heuristic_baseline_pass_pct
        numeric heuristic_candidate_pass_pct
        numeric human_approval_rate_simulated_pct
        numeric human_approval_rate_live_pct
        varchar verdict
        boolean is_immutable
        timestamptz created_at
    }

    EVALUATION_SAMPLE_RESULTS {
        uuid sample_result_id PK
        uuid evaluation_run_id FK
        uuid fixture_id FK
        text baseline_output_text
        text candidate_output_text
        integer baseline_input_tokens
        integer baseline_output_tokens
        integer candidate_input_tokens
        integer candidate_output_tokens
        integer baseline_latency_ms
        integer candidate_latency_ms
        numeric baseline_estimated_cost
        numeric candidate_estimated_cost
        jsonb proxy_checks_json
        boolean baseline_proxies_passed
        boolean candidate_proxies_passed
    }

    EVALUATION_HUMAN_RATINGS {
        uuid rating_id PK
        uuid sample_result_id FK
        varchar reviewer_role
        varchar human_review_tier
        varchar rating_verdict
        jsonb criteria_scores_json
        text reviewer_notes
        timestamptz created_at
    }

    BUDGETS {
        uuid budget_id PK
        varchar telemetry_source
        varchar period_type
        varchar application
        varchar department_team
        varchar environment
        varchar use_case
        numeric limit_usd
        numeric warning_threshold_pct
        numeric critical_threshold_pct
        boolean hard_cap_enabled
        varchar hard_cap_action
        varchar fallback_provider_model
        integer max_output_tokens_bound
        boolean is_active
        timestamptz created_at
    }

    BUDGET_ALERTS {
        uuid alert_id PK
        uuid budget_id FK
        varchar telemetry_source
        varchar severity
        numeric threshold_pct
        numeric recorded_spend_usd
        numeric utilization_pct
        varchar top_use_case
        timestamptz triggered_at
        timestamptz period_start
        timestamptz period_end
    }

    GUARDRAIL_EVENTS {
        uuid event_id PK
        uuid budget_id FK
        uuid request_id FK
        varchar telemetry_source
        varchar action_taken
        varchar requested_provider_model
        varchar executed_provider_model
        numeric prior_recorded_spend_usd
        numeric pre_request_estimated_cost
        numeric post_request_estimated_cost
        numeric pre_post_estimate_delta_usd
        numeric provider_reported_cost_usd
        numeric configured_cap_usd
        timestamptz occurred_at
    }
```

---

## 3. Core Entity Specifications & Indexing Strategy

### 3.1 `usage_records` *(Tier 1 Must — Core Metadata Ledger)*
- **Purpose:** Append-only ledger of every processed LLM request (simulated, seeded historical, or optional live).
- **Privacy Guarantee:** Contains **no** prompt text or response text columns (`FR-005`, `NFR-004`).
- **5-Dimension Attribution Columns (`FR-006`, `FR-007`):** `application`, `department_team`, `environment`, `provider_model`, `use_case` are all `NOT NULL` strings. Missing incoming organizational fields are normalized to `'unattributed'`; missing incoming model becomes `'unknown_model'`.
- **Indexing for `NFR-001` (< 2.0 s p95 on 25k–50k rows):**
  1. `idx_usage_prov_time`: `(telemetry_source, occurred_at DESC)` — accelerates every time-series dashboard query.
  2. `idx_usage_prov_dims`: `(telemetry_source, application, department_team, environment, use_case, provider_model)` — covers 5-dimension `GROUP BY` and multi-filter drill-downs.
  3. `idx_usage_prov_cost_status`: `(telemetry_source, cost_status, execution_status)` — accelerates eligible unit-cost (`BKPI-02`/`05`), `PARTIAL_ESTIMATED`/`UNPRICED`/`UNKNOWN_USAGE` disclosure counters, and budget spend sums.
  4. `idx_usage_prov_usecase_time`: `(telemetry_source, use_case, occurred_at DESC)` — accelerates `FR-016` detection rules and p90 input-token calculations.

### 3.2 `pricing_catalog_versions` *(Tier 1 Must — Strictly Append-Only Rate Card)*
- **Purpose:** Versioned standard input/output per-1M-token USD pricing (`FR-009`, `FR-011`).
- **True Append-Only Versioning Semantics (Zero `UPDATE`s):**
  - `pricing_catalog_versions` is strictly **INSERT-only**—there is **no mutable `effective_to` column** and no application `UPDATE` path on any existing row.
  - A unique constraint on `(provider_model, effective_from)` guarantees deterministic effective-date ordering with zero overlaps or mutation lock contention.
  - **Deterministic Rate Lookup & Future-Dated Version Isolation:** Pricing versions MAY be inserted with future `effective_from` timestamps (e.g., scheduling an upcoming provider price change). For any request occurring at UTC timestamp $T$ (`usage_records.occurred_at`), the pricing lookup selects the single version for `provider_model` with the **greatest `effective_from` satisfying `effective_from <= T`** (`WHERE provider_model = :model AND effective_from <= :T ORDER BY effective_from DESC LIMIT 1`), indexed by `(provider_model, effective_from DESC)`. Versions with `effective_from > T` are strictly excluded for timestamp $T$ and can **never** affect earlier requests; if only future-dated versions exist at $T$, the request is marked `cost_status = UNPRICED` (`estimated_total_cost = NULL`).
  - Historical `usage_records` remain permanently anchored to their `pricing_version_id` FK and calculated snapshot columns (`FR-011`), so inserting any new current or future-dated pricing version never alters historical usage costs.
  - `extension_rates_json` *(nullable JSONB)* reserves a clean non-breaking Phase 2 seam for cached input tokens, reasoning tokens, and batch discounts (`OBQ-02`, `NFR-009`) without adding Phase 1 complexity.

### 3.3 `optimization_policies` & `optimization_recommendations` *(Tier 1 Must; Status Lifecycle Tier 2 Should)*
- **`optimization_policies`** stores configurable task-category-to-model-tier policies and use-case p90 input-token budgets so `FR-016` rules are policy-driven rather than hardcoded.
- **`optimization_recommendations`** stores all **6 mandatory explainability fields** (`FR-017`) plus the explicit 3-factor confidence metrics (`sample_size_n`, `threshold_consistency_pct`, `data_completeness_pct`, `excluded_incomplete_count`) and `telemetry_source`, ensuring `TKPI-06 = 100%` by schema contract.

### 3.4 `evaluation_prompt_fixtures`, `evaluation_runs`, `evaluation_sample_results`, `evaluation_human_ratings` *(Tier 1 Must; Immutable Summary Tier 2 Should)*
- **`evaluation_prompt_fixtures`** carries `is_synthetic_only = TRUE` enforced by check constraint in Phase 1 (`NFR-004`, `DEC-08`) to isolate opt-in synthetic prompts from core telemetry.
- **Orthogonal 3-Discriminator Provenance & Evidence Model on `evaluation_runs` (Zero Conflict, No Duplicate Recommendations):**
  1. **`telemetry_source`** (`NOT NULL` enum: `DETERMINISTIC_SIMULATION` | `HISTORICAL_DEMO_DATASET` | `LIVE_PROVIDER`): Preserves the **originating analysis / recommendation provenance scope**. When `recommendation_id IS NOT NULL`, `evaluation_runs.telemetry_source` MUST equal `optimization_recommendations.telemetry_source` (maintaining direct FK traceability without duplicating recommendations). When `recommendation_id IS NULL` (standalone ad-hoc evaluation), `evaluation_runs.telemetry_source` equals `execution_source`.
  2. **`execution_source`** (`NOT NULL` enum: `DETERMINISTIC_SIMULATION` | `LIVE_PROVIDER`): Records **how baseline and candidate outputs were actually generated** during this evaluation run. `execution_source` is intentionally **orthogonal** to `telemetry_source`:
     - Evaluating a `HISTORICAL_DEMO_DATASET` recommendation in Demo Mode records `telemetry_source = 'HISTORICAL_DEMO_DATASET'` + `execution_source = 'DETERMINISTIC_SIMULATION'` (`human_review_tier = 'SIMULATED_OUTPUT_REVIEW'`).
     - Evaluating a `HISTORICAL_DEMO_DATASET` recommendation against a real live LLM via optional `FR-031` records `telemetry_source = 'HISTORICAL_DEMO_DATASET'` + `execution_source = 'LIVE_PROVIDER'` (`human_review_tier = 'LIVE_MODEL_REVIEW'`).
     - **Strict Usage-Ledger Segregation Invariant:** Any `usage_records` emitted while running an evaluation MUST carry `usage_records.telemetry_source = evaluation_runs.execution_source` (`DETERMINISTIC_SIMULATION` or `LIVE_PROVIDER`)—**never** `HISTORICAL_DEMO_DATASET`. Thus historical, simulated, and live usage records are never mixed in `usage_records` or FinOps spend totals.
  3. **`human_review_tier`** (`NOT NULL` enum: `SIMULATED_OUTPUT_REVIEW` | `LIVE_MODEL_REVIEW`): Enforced by `CHECK` constraint strictly from **`execution_source`** (never from `telemetry_source`): `DETERMINISTIC_SIMULATION → SIMULATED_OUTPUT_REVIEW`; `LIVE_PROVIDER → LIVE_MODEL_REVIEW`. Simulated results can therefore never be misrepresented as live-model semantic proof regardless of originating recommendation scope.
- **Separate Human Approval Metrics (`BKPI-06`):** `evaluation_runs` stores **`human_approval_rate_simulated_pct`** and **`human_approval_rate_live_pct`** as two distinct columns with a mutual-exclusion `CHECK` constraint (`SIMULATED_OUTPUT_REVIEW` requires `human_approval_rate_live_pct IS NULL`; `LIVE_MODEL_REVIEW` requires `human_approval_rate_simulated_pct IS NULL`).
- **Inherited Child-Record Provenance (`evaluation_sample_results`, `evaluation_human_ratings`):** Child tables intentionally omit redundant `telemetry_source` columns and **inherit provenance exclusively through their non-null parent FK chain to `evaluation_runs`**. Every repository query accessing `evaluation_sample_results` or `evaluation_human_ratings` MUST join through `evaluation_runs` enforcing `WHERE evaluation_runs.telemetry_source = :telemetry_source` (and optional `execution_source` filter), indexed by `(telemetry_source, execution_source, created_at DESC)` on `evaluation_runs`. Additionally, `evaluation_human_ratings.human_review_tier` MUST equal its parent `evaluation_runs.human_review_tier`.

### 3.5 `budgets`, `budget_alerts`, `guardrail_events` *(Tier 2 Should)*
- Every budget row binds strictly to one `telemetry_source` (`FR-025`) and optional subset of the 5 attribution dimensions (`NULL` = wildcard within that provenance scope).
- **`budget_alerts`** records exact `triggered_at`, `period_start`, `period_end`, and `severity` (`WARNING` / `CRITICAL` / `BREACHED`) so `BKPI-03` (Breach Lead Time on breaching periods + Breach Avoidance Rate) is computed directly from persisted timestamps.
- **`guardrail_events`** captures `action_taken` (`ALLOWED` | `BLOCKED` | `FALLBACK_ROUTED`), `requested_provider_model`, `executed_provider_model` (`NULL` when `BLOCKED`; equals `fallback_provider_model` when `FALLBACK_ROUTED`), `prior_recorded_spend_usd`, `pre_request_estimated_cost`, `post_request_estimated_cost` (rate-card estimated cost from captured post-execution tokens; `0.00000000` when `BLOCKED`), `pre_post_estimate_delta_usd` (`post_request_estimated_cost - pre_request_estimated_cost` for `ALLOWED`; `NULL` for `BLOCKED` and `FALLBACK_ROUTED` so pre/post estimate delta is never conflated with model-switch cost avoidance), and reserved nullable `provider_reported_cost_usd` (strictly `NULL` in Demo Mode / Phase 1; reserved exclusively for genuine provider-reported actual costs in future `LIVE_PROVIDER` phases so rate-card estimates and provider-reported actuals remain permanently distinct) (`FR-028`, `UC-06`).

---

## 4. Usage Record Lifecycle & Cost-Status Invariants

### 4.1 Usage Record Lifecycle

```mermaid
stateDiagram-v2
    [*] --> Received: Demo Request / Seed Event
    Received --> PreRequestCheck: Tier 2 Demo Cap Active?
    PreRequestCheck --> BlockedCaptured: Cap Exceeded (Action=BLOCK)
    PreRequestCheck --> Executed: Within Cap (or Fallback Model)
    Received --> Executed: No Active Hard Cap
    Executed --> Normalized: Apply Provenance + 5-Dim Fallbacks + Metadata-Only Strip
    Normalized --> Costed: Effective-Date Rate Lookup + 8-Decimal Math
    BlockedCaptured --> Persisted: status=blocked_by_policy, cost_status=ZERO_BLOCKED
    Costed --> Persisted: Immutable Insert (ESTIMATED / PARTIAL_ESTIMATED / UNPRICED / UNKNOWN_USAGE)
    Persisted --> [*]: Queryable Strictly Within telemetry_source
```

### 4.2 Authoritative `usage_completeness` × `cost_status` Invariant Matrix (`FR-005`, `FR-010`)

Every row in `usage_records` MUST satisfy these relational `CHECK` invariants:

| `execution_status` | `usage_completeness` | Effective Pricing Exists? | Resulting `cost_status` | `estimated_input_cost` | `estimated_output_cost` | `estimated_total_cost` | `estimated_partial_cost` | Included in Primary Spend Total & `BKPI-02`/`05`? |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `blocked_by_policy` | `COMPLETE` (`0, 0, 0`) | N/A | **`ZERO_BLOCKED`** | `0.00000000` | `0.00000000` | `0.00000000` | `NULL` | Spend = `$0` (excluded from `BKPI-02`/`05` eligible `success` cohort) |
| `success` / `error` / `retry` | `COMPLETE` (in & out present) | **Yes** | **`ESTIMATED`** | Exact 8-dec | Exact 8-dec | `in + out` (8-dec) | `NULL` | **Yes** (Primary spend total; `success` rows eligible for `BKPI-02`/`05`) |
| `success` / `error` / `retry` | `PARTIAL` (only in OR only out) | **Yes** | **`PARTIAL_ESTIMATED`** | Available or `NULL` | Available or `NULL` | **`NULL`** | Known component (8-dec) | **NO** — Strictly excluded from primary spend totals & unit costs; disclosed separately |
| `success` / `error` / `retry` | `COMPLETE` or `PARTIAL` | **No** (or `unknown_model`) | **`UNPRICED`** | **`NULL`** | **`NULL`** | **`NULL`** | **`NULL`** | **NO** — Surfaced in Unpriced Usage warning; lowers `BKPI-01a` if `unknown_model` |
| `success` / `error` / `retry` | `MISSING_TOKENS` (neither present) | Yes or No | **`UNKNOWN_USAGE`** | **`NULL`** | **`NULL`** | **`NULL`** | **`NULL`** | **NO** — Surfaced in Data Quality warning; impacts `FR-017` completeness $D$ |

---

## 5. Telemetry Provenance Representation (`FR-003`, `FR-004`)

- `telemetry_source` is modeled as a strict controlled enum across every **root** provenance-scoped table (`usage_records`, `optimization_recommendations`, `evaluation_runs`, `budgets`, `budget_alerts`, `guardrail_events`):
  - `'DETERMINISTIC_SIMULATION'`
  - `'HISTORICAL_DEMO_DATASET'`
  - `'LIVE_PROVIDER'`
- **Inherited Child Provenance:** Child evaluation tables (`evaluation_sample_results`, `evaluation_human_ratings`) inherit provenance through their non-null parent FK to `evaluation_runs`; direct unscoped queries against child tables are prohibited in repositories.
- **Immutability:** Application repositories expose **no** `UPDATE` operation on `telemetry_source` or `usage_records` financial columns.
- **Query Enforcement:** All repository signatures accept `telemetry_source: TelemetrySource` as a mandatory positional argument (never `Optional`, never `"ALL"`), guaranteeing `WHERE telemetry_source = :telemetry_source` (directly on root tables, or via `JOIN evaluation_runs` on child evaluation tables) on every analytical, budget, recommendation, evaluation, and export SQL statement (`TKPI-02 = 0`).

---

## 6. Data Retention, Privacy & Future Enterprise Alignment (`NFR-004`, `OBQ-04`)

| Data Class | Phase 1 Storage Policy | Privacy Control | Phase 2 Enterprise Extension |
| :--- | :--- | :--- | :--- |
| **Usage Metadata (`usage_records`)** | Persisted indefinitely in local PoC DB; resettable via Demo seed reset. | Zero raw prompt/response columns (`DEC-08`); optional `prompt_fingerprint` reserved as `NULL` in Tier 1 (salted one-way hash only if Tier 3 `FR-032` enabled). | Configurable per-environment retention TTLs (e.g., 13–36 months FinOps archive). |
| **Synthetic Evaluation Fixtures & Outputs** | Opt-in persistence strictly in `evaluation_prompt_fixtures` and `evaluation_sample_results`. | `is_synthetic_only = TRUE` constraint + UI warning banner prohibiting real customer/employee/financial PII (`US-016`). | InfoSec-approved PII redaction pipeline, field-level encryption, right-to-erasure (`OBQ-04`). |
| **Pricing Versions, Recommendations, Audits** | Append-only / immutable historical records. | No sensitive user payload stored. | Full actor/timestamp audit trail tied to enterprise SSO identity (`STK-05`). |
