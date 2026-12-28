# Architecture Overview — TokenPilot

**Document ID:** ARCH-TP-001  
**Baseline BRD:** [BUSINESS_REQUIREMENTS.md](file:///c:/Projects/AntiGravity/tokenpilot/docs/BUSINESS_REQUIREMENTS.md) (Version 1.2)  
**Date:** 2026-12-28  
**Role:** Enterprise Solution Architect / Principal AI Engineer / Technical Lead  
**Target Delivery Horizon:** ~3-Week Single-Engineer Functional PoC (Modular Monolith)  
**Status:** Approved, Frozen Implementation Baseline *(Explicitly approved for implementation planning)*

---

## 1. Business & Technical Context

TokenPilot is an Enterprise LLM FinOps & Optimization Platform designed to provide consolidated estimated cost transparency, five-dimensional enterprise attribution, evidence-based optimization discovery, quality-aware baseline-versus-candidate evaluation, and practical spend guardrails across deployed LLM applications (**Customer Support**, **Internal Knowledge Management**, and **Business Operations**).

### 1.1 Approved Core MVP Journey (Tier 1 Mandatory Spine)
Every architectural decision prioritizes delivering this complete, functional end-to-end workflow without paid LLM API dependencies:

```
Demo Request Execution → Usage Capture → Estimated Cost Calculation → Five-Dimensional Attribution → FinOps Dashboard → Optimization Recommendations → Evaluation
```

Tier 2 capabilities (scoped budgets, soft threshold alerts, functional Demo Mode pre-request circuit breaker, CSV/JSON exports, recommendation lifecycle tracking, and persisted evaluation evidence records) are designed cleanly into the architecture and sequenced **only after** Tier 1 is functional. Tier 3 capabilities (anomaly indicators, dry-run policy simulation, persona focus views, optional live-provider comparison `FR-031`, and secondary duplicate/retry detection `FR-032`) remain isolated behind clean extension seams and deferred unless schedule buffer permits.

### 1.2 Telemetry Provenance Model (`FR-003`, `FR-004`, `TKPI-02`)
The system enforces strict logical and query-level separation across exactly three telemetry sources:
1. **`DETERMINISTIC_SIMULATION`** — Real-time simulated LLM requests executed in Demo Mode with zero external API spend.
2. **`HISTORICAL_DEMO_DATASET`** — Repeatable seeded multi-week enterprise dataset for trend, attribution, and optimization demonstrations.
3. **`LIVE_PROVIDER`** — Optional, disabled-by-default extension (`FR-031`) for user-supplied live provider credentials.

No analytics view, budget, recommendation, evaluation, or export may silently combine records across distinct `telemetry_source` values.

---

## 2. Architecture Principles

| Principle ID | Principle | Concrete Architectural Enforcement | BRD Traceability |
| :--- | :--- | :--- | :--- |
| **AP-01** | **Modular Monolith Over Premature Distribution** | Single deployable backend service with strict internal Python module boundaries and explicit service interfaces; zero microservices, message brokers, or Kubernetes in Phase 1. | `NFR-011`, `NFR-012` |
| **AP-02** | **Provenance Segregation by Construction** | Every analytics, budget, recommendation, evaluation, and export API and repository method requires an explicit non-null `telemetry_source` enum parameter; no `"ALL"` aggregation mode exists. | `FR-003`, `FR-004`, `NFR-003`, `TKPI-02` |
| **AP-03** | **Privacy-First Metadata-Only Default** | Core `usage_records` schema has **zero** raw prompt/response text columns; synthetic evaluation prompts live in a separate opt-in table gated for synthetic PoC data only. | `FR-005`, `NFR-004`, `DEC-08` |
| **AP-04** | **Deterministic Financial Accounting Integrity** | All monetary math uses Python `decimal.Decimal` quantized to 8 decimals (`ROUND_HALF_UP`) backed by PostgreSQL `NUMERIC(18, 8)`. `pricing_catalog_versions` is strictly INSERT-only append-only (zero `UPDATE`s); `PARTIAL_ESTIMATED`, `UNPRICED`, and `UNKNOWN_USAGE` always store `estimated_total_cost = NULL` (never silently `0.00`). | `FR-009`–`FR-011`, `NFR-007`, `TKPI-03` |
| **AP-05** | **Epistemic Transparency in Every Contract** | API envelopes and UI shells carry explicit, non-optional disclosure flags distinguishing rate-card estimates from vendor invoices, unvalidated projections from realized savings, and all 4 evaluation evidence tiers. | `FR-010`, `FR-012`, `FR-017`, `FR-023`, `NFR-006` |
| **AP-06** | **Evidence-Based, Pluggable Optimization Rules** | Core optimization engine executes two deterministic, metadata-compatible rules (`ModelTierPolicyRule`, `PromptBloatRule`) with a deterministic 3-factor confidence matrix (`N`, `C`, `D`) and an explicit plugin seam for future rules (`FR-032`). | `FR-016`, `FR-017`, `FR-018`, `NFR-009` |
| **AP-07** | **Honest Guardrail Boundaries** | Demo Mode circuit breaker executes a clean single-node pre-request budget check with explicit estimation-variance logging, avoiding distributed lock infrastructure and clearly distinguishing PoC guardrail behavior from strict distributed production guarantees. | `FR-028`, `NFR-002`, `UC-06` |
| **AP-08** | **Zero Paid-API Demo Reproducibility** | Seeded deterministic simulator and fixtures allow 100% of Tier 1 and Tier 2 demonstrations to run locally with repeatable outputs and zero external credentials. | `FR-001`, `FR-002`, `NFR-005` |

---

## 3. System Context Diagram

```mermaid
flowchart TB
    subgraph Users["Enterprise Stakeholders & Users (Illustrative Roles)"]
        ENG["AI Engineering Lead (PER-01)<br/>Optimization & Evaluation"]
        FIN["FinOps Analyst (PER-02)<br/>Attribution, Spend & Budgets"]
        APP["Domain App Owner (PER-03)<br/>Quality Review & Sign-Off"]
        OPS["AI Platform Ops (PER-04)<br/>Pricing Catalog & Guardrails"]
    end

    subgraph TP["TokenPilot Platform (Phase 1 Modular Monolith)"]
        UI["TokenPilot Web SPA<br/>(React + TypeScript + Recharts)"]
        API["TokenPilot Core API<br/>(Python + FastAPI Modular Monolith)"]
        DB[("PostgreSQL 16<br/>(NUMERIC(18,8) + Provenance Checks)")]
    end

    subgraph External["External / Optional Boundaries"]
        SEED["Seeded Multi-Domain Fixtures<br/>(HISTORICAL_DEMO_DATASET &<br/>Synthetic Eval Prompts)"]
        LIVE["Optional Live LLM Provider API<br/>(Disabled by Default — FR-031 Tier 3)"]
    end

    ENG & FIN & APP & OPS -->|"HTTPS / Local HTTP"| UI
    UI -->|"Versioned REST JSON (/api/v1)"| API
    API -->|"SQLAlchemy 2.0 (Parameterized)"| DB
    SEED -->|"Idempotent Loader (CLI / Startup)"| API
    API -. "Opt-in Only (User API Key,<br/>Tagged LIVE_PROVIDER)" .-> LIVE
```

---

## 4. High-Level Component Architecture

TokenPilot uses a **layered Modular Monolith** inside a single FastAPI application paired with a React/TypeScript SPA. Modules communicate strictly through typed Python service interfaces and shared domain DTOs, keeping persistence isolated inside repositories. **Solid borders/links denote Tier 1 Mandatory MVP (`Must`); dashed borders/links denote Tier 2 Post-Gate Capabilities (`Should`, optional under schedule pressure).**

```mermaid
flowchart LR
    classDef tier1 fill:#eef6ff,stroke:#1d4ed8,stroke-width:2px,color:#0f172a
    classDef tier2 fill:#fff7ed,stroke:#c2410c,stroke-width:2px,stroke-dasharray: 5 5,color:#431407
    classDef data fill:#f1f5f9,stroke:#334155,stroke-width:2px,color:#0f172a

    subgraph Frontend["Presentation Layer (React + TypeScript SPA)"]
        subgraph UI_T1["Tier 1 Mandatory Views (Must)"]
            UI_DASH["FinOps Dashboard &<br/>Attribution Explorer"]:::tier1
            UI_DEMO["Demo Execution<br/>Console"]:::tier1
            UI_OPT["Optimization Insights &<br/>What-If Simulator"]:::tier1
            UI_EVAL["Side-by-Side 4-Tier<br/>Evaluation Workspace"]:::tier1
            UI_PRICE["Pricing Catalog<br/>Viewer / Manager"]:::tier1
        end
        subgraph UI_T2["Tier 2 Optional Views (Should — Post-M1)"]
            UI_BUD["Budgets, Soft Alerts &<br/>Demo Circuit Breaker UI"]:::tier2
            UI_EXP["Provenance Export &<br/>Disposition / Lock Controls"]:::tier2
        end
    end

    subgraph API_Layer["API & Contract Layer (/api/v1 — FastAPI + Pydantic v2)"]
        REST["REST Routers + Strict Provenance Validator +<br/>Epistemic Disclosure Envelopes + RFC 7807 Errors"]:::tier1
    end

    subgraph Core_Domain["Tier 1 Mandatory Core Modules (Must)"]
        EXEC["1. Demo Execution<br/>Engine"]:::tier1
        PROV["2. Provenance<br/>Guard"]:::tier1
        CAPT["3. Telemetry &<br/>Usage Capture"]:::tier1
        ATTR["4. Attribution<br/>Service"]:::tier1
        PRICE["5. Pricing & Cost<br/>Engine (INSERT-only)"]:::tier1
        DASH["6. Dashboard &<br/>Analytics Service"]:::tier1
        OPT_D["7. Optimization<br/>Detection Engine"]:::tier1
        REC["8. Recommendation<br/>& Confidence Engine"]:::tier1
        EVAL["9. Evaluation &<br/>Proxy Engine"]:::tier1
    end

    subgraph Tier2_Mod["Tier 2 Optional Module (Should — Post-M1)"]
        BUD["10. Budget & Demo<br/>Circuit Breaker"]:::tier2
    end

    subgraph Persistence["Data Access Layer (Tier 1 Core + Tier 2 Repo)"]
        REPO["11. Repositories (SQLAlchemy 2.0)<br/>Provenance-Scoped Queries"]:::data
        PG[("PostgreSQL 16")]:::data
    end

    UI_T1 --> REST
    UI_T2 -. "Tier 2 Routes" .-> REST
    REST --> EXEC & DASH & REC & EVAL & PRICE
    REST -. "Tier 2 Routes" .-> BUD
    EXEC -. "Conditional Pre-Request<br/>Check (When Tier 2 Active)" .-> BUD
    EXEC --> CAPT
    CAPT --> PROV
    CAPT --> ATTR
    CAPT --> PRICE
    CAPT --> REPO
    CAPT -. "Post-Request Alert Hook" .-> BUD
    DASH --> PROV & REPO
    OPT_D --> PROV & REPO
    REC --> OPT_D & PRICE & REPO
    EVAL --> EXEC & PRICE & PROV & REPO
    BUD -.-> PROV & PRICE & REPO
    REPO --> PG
```

---

## 5. Component Responsibilities Summary

*(Detailed module interfaces, internal logic, and dependency contracts are specified in [COMPONENT_DESIGN.md](file:///c:/Projects/AntiGravity/tokenpilot/docs/architecture/COMPONENT_DESIGN.md).)*

| # | Module | Tier | Core Responsibility |
| :--- | :--- | :--- | :--- |
| **1** | **Demo Request Execution Engine** | Tier 1 (`Must`) | Deterministic synthetic LLM simulation (single & sequential per-item batch) across Customer Support, Internal KM, and Business Operations with zero external API keys; conditionally invokes Tier 2 pre-request guardrail hook when enabled (`guardrail = null` when disabled) supporting `ALLOWED`, `BLOCKED` (`ZERO_BLOCKED`), and `FALLBACK_ROUTED` (attributed/priced under the executed fallback model); cleanly separates disabled-by-default `LIVE_PROVIDER` seam (`FR-031`). |
| **2** | **Provenance Management (`ProvenanceGuard`)** | Tier 1 (`Must`) | Enforces valid `telemetry_source` enums on ingestion and mandatory single-source scoping across every query, aggregation, budget, recommendation, evaluation, and export (`TKPI-02 = 0`). |
| **3** | **Telemetry & Usage Capture Service** | Tier 1 (`Must`) | Normalizes request outcomes (`success`, `error`, `retry`, `blocked_by_policy`), evaluates `usage_completeness` (`COMPLETE`, `PARTIAL`, `MISSING_TOKENS`), enforces metadata-only default (`DEC-08`), orchestrates attribution and costing, and persists immutable usage records. |
| **4** | **Attribution Service** | Tier 1 (`Must`) | Validates the 5 mandatory attribution dimensions (`application`, `department_team`, `environment`, `provider_model`, `use_case`), applies canonical `unattributed` / `unknown_model` fallbacks without dropping records, and computes `BKPI-01a` (Request-Weighted) and `BKPI-01b` (Spend-Weighted). |
| **5** | **Pricing & Cost Calculation Engine** | Tier 1 (`Must`) | Manages strictly **INSERT-only, append-only** effective-dated standard input/output model pricing (`pricing_catalog_versions`, unique `(provider_model, effective_from)`, zero `UPDATE`s), performs exact 8-decimal `ROUND_HALF_UP` costing, assigns `ESTIMATED` / `PARTIAL_ESTIMATED` / `ZERO_BLOCKED` / `UNPRICED` / `UNKNOWN_USAGE`, and prevents historical cost mutation. |
| **6** | **Dashboard & Analytics Service** | Tier 1 (`Must`) | Computes provenance-segregated spend totals (strictly `ESTIMATED`), 5-dimension breakdowns, eligible unit costs (`BKPI-02`) with Eligibility Coverage, separate `PARTIAL_ESTIMATED`/`UNPRICED`/`UNKNOWN_USAGE` disclosures, drill-down queries, and Tier 2 provenance-stamped exports (`FR-015`). |
| **7** | **Optimization Detection Engine** | Tier 1 (`Must`) | Runs the two core metadata-compatible detection rules: `ModelTierPolicyRule` (task category + tier policy + usage concentration) and `PromptBloatRule` (input token percentiles + prompt metadata), with a clean rule interface for Tier 3 `FR-032`. |
| **8** | **Recommendation Engine** | Tier 1 (`Must`) | Transforms detection findings into mandatory 6-element explainable recommendations (`FR-017`), computes deterministic 3-factor Signal Confidence ($N, C, D$ min-band), executes counterfactual "What-If" projections (`FR-018`), and manages Tier 2 lifecycle dispositions (`FR-019`). |
| **9** | **Evaluation Engine** | Tier 1 (`Must`) | Runs provenance-scoped baseline-versus-candidate comparisons (`evaluation_runs.telemetry_source` + `execution_source` + `human_review_tier`), executes deterministic Heuristic Quality Proxy checks (`FR-021`), records structured human ratings (`FR-022`) into separate `human_approval_rate_simulated_pct` / `human_approval_rate_live_pct` columns, enforces 4-tier evidence separation (`FR-023`), and persists Tier 2 immutable evaluation summaries (`FR-024`). |
| **10** | **Budget & Guardrail Module** | Tier 2 (`Should` — Optional Post-M1) | Manages provenance-bound scoped budgets (`FR-025`), evaluates multi-threshold soft alerts (`FR-026`, `BKPI-03`), executes single-node per-request Demo Mode hard-cap/circuit-breaker checks (`ALLOWED` / `BLOCKED` / `FALLBACK_ROUTED`) with estimation-variance logging (`FR-028`), and provides an extension seam for Tier 3 dry-run modeling (`FR-027`). |
| **11** | **Data Access & Persistence Layer** | Tier 1 (`Must`) | Encapsulates SQLAlchemy 2.0 repositories, parameterized provenance-scoped SQL queries, exact `NUMERIC(18, 8)` mapping, transactional boundaries, and Alembic schema management. |

---

## 6. Recommended Technology Stack Summary

*(Full options comparison and trade-off rationales are documented in [TECHNOLOGY_DECISIONS.md](file:///c:/Projects/AntiGravity/tokenpilot/docs/architecture/TECHNOLOGY_DECISIONS.md).)*

| Layer | Selected Technology | Key Rationale for 3-Week PoC |
| :--- | :--- | :--- |
| **Backend** | Python 3.12 + FastAPI + Pydantic v2 | Native `decimal.Decimal` precision (`NFR-007`), strict schema validation, automatic OpenAPI 3.1, AI engineering ecosystem fit. |
| **Frontend** | React 18 + TypeScript + Vite + Tailwind CSS + TanStack Query | Strong contract typing for provenance/4-tier labels, fast local dev without SSR overhead, provenance-keyed query caching. |
| **Database** | PostgreSQL 16 *(single local Docker Compose container; SQLite fallback documented for unit tests)* | Native exact `NUMERIC(18, 8)` SQL aggregation (zero float drift), `CHECK` constraints, `PERCENTILE_CONT` support, enterprise parity. |
| **ORM / Data Access** | SQLAlchemy 2.0 + Alembic | Clean repository abstraction, safe parameterized SQL, exact `Decimal` ↔ `NUMERIC(18, 8)` mapping, repeatable migrations. |
| **Charting** | Recharts | Composable React SVG charts with custom full-precision tooltips and minimal configuration overhead. |
| **Testing** | pytest + httpx (backend); Vitest + React Testing Library + Playwright smoke (frontend) | Fast deterministic unit/API/invariant tests (`TKPI-02`, `TKPI-03`, `FR-017` matrix) plus targeted E2E demo checks. |
| **Logging & Observability** | `structlog` (JSON logs) + `request_id` correlation | Zero-infrastructure structured logging cleanly extensible to OpenTelemetry collectors in Phase 2. |

---

## 7. Deployment Architecture

Phase 1 runs as a **lightweight, self-contained local/single-host deployment** (`NFR-011`) requiring zero cloud clusters, Kubernetes, or external SaaS dependencies:

```mermaid
flowchart LR
    subgraph Workstation["Local Workstation / Single PoC Host"]
        subgraph Web["Frontend Process"]
            VITE["Vite Dev / Static Nginx Bundle<br/>http://localhost:5173"]
        end
        subgraph App["Backend Process"]
            UVI["Uvicorn + FastAPI Modular Monolith<br/>http://localhost:8000"]
        end
        subgraph Data["Single Local DB Container (Docker Compose)"]
            PG[("PostgreSQL 16<br/>localhost:5432<br/>Volume: tokenpilot_pgdata")]
        end
    end

    VITE -->|"HTTP /api/v1"| UVI
    UVI -->|"TCP 5432 (SQLAlchemy Pool)"| PG
```

- **Zero-Paid-API Startup**: Starting the stack with default `.env` automatically runs Alembic migrations, loads the versioned reference pricing catalog and deterministic `HISTORICAL_DEMO_DATASET` (idempotent seed), and leaves `ENABLE_LIVE_PROVIDER=false` and `ALLOW_RAW_USAGE_PAYLOADS=false`.
- **Phase 2 Enterprise Path (`NFR-012`)**: Because domain services are cleanly separated from HTTP routers and repositories, future enterprise deployment can split high-volume ingestion (inline LLM gateway or async queue consumer) from the FinOps analytics/control-plane API without redesigning the data model, costing semantics, or provenance invariants.

---

## 8. Security & Privacy Boundaries

| Boundary / Control | Phase 1 PoC Implementation | Future Enterprise Extension | BRD Ref |
| :--- | :--- | :--- | :--- |
| **Metadata-Only Telemetry Default** | `usage_records` has no prompt/response body columns; request execution discards raw text immediately after simulation/capture. | Automated PII/secret redaction pipeline prior to any approved opt-in storage (`OBQ-04`). | `FR-005`, `NFR-004`, `DEC-08` |
| **Opt-In Synthetic Evaluation Data** | Evaluation prompt fixtures stored in a dedicated synthetic-only table (`evaluation_prompt_fixtures`) with prominent UI warning banner restricting content to synthetic PoC data. | Encrypted, TTL-governed evaluation corpora with InfoSec redaction sign-off. | `NFR-004`, `US-016` |
| **Secret & Credential Hygiene** | Zero hardcoded credentials; optional `LIVE_PROVIDER` API key (`FR-031`) read strictly from local environment variables when explicitly enabled; never logged or returned in API responses. | Corporate secret vault integration (e.g., KMS/Vault) with key rotation. | `NFR-010`, `FR-031` |
| **Access Separation** | Local single-org boundary with CORS locked to local frontend origin; optional lightweight persona focus switcher (`FR-029`, Tier 3) with no fake security claims. | Enterprise SSO (OIDC/SAML), Department/Application RBAC, multi-tenant isolation. | `NFR-010`, Section 9.2 |
| **Input Validation & SQL Safety** | Strict Pydantic v2 schema validation on all endpoints; 100% parameterized SQLAlchemy queries; strict enum validation for `telemetry_source`, `cost_status`, and `execution_status`. | Corporate WAF, API gateway rate limiting, audit logging. | `NFR-003`, `NFR-010` |

---

## 9. Architectural Risks & Decisions Dependent on Unresolved Business Questions

| Risk / Decision | Linked OBQ / RSK | Architectural Assumption for Phase 1 | Architectural Impact If Changed Later |
| :--- | :--- | :--- | :--- |
| **Post-PoC App Integration Mode** | `OBQ-01` | Phase 1 captures telemetry synchronously through the Demo Execution Engine and batch seeder, exposing a clean `TelemetryCaptureService.record_usage()` port. | Phase 2 can attach an HTTP proxy gateway, async SDK ingestion endpoint, or batch log importer to the same capture port without rewriting costing or analytics. |
| **Advanced Pricing Dimensions** | `OBQ-02` | Phase 1 models standard `input_token_rate` and `output_token_rate` per 1M tokens in USD. | `pricing_catalog_versions` includes an extensible JSON metadata/extension seam for future cached-token, reasoning-token, and committed-use rating rules without altering existing columns. |
| **Production Hard-Cap Concurrency** | `OBQ-03`, `RSK-05` | Phase 1 implements a single-node pre-request budget check in Demo Mode (`FR-028`) with explicit estimation-variance logging. | Strict enterprise high-concurrency hard caps in Phase 2 would require swapping `BudgetGuardrailService` to a distributed atomic reservation ledger (e.g., Redis Lua / transactional reservation rows). |
| **Production Prompt Retention Policy** | `OBQ-04`, `RSK-06` | Phase 1 enforces strict metadata-only `usage_records` and synthetic-only evaluation fixtures. | If InfoSec later approves PII-redacted production sampling, a separate encrypted payload store can reference `usage_records.request_id` without altering core metadata tables. |
| **Optional Live Provider Timing** | `OBQ-06` | Isolated behind `ModelExecutionPort` (`DemoSimulationAdapter` in Tier 1; `LiveProviderAdapter` deferred to Tier 3 / Phase 2). | Zero schedule impact on Tier 1/2 if deferred; drop-in adapter addition when approved. |

---

## 10. Requirements-to-Architecture Traceability Matrix

| BRD ID | Tier | Owning Component(s) | Primary Data Entities | Primary API Surface | Verification Anchor |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **FR-001** | Tier 1 (`Must`) | Demo Execution Engine | `usage_records` | `POST /api/v1/demo/execute` | Unit + E2E (`DEMO-01`) |
| **FR-002** | Tier 1 (`Must`) | Demo Execution Engine | `usage_records`, `evaluation_prompt_fixtures` | `POST /api/v1/demo/execute`, `GET /api/v1/demo/workloads` | Deterministic fixture tests |
| **FR-003** | Tier 1 (`Must`) | Provenance Guard, Capture | `usage_records` (`telemetry_source` NOT NULL) | All ingestion & query endpoints | Schema + invariant tests |
| **FR-004** | Tier 1 (`Must`) | Provenance Guard, All Services | All provenance-scoped tables | Mandatory `telemetry_source` query param | `TKPI-02` zero-violation suite |
| **FR-005** | Tier 1 (`Must`) | Telemetry & Usage Capture | `usage_records` (metadata-only, `usage_completeness`) | `POST /api/v1/demo/execute`, `GET /api/v1/usage-records` | Outcome & privacy default tests |
| **FR-006** | Tier 1 (`Must`) | Attribution Service | `usage_records` (5 NOT NULL dim columns) | `GET /api/v1/analytics/*` | Schema + API contract tests |
| **FR-007** | Tier 1 (`Must`) | Attribution Service | `usage_records` (`unattributed`/`unknown_model`) | `GET /api/v1/analytics/overview` (`BKPI-01a/b`) | Missing-tag fallback tests |
| **FR-008** | Tier 1 (`Must`) | Capture + Seed Loader | `usage_records` (`HISTORICAL_DEMO_DATASET`) | `POST /api/v1/demo/seed` (idempotent) | Seed reproducibility test |
| **FR-009** | Tier 1 (`Must`) | Pricing & Cost Engine | `pricing_catalog_versions` | `GET/POST /api/v1/pricing/versions` | Effective-date lookup tests |
| **FR-010** | Tier 1 (`Must`) | Pricing & Cost Engine | `usage_records` (`cost_status`, `NUMERIC(18,8)`) | `POST /api/v1/demo/execute`, `GET /api/v1/usage-records` | `TKPI-03` 8-decimal edge tests |
| **FR-011** | Tier 1 (`Must`) | Pricing & Cost Engine | `pricing_catalog_versions` (INSERT-only, unique `(provider_model, effective_from)`) | `POST /api/v1/pricing/versions` | Historical immutability test |
| **FR-012** | Tier 1 (`Must`) | Dashboard & Analytics | `usage_records` | `GET /api/v1/analytics/overview` | `DEMO-01`, `DEMO-02` |
| **FR-013** | Tier 1 (`Must`) | Dashboard & Analytics | `usage_records` (composite indexes) | `GET /api/v1/analytics/breakdown`, `/usage-records` | Multi-filter drill-down tests |
| **FR-014** | Tier 3 (`Could`) | Dashboard & Analytics *(extension)* | `usage_records` | `GET /api/v1/analytics/anomalies` *(deferred)* | Deferred unless buffer remains |
| **FR-015** | Tier 2 (`Should`) | Dashboard & Analytics | `usage_records` | `GET /api/v1/analytics/export` | Export provenance header test |
| **FR-016** | Tier 1 (`Must`) | Optimization Detection Engine | `usage_records`, `optimization_policies` | `POST /api/v1/recommendations/analyze` | 2-rule precision tests (`DEMO-01/03`) |
| **FR-017** | Tier 1 (`Must`) | Recommendation Engine | `optimization_recommendations` | `GET /api/v1/recommendations`, `/{id}` | 3-factor confidence matrix + `TKPI-06` |
| **FR-018** | Tier 1 (`Must`) | Recommendation Engine, Pricing | `optimization_recommendations`, `pricing_catalog_versions` | `POST /api/v1/recommendations/what-if` | Counterfactual math tests |
| **FR-019** | Tier 2 (`Should`) | Recommendation Engine | `optimization_recommendations` (`status`, `rationale`) | `PATCH /api/v1/recommendations/{id}/disposition` | Lifecycle transition tests |
| **FR-020** | Tier 1 (`Must`) | Evaluation Engine, Demo Exec | `evaluation_runs`, `evaluation_sample_results`, `evaluation_prompt_fixtures` | `POST /api/v1/evaluations/run` | Side-by-side comparison tests |
| **FR-021** | Tier 1 (`Must`) | Evaluation Engine | `evaluation_sample_results` (`proxy_checks_json`) | `POST /api/v1/evaluations/run`, `GET /api/v1/evaluations/{id}` | Deterministic proxy unit tests |
| **FR-022** | Tier 1 (`Must`) | Evaluation Engine | `evaluation_human_ratings` | `POST /api/v1/evaluations/{id}/ratings` | Human rating persistence tests |
| **FR-023** | Tier 1 (`Must`) | Evaluation Engine + UI | `evaluation_runs` (`telemetry_source`, `execution_source`, `human_review_tier`, separate simulated/live approval cols) | All `/api/v1/evaluations/*` envelopes | 4-tier disclosure & provenance audit (`DEMO-04`) |
| **FR-024** | Tier 2 (`Should`) | Evaluation Engine | `evaluation_runs` (immutable summary) | `GET /api/v1/evaluations/{id}` | Evidence immutability test |
| **FR-025** | Tier 2 (`Should`) | Budget & Guardrail Module | `budgets` | `GET/POST /api/v1/budgets` | Provenance-bound budget tests |
| **FR-026** | Tier 2 (`Should`) | Budget & Guardrail Module | `budgets`, `budget_alerts` | `GET /api/v1/budgets/alerts` | Threshold crossing & `BKPI-03` tests |
| **FR-027** | Tier 3 (`Could`) | Budget & Guardrail *(extension)* | `usage_records`, `budgets` | `POST /api/v1/guardrails/dry-run` *(deferred)* | Deferred unless buffer remains |
| **FR-028** | Tier 2 (`Should`) | Budget & Guardrail, Demo Exec | `budgets`, `guardrail_events`, `usage_records` | `POST /api/v1/demo/execute`, `GET /api/v1/guardrails/events` | `TKPI-05` + variance test (`DEMO-05`) |
| **FR-029** | Tier 3 (`Could`) | Frontend SPA *(extension)* | UI state only | N/A | Deferred unless buffer remains |
| **FR-030** | Won't | N/A (Deferred Post-MVP) | N/A | N/A | Out of scope |
| **FR-031** | Tier 3 (`Could`) | Demo Exec (`LiveProviderAdapter`), Eval | `usage_records` (`LIVE_PROVIDER`), `evaluation_runs` | `POST /api/v1/evaluations/run` *(opt-in flag)* | Disabled-by-default check |
| **FR-032** | Tier 3 (`Could`) | Optimization Detection *(extension)* | `usage_records` (`prompt_fingerprint` optional) | `POST /api/v1/recommendations/analyze` *(deferred)* | Deferred unless buffer remains |
| **NFR-001** | Tier 1 | Analytics + Data Access | Composite indexes on `usage_records` | Analytics + Demo endpoints | 1,000-req + 100-query benchmark |
| **NFR-002** | Tier 1–2 | Guardrail + Capture | Transactional error boundaries | All endpoints (RFC 7807) | Fault-injection tests |
| **NFR-003** | Tier 1 | Provenance Guard + Data Access | `CHECK` constraints + immutable FKs | All endpoints | `TKPI-02` audit suite |
| **NFR-004** | Tier 1 | Capture + Data Access | Zero raw payload cols on `usage_records` | Capture + Eval endpoints | Privacy default audit |
| **NFR-005** | Tier 1–2 | Demo Exec + Seed Loader | Seeded synthetic fixtures | Demo endpoints | Tier 1 gate (`DEMO-01`–`04`) + Tier 2 (`DEMO-05`) |
| **NFR-006** | Tier 1 | API Layer + Frontend SPA | Disclosure metadata contracts | All analytics/rec/eval responses | Disclosure contract audit |
| **NFR-007** | Tier 1 | Pricing Engine + PostgreSQL | `NUMERIC(18, 8)` + `Decimal` `ROUND_HALF_UP` | Pricing + Analytics + Export | `TKPI-03` 0.00000000 variance |
| **NFR-008** | Tier 1 | Frontend SPA | N/A | Full UI workflows | Unassisted UI walkthrough |
| **NFR-009** | Tier 1 | Domain Ports / Rule Interfaces | Modular tables + JSON rule params | Versioned `/api/v1` | Extensibility smoke test |
| **NFR-010** | Tier 1 | API Config + Security | Env-only secrets, CORS | Local env config | Secret-scan & default-off check |
| **NFR-011** | Tier 1 | Local Docker Compose + Monolith | Single PostgreSQL container | Localhost ports | Clean-machine startup test |
| **NFR-012** | Tier 1 | Modular Monolith Boundaries | Clean domain schema separation | `/api/v1` contracts | Architecture review gate |
