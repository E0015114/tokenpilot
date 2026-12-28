# BRD-to-Implementation Traceability Matrix — TokenPilot

**Document ID:** TDS-TP-003  
**Phase:** Phase 3 — Technical Design & Repository Preparation  
**Authoritative BRD:** [BUSINESS_REQUIREMENTS.md](file:///c:/Projects/AntiGravity/tokenpilot/docs/BUSINESS_REQUIREMENTS.md) (Version 1.2 — *Draft — Pending Stakeholder Sign-Off*)  
**Frozen Architecture Baseline:** `docs/architecture/` (*Approved Baseline for Implementation Planning*)  
**Date:** 2026-12-28  
**Status:** Ready for Implementation Gate Review

---

## 1. Functional Requirements Traceability (`FR-001` – `FR-032`)

| BRD ID | Tier / MoSCoW | Architecture Component | Data Entity | API Endpoint(s) | Target Code Path(s) | Backlog Ticket(s) | Verification Test Anchor |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **FR-001** | Tier 1 (`Must`) | Demo Execution Engine | `usage_records` | `POST /api/v1/demo/execute` | `services/demo_execution_service.py`, `api/v1/demo.py`, `pages/DemoConsolePage.tsx` | `TP-007`, `TP-019` | `test_demo_execution.py`, `demo01.spec.ts` |
| **FR-002** | Tier 1 (`Must`) | Demo Execution Engine | `usage_records`, `evaluation_prompt_fixtures` | `GET /api/v1/demo/workloads`, `POST /api/v1/demo/execute` | `services/demo_execution_service.py`, `seeds/evaluation_fixtures.py` | `TP-007`, `TP-014` | `test_deterministic_workloads.py` |
| **FR-003** | Tier 1 (`Must`) | Provenance Guard, Capture | `usage_records` | All ingestion & read endpoints | `core/provenance.py`, `services/capture_service.py` | `TP-002`, `TP-006` | `test_provenance_invariants.py` |
| **FR-004** | Tier 1 (`Must`) | Provenance Guard, All Repos | All root provenance tables + parent-joined eval children | Mandatory `telemetry_source` param on all endpoints | `core/provenance.py`, `repositories/*.py`, `context/ProvenanceContext.tsx` | `TP-002`, `TP-010`, `TP-017` | `test_tkpi02_zero_leakage.py` |
| **FR-005** | Tier 1 (`Must`) | Telemetry & Usage Capture | `usage_records` (metadata-only, `usage_completeness`) | `POST /api/v1/demo/execute`, `GET /api/v1/usage-records` | `services/capture_service.py`, `db/models.py` | `TP-003`, `TP-006` | `test_capture_outcomes_and_privacy.py` |
| **FR-006** | Tier 1 (`Must`) | Attribution Service | `usage_records` (5 NOT NULL dim cols) | `GET /api/v1/analytics/*` | `services/attribution_service.py`, `db/models.py` | `TP-003`, `TP-005` | `test_attribution_schema.py` |
| **FR-007** | Tier 1 (`Must`) | Attribution Service | `usage_records` (`unattributed`/`unknown_model`) | `GET /api/v1/analytics/overview` | `services/attribution_service.py` | `TP-005`, `TP-010` | `test_unattributed_fallback.py` |
| **FR-008** | Tier 1 (`Must`) | Capture + Seed Loader | `usage_records` (`HISTORICAL_DEMO_DATASET`) | `POST /api/v1/demo/seed` | `seeds/historical_dataset.py`, `api/v1/demo.py` | `TP-008` | `test_seed_idempotency.py` |
| **FR-009** | Tier 1 (`Must`) | Pricing & Cost Engine | `pricing_catalog_versions` | `GET/POST /api/v1/pricing/versions` | `services/pricing_service.py`, `repositories/pricing_repo.py`, `pages/PricingCatalogPage.tsx` | `TP-004`, `TP-020` | `test_pricing_effective_date.py` |
| **FR-010** | Tier 1 (`Must`) | Pricing & Cost Engine | `usage_records` (`cost_status`, `NUMERIC(18,8)`) | `POST /api/v1/demo/execute`, `GET /api/v1/usage-records` | `services/pricing_service.py`, `core/decimal_utils.py` | `TP-004`, `TP-006` | `test_tkpi03_decimal_and_edge_cases.py` |
| **FR-011** | Tier 1 (`Must`) | Pricing & Cost Engine | `pricing_catalog_versions` (INSERT-only, `effective_from <= T`) | `POST /api/v1/pricing/versions` | `repositories/pricing_repo.py`, `services/pricing_service.py` | `TP-004` | `test_pricing_immutability_and_future_dates.py` |
| **FR-012** | Tier 1 (`Must`) | Dashboard & Analytics | `usage_records` | `GET /api/v1/analytics/overview`, `/timeseries` | `services/analytics_service.py`, `api/v1/analytics.py`, `pages/DashboardPage.tsx` | `TP-010`, `TP-018` | `test_analytics_overview.py`, `demo01/02.spec.ts` |
| **FR-013** | Tier 1 (`Must`) | Dashboard & Analytics | `usage_records` (4 composite indexes) | `GET /api/v1/analytics/breakdown`, `/usage-records` | `services/analytics_service.py`, `repositories/usage_repo.py`, `pages/DashboardPage.tsx` | `TP-010`, `TP-018` | `test_multidim_filtering.py` |
| **FR-014** | Tier 3 (`Could`) | Dashboard & Analytics *(deferred)* | `usage_records` | Reserved `/api/v1/analytics/anomalies` | Deferred (`TP-D01`) | `TP-D01` | Deferred |
| **FR-015** | Tier 2 (`Should`) | Dashboard & Analytics | `usage_records` | `GET /api/v1/analytics/export` | `services/analytics_service.py`, `api/v1/analytics.py` | `TP-028` | `test_export_provenance_headers.py` |
| **FR-016** | Tier 1 (`Must`) | Optimization Detection Engine | `usage_records`, `optimization_policies` | `GET/PUT /api/v1/optimization/policies`, `POST /api/v1/recommendations/analyze` | `services/detection_engine.py`, `repositories/policy_repo.py` | `TP-011`, `TP-012` | `test_two_core_detection_rules.py` |
| **FR-017** | Tier 1 (`Must`) | Recommendation Engine | `optimization_recommendations` | `GET /api/v1/recommendations`, `/{id}` | `services/recommendation_service.py`, `api/v1/recommendations.py`, `pages/RecommendationsPage.tsx` | `TP-012`, `TP-021` | `test_confidence_matrix_and_tkpi06.py` |
| **FR-018** | Tier 1 (`Must`) | Recommendation Engine, Pricing | `optimization_recommendations`, `pricing_catalog_versions` | `POST /api/v1/recommendations/what-if` | `services/recommendation_service.py`, `pages/RecommendationsPage.tsx` | `TP-013`, `TP-021` | `test_what_if_projections.py`, `demo03.spec.ts` |
| **FR-019** | Tier 2 (`Should`) | Recommendation Engine | `optimization_recommendations` (`status`, `rationale`) | `PATCH /api/v1/recommendations/{id}/disposition` | `services/recommendation_service.py`, `api/v1/recommendations.py` | `TP-029` | `test_recommendation_dispositions.py` |
| **FR-020** | Tier 1 (`Must`) | Evaluation Engine, Demo Exec | `evaluation_runs`, `evaluation_sample_results`, `evaluation_prompt_fixtures` | `GET /api/v1/evaluations`, `/fixtures`, `POST /api/v1/evaluations/run` | `services/evaluation_service.py`, `api/v1/evaluations.py`, `pages/EvaluationPage.tsx` | `TP-014`, `TP-015`, `TP-022` | `test_evaluation_side_by_side.py` |
| **FR-021** | Tier 1 (`Must`) | Evaluation Engine | `evaluation_sample_results` (`proxy_checks_json`) | `POST /api/v1/evaluations/run`, `GET /api/v1/evaluations/{id}` | `services/evaluation_service.py` (5 `QualityProxyCheck` classes) | `TP-015` | `test_heuristic_proxy_checks.py` |
| **FR-022** | Tier 1 (`Must`) | Evaluation Engine | `evaluation_human_ratings` (parent-joined) | `POST /api/v1/evaluations/{id}/ratings` | `services/evaluation_service.py`, `repositories/evaluation_repo.py`, `pages/EvaluationPage.tsx` | `TP-016`, `TP-022` | `test_human_ratings_persistence.py` |
| **FR-023** | Tier 1 (`Must`) | Evaluation Engine + UI | `evaluation_runs` (orthogonal `telemetry_source`, `execution_source`, `human_review_tier`, separate approval cols) | All `/api/v1/evaluations/*` envelopes | `services/evaluation_service.py`, `components/DisclosureBadge.tsx`, `pages/EvaluationPage.tsx` | `TP-015`, `TP-016`, `TP-022` | `test_4tier_provenance_and_disclosures.py`, `demo04.spec.ts` |
| **FR-024** | Tier 2 (`Should`) | Evaluation Engine | `evaluation_runs` (`is_immutable`) | `POST /api/v1/evaluations/{id}/finalize` | `services/evaluation_service.py`, `api/v1/evaluations.py` | `TP-029` | `test_evaluation_immutability.py` |
| **FR-025** | Tier 2 (`Should`) | Budget & Guardrail Module | `budgets` | `GET/POST/PATCH /api/v1/budgets` | `services/budget_guardrail_service.py`, `repositories/budget_repo.py`, `pages/BudgetsGuardrailsPage.tsx` | `TP-024`, `TP-025`, `TP-030` | `test_scoped_budgets.py` |
| **FR-026** | Tier 2 (`Should`) | Budget & Guardrail Module | `budgets`, `budget_alerts` | `GET /api/v1/budgets/alerts` | `services/budget_guardrail_service.py`, `api/v1/budgets.py` | `TP-025`, `TP-030` | `test_budget_alerts_and_bkpi03.py` |
| **FR-027** | Tier 3 (`Could`) | Budget & Guardrail *(deferred)* | `usage_records`, `budgets` | Reserved `/api/v1/guardrails/dry-run` | Deferred (`TP-D02`) | `TP-D02` | Deferred |
| **FR-028** | Tier 2 (`Should`) | Budget & Guardrail, Demo Exec | `budgets`, `guardrail_events`, `usage_records` | `POST /api/v1/demo/execute` (`429`/batch/fallback), `GET /api/v1/guardrails/events` | `services/budget_guardrail_service.py`, `services/demo_execution_service.py`, `pages/BudgetsGuardrailsPage.tsx` | `TP-026`, `TP-027`, `TP-030` | `test_circuit_breaker_429_batch_fallback.py`, `demo05.spec.ts` |
| **FR-029** | Tier 3 (`Could`) | Frontend SPA *(deferred)* | UI state only | N/A | Deferred (`TP-D03`) | `TP-D03` | Deferred |
| **FR-030** | Won't (Post-MVP) | Out of Scope | N/A | N/A | Out of Scope | N/A | N/A |
| **FR-031** | Tier 3 (`Could`) | Demo Exec (`ModelExecutionPort`), Eval | `usage_records` (`LIVE_PROVIDER`), `evaluation_runs` | `POST /api/v1/evaluations/run` *(disabled by default)* | Extension seam only (`TP-D04`) | `TP-D04` | `test_live_provider_disabled_by_default.py` |
| **FR-032** | Tier 3 (`Could`) | Optimization Detection *(deferred)* | `usage_records` (`prompt_fingerprint`) | `POST /api/v1/recommendations/analyze` *(extension)* | Extension seam only (`TP-D05`) | `TP-D05` | Deferred |

---

## 2. Non-Functional Requirements Traceability (`NFR-001` – `NFR-012`)

| BRD ID | Technical Enforcement Mechanism | Backlog Ticket(s) | Verification Artifact |
| :--- | :--- | :--- | :--- |
| **NFR-001** | 4 composite PostgreSQL indexes + SQLAlchemy Core SQL aggregation | `TP-003`, `TP-010`, `TP-031` | `tests/benchmarks/run_nfr001_benchmark.py` (1,000 req + 100 queries on 25k–50k rows) |
| **NFR-002** | Fail-open soft alert observer; explicit Demo Mode fail-closed circuit breaker; RFC 7807 handlers | `TP-002`, `TP-025`, `TP-026` | `test_error_handling_and_fail_safe.py` |
| **NFR-003** | Non-null `telemetry_source` on root tables, parent-joined eval children, immutable `pricing_version_id` | `TP-002`, `TP-003`, `TP-014` | `test_tkpi02_zero_leakage.py` |
| **NFR-004** | Zero prompt/response columns on `usage_records`; `is_synthetic_only=TRUE` on fixtures; `ALLOW_RAW_USAGE_PAYLOADS=false` | `TP-001`, `TP-003`, `TP-006`, `TP-014` | `test_capture_outcomes_and_privacy.py` |
| **NFR-005** | Deterministic Demo simulator + seeded 30-day dataset; Tier 1 exit gate (`DEMO-01`–`04`), Tier 2 (`DEMO-05`) | `TP-007`, `TP-008`, `TP-023`, `TP-032` | Playwright E2E smoke suite (`zero paid keys`) |
| **NFR-006** | Mandatory `meta` disclosure envelopes + un-dismissible UI banners + 4-tier eval labels | `TP-002`, `TP-017`, `TP-021`, `TP-022` | `test_disclosure_contracts.py` + Vitest UI tests |
| **NFR-007** | Python `Decimal` `ROUND_HALF_UP` + PostgreSQL `NUMERIC(18,8)` + string JSON serialization | `TP-003`, `TP-004`, `TP-017` | `test_tkpi03_decimal_and_edge_cases.py` (`0.00000000` variance) |
| **NFR-008** | Guided React/TypeScript SPA workflows requiring zero raw SQL/CLI queries | `TP-018`–`TP-023` | Unassisted UI walkthrough of `DEMO-01` & `DEMO-02` |
| **NFR-009** | `ModelExecutionPort`, `OptimizationRule`, `QualityProxyCheck`, `extension_rates_json` seams | `TP-003`, `TP-007`, `TP-011`, `TP-015` | Extensibility unit tests (add synthetic model & rule) |
| **NFR-010** | Env-only secrets, `.env` gitignored, localhost CORS, `ENABLE_LIVE_PROVIDER=false` default | `TP-001`, `TP-002`, `TP-033` | Secret scan & default-config audit |
| **NFR-011** | Single PostgreSQL 16 Docker Compose container + local Uvicorn + Vite | `TP-001`, `TP-034` | Clean-machine startup verification (`scripts/verify_clean_start.ps1`) |
| **NFR-012** | Strict Modular Monolith layering (`api → services → repositories → db`) | `TP-002`–`TP-022` | Static import/layering review (`mypy --strict`, `ruff`) |

---

## 3. KPI, User Story & Demo Scenario Traceability

| KPI / Artifact | Computation / Workflow Owner | Backlog Ticket(s) | Milestone Gate |
| :--- | :--- | :--- | :--- |
| **`BKPI-01` (`BKPI-01a/b`)** (Request & Spend Attribution Coverage) | `AttributionService.compute_coverage()` → `GET /api/v1/analytics/overview` | `TP-005`, `TP-010`, `TP-018` | **M1 (Tier 1)** |
| **`BKPI-02`** (Eligible Unit Cost + Coverage) | `DashboardAnalyticsService.get_overview()` (aligned `success + COMPLETE + ESTIMATED`) | `TP-010`, `TP-018` | **M1 (Tier 1)** |
| **`BKPI-03`** (Breach Lead Time & Breach Avoidance) | `BudgetGuardrailService.list_alerts()` from `budget_alerts` timestamps | `TP-025`, `TP-030` | **M2 (Tier 2 Opt.)** |
| **`BKPI-04`** (Recommendation Eval & Disposition Rate) | `RecommendationService` + `EvaluationService` summary counts | `TP-012`, `TP-029` | **M1 / M2** |
| **`BKPI-05`** (Eligible Unit Cost Delta + Coverage) | `EvaluationService` (`cost_comparison_bkpi_05`, strictly qualified by provenance) | `TP-015`, `TP-022` | **M1 (Tier 1)** |
| **`BKPI-06`** (Separated Proxy / Simulated / Live Rates) | `EvaluationService` (`evaluation_runs` mutually exclusive columns) | `TP-015`, `TP-016`, `TP-022` | **M1 (Tier 1)** |
| **`TKPI-01`–`TKPI-06`** (Technical Invariants) | Automated `pytest` invariant suites + `run_nfr001_benchmark.py` | `TP-009`, `TP-016`, `TP-027`, `TP-031` | **M1 / M2 / M3** |
| **`US-001`–`US-008`, `US-016`** (Tier 1 Must Stories) | Full Tier 1 backend + SPA spine (`DEMO-01`, `DEMO-02` core, `DEMO-03` core, `DEMO-04`) | `TP-001`–`TP-023`, `TP-035` | **M1 (Day 10) / M3** |
| **`US-009`, `US-010`, `US-013`, `US-014`** (Tier 2 Should) | Budgets, Alerts, Demo Circuit Breaker (`DEMO-05`), Exports, Lifecycle, Eval Lock | `TP-024`–`TP-030` | **M2 (Day 13 Opt.)** |
| **`US-011`, `US-012`, `US-015`, `US-017`, `US-018`** (Tier 3) | Explicitly deferred backlog (`TP-D01`–`TP-D05`) | `TP-D01`–`TP-D05` | **Post-MVP / Buffer** |
