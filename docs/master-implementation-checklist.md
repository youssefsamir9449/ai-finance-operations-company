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
