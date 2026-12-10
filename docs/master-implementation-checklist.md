# AI Finance Operations Company

# Master Implementation Checklist v1.0

## Document Control

| Field | Value |
| --- | --- |
| Document | AI Finance Operations Company — Master Implementation Checklist v1.0 |
| Path | `docs/master-implementation-checklist.md` |
| Version | 1.0 |
| Status | Execution baseline. Not approved, not started, no task verified. |
| Owner | Founder (Youssef Samir) |
| Prepared by | Agent implementation task, 2026-12-10 |
| Repository | `youssefsamir9449/ai-finance-operations-company` |
| Baseline inspected | `main` at `4f90663ac65f2c6245e07b3b6b159eb810a01fc7` (2026-12-10 16:28:41 +0200, "Merge pull request #10 from youssefsamir9449/ci/manual-workflows") |
| Inspection date | 2026-12-10 |
| Change class | Documentation only. No application source, model, migration, API contract, workflow, CI file or deployment file is changed by this document. |
| Authority | The founder's instruction of 2026-12-10 to convert the approved implementation plan into a complete hierarchical execution checklist, preserving the decisions in section 3. |
| Supersedes | Nothing. It is the execution layer above `docs/architecture/architecture-gap-analysis.md`; it does not replace the blueprints it cites. |
| Review cycle | Reviewed whenever a milestone gate is claimed, and whenever a founder decision in section 16 changes. |

### How to read this document

1. A checkbox is unchecked until the task's own evidence exists and has been verified by someone other than the agent that produced it. Existing code is never evidence that a task is done.
2. Each workstream states its objective, the verified baseline, its numbered tasks, dependencies, deliverables, acceptance criteria, required testing, the evidence that closes it, and the decisions still open.
3. Section 5 defines the status vocabulary. Section 6 shows what blocks what. Section 15 states where the programme actually stands today.
4. The three phases and twenty-one workstreams are numbered exactly as the founder's plan states them. No workstream is merged, dropped or renumbered.

---

## 1. Purpose

This document is the official execution checklist for turning the current repository into the complete AI Finance Operations Company described by the founder. It exists so that a person or an agent can open it, pick the next unblocked task, do it, prove it, and check it off without re-deciding the architecture.

What it is:

- A hierarchical checklist: phase, workstream, numbered executable task, verification, acceptance criteria.
- A truthful map of what exists today, what exists but is unproven, and what does not exist at all.
- A dependency system: workstreams are sequenced, not treated as twenty-one independent projects.
- A gate system: five acceptance gates, each requiring evidence before the phase behind it starts.

What it is not:

- Not a roadmap summary. Every workstream carries its actual tasks.
- Not a claim that anything is built. Nothing in this document is checked, and section 15 records zero verified tasks.
- Not an implementation authorisation. It plans work; it does not perform it.
- Not a substitute for the source blueprints. Where a blueprint and this checklist disagree, the blueprint is the business requirement and this document is the plan to satisfy it.

### 1.1 Definition of done used throughout

A task is complete only when all four hold:

1. The artefact exists in the repository or in the named external system, at a commit or an identifier that can be named.
2. The task's acceptance line is satisfied by evidence, not by inspection of the artefact's name.
3. The required test or verification in the task's workstream section has run and its result is recorded.
4. A second party (the founder, or a different agent than the author) has seen that evidence.

Anything less is `Implemented, not verified` at best.

---

## 2. Target Operating Model

The company sells a finance department, not software and not hours. The client buys a defined financial cycle, agreed outputs, delivery dates, quality control and independent review. The platform runs the department; the founder holds authority.

### 2.1 What the company does for a client

| Layer | What it means | Where it lives |
| --- | --- | --- |
| Commercial | ICP, proposals, pricing, contracts, packages | Company Scope, central platform |
| Client lifecycle | Acquisition, discovery, contracting, onboarding, delivery, independent review, reporting, retention and expansion | Company Scope for stages 1 to 3 and 8; Client Scope for 4 to 7 |
| Finance operations | Bookkeeping, AP, AR, bank reconciliation, GL and closing, reporting, FP&A, treasury, specialised services | Client Scope, one isolated context per client and legal entity |
| Accounting record | Journals, invoices, ledgers, balances, periods, tax | The client's own self-hosted ERPNext Site |
| Control | Quality review, reconciliation audit, controls testing, compliance, professional approval | Independent Risk & Quality scope |

### 2.2 Service packages

Three packages are defined in `docs/master-blueprint.md` (Part 20): Essential Finance Operations, Business Finance Operations, and Finance Intelligence. Each package must carry its own transaction limits, deliverables, reporting deadlines and additional charges. No client is served outside a contracted package: the engagement record decides which workflows, reports and specialised services are active for that client.

### 2.3 Workflow families

The service delivery blueprint defines the workflow families the department runs. They are the unit of automation and the unit of acceptance:

| Code | Workflow | Primary blueprint |
| --- | --- | --- |
| WF-00 | Client Data Intake | `docs/service-delivery-blueprint.md` Part 2 |
| WF-01 | Bookkeeping & Transaction Processing | Part 3 |
| WF-02 | Accounts Payable | Part 4 |
| WF-03 | Accounts Receivable & Revenue | Part 5 |
| WF-04 | Bank Reconciliation | Part 6 |
| WF-05 | General Ledger & Adjustments | Part 7 |
| WF-06 | Month-End and Year-End Close | Part 8 |
| WF-07 | Financial Statements & Management Reporting | Part 9 |
| WF-08 | Financial Planning & Analysis | Part 10 |
| WF-09 | Treasury & Cash Management | Part 11 |

### 2.4 The three agent populations

| Population | Operates on | Never automatically reaches |
| --- | --- | --- |
| Company Agents (executive, commercial, client experience, corporate services, technology) | The company's own records, pipeline, workforce, costs, contracts | A client's accounting data, documents or ERPNext Site |
| Client Finance Agents (finance operations, per client) | One client's legal entities, documents, tasks and ERPNext Site | Any other client, and the company's own commercial records |
| Risk & Quality Agents (independent) | Review evidence produced by the other two populations | Source documents beyond the evidence required for a review |

The same logical role (for example FO-19 Journal Entry Agent) may exist as several operational instances, one per client, each with its own context, credentials, permissions, sessions and execution record.

### 2.5 Authority chain for money

Preparing, reviewing, approving, posting and delivering are five separate responsibilities, held by five separate actors. No agent approves its own work. No posting happens outside the approval engine. No delivery to a client happens without a client-authorised decision.

---

## 3. Foundational Architectural Decisions

These five decisions are fixed. They are not reopened by any task in this document. Each workstream below assumes them.

### FAD-01 Self-hosted ERPNext, one isolated environment per customer

| Element | Decision |
| --- | --- |
| Hosting | ERPNext is self-hosted and operated by this company. No dependency on the ERPNext developer's infrastructure, on Frappe Cloud, or on any vendor-hosted instance. |
| Isolation unit | One ERPNext Site, one database, one set of credentials, one set of files and backups, one configuration and accounting-policy set, one connection and health record per customer. |
| Legal entities | One Site may hold several legal companies belonging to the same customer. Legal entity isolation is inside the Site, not by adding Sites. |
| Physical topology | Not fixed here. Separate Bench, containers, separate stacks and separate servers are all permitted; the choice is made per customer tier against security, cost and operational load (task 6.1.3 and decision FD-09). |
| Ownership of operations | Installation, hosting, upgrades, maintenance, backup, restore and recovery are the company's responsibility, proven by runbooks and drills, not by contract text alone. |
| Forbidden | Sharing one Site between two customers. Treating a vendor-hosted instance as production. Assuming a physically separate server per customer by default. |

### FAD-02 Two independent Agent operating scopes

Company Agents and Client Finance Agents are separate populations with separate permissions, contexts, memory, sessions, credentials and records. A Company Agent does not gain client accounting access by seniority, by reporting line, or by being the founder's agent. Risk & Quality Agents are a third, independent scope. The same logical role can have several client-scoped instances.

### FAD-03 ERPNext is the accounting system of record

The central platform owns: customers, organisations, legal entity mappings, agent identities and instances, tasks, workflows, permissions, approvals, documents and extraction results, audit records, integration references, monitoring. The client's ERPNext Site owns: transactions, ledgers, invoices, periods, tax and balances.

No general ledger, no posting engine and no balance computation is built inside the central platform. The existing journal draft tables remain a preparation and evidence layer; they are not a ledger and must never be presented as one.

### FAD-04 Document-to-finance workflow

A client uploads a document with a short description. The finance agents run a controlled chain:

Document Reception → Extraction → Validation → Classification → Accounting Preparation → Independent Review → Required Approval → ERPNext Posting → Posting Confirmation → Downstream Financial Analysis

Each stage consumes the structured output of the previous stage. No agent re-extracts a document to avoid using a validated extraction result, and no downstream agent silently reinterprets an upstream decision.

### FAD-05 Human authority and approvals

Agents never approve their own work, never bypass a client approval, never invent a missing accounting fact, never claim a posting that ERPNext has not confirmed, and never execute a restricted financial operation without the authority the approval matrix grants. Where the required information is missing, the correct agent behaviour is an exception, not a guess.

### 3.1 Decisions this document makes that the blueprints left open

| ID | Decision | Reason | Reversible? |
| --- | --- | --- | --- |
| FAD-06 | The checklist is the single execution tracker; no parallel tracker is authoritative. | Two trackers produce two truths about what is done. | Yes, by founder decision |
| FAD-07 | A workstream is "complete" only when its gate passes with evidence; a workstream can be 90 percent done and still block the phase. | Prevents a phase starting on unfinished foundations. | No |
| FAD-08 | Existing code that contradicts a foundational decision is replaced, not extended. | The Odoo adapter and the draft ledger must not grow into a second accounting product. | No |

---

## 4. Current Repository Baseline

### 4.1 How this baseline was produced

The repository was cloned and read at `4f90663` on 2026-12-10. Facts below were read from the tree, not taken from older documents. Where a number comes from a generated artefact rather than a fresh run, it says so. No test suite, migration, build or live integration was executed while writing this document; section 4.5 lists exactly what that leaves unverified.

### 4.2 Verified platform facts at `4f90663`

| Fact | Value | Where it was read |
| --- | --- | --- |
| Mapped tables | 67 (`__tablename__` declarations) | `backend/app/**/*.py` |
| Non-public Postgres schemas | 11: `core`, `identity`, `security`, `ops`, `docs`, `knowledge`, `finance`, `integrations`, `audit`, `monitoring`, `app` | `backend/app/core/database.py` (search path) |
| Alembic revisions | 38, head `0037_rls_coverage` | `backend/migrations/versions/` |
| Route registrations | 175 | `backend/app/**/router.py`, `tasks/run_router.py`, `core/health.py` |
| Backend size | 17,917 lines under `backend/app` | line count |
| Frontend size | 12,358 lines under `frontend/src` | line count |
| Frontend surfaces | Company Admin shell with 16 founder tabs, a 9-tab client portal inside the same bundle, and a published status board under `frontend/file-status/` | `docs/milestone-7-frontend.md`, `docs/milestone-9-client-portal.md` |
| Seeded agent roles | 81 | `backend/app/shared/seed/data/roles.json` |
| Agent tools | 13 behind the gateway: 4 read, 1 preparation, 2 controlled write, 6 restricted | `backend/app/agent_runtime/gateway.py` |
| Test files / declared test functions | 62 / 482 | `backend/tests/` |
| Last recorded suite result | 507 passed, 1 skipped, 0 failed, generated 2026-12-10T15:18:10+02:00 from a run at `6dc5edf` | `frontend/file-status/src/status.generated.json` |
| CI | Five jobs, now `workflow_dispatch` only. No run starts on a push or a pull request. | `.github/workflows/ci.yml` |
| Accounting providers registered | None (`_ADAPTERS = {}`); the verify endpoint answers 503 for every provider | `backend/app/integrations/accounting/registry.py` |
| ERPNext references in the repository | Only in the prose of `docs/architecture/architecture-gap-analysis.md`. No code, no configuration, no migration, no test. | `grep -ril erpnext .` |
| Workflow business executors | None. `EXECUTORS` is empty; an unregistered task type now fails closed instead of reporting success. | `backend/app/workflow_engine/engine.py` |
| Secret storage | Environment variables only; no secret manager, no credential reference by name | `backend/app/core/config.py`, `docs/operations/runbook.md` |

### 4.3 Capability status, workstream by workstream

The table states the baseline each workstream starts from. It is not progress against this checklist; it is what already exists before any task in this document is done.

| # | Workstream | Baseline status | Deciding evidence |
| --- | --- | --- | --- |
| 1 | Finalize target architecture | Partially implemented | `docs/master-blueprint.md`, `docs/architecture/ADR-001-*`, `docs/architecture/architecture-gap-analysis.md`, `docs/dbi-001.md`; no ERPNext topology document exists |
| 2 | Separate Company and Client agents | Not implemented as a mechanism | 81 roles seeded with departments and reporting lines; no scope field distinguishes company from client agents |
| 3 | Agent instance isolation and runtime | Implemented with a known defect | `backend/app/agent_runtime/runner.py::_instance_for` selects by role only (section 4.4) |
| 4 | Secret management | Missing | environment variables only; runbook records secrets management as unproven |
| 5 | ERPNext adapter | Missing | registry empty; one Odoo adapter exists, unregistered, no transport |
| 6 | ERPNext provisioning | Missing | no provisioning code anywhere in `backend/` |
| 7 | Client accounting onboarding | Scaffold only | `core.client_readiness_checks`, `core.client_accounting_configurations` (free text, unconsumed) |
| 8 | Document intelligence | Partially implemented | upload ticket, versions, checksums, fail-closed scan gate, extraction queue; extraction provider `none`, no OCR, no object storage, no retention |
| 9 | First complete GL workflow (WF-01) | Partially implemented | journal drafts with balance enforcement, transaction staging, mapping rules v2, promotion behind an approved request; no posting, no chart of accounts, no executor |
| 10 | Accounts payable | Missing | no invoice object, no matching, no aging |
| 11 | Accounts receivable | Missing | nothing |
| 12 | Bank reconciliation and GL operations | Partially implemented | `reconciliation_runs`, `reconciliation_items`, CSV statement import; no feed, no matching engine, no accruals, no fixed assets |
| 13 | Month-end and year-end close | Missing | `finance.closing_periods` model only |
| 14 | Financial and management reporting | Partially implemented | `reporting_runs` with review and publication states; no rendering, no delivery, no client receipt |
| 15 | Treasury and cash management | Missing | nothing |
| 16 | Financial planning and analysis | Missing | `monitoring.budgets` is agent cost control, not client budgeting |
| 17 | Specialised services (payroll, cost accounting, tax) | Missing | no module, no model, no workflow |
| 18 | Risk, quality and compliance | Not implemented as an operating department | RC-01 to RC-08 exist as registered roles and approval queues; no review execution, no evidence pack, no independence test |
| 19 | Audit and monitoring | Partially implemented | append-only audit events, cost records, health endpoints; no audit read API, no metrics, no tracing, no alerting, no SLA measurement |
| 20 | Company Admin and Client Portal separation | Partially implemented | ADR-001 approved; portal is 9 tabs inside the admin bundle; no separate build, no separate deployment |
| 21 | Production readiness and scaling | Missing | local environment only; no staging, no production, no PITR, no load test, no isolation attack suite |

### 4.4 The Agent Instance selection defect, as it stands at `4f90663`

The founder's instruction names this explicitly, so it is recorded precisely.

`backend/app/agent_runtime/runner.py::_instance_for(db, configuration)` does this:

1. Selects the newest `AgentInstance` whose `agent_role_id` matches the loaded role, ordered by `created_at` descending, and returns it.
2. If none exists, creates one with `agent_role_id`, a generated `instance_name` and `status = ACTIVE`.
3. Never reads or writes `AgentInstance.client_id`, although the column exists (`backend/app/modules/agents/models.py`, `AgentInstance.client_id`, foreign key to `core.clients.id`, nullable).
4. Takes no lock and relies on no constraint, so two concurrent runs can both find nothing and both insert.

Consequences that remain true today:

- The first client to run a role creates the instance that every later client's runs are attributed to. `AgentRun.agent_instance_id`, cost attribution and any future per-instance session or credential binding follow that wrong instance.
- Client-scoped instances cannot be created through the runtime at all, so FAD-02 cannot be satisfied by the current code path.
- Nothing in the test suite selects by client: `backend/tests/` contains no test asserting that a run for client B never binds client A's instance.
- Tool calls are still scoped by the task's `client_id` through `gateway.ToolContext`, so this is not by itself a cross-tenant data leak today. It is a wrong-attribution and wrong-isolation defect that becomes a security defect the moment an instance carries credentials, memory or a Site binding.

What the checklist therefore requires in workstream 3: correct resolution by (role, client, and engagement where the role is engagement-scoped), a uniqueness constraint that makes duplicates impossible, provisioning of the missing instance inside the run transaction, concurrency tests, and a regression test that a cross-client selection is refused. Nothing in this document claims any of that is done.

### 4.5 What this inspection did not verify

| Not verified | Why | What would verify it |
| --- | --- | --- |
| The 507-test figure | Quoted from the generated status file at `6dc5edf`; dependencies were not installed and no suite was run for this document | A run of `python -m pytest -q` in `backend/` at the merge commit, recorded in the PR that claims it |
| Any behaviour of the API under load, or against a real database beyond the suite | Not executed here | Staging environment with a real PostgreSQL 19 instance (target version is unverified) |
| Any ERPNext behaviour | Nothing exists to verify | Tasks 5 and 6 |
| The OIDC / Auth0 path | No tenant exists; never run | Workstream 21, identity tasks |
| The 81 seeded roles' completeness against the workforce specification | Role rows were counted, not compared field by field | Task 2.1.2 |
| Whether documentation elsewhere contradicts the tree | Not audited in this pass | Task 1.1.4 |

---

## 5. Implementation Status Legend

| Status | Meaning | May a task be checked? |
| --- | --- | --- |
| `Missing` | No code, no configuration, no test, no runbook exists | No |
| `Scaffold` | A model, table, interface, screen or document exists; nothing executes it end to end | No |
| `Partially implemented` | Some real behaviour exists and is tested; a named part of the acceptance line is absent | No |
| `Implemented, not verified` | The work exists but its acceptance evidence is missing or unreviewed | No |
| `Implemented and verified` | Acceptance evidence exists, has run, and a second party reviewed it | Yes, with the evidence reference recorded |
| `Unverified external dependency` | The result depends on a system outside the repository (ERPNext Site, model provider, scanner, mail provider) that has not been exercised | No |
| `Deferred decision` | Work cannot start until a founder decision in section 16 is recorded | No |

Two rules that follow from the legend:

1. A screen is not a workflow. A registered agent is not an executor. A passing stub-transport test is not a live integration. A draft journal is not a posting.
2. Status is set by evidence, never by intent. If progress cannot be derived objectively, the status stays `Unverified`.

---

## 6. Dependency Map

### 6.1 Workstream dependencies

| Workstream | Depends on | Blocks |
| --- | --- | --- |
| 1 Architecture | none | 2, 3, 4, 5, 6, 7, 20 |
| 2 Agent scopes | 1 | 3, 9, 18, 20 |
| 3 Agent instance isolation | 1, 2 | 9, 19, 21 |
| 4 Secret management | 1 | 5, 6, 7, 21 |
| 5 ERPNext adapter | 1, 4 | 6, 7, 9, 10 to 17 |
| 6 ERPNext provisioning | 4, 5 | 7, 21 |
| 7 Client accounting onboarding | 5, 6 | 9, 10 to 17, 21 |
| 8 Document intelligence | 1, 4 | 9, 10, 11, 12 |
| 9 First complete GL workflow | 2, 3, 5, 7, 8 | 10 to 17, 18, 19 |
| 10 Accounts payable | 9 | 12, 13, 15 |
| 11 Accounts receivable | 9 | 12, 13, 15 |
| 12 Bank reconciliation and GL operations | 9, 10, 11 | 13, 14 |
| 13 Month-end and year-end close | 10, 11, 12 | 14 |
| 14 Reporting | 9, 12, 13 | 15, 16, 21 |
| 15 Treasury | 10, 11, 12 | 16, 21 |
| 16 FP&A | 14, 15 | 21 |
| 17 Specialised services | 9, 12, 13 | 21 |
| 18 Risk, quality, compliance | 9, 14 | 21 |
| 19 Audit and monitoring | 3, 9 | 21 |
| 20 Company Admin and Client Portal | 1, 2, 18 | 21 |
| 21 Production readiness | all of the above | launch |

### 6.2 The critical path, stated plainly

```
1 → 2 → 3 ─┐
4 → 5 → 6 → 7 ─┴→ 9 → 10/11 → 12 → 13 → 14 → 16 → 21
```

Workstreams 8 and 18 to 20 run beside the critical path. Nothing in Phase 2 starts before Gate C, and Gate C cannot pass before a real ERPNext Site has accepted a real posting from a real document.

### 6.3 Parallel work that is genuinely safe

- 4 (secrets) and 8 (documents) can proceed once 1 is signed off, in parallel with 2 and 3.
- 19 (audit read surface) and 20 (application separation) can start once 1 is signed off; they do not need the ledger.
- 18 can write its review procedures and evidence formats before 9 exists, but cannot pass until it has real work to review.

---

## Phase 1: Foundation & Integration

**Objective:** establish the final architecture, separate the agent scopes, secure the integrations, provision an independent self-hosted ERPNext environment per customer, and onboard the first customer onto it.

**Exit condition:** Gate A and Gate B pass with evidence. No Phase 2 workstream starts before Gate B.

---

## 1. Finalize Target Architecture

### Objective

Produce one approved target architecture that the rest of the programme builds against: application boundaries, data ownership, the ERPNext topology, the security and network model, and the decision record that ties each choice to its reason. This is not a document exercise for its own sake: every later workstream cites one of its outputs, and a wrong boundary here is built twice.

### Existing implementation status

`Partially implemented`. The repository already holds a substantial architectural record: `docs/master-blueprint.md` (2,411 lines), `docs/service-delivery-blueprint.md` (2,142), `docs/agent-workforce-specification.md` (2,952), `docs/dbi-001.md` (3,595), `docs/data-dictionary.md` (generated from the models), `docs/architecture/ADR-001-frontend-application-boundaries.md`, and `docs/architecture/architecture-gap-analysis.md`, which reconciles the others against the tree at `100001f`. What does not exist: any document describing a self-hosted ERPNext Site per customer, its provisioning, its network position, its backup regime, or the mapping from a client legal entity to an ERPNext company. `grep -ril erpnext` reaches only the gap analysis prose. The target architecture for the accounting layer is therefore missing, not partially written.

### Detailed checklist

#### 1.1 Repository and implementation assessment

- [ ] 1.1.1 Record the current `main` HEAD, the open pull requests and the last merged commit in the architecture baseline document.
- [ ] 1.1.2 Re-run the capability inventory of `backend/app` (modules, engines, routers, permissions, tools) at the baseline commit and record the numbers with their commands.
- [ ] 1.1.3 Inventory every frontend surface and its backend dependency, including the published status board, and record it in one table.
- [ ] 1.1.4 Audit every existing document that describes the tree and list each statement that is no longer true, with the file and line.
- [ ] 1.1.5 Record the agent runtime, workflow engine, approval engine and tool gateway as they actually behave, naming the empty `EXECUTORS` registry and the unregistered accounting registry explicitly.
- [ ] 1.1.6 Record the tenant model as it is (one database, `clients.id` as tenant, forced RLS) and state plainly that it is not yet the per-customer Site model.
- [ ] 1.1.7 Record the 67 mapped tables and 11 schemas, and mark which tables are reserved with no owning code (`knowledge.knowledge_versions` is the known case).

#### 1.2 Review of source blueprints and architectural decisions

- [ ] 1.2.1 Map every requirement in `docs/master-blueprint.md` to a workstream number in this checklist, and list any requirement that maps to none.
- [ ] 1.2.2 Map every workflow in `docs/service-delivery-blueprint.md` (WF-00 to WF-09) to the workstream that builds it.
- [ ] 1.2.3 Reconcile the 81 seeded roles in `backend/app/shared/seed/data/roles.json` against `docs/agent-workforce-specification.md`, field by field, and list every role, tool, authority and prohibition that differs.
- [ ] 1.2.4 Reconcile `docs/dbi-001.md` against the models and record every divergence that needs a model or migration decision rather than a documentation change.
- [ ] 1.2.5 Confirm ADR-001 as the approved frontend boundary decision and record the decisions it leaves open as inputs to workstream 20.
- [ ] 1.2.6 Record the founder decisions taken since the gap analysis (self-hosted ERPNext per customer, the two agent scopes) as decisions FAD-01 to FAD-05 and mark the gap-analysis decisions they close.
- [ ] 1.2.7 List every place in the existing documents that contradicts FAD-01 to FAD-05 and state which workstream corrects it.

#### 1.3 Application boundaries

- [ ] 1.3.1 Define the Company Admin application's responsibilities, its users and what it must never serve.
- [ ] 1.3.2 Define the Client Portal application's responsibilities, its users and the exact data it may read.
- [ ] 1.3.3 Define the status board's role as a published internal artefact and confirm it holds no client data.
- [ ] 1.3.4 Define the API's position: one backend serving both applications, with two authentication populations and two permission sets.
- [ ] 1.3.5 Record the rule that no application imports another application's source, and name the current exception (the portal inside the admin bundle).
- [ ] 1.3.6 Decide and record where the agent workforce console lives (Company Admin only) and why it is never reachable from the portal.

#### 1.4 Backend responsibilities

- [ ] 1.4.1 Record the responsibility of each existing module (`identity`, `organization`, `clients`, `engagements`, `agents`, `permissions`, `security`, `approvals`, `budgets`, `tasks`, `workflows`, `documents`, `finance`, `integrations`, `reporting`, `support`, `sessions`, `exceptions`, `dashboard`, `audit`).
- [ ] 1.4.2 Define which new modules the target requires (ERPNext adapter, provisioning, secret access, extraction, bank feeds, payroll, tax, fixed assets, treasury, FP&A, monitoring) and where each one sits.
- [ ] 1.4.3 Record the rule that engines are imported by modules, never the reverse, and confirm the current tree follows it.
- [ ] 1.4.4 Name the oversized modules that must not grow further (`finance/router.py` 858 lines, `shared/seed/bootstrap.py` 637, `documents/router.py` 545, `clients/router.py` 531, `workflow_engine/engine.py` 517, `agent_runtime/gateway.py` 451) and state the split each one needs before new work lands.
- [ ] 1.4.5 Decide and record whether the empty `backend/app/tool_gateway/` package is removed or becomes the real gateway location, so there is one answer rather than two.
- [ ] 1.4.6 State the rule that no second ledger, posting engine or balance computation is created inside the backend.

#### 1.5 Company Admin and Client Portal responsibilities

- [ ] 1.5.1 Write the responsibility matrix: for each screen area, which application owns it and which permission gates it.
- [ ] 1.5.2 Confirm the founder dashboard's scope (clients, workforce, workflows, approvals, costs, health) and list the screens that must move out of it.
- [ ] 1.5.3 Confirm the portal's scope (documents, status, exceptions, reports, approvals, support, contract) and list what it must never show (internal notes, cost, other clients' aggregates).
- [ ] 1.5.4 Record how a portal identity is routed away from the admin shell, and the test that must keep it that way.
- [ ] 1.5.5 Record the data each application may cache, and the rule that neither application stores client documents.

#### 1.6 Company and Client agent operating scopes

- [ ] 1.6.1 Define Company Scope in terms of what an agent can read, write, approve and cost against.
- [ ] 1.6.2 Define Client Scope in terms of client, legal entity, engagement, document and ERPNext permissions.
- [ ] 1.6.3 Define the Risk & Quality scope and its independence requirements.
- [ ] 1.6.4 Record how a logical role becomes several operational instances and what is per-instance (context, credentials, memory, sessions, records).
- [ ] 1.6.5 Record the prohibition on supervisory access to client source documents and state the audited exception path if the founder grants one.
- [ ] 1.6.6 Publish the scope model as a table of role code to scope to instance policy, to be filled in by workstream 2.

#### 1.7 Organisation, client, legal entity and engagement relationships

- [ ] 1.7.1 Draw the entity model as it exists: `core.clients`, `core.client_entities`, `core.engagements`, `identity.users`, `identity.client_memberships`.
- [ ] 1.7.2 Define the client to Site cardinality (one client, one Site) and the client to legal entity cardinality (one client, many entities, entities inside one Site).
- [ ] 1.7.3 Define the engagement as the unit that binds a client, a package, a legal entity set and an active workflow set.
- [ ] 1.7.4 Record the missing external reference on `core.client_entities` and state the target field and its uniqueness rule (this is finding F-09; the fix is task 7.2.2).
- [ ] 1.7.5 Define what happens when a client adds a legal entity mid-engagement, and who approves it.
- [ ] 1.7.6 Define what happens when a client changes its functional currency or fiscal year, and which controls prevent a silent restatement.

#### 1.8 ERPNext Site and database mappings

- [ ] 1.8.1 Define the Site record: name, host, database, version, status, owner, creation date, credential reference, health status.
- [ ] 1.8.2 Define the mapping from a client legal entity to an ERPNext company inside that client's Site.
- [ ] 1.8.3 Define the naming convention for Sites, databases, API users and backups.
- [ ] 1.8.4 Define the reference the platform keeps for each external object it creates (journal, invoice, payment) and its idempotency key.
- [ ] 1.8.5 Define what the platform does not store: balances, trial balances beyond a cache, ledgers.
- [ ] 1.8.6 Record the multi-company case explicitly: several legal entities, one Site, one chart of accounts policy per company where required.
- [ ] 1.8.7 Define the health and connection record per Site, including the last successful call and the last failure.

#### 1.9 Source-of-truth and data ownership rules

- [ ] 1.9.1 Write the ownership table: object, system of record, who may write it, who may read it.
- [ ] 1.9.2 Record that a document's bytes live in the platform's storage and its accounting effect lives in ERPNext.
- [ ] 1.9.3 Record that an extraction result is platform-owned evidence and is never overwritten by a later re-extraction without a version.
- [ ] 1.9.4 Record that an approval decision is platform-owned and cannot be reconstructed from ERPNext.
- [ ] 1.9.5 Record the reconciliation rule when platform records and ERPNext disagree: ERPNext wins for balances, the platform wins for evidence, and the difference becomes an exception.
- [ ] 1.9.6 Forbid a platform-computed figure from being presented as a client's balance without an ERPNext source and a retrieval timestamp.

#### 1.10 Document storage and evidence management

- [ ] 1.10.1 Define the storage abstraction (interface, local development implementation, production object storage) and where it sits.
- [ ] 1.10.2 Define the evidence model: document, version, checksum, extraction, validation, classification, journal link, approval, posting confirmation.
- [ ] 1.10.3 Define retention per evidence class and the deletion rules that must not break audit.
- [ ] 1.10.4 Define how evidence is exported for a client, an auditor or a regulator, and what the export contains.
- [ ] 1.10.5 Define the immutability rule: a posted journal's evidence set cannot be edited, only superseded.

#### 1.11 End-to-end data flow

- [ ] 1.11.1 Draw the flow for one document from upload to posted journal to report line, naming every store it touches.
- [ ] 1.11.2 Draw the flow for a client approval from request to decision to execution, naming the payload hash binding.
- [ ] 1.11.3 Draw the flow for an agent run: task, context, tool call, approval, result, cost record.
- [ ] 1.11.4 Draw the flow for a report from trial balance retrieval to client delivery.
- [ ] 1.11.5 Mark every point in these flows where a failure leaves an inconsistent state, and name the compensating action.
- [ ] 1.11.6 Confirm that no flow writes to ERPNext outside the adapter and the approval engine.

#### 1.12 Infrastructure topology

- [ ] 1.12.1 Define the platform's own environments (development, test, staging, production) and their data.
- [ ] 1.12.2 Define the ERPNext environment topology and its separation from the platform's network.
- [ ] 1.12.3 Define how the platform reaches a customer Site (public HTTPS with an allow-list, private network, or a VPN) and the rule for each tier.
- [ ] 1.12.4 Define the database topology: platform database, per-customer ERPNext database, and the rule that no query crosses them.
- [ ] 1.12.5 Define the queue and worker topology and state what happens when a worker dies mid-run.
- [ ] 1.12.6 Define the capacity model per customer (documents per month, transactions per month, users) and the threshold at which a customer needs its own infrastructure.
- [ ] 1.12.7 Record the current reality: one shared PostgreSQL 16 locally, no Redis in the environment, no deployed environment at all.

#### 1.13 Self-hosting strategy

- [ ] 1.13.1 Compare Bench on a dedicated host, containerised ERPNext per customer, and a separate stack per customer, on isolation, cost, upgrade effort, backup effort and blast radius.
- [ ] 1.13.2 Recommend one default for the first customers and one escalation path for customers that need more isolation.
- [ ] 1.13.3 Record the upgrade policy: who decides, how a version is pinned per Site, how a rollback is proven.
- [ ] 1.13.4 Record the licensing and support posture for self-hosting ERPNext and Frappe, from upstream sources, at the date of the decision.
- [ ] 1.13.5 Record the staffing assumption: which human role operates the Sites, and what happens outside that role's hours.
- [ ] 1.13.6 Record what the company does not rely on: no Frappe Cloud, no vendor-hosted site, no vendor-run upgrades.

#### 1.14 ERPNext and Frappe version compatibility

- [ ] 1.14.1 Record the chosen ERPNext major version and its Frappe Framework and Python dependency requirements, from upstream release documentation, with the date read.
- [ ] 1.14.2 Record the support window of that version and the next upgrade deadline.
- [ ] 1.14.3 Record the compatibility of the chosen version with the platform's Python and PostgreSQL versions.
- [ ] 1.14.4 Record how a Site's version is detected at connect time and what the adapter does when a Site is on an unsupported version.
- [ ] 1.14.5 Record the API surface the adapter depends on and how a deprecation is detected before it breaks a posting.
- [ ] 1.14.6 Record the test policy: which ERPNext version the integration suite runs against, and that a version bump is a tested change, not an in-place upgrade.

#### 1.15 Security and network architecture

- [ ] 1.15.1 Define the trust boundaries: browser, platform API, agent runtime, tool gateway, adapter, customer Site, storage.
- [ ] 1.15.2 Define the authentication model for each boundary, including the ERPNext API user and its least privilege.
- [ ] 1.15.3 Define encryption in transit and at rest for documents, credentials and backups.
- [ ] 1.15.4 Define network egress rules so a customer Site is reachable only from the adapter's runtime.
- [ ] 1.15.5 Define the rate limits and backoff rules per Site so the platform cannot overload a customer's ERPNext.
- [ ] 1.15.6 Define the kill-switch behaviour at each boundary, mapped to the five existing controls.
- [ ] 1.15.7 Define the audit requirement at each boundary and the event each one must emit.

#### 1.16 Backup and disaster recovery architecture

- [ ] 1.16.1 Define the backup unit per system: platform database, document store, ERPNext database, ERPNext files, ERPNext configuration.
- [ ] 1.16.2 Define the recovery point and recovery time objective per customer tier, with the founder's agreement.
- [ ] 1.16.3 Define where backups live, who can read them, and how they are encrypted.
- [ ] 1.16.4 Define the restore drill: frequency, the person who runs it, and the record it produces.
- [ ] 1.16.5 Define the single-customer recovery case (one Site restored without touching another) and the platform-wide case.
- [ ] 1.16.6 Define what is not recoverable and must therefore be prevented (a posting made twice, a deleted approval).

#### 1.17 Architecture Decision Records

- [ ] 1.17.1 Create one ADR per decision taken in workstream 1, in the existing `docs/architecture/` convention.
- [ ] 1.17.2 Record ADR-002 for the ERPNext hosting and isolation model.
- [ ] 1.17.3 Record an ADR for the agent scope model and instance binding.
- [ ] 1.17.4 Record an ADR for the secret store and credential reference model.
- [ ] 1.17.5 Record an ADR for document storage and evidence retention.
- [ ] 1.17.6 Record an ADR for the environment topology and deployment targets.
- [ ] 1.17.7 Record in ADR-001 the resolution of its open decisions, or leave each one explicitly open with an owner.

#### 1.18 Final target architecture and implementation specifications

- [ ] 1.18.1 Assemble the approved target architecture document from the outputs above, with one diagram per layer.
- [ ] 1.18.2 Cross-reference every workstream in this checklist to the architecture section that governs it.
- [ ] 1.18.3 List every decision this workstream could not take, with the owner and the deadline it blocks.
- [ ] 1.18.4 Obtain the founder's approval of the target architecture, recorded with a date and a commit.
- [ ] 1.18.5 Publish the implementation specifications for the next three workstreams only, so the programme does not over-specify work that will change.

### Dependencies

None. Every other workstream cites this one. Workstream 2 cannot classify agents until the scope model exists; workstream 5 cannot design an adapter until the Site model exists.

### Expected deliverables

1. `docs/architecture/target-architecture.md`, approved, with the diagrams from 1.11 and 1.12.
2. `docs/architecture/ADR-002` onwards for the decisions in 1.17.
3. A requirements traceability table from the blueprints to workstream numbers.
4. A contradiction register naming every existing document statement that FAD-01 to FAD-05 invalidates.
5. The Site, entity and engagement model specification.

### Acceptance criteria

- [ ] Every one of the 21 workstreams cites an architecture section that exists.
- [ ] A Site is defined precisely enough that workstream 6 can implement it without a design decision.
- [ ] A legal entity's mapping to an ERPNext company is defined, including the multi-entity case.
- [ ] The data ownership table has no blank row.
- [ ] Every blueprint requirement maps to a workstream, or is recorded as deliberately out of scope with the founder's reason.
- [ ] Every unresolved decision is in the decision register with an owner.
- [ ] The founder has approved the architecture, and the approval is recorded.

### Required testing

Architecture work is verified by review and by traceability, not by execution. The checks that count:

- [ ] Traceability check: a script or a reviewed table showing every blueprint section maps to a workstream.
- [ ] Contradiction check: `grep` for the claims the target invalidates (for example "one database" used as the target model) and record each hit's disposition.
- [ ] Consistency check: the Site model in the architecture matches the fields workstream 6 plans to create, field by field.

### Evidence of completion

The approved architecture commit, the ADR set, the traceability table, and the founder's approval message with its date. Without the approval, this workstream stays `Implemented, not verified`.

### Deferred decisions

- FD-09 (infrastructure isolation tier per customer) is decided at the strategy level here but priced in workstream 21.
- FD-14 (which ERPNext major version) is recorded, not assumed; the version choice is made with the founder once upstream support windows are read.

---

## 2. Separate Company Agents from Client Finance Agents

### Objective

Turn the workforce specification's two populations into an enforced mechanism: a classification on every role, a scope on every instance, and a permission model that cannot be widened by seniority, reporting line or convenience.

### Existing implementation status

`Not implemented as a mechanism`. The registry is real: `core.agent_roles` (81 rows seeded from `backend/app/shared/seed/data/roles.json`), `core.agent_versions` with an approval state, `core.agent_prompts`, `core.agent_tool_profiles`, `core.agent_instances` (with a nullable `client_id`), `core.agent_permissions`. `docs/agent-workforce-specification.md` defines the roles, their missions, tools, authority and prohibitions. What does not exist: any field, table or test that says whether a role is a Company Agent or a Client Finance Agent, any scope on an instance that the runtime respects, and any cross-scope security test.

### Detailed checklist

#### 2.1 Full workforce classification

- [ ] 2.1.1 List all 81 seeded roles by code, department and name in one table.
- [ ] 2.1.2 Compare that list against `docs/agent-workforce-specification.md` and record every missing, extra or mismatched role.
- [ ] 2.1.3 Classify each role as Company Scope, Client Scope or Independent Risk & Quality.
- [ ] 2.1.4 Mark the roles that are hybrid (a company role that reads client aggregates) and define exactly which aggregates.
- [ ] 2.1.5 Mark the roles that are per-engagement rather than per-client, and say why.
- [ ] 2.1.6 Record the classification as a reviewable data file, not as prose, so the registry can be seeded from it.
- [ ] 2.1.7 Obtain the founder's sign-off on the classification table.

#### 2.2 Company Agent scope

- [ ] 2.2.1 Define the tool set a Company Agent may call and prove none of it reaches client documents or ERPNext.
- [ ] 2.2.2 Define the data a Company Agent may read: company records, pipeline, contracts, workforce, costs, aggregates the founder approves.
- [ ] 2.2.3 Define what a Company Agent may write and which writes require an approval.
- [ ] 2.2.4 Define the reporting and escalation path for a Company Agent that needs client information, so it asks a Client Finance Agent or the founder instead of reading.
- [ ] 2.2.5 Define the cost attribution for Company Agent runs (company overhead, not client cost).

#### 2.3 Client Finance Agent scope

- [ ] 2.3.1 Define the minimum binding of a client-scoped instance: client id, legal entity set, engagement id, Site reference.
- [ ] 2.3.2 Define the tool set a Client Finance Agent may call, per unit (transaction processing, AP, AR, GL and closing, treasury, FP&A).
- [ ] 2.3.3 Define which client-scoped tools are read, preparation, controlled write and restricted, and map each to the existing gateway categories.
- [ ] 2.3.4 Define the rule that a client-scoped agent cannot read another client's document, task, journal or report, and the error it receives (404, not 403).
- [ ] 2.3.5 Define what a client-scoped agent may never do: approve its own work, post without approval, change supplier bank details, execute a payment.
- [ ] 2.3.6 Define the cost attribution for a client-scoped run (client cost centre, engagement, workflow).

#### 2.4 Risk & Quality independence

- [ ] 2.4.1 Define the RC-01 to RC-08 review responsibilities and the exact evidence each one needs.
- [ ] 2.4.2 Define the independence rule: a reviewer cannot review work it produced, and cannot report to the agent it reviews.
- [ ] 2.4.3 Define the reviewer's access: read-only on the evidence pack, no write access to the work under review.
- [ ] 2.4.4 Define the escalation path when a review fails and the producer disagrees.
- [ ] 2.4.5 Record how independence is tested, not just documented.

#### 2.5 Logical roles versus operational instances

- [ ] 2.5.1 Define the instance record: role, version, scope, client, engagement, credential reference, status.
- [ ] 2.5.2 Define the provisioning rule: when a client is onboarded, which instances are created, and by whom.
- [ ] 2.5.3 Define the retirement rule for an instance when an engagement ends.
- [ ] 2.5.4 Define the naming convention so an operator can tell two instances of one role apart at a glance.
- [ ] 2.5.5 Define what is copied from role to instance (prompt version, tool profile) and what is never copied (credentials, sessions).

#### 2.6 Shared versus client-specific agents

- [ ] 2.6.1 List the roles that may be shared across clients and state why sharing is safe (no client data in scope).
- [ ] 2.6.2 List the roles that must never be shared, with the reason.
- [ ] 2.6.3 Define the rule that a shared instance may not accumulate client context in memory or sessions.
- [ ] 2.6.4 Record the review trigger: a role moving from shared to per-client needs an approval, not a configuration change.

#### 2.7 Agent responsibilities and ownership

- [ ] 2.7.1 Reconcile each role's responsibilities with the workflow stage it owns in WF-00 to WF-09.
- [ ] 2.7.2 Record the single owning role for each workflow stage, so no stage has two owners.
- [ ] 2.7.3 Record the handoff contract between stages: what the producing agent must deliver for the next to start.
- [ ] 2.7.4 Record what an agent may decide alone, what needs a reviewer, and what needs a client approval.
- [ ] 2.7.5 Record the prohibited actions per role as machine-checkable entries in the tool profile, not only as prose.

#### 2.8 Company and client data contexts

- [ ] 2.8.1 Define the context object an agent receives, and separate company fields from client fields.
- [ ] 2.8.2 Define what happens when a company-scoped task tries to load a client context (refusal, not an empty context).
- [ ] 2.8.3 Define the aggregate-only view for company reporting and prove it cannot be expanded into row-level client data.
- [ ] 2.8.4 Define the rule that a prompt never carries another client's identifier.
- [ ] 2.8.5 Define the redaction rules for anything company-scoped that mentions a client.

#### 2.9 Memory and session boundaries

- [ ] 2.9.1 Define session ownership: one session belongs to one instance, one client, one engagement.
- [ ] 2.9.2 Define what memory persists between runs and what is discarded, per scope.
- [ ] 2.9.3 Define the refusal when a session is resumed by a different client or instance.
- [ ] 2.9.4 Define the retention period for client-scoped session content and the purge job that enforces it.
- [ ] 2.9.5 Define the rule that a company-scoped session may not quote client documents.
- [ ] 2.9.6 Test that a resumed session cannot cross scopes.

#### 2.10 Tool and permission separation

- [ ] 2.10.1 Express the scope model in the permission model: which permission codes are company-only, client-only, both.
- [ ] 2.10.2 Record the current 40 permission codes and classify each one.
- [ ] 2.10.3 Define the rule that an instance's tool set is the intersection of its role's profile and its scope, never the union.
- [ ] 2.10.4 Define the refusal a tool returns when called outside its scope, and the audit event it writes.
- [ ] 2.10.5 Define the review process for adding a tool to a scope, with the approver named.

#### 2.11 Cross-client restrictions

- [ ] 2.11.1 Define the cross-client test matrix: every client-scoped tool, called by client A against client B's object.
- [ ] 2.11.2 Define the expected result for each cell (404, empty list, refusal) and forbid a 200 with foreign data.
- [ ] 2.11.3 Define the aggregate leak test: a company role asking for a total that would reveal a single client's figure.
- [ ] 2.11.4 Define the search leak test: a query that would return another client's document by name.
- [ ] 2.11.5 Record who runs this matrix and how often.

#### 2.12 Supervisory access

- [ ] 2.12.1 Define whether any supervisory role (FO-01, RC-01, EX-01) may open a client's source document, and under what condition.
- [ ] 2.12.2 Define the audited grant if the founder permits it: who approves, for how long, for which client, for which document.
- [ ] 2.12.3 Define what the supervisory view shows when the grant is absent (metadata and status, not content).
- [ ] 2.12.4 Record the founder's decision on supervisory access in the decision register.

#### 2.13 Agent Registry and Workforce Specification updates

- [ ] 2.13.1 Add the scope classification to the registry model and its seed data.
- [ ] 2.13.2 Update `docs/agent-workforce-specification.md` with the scope of each role.
- [ ] 2.13.3 Update the workforce console so an operator can see a role's scope and an instance's client binding.
- [ ] 2.13.4 Record the migration that carries existing instances into the new model, including the instance created by the current runner.
- [ ] 2.13.5 Update `docs/data-dictionary.md` through its generator, never by hand.

#### 2.14 Cross-scope security tests

- [ ] 2.14.1 Write a test that a Company Agent cannot call a client-scoped tool.
- [ ] 2.14.2 Write a test that a client-scoped agent cannot read another client's document, task or journal.
- [ ] 2.14.3 Write a test that a reviewer cannot review its own work.
- [ ] 2.14.4 Write a test that a shared instance carries no client context between clients.
- [ ] 2.14.5 Write a test that an instance's tool set is the intersection, not the union, of role and scope.
- [ ] 2.14.6 Record every test's result, including the ones that fail, before this workstream is claimed complete.

### Dependencies

Workstream 1 (scope model, entity model). Blocks workstreams 3, 9, 18 and 20.

### Expected deliverables

1. The classification table as data, with founder sign-off.
2. A registry migration that adds scope and enforces it.
3. The permission and tool matrices per scope.
4. The cross-scope test suite.
5. Updated workforce specification and data dictionary.

### Acceptance criteria

- [ ] Every one of the 81 roles has a scope, and the count of classified roles equals the count of seeded roles.
- [ ] No client-scoped tool is callable from a Company Agent instance, proven by test.
- [ ] No client-scoped instance can be created without a client binding, proven by a constraint and a test.
- [ ] Independence of Risk & Quality is enforced by a check, not by a document.
- [ ] Supervisory access is either absent or audited, and the founder's decision is recorded.

### Required testing

- [ ] Unit tests for the scope resolution function, including the empty and conflicting cases.
- [ ] Integration tests for each cross-scope matrix cell in 2.11.
- [ ] A migration test that existing instances gain a scope or fail loudly.
- [ ] A negative test that an instance without a client cannot serve a client task.

### Evidence of completion

The classification file and its sign-off, the migration, the test results with names, and the updated specification. A classification table without enforcement is `Scaffold`, not complete.

### Deferred decisions

- Whether a legal-entity-scoped instance is needed before a real multi-entity client exists (FD-15).
- Whether supervisory read access exists at all (FD-16).

---

## 3. Fix Agent Instance Isolation and Runtime

### Objective

Make an agent run bind to the correct instance for its role, client and engagement, make duplicates impossible, and prove by test that no run is attributed to another client's instance.

### Existing implementation status

`Implemented with a known defect`, documented in section 4.4. The runner exists and executes: load configuration, build context, call the model, route tools through the gateway, validate output, record usage and cost, write a trace. `AgentInstance.client_id` exists and is unused. Selection is by role only, newest first, with no constraint and no lock.

### Detailed checklist

#### 3.1 Review of the existing runner

- [ ] 3.1.1 Read `backend/app/agent_runtime/runner.py` in full and record each step it performs, with the line numbers.
- [ ] 3.1.2 Record the exact current selection behaviour of `_instance_for` in the workstream's evidence, quoting the query.
- [ ] 3.1.3 Record the other paths that create an `AgentInstance` (seed, API, console) and whether each sets a client.
- [ ] 3.1.4 Record which downstream records consume `agent_instance_id` (runs, cost records, sessions) and what breaks when it is wrong.
- [ ] 3.1.5 Record the failure modes: wrong attribution, missing instance, duplicate instance under concurrency, instance for a retired role.

#### 3.2 Agent Role and Agent Version identification

- [ ] 3.2.1 Define how a task names its role, and confirm the runner refuses a task whose role is not active.
- [ ] 3.2.2 Define how a version is pinned: latest approved, or explicitly named, never a draft.
- [ ] 3.2.3 Record the refusal when no approved version exists.
- [ ] 3.2.4 Record the refusal when the named version belongs to another role.
- [ ] 3.2.5 Define the migration path when a new version is approved mid-engagement.

#### 3.3 Client ID and engagement binding

- [ ] 3.3.1 Define the binding rule: instance = (role, scope, client, engagement where engagement-scoped).
- [ ] 3.3.2 Confirm the task carries the client and engagement the instance must match.
- [ ] 3.3.3 Define the refusal when a task's client does not match the instance's client.
- [ ] 3.3.4 Define the refusal when a company-scoped role is asked to run against a client task.
- [ ] 3.3.5 Define what happens when a client has no instance yet for a required role.

#### 3.4 Correct Agent Instance resolution

- [ ] 3.4.1 Replace role-only selection with resolution by (role, client, engagement) in one place, with a single function used by every caller.
- [ ] 3.4.2 Remove the ordering fallback that silently returns another client's instance.
- [ ] 3.4.3 Make the resolution return an explicit error when the client binding is ambiguous.
- [ ] 3.4.4 Add a test that two clients running the same role receive two different instances.
- [ ] 3.4.5 Add a test that client B never receives the instance created for client A.
- [ ] 3.4.6 Record the pre-existing instance created by the old code path and give it a client binding or retire it.

#### 3.5 Automatic instance provisioning

- [ ] 3.5.1 Define when an instance is created automatically (first run for a role and client) and when it must be created by an approval.
- [ ] 3.5.2 Create the instance inside the same transaction as the run, so a failed run leaves no orphan.
- [ ] 3.5.3 Bind the new instance to the role's current approved version.
- [ ] 3.5.4 Emit an audit event for automatic provisioning.
- [ ] 3.5.5 Define the difference between an auto-provisioned instance and a founder-activated one, and whether auto-provisioning is allowed in production at all.

#### 3.6 Concurrent instance creation protection

- [ ] 3.6.1 Add a uniqueness constraint that makes two instances for the same (role, client, engagement) impossible.
- [ ] 3.6.2 Handle the unique-violation race in the resolution path by re-reading, not by failing the run.
- [ ] 3.6.3 Write a concurrency test that starts N runs for one client simultaneously and asserts exactly one instance.
- [ ] 3.6.4 Write a concurrency test across two clients that asserts two instances and no cross-binding.
- [ ] 3.6.5 Record the constraint's migration and its effect on existing rows.

#### 3.7 Task, run, session and tool context consistency

- [ ] 3.7.1 Assert at run start that task client, instance client, session client and tool context client are the same value.
- [ ] 3.7.2 Make a mismatch a hard failure with a specific error code, not a warning.
- [ ] 3.7.3 Record the check in the run's input summary so the evidence exists after the fact.
- [ ] 3.7.4 Test the mismatch case for each of the four fields.

#### 3.8 Memory and session isolation

- [ ] 3.8.1 Confirm the session resume path refuses a session from another client or role (it does today; record the test).
- [ ] 3.8.2 Confirm a run with no session does not inherit the previous run's context.
- [ ] 3.8.3 Confirm the context builder cannot read another client's task, document or journal.
- [ ] 3.8.4 Add a test for a resumed session whose client changed.
- [ ] 3.8.5 Record the retention interaction: a purged session must not leave retrievable content.

#### 3.9 Agent execution tracing

- [ ] 3.9.1 Record per run: instance, role, version, client, engagement, model, tool calls, cost, outcome.
- [ ] 3.9.2 Record per tool call: name, category, approval reference where one was used, result status.
- [ ] 3.9.3 Make the trace readable through an API or console view (workstream 19 owns the read surface).
- [ ] 3.9.4 Define the retention of traces and their redaction.
- [ ] 3.9.5 Test that a trace never contains a credential or a full document body.

#### 3.10 Cross-tenant access rejection

- [ ] 3.10.1 Write the test that a run for client A cannot resolve client B's instance, session or task.
- [ ] 3.10.2 Write the test that a tool call from client A's run cannot read client B's document.
- [ ] 3.10.3 Write the test that a run whose task client was tampered with fails before any model call.
- [ ] 3.10.4 Record every rejection with its error code and audit event.
- [ ] 3.10.5 Add these tests to the isolation suite that Gate A reads.

#### 3.11 Regression and concurrency tests

- [ ] 3.11.1 Add a regression test that fails if selection ever returns to role-only matching.
- [ ] 3.11.2 Add a test that a retired role cannot start a run.
- [ ] 3.11.3 Add a test that a suspended instance cannot start a run.
- [ ] 3.11.4 Add a load-shaped test: many runs across several clients, asserting correct attribution for all.
- [ ] 3.11.5 Record the suite result and the commit it ran at.

### Dependencies

Workstream 1 (entity and scope model), workstream 2 (scope on the instance). Blocks 9, 19, 21.

### Expected deliverables

1. A corrected resolution function with one implementation and one caller path.
2. A uniqueness migration.
3. Provisioning inside the run transaction, with an audit event.
4. A regression and concurrency test set, named in the PR.
5. A recorded remediation of any instance created by the old code path.

### Acceptance criteria

- [ ] No code path selects an instance by role alone.
- [ ] The database refuses two instances for the same role and client.
- [ ] A run whose task, instance, session and tool context disagree fails before the model is called.
- [ ] Two clients running the same role are attributed to two instances, proven by test.
- [ ] The regression test fails if the defect is reintroduced.
- [ ] The old auto-created instance is bound or retired, and the action is recorded.

### Required testing

- [ ] Unit tests for the resolution function, including the no-instance and duplicate cases.
- [ ] Concurrency test at the database level with real transactions.
- [ ] Cross-tenant rejection tests.
- [ ] A run of the full backend suite, with the count recorded.

### Evidence of completion

The PR with the migration, the test names and their results, and a short before/after statement of the selection query. A green suite alone is not evidence; the specific tests must be named.

### Deferred decisions

- Whether instance activation requires an approval for every client, or only for roles that touch money (this intersects workstream 18).

---

## 4. Build Secret Management

### Objective

Hold every credential the platform uses, especially one per customer ERPNext Site, somewhere that is not an environment file and not a database column, referenced by name, rotatable, revocable and never printed.

### Existing implementation status

`Missing`. Configuration is environment variables read through `backend/app/core/config.py`; `Settings.assert_runtime_safe` refuses to start outside development with local auth, a short JWT secret, or missing OIDC settings, which is a guard on configuration quality, not a secret store. `docs/operations/runbook.md` records secrets management as unproven. CI scans the working tree for credential-shaped strings (`.github/workflows/ci.yml`, `secrets` job), which detects an accident, not a design.

### Detailed checklist

#### 4.1 Secret Store interface

- [ ] 4.1.1 Define the interface: `put`, `get`, `rotate`, `revoke`, `describe` (metadata only), with no method that returns a list of values.
- [ ] 4.1.2 Define the naming scheme for a secret reference (environment, purpose, client, provider).
- [ ] 4.1.3 Define the rule that application code receives a reference, never a value, and resolves it at the point of use.
- [ ] 4.1.4 Define the failure mode when a reference cannot be resolved (refuse the operation, never fall back to an environment variable).
- [ ] 4.1.5 Define the audit event for every secret access, without the value.
- [ ] 4.1.6 Record the interface in an ADR before any implementation.

#### 4.2 Local development provider

- [ ] 4.2.1 Implement a development provider that reads from a local file outside the repository, and make the path explicit in configuration.
- [ ] 4.2.2 Make the development provider refuse to load outside development.
- [ ] 4.2.3 Make the application refuse to start in staging or production when only the development provider is configured.
- [ ] 4.2.4 Add the local file path to `.gitignore` and to the CI credential scan's exclusions only if it cannot contain a real credential.
- [ ] 4.2.5 Document the development setup in the runbook without a real value in it.

#### 4.3 Production secret manager selection

- [ ] 4.3.1 List the candidate providers the deployment target supports, with their pricing and their failure modes.
- [ ] 4.3.2 Record the founder's choice as a decision (FD-02).
- [ ] 4.3.3 Implement the chosen provider behind the interface.
- [ ] 4.3.4 Prove the production provider in staging with a real (non-customer) credential.
- [ ] 4.3.5 Record the break-glass procedure when the secret manager is unavailable.

#### 4.4 Per-customer ERPNext credentials

- [ ] 4.4.1 Define the credential a Site needs: API key and secret, or a token, with its role and permissions.
- [ ] 4.4.2 Create the credential during provisioning, not by hand (workstream 6).
- [ ] 4.4.3 Store only a reference on the client's Site record, never the value.
- [ ] 4.4.4 Define the least-privilege ERPNext role for the API user and prove it cannot administer the Site.
- [ ] 4.4.5 Define the rotation procedure and the test that proves a rotation does not interrupt a posting.
- [ ] 4.4.6 Define the revocation procedure for offboarding and prove access stops immediately.

#### 4.5 Credential references

- [ ] 4.5.1 Add the reference fields to the Site and integration records.
- [ ] 4.5.2 Make the reference resolvable only inside the adapter's process, not in an API response.
- [ ] 4.5.3 Add a test that no API response contains a credential field.
- [ ] 4.5.4 Add a test that an unresolvable reference produces a specific, non-retryable error.

#### 4.6 Access control

- [ ] 4.6.1 Define who may create, read metadata of, rotate and revoke a secret, and by which permission.
- [ ] 4.6.2 Restrict secret access to the adapter's service identity, not to every worker.
- [ ] 4.6.3 Record every access with the actor, the reference and the outcome.
- [ ] 4.6.4 Test that a user without the permission receives a refusal, not an empty result.

#### 4.7 Credential rotation

- [ ] 4.7.1 Define the rotation interval per credential class.
- [ ] 4.7.2 Implement rotation that keeps the old credential valid until the new one is verified.
- [ ] 4.7.3 Test rotation against a stub Site: old works, new works, old stops working after the cutover.
- [ ] 4.7.4 Record the rotation in the audit trail and in the Site's health record.

#### 4.8 Revocation and deletion

- [ ] 4.8.1 Define revocation as immediate and separate from deletion.
- [ ] 4.8.2 Implement revocation that a running job cannot outlive.
- [ ] 4.8.3 Define deletion, its preconditions (no live Site, no open engagement) and its audit record.
- [ ] 4.8.4 Test that a revoked credential cannot make a call, even with a cached token.

#### 4.9 Secret redaction

- [ ] 4.9.1 Define the redaction rules for logs, traces, error messages, model prompts and API responses.
- [ ] 4.9.2 Implement a redaction filter at the logging boundary, not at each call site.
- [ ] 4.9.3 Add a test that a deliberately leaked value in an exception message is redacted.
- [ ] 4.9.4 Add a test that an agent prompt never contains a credential (the gateway must not pass one).

#### 4.10 Secret leakage tests

- [ ] 4.10.1 Write a test that scans every API response shape for credential-shaped fields.
- [ ] 4.10.2 Write a test that the audit trail contains no secret value.
- [ ] 4.10.3 Write a test that a failed adapter call's error message contains no credential.
- [ ] 4.10.4 Keep the CI working-tree scan and add a history scan decision to the decision register.
- [ ] 4.10.5 Record the result of each test in the workstream evidence.

#### 4.11 Production startup security checks

- [ ] 4.11.1 Extend `assert_runtime_safe` to refuse production without a production secret provider.
- [ ] 4.11.2 Refuse production with the development provider configured, even if the production one is also present.
- [ ] 4.11.3 Refuse production when a customer Site has no credential reference.
- [ ] 4.11.4 Test each refusal by starting the app in each configuration.
- [ ] 4.11.5 Record the refusals in the runbook.

### Dependencies

Workstream 1. Blocks 5, 6, 7, 21.

### Expected deliverables

1. The secret store interface and its ADR.
2. A development provider and a production provider.
3. The Site credential reference model and its migration.
4. Redaction at the logging boundary.
5. The leakage test set.

### Acceptance criteria

- [ ] No credential value appears in the repository, the database, an API response, a log line, a trace or a prompt.
- [ ] Production cannot start without a production provider.
- [ ] A customer's ERPNext credential exists only as a reference in the platform.
- [ ] Rotation and revocation are proven against a stub Site.
- [ ] Every access is audited without its value.

### Required testing

- [ ] Startup tests for each environment and provider combination.
- [ ] Leakage tests from 4.10.
- [ ] Rotation and revocation tests.
- [ ] A manual redaction review of one real log sample with a deliberately seeded fake secret.

### Evidence of completion

The ADR, the two provider implementations, the migration, the test names and results, and the startup refusal messages captured from an actual start attempt.

### Deferred decisions

- The production provider itself (FD-02) is the founder's choice; the interface does not depend on it.
- Whether secret access needs a second approver in production (FD-17).

---

## 5. Build the ERPNext Integration Adapter

### Objective

Turn "ERPNext is the system of record" into a working adapter: authenticate to a customer's self-hosted Site, read its accounting structure, create drafts, post only what is approved, and confirm the posting from the Site itself.

### Existing implementation status

`Missing` for ERPNext, `Partially implemented` for the framework. `backend/app/integrations/accounting/base.py` defines the normalised operations and result shape; `registry.py` holds an empty `_ADAPTERS = {}` and refuses an unregistered provider with 503; `integrations/transport.py` defines a transport seam with no implementation; `odoo.py` is a 507-line Odoo adapter tested against a recording stub, unregistered and never connected. `POST /integrations/accounting/{provider}/verify` answers 503 for every provider today. Nothing in the repository mentions ERPNext outside the gap analysis prose.

### Detailed checklist

#### 5.1 Existing accounting adapter assessment

- [ ] 5.1.1 Record the operations in `base.py` and the capability mechanism, and list what an ERPNext adapter must implement to satisfy them.
- [ ] 5.1.2 Record which Odoo adapter behaviours are provider-specific and which are generalisable.
- [ ] 5.1.3 Decide whether the Odoo adapter stays, is retired, or is kept as a second provider, and record the reason (FAD-08 says it is not extended into a product).
- [ ] 5.1.4 Record the stub-transport test approach so the ERPNext adapter is held to the same standard plus a real integration test.
- [ ] 5.1.5 Record what the framework cannot express today (pagination, long-running jobs, webhooks) and add it deliberately.

#### 5.2 ERPNext and Frappe API research

- [ ] 5.2.1 Read the upstream documentation for the chosen version's REST API, authentication and rate limits, and record the date read.
- [ ] 5.2.2 Record the exact endpoints for the doctypes the adapter needs, with their required fields.
- [ ] 5.2.3 Record how submit, cancel and amend work for each document type, and which of them is irreversible.
- [ ] 5.2.4 Record the error shapes the API returns, so the adapter can classify failures instead of guessing.
- [ ] 5.2.5 Record idempotency options available on the Site side, if any.
- [ ] 5.2.6 Record the version-specific differences that would break the adapter on an upgrade.

#### 5.3 Authentication

- [ ] 5.3.1 Implement token or key authentication using the credential reference from workstream 4.
- [ ] 5.3.2 Prove the adapter refuses to operate without a resolvable credential.
- [ ] 5.3.3 Implement the least-privilege API user's permission set and record it.
- [ ] 5.3.4 Handle session expiry and re-authentication without losing an in-flight posting.
- [ ] 5.3.5 Record every authentication failure with the Site and the reason, never the credential.

#### 5.4 ERPNext adapter implementation

- [ ] 5.4.1 Implement the adapter class against the existing protocol, with a capability set that matches what it truly supports.
- [ ] 5.4.2 Implement the normalised result shape, including the external identifier of every object created.
- [ ] 5.4.3 Implement provider-specific mapping in the adapter only, so the protocol stays provider-neutral.
- [ ] 5.4.4 Implement refusal for any operation the adapter declares it does not support, rather than a silent no-op.
- [ ] 5.4.5 Add unit tests for each operation against a recording stub.
- [ ] 5.4.6 Record the adapter's line count and structure against the rule that no module grows past the point where it can be reviewed.

#### 5.5 Transport implementation

- [ ] 5.5.1 Implement a real HTTP transport behind the existing seam, with timeouts, retries and a circuit breaker.
- [ ] 5.5.2 Classify transport failures into retryable and non-retryable, and record the classification.
- [ ] 5.5.3 Prove the adapter cannot reach a Site through any other path.
- [ ] 5.5.4 Add a test that a timeout during a posting does not produce a duplicate on retry.
- [ ] 5.5.5 Record the transport's logging, including the redaction rule.

#### 5.6 Provider registry

- [ ] 5.6.1 Register ERPNext as a provider in a controlled way, per deployment, not globally by import side effect.
- [ ] 5.6.2 Make the registry refuse a provider whose capability set names an operation the specification does not define (the existing guard).
- [ ] 5.6.3 Record which provider a client's Site uses and refuse a mismatch at connect time.
- [ ] 5.6.4 Add a test that an unregistered provider still answers 503 with a clear message.
- [ ] 5.6.5 Record the retirement path for a provider that is no longer supported.

#### 5.7 Connection verification

- [ ] 5.7.1 Implement `verify` against a real Site: authenticate, read the company, read the version, return a structured result.
- [ ] 5.7.2 Record the verification result on the Site's health record with a timestamp.
- [ ] 5.7.3 Make a failed verification block posting for that Site, and say so in the API response.
- [ ] 5.7.4 Add a test for each failure: wrong credential, unreachable host, unsupported version, wrong company.
- [ ] 5.7.5 Expose verification in the console with the same fields the API returns.

#### 5.8 Company profile retrieval

- [ ] 5.8.1 Retrieve the company record, its currency, its country and its fiscal year.
- [ ] 5.8.2 Compare the retrieved values with the platform's legal entity record and raise an exception on mismatch.
- [ ] 5.8.3 Record the retrieval in the evidence trail for onboarding.
- [ ] 5.8.4 Test with a deliberately mismatched entity.

#### 5.9 Chart of accounts retrieval

- [ ] 5.9.1 Retrieve the full chart of accounts with codes, names, types and parents.
- [ ] 5.9.2 Store it as a cached reference with a retrieval timestamp and a version, never as a ledger.
- [ ] 5.9.3 Detect a change in the chart and raise it for review rather than silently re-mapping.
- [ ] 5.9.4 Test with a chart that contains duplicate names and nested groups.

#### 5.10 Suppliers and customers

- [ ] 5.10.1 Retrieve suppliers and customers with their identifiers and tax references.
- [ ] 5.10.2 Match them against the platform's master data and record unmatched items.
- [ ] 5.10.3 Refuse to create a new master record from an agent without an approved request.
- [ ] 5.10.4 Test the duplicate-name case and the renamed-supplier case.

#### 5.11 Currencies and financial periods

- [ ] 5.11.1 Retrieve currencies and exchange rates as the Site records them.
- [ ] 5.11.2 Retrieve accounting periods and their status (open, closed).
- [ ] 5.11.3 Refuse a posting into a closed period before sending it, and explain why.
- [ ] 5.11.4 Test the closed-period refusal and the missing-rate case.

#### 5.12 Cost centres and projects

- [ ] 5.12.1 Retrieve cost centres and projects with their identifiers.
- [ ] 5.12.2 Map them to the platform's dimensions and record unmapped ones as exceptions.
- [ ] 5.12.3 Test a posting that names an unknown cost centre.

#### 5.13 Accounting transactions

- [ ] 5.13.1 Define the transaction envelope the adapter accepts, independent of doctype.
- [ ] 5.13.2 Implement creation of each supported transaction type as a draft, never as a submitted document.
- [ ] 5.13.3 Record the external identifier returned for every created object.
- [ ] 5.13.4 Refuse a transaction that fails the adapter's own validation before it reaches the Site.
- [ ] 5.13.5 Test each transaction type against a real Site, not only a stub.

#### 5.14 Draft journal entries

- [ ] 5.14.1 Map the platform's journal draft (reference, date, currency, lines, dimensions) onto the ERPNext journal entry.
- [ ] 5.14.2 Enforce balance in the adapter as well as in the platform, and record both checks.
- [ ] 5.14.3 Attach the source document reference so the Site record points back to the evidence.
- [ ] 5.14.4 Test a multi-line journal, a multi-currency journal and a journal with a cost centre.
- [ ] 5.14.5 Test the refusal for an unbalanced journal and for an account that does not exist.

#### 5.15 Purchase invoices

- [ ] 5.15.1 Implement purchase invoice draft creation with supplier, date, lines, tax and dimensions.
- [ ] 5.15.2 Map the platform's AP invoice object onto the Site's document, field by field.
- [ ] 5.15.3 Record the external reference and the matching state.
- [ ] 5.15.4 Test a tax-inclusive invoice and a tax-exclusive invoice.

#### 5.16 Sales invoices

- [ ] 5.16.1 Implement sales invoice draft creation with customer, date, lines, tax and revenue accounts.
- [ ] 5.16.2 Record the external reference and the receivable it creates.
- [ ] 5.16.3 Test a credit note and a partially paid invoice.

#### 5.17 Payment entries

- [ ] 5.17.1 Implement payment entry draft creation (receipt and payment) with allocation references.
- [ ] 5.17.2 Forbid the adapter from executing a bank transfer; a payment entry records a movement, it does not move money.
- [ ] 5.17.3 Record the allocation state and the unallocated remainder.
- [ ] 5.17.4 Test a partial payment and an over-payment refusal.

#### 5.18 Posting and status retrieval

- [ ] 5.18.1 Implement submit (post) as a separate, approval-gated operation, never as a flag on create.
- [ ] 5.18.2 Implement status retrieval for every object the adapter creates.
- [ ] 5.18.3 Record the confirmation (document name, posting date, submitted by) as evidence.
- [ ] 5.18.4 Refuse to report "posted" without a confirmation retrieved from the Site.
- [ ] 5.18.5 Test the case where submit succeeds but the response is lost, and prove the status retrieval resolves it.

#### 5.19 External reference mapping

- [ ] 5.19.1 Define the mapping table: platform object, external doctype, external name, created at, last seen status.
- [ ] 5.19.2 Make the mapping the only way the platform refers to an external object.
- [ ] 5.19.3 Detect an external object deleted or cancelled on the Site and raise an exception.
- [ ] 5.19.4 Test the reconciliation of the mapping against a Site's actual documents.

#### 5.20 Idempotency

- [ ] 5.20.1 Define the idempotency key for every create and submit operation.
- [ ] 5.20.2 Store the key with the external reference so a retry can find the original.
- [ ] 5.20.3 Prove that a repeated request does not create a second document on the Site.
- [ ] 5.20.4 Prove that a retry after a timeout resolves to the existing document rather than a new one.
- [ ] 5.20.5 Record the test that the key survives a process restart.

#### 5.21 Retry and error handling

- [ ] 5.21.1 Classify every error the adapter can receive: validation, permission, period closed, duplicate, transport, server.
- [ ] 5.21.2 Define the retry policy per class, and forbid retrying a validation failure.
- [ ] 5.21.3 Surface a failure to the workflow with enough detail for the agent to act, and never as a success.
- [ ] 5.21.4 Test each class with a simulated Site response.
- [ ] 5.21.5 Record what happens to a partially created transaction (header created, line rejected).

#### 5.22 Connection health

- [ ] 5.22.1 Implement a health check per Site: reachability, authentication, version, last successful call.
- [ ] 5.22.2 Record the health state and expose it to the console and the portal service status.
- [ ] 5.22.3 Fail closed: a Site in an unhealthy state refuses new postings.
- [ ] 5.22.4 Test the transitions healthy to unhealthy and back, including the alert.

#### 5.23 Real local ERPNext integration tests

- [ ] 5.23.1 Stand up a local ERPNext Site for testing, at the chosen version, from a scripted installation.
- [ ] 5.23.2 Write an integration test suite that runs against that Site and creates, reads, submits and cancels real documents.
- [ ] 5.23.3 Record the suite's runtime, its data cleanup, and that it is safe to run repeatedly.
- [ ] 5.23.4 Record that stub tests and integration tests are labelled differently in the suite and in CI.
- [ ] 5.23.5 Run the suite and record the result with the Site's version and the date.

### Dependencies

Workstream 1 (Site model), workstream 4 (credentials). Blocks 6, 7, 9, and everything in Phase 2.

### Expected deliverables

1. An ERPNext adapter implementing the existing protocol, registered per deployment.
2. A real transport with retry classification and idempotency.
3. A mapping table for external references.
4. A local ERPNext Site and an integration test suite against it.
5. A recorded decision on the Odoo adapter's future.

### Acceptance criteria

- [ ] A journal draft created in the platform exists as a draft on a real Site, with the platform's reference on it.
- [ ] An approved posting is submitted and confirmed from the Site, and the confirmation is stored as evidence.
- [ ] A repeated request does not create a second document.
- [ ] Every unsupported operation is refused with a specific error, and none is reported as success.
- [ ] The adapter's capability set matches what the integration tests actually exercise.

### Required testing

- [ ] Unit tests per operation against a recording stub.
- [ ] Integration tests against a real local Site for create, read, submit, cancel and status.
- [ ] Idempotency tests, including the lost-response case.
- [ ] Error-classification tests for every class in 5.21.
- [ ] A closed-period and a permission-failure test.

### Evidence of completion

The integration test run with the Site version, the document names created on the Site, the confirmation records, and the idempotency proof. A stub-only green suite is `Partially implemented` at best.

### Deferred decisions

- Which ERPNext doctypes are in scope for the first customer (FD-18), because it narrows 5.13 to 5.17.
- Whether the adapter ever creates master data (suppliers, items) or only transactions.

---

## 6. Build the ERPNext Provisioning System

### Objective

Create, configure, secure, monitor, back up, upgrade and retire an independent ERPNext Site per customer, repeatably, without hand work that only one person knows.

### Existing implementation status

`Missing`. There is no provisioning code anywhere in `backend/`; no Site record; `core.client_accounting_configurations` holds a free-text `accounting_system` and an `external_entity_reference` and nothing consumes it. `infrastructure/` contains README placeholders and a local development boot script, not a Site lifecycle.

### Detailed checklist

#### 6.1 Self-hosting infrastructure

- [ ] 6.1.1 Choose the host model for the first customer and record it (single host with per-customer containers, or one host per customer).
- [ ] 6.1.2 Provision the base host: OS baseline, patching, firewall, SSH policy, monitoring agent.
- [ ] 6.1.3 Record the escalation path and the threshold that triggers it, per FAD-01 and FD-09.
- [ ] 6.1.4 Record the cost per customer at each tier, so pricing in workstream 21 has a real input.
- [ ] 6.1.5 Record the failure domains: what a single host failure takes down.

#### 6.2 Bench versus container strategy

- [ ] 6.2.1 Compare Bench (one bench, several sites) with container-per-site on isolation, upgrade, backup, resource limits and operational effort.
- [ ] 6.2.2 Record the chosen default and the criteria that would change it.
- [ ] 6.2.3 Record how the choice affects the ability to move one customer to its own host later.
- [ ] 6.2.4 Record the tested upgrade path for the chosen model.

#### 6.3 ERPNext installation templates

- [ ] 6.3.1 Write an installation template (script or IaC) that installs the chosen ERPNext and Frappe version reproducibly.
- [ ] 6.3.2 Pin every version in the template, including the database and Python.
- [ ] 6.3.3 Make the template idempotent: running it twice produces one installation.
- [ ] 6.3.4 Record the template's runtime and its preconditions.
- [ ] 6.3.5 Test the template on a clean host and record the result.

#### 6.4 Version management

- [ ] 6.4.1 Record the version each Site runs and where it is stored.
- [ ] 6.4.2 Define the upgrade window policy and who authorises an upgrade.
- [ ] 6.4.3 Record how a Site is upgraded without downtime for the platform (the Site may be briefly unavailable; the platform must degrade gracefully).
- [ ] 6.4.4 Record the rollback procedure and prove it once.
- [ ] 6.4.5 Record the compatibility check the adapter performs after an upgrade.

#### 6.5 Site creation

- [ ] 6.5.1 Implement site creation: name, database, admin user, initial company, currency, country.
- [ ] 6.5.2 Make creation transactional in the platform: a Site record exists only if the Site exists.
- [ ] 6.5.3 Record the Site's identifiers (site name, host, database name) on the platform record.
- [ ] 6.5.4 Test a failed creation and prove it leaves no half-registered Site.
- [ ] 6.5.5 Record the creation time and its audit event.

#### 6.6 Independent database creation

- [ ] 6.6.1 Create one database per Site, with its own owner role.
- [ ] 6.6.2 Prove one Site's database credentials cannot read another's.
- [ ] 6.6.3 Record the backup identity for the database, separate from the application identity.
- [ ] 6.6.4 Test the isolation with a direct connection attempt.

#### 6.7 ERPNext installation and initial configuration

- [ ] 6.7.1 Install the ERPNext application on the new Site.
- [ ] 6.7.2 Set the company, chart of accounts template, currency, fiscal year and tax template from the client's onboarding data.
- [ ] 6.7.3 Configure the accounting settings the adapter depends on (multi-currency, dimensions, cost centres).
- [ ] 6.7.4 Record every configuration value applied, as evidence for the onboarding file.
- [ ] 6.7.5 Test a re-run of the configuration step and prove it does not duplicate settings.

#### 6.8 API user creation and credentials provisioning

- [ ] 6.8.1 Create a dedicated API user per Site with the least-privilege role from 4.4.4.
- [ ] 6.8.2 Generate the credential and store it through the secret store, never in the repository or a log.
- [ ] 6.8.3 Record the reference on the Site record.
- [ ] 6.8.4 Test that the API user cannot administer the Site and cannot read another Site.
- [ ] 6.8.5 Test that deleting the API user stops the adapter and raises a health failure.

#### 6.9 Site registration and client mapping

- [ ] 6.9.1 Create the Site record on the platform with its client and legal entities.
- [ ] 6.9.2 Enforce one Site per client, and one client per Site.
- [ ] 6.9.3 Map each legal entity to an ERPNext company and record the mapping.
- [ ] 6.9.4 Refuse registration when a Site is already bound to another client.
- [ ] 6.9.5 Test the duplicate-registration refusal.

#### 6.10 HTTPS and network security

- [ ] 6.10.1 Issue and renew a TLS certificate per Site host, automatically.
- [ ] 6.10.2 Restrict inbound access to the platform's egress addresses and the founder's admin path.
- [ ] 6.10.3 Disable every ERPNext service the adapter does not need.
- [ ] 6.10.4 Record the firewall rules and the review that proves they match the design in 1.15.
- [ ] 6.10.5 Test that an unauthorised source cannot reach the Site.

#### 6.11 Resource monitoring

- [ ] 6.11.1 Collect per-Site CPU, memory, disk, database size and request latency.
- [ ] 6.11.2 Define the thresholds that raise an alert and who receives it.
- [ ] 6.11.3 Record the capacity headroom rule and the action when it is crossed.
- [ ] 6.11.4 Test the alert path with a forced threshold breach.

#### 6.12 Backup scheduling

- [ ] 6.12.1 Schedule a database and files backup per Site, at a stated frequency and time.
- [ ] 6.12.2 Encrypt backups and store them off the Site host.
- [ ] 6.12.3 Record backup success and failure as a monitored signal.
- [ ] 6.12.4 Prove that a backup of one Site contains no other Site's data.
- [ ] 6.12.5 Record the retention period per backup class.

#### 6.13 Restoration

- [ ] 6.13.1 Document and script a full restore of one Site onto a clean host.
- [ ] 6.13.2 Run the restore drill and record the time taken and the verification performed.
- [ ] 6.13.3 Verify the restored Site against the platform's external reference mapping.
- [ ] 6.13.4 Record what the restore cannot recover and how that is prevented.
- [ ] 6.13.5 Repeat the drill on a schedule and record each run.

#### 6.14 Upgrade and rollback

- [ ] 6.14.1 Run one real upgrade on a non-customer Site and record every step.
- [ ] 6.14.2 Run one real rollback and record the data risk taken.
- [ ] 6.14.3 Record the adapter compatibility check that runs after an upgrade.
- [ ] 6.14.4 Record the customer notification rule for a planned upgrade.

#### 6.15 Provisioning idempotency

- [ ] 6.15.1 Give every provisioning step a stable identity so a retry resumes rather than duplicates.
- [ ] 6.15.2 Record the provisioning state machine (requested, installing, configured, verified, active, failed).
- [ ] 6.15.3 Test an interrupted provisioning run and prove it resumes.
- [ ] 6.15.4 Test a double-submitted provisioning request and prove one Site is created.

#### 6.16 Activation and suspension

- [ ] 6.16.1 Define activation: the Site is verified, the client is onboarded, the API user works, the health check is green.
- [ ] 6.16.2 Define suspension: what stops (posting, agent runs, portal access), what continues (backups, reads for the founder).
- [ ] 6.16.3 Implement suspension without deleting anything.
- [ ] 6.16.4 Test suspension and reactivation, including an in-flight posting.

#### 6.17 Offboarding

- [ ] 6.17.1 Define offboarding: final reports, evidence export, credential revocation, Site suspension, data retention, deletion date.
- [ ] 6.17.2 Implement the evidence export for the client before any deletion.
- [ ] 6.17.3 Implement credential revocation and prove access stops immediately.
- [ ] 6.17.4 Record the retention period and the deletion approval.
- [ ] 6.17.5 Test the full offboarding path on a non-customer Site.

#### 6.18 Full lifecycle tests

- [ ] 6.18.1 Write an end-to-end test: request, provision, configure, verify, post one journal, suspend, restore, offboard.
- [ ] 6.18.2 Run it twice in a row and prove the second run is clean.
- [ ] 6.18.3 Record the elapsed time for each stage, because it becomes the onboarding SLA.
- [ ] 6.18.4 Record every manual step that remains, and decide whether each one is acceptable.

### Dependencies

Workstream 4 (credentials), workstream 5 (adapter and verification). Blocks 7, 21.

### Expected deliverables

1. Installation template and provisioning state machine.
2. Site record, client mapping and legal entity mapping.
3. Backup, restore, upgrade and rollback procedures, each drilled once.
4. Activation, suspension and offboarding paths.
5. A lifecycle test that runs end to end.

### Acceptance criteria

- [ ] A new customer's Site can be created from a script, configured, verified and activated without manual database work.
- [ ] One customer's Site and database cannot be read by another customer's process or credential.
- [ ] A backup of one Site is provably free of any other Site's data.
- [ ] A restore has been performed and verified, with the elapsed time recorded.
- [ ] Offboarding revokes access immediately and retains evidence for the agreed period.
- [ ] Re-running provisioning creates nothing twice.

### Required testing

- [ ] The lifecycle test from 6.18, run twice.
- [ ] Isolation tests from 6.6 and 6.12.
- [ ] Restore drill with verification.
- [ ] Upgrade and rollback on a non-customer Site.
- [ ] Interrupted-provisioning resume test.

### Evidence of completion

The provisioning run's log and state transitions, the created Site's identifiers, the isolation test results, the restore drill record with its elapsed time, and the offboarding record. "It worked on my machine" is not evidence.

### Deferred decisions

- Whether the first customers share a host (FD-09).
- Who holds the operational on-call for Sites (a founder decision, FD-19).

---

## 7. Build Client Accounting Onboarding

### Objective

Move a signed client from a contract to a configured, verified, approved accounting environment: legal entities, chart of accounts, opening balances, policies, master data, approval matrix, and a readiness sign-off.

### Existing implementation status

`Scaffold`. `core.clients` has nine lifecycle states; `core.client_entities` holds legal entities with `is_primary`, `functional_currency` and `accounting_framework`; `core.client_accounting_configurations` holds `accounting_system` (free text), `external_entity_reference`, `base_currency`, `fiscal_year_start_month` and `status`; `core.client_readiness_checks` exists with no workflow driving it. No onboarding workflow runs, no chart of accounts is captured, no opening trial balance is imported, and nothing consumes the accounting configuration row (findings F-09 and F-10).

### Detailed checklist

#### 7.1 Client onboarding interface

- [ ] 7.1.1 Define the onboarding stages and the state each one leaves the client in.
- [ ] 7.1.2 Build the onboarding surface in Company Admin, gated by the onboarding permission.
- [ ] 7.1.3 Make every stage resumable, with the entered data persisted.
- [ ] 7.1.4 Record who may complete each stage (the client, the account manager, the founder).
- [ ] 7.1.5 Record what the client sees in the portal while onboarding is incomplete.

#### 7.2 Legal and organisation information

- [ ] 7.2.1 Capture the legal name, registration number, tax identifier, address, and incorporation jurisdiction per legal entity.
- [ ] 7.2.2 Add the external reference to `core.client_entities` with a uniqueness rule per client (fixes F-09).
- [ ] 7.2.3 Constrain `accounting_system` to the provider vocabulary the registry accepts (fixes F-10).
- [ ] 7.2.4 Capture the group structure where one client has several entities and record the consolidation expectation.
- [ ] 7.2.5 Validate the captured identifiers against the documents the client provides.

#### 7.3 Legal entity registration

- [ ] 7.3.1 Register each legal entity on the platform with its accounting framework and functional currency.
- [ ] 7.3.2 Create the matching ERPNext company inside the client's Site.
- [ ] 7.3.3 Record the mapping between them and prove it round-trips.
- [ ] 7.3.4 Test the multi-entity case: two entities, one Site, separate books.

#### 7.4 Accounting framework and currencies

- [ ] 7.4.1 Capture the accounting framework (for example local GAAP or IFRS) per entity.
- [ ] 7.4.2 Capture the functional currency and the reporting currency.
- [ ] 7.4.3 Capture the exchange-rate source and the rate policy.
- [ ] 7.4.4 Configure multi-currency on the Site where the client has foreign-currency transactions.
- [ ] 7.4.5 Test a foreign-currency transaction through the adapter.

#### 7.5 Fiscal year and reporting frequency

- [ ] 7.5.1 Capture the fiscal year start and end and configure the Site accordingly.
- [ ] 7.5.2 Capture the reporting frequency per package and per client.
- [ ] 7.5.3 Record the first period the company will operate on the client's behalf.
- [ ] 7.5.4 Refuse an onboarding that leaves the first period undefined.

#### 7.6 Chart of accounts

- [ ] 7.6.1 Capture the client's existing chart of accounts, or select a standard template with the client's approval.
- [ ] 7.6.2 Import it into the Site and verify the hierarchy.
- [ ] 7.6.3 Record the mapping from the client's account codes to the platform's account codes.
- [ ] 7.6.4 Detect duplicates and near-duplicates and resolve them with the client.
- [ ] 7.6.5 Record the approved chart as a versioned artefact.

#### 7.7 Opening trial balance

- [ ] 7.7.1 Capture the opening trial balance as at the cut-over date, per entity.
- [ ] 7.7.2 Validate that it balances and that every account exists in the chart.
- [ ] 7.7.3 Import it into the Site through a controlled, approved operation.
- [ ] 7.7.4 Verify the imported balances against the source, line by line.
- [ ] 7.7.5 Record the cut-over date, the source document and the approver.

#### 7.8 Historical financial statements

- [ ] 7.8.1 Capture the prior-period statements the client will need for comparatives.
- [ ] 7.8.2 Record whether they are imported, referenced only, or unavailable.
- [ ] 7.8.3 Define how comparatives are presented in reporting (workstream 14).
- [ ] 7.8.4 Record the client's confirmation that the historical figures are theirs.

#### 7.9 Accounting policies

- [ ] 7.9.1 Capture the client's accounting policies: revenue recognition, depreciation, accruals, inventory valuation, provisions.
- [ ] 7.9.2 Record each policy as a rule the agents can apply, not as prose only.
- [ ] 7.9.3 Record the exceptions the client has agreed, with the approver.
- [ ] 7.9.4 Version the policy set and require approval for a change.

#### 7.10 Existing journals

- [ ] 7.10.1 Capture any existing journal entries the client wants migrated, with their evidence.
- [ ] 7.10.2 Decide per entry whether it is imported or referenced.
- [ ] 7.10.3 Record the import as an approved operation with an external reference.
- [ ] 7.10.4 Verify the imported journals against the source.

#### 7.11 Supplier and customer master data

- [ ] 7.11.1 Capture the supplier and customer lists with tax identifiers and payment terms.
- [ ] 7.11.2 Import them into the Site and record the mapping.
- [ ] 7.11.3 Detect duplicates and resolve them before any invoice is processed.
- [ ] 7.11.4 Record the process for adding a new supplier later, with its approval.

#### 7.12 Banking information

- [ ] 7.12.1 Capture the bank accounts the client operates, with their currency and purpose.
- [ ] 7.12.2 Configure them on the Site as bank accounts, not as ledgers the platform owns.
- [ ] 7.12.3 Record the statement source per account (file, feed, none).
- [ ] 7.12.4 Record the rule that the platform never holds bank credentials for execution.

#### 7.13 Fixed asset register

- [ ] 7.13.1 Capture the fixed asset register as at the cut-over date.
- [ ] 7.13.2 Record the depreciation policy per asset class.
- [ ] 7.13.3 Import the register and verify the net book value against the trial balance.
- [ ] 7.13.4 Record the process for a new asset and for a disposal.

#### 7.14 Inventory where relevant

- [ ] 7.14.1 Determine whether the client holds inventory and which valuation method applies.
- [ ] 7.14.2 Capture opening quantities and values if so.
- [ ] 7.14.3 Record whether the Site or the client's own system holds the stock ledger, and the consequence.
- [ ] 7.14.4 Refuse an onboarding that leaves inventory undefined for a client that has it.

#### 7.15 Cost centres and projects

- [ ] 7.15.1 Capture the client's cost centres, branches and projects.
- [ ] 7.15.2 Configure the dimensions on the Site.
- [ ] 7.15.3 Record the mapping used by reporting and FP&A.
- [ ] 7.15.4 Test a posting with a dimension and its appearance in a report.

#### 7.16 Extraction and validation of onboarding documents

- [ ] 7.16.1 Define which onboarding documents are machine-extracted (trial balance, register, master data files).
- [ ] 7.16.2 Run extraction through the document pipeline (workstream 8) rather than a separate path.
- [ ] 7.16.3 Require human validation of every extracted opening figure.
- [ ] 7.16.4 Record the extraction confidence and the validation decision as evidence.

#### 7.17 Account mapping

- [ ] 7.17.1 Record the mapping rules from client accounts to platform accounts, using the existing mapping-rules mechanism.
- [ ] 7.17.2 Test the mapping against a sample of real transactions.
- [ ] 7.17.3 Record unmapped accounts as a blocking exception before activation.
- [ ] 7.17.4 Version the mapping and require approval for a change.

#### 7.18 Accounting rules

- [ ] 7.18.1 Capture the client-specific rules: tax codes, withholding, revenue cut-off, intercompany.
- [ ] 7.18.2 Express each rule where an agent can apply it deterministically.
- [ ] 7.18.3 Record which rules need professional judgement and therefore a human decision.
- [ ] 7.18.4 Test each rule against a sample transaction.

#### 7.19 Approval matrix

- [ ] 7.19.1 Capture who approves what for this client: postings, payments, reports, master data changes.
- [ ] 7.19.2 Map each approval to the existing approval policies and queues.
- [ ] 7.19.3 Record the client's named approvers and their authority limits.
- [ ] 7.19.4 Test that a request outside the matrix is refused.

#### 7.20 Exception resolution

- [ ] 7.20.1 Define the exception categories onboarding can raise.
- [ ] 7.20.2 Provide a queue where the client or the account manager resolves each one.
- [ ] 7.20.3 Record the resolution as evidence on the onboarding file.
- [ ] 7.20.4 Refuse activation while a blocking exception is open.

#### 7.21 ERPNext configuration

- [ ] 7.21.1 Apply every captured setting to the Site through the provisioning path, not by hand.
- [ ] 7.21.2 Record the applied configuration and its source (which onboarding field).
- [ ] 7.21.3 Verify the applied configuration by reading it back from the Site.
- [ ] 7.21.4 Record a diff when the read-back differs from the request.

#### 7.22 Operational readiness

- [ ] 7.22.1 Run one complete test cycle on the client's Site with synthetic transactions: extract, prepare, review, approve, post, report.
- [ ] 7.22.2 Record the cycle's evidence and the time it took.
- [ ] 7.22.3 Confirm the health checks, backups and alerts are live for this Site.
- [ ] 7.22.4 Record the readiness checklist and who signed each line.

#### 7.23 Customer approval and activation

- [ ] 7.23.1 Present the client with the configured scope: entities, chart, policies, approval matrix, package.
- [ ] 7.23.2 Obtain the client's written approval of the opening position and the scope.
- [ ] 7.23.3 Activate the Site and the engagement.
- [ ] 7.23.4 Record the activation date, the approver and the evidence bundle.

### Dependencies

Workstream 5 (adapter), workstream 6 (Site), workstream 8 for 7.16. Blocks 9 and every Phase 2 workstream.

### Expected deliverables

1. An onboarding workflow with resumable stages and a readiness checklist.
2. A captured and versioned chart of accounts, opening trial balance and policy set per client.
3. A populated Site verified by read-back.
4. A signed client approval of the opening position and scope.
5. The two model fixes from F-09 and F-10.

### Acceptance criteria

- [ ] A client can be onboarded end to end without hand-editing the database or the Site.
- [ ] The opening trial balance in the Site matches the source exactly.
- [ ] Every legal entity maps to exactly one ERPNext company.
- [ ] The approval matrix is enforced by the approval engine, not by convention.
- [ ] Activation is impossible with a blocking exception open.
- [ ] The client's written approval is on file and referenced by the activation record.

### Required testing

- [ ] A full onboarding rehearsal on a non-customer Site with synthetic data.
- [ ] Balance and mapping verification tests for the opening trial balance.
- [ ] An approval-matrix test for each role.
- [ ] A resume test: abandon onboarding halfway and complete it later.

### Evidence of completion

The onboarding record with each stage's data, the read-back verification, the client's approval, and the activation record. A completed form is not evidence; the verified Site state is.

### Deferred decisions

- Which onboarding documents are mandatory for the first customer (FD-20).
- Whether the platform imports historical journals at all, or references them.
