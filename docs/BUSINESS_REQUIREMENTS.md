# Business Requirements Document (BRD)

**Project:** TokenPilot – Enterprise LLM FinOps & Optimization Platform  
**Document ID:** BRD-TP-001  
**Version:** 1.2 (Revised Draft for Stakeholder Review)  
**Date:** 2026-12-28  
**Author:** Senior Business Analyst, AI Engineering  
**Reviewers:** Principal Business Analyst & Senior AI Engineering Reviewer  
**Sponsor:** Head of AI Engineering  
**Status:** Draft — Pending Stakeholder Sign-Off  
**Target Delivery Horizon (Phase 1 PoC):** ~3 Weeks (Functional Proof of Concept)

### Document Revision History

| Version | Date | Summary of Changes | Status |
| :--- | :--- | :--- | :--- |
| 1.0 | 2026-12-28 | Initial business discovery, requirements catalog, KPIs, user stories, and demo scenarios. | Superseded |
| 1.1 | 2026-12-28 | Re-scoped 3-week MVP to core mandatory end-to-end spine; tightened provenance discipline and marked personas illustrative; grounded optimization detection in 2 core evidence-based rules + stretch patterns; separated 4 quality evaluation tiers; clarified estimated costing edge cases and pre-request circuit-breaker variance; resolved `UC-01`, `FR-005`/`006`/`007`, `BKPI-03`, `NFR-001`, and `NFR-007` inconsistencies; made metadata-only capture default. | Superseded |
| 1.2 | 2026-12-28 | Targeted quality review: added deterministic 3-factor confidence decision matrix (`FR-017`); separated `PARTIAL_ESTIMATED` costing from complete spend totals (`FR-005`, `FR-010`, `FR-012`); resolved `BKPI-01` weighting & NULL-cost handling; aligned `BKPI-02`/`BKPI-05` eligible cohorts with coverage disclosure; strengthened `NFR-001` benchmark methodology; aligned `PER-04` to `[Assumption]`; clarified `DEC-01`–`DEC-08` working-decision governance; clarified `DEMO-03` assumptions, `NFR-005` Tier 1 vs. Tier 2 gating, and target-delivery phrasing. | Pending Sign-Off |

---

## Document Conventions & Requirement Provenance Legend

To preserve decision discipline and prevent unverified hypotheses from hardening into architecture, every requirement, constraint, and discovery statement in this document is explicitly tagged with one of three provenance markers:

| Tag | Definition | Governance Implication |
| :--- | :--- | :--- |
| **`[Confirmed]`** | Directly stated in the sponsor mandate, agreed project constraints, or recorded project/review decisions (`DEC-01`–`DEC-08`) established to guide PoC drafting. Recorded review decisions remain subject to formal stakeholder ratification in Section 14.2. | Working baseline scope; formal sign-off remains pending until Section 14.2 is approved. |
| **`[Assumption]`** | Working business hypothesis, inferred stakeholder expectation, illustrative archetype, or unverified operational symptom pending direct stakeholder validation. | Must be validated by the named owner before architecture design begins. |
| **`[Recommendation]`** | Business Analyst–proposed capability, guardrail, privacy control, or governance rule intended to close operational gaps or mitigate risk. | Requires explicit Accept / Defer / Reject decision during BRD review. |

---

## 1. Executive Summary & Engagement Context

### 1.1 Sponsor Mandate `[Confirmed]`
The Head of AI Engineering initiated this engagement with the following business statement:

> *"Our organisation has deployed multiple LLM-powered applications across customer support, internal knowledge management and business operations. We currently lack consolidated visibility into token consumption and inference expenditure. We need a platform that provides cost transparency, identifies optimization opportunities and helps control AI spending without compromising response quality."*

### 1.2 Purpose of Phase 1 Proof of Concept `[Confirmed]`
TokenPilot Phase 1 is scoped as a **functional, ~3-week Proof of Concept (PoC)** that validates enterprise LLM FinOps workflows end-to-end without introducing premature enterprise infrastructure. Unlike a static mockup, Phase 1 must execute a complete core operational loop:

```
Demo LLM Request → Usage & Token Capture → Estimated Cost Calculation → FinOps Dashboard → Explainable Optimization Recommendation → Baseline-vs-Candidate Evaluation
```

To ensure repeatable stakeholder demonstrations and zero external billing dependency during evaluation, TokenPilot must run fully in **Demo Mode without requiring paid LLM APIs**, while enforcing strict provenance separation between live provider usage, deterministic simulations, and seeded historical/demo datasets. Spend guardrails (budget alerts and a functional Demo Mode circuit breaker) are prioritised immediately after this core spine so they reinforce the demonstration without jeopardizing 3-week delivery.

### 1.3 Governing Project Constraints `[Confirmed]`
1. **Functional PoC, Not a Mockup**: Must execute real usage capture, deterministic estimated cost calculation from a versioned pricing catalog, explainable optimization detection, and baseline-versus-candidate evaluation.
2. **Zero Paid-API Dependency in Demo Mode**: Must operate end-to-end using deterministic simulation and seeded multi-domain datasets when no paid LLM API keys are configured.
3. **Avoid Unnecessary Enterprise Infrastructure**: Exclude heavy enterprise plumbing (e.g., enterprise SSO/IAM, distributed concurrency reservation ledgers, multi-region HA clusters, ERP billing connectors, automated approval engines) during the 3-week PoC while keeping logical boundaries clean for future enterprise scale.
4. **Epistemic & KPI Discipline**: Phase 1 costs are **estimated inference costs** (not reconciled vendor invoices); deterministic simulated outputs never prove actual LLM semantic quality; and no cost-savings percentages or quality gains may be claimed without reproducible baseline-versus-candidate evidence.
5. **Privacy-First Telemetry Default**: Metadata-only capture is the default; raw prompt/response persistence is strictly opt-in and limited to synthetic PoC data unless formally approved by Information Security.
6. **Phase Boundary**: This document defines business requirements and logical capabilities only; detailed technical architecture, database schemas, and application code are explicitly excluded until stakeholder sign-off.

---

## 2. Underlying Business Problems (Discovery Analysis)

Initial discovery decomposed the sponsor mandate into six business problems across the organisation's three stated LLM deployment domains (**Customer Support**, **Internal Knowledge Management**, and **Business Operations**).

> **Provenance Discipline Note:** The sponsor mandate confirms the *high-level problem areas* (`BP-01`–`BP-05` core needs) and review decisions confirm provenance governance (`BP-06`). Detailed operational symptoms and root causes listed below (e.g., specific causes of cost drift or current reconciliation practices) have **not** yet been empirically audited across application teams and are therefore explicitly marked **`[Assumption]`** pending technical discovery.

| Problem ID | Business Problem | High-Level Mandate / Need | Hypothesized Operational Symptoms & Impact *(Pending Discovery)* | Affected Domains | Mandate Provenance | Symptom Provenance |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **BP-01** | **Fragmented Visibility Across LLM Applications** | Lack of consolidated visibility into token consumption and inference expenditure across multiple deployed apps. | Usage metrics may sit in isolated provider consoles, scattered application logs, or aggregate monthly invoices, preventing unified spend tracking. | Support, KM, Ops | `[Confirmed]` | `[Assumption]` |
| **BP-02** | **Absence of Granular Enterprise Cost Attribution** | Need for cost transparency across organizational dimensions (`application`, `department_team`, `environment`, `provider_model`, `use_case`). | Aggregate spend likely cannot be sliced by team, environment, or use case; non-production traffic may blend with production totals, limiting accountability and showback. | Support, KM, Ops | `[Confirmed]` | `[Assumption]` |
| **BP-03** | **Unidentified Inference Inefficiencies & Cost Drift** | Need to systematically identify inference optimization opportunities. | Applications may experience cost inflation from model-tier over-provisioning on routine tasks, growing system/RAG prompt payloads, repeated identical queries, or failed/retried request loops. | Support, KM, Ops | `[Confirmed]` | `[Assumption]` |
| **BP-04** | **Lack of Proactive Spend Controls & Budget Guardrails** | Need to help control AI spending proactively. | Budget overruns may only surface retrospectively at invoice time if teams lack scoped budgets, early warning thresholds, and runtime spend guardrails. | Support, KM, Ops | `[Confirmed]` | `[Assumption]` |
| **BP-05** | **Blind Cost-vs-Quality Trade-Offs** | Need to optimize and control spending without compromising response quality. | Engineering and Application Owners may hesitate to adopt cheaper models or shorter prompts without side-by-side comparison, structured quality checks, and documented human review. | Support, KM, Ops | `[Confirmed]` | `[Assumption]` |
| **BP-06** | **Risk of Mixing Synthetic/Demo Data with Real Usage** | Requirement to strictly identify and segregate simulated, historical/demo, and live provider telemetry. | Without immutable provenance tags and strict query segregation, PoC or test simulations could contaminate real expenditure analytics, budgets, and recommendations. | Platform-wide | `[Confirmed]` | `[Confirmed]` |

### 2.1 Challenging Ambiguities in the Sponsor Mandate
Rather than silently making design assumptions, discovery identified four ambiguous statements in the initial mandate:

1. ***"Helps control AI spending"*** — Does "control" mean advisory visibility and soft alerts, dry-run simulation, or strict production request blocking?
   - *Working Review Decision (`DEC-01`, pending formal sponsor ratification)*: Phase 1 prioritises soft controls (scoped budgets, threshold alerts, explainable recommendations) and includes a **practical Demo Mode hard-cap/circuit-breaker demonstration** (clearly distinguished from a strict production financial guarantee). Advanced dry-run policy modeling is scoped as a stretch capability, and enterprise approval workflows are deferred post-MVP.
2. ***"Without compromising response quality"*** — "Response quality" is domain-specific, and automated LLM-as-a-judge calls conflict with zero-paid-API Demo Mode. Furthermore, synthetic Demo Mode outputs cannot prove real LLM quality.
   - *Working Review Decision (`DEC-02`, pending formal sponsor ratification)*: Phase 1 strictly distinguishes four evaluation tiers—(1) deterministic simulation results, (2) heuristic quality proxy results, (3) human evaluation of simulated outputs, and (4) optional human evaluation of actual live-model outputs—and explicitly prohibits claiming that simulated responses demonstrate real LLM semantic equivalence. Optional LLM-as-a-judge is deferred post-MVP.
3. ***"Multiple LLM-powered applications"*** — How will existing MNC applications integrate beyond the PoC (inline gateway, async SDK telemetry, or batch log import)?
   - *Status `[Assumption]` / `OBQ-01`*: Phase 1 validates a lightweight Demo Mode execution/capture path plus seeded historical ingestion; production integration mode across live apps remains an open decision before Phase 2 architecture.
4. ***"Cost transparency"*** — Should TokenPilot compute estimated token costs from a configured pricing catalog or reconcile directly against vendor invoices and enterprise discount contracts?
   - *Working Review Decision (`DEC-07`, pending formal sponsor ratification) / `OBQ-02`*: Phase 1 explicitly reports **estimated inference costs** derived from a configured, versioned standard input/output token pricing catalog—not reconciled vendor invoices. Vendor invoice reconciliation, committed-use tiers, and cached/reasoning token pricing are deferred extensions.

---

## 3. Stakeholders & Expectations

> **Validation Status Note:** Only the Executive Sponsor mandate (`STK-01`) has been directly received. Stakeholder expectations for `STK-02` through `STK-07` are inferred discovery hypotheses (`[Assumption]` or `[Recommendation]`) and have **not** yet been validated through direct interviews.

| ID | Stakeholder Role | Primary Interest | Anticipated Expectations for TokenPilot | Decision Authority | Provenance |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **STK-01** | **Head of AI Engineering** *(Executive Sponsor)* | Consolidated AI spend governance without slowing AI product delivery. | End-to-end visibility across Support, KM, and Ops; credible, evidence-backed optimization workflow; clear PoC-to-enterprise roadmap. | Approves BRD, MVP scope, Phase 2 investment. | `[Confirmed]` |
| **STK-02** | **FinOps / Finance Lead** | Budget predictability, attribution accuracy, and variance control. | Granular estimated spend breakdowns across 5 dimensions; zero mixing of demo and live data; clear disclosure that Phase 1 costs are rate-card estimates; exportable summaries. | Validates attribution taxonomy, pricing assumptions, and KPI formulas. | `[Assumption]` |
| **STK-03** | **AI / ML Engineering Leads** | Actionable engineering insights and safe optimization rollouts. | Explainable recommendations backed by real usage evidence (not simplistic heuristics); side-by-side cost/latency/quality comparison; minimal integration friction. | Validates optimization detection rules and evaluation workflow. | `[Assumption]` |
| **STK-04** | **Domain Application Owners** *(Customer Support, Internal KM, Business Ops)* | Protecting user experience, SLAs, and business outcomes while managing budget. | Visibility into application spend drivers; human quality review control; assurance that spend guardrails will not silently degrade live user-facing applications. | Validates domain quality rubrics and guardrail postures. | `[Assumption]` |
| **STK-05** | **Information Security & Data Governance** | Preventing PII/confidential data leakage in FinOps telemetry. | Metadata-only telemetry capture by default; opt-in payload persistence restricted to synthetic PoC data until production privacy controls are approved. | Approves data retention, PII handling, and payload storage policy. | `[Recommendation]` |
| **STK-06** | **AI Platform / Operations Engineers** | Maintaining pricing catalog accuracy, telemetry reliability, and safe guardrails. | Explicit handling of unpriced/failed/blocked requests; versioned pricing updates; clear distinction between PoC guardrails and production SLAs. | Validates operational NFRs and guardrail behaviors. | `[Assumption]` |
| **STK-07** | **Executive Leadership / CIO Office** | Strategic oversight of enterprise AI expenditure and governance maturity. | High-level spend transparency by business domain grounded in verifiable baselines—not speculative savings claims. | Informed (periodic executive reviews post-MVP). | `[Assumption]` |

---

## 4. Primary User Personas *(Illustrative Archetypes)*

> **Illustrative Archetype Notice `[Assumption]`:** The four personas below are **illustrative role archetypes** created to ground user journeys and acceptance criteria during initial discovery. They do **not** represent actual named employees and have **not** yet been validated via direct user interviews. Persona validation is tracked under `ASM-07`.

### `PER-01`: AI Engineering Lead *(Illustrative Archetype — e.g., Lead AI Engineer, Support & KM)* `[Assumption]`
- **Context:** Responsible for designing, tuning, and maintaining LLM workflows across deployed enterprise applications.
- **Goals:** Identify disproportionate inference cost drivers across use cases; evaluate model-tier and prompt-efficiency alternatives systematically; present reproducible cost, latency, and quality evidence to Application Owners before changing production configurations.
- **Anticipated Pain Points:** Manual log inspection to estimate token spend; opaque optimization advice that lacks supporting request evidence or ignores quality trade-offs.
- **Primary Workflows:** Inspects dashboard drill-downs, reviews 6-element explainable optimization recommendations, runs baseline-versus-candidate comparisons and heuristic proxy checks.
- **Expected Cadence:** Daily / several times per week.

### `PER-02`: FinOps & IT Cost Analyst *(Illustrative Archetype — e.g., Cloud/AI FinOps Analyst)* `[Assumption]`
- **Context:** Partners with AI Engineering and Finance to monitor cloud and AI inference budgets across departments.
- **Goals:** Produce reliable estimated spend attributions across `department_team`, `application`, `environment`, `provider_model`, and `use_case`; monitor budget utilization; prevent test or simulated traffic from polluting expenditure reports.
- **Anticipated Pain Points:** Unattributed aggregate bills; dev/staging spend blended with production; lack of transparency on whether numbers reflect simulated data, rate-card estimates, or reconciled invoices.
- **Primary Workflows:** Reviews provenance-segregated FinOps dashboard, audits `unattributed` and `UNPRICED` flags, tracks budget alerts, exports provenance-stamped attribution summaries.
- **Expected Cadence:** Weekly reviews and month-end/anomaly investigations.

### `PER-03`: Domain Application Owner *(Illustrative Archetype — e.g., Support / KM / Ops Product Owner)* `[Assumption]`
- **Context:** Accountable for business outcomes, SLA latency, response quality, and operating budget for a specific LLM-enabled application.
- **Goals:** Understand unit inference cost per completed transaction; avoid budget surprises; verify that cost optimization proposals do not degrade domain accuracy, required structure, or customer experience.
- **Anticipated Pain Points:** Pressure to reduce AI spend without seeing concrete output comparisons or having a structured way to record quality approval or rejection.
- **Primary Workflows:** Reviews application-scoped spend and budgets; inspects side-by-side baseline-versus-candidate outputs and records structured human quality ratings and promotion/rejection verdicts.
- **Expected Cadence:** Weekly / triggered by optimization review requests or budget alerts.

### `PER-04`: AI Platform Operations Engineer *(Illustrative Archetype — e.g., MLOps / AI Platform Engineer)* `[Assumption]`
- **Context:** Maintains shared model pricing configurations, telemetry ingestion quality, privacy defaults, and runtime spend guardrails.
- **Goals:** Keep versioned model pricing rates accurate; ensure telemetry defaults to metadata-only capture; monitor unpriced or incomplete usage records; test spending guardrails safely in Demo Mode.
- **Anticipated Pain Points:** Silent cost drift when model pricing changes; dropped records when callers omit metadata; brittle spend caps lacking clear pre-request estimation semantics.
- **Primary Workflows:** Updates versioned pricing catalog; monitors telemetry completeness and privacy settings; configures and validates Demo Mode circuit-breaker behavior.
- **Expected Cadence:** Weekly maintenance and policy/pricing change events.

---

## 5. Functional Requirements

Every requirement specifies its **MoSCoW Priority** (calibrated for realistic 3-week PoC delivery), **Provenance**, and **Business Problem Traceability**. All in-scope requirements (`Must`, `Should`, `Could`) map to testable acceptance criteria in Section 11.

### 5.1 Functional Execution, Demo Mode & Telemetry Provenance

| ID | Requirement Title | Description | Priority | Provenance | Addresses |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **FR-001** | **Functional Demo-Mode Request Execution** | TokenPilot shall provide a functional Demo Mode request execution pipeline that processes simulated LLM requests without paid API keys and directly feeds usage capture, estimated cost calculation, dashboard analytics, optimization detection, and evaluation workflows. *(Optional live-provider execution is separated into `FR-031`.)* | Must | `[Confirmed]` | BP-01, BP-06 |
| **FR-002** | **Multi-Domain Demo Mode Workloads** | Demo Mode shall include repeatable, deterministic synthetic workloads spanning **Customer Support** (e.g., `ticket_summarization`), **Internal Knowledge Management** (e.g., `policy_qa`), and **Business Operations** (e.g., `invoice_extraction`), featuring realistic token distributions, task categories, latencies, and seeded inefficiency patterns—without real customer or employee data. | Must | `[Confirmed]` | BP-01, BP-03, BP-06 |
| **FR-003** | **Mandatory Telemetry Provenance Tagging** | Every captured usage record shall carry an immutable `telemetry_source` provenance attribute identifying whether it originated from: (1) `LIVE_PROVIDER` (actual provider API call), (2) `DETERMINISTIC_SIMULATION` (real-time simulated execution in Demo Mode), or (3) `HISTORICAL_DEMO_DATASET` (seeded historical/demo dataset). | Must | `[Confirmed]` | BP-06 |
| **FR-004** | **Strict Provenance Segregation in Analytics & Controls** | Dashboards, estimated cost totals, budget calculations, alerts, optimization recommendations, and evaluations shall **never silently combine** `LIVE_PROVIDER` records with `DETERMINISTIC_SIMULATION` or `HISTORICAL_DEMO_DATASET` records. Users shall operate within one explicitly selected, prominently labeled provenance scope at a time (any future cross-source view must be explicitly opt-in with non-combined totals). | Must | `[Confirmed]` | BP-06, BP-01 |

### 5.2 Usage Capture, Privacy Defaults & Enterprise Attribution

| ID | Requirement Title | Description | Priority | Provenance | Addresses |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **FR-005** | **Standardized Usage Capture (Metadata-Only Default & Outcome Rules)** | For every processed request, TokenPilot shall capture a standardized usage record containing: unique `request_id`, UTC `timestamp`, `telemetry_source`, `execution_status` (`success`, `error`, `retry`, `blocked_by_policy`), `latency_ms`, `input_tokens`, `output_tokens`, `total_tokens`, `usage_completeness` (`COMPLETE`, `PARTIAL`, `MISSING_TOKENS`), and optional structured metadata (e.g., `task_category`, `context_chunk_count`, `retry_attempt`, `parent_request_id`).<br>**Outcome & Completeness Rules:** (a) `COMPLETE`: both `input_tokens` and `output_tokens` are non-null (`total_tokens = input_tokens + output_tokens`), including `blocked_by_policy` where `input_tokens = 0`, `output_tokens = 0`, `total_tokens = 0`; (b) `PARTIAL`: exactly one of `input_tokens` or `output_tokens` is non-null while the missing component and `total_tokens` are stored as `NULL` (never silently zero-filled); (c) `MISSING_TOKENS`: neither `input_tokens` nor `output_tokens` is available (`NULL` for all token fields), including `error`/`retry` or `success` calls where the provider omitted token metadata.<br>**Privacy Default (`DEC-08`):** Capture shall operate in **metadata-only mode by default** (no raw prompt/response text persisted). Raw prompt/response storage requires explicit opt-in and is restricted to synthetic PoC data unless formally approved by InfoSec (`OBQ-04`). | Must | `[Confirmed]` | BP-01, BP-03, BP-06 |
| **FR-006** | **5-Dimension Enterprise Cost Attribution Schema** | Every persisted usage record shall store five required enterprise attribution fields: (1) `application`, (2) `department_team`, (3) `environment` (e.g., `production`, `staging`, `development`, `demo`), (4) `provider_model` (provider + exact model identifier), and (5) `use_case` (e.g., `ticket_summarization`, `policy_qa`, `invoice_extraction`). Callers are expected to supply all five dimensions on request submission; missing incoming values are governed by `FR-007`. | Must | `[Confirmed]` | BP-02 |
| **FR-007** | **Unattributed Ingestion Fallback & Tagging Compliance** | If an incoming request or imported record omits one or more organizational attribution dimensions (`application`, `department_team`, `environment`, `use_case`), TokenPilot shall **not** discard the record; it shall populate each omitted field with the canonical sentinel `unattributed` and decrement `BKPI-01` (Cost Attribution Coverage Rate). If `provider_model` is omitted, TokenPilot shall populate `unknown_model` and handle pricing per `FR-010` (`cost_status = UNPRICED`). | Must | `[Recommendation]` | BP-02 |
| **FR-008** | **Seeded Historical Demo Dataset Ingestion** | TokenPilot shall support loading a structured, repeatable seeded multi-domain dataset immutably tagged `HISTORICAL_DEMO_DATASET` to populate multi-week trends and optimization evidence for Demo Mode without external API calls. | Must | `[Confirmed]` | BP-01, BP-06 |

### 5.3 Versioned Pricing Catalog & Estimated Cost Calculation

| ID | Requirement Title | Description | Priority | Provenance | Addresses |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **FR-009** | **Versioned Model Pricing Catalog (Standard Input/Output Tokens)** | TokenPilot shall maintain a configurable, versioned pricing catalog specifying standard `input_token_rate` and `output_token_rate` (USD per 1M tokens), `currency` (USD in Phase 1), `model_tier` (e.g., `frontier`, `mid_tier`, `lightweight`), and effective UTC timestamp window (`effective_from`, optional `effective_to`) per `provider_model`. *(Cached input token discounts, reasoning/thinking token rates, multimodal units, and hourly provisioned-throughput amortization are explicitly deferred extensions unless straightforward to add without schedule impact.)* | Must | `[Confirmed]` | BP-01, BP-02 |
| **FR-010** | **Deterministic Estimated Cost Calculation & Edge-Case Handling** | For every captured usage record, TokenPilot shall deterministically compute **estimated inference costs** using the pricing version effective at the request timestamp, store `pricing_version_id`, and assign an explicit `cost_status`:<br>- `ESTIMATED`: Valid pricing version found AND `usage_completeness = COMPLETE` → compute exact 8-decimal `estimated_input_cost`, `estimated_output_cost`, and `estimated_total_cost`.<br>- `PARTIAL_ESTIMATED`: Valid pricing version found AND `usage_completeness = PARTIAL` (exactly one token component present) → compute only the available component cost (`estimated_input_cost` or `estimated_output_cost`), leave the missing component cost and `estimated_total_cost` as `NULL` (never zero-filling the missing component), and store the known lower-bound component in `estimated_partial_cost`. `PARTIAL_ESTIMATED` records shall **never** be merged into primary complete financial spend totals or unit-cost KPIs; dashboards must disclose them separately.<br>- `ZERO_BLOCKED`: `execution_status = blocked_by_policy` → `estimated_input_cost = 0`, `estimated_output_cost = 0`, `estimated_total_cost = 0.00000000` (optional `estimated_avoided_cost` tracked separately, never added to spend).<br>- `UNPRICED`: No effective pricing rate exists for `provider_model` (or `unknown_model`) → all cost fields `NULL` (never silently `0.00`); record persisted and surfaced in an Unpriced Usage warning.<br>- `UNKNOWN_USAGE`: `usage_completeness = MISSING_TOKENS` → all cost fields `NULL`; record persisted and surfaced in a Data Quality warning.<br>All Phase 1 cost figures shall be explicitly labeled as **Estimated Inference Costs (Rate-Card Basis — Not Reconciled Vendor Invoices)**. | Must | `[Confirmed]` | BP-01, BP-02 |
| **FR-011** | **Immutable Historical Costing on Rate Changes** | Adding a new rate for an existing `provider_model` shall create a new effective-dated pricing version without silently overwriting previously calculated historical usage costs. | Must | `[Recommendation]` | BP-02 |

### 5.4 Cost Transparency & FinOps Dashboard

| ID | Requirement Title | Description | Priority | Provenance | Addresses |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **FR-012** | **Consolidated Estimated Spend & Token Overview Dashboard** | TokenPilot shall provide an interactive FinOps dashboard displaying total estimated inference spend (summing strictly `cost_status = ESTIMATED` records, with `ZERO_BLOCKED` at `0.00000000`), total input/output tokens, request count by outcome status, estimated unit cost per eligible completed request (`BKPI-02`), time-series trends, and separate data-quality disclosure counters for `PARTIAL_ESTIMATED` (with optional separate lower-bound partial sum—never merged into primary spend totals), `UNPRICED`, `UNKNOWN_USAGE`, and `unattributed` records—always displaying a prominent, persistent **Provenance Scope Banner** and **Estimated Cost Disclaimer**. | Must | `[Confirmed]` | BP-01, BP-06 |
| **FR-013** | **Multi-Dimensional Attribution Drill-Down & Filtering** | Users shall be able to filter and group estimated spend, token volume, and latency across all five attribution dimensions (`application`, `department_team`, `environment`, `provider_model`, `use_case`) and date ranges, with drill-down to individual metadata usage records. | Must | `[Confirmed]` | BP-02 |
| **FR-014** | **Spend & Token Anomaly Indicators** | TokenPilot may flag statistically notable spikes in daily estimated spend or average input tokens per request relative to a rolling baseline within the active provenance scope, indicating the primary contributing dimension (volume vs. token size). | Could | `[Recommendation]` | BP-03, BP-04 |
| **FR-015** | **Exportable Provenance-Stamped Attribution Summary** | FinOps users shall be able to export filtered cost attribution summaries (CSV/JSON) with embedded metadata stating export timestamp, active `telemetry_source` provenance, applied filters, pricing catalog version(s), and estimated-cost disclaimer. | Should | `[Recommendation]` | BP-02, BP-06 |

### 5.5 Evidence-Based Optimization Detection & Explainable Recommendations

| ID | Requirement Title | Description | Priority | Provenance | Addresses |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **FR-016** | **Core Automated Inefficiency Detection (2 Practical Patterns)** | Strictly within a single provenance scope, TokenPilot shall implement **two evidence-based, metadata-compatible detection rules** for Phase 1 Core MVP:<br>1. **Model-Tier Over-Provisioning (Policy & Usage Rule):** Flags an attribution slice when a `use_case` classified in a lower/routine `task_category` (e.g., `summarization`, `classification`, `routing`) uses a higher `model_tier` than allowed by a configurable task-to-tier policy *and* meets configurable volume/cost-concentration thresholds. **Guardrail:** Token length alone shall never be claimed as proof that a smaller model preserves quality; this rule surfaces a *candidate for evaluation* only.<br>2. **Prompt / Context Bloat (Token Distribution & Metadata Rule):** Flags an attribution slice when input token distributions (e.g., p90/median input tokens or input-to-output ratio) exceed configurable use-case budgets or drift significantly above a baseline, enriched with available prompt metadata (e.g., `context_chunk_count` or prompt template version) without requiring raw prompt persistence.<br>*(Duplicate fingerprint detection and retry waste analysis are scoped separately in `FR-032` as Stretch/Could.)* | Must | `[Confirmed]` | BP-03 |
| **FR-017** | **Mandatory 6-Element Recommendation Explainability & Deterministic Confidence Matrix** | Every generated recommendation shall present all six required elements:<br>1. **Observed Inefficiency** (rule triggered, affected attribution slice, measured usage statistics)<br>2. **Proposed Alternative** (specific candidate model tier/model or prompt token budget reduction)<br>3. **Expected Cost Difference** (projected estimated cost delta + percentage computed strictly over `ESTIMATED` complete-usage records, explicitly labeled *Projected Estimate — Unvalidated*)<br>4. **Potential Quality & Latency Trade-Offs** (known risk profile and mandatory evaluation steps required before rollout)<br>5. **Signal Confidence Level (`High` / `Medium` / `Low`)** computed via the **Deterministic 3-Factor Decision Matrix** using minimum-band (weakest-link) evaluation across:<br>   - **Sample Size ($N$):** count of complete, priced (`ESTIMATED`) records in the target slice and analysis window → `High`: $N \ge 100$; `Medium`: $25 \le N \le 99$; `Low`: $N < 25$.<br>   - **Threshold Consistency ($C$):** share of analyzed `ESTIMATED` records triggering the rule condition → `High`: $C \ge 80\%$; `Medium`: $50\% \le C < 80\%$; `Low`: $C < 50\%$.<br>   - **Data Completeness ($D$):** $\frac{\text{Count of }\texttt{ESTIMATED}\text{ records}}{\text{Total slice records excluding }\texttt{ZERO\_BLOCKED}} \times 100\%$ → `High`: $D \ge 98\%$ (≤ 2% `PARTIAL_ESTIMATED`/`UNPRICED`/`UNKNOWN_USAGE`); `Medium`: $90\% \le D < 98\%$; `Low`: $D < 90\%$ (> 10% incomplete/unpriced/unknown-usage records automatically caps confidence at `Low` and renders an explicit *Incomplete Data Warning* with exact excluded counts).<br>   - **Combined Rule:** `High` requires all three bands = `High`; `Medium` requires all three bands ≥ `Medium` (and not `High`); any single factor in `Low` produces `Low`.<br>   - **Mandatory Scope Disclosure:** Confidence strictly represents **observed usage/cost evidence strength**, **never semantic quality preservation**, and must carry the `telemetry_source` provenance qualifier (`DETERMINISTIC_SIMULATION` / `HISTORICAL_DEMO_DATASET` / `LIVE_PROVIDER`).<br>6. **Supporting Evidence** (traceable sample `request_id` list, token distribution percentiles, analysis period, applied pricing version, excluded `PARTIAL_ESTIMATED`/`UNPRICED`/`UNKNOWN_USAGE` counts, and `telemetry_source`). | Must | `[Confirmed]` | BP-03, BP-05 |
| **FR-018** | **Counterfactual "What-If" Estimated Cost Projection** | For any recommendation or user-selected parameter change (e.g., candidate `provider_model` or target input-token reduction on a `use_case`), TokenPilot shall compute the projected estimated cost delta against observed baseline volume using the active pricing catalog, explicitly displaying the formula, assumptions, and *Projected — Unvalidated* label. | Must | `[Confirmed]` | BP-03 |
| **FR-019** | **Recommendation Lifecycle & Disposition Tracking** | Users shall be able to transition a recommendation's status (`New`, `Under Evaluation`, `Validated – Workflow / Candidate Approved`, `Rejected`, `Deferred`) and store an auditable rationale linked to evaluation evidence. | Should | `[Recommendation]` | BP-03, BP-05 |

### 5.6 Quality-Aware Evaluation & Strict Evidence Separation

| ID | Requirement Title | Description | Priority | Provenance | Addresses |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **FR-020** | **Basic Baseline vs. Candidate Side-by-Side Evaluation Workspace** | TokenPilot shall provide an evaluation workspace where a user selects a recommendation (or baseline vs. candidate model/prompt configuration) and executes or inspects a side-by-side comparison across a small set of synthetic domain test prompts (opt-in synthetic PoC data), displaying baseline vs. candidate outputs alongside measured tokens, estimated cost delta, and latency delta. | Must | `[Confirmed]` | BP-05 |
| **FR-021** | **Deterministic & Rubric-Based Heuristic Quality Proxy Checks** | For each evaluated baseline and candidate response, TokenPilot shall run configurable deterministic/heuristic checks including: (a) output format/JSON schema validity, (b) required keyword/field/citation presence, (c) length bounds, (d) error-free status, and (e) latency threshold compliance—reporting per-sample and aggregate **Heuristic Quality Proxy Pass Rates**. | Must | `[Confirmed]` | BP-05 |
| **FR-022** | **Structured Human Quality Rating Capture** | Reviewers shall be able to inspect side-by-side outputs and record structured human ratings (`Pass` / `Borderline` / `Fail`, optional rubric criteria scores, and reviewer notes) plus an overall evaluation disposition. | Must | `[Confirmed]` | BP-05 |
| **FR-023** | **Explicit 4-Tier Evaluation Evidence Separation** | All evaluation screens, scores, and reports shall **explicitly label and strictly separate four distinct evidence categories**:<br>1. **Deterministic Simulation Results** *(synthetic Demo Mode outputs — verifies workflow & costing mechanics only)*<br>2. **Heuristic Quality Proxy Results** *(automated structural/format/keyword/latency checks — never proves semantic equivalence)*<br>3. **Human Evaluation of Simulated Outputs** *(validates human review UX on synthetic Demo Mode outputs — **never** demonstrates real LLM semantic quality or real model equivalence)*<br>4. **Human Evaluation of Actual Live-Model Outputs** *(from `LIVE_PROVIDER` executions via optional `FR-031` — the only Phase 1/2 human tier capable of assessing real semantic model quality)*.<br>The UI shall render an explicit disclosure banner on simulated evaluations stating that deterministic simulated outputs do **not** prove actual LLM quality equivalence. *(Optional LLM-as-a-judge is deferred post-MVP.)* | Must | `[Confirmed]` | BP-05, BP-06 |
| **FR-024** | **Reproducible Evaluation Evidence Record** | Completing an evaluation run shall persist an immutable summary recording: evaluation provenance (`DETERMINISTIC_SIMULATION` vs. `LIVE_PROVIDER`), sample set ID and count, baseline vs. candidate estimated cost and latency deltas, Heuristic Quality Proxy Pass Rates, Human Rating Summary (labeled as *Simulated Output Review* vs. *Live Model Review*), and reviewer verdict. | Should | `[Recommendation]` | BP-05, BP-06 |

### 5.7 Spend Controls, Budgets & Demo Mode Guardrails

| ID | Requirement Title | Description | Priority | Provenance | Addresses |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **FR-025** | **Scoped Budget Definition** | Users shall be able to define estimated spend budgets (daily, weekly, or monthly) scoped to any combination of `application`, `department_team`, `environment`, and `use_case`, bound strictly to a single `telemetry_source` provenance scope. *(Sequenced in Week 3 after core end-to-end spine completion.)* | Should | `[Confirmed]` | BP-04, BP-06 |
| **FR-026** | **Soft Controls & Multi-Threshold Budget Alerting** | When cumulative estimated spend within a budget scope crosses configurable thresholds (e.g., 70% Warning, 90% Critical, 100% Breached), TokenPilot shall generate structured alerts displaying severity, current estimated spend vs. budget, attribution scope, top cost-driving use case, and relevant active recommendations. | Should | `[Confirmed]` | BP-04 |
| **FR-027** | **Simulated Policy Enforcement (Dry-Run Impact Modeling)** | Users may run a non-disruptive dry-run simulation of a candidate spend rule (e.g., per-request input-token limit or daily spend cap) against recent usage records to preview affected request count and estimated spend avoided without interrupting traffic. | Could | `[Confirmed]` | BP-04, BP-05 |
| **FR-028** | **Functional Demo Mode Hard-Cap / Circuit-Breaker Guardrail** | In Demo Mode (`DETERMINISTIC_SIMULATION`), TokenPilot shall support an enforceable spend guardrail for a target scope using a **pre-request budget check**: before executing a request, TokenPilot compares `current_recorded_estimated_spend + pre_request_estimated_cost` against the configured cap (where `pre_request_estimated_cost` uses input token estimate plus a configured expected or `max_output_tokens` upper bound). If the check breaches the cap, TokenPilot intercepts the request (blocking it with `blocked_by_policy` or routing to a configured fallback model) and logs the event.<br>**Guardrail Scope & Variance Disclosure:** Because actual completion tokens are known only post-execution, minor **estimation variance** may occur on the final permitted request prior to cap trip. This capability is explicitly defined as a **practical single-node PoC spending guardrail**, **not** a strict high-concurrency production financial guarantee (distributed atomic budget reservation is deferred post-MVP). | Should | `[Confirmed]` | BP-04 |
| **FR-029** | **Lightweight Role-Oriented Views (PoC)** | Optional lightweight navigation focus switcher (FinOps / Engineering / App Owner) for PoC walkthroughs without enterprise SSO/IAM. | Could | `[Assumption]` | BP-01, BP-02 |
| **FR-030** | **Enterprise Multi-Stage Approval Workflows** | Automated multi-level Finance/Legal/CAB approval workflows for budget modifications or production model changes. | Won't (Post-MVP) | `[Confirmed]` | BP-04 |

### 5.8 Optional Live-Provider & Secondary Detection Extensions (Stretch / Deferred)

| ID | Requirement Title | Description | Priority | Provenance | Addresses |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **FR-031** | **Optional Live-Provider Execution & Live-Model Human Evaluation** | As an explicitly separated capability (disabled by default; requires user-supplied provider API credentials), TokenPilot may forward selected requests or evaluation prompts to a real LLM provider API, tag records immutably as `LIVE_PROVIDER`, keep all analytics/evaluations strictly segregated from Demo Mode data, and enable **Human Evaluation of Actual Live-Model Outputs** (`FR-023` Tier 4). | Could | `[Confirmed]` | BP-01, BP-05, BP-06 |
| **FR-032** | **Secondary Optimization Detection (Normalized-Fingerprint Duplicates & Retry Waste)** | As stretch/Phase 2 detection patterns beyond the two core PoC rules (`FR-016`):<br>1. **Duplicate / Cacheable Request Detection:** Computes one-way normalized prompt fingerprints (hashes) at capture time to measure repetition rates *without* storing raw prompts, with explicit privacy safeguards (salted/scoped hashing and warning against low-entropy PII re-identification risks).<br>2. **Retry / Error Token Waste Analysis:** Analyzes recorded `execution_status` (`error`, `retry`) and structured retry metadata (`retry_attempt`, `parent_request_id`) to quantify token spend lost to failed or repeated calls. | Could | `[Recommendation]` | BP-03 |

---

## 6. Non-Functional Requirements

Each NFR distinguishes the **Phase 1 PoC Target (~3 weeks)** from the **Future Enterprise Target** and includes a **Testable PoC Verification Method**.

| ID | Category | Requirement | Phase 1 PoC Target | PoC Verification Method | Future Enterprise Target | Provenance |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **NFR-001** | **Performance & Responsiveness** | Usage capture, estimated costing, and dashboard aggregation should remain responsive under realistic PoC load. *(Values below are PoC performance targets, not formal SLA guarantees.)* | (a) **Capture & Costing Overhead Target:** < 25 ms p95 synchronous overhead in local Demo Mode.<br>(b) **Dashboard Query Latency Target:** < 2.0 s p95 across representative filtered attribution views on a seeded 25,000–50,000 record fixture. | **Test Environment:** Standalone local Demo Mode on a documented standard developer workstation (≥ 4 CPU cores, ≥ 16 GB RAM, local SSD, single-user run with no background load generators).<br>**Capture Benchmark:** 100 warm-up simulated requests (discarded) + 1,000 sequential measured requests; compute nearest-rank p95 (`sorted[ceil(0.95*N)-1]`) of `(total_duration - simulated_inference_duration)`.<br>**Dashboard Benchmark:** 5 distinct query patterns (overview trend, 5-dim filtered breakdown, attribution drill-down, provenance switch, optimization summary) over 25k–50k seeded records; execute 10 warm-up runs (discarded) + **100 timed query executions** (20 repetitions × 5 patterns, randomized order); compute nearest-rank p95 per pattern and overall. | Asynchronous non-blocking ingestion (< 15 ms p95 gateway overhead) and sub-second analytics at millions of daily records. | `[Assumption]` |
| **NFR-002** | **Reliability & Fail-Safe Guardrail Behavior** | Telemetry or guardrail failures must behave predictably without unconfigured outages. | Explicit configurable fail-open (default for analytics) vs. fail-closed (explicit Demo Mode circuit breaker); single-node sequential guardrail without distributed lock complexity. | Automated fault-injection test verifying graceful error handling on missing pricing/tags and deterministic Demo Mode circuit-breaker interception. | High-availability buffered telemetry ingestion, distributed atomic budget reservations, and per-app fail-open/fail-closed SLAs. | `[Recommendation]` |
| **NFR-003** | **Provenance Integrity & Auditability** | Telemetry source provenance and pricing version references must remain immutable and auditable. | 100% of persisted records carry immutable `telemetry_source`, `cost_status`, and (when priced) `pricing_version_id`; **0** silent cross-provenance aggregations across all UI views and exports. | Automated audit test querying every dashboard, budget, recommendation, and export endpoint with mixed provenance fixtures (`TKPI-02`). | Tamper-evident financial audit logs, full pricing/policy change history, regulatory retention policies. | `[Confirmed]` |
| **NFR-004** | **Data Privacy & Metadata-Only Default** | Prevent unintended persistence of customer, employee, or financial PII in FinOps telemetry. | **Metadata-only capture enabled by default** (zero raw prompt/response text persisted). Raw text storage requires explicit opt-in and is restricted strictly to synthetic PoC evaluation/demo fixtures unless InfoSec approves production controls (`OBQ-04`). | Verify persisted usage store contains zero raw prompt/response bodies during default capture tests; verify opt-in evaluation mode displays synthetic-data-only warning. | Automated PII/secret redaction pipeline, field-level encryption, per-app retention TTLs, and data-subject erasure workflows. | `[Confirmed]` |
| **NFR-005** | **Demo Readiness & Reproducibility** | Stakeholders must be able to run repeatable end-to-end demonstrations with zero paid LLM API spend. | 100% functional Tier 1 core spine (`FR-001`–`FR-013`, `FR-016`–`FR-018`, `FR-020`–`FR-023`) runnable in Demo Mode with no external API keys and deterministic reproducible results. | **Tier 1 Mandatory Exit Gate:** Execute `DEMO-01`, `DEMO-02` (core attribution/segregation), `DEMO-03` (core prompt bloat), and `DEMO-04` with zero external LLM API credentials configured.<br>**Full PoC Suite (When Tier 2 Built):** Also verify Tier 2 demonstrations (`DEMO-02` export step and `DEMO-05` budget alerts & Demo circuit breaker); Tier 2 scenarios do not block Tier 1 completion. | Isolated enterprise staging/demo sandbox separate from production tenants. | `[Confirmed]` |
| **NFR-006** | **Explainability & Epistemic Transparency** | Users must never confuse estimates with vendor invoices, projections with verified savings, or simulated/heuristic checks with real semantic quality. | Prominent labeling on all views: *Estimated Cost (Rate Card)*, *Projected — Unvalidated*, *Heuristic Quality Proxy*, and *Simulated Output (Does Not Prove Real LLM Quality)*. | UI/report contract audit verifying mandatory disclosures on dashboard, recommendation cards, and evaluation screens (`TKPI-06`). | Auditable FinOps & AI Governance evidence packs for internal audit committees. | `[Confirmed]` |
| **NFR-007** | **Decimal Precision & Rounding Semantics** | Prevent binary floating-point drift across fractional-cent token costs. | Exact base-10 decimal arithmetic; store per-request `estimated_input_cost`, `estimated_output_cost`, and `estimated_total_cost` at **8 decimal places** using deterministic **`ROUND_HALF_UP`**; aggregate exact stored decimals before display rounding (display 4–6 decimals for per-request views, 2 decimals for summary totals with full precision in exports/tooltips). | Reconcile TokenPilot calculations against independent fixed-precision reference fixtures across 1,000+ fractional-cent requests (`TKPI-03` = 0.00000000 USD variance). | Multi-currency FX conversion, enterprise committed-use tiering, and vendor invoice reconciliation. | `[Confirmed]` |
| **NFR-008** | **Usability & Role Clarity** | Non-technical FinOps/App Owners and AI Engineers must complete core workflows without writing raw queries. | Core end-to-end journey (execute/inspect → filter → open recommendation → run side-by-side evaluation & submit human rating) completable entirely via UI controls. | Walkthrough validation of `DEMO-01` and `DEMO-02` by an unassisted reviewer using UI controls only. | Role-customized workspaces, scheduled digests, WCAG 2.1 AA accessibility compliance. | `[Assumption]` |
| **NFR-009** | **Extensibility (Providers, Pricing, Rules, Evaluators)** | New models, pricing tiers, detection rules, and evaluators must be addable cleanly without rewriting core workflows. | Modular logical separation for pricing catalog, detection rules, quality proxies, and execution adapters; explicit future seams for cached/reasoning token pricing, optional live providers (`FR-031`), and optional LLM-as-a-judge. | Add one new synthetic model price entry and one new heuristic proxy rule in verification test without modifying dashboard or costing core logic. | Multi-cloud AI provider plugins, self-hosted inference telemetry connectors, custom enterprise evaluators. | `[Confirmed]` |
| **NFR-010** | **Security & Access Control** | Protect configuration integrity and any optionally supplied credentials. | No hardcoded secrets; optional live API keys (`FR-031`) supplied exclusively via secure local environment configuration; lightweight local access separation. | Configuration & secret-scan audit confirming zero embedded keys and safe default disabled state for live provider calls. | Enterprise SSO (OIDC/SAML), granular Department/Application RBAC, centralized secret vaulting, tenant isolation. | `[Confirmed]` |
| **NFR-011** | **Operational Footprint (PoC Restraint)** | Avoid unnecessary enterprise infrastructure during the 3-week PoC. | Self-contained local/single-environment startup without external cloud clusters, distributed brokers, or paid SaaS dependencies. | Clean-environment startup check confirming Demo Mode launches and passes smoke tests locally. | Horizontally scalable enterprise deployment aligned with corporate cloud standards. | `[Confirmed]` |
| **NFR-012** | **Future Scalability Horizon** | Logical capability boundaries must support future enterprise scale without redesigning domain concepts. | Clean logical separation among capture, costing, attribution analytics, optimization detection, evaluation, and spend guardrails. | Architecture readiness review against Phase 2 enterprise expansion requirements before coding starts. | Millions of daily requests, multi-BU chargeback, real-time streaming budgets, corporate ERP integration. | `[Confirmed]` |

---

## 7. Business Use Cases & User Journeys

### 7.1 Core End-to-End Business Value Flow (3-Week MVP Spine)

```mermaid
flowchart LR
    A["1. Demo LLM Request<br/>(Deterministic Sim;<br/>Metadata-Only Default)"] --> B["2. Usage & Token Capture<br/>(5-Dim Attribution +<br/>Immutable Provenance)"]
    B --> C["3. Estimated Cost Engine<br/>(Versioned Pricing Catalog;<br/>Edge-Case Statuses)"]
    C --> D["4. FinOps Dashboard<br/>(Strict Provenance<br/>Segregation)"]
    D --> E["5. Optimization Detection<br/>(2 Core Rules + 6-Element<br/>Explainability)"]
    E --> F["6. Side-by-Side Evaluation<br/>(Heuristic Proxies +<br/>Human Rating; 4-Tier Labels)"]
    F --> G{"Disposition"}
    G -- "Candidate Approved" --> H["Documented Evidence<br/>(Ready for Live Validation)"]
    G -- "Rejected" --> I["Quality Guardrail<br/>Protected"]
    C -. "Week 3 Should-Have" .-> J["Scoped Budgets, Soft Alerts &<br/>Demo Pre-Request Circuit Breaker"]
```

### 7.2 Detailed Business Use Cases

#### `UC-01`: Capture & Attribute LLM Request Usage with Estimated Costing
- **Primary Actors:** Demo Traffic Generator / Application Caller, `PER-04` (Platform Ops Engineer)
- **Addresses:** `BP-01`, `BP-02`, `BP-06` | **Linked Requirements:** `FR-001`–`FR-007`, `FR-009`–`FR-011`, `NFR-003`, `NFR-004`, `NFR-007`
- **Trigger:** An LLM request is submitted in Demo Mode (`DETERMINISTIC_SIMULATION`) or via optional live passthrough (`FR-031`).
- **Preconditions:** TokenPilot capture pipeline and versioned pricing catalog service are operational. *(An effective pricing rate for the requested `provider_model` and complete attribution metadata are expected for normal costing, but their absence is explicitly handled by the Alternate Flows below.)*
- **Main Flow:**
  1. Request arrives with attribution fields (`application`, `department_team`, `environment`, `provider_model`, `use_case`).
  2. TokenPilot attaches the immutable `telemetry_source` provenance tag (`DETERMINISTIC_SIMULATION` or `LIVE_PROVIDER`).
  3. If an enforceable Demo Mode spend guardrail (`FR-028`) is active for the scope, TokenPilot executes the pre-request budget check (`UC-06`).
  4. Request executes (deterministic simulation in Demo Mode) and returns token counts, latency, and `execution_status = success`.
  5. TokenPilot looks up the pricing version effective at request timestamp, calculates `estimated_input_cost`, `estimated_output_cost`, and `estimated_total_cost` at 8-decimal precision (`cost_status = ESTIMATED`), and persists the metadata-only usage record (excluding raw prompt/response text unless explicit synthetic opt-in is enabled).
- **Alternate / Exception Flows:**
  - *A1 — Missing Organizational Attribution Dimension (`FR-007`)*: Omitted dimension(s) populated with `unattributed`; record persisted and counted against `BKPI-01`.
  - *A2 — Missing Pricing Rate or `unknown_model` (`FR-009`, `FR-010`)*: Usage record is still persisted with `estimated_total_cost = NULL` and `cost_status = UNPRICED` (never silently `0.00`), excluded from numeric spend totals, and surfaced as an Unpriced Usage warning for Platform Ops.
  - *A3 — Failed, Retried, or Partial-Usage Request (`FR-005`, `FR-010`)*: Persisted with `execution_status = error`, `retry`, or `success`. If complete token counts exist and pricing applies, computes `cost_status = ESTIMATED`. If only one token component (`input_tokens` or `output_tokens`) is present (`usage_completeness = PARTIAL`), computes only that component cost, sets `estimated_total_cost = NULL`, stores the known lower-bound component in `estimated_partial_cost`, and assigns `cost_status = PARTIAL_ESTIMATED` (excluded from primary complete spend totals). If no token counts are returned, marks `usage_completeness = MISSING_TOKENS`, `cost_status = UNKNOWN_USAGE`, and `estimated_total_cost = NULL`.
  - *A4 — Blocked by Demo Circuit Breaker (`FR-005`, `FR-010`, `FR-028`)*: Request does not execute; persisted with `execution_status = blocked_by_policy`, `input_tokens = 0`, `output_tokens = 0`, `estimated_total_cost = 0.00000000`, `cost_status = ZERO_BLOCKED`.
- **Postconditions:** Attributed, provenance-tagged, privacy-compliant usage record is queryable exclusively within its `telemetry_source` scope.

#### `UC-02`: Investigate Consolidated Estimated Spend & Attribution Breakdown
- **Primary Actors:** `PER-02` (FinOps Analyst), `PER-03` (Domain Application Owner)
- **Addresses:** `BP-01`, `BP-02`, `BP-06` | **Linked Requirements:** `FR-004`, `FR-008`, `FR-012`–`FR-015`
- **Trigger:** Periodic FinOps review, budget alert, or spend inquiry.
- **Preconditions:** Usage records exist for the selected `telemetry_source` provenance scope (e.g., seeded `HISTORICAL_DEMO_DATASET`).
- **Main Flow:**
  1. User opens the FinOps Dashboard and confirms the active **Provenance Scope Banner** and **Estimated Cost Disclaimer**.
  2. User reviews total estimated spend (strictly `ESTIMATED` records), input vs. output tokens, request counts by status, and separate data-quality disclosure counters for `unattributed`, `PARTIAL_ESTIMATED`, `UNPRICED`, and `UNKNOWN_USAGE` records.
  3. User slices and filters spend across `department_team`, `application`, `environment`, `use_case`, `provider_model`, and date range.
  4. User drills into a high-spend attribution slice (e.g., Internal KM `policy_qa`) to inspect underlying metadata records.
  5. *(Should-Have)* User exports the filtered summary (CSV/JSON) with provenance, filter, pricing version, and estimated-cost metadata embedded.
- **Postconditions:** Stakeholder obtains a verifiable, provenance-clean estimated cost breakdown.

#### `UC-03`: Discover & Triage Explainable Optimization Recommendations
- **Primary Actors:** `PER-01` (AI Engineering Lead), `PER-03` (Domain Application Owner)
- **Addresses:** `BP-03` | **Linked Requirements:** `FR-016`–`FR-019`, `FR-032` *(Stretch)*, `NFR-006`
- **Trigger:** Engineering reviews Optimization Insights or navigates from a high-spend slice.
- **Preconditions:** Usage records exist in the selected provenance scope meeting configurable rule thresholds.
- **Main Flow:**
  1. TokenPilot evaluates the two core detection rules (`FR-016`): **Model-Tier Over-Provisioning** (task-category/policy mismatch + usage concentration) and **Prompt / Context Bloat** (input token distribution / prompt metadata thresholds).
  2. User opens a recommendation and reviews all **6 mandatory explainability elements** (`FR-017`): Observed Inefficiency, Proposed Alternative, Expected Cost Difference (*Projected Estimate — Unvalidated*), Potential Quality & Latency Trade-Offs, Signal Confidence Level (with deterministic rubric basis and provenance qualifier), and Supporting Evidence.
  3. User tests a counterfactual "What-If" projection (`FR-018`) to compare candidate alternatives.
  4. User transitions status to `Under Evaluation` (`FR-019`) and launches side-by-side comparison (`UC-04`).
- **Postconditions:** Candidate optimization enters structured evaluation rather than unverified production rollout.

#### `UC-04`: Validate Optimization Candidate with Strict 4-Tier Quality Separation
- **Primary Actors:** `PER-01` (AI Engineering Lead), `PER-03` (Domain Application Owner)
- **Addresses:** `BP-05` | **Linked Requirements:** `FR-020`–`FR-024`, `FR-031` *(Optional Live)*, `NFR-006`
- **Trigger:** User initiates evaluation from an optimization recommendation (`UC-03`).
- **Preconditions:** Representative synthetic prompt fixtures exist for Demo Mode (or user explicitly enables optional live provider evaluation under `FR-031`).
- **Main Flow:**
  1. User runs side-by-side Baseline vs. Candidate comparison across selected prompts.
  2. TokenPilot prominently labels the execution tier: **Deterministic Simulation Results** (in Demo Mode, with disclosure that simulated outputs validate workflow/costing mechanics and do *not* prove real LLM semantic quality) or **Live-Model Results** (if optional `FR-031` is enabled).
  3. TokenPilot runs automated **Heuristic Quality Proxy Checks** (schema/format validity, required fields/keywords/citations, length bounds, latency threshold) and displays proxy pass rates separately.
  4. Reviewer (`PER-01` / `PER-03`) inspects outputs side-by-side and submits **Human Quality Ratings**—explicitly labeled either *Human Evaluation of Simulated Outputs* or *Human Evaluation of Actual Live-Model Outputs*.
  5. TokenPilot persists the evaluation summary (`FR-024`) and user records final disposition (approved candidate or rejected due to proxy/human quality failure).
- **Alternate Flow:** Candidate achieves lower estimated cost but fails deterministic schema checks or receives a `Fail` human rating → User marks `Rejected`, documenting quality protection.
- **Postconditions:** Reproducible, accurately labeled evaluation evidence stored without misrepresenting simulated outputs as real model equivalence.

#### `UC-05`: Configure Scoped Budgets, Soft Alerts & Optional Dry-Run Preview *(Week 3 Should/Could)*
- **Primary Actors:** `PER-02` (FinOps Analyst), `PER-04` (Platform Ops Engineer), `PER-03` (App Owner)
- **Addresses:** `BP-04` | **Linked Requirements:** `FR-025`, `FR-026`, `FR-027` *(Could)*
- **Trigger:** Budget allocation or spend review.
- **Preconditions:** Active provenance scope selected.
- **Main Flow:**
  1. User defines a budget scoped to attribution dimensions within a single provenance scope, with warning (e.g., 70%) and critical (e.g., 90%) thresholds.
  2. When cumulative estimated spend crosses a threshold, TokenPilot generates a structured soft alert with attribution breakdown and linked recommendations.
  3. *(Could-Have Stretch `FR-027`)* Platform Ops optionally runs a Dry-Run Policy Simulation against recent usage records to preview affected request volume and estimated spend avoided without blocking traffic.
- **Postconditions:** Teams gain proactive budget visibility prior to period overrun.

#### `UC-06`: Execute & Verify Pre-Request Demo Mode Circuit Breaker *(Week 3 Should)*
- **Primary Actors:** `PER-04` (Platform Ops Engineer), `PER-01` (AI Engineering Lead)
- **Addresses:** `BP-04`, `BP-06` | **Linked Requirements:** `FR-001`, `FR-003`–`FR-005`, `FR-010`, `FR-025`, `FR-028`
- **Trigger:** Demo Mode guardrail test (`DETERMINISTIC_SIMULATION`).
- **Preconditions:** Demo Mode active; a low demonstration hard-cap policy is configured for a specific target scope (e.g., Business Operations `invoice_extraction`).
- **Main Flow:**
  1. User triggers sequential simulated requests in Demo Mode for the capped scope.
  2. Before each request executes, TokenPilot performs a **pre-request budget check** comparing `current_recorded_estimated_spend + pre_request_estimated_cost` against the cap.
  3. Initial requests pass the check, execute, and update recorded estimated spend (noting any minor variance between pre-request estimate and post-request actual simulated output tokens).
  4. Once the pre-request check exceeds the cap, TokenPilot intercepts the request before execution—returning a policy-cap block (`blocked_by_policy`, `estimated_total_cost = 0.00000000`, `cost_status = ZERO_BLOCKED`) or routing to the configured fallback model.
  5. Requests submitted for an unrelated, uncapped scope continue executing normally.
- **Postconditions:** Practical PoC spending guardrail behavior, pre-request check logic, and scope isolation are demonstrated cleanly without distributed concurrency infrastructure.

### 7.3 Evaluation & Spend-Control Interaction Journey

```mermaid
sequenceDiagram
    actor FinOps as FinOps Analyst (PER-02)
    actor Eng as AI Eng Lead (PER-01)
    actor AppOwner as App Owner (PER-03)
    participant TP as TokenPilot Platform

    FinOps->>TP: Open Dashboard (Selected Provenance Scope)
    TP-->>FinOps: Estimated Spend Breakdown + Provenance Banner + Optional Budget Alert
    FinOps->>Eng: Flag high-spend Use Case slice
    Eng->>TP: Review Optimization Recommendation (2 Core Rules / 6 Elements)
    TP-->>Eng: Observed Inefficiency + Projected Estimate + Signal Confidence + Evidence
    Eng->>TP: Run Side-by-Side Comparison (Demo Sim or Optional Live)
    TP-->>Eng: Measured Cost/Latency + Heuristic Quality Proxy Results (Labeled Separately)
    Eng->>AppOwner: Request Human Review on Side-by-Side Outputs
    AppOwner->>TP: Submit Human Rating (Labeled: Simulated vs. Live Review)
    alt Candidate Approved
        TP-->>Eng: Persist Evidence Record (Next Step: Live Validation if Simulated)
    else Quality Regression Detected
        TP-->>Eng: Persist Evidence Record (Rejected - Quality Protected)
    end
```

---

## 8. Measurable Business KPIs & Technical KPIs

> **KPI Discipline Notice `[Confirmed]`:** TokenPilot does **not** claim predetermined cost-savings percentages or unverified quality gains. All Phase 1 cost KPIs measure **Estimated Inference Costs** from the versioned pricing catalog (not reconciled vendor invoices). Improvement targets must be established empirically only after capturing a verified baseline over an agreed observation window (`OBQ-07`).

### 8.1 Business KPIs

| ID | KPI Name | Formula / Definition | Data Source | Baseline Collection Method | Owner | Provenance |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **BKPI-01** | **Cost Attribution Coverage Rate** | Reported with **Request-Weighted Coverage as the primary canonical metric** (preventing `UNPRICED`, `UNKNOWN_USAGE`, and `PARTIAL_ESTIMATED` records with `NULL` total costs from being silently dropped) plus an explicitly scoped spend-weighted companion metric:<br>(a) **Primary — Request-Weighted Coverage (`BKPI-01a`):** $\frac{\text{Count of persisted records with all 5 attribution fields non-sentinel (no }\texttt{unattributed}\text{ / }\texttt{unknown\_model}\text{)}}{\text{Total count of all persisted records in active provenance scope (including }\texttt{UNPRICED}\text{, }\texttt{UNKNOWN\_USAGE}\text{, }\texttt{PARTIAL\_ESTIMATED}\text{, }\texttt{ZERO\_BLOCKED}\text{)}} \times 100\%$.<br>(b) **Secondary — Spend-Weighted Coverage on Complete Priced Records (`BKPI-01b`):** $\frac{\sum \texttt{estimated\_total\_cost}\text{ for }\texttt{ESTIMATED}\text{ records with all 5 fields non-sentinel}}{\sum \texttt{estimated\_total\_cost}\text{ for all }\texttt{ESTIMATED}\text{ records in active provenance scope}} \times 100\%$ *(reported alongside explicit excluded counts of `PARTIAL_ESTIMATED`, `UNPRICED`, and `UNKNOWN_USAGE` records)*. | Usage & Cost Records (`FR-006`, `FR-007`, `FR-010`) | Measure on Day 1 of onboarding applications prior to tagging remediation. | FinOps Lead (`STK-02`) | `[Confirmed]` |
| **BKPI-02** | **Estimated Unit Inference Cost per Eligible Completed Transaction** | Define **Eligible Requests** as records in the target slice satisfying all three criteria: `execution_status = success` AND `usage_completeness = COMPLETE` AND `cost_status = ESTIMATED`.<br>$\text{Unit Cost} = \frac{\sum \texttt{estimated\_total\_cost}\text{ for Eligible Requests}}{\text{Count of Eligible Requests}}$ (USD/request).<br>**Mandatory Coverage Disclosure:** Reported alongside $\text{Eligibility Coverage} = \frac{\text{Count of Eligible Requests}}{\text{Total }\texttt{success}\text{ Requests in Slice}} \times 100\%$ and excluded counts (`PARTIAL_ESTIMATED`, `UNPRICED`, `UNKNOWN_USAGE`). | Usage & Cost Records (`FR-005`, `FR-010`) | Compute baseline over agreed observation window (`OBQ-07`) per `application` + `use_case`. | App Owner (`STK-04`) | `[Recommendation]` |
| **BKPI-03** | **Budget Alert Lead Time & Breach Avoidance** | Reported as **two distinct metrics**:<br>(a) **Breach Lead Time** *(computed only for budget periods that reach 100% breach)*: $T_{\text{100\% breach}} - T_{\text{first warning alert}}$ (hours/days; `0` if breached with no prior warning).<br>(b) **Breach Avoidance Rate**: $\frac{\text{Warning-alerted budget periods finishing } < 100\%}{\text{Total warning-alerted budget periods}} \times 100\%$. | Budget & Alert Log (`FR-025`, `FR-026`) | Establish baseline during initial alert-enabled pilot periods (current pre-platform advance warning assumed 0 hours pending `STK-02` verification). | FinOps Lead (`STK-02`) | `[Recommendation]` |
| **BKPI-04** | **Recommendation Evaluation & Disposition Rate** | $\text{Evaluated \%} = \frac{\text{Recommendations evaluated}}{\text{Total generated}}$; $\text{Approved \%} = \frac{\text{Approved candidates}}{\text{Recommendations evaluated}}$ | Recommendation & Evaluation Log (`FR-019`, `FR-024`) | Track across initial pilot review cycles (no pre-set adoption quota). | AI Eng Lead (`STK-03`) | `[Recommendation]` |
| **BKPI-05** | **Empirically Verified Unit Cost Delta** | Computed strictly from aligned **Eligible Requests** (`execution_status = success` AND `usage_completeness = COMPLETE` AND `cost_status = ESTIMATED`) in both baseline and post-change windows:<br>$\text{Unit Cost Delta} = \frac{\text{Unit Cost}_{\text{baseline (eligible)}} - \text{Unit Cost}_{\text{post-change (eligible)}}}{\text{Unit Cost}_{\text{baseline (eligible)}}} \times 100\%$.<br>**Mandatory Coverage & Provenance Disclosures:** Must report Eligibility Coverage ($\frac{\text{Eligible Requests}}{\text{Total }\texttt{success}\text{ Requests}} \times 100\%$) and excluded `PARTIAL_ESTIMATED`/`UNPRICED`/`UNKNOWN_USAGE` counts separately for both windows. Demo projections/evaluations are never reported as realized enterprise savings; real savings require matched `LIVE_PROVIDER` baseline and post-rollout windows. | Evaluation & Post-Rollout Usage (`FR-010`, `FR-020`, `FR-024`, `FR-031`) | Captured from matched eligible baseline window prior to rollout and matched eligible post-rollout observation window (`OBQ-07`). | Head of AI Eng (`STK-01`) | `[Confirmed]` |
| **BKPI-06** | **Quality Evaluation Metrics (Strictly Separated by Tier)** | Never blended into a single score; reported separately per `FR-023`:<br>(a) **Heuristic Quality Proxy Pass Rate** ($\frac{\text{Samples passing all deterministic/rubric checks}}{\text{Evaluated samples}} \times 100\%$).<br>(b) **Human Approval Rate — Simulated Outputs** *(workflow validation metric only; does not indicate real LLM quality)*.<br>(c) **Human Approval Rate — Actual Live-Model Outputs** *(optional `FR-031` / Phase 2; real semantic quality metric)*. | Evaluation Records (`FR-021`–`FR-024`, `FR-031`) | Evaluate baseline configuration on identical prompt sample, proxy rules, and human rubric before comparing candidate. | App Owner (`STK-04`) | `[Confirmed]` |

### 8.2 Technical KPIs

| ID | KPI Name | Formula / Definition | Measurement Method | Target / Invariant | Owner | Provenance |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **TKPI-01** | **Telemetry Capture Completeness** | $\frac{\text{Usage records persisted (all statuses)}}{\text{Total LLM requests processed through TokenPilot}} \times 100\%$ | Compare request execution counter vs. persisted usage records in automated test suite. | PoC benchmark: 100% in Demo Mode deterministic test suite. | Platform Ops (`STK-06`) | `[Recommendation]` |
| **TKPI-02** | **Provenance Segregation Integrity** | Count of analytics, budget, recommendation, evaluation, or export outputs silently combining distinct `telemetry_source` values. | Automated mixed-provenance audit test suite (`FR-004`). | Mandatory zero-defect invariant: **0 violations** (100% segregation). | Platform Ops (`STK-06`) | `[Confirmed]` |
| **TKPI-03** | **Estimated Cost Calculation Variance** | $\lvert \text{Calculated Estimated Spend} - \text{Independent 8-Decimal Reference Calculation} \rvert$ (including edge-case checks for `PARTIAL_ESTIMATED`, `UNPRICED`, `UNKNOWN_USAGE`, `ZERO_BLOCKED`). | Reconcile TokenPilot outputs against independent reference rate-card fixtures (`NFR-007`). | Mandatory zero-drift invariant: **0.00000000 USD variance** on deterministic fixtures. | FinOps & Eng (`STK-02`, `STK-03`) | `[Confirmed]` |
| **TKPI-04** | **Capture Overhead & Dashboard Latency** | (a) Nearest-rank p95 capture + costing overhead (ms) over 1,000 sequential Demo requests after 100 warm-up runs.<br>(b) Nearest-rank p95 dashboard query latency (s) over 100 measured executions (20 repetitions × 5 query patterns, randomized) after 10 warm-up runs on 25k–50k seeded records (`NFR-001`). | Repeatable local workstation benchmark script executed before PoC sign-off (hardware/OS profile recorded). | PoC performance targets (not SLA guarantees): < 25 ms p95 capture overhead; < 2.0 s p95 dashboard queries (`[Assumption]`). | Platform Ops (`STK-06`) | `[Assumption]` |
| **TKPI-05** | **Demo Circuit-Breaker Interception Accuracy** | $\frac{\text{Post-cap requests correctly intercepted by pre-request check}}{\text{Total post-cap requests in capped Demo scope}} \times 100\%$ | Controlled sequential Demo Mode guardrail test suite (`UC-06`), also logging pre-request vs. post-request estimation variance. | PoC benchmark: 100% interception once pre-request check exceeds cap (single-node sequential Demo Mode). | Platform Ops (`STK-06`) | `[Confirmed]` |
| **TKPI-06** | **Recommendation Explainability & Disclosure Completeness** | $\frac{\text{Recommendations containing all 6 explainability elements, confidence rubric, and provenance qualifier}}{\text{Total generated recommendations}} \times 100\%$ | Automated contract/schema audit on all generated recommendations (`FR-017`). | Mandatory invariant: **100% completeness**. | AI Eng Lead (`STK-03`) | `[Confirmed]` |

---

## 9. MVP Scope (~3-Week PoC) & Explicit Out-of-Scope Boundaries

### 9.1 Reassessed 3-Week MVP Scope (Feasibility-First Prioritisation) `[Confirmed]`

To support realistic target delivery of a genuinely functional PoC within the ~3-week horizon, scope is structured cleanly into the **Mandatory Core MVP Spine (`Must`)**, **High-Value Week 3 Demonstrations (`Should` — sequenced after Core Spine completion)**, and **Stretch Capabilities (`Could`)**.

| Tier | Delivery Track | Included Capabilities | Linked FRs | Sequencing |
| :--- | :--- | :--- | :--- | :--- |
| **Tier 1: Core Mandatory MVP (`Must`)** | **1. Demo Execution, Provenance & Privacy-First Capture** | Functional Demo Mode request execution (`DETERMINISTIC_SIMULATION`), multi-domain synthetic workloads, immutable provenance tagging, strict provenance segregation, metadata-only default capture with outcome token rules, 5-dimension attribution + `unattributed` fallback. | `FR-001`–`FR-007` | Week 1 |
| **Tier 1: Core Mandatory MVP (`Must`)** | **2. Versioned Pricing, Seeded Dataset & FinOps Dashboard** | Versioned standard input/output pricing catalog, immutable historical costing, deterministic 8-decimal estimated cost calculation with `PARTIAL_ESTIMATED`/`UNPRICED`/`UNKNOWN_USAGE`/`ZERO_BLOCKED` handling, seeded `HISTORICAL_DEMO_DATASET`, consolidated FinOps dashboard with 5-dimension filtering, provenance banner, and estimated-cost disclaimers. | `FR-008`–`FR-013` | Week 1–2 |
| **Tier 1: Core Mandatory MVP (`Must`)** | **3. Core Optimization Detection & Explainability** | **2 practical detection patterns** (Model-Tier Over-Provisioning via task/policy/usage rules + Prompt/Context Bloat via token distributions/metadata), mandatory 6-element explainability + deterministic signal-confidence rubric, counterfactual "What-If" estimated cost projection. | `FR-016`–`FR-018` | Week 2 |
| **Tier 1: Core Mandatory MVP (`Must`)** | **4. Basic Baseline-vs-Candidate Evaluation & 4-Tier Separation** | Side-by-side baseline vs. candidate comparison on opt-in synthetic prompts, deterministic heuristic quality proxy checks, structured human rating capture, explicit 4-tier separation ensuring simulated results are never presented as real LLM semantic equivalence. | `FR-020`–`FR-023` | Week 2–3 |
| **Tier 2: High-Value PoC Demonstrations (`Should`)** | **5. Spend Guardrails & Auditability** *(must not jeopardize Tier 1)* | Scoped budgets + multi-threshold soft alerts, functional Demo Mode pre-request hard-cap/circuit-breaker guardrail (with estimation-variance disclosure), exportable provenance-stamped attribution summary, recommendation lifecycle tracking, persisted evaluation evidence record. | `FR-015`, `FR-019`, `FR-024`–`FR-026`, `FR-028` | Week 3 *(after Tier 1 freeze)* |
| **Tier 3: Stretch (`Could`)** | **6. Optional Extensions** *(implement only if buffer remains; otherwise defer to Phase 2)* | Spend/token anomaly indicators (`FR-014`), policy dry-run impact simulation (`FR-027`), lightweight persona views (`FR-029`), optional live-provider execution & live-model human evaluation (`FR-031`), secondary optimization detection: normalized prompt-fingerprint duplicates & retry waste (`FR-032`). | `FR-014`, `FR-027`, `FR-029`, `FR-031`, `FR-032` | Stretch / Phase 2 |

### 9.2 Explicit Out-of-Scope Features (Deferred Post-MVP)

| Out-of-Scope Capability | Rationale for Exclusion from 3-Week PoC | Planned Horizon | Provenance |
| :--- | :--- | :--- | :--- |
| **Enterprise Multi-Stage Approval Workflows (`FR-030`)** | Explicitly deferred per `DEC-01`; adds workflow orchestration overhead without validating core FinOps value. | Phase 2 | `[Confirmed]` |
| **Automated LLM-as-a-Judge Semantic Evaluation** | Requires paid LLM APIs (conflicts with zero-paid-API Demo Mode) and judge calibration; deferred as optional future extension (`DEC-02`). | Phase 2 | `[Confirmed]` |
| **Strict High-Concurrency Production Spend Guarantee (Distributed Atomic Budget Locks)** | Requires distributed reservation ledgers and concurrency infrastructure unnecessary for a single-node PoC guardrail demonstration. | Phase 2 / 3 | `[Confirmed]` |
| **Cached Input Tokens, Reasoning Tokens & Provisioned Throughput Pricing** | Phase 1 standardizes on input/output token rate cards; advanced billing dimensions are deferred extensions unless trivial to support (`DEC-07`). | Phase 2 | `[Confirmed]` |
| **Direct Vendor Invoice & Corporate ERP Chargeback Reconciliation** | Requires vendor billing APIs, negotiated discount schedules, tax logic, and multi-team finance integration beyond 3 weeks. | Phase 2 / 3 | `[Confirmed]` |
| **Enterprise SSO / SAML / Granular RBAC / Multi-Tenant Isolation** | Premature enterprise infrastructure excluded by project constraints. | Phase 2 | `[Confirmed]` |
| **Production Raw Prompt Storage & Automated PII Redaction Pipeline** | Metadata-only capture is default (`DEC-08`); production payload storage awaits InfoSec policy sign-off (`OBQ-04`). | Phase 2 | `[Confirmed]` |
| **Autonomous Production Model Switching** | Changing production models/prompts without human engineering release controls carries unacceptable operational risk. | Phase 3 (Gated) | `[Recommendation]` |
| **Live Distributed Semantic Caching Proxy** | Phase 1 focuses on analytics and optimization discovery; operating a live inference cache is a separate infrastructure tier. | Phase 2 | `[Recommendation]` |
| **Self-Hosted GPU / Container Infrastructure FinOps** | Phase 1 focuses on token-based LLM inference economics; GPU cluster utilization cost allocation is deferred. | Phase 3 | `[Assumption]` |

---

## 10. Assumptions, Dependencies, Risks & Unanswered Business Questions

### 10.1 Assumptions Register *(Unvalidated Hypotheses)*

| ID | Assumption Statement | Validation Owner | Impact if Invalid |
| :--- | :--- | :--- | :--- |
| **ASM-01** | The three active LLM domains (Customer Support, Internal KM, Business Operations) map cleanly onto the 5 attribution dimensions (`application`, `department_team`, `environment`, `provider_model`, `use_case`). | FinOps Lead (`STK-02`) & App Owners (`STK-04`) | Taxonomy may need an extra dimension (e.g., `region` or `cost_center_code`) in Phase 2. |
| **ASM-02** | Representative standard input/output per-token rate cards (USD per 1M tokens) are sufficient for Phase 1 estimated costing and Demo Mode. | FinOps Lead (`STK-02`) | Custom negotiated rates or cached/reasoning token rates would need earlier catalog support. |
| **ASM-03** | All opt-in prompts/responses used in Demo Mode evaluations contain purely synthetic text with zero real customer, employee, or financial PII. | InfoSec (`STK-05`) & AI Eng (`STK-03`) | Any real production data requires prior InfoSec approval and PII redaction (`OBQ-04`). |
| **ASM-04** | Heuristic quality proxies plus human review on synthetic fixtures adequately demonstrate the evaluation workflow in Demo Mode without misleading stakeholders about real model quality. | Head of AI Eng (`STK-01`) & App Owners (`STK-04`) | Stakeholders may request optional live-provider comparison (`FR-031`) earlier to test real outputs. |
| **ASM-05** | USD is the single reporting currency for Phase 1 PoC. | FinOps Lead (`STK-02`) | Multi-currency FX conversion would exceed 3-week PoC scope. |
| **ASM-06** | Phase 1 demonstrations operate in a single-organisation local/sandboxed context without multi-tenant data isolation. | Head of AI Eng (`STK-01`) | Multi-BU hard isolation requires Phase 2 IAM/tenancy design. |
| **ASM-07** | The illustrative personas (`PER-01`–`PER-04`) and anticipated expectations of `STK-02`–`STK-07` reflect actual organisational roles and workflows. | Head of AI Eng (`STK-01`) | Direct interviews before Phase 2 may adjust persona workflows or add governance roles. |
| **ASM-08** | PoC benchmark targets (`NFR-001`: < 25 ms p95 capture overhead over 1,000 measured runs; < 2.0 s p95 dashboard queries over 100 measured executions on 25k–50k records on a standard developer workstation) are acceptable as PoC performance targets (not production guarantees). | AI Eng Leads (`STK-03`) & Platform Ops (`STK-06`) | Tighter latency targets would require indexing/caching trade-offs during architecture design. |

### 10.2 Dependencies Register

| ID | Dependency | Type | Required By | Contingency |
| :--- | :--- | :--- | :--- | :--- |
| **DEP-01** | Formal stakeholder review and sign-off on BRD v1.2, MVP scope, and Open Business Questions (`OBQ-01`–`OBQ-08`). | Governance | Before Architecture Design | Freeze unresolved Phase 2 questions and proceed strictly on confirmed Tier 1 MVP spine. |
| **DEP-02** | Agreement on representative synthetic prompt fixtures, task-category policies, and deterministic quality proxy rubrics for Support, KM, and Ops. | Business Content | Week 1 | BA & AI Eng draft synthetic fixtures and task-tier policies for review during Week 1. |
| **DEP-03** | Reference standard input/output token pricing catalog for representative frontier, mid-tier, and lightweight model tiers. | Reference Data | Week 1 | Maintain versioned reference catalog with explicit effective date and rate-card disclaimer. |
| **DEP-04** | Stakeholder availability for Week 3 demo review (including human rating workflow walkthrough). | Stakeholder Time | End of Week 3 | AI Engineering demonstrates human rating workflow using pre-agreed synthetic rubrics. |

### 10.3 Risk Register

| ID | Risk Description | Likelihood | Impact | Mitigation Strategy |
| :--- | :--- | :--- | :--- | :--- |
| **RSK-01** | **Misinterpreting Simulated or Heuristic Results as Real LLM Quality Equivalence**: Stakeholders mistake Demo Mode synthetic outputs or passing schema checks for proof that a cheaper real LLM preserves semantic accuracy. | High | High | Enforce `FR-023` (strict 4-tier evidence separation and mandatory UI disclosures), separate `BKPI-06` into three distinct rates, and demonstrate a deliberate quality-rejection case (`DEMO-04`). |
| **RSK-02** | **Contamination of Live Usage with Simulated/Demo Data**: Mixed provenance silently corrupts estimated spend totals, budgets, or recommendations. | Medium | High | Enforce `FR-003`, `FR-004`, and `TKPI-02` (0-violation segregation invariant across all views and exports). |
| **RSK-03** | **3-Week PoC Schedule Overrun from Scope Creep**: Pulling stretch features (duplicate fingerprinting, retry analytics, dry-run simulation, live provider adapters) or enterprise plumbing ahead of the core spine threatens delivery. | High | High | Enforce Section 9.1 tiered sequencing: lock and complete Tier 1 (`Must`) end-to-end before starting Tier 2 (`Should`) guardrails; defer Tier 3 (`Could`) unless schedule buffer remains. |
| **RSK-04** | **Over-Simplified Optimization Rules Eroding Engineering Trust**: Relying solely on short output length to recommend smaller models produces false positives. | Medium | High | Enforce `FR-016` (policy + task-category + usage-concentration rules; prompt/context token distributions + metadata) and `FR-017` (6-element explainability + explicit signal-confidence rubric). |
| **RSK-05** | **Misunderstanding Demo Circuit Breaker as a Strict Production Financial Cap**: Stakeholders assume the single-node pre-request check prevents all race conditions or estimation overruns under enterprise concurrency. | Medium | Medium | Explicitly document pre-request estimation variance and the PoC-guardrail vs. production-guarantee boundary (`FR-028`, `UC-06`, Section 9.2). |
| **RSK-06** | **Unintended PII Persistence in Telemetry or Duplicate Fingerprints**: Storing raw prompts or unsalted hashes of low-entropy prompts could expose sensitive customer/employee data. | Medium | High | Enforce metadata-only capture by default (`FR-005`, `NFR-004`), restrict opt-in raw payloads to synthetic PoC data, and require salted/privacy-reviewed fingerprinting if `FR-032` is built. |
| **RSK-07** | **Rate-Card Estimates Mistaken for Reconciled Vendor Invoices**: Finance treats TokenPilot Phase 1 totals as audited accounting actuals despite missing discounts, taxes, or cached/reasoning token billing. | Medium | Medium | Label all Phase 1 costs explicitly as *Estimated Inference Costs (Rate-Card Basis)* (`FR-010`, `FR-012`), surface `PARTIAL_ESTIMATED`/`UNPRICED`/`UNKNOWN_USAGE` counts prominently (never merging partial estimates into complete totals), and track invoice fidelity in `OBQ-02`. |

### 10.4 Unanswered Business Questions (To Resolve Before Architecture Design)

| ID | Question | Impact on Architecture & Design | Recommended Owner |
| :--- | :--- | :--- | :--- |
| **OBQ-01** | **Post-PoC Application Integration Pattern**: Beyond Demo Mode, do existing Support, KM, and Ops teams prefer routing traffic through a centralized gateway, emitting asynchronous SDK telemetry events, or ingesting provider/gateway logs? | Determines whether Phase 2 architecture centers on an inline proxy, passive telemetry collector, or hybrid pattern. | Head of AI Eng (`STK-01`) & AI Eng Leads (`STK-03`) |
| **OBQ-02** | **Enterprise Cost Model & Pricing Extensions**: Beyond standard input/output token rates, do we need cached input token discounts, reasoning token pricing, committed-use discounts, hourly provisioned throughput amortization, or ERP cost-center codes in Phase 2? | Shapes the pricing engine schema, rating rules, and finance reconciliation roadmap. | FinOps Lead (`STK-02`) |
| **OBQ-03** | **Production Guardrail & Concurrency Posture**: In future production deployments, which applications permit hard blocking vs. fallback-model routing vs. alert-only soft caps, and is strict distributed spend enforcement required? | Determines whether Phase 2 requires distributed atomic budget reservation and fail-open/fail-closed SLA tiers. | Domain App Owners (`STK-04`) & Head of AI Eng (`STK-01`) |
| **OBQ-04** | **Production Prompt/Response Retention & Redaction Policy**: Will production telemetry remain strictly metadata-only, or will InfoSec approve PII-redacted opt-in payload sampling for live optimization evaluations? | Directly governs storage encryption, redaction pipelines, and retention controls. | InfoSec & Data Governance (`STK-05`) |
| **OBQ-05** | **Domain Quality Acceptance Thresholds**: What minimum Heuristic Quality Proxy Pass Rate and Live-Model Human Approval Rate must each domain (Support, KM, Ops) satisfy before approving a production optimization? | Configures default promotion gates in the Evaluation Workspace for Phase 2 rollouts. | Domain App Owners (`STK-04`) |
| **OBQ-06** | **Optional Live-Provider Extension (`FR-031`) Timing**: Should optional single-provider live execution/comparison be attempted only as a Week 3 stretch goal if Tier 1–2 finish early, or deferred cleanly to Phase 2? | Prevents external API adapter work from encroaching on the 3-week core Demo Mode PoC. | Head of AI Eng (`STK-01`) |
| **OBQ-07** | **Baseline Observation Window**: What duration (e.g., 14 vs. 30 days of `LIVE_PROVIDER` data) will Finance and AI Engineering accept as statistically valid for measuring `BKPI-05`? | Defines retention horizon and before/after comparison defaults. | FinOps Lead (`STK-02`) & Head of AI Eng (`STK-01`) |
| **OBQ-08** | **Stakeholder & Persona Validation Schedule**: When can direct discovery sessions with `STK-02`–`STK-06` be held to validate inferred expectations (`Section 3`) and illustrative personas (`Section 4`)? | Converts `[Assumption]` items to `[Confirmed]` prior to Phase 2 commitment. | Head of AI Eng (`STK-01`) |

---

## 11. Prioritised User Stories & Testable Acceptance Criteria

Every in-scope functional requirement (`FR-001`–`FR-029`, `FR-031`, `FR-032`) is covered below with testable **Given / When / Then** acceptance criteria, matching the exact MoSCoW priorities in Section 5 and Section 9.1.

### Tier 1: Must-Have User Stories (Core 3-Week Mandatory Spine)

#### `US-001` — Execute Functional LLM Request in Demo Mode Without Paid APIs
- **Persona:** `PER-01` (AI Engineering Lead) | **Priority:** Must | **Linked:** `FR-001`, `FR-002`, `FR-003`, `FR-005`, `FR-006`, `UC-01`
- **Story:** As an AI Engineering Lead, I want to execute a deterministic simulated LLM request in Demo Mode with 5-dimension attribution tags so that I can verify end-to-end capture and estimated costing without paid API keys.
- **Acceptance Criteria:**
  1. **Given** Demo Mode is active with no paid LLM API credentials configured, **When** I execute a request tagged with `application`, `department_team`, `environment`, `provider_model`, and `use_case`, **Then** TokenPilot returns a deterministic simulated response and persists a usage record with `request_id`, UTC `timestamp`, `input_tokens`, `output_tokens`, `total_tokens`, `latency_ms`, `execution_status = success`, `usage_completeness = COMPLETE`, and all 5 attribution dimensions.
  2. **Given** the request executed via Demo Mode simulation, **When** I inspect the stored record, **Then** `telemetry_source` is immutably set to `DETERMINISTIC_SIMULATION`.
  3. **Given** I run the exact same simulated request configuration twice under identical pricing and policy state, **When** I compare both persisted records, **Then** token counts and calculated estimated costs match identically.

#### `US-002` — Enforce Strict Telemetry Provenance Segregation
- **Persona:** `PER-02` (FinOps Analyst) | **Priority:** Must | **Linked:** `FR-003`, `FR-004`, `NFR-003`, `TKPI-02`, `UC-02`
- **Story:** As a FinOps Analyst, I want live provider usage, deterministic simulations, and historical demo datasets to be strictly segregated so that synthetic data never contaminates expenditure analytics or recommendations.
- **Acceptance Criteria:**
  1. **Given** records exist across `HISTORICAL_DEMO_DATASET`, `DETERMINISTIC_SIMULATION`, and (if present) `LIVE_PROVIDER`, **When** I open the Dashboard, Optimization Insights, Evaluation view, or Budget view, **Then** only records matching the single selected `telemetry_source` are included and a persistent Provenance Scope Banner displays that exact source.
  2. **Given** I switch the provenance selector from `HISTORICAL_DEMO_DATASET` to `DETERMINISTIC_SIMULATION`, **When** views refresh, **Then** all totals, charts, and recommendations recalculate exclusively from `DETERMINISTIC_SIMULATION` records (`TKPI-02` = 0 cross-source violations).
  3. **Given** zero `LIVE_PROVIDER` records exist, **When** I select `LIVE_PROVIDER`, **Then** TokenPilot displays an explicit empty state (*"No live provider usage recorded"*) and never falls back to demo data.

#### `US-003` — Calculate Deterministic Estimated Costs & Handle Pricing/Usage Edge Cases
- **Persona:** `PER-04` (Platform Ops Engineer) | **Priority:** Must | **Linked:** `FR-009`, `FR-010`, `FR-011`, `NFR-007`, `TKPI-03`, `UC-01`
- **Story:** As an AI Platform Operations Engineer, I want TokenPilot to compute exact 8-decimal estimated inference costs from a versioned pricing catalog and explicitly flag unpriced, failed, blocked, or incomplete records so that financial totals remain auditable.
- **Acceptance Criteria:**
  1. **Given** a versioned pricing catalog entry defines standard input and output USD rates effective at request time, **When** a `success` record with complete tokens is captured, **Then** `estimated_input_cost`, `estimated_output_cost`, and `estimated_total_cost` are calculated using exact base-10 decimal arithmetic to 8 decimal places (`ROUND_HALF_UP`), `pricing_version_id` is stored, and `cost_status = ESTIMATED` (`TKPI-03` = `0.00000000` USD variance).
  2. **Given** a new effective-dated pricing version is added for an existing `provider_model`, **When** I inspect older historical usage records, **Then** historical records retain their original `pricing_version_id` and `estimated_total_cost` unchanged.
  3. **Given** a record reports only `input_tokens` (or only `output_tokens`) with the other component missing (`usage_completeness = PARTIAL`) and valid effective pricing exists, **When** captured, **Then** TokenPilot computes only the available component cost, stores `estimated_total_cost = NULL` and `estimated_partial_cost` (lower-bound component), assigns `cost_status = PARTIAL_ESTIMATED`, and excludes the record from primary complete spend totals while displaying it in a separate Incomplete/Partial Estimate disclosure.
  4. **Given** a request specifies a `provider_model` with no effective pricing entry, **When** the record is captured, **Then** the record is persisted with `estimated_total_cost = NULL` and `cost_status = UNPRICED` (never `0.00`), excluded from numeric spend totals, and surfaced in an Unpriced Usage warning.
  5. **Given** an `error` or `retry` request reports no token counts (missing usage metadata), **When** captured, **Then** it is stored with `usage_completeness = MISSING_TOKENS`, `cost_status = UNKNOWN_USAGE`, and `estimated_total_cost = NULL`.
  6. **Given** a request is intercepted before execution (`execution_status = blocked_by_policy`), **When** captured, **Then** `input_tokens = 0`, `output_tokens = 0`, `estimated_total_cost = 0.00000000`, and `cost_status = ZERO_BLOCKED`.

#### `US-004` — Apply Unattributed Fallback Without Dropping Spend Records
- **Persona:** `PER-02` (FinOps Analyst) | **Priority:** Must | **Linked:** `FR-006`, `FR-007`, `BKPI-01`, `UC-01`
- **Story:** As a FinOps Analyst, I want incoming records missing organizational attribution tags to be persisted under `unattributed` so that total estimated spend remains complete while tagging gaps are measurable.
- **Acceptance Criteria:**
  1. **Given** an incoming usage record omits `department_team` or `use_case`, **When** captured and displayed on the dashboard, **Then** the record is retained, each omitted organizational field is stored as `unattributed`, its estimated cost (when `cost_status = ESTIMATED`) is included in the provenance total, and both `BKPI-01a` (Request-Weighted Coverage) and `BKPI-01b` (Spend-Weighted Coverage on `ESTIMATED` records) decrease accordingly.
  2. **Given** an incoming record omits `provider_model`, **When** captured, **Then** `provider_model` is set to `unknown_model`, `cost_status` is set to `UNPRICED` (`estimated_total_cost = NULL`), `BKPI-01a` decreases to reflect the unattributed request, and the record is disclosed in the `UNPRICED` exclusion count alongside `BKPI-01b`.

#### `US-005` — Inspect Consolidated Estimated Spend & 5-Dimension FinOps Dashboard
- **Persona:** `PER-02` (FinOps Analyst) | **Priority:** Must | **Linked:** `FR-008`, `FR-012`, `FR-013`, `NFR-001`, `UC-02`
- **Story:** As a FinOps Analyst, I want to load a multi-domain historical demo dataset and filter estimated inference spend across all five attribution dimensions so that I can analyze cost drivers rapidly.
- **Acceptance Criteria:**
  1. **Given** the seeded `HISTORICAL_DEMO_DATASET` spans Customer Support, Internal KM, and Business Operations, **When** I open the FinOps Dashboard in that provenance scope, **Then** I see total estimated spend (strictly `ESTIMATED` complete-usage records), total input/output tokens, request counts by status, eligible unit cost (`BKPI-02`) with eligibility coverage, separate disclosure counts for `PARTIAL_ESTIMATED`/`UNPRICED`/`UNKNOWN_USAGE`/`unattributed`, time-series trends, the Provenance Scope Banner, and an explicit *Estimated Inference Cost (Rate-Card Basis)* disclaimer.
  2. **Given** I apply any combination of filters across `application`, `department_team`, `environment`, `provider_model`, `use_case`, and date range, **When** filters update, **Then** all KPIs, breakdown tables, and charts reflect only matching records within the active provenance scope and meet `NFR-001` PoC performance targets (< 2.0 s p95 across the 100-query benchmark suite).
  3. **Given** I select a high-spend slice, **When** I drill down, **Then** I can view individual metadata usage records (tokens, latency, status, `cost_status`, estimated cost, `pricing_version_id`).

#### `US-006` — Surface Evidence-Based Optimization Recommendations (2 Core Patterns & 6 Explainability Elements)
- **Persona:** `PER-01` (AI Engineering Lead) | **Priority:** Must | **Linked:** `FR-016`, `FR-017`, `FR-018`, `TKPI-06`, `UC-03`
- **Story:** As an AI Engineering Lead, I want TokenPilot to detect model-tier policy over-provisioning and prompt/context bloat with transparent explainability, signal confidence, and counterfactual projections so that I can prioritise credible candidates for evaluation.
- **Acceptance Criteria:**
  1. **Given** a provenance scope contains (a) a routine `task_category` use case running on a higher-than-policy `model_tier` above configured volume/cost thresholds, and (b) a use case whose input token distribution exceeds its configured prompt budget (with available prompt metadata), **When** optimization analysis executes, **Then** TokenPilot generates distinct recommendations for both patterns without claiming that short output length proves quality equivalence.
  2. **Given** I inspect any generated recommendation, **When** the detail card renders, **Then** all **6 mandatory elements** (`FR-017`) are present (`TKPI-06` = 100%), and Signal Confidence (`High`/`Medium`/`Low`) deterministically matches the 3-factor decision matrix (Sample Size $N$, Threshold Consistency $C$, Data Completeness $D$), capping confidence at `Low` with an *Incomplete Data Warning* whenever `PARTIAL_ESTIMATED`/`UNPRICED`/`UNKNOWN_USAGE` records exceed 10% ($D < 90\%$), while stating explicitly that confidence represents evidence strength and **not** semantic quality.
  3. **Given** I adjust a counterfactual "What-If" model or token-reduction parameter, **When** I recalculate, **Then** TokenPilot displays the updated projected estimated cost delta along with its explicit calculation formula and assumptions.

#### `US-007` — Execute Baseline-vs-Candidate Side-by-Side Comparison with Heuristic Quality Proxies & 4-Tier Labeling
- **Persona:** `PER-01` (AI Engineering Lead) | **Priority:** Must | **Linked:** `FR-020`, `FR-021`, `FR-023`, `NFR-006`, `UC-04`
- **Story:** As an AI Engineering Lead, I want to run a side-by-side comparison of baseline vs. candidate configurations with automated heuristic proxy checks and clear simulation labeling so that I can test structural compliance and cost/latency deltas without misrepresenting simulated outputs as real model quality.
- **Acceptance Criteria:**
  1. **Given** an optimization recommendation and a set of synthetic domain test prompts in Demo Mode, **When** I execute side-by-side evaluation, **Then** TokenPilot displays baseline vs. candidate outputs alongside measured tokens, estimated cost delta, and latency delta per prompt.
  2. **Given** deterministic heuristic proxy rules are configured (e.g., JSON schema validity, required keywords/citations, length bounds, latency threshold), **When** comparison completes, **Then** each sample shows Pass/Fail badges per rule and aggregate **Heuristic Quality Proxy Pass Rates** for baseline vs. candidate.
  3. **Given** the evaluation executed in Demo Mode (`DETERMINISTIC_SIMULATION`), **When** results render, **Then** the screen explicitly separates **Deterministic Simulation Results** from **Heuristic Quality Proxy Results** and displays a mandatory disclosure banner stating that deterministic simulated outputs verify workflow/costing mechanics and **do not demonstrate actual LLM semantic quality or real model equivalence**.

#### `US-008` — Capture Structured Human Ratings with Simulated-vs-Live Distinction
- **Persona:** `PER-03` (Domain Application Owner) | **Priority:** Must | **Linked:** `FR-022`, `FR-023`, `BKPI-06`, `UC-04`
- **Story:** As a Domain Application Owner, I want to submit structured human quality ratings on side-by-side outputs with clear labeling of whether the outputs are simulated or live so that quality decisions are transparent and auditable.
- **Acceptance Criteria:**
  1. **Given** a completed side-by-side comparison, **When** I review baseline vs. candidate outputs, **Then** I can submit structured human ratings (`Pass` / `Borderline` / `Fail`, criteria scores, notes) and an overall disposition verdict.
  2. **Given** human ratings are submitted on a Demo Mode evaluation, **When** the summary renders, **Then** the aggregate score is explicitly labeled **Human Evaluation of Simulated Outputs** (separate from **Heuristic Quality Proxy Pass Rate** and separate from **Human Evaluation of Actual Live-Model Outputs**), and notes that live-model validation is required before production promotion.
  3. **Given** I reject a candidate due to a heuristic proxy or human rating failure, **When** saved, **Then** the rejection rationale is persisted and clearly visible against the recommendation.

#### `US-016` — Enforce Metadata-Only Capture Default & Opt-In Synthetic Payload Policy
- **Persona:** `PER-04` (Platform Ops Engineer) | **Priority:** Must | **Linked:** `FR-005`, `NFR-004`, `UC-01`
- **Story:** As an AI Platform Operations Engineer, I want TokenPilot to capture only usage metadata by default and require explicit opt-in for synthetic payload storage so that sensitive prompt/response text is never inadvertently persisted.
- **Acceptance Criteria:**
  1. **Given** TokenPilot starts with default configuration, **When** requests are executed through the capture pipeline, **Then** persisted usage records contain token counts, attribution, latency, status, and estimated cost, and contain **zero** raw prompt or response text.
  2. **Given** a user explicitly enables opt-in payload persistence for Demo Mode evaluation, **When** enabled, **Then** TokenPilot displays a clear warning restricting stored payloads to synthetic PoC data pending InfoSec approval (`OBQ-04`) and records the opt-in state.

---

### Tier 2: Should-Have User Stories (Week 3 High-Value Demonstrations — After Tier 1 Freeze)

#### `US-009` — Configure Scoped Budgets & Receive Multi-Threshold Soft Alerts
- **Persona:** `PER-02` (FinOps Analyst) | **Priority:** Should | **Linked:** `FR-025`, `FR-026`, `BKPI-03`, `UC-05`
- **Story:** As a FinOps Analyst, I want to configure provenance-bound estimated spend budgets with warning and critical thresholds so that teams receive early alerts before exceeding budget limits.
- **Acceptance Criteria:**
  1. **Given** I select a single provenance scope and an attribution slice (e.g., `application = Support Copilot`, `environment = production`), **When** I define a budget with 70% Warning, 90% Critical, and 100% Breached thresholds, **Then** utilization tracks strictly `ESTIMATED` spend within that provenance and attribution scope.
  2. **Given** cumulative estimated spend crosses a threshold, **When** budget evaluation runs, **Then** TokenPilot raises a structured alert showing severity, current estimated spend vs. budget, utilization percentage, top cost-driving use case, and linked optimization recommendations, recording timestamps needed for `BKPI-03`.

#### `US-010` — Execute & Verify Pre-Request Demo Mode Hard-Cap Circuit Breaker
- **Persona:** `PER-04` (Platform Ops Engineer) | **Priority:** Should | **Linked:** `FR-025`, `FR-028`, `TKPI-05`, `UC-06`
- **Story:** As an AI Platform Operations Engineer, I want to demonstrate a pre-request spend hard-cap circuit breaker in Demo Mode with clear estimation-variance transparency so that stakeholders can observe practical runaway-spend protection without enterprise concurrency infrastructure.
- **Acceptance Criteria:**
  1. **Given** Demo Mode (`DETERMINISTIC_SIMULATION`) has a hard-cap policy active for a target scope (e.g., `use_case = invoice_extraction`), **When** sequential simulated requests run, **Then** TokenPilot evaluates `current_recorded_estimated_spend + pre_request_estimated_cost` against the cap before execution; once breached, subsequent requests in that scope are intercepted (`blocked_by_policy` with `cost_status = ZERO_BLOCKED` or routed to fallback model) (`TKPI-05` = 100%).
  2. **Given** the circuit breaker has tripped for `invoice_extraction`, **When** a simulated request is submitted for an uncapped scope (e.g., `ticket_summarization`), **Then** the unrelated request succeeds without interference.
  3. **Given** pre-request estimated cost differs from post-execution simulated cost on the final permitted request, **When** I inspect the guardrail view, **Then** TokenPilot discloses the estimation variance and labels the control as a *Practical PoC Spending Guardrail (Not a Strict Distributed Production Financial Guarantee)*.

#### `US-013` — Export Provenance-Stamped Estimated Cost Attribution Reports
- **Persona:** `PER-02` (FinOps Analyst) | **Priority:** Should | **Linked:** `FR-015`, `FR-004`, `UC-02`
- **Story:** As a FinOps Analyst, I want to export filtered cost attribution summaries with embedded provenance and pricing metadata so that exported files cannot be misread as live invoices.
- **Acceptance Criteria:**
  1. **Given** I have filtered the dashboard to a specific provenance scope, date range, and attribution slice, **When** I export CSV or JSON, **Then** the exported file matches the exact filtered totals (full stored precision) and includes metadata stating `telemetry_source`, export UTC timestamp, applied filters, pricing catalog version(s), and the *Estimated Inference Cost* disclaimer.

#### `US-014` — Track Optimization Recommendation Lifecycle & Persisted Evaluation Evidence
- **Persona:** `PER-01` (AI Engineering Lead) | **Priority:** Should | **Linked:** `FR-019`, `FR-024`, `UC-03`, `UC-04`
- **Story:** As an AI Engineering Lead, I want to update recommendation dispositions and link them to immutable evaluation summaries so that engineering decisions remain auditable over time.
- **Acceptance Criteria:**
  1. **Given** an optimization recommendation and a completed evaluation run, **When** I transition the recommendation status (`New` → `Under Evaluation` → `Validated` / `Rejected` / `Deferred`) with rationale, **Then** the status, timestamp, rationale, and linked immutable evaluation evidence record (`FR-024`) persist and display in the recommendation list.

---

### Tier 3: Could-Have User Stories (Stretch / Deferred to Phase 2 If Buffer Exhausted)

#### `US-011` — Preview Policy Impact via Non-Disruptive Dry-Run Simulation
- **Persona:** `PER-04` (Platform Ops Engineer) | **Priority:** Could | **Linked:** `FR-027`, `UC-05`
- **Story:** As an AI Platform Operations Engineer, I want to dry-run a candidate spend rule against historical usage records so that I can preview affected volume before enforcing limits.
- **Acceptance Criteria:**
  1. **Given** usage records exist in a selected provenance scope, **When** I run Dry-Run Simulation for a candidate rule (e.g., max input tokens = 4,000 or daily cap = USD 50.00), **Then** TokenPilot reports exact affected request count, percentage, impacted use cases, and estimated avoided spend without modifying persisted records or blocking requests.

#### `US-012` — Highlight Spend & Token Consumption Anomaly Indicators
- **Persona:** `PER-02` (FinOps Analyst) | **Priority:** Could | **Linked:** `FR-014`, `UC-02`
- **Story:** As a FinOps Analyst, I want sharp deviations in daily estimated spend or average input tokens to be flagged so that I can investigate silent drift quickly.
- **Acceptance Criteria:**
  1. **Given** a provenance scope contains a baseline period followed by a pronounced spike in daily estimated spend or median input tokens, **When** I view the dashboard, **Then** TokenPilot highlights the anomalous slice and identifies whether request volume or average token size drove the spike.

#### `US-015` — Switch Lightweight Persona Focus Views
- **Persona:** `PER-01`, `PER-02`, `PER-03` | **Priority:** Could | **Linked:** `FR-029`
- **Story:** As a stakeholder reviewing the PoC, I want a lightweight view focus switcher so that FinOps, Engineering, and App Owner workflows are easy to navigate without enterprise SSO.
- **Acceptance Criteria:**
  1. **Given** I select FinOps, Engineering, or App Owner focus in the PoC UI, **When** the view updates, **Then** primary workflows for that role are highlighted while provenance segregation and privacy invariants remain unchanged.

#### `US-017` — Execute Optional Live-Provider Comparison & Live-Model Human Evaluation
- **Persona:** `PER-01` (AI Engineering Lead) | **Priority:** Could | **Linked:** `FR-031`, `FR-003`, `FR-004`, `FR-023`, `BKPI-06`, `UC-04`
- **Story:** As an AI Engineering Lead, I want an explicitly separated optional capability to run real provider API comparisons when I supply credentials so that I can perform genuine human semantic evaluation on live-model outputs without mixing live and simulated data.
- **Acceptance Criteria:**
  1. **Given** optional live-provider mode is disabled by default, **When** I supply valid local provider credentials and explicitly execute a live comparison, **Then** TokenPilot tags all generated records immutably as `LIVE_PROVIDER`, segregates them completely from Demo Mode analytics, and labels human ratings as **Human Evaluation of Actual Live-Model Outputs**.
  2. **Given** no provider credentials are supplied, **When** I view the optional live comparison control, **Then** it remains safely disabled with no impact on Demo Mode execution.

#### `US-018` — Detect Secondary Optimization Patterns (Normalized-Fingerprint Duplicates & Retry Waste)
- **Persona:** `PER-01` (AI Engineering Lead) | **Priority:** Could | **Linked:** `FR-032`, `FR-017`, `UC-03`
- **Story:** As an AI Engineering Lead, I want optional detection of repeated identical prompts (using privacy-preserving fingerprints) and failed/retried request token waste so that I can uncover caching and reliability savings beyond the two core PoC rules.
- **Acceptance Criteria:**
  1. **Given** normalized prompt fingerprints (salted/scoped one-way hashes) are captured without persisting raw prompt text, **When** duplicate frequency exceeds a configured threshold, **Then** TokenPilot surfaces a 6-element recommendation quantifying repeated-query estimated spend and documenting privacy/caching caveats.
  2. **Given** usage records contain `execution_status` of `error` or `retry` with `retry_attempt` metadata, **When** retry spend exceeds a configured threshold, **Then** TokenPilot surfaces a 6-element recommendation quantifying estimated retry token waste with supporting sample IDs.

---

## 12. Realistic Demonstration Scenarios (Zero Paid-API Demo Mode)

All scenarios run in **Demo Mode** without paid LLM API keys using synthetic enterprise data across **Customer Support**, **Internal Knowledge Management**, and **Business Operations**. Priority tags indicate whether each scenario validates Tier 1 (`Must`), Tier 2 (`Should`), or Tier 3 (`Could`) capabilities.

### `DEMO-01` *(Tier 1 Must)*: Core End-to-End FinOps Loop — Customer Support Ticket Summarization
- **Demonstrates:** Full Core MVP Spine (`Request → Capture → Estimated Cost → Dashboard → Recommendation → Evaluation`) | **Linked:** `UC-01`–`UC-04`, `US-001`–`US-008`, `US-016`
- **Setup:** Application: `Support Copilot` | Department: `Customer Experience` | Environment: `demo` | Use Case: `ticket_summarization` (`task_category = summarization`, policy default = `mid_tier`, currently configured on `frontier`). Metadata-only capture enabled by default.
- **Walkthrough Steps:**
  1. Execute a batch of deterministic simulated `ticket_summarization` requests (`DETERMINISTIC_SIMULATION`); verify metadata-only persistence (no raw prompt text stored by default), 5 attribution tags, exact 8-decimal estimated cost, and `pricing_version_id`.
  2. Inspect updated spend in the `DETERMINISTIC_SIMULATION` dashboard view (confirming Provenance Banner and *Estimated Cost* disclaimer).
  3. Open the surfaced **Model-Tier Over-Provisioning** recommendation (`FR-016` Rule 1 — triggered by task-category policy mismatch + cost concentration, *not* short-output claims alone) and review all 6 explainability elements + Signal Confidence rubric.
  4. Enable opt-in synthetic evaluation prompts and run side-by-side comparison (Baseline `frontier` vs. Candidate `mid_tier`); verify **Deterministic Simulation Results** disclosure banner, **Heuristic Quality Proxy Checks** (required summary sections, length bounds, latency), and submit a **Human Evaluation of Simulated Outputs** (`Pass`), confirming the UI clearly notes that live-model evaluation is required to prove actual LLM semantic equivalence.

### `DEMO-02` *(Tier 1 Must + Tier 2 Should Export)*: Multi-Domain Cost Attribution, Edge-Case Costing & Provenance Segregation Audit
- **Demonstrates:** 5-dimension attribution, `unattributed` and `UNPRICED` handling, strict provenance segregation, and provenance-stamped export | **Linked:** `UC-02`, `US-002`–`US-005`, `US-013`
- **Setup:** Seeded 30-day `HISTORICAL_DEMO_DATASET` across `Support Copilot` (`Customer Experience`), `Knowledge Assistant` (`Enterprise IT & KM`), and `Ops Document Processor` (`Business Operations`), including a small slice of untagged records (`unattributed`) and one newly introduced model missing a pricing entry (`UNPRICED`).
- **Walkthrough Steps:**
  1. Open Dashboard in `HISTORICAL_DEMO_DATASET`; slice spend across all 5 dimensions and separate `development`/`staging` from `production`.
  2. Inspect the `unattributed` bucket (affecting `BKPI-01`) and the explicit `UNPRICED` warning counter (confirming unpriced records are **not** silently priced as `0.00`).
  3. Switch provenance selector to `DETERMINISTIC_SIMULATION` (only `DEMO-01` records appear), then `LIVE_PROVIDER` (explicit empty state—zero fallback to demo data).
  4. *(Tier 2 Should)* Export filtered CSV/JSON and verify embedded provenance, filter, pricing version, and estimated-cost disclaimer metadata.

### `DEMO-03` *(Tier 1 Must + Optional Tier 3 Stretch)*: Prompt / Context Bloat Detection in Internal Knowledge Management
- **Demonstrates:** Core Rule 2 (`FR-016` — Prompt/Context Bloat using token distributions and prompt metadata) | **Linked:** `UC-03`, `US-006` *(plus optional `US-012`, `US-018`)*
- **Setup:** `Knowledge Assistant` (`policy_qa`) in `HISTORICAL_DEMO_DATASET` shows elevated p90 input tokens driven by oversized RAG retrieval (`context_chunk_count = 15` vs. baseline `5`).
- **Walkthrough Steps:**
  1. Drill into `Knowledge Assistant / policy_qa` and observe elevated input-token distribution using metadata only (no raw prompts required).
  2. Open the surfaced **Prompt / Context Bloat** recommendation (`FR-016` Rule 2), inspect all 6 explainability elements (including the 3-factor deterministic Signal Confidence matrix), and run a counterfactual "What-If" projection reducing average context payload from 15 chunks to 5 chunks (*Projected Estimate — Unvalidated*). Verify that the projection explicitly discloses its modeling assumptions: uniform synthetic average tokens per chunk (e.g., ~250 tokens/chunk → ~2,500 fewer input tokens/request), constant request volume and unchanged output length, and an **unvalidated assumption of preserved retrieval recall and answer completeness** (requiring evaluation via `FR-020`–`FR-023` and live-model validation before production rollout).
  3. *(Optional Tier 3 Stretch — if implemented)* Show Anomaly Indicator (`FR-014`) and Normalized-Fingerprint Duplicate Query recommendation (`FR-032`) with privacy notes.

### `DEMO-04` *(Tier 1 Must)*: Quality Guardrail Workflow — Rejecting a Degraded Candidate in Business Operations
- **Demonstrates:** Heuristic proxy regression catch + human review rejection workflow + strict 4-tier evidence labeling | **Linked:** `UC-04`, `US-007`, `US-008`, `RSK-01`
- **Setup:** `Ops Document Processor` (`invoice_extraction`) evaluates a lower-cost `lightweight` candidate against a `frontier` baseline on 5 synthetic complex invoices (opt-in synthetic fixtures).
- **Walkthrough Steps:**
  1. Run side-by-side comparison; observe lower estimated cost and faster latency on the candidate.
  2. Observe **Heuristic Quality Proxy Checks** automatically flag 2 of 5 synthetic invoices for invalid JSON schema / missing tax-total field.
  3. On a 3rd synthetic invoice where JSON schema *passes* heuristic checks, inspect side-by-side outputs and record a **Human Evaluation of Simulated Outputs** rating of `Fail` due to a misallocated discount line item.
  4. Mark the candidate `Rejected`, demonstrating the quality-protection workflow and why Heuristic Proxies alone are insufficient (while keeping the disclosure clear that synthetic Demo Mode validates the guardrail workflow rather than real LLM model behavior).

### `DEMO-05` *(Tier 2 Should + Optional Tier 3 Dry-Run)*: Proactive Spend Controls & Pre-Request Demo Mode Circuit Breaker
- **Demonstrates:** Scoped budgets, soft threshold alerts, pre-request Demo Mode circuit breaker, estimation variance disclosure, and scope isolation | **Linked:** `UC-05`, `UC-06`, `US-009`, `US-010` *(plus optional `US-011`)*
- **Setup:** Active provenance: `DETERMINISTIC_SIMULATION`. Target scope: `Ops Document Processor` (`invoice_extraction`).
- **Walkthrough Steps:**
  1. *(Optional Tier 3 Stretch `FR-027`)* Run Dry-Run Policy Simulation against `HISTORICAL_DEMO_DATASET` to preview request impact without blocking traffic.
  2. In `DETERMINISTIC_SIMULATION`, configure a low Demo budget for `invoice_extraction` with 70% Warning, 90% Critical, and a 100% **Pre-Request Hard-Cap Circuit Breaker**.
  3. Submit sequential simulated `invoice_extraction` requests: observe 70% Warning and 90% Critical soft alerts trigger in order, and inspect the pre-request estimated cost vs. post-request recorded cost (highlighting potential estimation variance).
  4. Submit an additional request breaching the pre-request cap: observe immediate interception (`blocked_by_policy`, `estimated_total_cost = 0.00000000`, `cost_status = ZERO_BLOCKED`) or configured fallback routing, logged visibly on the dashboard.
  5. Immediately submit a simulated request for `Support Copilot` (`ticket_summarization`) and confirm uninterrupted execution (scope isolation verified).

---

## 13. End-to-End Requirements Traceability Matrix

| Business Problem | Functional Requirements | Non-Functional Requirements | Use Cases | User Stories | KPIs | Demo Scenarios |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **BP-01** Fragmented Visibility | `FR-001`, `FR-002`, `FR-005`, `FR-008`–`FR-012`, `FR-029`, `FR-031` | `NFR-001`, `NFR-004`, `NFR-005`, `NFR-007`, `NFR-008`, `NFR-011` | `UC-01`, `UC-02` | `US-001`, `US-003`, `US-005`, `US-015`–`US-017` | `TKPI-01`, `TKPI-03`, `TKPI-04` | `DEMO-01`, `DEMO-02` |
| **BP-02** Lack of Cost Attribution | `FR-006`, `FR-007`, `FR-010`, `FR-011`, `FR-013`, `FR-015` | `NFR-003`, `NFR-007`, `NFR-012` | `UC-01`, `UC-02` | `US-003`, `US-004`, `US-005`, `US-013` | `BKPI-01`, `BKPI-02`, `TKPI-03` | `DEMO-01`, `DEMO-02` |
| **BP-03** Unidentified Inefficiencies | `FR-014`, `FR-016`–`FR-019`, `FR-032` | `NFR-006`, `NFR-009` | `UC-03` | `US-006`, `US-012`, `US-014`, `US-018` | `BKPI-04`, `BKPI-05`, `TKPI-06` | `DEMO-01`, `DEMO-03` |
| **BP-04** Lack of Spend Controls | `FR-025`–`FR-028`, `FR-030` *(deferred)* | `NFR-002`, `NFR-010` | `UC-05`, `UC-06` | `US-009`, `US-010`, `US-011` | `BKPI-03`, `TKPI-05` | `DEMO-05` |
| **BP-05** Blind Cost-vs-Quality Trade-Offs | `FR-017`, `FR-020`–`FR-024`, `FR-031` | `NFR-004`, `NFR-006`, `NFR-009` | `UC-03`, `UC-04` | `US-007`, `US-008`, `US-014`, `US-017` | `BKPI-05`, `BKPI-06` | `DEMO-01`, `DEMO-04` |
| **BP-06** Synthetic vs. Live Contamination | `FR-001`–`FR-005`, `FR-008`, `FR-023`, `FR-025`, `FR-031` | `NFR-003`–`NFR-006` | `UC-01`, `UC-02`, `UC-04`, `UC-06` | `US-001`, `US-002`, `US-007`, `US-008`, `US-010`, `US-013`, `US-016`, `US-017` | `TKPI-02`, `BKPI-06` | `DEMO-01`, `DEMO-02`, `DEMO-04`, `DEMO-05` |

---

## 14. Document Governance & Stakeholder Sign-Off Summary

### 14.1 Recorded Project & Review Decisions *(Working Alignment — Pending Formal Sponsor Ratification)*
*(These decisions (`DEC-01`–`DEC-08`) document working review alignment established to guide PoC BRD drafting. They are distinct from unvalidated Assumptions in Section 10.1 and Open Business Questions in Section 10.4, and **do not imply formal Executive Sponsor (`STK-01`) or cross-functional stakeholder sign-off** until explicitly ratified in Section 14.2.)*

- **DEC-01 (Spend Control Posture):** Prioritise soft controls (scoped budgets, threshold alerts, explainable recommendations) and include a practical Demo Mode pre-request circuit breaker (explicitly distinguished from a strict distributed production financial guarantee); treat dry-run simulation as stretch; defer enterprise multi-stage approval workflows (`FR-030`).
- **DEC-02 (4-Tier Quality Evaluation Separation):** Strictly distinguish Deterministic Simulation Results, Heuristic Quality Proxy Results, Human Evaluation of Simulated Outputs, and Optional Human Evaluation of Actual Live-Model Outputs (`FR-031`); prohibit claiming that simulated outputs prove real LLM quality; defer optional LLM-as-a-judge post-MVP.
- **DEC-03 (Telemetry Provenance Invariant):** Mandatory immutable `telemetry_source` tagging (`LIVE_PROVIDER`, `DETERMINISTIC_SIMULATION`, `HISTORICAL_DEMO_DATASET`) with zero silent cross-source aggregation (`TKPI-02` = 0).
- **DEC-04 (5-Dimension Cost Attribution):** Mandatory schema attribution across `application`, `department_team`, `environment`, `provider_model`, and `use_case`, with `unattributed` / `unknown_model` ingestion fallbacks.
- **DEC-05 (Evidence-Based Optimization & 6-Element Explainability):** Prioritise 2 core implementable detection rules (`FR-016`) backed by 6 mandatory explainability elements and a deterministic 3-factor signal-confidence matrix (`FR-017`); move duplicate fingerprinting and retry analysis to stretch (`FR-032`).
- **DEC-06 (3-Week MVP Spine Feasibility):** Lock Tier 1 (`Must`) strictly to the functional end-to-end journey (`Demo Execution → Usage Capture → Versioned Estimated Costing → 5-Dim Attribution → FinOps Dashboard → 2 Core Detection Rules → Explainable Recommendations → Basic Evaluation with Simulated-vs-Live Separation`); sequence Tier 2 (`Should`) guardrails only after Tier 1 is solid.
- **DEC-07 (Estimated Cost Basis & Pricing Scope):** Define Phase 1 costs strictly as **Estimated Inference Costs** on a versioned standard input/output token rate card (8-decimal `ROUND_HALF_UP`), with explicit `ESTIMATED`, `PARTIAL_ESTIMATED`, `UNPRICED`, `UNKNOWN_USAGE`, and `ZERO_BLOCKED` states (excluding partial estimates from complete spend totals); defer cached/reasoning token pricing and invoice reconciliation.
- **DEC-08 (Metadata-Only Privacy Default):** Enforce metadata-only telemetry capture by default (`FR-005`, `NFR-004`); require explicit opt-in restricted to synthetic PoC data for any raw prompt/response persistence until InfoSec approves production controls (`OBQ-04`).

### 14.2 Formal Stakeholder Sign-Off *(All Pending)*

| Role | Stakeholder | Validation Scope | Review Status | Sign-Off Date |
| :--- | :--- | :--- | :--- | :--- |
| Executive Sponsor | Head of AI Engineering (`STK-01`) | Overall BRD v1.2, Working Decisions `DEC-01`–`DEC-08`, Tier 1–3 MVP Scope, `OBQ-01`/`06`/`08` | **Pending Review** | — |
| Financial Governance | FinOps / Finance Lead (`STK-02`) | Attribution taxonomy, Estimated Cost Basis, `BKPI-01`–`05`, `OBQ-02`/`07` | **Pending Review** | — |
| Engineering Leadership | AI / ML Engineering Leads (`STK-03`) | Core detection rules, Evaluation workspace, `NFR-001`, `OBQ-01` | **Pending Review** | — |
| Business Domains | Domain Application Owners (`STK-04`) | Quality rubrics, 4-tier labeling, `OBQ-03`/`05` | **Pending Review** | — |
| Governance & Risk | InfoSec & Data Governance (`STK-05`) | Metadata-only default (`NFR-004`), `OBQ-04` | **Pending Review** | — |
| Platform Operations | AI Platform / Ops Lead (`STK-06`) | Pricing edge cases, Demo circuit breaker, `NFR-002`/`007` | **Pending Review** | — |
