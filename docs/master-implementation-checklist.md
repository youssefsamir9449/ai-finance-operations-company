# AI Finance Operations Company: Master Implementation Checklist v1.0

## Document Control

| Field | Value |
| --- | --- |
| Document | AI Finance Operations Company: Master Implementation Checklist v1.0 |
| Path | `docs/master-implementation-checklist.md` |
| Version | 1.0 |
| Status | Execution baseline. Not approved, not started, no task verified. |
| Owner | Founder (Youssef Samir) |
| Prepared by | Agent implementation task, 2026-12-10 |
| Repository | `youssefsamir9449/ai-finance-operations-company` |
| Baseline inspected | `main` at `4f90663ac65f2c6245e07b3b6b159eb810a01fc7` (2026-12-10 16:28:41 +0200, "Merge pull request #10 from youssefsamir9449/ci/manual-workflows") |
| Baseline re-derived | `main` at `fc61ad75ac98824427688626786fe0e98567589c` (2026-12-10 21:03 +0200, merge of the checklist coverage reconciliation); see section 4.6, added 2026-12-11 |
| Inspection date | 2026-12-10 |
| Change class | Documentation only. No application source, model, migration, API contract, workflow, CI file or deployment file is changed by this document. |
| Authority | The founder's instruction of 2026-12-10 to convert the approved implementation plan into a complete hierarchical execution checklist, preserving the foundational architectural decisions. |
| Supersedes | Nothing. It is the execution layer above `docs/architecture/architecture-gap-analysis.md`; it does not replace the blueprints it cites. |
| Review cycle | Reviewed whenever a milestone gate is claimed, and whenever a founder decision in the Decision Register changes. |

### How to read this document

1. A checkbox is unchecked until the task's own evidence exists and has been verified by someone other than the agent that produced it. Existing code is never evidence that a task is done.
2. Each workstream states its objective, the verified baseline, its numbered tasks, dependencies, deliverables, acceptance criteria, required testing, the evidence that closes it, and the decisions still open.
3. The Implementation Status Legend defines the status vocabulary, the Dependency Map shows what blocks what, and the Implementation Progress Summary states where the programme actually stands today.
4. The three phases and twenty-one workstreams are numbered exactly as the founder's plan states them. No workstream is merged, dropped or renumbered.

---

## Purpose

This document is the official execution checklist for turning the current repository into the complete AI Finance Operations Company described by the founder. It exists so that a person or an agent can open it, pick the next unblocked task, do it, prove it, and check it off without re-deciding the architecture.

What it is:

- A hierarchical checklist: phase, workstream, numbered executable task, verification, acceptance criteria.
- A truthful map of what exists today, what exists but is unproven, and what does not exist at all.
- A dependency system: workstreams are sequenced, not treated as twenty-one independent projects.
- A gate system: five acceptance gates, each requiring evidence before the phase behind it starts.

What it is not:

- Not a roadmap summary. Every workstream carries its actual tasks.
- Not a claim that anything is built. Nothing in this document is checked, and the Implementation Progress Summary records zero verified tasks.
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

## Target Operating Model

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

## Foundational Architectural Decisions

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

## Current Repository Baseline

### 4.1 How this baseline was produced

The repository was cloned and read at `4f90663` on 2026-12-10. Facts below were read from the tree, not taken from older documents. Where a number comes from a generated artefact rather than a fresh run, it says so. No test suite, migration, build or live integration was executed while writing this document; section 4.5 lists exactly what that leaves unverified.

### 4.2 Verified platform facts at `4f90663`

| Fact | Value | Where it was read |
| --- | --- | --- |
| Mapped tables | 67 (`__tablename__` declarations) | `backend/app/**/*.py` |
| Non-public Postgres schemas | 11: `core`, `identity`, `security`, `ops`, `docs`, `knowledge`, `finance`, `integrations`, `audit`, `monitoring`, `app` | `backend/app/core/database.py` (search path) |
| Alembic revisions | 38, head `0037_rls_coverage` | `backend/migrations/versions/` |
| Route registrations | 175 | `backend/app/**/router.py`, `backend/app/modules/tasks/run_router.py`, `backend/app/core/health.py` |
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

### 4.6 Baseline re-derived at `fc61ad75` (added 2026-12-11)

*(Added by the post-redesign documentation remediation. Sections 4.1 to 4.5 above stay exactly as written: they record the tree at `4f90663` on 2026-12-10 and are not rewritten. This section re-derives the same facts at the remediation baseline so the document keeps describing the tree it sits in. No task, status, gate or decision anywhere in this checklist is changed by it.)*

The repository was re-read at `fc61ad75ac98824427688626786fe0e98567589c` (`main`, 2026-12-10 21:03 +0200, the merge of the checklist coverage reconciliation). Facts verified by commands run against that tree:

| Fact | Value at `fc61ad75` | Where it was read |
| --- | --- | --- |
| Mapped tables | 67 (`__tablename__` declarations) | `backend/app/**/*.py` |
| Alembic revisions | 39, head `0038_agent_instance_tenant` | `backend/migrations/versions/` |
| Route registrations | 175 (unchanged) | `backend/app/**/router.py`, `backend/app/modules/tasks/run_router.py`, `backend/app/core/health.py` |
| Test files / declared test functions | 68 / 540 | `backend/tests/` |
| Last recorded suite result | 565 passed, 1 skipped, 0 failed, generated 2026-12-10T19:44:52+02:00 at `7b81263` (recorded figure; not run for this section) | `frontend/file-status/src/status.generated.json` |
| ERPNext references in the repository | Eight files: this checklist, the gap analysis, the generated coverage artifacts under `docs/coverage/`, and one test that counts checklist rows (`backend/tests/test_checklist_counts.py`). Still no code, no configuration, no migration, no adapter. | `grep -ril erpnext .` |
| Accounting providers registered | None (unchanged); the verify endpoint still answers 503 for every provider | `backend/app/integrations/accounting/registry.py` |
| Workflow business executors | None (unchanged) | `backend/app/workflow_engine/engine.py` |
| Secret storage | Environment variables only (unchanged) | `backend/app/core/config.py` |
| CI | Unchanged: `workflow_dispatch` only, no deploy job | `.github/workflows/ci.yml` |

Corrections to statements that were true at `4f90663` and read differently now:

1. **The Agent Instance selection defect described in section 4.4 is fixed in code.** Migration `0038_agent_instance_tenant` binds instances per `(agent_role_id, client_id, instance_name)` with a unique index, `backend/app/agent_runtime/runner.py` resolves the instance inside the task's tenant, and `backend/tests/test_agent_instance_isolation.py` and `backend/tests/test_agent_instance_visibility.py` cover the cross-client cases. Workstream 3's tasks remain unchecked: this section is not their acceptance evidence, and the workstream's own acceptance line still governs.
2. **The ERPNext-reference rows in section 4.2 and workstream 1's status prose** ("only in the prose of the gap analysis") were true at `4f90663`. At `fc61ad75` this checklist itself, its generated coverage artifacts and one test name carry the word, while the substantive claim — no ERPNext code, configuration, migration or adapter — still holds.
3. **The suite figure** moved from 507 (at `6dc5edf`) to the generated board's 565 passed, 1 skipped (recorded at `7b81263`). Recorded, not run here.
4. **The documentation tree changed on 2026-12-11:** the four founder source blueprints now carry reconciliation notices (their line counts differ slightly from the figures in workstream 1's status prose and the Source Documents table, which record the `4f90663` inspection); the gap analysis gained its section 14 post-redesign reconciliation; the deployment, operations, API, milestone and README documents were reconciled the same day. The per-document classification register (RETAIN / UPDATE / SUPERSEDE / ARCHIVE) is section 8 of `docs/architecture/master-architecture-blueprint.md`, the tier-1 architecture consolidation; this checklist remains the tier-2 execution-status authority, and every task in it stays unchecked.

---

## Implementation Status Legend

| Status | Meaning | May a task be checked? |
| --- | --- | --- |
| `Missing` | No code, no configuration, no test, no runbook exists | No |
| `Scaffold` | A model, table, interface, screen or document exists; nothing executes it end to end | No |
| `Partially implemented` | Some real behaviour exists and is tested; a named part of the acceptance line is absent | No |
| `Implemented, not verified` | The work exists but its acceptance evidence is missing or unreviewed | No |
| `Implemented and verified` | Acceptance evidence exists, has run, and a second party reviewed it | Yes, with the evidence reference recorded |
| `Unverified external dependency` | The result depends on a system outside the repository (ERPNext Site, model provider, scanner, mail provider) that has not been exercised | No |
| `Deferred decision` | Work cannot start until a founder decision in the Decision Register is recorded | No |

Two rules that follow from the legend:

1. A screen is not a workflow. A registered agent is not an executor. A passing stub-transport test is not a live integration. A draft journal is not a posting.
2. Status is set by evidence, never by intent. If progress cannot be derived objectively, the status stays `Unverified`.

---

## Dependency Map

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
- [ ] 1.1.8 Inventory every existing integration and record which parts of it are actually implemented, not only the accounting adapter.
- [ ] 1.1.9 Record the relations between the 67 tables, including the foreign keys and the joins that carry client identity, in one table a reader can follow from client to document.

#### 1.2 Review of source blueprints and architectural decisions

- [ ] 1.2.1 Map every requirement in `docs/master-blueprint.md` to a workstream number in this checklist, and list any requirement that maps to none.
- [ ] 1.2.2 Map every workflow in `docs/service-delivery-blueprint.md` (WF-00 to WF-09) to the workstream that builds it.
- [ ] 1.2.3 Reconcile the 81 seeded roles in `backend/app/shared/seed/data/roles.json` against `docs/agent-workforce-specification.md`, field by field, and list every role, tool, authority and prohibition that differs.
- [ ] 1.2.4 Reconcile `docs/dbi-001.md` against the models and record every divergence that needs a model or migration decision rather than a documentation change.
- [ ] 1.2.5 Confirm ADR-001 as the approved frontend boundary decision and record the decisions it leaves open as inputs to workstream 20.
- [ ] 1.2.6 Record the founder decisions taken since the gap analysis (self-hosted ERPNext per customer, the two agent scopes) as decisions FAD-01 to FAD-05 and mark the gap-analysis decisions they close.
- [ ] 1.2.7 List every place in the existing documents that contradicts FAD-01 to FAD-05 and state which workstream corrects it.
- [ ] 1.2.8 Review `docs/mvp-business-blueprint.md` and record which of its commercial assumptions this architecture depends on.
- [ ] 1.2.9 Review `docs/tis-001-coverage.md` and record which unimplemented items it lists that this architecture must account for.
- [ ] 1.2.10 Update `docs/architecture/architecture-gap-analysis.md` so every gap it lists names the workstream that closes it and its current state, with the date of the update.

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
- [ ] 1.4.4 Name the oversized modules that must not grow further (`backend/app/modules/finance/router.py` 858 lines, `backend/app/shared/seed/bootstrap.py` 637, `backend/app/modules/documents/router.py` 545, `backend/app/modules/clients/router.py` 531, `backend/app/workflow_engine/engine.py` 517, `backend/app/agent_runtime/gateway.py` 451) and state the split each one needs before new work lands.
- [ ] 1.4.5 Decide and record whether the empty `backend/app/tool_gateway/` package is removed or becomes the real gateway location, so there is one answer rather than two.
- [ ] 1.4.6 State the rule that no second ledger, posting engine or balance computation is created inside the backend.
- [ ] 1.4.7 Define the responsibility of the agent runtime, the workflow engine, the approval engine and the integration layer, and how each is separated from the modules that call it.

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
- [ ] 1.9.7 Record what ERPNext is responsible for per client (posting, document numbering, period control, master data) and what the platform is responsible for, and check the split against one real Site.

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
- [ ] 1.12.8 Record which environment each agent scope runs in (Company Agents, Client Finance Agents) and what client data each may reach there.
- [ ] 1.12.9 Record the CPU, RAM and storage a Site needs at each capacity threshold in 1.12.6, with the measurement or vendor sizing basis for each figure.

#### 1.13 Self-hosting strategy

- [ ] 1.13.1 Compare Bench on a dedicated host, containerised ERPNext per customer, and a separate stack per customer, on isolation, cost, upgrade effort, backup effort and blast radius.
- [ ] 1.13.2 Recommend one default for the first customers and one escalation path for customers that need more isolation.
- [ ] 1.13.3 Record the upgrade policy: who decides, how a version is pinned per Site, how a rollback is proven.
- [ ] 1.13.4 Record the licensing and support posture for self-hosting ERPNext and Frappe, from upstream sources, at the date of the decision.
- [ ] 1.13.5 Record the staffing assumption: which human role operates the Sites, and what happens outside that role's hours.
- [ ] 1.13.6 Record what the company does not rely on: no Frappe Cloud, no vendor-hosted site, no vendor-run upgrades.
- [ ] 1.13.7 Record how MariaDB, Redis, the background workers and the scheduler are operated per Site: who restarts them, what monitors them, and what happens when one stops.

#### 1.14 ERPNext and Frappe version compatibility

- [ ] 1.14.1 Record the chosen ERPNext major version and its Frappe Framework and Python dependency requirements, from upstream release documentation, with the date read.
- [ ] 1.14.2 Record the support window of that version and the next upgrade deadline.
- [ ] 1.14.3 Record the compatibility of the chosen version with the platform's Python and PostgreSQL versions.
- [ ] 1.14.4 Record how a Site's version is detected at connect time and what the adapter does when a Site is on an unsupported version.
- [ ] 1.14.5 Record the API surface the adapter depends on and how a deprecation is detected before it breaks a posting.
- [ ] 1.14.6 Record the test policy: which ERPNext version the integration suite runs against, and that a version bump is a tested change, not an in-place upgrade.
- [ ] 1.14.7 Record which additional Frappe apps are installed on a Site beyond ERPNext, why each one is needed, and how it is version-pinned.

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
- [ ] 1.18.6 Record the architecture's acceptance criteria: each condition the target must satisfy before Phase 2 starts, and how each condition is checked.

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
- [ ] 2.1.8 Name the Technology and Platform roles and record which scope each falls in, so a platform role is not classified by guesswork.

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
- [ ] 2.3.7 Record which role owns client request intake and which role distributes accounting tasks, so neither is left to an implicit convention.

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
- [ ] 2.12.5 Record the permission set of each supervisory role (FO-01, RC-01, EX-01): what it may read, what it may decide, what it may approve and what it may never do, in one table.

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
- [ ] 3.1.6 Record the current behaviour of the agent model, the agent loader, the context builder, task execution, session management and the tool gateway, with file and line, as the as-is baseline for this workstream.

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
- [ ] 3.8.6 Define and apply the deletion or masking rule for sensitive fields in a session record, and test that a masked field is not retrievable through any read path.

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
- [ ] 3.11.6 Define the instance states (active, suspended, retired) and the transition that sets each, with who may set it.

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
- [ ] 4.7.5 Record how the secret store itself is backed up and restored, and prove a restore into a staging provider returns the same references.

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
- [ ] 4.10.6 Add a test that one client's credential reference cannot resolve to another client's secret, even when both references are well formed.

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

`Missing` for ERPNext, `Partially implemented` for the framework. `backend/app/integrations/accounting/base.py` defines the normalised operations and result shape; `backend/app/integrations/accounting/registry.py` holds an empty `_ADAPTERS = {}` and refuses an unregistered provider with 503; `backend/app/integrations/transport.py` defines a transport seam with no implementation; `backend/app/integrations/accounting/odoo.py` is a 507-line Odoo adapter tested against a recording stub, unregistered and never connected. `POST /integrations/accounting/{provider}/verify` answers 503 for every provider today. Nothing in the repository mentions ERPNext outside the gap analysis prose.

### Detailed checklist

#### 5.1 Existing accounting adapter assessment

- [ ] 5.1.1 Record the operations in `backend/app/integrations/accounting/base.py` and the capability mechanism, and list what an ERPNext adapter must implement to satisfy them.
- [ ] 5.1.2 Record which Odoo adapter behaviours are provider-specific and which are generalisable.
- [ ] 5.1.3 Decide whether the Odoo adapter stays, is retired, or is kept as a second provider, and record the reason (FAD-08 says it is not extended into a product).
- [ ] 5.1.4 Record the stub-transport test approach so the ERPNext adapter is held to the same standard plus a real integration test.
- [ ] 5.1.5 Record what the framework cannot express today (pagination, long-running jobs, webhooks) and add it deliberately.
- [ ] 5.1.6 Record the transport seam's interface before the HTTP transport is built: what the adapter calls, what it returns, what it raises, and where the timeout lives.

#### 5.2 ERPNext and Frappe API research

- [ ] 5.2.1 Read the upstream documentation for the chosen version's REST API, authentication and rate limits, and record the date read.
- [ ] 5.2.2 Record the exact endpoints for the doctypes the adapter needs, with their required fields.
- [ ] 5.2.3 Record how submit, cancel and amend work for each document type, and which of them is irreversible.
- [ ] 5.2.4 Record the error shapes the API returns, so the adapter can classify failures instead of guessing.
- [ ] 5.2.5 Record idempotency options available on the Site side, if any.
- [ ] 5.2.6 Record the version-specific differences that would break the adapter on an upgrade.
- [ ] 5.2.7 Record which operations the standard REST API cannot do, and for each whether it needs an extra endpoint or a custom app, with the decision and its cost.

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
- [ ] 5.6.6 Record which client owns each ERPNext connection, and refuse a connection whose recorded owner is a different client at the point of use.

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
- [ ] 5.12.4 Retrieve the Site's bank accounts and their ledger links, so a statement can be mapped to an account without a hand-maintained list.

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
- [ ] 6.3.6 Record the default language, timezone and locale settings applied to a new Site, and where they come from.
- [ ] 6.3.7 Install the additional Frappe apps a Site needs from the template, and prove a Site created from it has each one at the pinned version.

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
- [ ] 6.5.6 Validate the client's onboarding data before creating anything (name, currency, country, fiscal year, chart template) and refuse creation with a specific error when a field is missing.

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
- [ ] 6.10.6 Monitor and record failed login attempts on each Site and alert on a burst.
- [ ] 6.10.7 Set and record the filesystem permissions on the Site's files and its backup path, and prove a non-owner process cannot read them.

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

#### 6.19 Provisioning service

- [ ] 6.19.1 Expose the provisioning service as API operations: create an environment, read its state, retry a failed step, stop an environment, and verify readiness, each with its own permission.
- [ ] 6.19.2 Bind every provisioning step to a task and a workflow run so its progress is visible where the rest of the work is tracked.
- [ ] 6.19.3 Record every provisioning step and its outcome in the audit trail, including the steps that failed and were retried.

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
- [ ] 7.1.6 Record the information a client must supply before contracting, grouped as legal, accounting, tax, operational and banking, and which onboarding stage needs each group.

#### 7.2 Legal and organisation information

- [ ] 7.2.1 Capture the legal name, registration number, tax identifier, address, and incorporation jurisdiction per legal entity.
- [ ] 7.2.2 Add the external reference to `core.client_entities` with a uniqueness rule per client (fixes F-09).
- [ ] 7.2.3 Constrain `accounting_system` to the provider vocabulary the registry accepts (fixes F-10).
- [ ] 7.2.4 Capture the group structure where one client has several entities and record the consolidation expectation.
- [ ] 7.2.5 Validate the captured identifiers against the documents the client provides.
- [ ] 7.2.6 Capture the client's business activity and the operating jurisdictions, not only the incorporation jurisdiction, and record how they affect the accounting framework and the tax scope.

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
- [ ] 7.7.6 Capture the AP and AR aging schedules at the cut-over date per entity, and reconcile each total to the opening trial balance.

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
- [ ] 7.12.5 Record, per bank account, the cut-off date of the last reconciliation and the statement period it covered.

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
- [ ] 7.16.5 List every document a client must provide at onboarding, which of them are mandatory, and what each one is used to verify.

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
- [ ] 7.18.5 Record the journal templates and recurring journal rules the client uses, and who approves a change to either.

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

---

## Phase 2: Full Finance Operations

**Objective:** turn the finance workforce into a working accounting and finance department for a real client, on a real Site, with real documents and real approvals.

**Entry condition:** Gate B passed. **Exit condition:** Gate D passed.

---

## 8. Build the Document Intelligence System

### Objective

Take any document a client sends, in Arabic or English, and produce a structured, traceable financial record that a downstream agent can use without re-reading the document.

### Existing implementation status

`Partially implemented`. `docs.documents`, `document_versions` and `document_extractions` exist. Upload uses a 15-minute signed ticket, content is stored on a filesystem path (`DOCUMENT_STORAGE_PATH`, default `var/documents`), sha256 checksums are compared on write, versions and a download ticket exist, and the scan gate fails closed: `pending_scan` holds until a scanner verdict, and with no scanner provisioned the scan endpoint answers 503 and extraction is refused. Extraction provider is `none`, so no extraction has ever run. There is no object storage, no OCR, no classification model, no confidence scoring, no field-level traceability, and no retention or deletion policy.

### Detailed checklist

#### 8.1 Supported document types

- [ ] 8.1.1 List the document types the first client sends, with a sample of each.
- [ ] 8.1.2 Define which types are in scope for v1 and which are refused with a clear message.
- [ ] 8.1.3 Define the required fields per type and which are mandatory for a posting.
- [ ] 8.1.4 Record the expected quality range (scanned, photographed, native PDF) per type.

#### 8.2 Client file upload

- [ ] 8.2.1 Confirm the upload ticket flow works from the portal for a client identity.
- [ ] 8.2.2 Enforce a maximum size and an allowed MIME set per type.
- [ ] 8.2.3 Support multi-file upload with per-file status.
- [ ] 8.2.4 Record the uploader, the time, the channel and the client on every document.
- [ ] 8.2.5 Test an upload that fails midway and prove no partial document is recorded.

#### 8.3 Description and metadata

- [ ] 8.3.1 Capture the client's short description and store it as evidence, not as an instruction to the agent.
- [ ] 8.3.2 Treat the description as untrusted text in every prompt that includes it.
- [ ] 8.3.3 Capture optional metadata: supplier, amount, date, period, entity.
- [ ] 8.3.4 Record which fields came from the client and which from extraction.
- [ ] 8.3.5 Test a description that contradicts the document and prove the conflict becomes an exception.
- [ ] 8.3.6 Allow a document to be linked to the supporting documents that belong with it, so a bundle is reviewed and posted as one unit.
- [ ] 8.3.7 Record the file's original name, MIME type, size and upload time on the document record, and prove they survive a re-upload as a new version.

#### 8.4 Secure object storage

- [ ] 8.4.1 Implement the storage abstraction with a local implementation and a production object-storage implementation.
- [ ] 8.4.2 Encrypt at rest and in transit.
- [ ] 8.4.3 Make every object key tenant-qualified and unguessable.
- [ ] 8.4.4 Serve downloads only through a short-lived signed URL issued after an authorisation check.
- [ ] 8.4.5 Test that a URL issued for client A cannot fetch client B's object.

#### 8.5 Tenant isolation for documents

- [ ] 8.5.1 Confirm every document read path is tenant-scoped and returns 404 for another tenant.
- [ ] 8.5.2 Add an isolation test for list, read, version, download, extract and delete.
- [ ] 8.5.3 Test the storage layer directly, not only the API.
- [ ] 8.5.4 Record the test names that prove isolation.

#### 8.6 Document IDs and checksums

- [ ] 8.6.1 Keep the platform document id stable across versions.
- [ ] 8.6.2 Verify the checksum on every read of stored content, not only on write.
- [ ] 8.6.3 Detect a duplicate upload by checksum and offer the existing document instead of a second copy.
- [ ] 8.6.4 Record the checksum in the evidence bundle for every posting.
- [ ] 8.6.5 Record every document view, download and modification as an access event with its actor, so a sensitive document's readers can be listed.

#### 8.7 Versioning

- [ ] 8.7.1 Define what creates a version (re-upload, correction, rescan).
- [ ] 8.7.2 Keep every version retrievable, with its own extraction.
- [ ] 8.7.3 Refuse to attach a posting to a superseded version without an explicit decision.
- [ ] 8.7.4 Test a correction that changes the amount and prove the journal is re-reviewed.

#### 8.8 Malware scanning

- [ ] 8.8.1 Provision a real scanner in every environment where real documents arrive.
- [ ] 8.8.2 Keep the gate fail-closed when the scanner is unavailable.
- [ ] 8.8.3 Record the verdict, the scanner version and the time.
- [ ] 8.8.4 Quarantine an infected file and notify the founder and the client.
- [ ] 8.8.5 Test the infected-file path with a harmless test file.
- [ ] 8.8.6 Allow a stored document to be re-scanned on demand, record the new verdict and keep the previous one with its scanner version and time.

#### 8.9 Quarantine

- [ ] 8.9.1 Define the quarantine state and what is forbidden while in it (no extraction, no preview, no download by the client).
- [ ] 8.9.2 Provide an operator path to release or delete a quarantined file, audited.
- [ ] 8.9.3 Test that a quarantined file cannot be extracted.

#### 8.10 PDF, image, spreadsheet and CSV processing

- [ ] 8.10.1 Handle native PDFs, scanned PDFs and photographs.
- [ ] 8.10.2 Handle spreadsheets and CSV with a defined schema expectation.
- [ ] 8.10.3 Record the page and coordinates of every extracted field where the format allows.
- [ ] 8.10.4 Test one document of each format and record the extraction quality.

#### 8.11 OCR

- [ ] 8.11.1 Choose the OCR approach (self-hosted or a provider) and record the decision with its cost and data-residency implication.
- [ ] 8.11.2 Run OCR for scanned documents and store the text with its page mapping.
- [ ] 8.11.3 Measure OCR accuracy on a sample of real client documents and record it.
- [ ] 8.11.4 Handle rotation, skew and low contrast, and record the failure rate.

#### 8.12 AI extraction

- [ ] 8.12.1 Define the extraction contract: the fields, their types and their evidence.
- [ ] 8.12.2 Implement extraction through the model provider behind the existing runtime, not a side channel.
- [ ] 8.12.3 Record the model, the prompt version and the cost per extraction.
- [ ] 8.12.4 Refuse to produce a field with no evidence.
- [ ] 8.12.5 Test extraction on ten real documents and record precision per field.
- [ ] 8.12.6 Record which model or extraction route each document type uses, and the rule for choosing it, so a new type is routed deliberately rather than by default.

#### 8.13 Arabic and English support

- [ ] 8.13.1 Test extraction on Arabic documents, including right-to-left layout and Arabic-Indic numerals.
- [ ] 8.13.2 Test mixed-language documents.
- [ ] 8.13.3 Record the accuracy difference between the two languages and set the confidence thresholds accordingly.
- [ ] 8.13.4 Define the normalisation rules for numerals, dates and names.

#### 8.14 Document classification

- [ ] 8.14.1 Define the classes (invoice, receipt, statement, contract, payroll file, tax document, other).
- [ ] 8.14.2 Classify every document and record the confidence.
- [ ] 8.14.3 Route each class to its workflow.
- [ ] 8.14.4 Record a misclassification as an exception rather than reclassifying silently.

#### 8.15 Financial field extraction

- [ ] 8.15.1 Extract the header fields: supplier, customer, invoice number, date, currency, totals, tax.
- [ ] 8.15.2 Extract the line items with description, quantity, unit price, amount and tax code.
- [ ] 8.15.3 Extract payment and bank details where present.
- [ ] 8.15.4 Record each field's source location as evidence.
- [ ] 8.15.5 Test a document with a discount, a credit line and a partial tax.
- [ ] 8.15.6 Extract the due date and the payment terms where the document states them, and record them on the structured output.

#### 8.16 Extraction confidence

- [ ] 8.16.1 Define confidence per field and per document.
- [ ] 8.16.2 Set the thresholds that route to human review.
- [ ] 8.16.3 Record the threshold decisions and their false-positive rate.
- [ ] 8.16.4 Test the routing at each threshold boundary.

#### 8.17 Source evidence and field-level traceability

- [ ] 8.17.1 Store, per field, the page, the bounding box and the text it came from.
- [ ] 8.17.2 Show the evidence in the review screen.
- [ ] 8.17.3 Carry the evidence into the journal's evidence bundle.
- [ ] 8.17.4 Test that every posted journal line can be traced back to a document region.

#### 8.18 Arithmetic validation

- [ ] 8.18.1 Validate line sums against the stated total.
- [ ] 8.18.2 Validate tax against the stated tax and the applied rate.
- [ ] 8.18.3 Flag a rounding difference and define the tolerance.
- [ ] 8.18.4 Test a document with an arithmetic error and prove it is refused, not corrected silently.
- [ ] 8.18.5 Validate that the document's date falls inside the accounting period it is processed in, and route a mismatch to review.
- [ ] 8.18.6 Validate the document's currency against the client's configured currencies and the rate applied, and route an unknown currency to review.

#### 8.19 Duplicate detection

- [ ] 8.19.1 Detect duplicates by checksum, by supplier plus invoice number, and by amount plus date.
- [ ] 8.19.2 Record the duplicate decision and who made it.
- [ ] 8.19.3 Refuse a second posting of the same supplier invoice.
- [ ] 8.19.4 Test a re-sent document and a genuinely similar but distinct invoice.

#### 8.20 Supplier and customer matching

- [ ] 8.20.1 Match the extracted name and tax identifier against the Site's master data.
- [ ] 8.20.2 Record the match confidence and the alternatives considered.
- [ ] 8.20.3 Route an ambiguous match to a human decision.
- [ ] 8.20.4 Test a renamed supplier and a supplier with two tax identifiers.

#### 8.21 Exception queues

- [ ] 8.21.1 Define the exception categories and their severities, using the existing exception module.
- [ ] 8.21.2 Route every low-confidence, unmatched or contradictory document to a queue.
- [ ] 8.21.3 Give the queue an owner and an SLA.
- [ ] 8.21.4 Test that an unresolved exception blocks the posting.

#### 8.22 Human correction

- [ ] 8.22.1 Allow a reviewer to correct any extracted field, with the original preserved.
- [ ] 8.22.2 Record the corrector, the time and the reason.
- [ ] 8.22.3 Feed corrections back as evaluation data, not as silent training.
- [ ] 8.22.4 Test that a correction changes the journal and forces a re-review.

#### 8.23 Structured financial document output

- [ ] 8.23.1 Define the output contract consumed by workstream 9.
- [ ] 8.23.2 Include the document id, version, checksum, extraction id, fields, evidence and confidence.
- [ ] 8.23.3 Make the output immutable once validated.
- [ ] 8.23.4 Test that a downstream agent can complete its work using only this output.

#### 8.24 Testing across formats and quality levels

- [ ] 8.24.1 Assemble a test corpus of at least 30 real documents across the supported types and both languages.
- [ ] 8.24.2 Record per-document extraction results and the field-level accuracy.
- [ ] 8.24.3 Record the failure modes found and the fix for each.
- [ ] 8.24.4 Re-run the corpus after every extraction change and record the delta.

### Dependencies

Workstream 1, workstream 4 (provider credentials for any external OCR or model). Blocks 9, 10, 11, 12 and 7.16.

### Expected deliverables

1. A storage abstraction with local and production implementations.
2. A working extraction pipeline with confidence and field-level evidence.
3. An exception and correction workflow.
4. A structured output contract consumed by the GL workflow.
5. A measured accuracy report on a real corpus, in both languages.

### Acceptance criteria

- [ ] A real client invoice is uploaded, scanned, extracted, validated and turned into a structured record with no manual data entry.
- [ ] Every extracted field has a source location a reviewer can see.
- [ ] A low-confidence document never reaches a posting without a human decision.
- [ ] Arabic and English documents both extract with recorded accuracy.
- [ ] An infected file is quarantined and cannot be processed.
- [ ] Extraction output is immutable once validated.

### Required testing

- [ ] The corpus run from 8.24 with per-field accuracy.
- [ ] Isolation tests for storage and API.
- [ ] Malware path test.
- [ ] Duplicate and arithmetic refusal tests.
- [ ] Correction-triggers-re-review test.

### Evidence of completion

The corpus report, the extraction records with evidence coordinates, the quarantine record, and the structured output of one real document carried into workstream 9.

### Deferred decisions

- Whether OCR and extraction use a self-hosted model or a provider (data residency and cost, FD-21).
- Whether client descriptions may ever influence classification (they are evidence today, not instruction).

---

## 9. Implement the First Complete General Ledger Workflow (WF-01)

### Objective

Run one real transaction, from a client document to a confirmed posting in that client's ERPNext Site, through extraction, classification, policy, journal preparation, independent review, approval, posting and confirmation, with the whole chain traceable.

This is the mandatory acceptance gate before the accounting department scales. Nothing else in Phase 2 may be claimed as operational before this passes.

### Existing implementation status

`Partially implemented`. `finance.transaction_staging` and `finance.journal_drafts` with lines exist; balance is enforced in `backend/app/modules/finance/service.py`; mapping rules v2 exist; promotion of a staged transaction to a journal draft requires an approved request; `backend/tests/test_promotion.py`, `backend/tests/test_transaction_drafts.py` and `backend/tests/test_mapping_rules.py` cover the draft path. Missing: a chart of accounts, any posting path, a business executor (`EXECUTORS` is empty, so a workflow step fails closed rather than doing work), a classification provider (`none`), and any connection to a Site. The 13 gateway tools include `save_journal_draft` (controlled write) and `post_journal` (restricted, refuses unconditionally).

### Detailed checklist

#### 9.1 WF-01 definition

- [ ] 9.1.1 Transcribe WF-01 from `docs/service-delivery-blueprint.md` Part 3 into an executable workflow definition with its steps and owners.
- [ ] 9.1.2 Map each step to the role that owns it (FO-04, FO-06, FO-05, FO-03, FO-19, RC-02).
- [ ] 9.1.3 Record the trigger, the inputs and the SLA per step.
- [ ] 9.1.4 Record the exception paths and who resolves each.
- [ ] 9.1.5 Record the workflow's definition version and activation state.
- [ ] 9.1.6 Record WF-01's states, the transitions allowed between them, the condition that makes each step successful and the output each step produces.

#### 9.2 Supported transaction types

- [ ] 9.2.1 Define the transaction types in scope for the first cycle (for example supplier invoice, expense receipt, customer invoice, bank charge).
- [ ] 9.2.2 Record the required fields per type.
- [ ] 9.2.3 Record which types are out of scope and how they are refused.
- [ ] 9.2.4 Test one transaction of each in-scope type.

#### 9.3 Workflow orchestration

- [ ] 9.3.1 Register a real executor for the WF-01 task types so a step does work instead of failing closed.
- [ ] 9.3.2 Make each step idempotent: a retry does not duplicate a document, a draft or a posting.
- [ ] 9.3.3 Record every transition as a task event and an outbox row in one transaction.
- [ ] 9.3.4 Prove a worker crash mid-step resumes without a duplicate.
- [ ] 9.3.5 Record the run's trace: steps, agent runs, tool calls, approvals, postings.
- [ ] 9.3.6 Determine the accounting period a transaction belongs to from its document date and the client's open periods, and refuse a transaction that falls in no open period rather than picking one.

#### 9.4 Document Intelligence Agent (FO-04)

- [ ] 9.4.1 Configure FO-04 to consume the structured extraction output from workstream 8.
- [ ] 9.4.2 Define its output contract and validate it against a schema.
- [ ] 9.4.3 Prove it never re-extracts a validated document.
- [ ] 9.4.4 Record its run cost and duration per document.

#### 9.5 Transaction Exception Agent (FO-06)

- [ ] 9.5.1 Define the exception conditions it raises (missing field, mismatch, duplicate, unmatched supplier).
- [ ] 9.5.2 Prove it raises an exception instead of guessing a value.
- [ ] 9.5.3 Record the exception's severity and routing.
- [ ] 9.5.4 Test the case where the client never responds and the transaction ages.

#### 9.6 Transaction Classification Agent (FO-05)

- [ ] 9.6.1 Replace the `none` classification provider with a real one.
- [ ] 9.6.2 Define the classification taxonomy and its mapping to accounts.
- [ ] 9.6.3 Record the confidence and route low confidence to review.
- [ ] 9.6.4 Test the classification of each in-scope transaction type.

#### 9.7 Accounting Policy Agent (FO-03)

- [ ] 9.7.1 Give FO-03 the client's approved policy set from onboarding (7.9).
- [ ] 9.7.2 Prove it applies a policy deterministically and cites which one.
- [ ] 9.7.3 Prove it refuses when no policy covers the case.
- [ ] 9.7.4 Test a transaction that two policies could cover and prove the tie-break is recorded.

#### 9.8 Journal Entry Agent (FO-19)

- [ ] 9.8.1 Define the journal the agent produces: lines, accounts, dimensions, currency, date, description.
- [ ] 9.8.2 Prove it uses only accounts from the client's chart of accounts.
- [ ] 9.8.3 Prove it cites the document, extraction and policy for every line.
- [ ] 9.8.4 Record its output as a draft, never as a posting.

#### 9.9 Account mapping

- [ ] 9.9.1 Use the client's approved mapping (7.17) for every account code.
- [ ] 9.9.2 Refuse an unmapped account and raise an exception.
- [ ] 9.9.3 Record the mapping version used by each journal.
- [ ] 9.9.4 Test the unmapped-account refusal.

#### 9.10 Taxes and currency

- [ ] 9.10.1 Apply the client's tax codes from the Site, not a hard-coded rate.
- [ ] 9.10.2 Record the tax computation and its evidence.
- [ ] 9.10.3 Handle a foreign-currency document with the Site's rate policy.
- [ ] 9.10.4 Test a zero-rated and an exempt line.

#### 9.11 Cost centres and projects

- [ ] 9.11.1 Apply the dimension the document or the client rule requires.
- [ ] 9.11.2 Refuse a posting that needs a dimension and has none.
- [ ] 9.11.3 Record the dimension on every line that carries one.

#### 9.12 Journal draft creation

- [ ] 9.12.1 Create the draft through the existing draft path, with the balance check.
- [ ] 9.12.2 Attach the evidence bundle: document, extraction, policy, mapping version.
- [ ] 9.12.3 Record the draft's provenance and the agent run that produced it.
- [ ] 9.12.4 Test a draft with a rounding difference and record the tolerance applied.

#### 9.13 Debit and credit validation

- [ ] 9.13.1 Enforce balance in the platform and record the check's result.
- [ ] 9.13.2 Enforce a valid account for every line.
- [ ] 9.13.3 Refuse a line with both debit and credit, or neither.
- [ ] 9.13.4 Test each refusal.

#### 9.14 Source document linking

- [ ] 9.14.1 Link the draft to the document version and its checksum.
- [ ] 9.14.2 Make the link immutable after review.
- [ ] 9.14.3 Prove the link survives to the posted document on the Site.

#### 9.15 Independent review by RC-02

- [ ] 9.15.1 Define RC-02's review checklist for a journal: evidence, accounts, tax, dimensions, balance.
- [ ] 9.15.2 Prove the reviewer cannot be the producing agent.
- [ ] 9.15.3 Record the review decision with its evidence and the reviewer's identity.
- [ ] 9.15.4 Prove a failed review returns the work to preparation with a reason.
- [ ] 9.15.5 Test that a review by the producer is refused.
- [ ] 9.15.6 Extend RC-02's review checklist with the currency, the accounting period, an independent recomputation of the amounts and a duplicate check.

#### 9.16 Approval workflow

- [ ] 9.16.1 Route the reviewed journal to the approver the client's matrix names (7.19).
- [ ] 9.16.2 Bind the approval to the exact payload with a hash.
- [ ] 9.16.3 Refuse execution when the payload changed after approval.
- [ ] 9.16.4 Record the approval decision, its reason and its time.
- [ ] 9.16.5 Test an expired approval and a withdrawn one.

#### 9.17 ERPNext draft creation

- [ ] 9.17.1 Create the corresponding draft journal entry on the client's Site through the adapter.
- [ ] 9.17.2 Record the external reference and the Site's document name.
- [ ] 9.17.3 Prove the Site's draft matches the platform's draft field by field.
- [ ] 9.17.4 Test the refusal when the Site is unhealthy.

#### 9.18 Controlled posting

- [ ] 9.18.1 Implement `post_journal` for real, gated by an approved request and the posting kill switch.
- [ ] 9.18.2 Refuse a posting without an approval reference, in code and in test.
- [ ] 9.18.3 Refuse a posting into a closed period.
- [ ] 9.18.4 Prove the posting is a single Site operation, not a loop of partial writes.
- [ ] 9.18.5 Record the actor, the approval, the Site and the document in the audit trail.

#### 9.19 Posting confirmation

- [ ] 9.19.1 Retrieve the posted document from the Site and store its name, date and status as evidence.
- [ ] 9.19.2 Refuse to mark a transaction posted without that retrieval.
- [ ] 9.19.3 Handle the lost-response case through status retrieval, not a blind retry.
- [ ] 9.19.4 Test the confirmation failure path and prove the transaction stays unposted.

#### 9.20 External journal reference

- [ ] 9.20.1 Store the external reference on the platform transaction and on the Site document.
- [ ] 9.20.2 Make the reference searchable from both directions.
- [ ] 9.20.3 Test a reference lookup for a posted and a cancelled document.

#### 9.21 Idempotent execution

- [ ] 9.21.1 Give every step an idempotency key derived from the transaction and the step.
- [ ] 9.21.2 Prove a replayed step produces no duplicate draft and no duplicate posting.
- [ ] 9.21.3 Prove a retry after a partial failure resolves to the existing Site document.

#### 9.22 Failure recovery

- [ ] 9.22.1 Define the recovery action for each failure point in the chain.
- [ ] 9.22.2 Prove a failed posting can be retried without manual database edits.
- [ ] 9.22.3 Prove a failure leaves the transaction in a state an operator can understand from the console.
- [ ] 9.22.4 Record the operator runbook for a stuck transaction.

#### 9.23 Audit trail

- [ ] 9.23.1 Emit an event for every step: extraction, classification, preparation, review, approval, posting, confirmation.
- [ ] 9.23.2 Make the chain reconstructable from the audit events alone.
- [ ] 9.23.3 Prove the trail is append-only.
- [ ] 9.23.4 Test a reconstruction of one transaction from its events.

#### 9.24 Full end-to-end pilot

- [ ] 9.24.1 Run one real document from a real client through the whole chain, with real approvals.
- [ ] 9.24.2 Record every artefact: document, extraction, draft, review, approval, Site document, confirmation, audit trail.
- [ ] 9.24.3 Record the elapsed time per stage and the human interventions required.
- [ ] 9.24.4 Have the founder and the client's approver sign the pilot result.
- [ ] 9.24.5 Record what the pilot did not prove.

### Dependencies

Workstreams 2, 3 (scoped instances), 5 and 7 (Site and onboarding), 8 (extraction). Blocks 10 to 17, 18, 19.

### Expected deliverables

1. An executable WF-01 with registered executors.
2. A working chain from document to confirmed posting.
3. An approval gate that cannot be bypassed.
4. A reconstructable audit trail per transaction.
5. A signed pilot record.

### Acceptance criteria

- [ ] One real transaction is posted to a real Site and confirmed from that Site.
- [ ] No step in the chain can be skipped without failing a test.
- [ ] The producing agent cannot approve its own journal.
- [ ] A posting without an approval is impossible.
- [ ] A retried step creates no duplicate.
- [ ] The full chain is reconstructable from audit events.
- [ ] The pilot's human interventions are listed, and each one is either automated or accepted.

### Required testing

- [ ] Unit tests per agent contract and per validation rule.
- [ ] Integration tests from extraction to Site confirmation against a real Site.
- [ ] Idempotency and failure-recovery tests.
- [ ] Segregation-of-duties tests.
- [ ] The pilot itself, with its evidence bundle.

### Evidence of completion

The pilot record with the Site's document name, the approval reference, the confirmation retrieved from the Site, and the audit reconstruction. Without a Site document name, this workstream is not complete.

### Deferred decisions

- Which transaction types the first client actually sends (FD-18), which narrows 9.2.
- Whether the client's approver or the founder approves routine postings in the pilot (FD-22).

---

## 10. Build Accounts Payable

### Objective

Run the procure-to-pay side of a client's books: ingest invoices, match them, prepare them, review them, get approval, post them, and report what is owed and when.

### Existing implementation status

`Missing`. There is no invoice object, no supplier matching beyond extraction, no purchase order or goods receipt matching, no aging, no payment proposal and no AP workflow. The AP unit's roles exist in the workforce specification (FO-07 onwards); nothing executes them.

### Detailed checklist

#### 10.1 AP workflow

- [ ] 10.1.1 Transcribe WF-02 from `docs/service-delivery-blueprint.md` Part 4 into a workflow definition with steps and owners.
- [ ] 10.1.2 Define the trigger, the inputs and the SLA.
- [ ] 10.1.3 Map each step to its role and to the existing task types.
- [ ] 10.1.4 Register the executors.
- [ ] 10.1.5 Record the exception paths and the escalation.
- [ ] 10.1.6 Record the output each WF-02 step produces and the condition that makes each step successful.

#### 10.2 AP invoice data model

- [ ] 10.2.1 Define the AP invoice record: supplier, reference, dates, currency, lines, tax, totals, status.
- [ ] 10.2.2 Link it to the document version, extraction and validation.
- [ ] 10.2.3 Link it to the Site's purchase invoice once created.
- [ ] 10.2.4 Define the status machine from received to paid.
- [ ] 10.2.5 Record the model and its migration.

#### 10.3 Supplier matching

- [ ] 10.3.1 Match by tax identifier first, then by exact name, then by fuzzy name with review.
- [ ] 10.3.2 Record the match and its confidence.
- [ ] 10.3.3 Route an unmatched supplier to a human decision with a proposal, never an automatic creation.
- [ ] 10.3.4 Test a supplier with a changed name and a supplier with a shared tax identifier.
- [ ] 10.3.5 Refuse a supplier the Site records as disabled or blocked, and route it to review with the Site's status shown.

#### 10.4 Invoice extraction and validation

- [ ] 10.4.1 Use the workstream 8 pipeline, not a second extractor.
- [ ] 10.4.2 Validate the invoice number, date, totals and tax arithmetic.
- [ ] 10.4.3 Validate the invoice against the client's approved supplier list.
- [ ] 10.4.4 Record every validation result as evidence.

#### 10.5 Duplicate detection

- [ ] 10.5.1 Detect duplicates by supplier plus reference, by checksum and by amount plus date.
- [ ] 10.5.2 Refuse a duplicate posting and record the decision.
- [ ] 10.5.3 Test the re-sent invoice and the credit note that looks like one.
- [ ] 10.5.4 Compare the currency as part of the duplicate key, so the same amount in two currencies is not treated as a duplicate.

#### 10.6 Purchase order matching

- [ ] 10.6.1 Capture or retrieve purchase orders where the client uses them.
- [ ] 10.6.2 Match invoice lines to order lines.
- [ ] 10.6.3 Record the match state (matched, partial, unmatched).
- [ ] 10.6.4 Refuse a three-way match failure without an approved exception.

#### 10.7 Goods receipt matching

- [ ] 10.7.1 Capture or retrieve goods receipts where the client uses them.
- [ ] 10.7.2 Match received quantities to invoiced quantities.
- [ ] 10.7.3 Record the difference and its resolution.
- [ ] 10.7.4 Test a partial receipt and an over-invoice.

#### 10.8 Price and quantity variances

- [ ] 10.8.1 Define the tolerance per client and per category.
- [ ] 10.8.2 Compute the variance and route it for approval when outside tolerance.
- [ ] 10.8.3 Record the approver and the reason.
- [ ] 10.8.4 Test inside and outside tolerance.
- [ ] 10.8.5 Compare each period's aging and obligations against the previous period and record the movements by supplier.

#### 10.9 AP accounting preparation

- [ ] 10.9.1 Prepare the journal for the invoice using the client's accounts, tax and dimensions.
- [ ] 10.9.2 Route it through the WF-01 review and approval path rather than a parallel one.
- [ ] 10.9.3 Record the draft and its evidence.
- [ ] 10.9.4 Test an invoice with a discount, a withholding tax and a foreign currency.

#### 10.10 Vendor reconciliation

- [ ] 10.10.1 Compare the client's supplier statement against the Site's ledger.
- [ ] 10.10.2 Record the differences and their causes.
- [ ] 10.10.3 Produce a reconciliation statement for review.
- [ ] 10.10.4 Test a statement with a missing invoice and a duplicate payment.

#### 10.11 AP aging

- [ ] 10.11.1 Compute aging buckets from the Site's data, not from platform records.
- [ ] 10.11.2 Record the retrieval time and the source.
- [ ] 10.11.3 Produce the aging report for the client.
- [ ] 10.11.4 Test the aging boundary cases (due today, overdue by one day).

#### 10.12 Upcoming obligations

- [ ] 10.12.1 Produce the list of amounts due in the next period, by supplier and date.
- [ ] 10.12.2 Distinguish approved, unapproved and disputed items.
- [ ] 10.12.3 Record the source and the as-of time.

#### 10.13 Payment proposals

- [ ] 10.13.1 Propose a payment run from approved, due items.
- [ ] 10.13.2 Record the proposal, its approver and its constraints (cash position, terms).
- [ ] 10.13.3 Refuse a proposal that includes an unapproved item.
- [ ] 10.13.4 Test a proposal that exceeds available cash.

#### 10.14 Independent review

- [ ] 10.14.1 Define RC-02's AP review checklist.
- [ ] 10.14.2 Prove the reviewer is independent of the preparer.
- [ ] 10.14.3 Record the review decision and its evidence.

#### 10.15 Payment approval restrictions

- [ ] 10.15.1 Prove the platform cannot execute a payment, and that `execute_payment` remains a refusal.
- [ ] 10.15.2 Prove a payment entry on the Site requires a human-approved instruction.
- [ ] 10.15.3 Record the boundary: the platform records and prepares, the client's bank executes.
- [ ] 10.15.4 Test an attempt to change a supplier's bank details and prove it needs an approval.

#### 10.16 ERPNext integration

- [ ] 10.16.1 Create the purchase invoice draft on the Site through the adapter.
- [ ] 10.16.2 Post it only through the approved path.
- [ ] 10.16.3 Retrieve its status and store the confirmation.
- [ ] 10.16.4 Test the full AP cycle against a real Site.

#### 10.17 Functional tests

- [ ] 10.17.1 Build a test set of AP scenarios: simple, with tax, with discount, duplicate, unmatched, disputed.
- [ ] 10.17.2 Run each against a real Site and record the result.
- [ ] 10.17.3 Record the exceptions raised and their resolution.

### Dependencies

Workstream 9 (the posting path and approvals). Blocks 12, 13, 15.

### Expected deliverables

1. An executable WF-02.
2. An AP invoice model with matching, duplication and variance handling.
3. Aging, obligations and payment proposals from Site data.
4. A vendor reconciliation output.
5. A tested AP cycle against a real Site.

### Acceptance criteria

- [ ] A supplier invoice goes from document to posted purchase invoice without manual data entry.
- [ ] A duplicate invoice cannot be posted twice.
- [ ] A three-way match failure blocks the posting until approved.
- [ ] Aging and obligations come from the Site with a recorded retrieval time.
- [ ] No payment is executed by the platform, proven by test.

### Required testing

- [ ] The scenario set in 10.17.
- [ ] Matching and tolerance tests.
- [ ] Duplicate refusal test.
- [ ] Approval and segregation tests.

### Evidence of completion

The posted purchase invoice on the Site, the aging report with its source timestamp, and the scenario results.

### Deferred decisions

- Whether purchase orders and goods receipts are in scope for the first client (FD-23).
- Whether payment proposals ever become payment instructions (a founder decision, and a regulatory one).

---

## 11. Build Accounts Receivable

### Objective

Run the order-to-cash side: prepare customer invoices, recognise revenue correctly, apply cash, chase what is overdue, and report what is owed to the client.

### Existing implementation status

`Missing`. No invoice object, no revenue recognition, no cash application, no aging, no collections workflow.

### Detailed checklist

#### 11.1 AR workflow

- [ ] 11.1.1 Transcribe WF-03 from `docs/service-delivery-blueprint.md` Part 5 into a workflow definition.
- [ ] 11.1.2 Define trigger, inputs, SLA and owners.
- [ ] 11.1.3 Register the executors.
- [ ] 11.1.4 Record the exception paths.
- [ ] 11.1.5 Record the output each WF-03 step produces and the condition that makes each step successful.

#### 11.2 Customer invoice preparation

- [ ] 11.2.1 Define the sales invoice record and its evidence.
- [ ] 11.2.2 Prepare the invoice from the client's contract, sales data or instruction.
- [ ] 11.2.3 Validate the customer, currency, tax and payment terms.
- [ ] 11.2.4 Record the preparation as a draft with its source.
- [ ] 11.2.5 Require delivery evidence (goods receipt, timesheet or the client's acceptance) before an invoice that bills on delivery, and record it on the invoice.

#### 11.3 Customer matching

- [ ] 11.3.1 Match by tax identifier, then name, with review on ambiguity.
- [ ] 11.3.2 Refuse to create a customer automatically without an approval.
- [ ] 11.3.3 Test a customer with multiple billing entities.
- [ ] 11.3.4 Refuse a customer the Site records as disabled or blocked, and route it to review with the Site's status shown.

#### 11.4 Contract and sales data

- [ ] 11.4.1 Capture the contract terms that drive billing: amount, frequency, milestones, escalation.
- [ ] 11.4.2 Capture the sales data source where the client provides one.
- [ ] 11.4.3 Record which source drives each invoice.
- [ ] 11.4.4 Test a milestone invoice and a recurring invoice.

#### 11.5 Revenue accounting

- [ ] 11.5.1 Apply the client's revenue recognition policy per invoice line.
- [ ] 11.5.2 Record the recognised and deferred amounts.
- [ ] 11.5.3 Test a service delivered over time and a one-off delivery.
- [ ] 11.5.4 Record accrued revenue for a service delivered but not yet invoiced, and reverse it when the invoice is raised.
- [ ] 11.5.5 Route a non-standard recognition treatment to a specialist review and record the decision.

#### 11.6 Deferred revenue

- [ ] 11.6.1 Compute the deferred balance per invoice.
- [ ] 11.6.2 Post the recognition entries through the approved path.
- [ ] 11.6.3 Reconcile the deferred balance to the Site's ledger.
- [ ] 11.6.4 Test a partial-period recognition.

#### 11.7 Cash application

- [ ] 11.7.1 Match receipts to invoices by reference, amount and date.
- [ ] 11.7.2 Record the match confidence and the applied amount.
- [ ] 11.7.3 Route an unmatched receipt to a human decision.
- [ ] 11.7.4 Test a single receipt against several invoices.

#### 11.8 Receipt matching

- [ ] 11.8.1 Use the bank statement data from workstream 12 rather than a separate feed.
- [ ] 11.8.2 Record the matched pair and the evidence.
- [ ] 11.8.3 Test a receipt that arrives before the invoice.

#### 11.9 Unapplied cash

- [ ] 11.9.1 Track receipts that match nothing.
- [ ] 11.9.2 Age them and escalate at a defined threshold.
- [ ] 11.9.3 Record the resolution when one is found.

#### 11.10 Short payments

- [ ] 11.10.1 Detect a receipt below the invoice amount.
- [ ] 11.10.2 Classify the shortfall (discount, withholding, dispute, error).
- [ ] 11.10.3 Route it for a decision and record it.
- [ ] 11.10.4 Test each classification.

#### 11.11 Customer reconciliation

- [ ] 11.11.1 Compare the customer's statement against the Site's ledger.
- [ ] 11.11.2 Record the differences and their causes.
- [ ] 11.11.3 Produce the reconciliation for review.

#### 11.12 AR aging

- [ ] 11.12.1 Compute aging from the Site's data with a recorded retrieval time.
- [ ] 11.12.2 Produce the aging report for the client.
- [ ] 11.12.3 Test the boundary cases.
- [ ] 11.12.4 Compare each period's aging against the previous period and record the movements by customer.

#### 11.13 Collection follow-up

- [ ] 11.13.1 Define the follow-up sequence and its triggers.
- [ ] 11.13.2 Draft the communication for approval; never send without one.
- [ ] 11.13.3 Record the follow-up and its outcome.
- [ ] 11.13.4 Test the sequence on an overdue invoice.
- [ ] 11.13.5 Define the client's credit policy (limits, terms, holds) and refuse an invoice that exceeds a limit without an approval.

#### 11.14 Authorised customer communications

- [ ] 11.14.1 Define who may authorise a message to a client's customer, and in what tone and language.
- [ ] 11.14.2 Require the client's approval of the words before any send.
- [ ] 11.14.3 Record every send with its approval reference.
- [ ] 11.14.4 Test that an unapproved draft cannot be sent.

#### 11.15 Invoice review and approval

- [ ] 11.15.1 Route every invoice through independent review.
- [ ] 11.15.2 Route it through the client's approval matrix.
- [ ] 11.15.3 Record both decisions.

#### 11.16 ERPNext integration

- [ ] 11.16.1 Create the sales invoice draft on the Site.
- [ ] 11.16.2 Post it through the approved path.
- [ ] 11.16.3 Record the payment entries from cash application.
- [ ] 11.16.4 Test the full cycle against a real Site.

#### 11.17 Functional tests

- [ ] 11.17.1 Build the AR scenario set: recurring, milestone, credit note, short payment, unapplied cash.
- [ ] 11.17.2 Run each against a real Site and record the result.

### Dependencies

Workstream 9. Blocks 12, 13, 15.

### Expected deliverables

1. An executable WF-03.
2. A sales invoice model with revenue recognition and deferred revenue.
3. Cash application and aging from Site data.
4. An approved-communication path for collections.
5. A tested AR cycle.

### Acceptance criteria

- [ ] A customer invoice is prepared, reviewed, approved and posted with no manual data entry.
- [ ] Cash application matches a receipt to an invoice or records why it could not.
- [ ] Deferred revenue reconciles to the ledger.
- [ ] No customer communication is sent without the client's approval.
- [ ] Aging comes from the Site with a recorded retrieval time.

### Required testing

- [ ] The scenario set in 11.17.
- [ ] Revenue recognition tests including partial periods.
- [ ] Cash application and short-payment tests.
- [ ] Communication-approval test.

### Evidence of completion

The posted sales invoice, the cash application record, the aging report with its source time, and the approved communication record.

### Deferred decisions

- Whether the platform ever sends customer correspondence directly (FD-24).
- Which revenue recognition standard applies per client (an onboarding input, not a platform default).

---

## 12. Build Bank Reconciliation and GL Operations

### Objective

Bring bank activity into the books accurately, reconcile it, and run the routine GL operations that keep the ledger correct between closes.

### Existing implementation status

`Partially implemented`. `finance.reconciliation_runs` and `reconciliation_items` exist with unmatched items kept and a completion endpoint; `backend/app/integrations/banking/statements.py` parses CSV statements; `backend/tests/test_banking_statements.py` covers the API. Missing: any feed, a matching engine, confidence, difference analysis, independent reconciliation review, accruals, prepayments, fixed assets, depreciation, intercompany, trial balance retrieval and adjusting journals.

### Detailed checklist

#### 12.1 Bank statement import

- [ ] 12.1.1 Define the supported statement formats and a parser per format.
- [ ] 12.1.2 Import through the existing statement module rather than a second path.
- [ ] 12.1.3 Record the file, its checksum, the account and the period imported.
- [ ] 12.1.4 Detect a re-imported statement and refuse to double-count.
- [ ] 12.1.5 Test a malformed file and a file with a different column order.

#### 12.2 CSV and Excel support

- [ ] 12.2.1 Define the column mapping per client and per bank.
- [ ] 12.2.2 Support Excel in addition to CSV.
- [ ] 12.2.3 Handle locale number and date formats, including Arabic-Indic digits.
- [ ] 12.2.4 Test each bank format the first client uses.

#### 12.3 Data normalisation

- [ ] 12.3.1 Normalise dates, amounts, signs, currencies and descriptions.
- [ ] 12.3.2 De-duplicate lines within a statement and across statements.
- [ ] 12.3.3 Record the normalisation applied to each line.
- [ ] 12.3.4 Test a statement with credit and debit columns swapped.

#### 12.4 Transaction matching

- [ ] 12.4.1 Match bank lines to ledger entries by amount, date window, reference and counterparty.
- [ ] 12.4.2 Support one-to-many and many-to-one matching.
- [ ] 12.4.3 Record the match and its evidence.
- [ ] 12.4.4 Test a batch payment covering several invoices.

#### 12.5 Match confidence

- [ ] 12.5.1 Score each candidate match.
- [ ] 12.5.2 Route low-confidence matches to review.
- [ ] 12.5.3 Record the threshold and its effect.
- [ ] 12.5.4 Test the boundary cases.

#### 12.6 Unmatched transactions

- [ ] 12.6.1 Keep unmatched lines visible with their age.
- [ ] 12.6.2 Require a decision for each: create an entry, match later, or escalate.
- [ ] 12.6.3 Record the decision and its owner.
- [ ] 12.6.4 Test an aged unmatched line and its escalation.

#### 12.7 Difference analysis

- [ ] 12.7.1 Compare the statement's closing balance with the ledger's bank balance.
- [ ] 12.7.2 Explain the difference by category (timing, error, missing entry, bank charge).
- [ ] 12.7.3 Produce the reconciliation statement.
- [ ] 12.7.4 Test a reconciliation that does not balance and prove it cannot be closed.

#### 12.8 Bank reconciliation preparation

- [ ] 12.8.1 Prepare the reconciliation for a period and account.
- [ ] 12.8.2 Attach the evidence: statement, matches, decisions.
- [ ] 12.8.3 Record the preparer and the time.

#### 12.9 Independent reconciliation review

- [ ] 12.9.1 Define RC-03's review checklist.
- [ ] 12.9.2 Prove the reviewer is independent.
- [ ] 12.9.3 Record the decision and the evidence.
- [ ] 12.9.4 Test that an unreviewed reconciliation cannot be closed.

#### 12.10 Accruals

- [ ] 12.10.1 Capture accruals from the client's policy and the period's activity.
- [ ] 12.10.2 Prepare and post the accrual journals through the approved path.
- [ ] 12.10.3 Reverse them in the correct period.
- [ ] 12.10.4 Test an accrual that is partially invoiced next period.

#### 12.11 Prepayments

- [ ] 12.11.1 Capture prepayments and their amortisation schedule.
- [ ] 12.11.2 Post the amortisation entries.
- [ ] 12.11.3 Reconcile the prepayment balance.
- [ ] 12.11.4 Test a prepayment that spans a year end.

#### 12.12 Fixed assets and depreciation

- [ ] 12.12.1 Capture the asset register (7.13) and the depreciation policy.
- [ ] 12.12.2 Compute the period's depreciation.
- [ ] 12.12.3 Post the depreciation journal.
- [ ] 12.12.4 Handle an addition, a disposal and a revaluation.
- [ ] 12.12.5 Reconcile the net book value to the ledger.
- [ ] 12.12.6 Produce the fixed asset report for the client: cost, accumulated depreciation, net book value and the period's movement.
- [ ] 12.12.7 Test depreciation for a full period, an addition and a disposal, and prove the journal reconciles to the register.

#### 12.13 Intercompany reconciliation

- [ ] 12.13.1 Identify intercompany balances across the client's entities.
- [ ] 12.13.2 Reconcile them and record the difference.
- [ ] 12.13.3 Post the elimination or adjustment through the approved path.
- [ ] 12.13.4 Test a one-sided intercompany entry.

#### 12.14 Trial balance retrieval and analysis

- [ ] 12.14.1 Retrieve the trial balance from the Site for a period.
- [ ] 12.14.2 Record the retrieval time and the period.
- [ ] 12.14.3 Analyse it for unusual balances and zero-activity accounts.
- [ ] 12.14.4 Refuse to present a platform-computed trial balance as the client's.
- [ ] 12.14.5 Compare the period's trial balance against the previous period, flag material movements, produce a review schedule per flagged account and raise an exception for anything unexplained.
- [ ] 12.14.6 Test the trial balance analysis on a period with a known unusual balance and a zero-activity account.

#### 12.15 Adjusting journals

- [ ] 12.15.1 Prepare an adjusting journal from an identified issue.
- [ ] 12.15.2 Route it through review and approval.
- [ ] 12.15.3 Post it and confirm.
- [ ] 12.15.4 Record the issue it corrects.

#### 12.16 ERPNext integration

- [ ] 12.16.1 Create and post the journals this workstream produces through the adapter.
- [ ] 12.16.2 Retrieve bank balances and ledger balances from the Site.
- [ ] 12.16.3 Record every external reference.

#### 12.17 End-to-end tests

- [ ] 12.17.1 Build the reconciliation scenario set: exact match, timing difference, missing entry, bank charge, foreign currency.
- [ ] 12.17.2 Run each against a real Site and record the result.
- [ ] 12.17.3 Record the reconciliation statements produced.

### Dependencies

Workstreams 9, 10, 11. Blocks 13, 14.

### Expected deliverables

1. Statement import with normalisation and de-duplication.
2. A matching engine with confidence and an unmatched queue.
3. Reconciliation preparation and independent review.
4. Accruals, prepayments, fixed assets and intercompany operations.
5. Trial balance retrieval with a recorded source.

### Acceptance criteria

- [ ] A month's bank statement is imported, matched and reconciled without manual entry for the matched majority.
- [ ] A reconciliation cannot close with an unexplained difference.
- [ ] Depreciation and amortisation post correctly and reconcile.
- [ ] Every balance shown to a client has a Site retrieval timestamp.
- [ ] An unmatched line is visible, aged and owned.

### Required testing

- [ ] The scenario set in 12.17.
- [ ] Balance and reconciliation tests.
- [ ] Intercompany one-sided test.
- [ ] Re-import refusal test.

### Evidence of completion

The reconciliation statement, the matched and unmatched records, the posted journals with Site references, and the trial balance retrieval record.

### Deferred decisions

- Whether bank feeds are added before file import is proven (FD-25).
- Which accrual and depreciation policies are defaults versus client-specific.

---

## 13. Build Month-End and Year-End Closing

### Objective

Close a period on a schedule, with every required step evidenced, reviewed, approved and locked, so the numbers a client sees are final and reproducible.

### Existing implementation status

`Missing`. `finance.closing_periods` is a model with no workflow, no checklist, no calendar, no lock control and no closing reports. Period closing on a Site is an ERPNext capability that the platform must drive, not duplicate.

### Detailed checklist

#### 13.1 Monthly and yearly closing workflows

- [ ] 13.1.1 Transcribe WF-06 from the service delivery blueprint into a workflow definition for both month-end and year-end.
- [ ] 13.1.2 Define the steps, owners, inputs and outputs per close type.
- [ ] 13.1.3 Register the executors.
- [ ] 13.1.4 Define the difference between a month-end close and a year-end close explicitly.

#### 13.2 Closing calendar

- [ ] 13.2.1 Define the close calendar per client from the engagement terms.
- [ ] 13.2.2 Publish the calendar to the client in the portal.
- [ ] 13.2.3 Notify the client of the inputs needed and their deadlines.
- [ ] 13.2.4 Track the calendar against actual completion and record slippage.

#### 13.3 Closing checklist

- [ ] 13.3.1 Define the checklist items per close, with the evidence each requires.
- [ ] 13.3.2 Make each item owner-assigned and time-stamped.
- [ ] 13.3.3 Refuse to close with an open checklist item unless an approved exception exists.
- [ ] 13.3.4 Record the checklist as the close's evidence bundle.

#### 13.4 Transaction completeness

- [ ] 13.4.1 Define the completeness checks: documents received against expected volume, unposted items, unapplied cash.
- [ ] 13.4.2 Run them and record the result.
- [ ] 13.4.3 Route an incomplete close to the client with a specific list of what is missing.
- [ ] 13.4.4 List every manual journal posted in the period with its author and evidence, and require a review before the close proceeds.

#### 13.5 Bank and subledger reconciliations

- [ ] 13.5.1 Require every bank account reconciled before close.
- [ ] 13.5.2 Require AP and AR subledgers reconciled to the control accounts.
- [ ] 13.5.3 Record each reconciliation's review.
- [ ] 13.5.4 Refuse a close with an unreconciled account.
- [ ] 13.5.5 Require every clearing and suspense account reconciled to zero or explained before close.

#### 13.6 Accruals, prepayments and fixed assets

- [ ] 13.6.1 Require the period's accruals, prepayment amortisation and depreciation to be posted.
- [ ] 13.6.2 Record each posting with its evidence.
- [ ] 13.6.3 Verify the balances against the policy.
- [ ] 13.6.4 Review the client's inventory and work-in-progress balances at close against the client's valuation policy where the client holds stock, and record the review.

#### 13.7 Intercompany balances

- [ ] 13.7.1 Require intercompany balances reconciled for multi-entity clients.
- [ ] 13.7.2 Record the eliminations.
- [ ] 13.7.3 Refuse a close with a one-sided intercompany balance.

#### 13.8 Trial balance review

- [ ] 13.8.1 Retrieve the trial balance at close and record the retrieval time.
- [ ] 13.8.2 Review unusual balances, new accounts and zero-activity accounts.
- [ ] 13.8.3 Record the review's findings.
- [ ] 13.8.4 Compare the period's trial balance against the previous period and flag material movements.

#### 13.9 Adjusting journals

- [ ] 13.9.1 Prepare the adjustments the review identifies.
- [ ] 13.9.2 Route them through review and approval.
- [ ] 13.9.3 Post and confirm them.
- [ ] 13.9.4 Re-retrieve the trial balance after adjustments.

#### 13.10 Closing exceptions

- [ ] 13.10.1 Define the exception categories that block a close.
- [ ] 13.10.2 Require a resolution or an approved deferral per exception.
- [ ] 13.10.3 Record the decision and its owner.

#### 13.11 Quality review

- [ ] 13.11.1 Define RC-01 and RC-02's close review.
- [ ] 13.11.2 Prove reviewer independence.
- [ ] 13.11.3 Record the review's conclusion and its evidence.

#### 13.12 Approval

- [ ] 13.12.1 Route the close for the approvals the client's matrix requires.
- [ ] 13.12.2 Bind the approval to the closed figures' hash.
- [ ] 13.12.3 Record the approval and its conditions.

#### 13.13 ERPNext period closing

- [ ] 13.13.1 Drive the Site's period closing through the adapter, not by hand.
- [ ] 13.13.2 Record the Site's response and its period status.
- [ ] 13.13.3 Verify the period is closed by reading it back.

#### 13.14 Period lock controls

- [ ] 13.14.1 Refuse any posting into a closed period, in the platform and on the Site.
- [ ] 13.14.2 Define the reopening procedure and who may authorise it.
- [ ] 13.14.3 Record every reopen with its reason and approver.
- [ ] 13.14.4 Test the posting refusal and the reopen path.

#### 13.15 Closing reports

- [ ] 13.15.1 Produce the close pack: trial balance, reconciliations, adjustments, statements.
- [ ] 13.15.2 Record the pack's contents and their sources.
- [ ] 13.15.3 Deliver the pack to the client through workstream 14's path.

#### 13.16 Evidence archiving

- [ ] 13.16.1 Archive the close's evidence bundle immutably.
- [ ] 13.16.2 Record the archive location and the retention period.
- [ ] 13.16.3 Prove the archive is retrievable for an audit.

### Dependencies

Workstreams 10, 11, 12. Blocks 14.

### Expected deliverables

1. A close workflow with a calendar and a checklist.
2. Completeness, reconciliation and review gates that cannot be skipped.
3. Site period closing driven through the adapter, with a verified read-back.
4. An immutable close pack.

### Acceptance criteria

- [ ] One real period is closed end to end on a real Site, with the checklist fully evidenced.
- [ ] A close is impossible with an unreconciled bank account or an open blocking exception.
- [ ] The Site's period is verified closed by read-back.
- [ ] The close pack is archived and retrievable.
- [ ] Reopening a period requires an approval and is audited.

### Required testing

- [ ] A full close rehearsal on a non-customer Site.
- [ ] Refusal tests for each blocking condition.
- [ ] Period-lock test: posting into a closed period is refused.
- [ ] Archive retrieval test.

### Evidence of completion

The closed period on the Site with its read-back, the checklist with evidence per line, the approvals, and the archived pack.

### Deferred decisions

- The close calendar for the first client (an engagement input).
- Whether the platform ever reopens a closed period itself (FD-26).

---

## 14. Build Financial and Management Reporting

### Objective

Produce the statements and management reports a client's package promises, from the Site's data, with review, approval, versioning and delivery, and with every figure traceable.

### Existing implementation status

`Partially implemented`. `reporting.reporting_runs` exists with `review_status` and `publication_status` exposed as `review_status` and `publication_status` in the API; release requires an approved request; `backend/tests/test_reporting.py` covers the state machine. Missing: report definitions, rendering to PDF or Excel, delivery to a client, delivery tracking, comparatives, ratios, commentary, and supporting schedules. The portal shows a released report; nothing sends one.

### Detailed checklist

#### 14.1 Reporting requirements by service package

- [ ] 14.1.1 Map each package to the reports it promises, with frequency and deadline.
- [ ] 14.1.2 Record which reports are standard and which are add-ons.
- [ ] 14.1.3 Record the client's specific requirements at onboarding.
- [ ] 14.1.4 Refuse to produce a report outside the contracted package.

#### 14.2 Data source definitions

- [ ] 14.2.1 Define the source of every report line: Site trial balance, Site ledger, platform evidence.
- [ ] 14.2.2 Record the retrieval time per report.
- [ ] 14.2.3 Forbid a computed figure with no source.
- [ ] 14.2.4 Test a report generated after a period change and prove the source is the closed period.

#### 14.3 Balance Sheet

- [ ] 14.3.1 Define the mapping from the chart of accounts to balance sheet lines.
- [ ] 14.3.2 Generate the statement from Site data.
- [ ] 14.3.3 Verify it balances and ties to the trial balance.
- [ ] 14.3.4 Test with a multi-entity client.

#### 14.4 Income Statement

- [ ] 14.4.1 Define the line mapping and the presentation order.
- [ ] 14.4.2 Generate from Site data for the period.
- [ ] 14.4.3 Verify against the trial balance movement.
- [ ] 14.4.4 Test a period with a prior-period adjustment.

#### 14.5 Cash Flow Statement

- [ ] 14.5.1 Choose the method (direct or indirect) per client and record it.
- [ ] 14.5.2 Generate from Site data and bank movements.
- [ ] 14.5.3 Reconcile the closing cash to the balance sheet.
- [ ] 14.5.4 Test the reconciliation.

#### 14.6 Statement of Changes in Equity

- [ ] 14.6.1 Define the equity movements to report.
- [ ] 14.6.2 Generate and reconcile to the balance sheet.
- [ ] 14.6.3 Test a period with a dividend and a revaluation.

#### 14.7 Comparative financial statements

- [ ] 14.7.1 Support prior-period and prior-year comparatives from Site data or the captured history.
- [ ] 14.7.2 Record which comparatives are Site-sourced and which are referenced.
- [ ] 14.7.3 Test a comparative where the prior period is not in the Site.

#### 14.8 Financial ratios

- [ ] 14.8.1 Define the ratio set and their formulas.
- [ ] 14.8.2 Compute from the statements, not from separate queries.
- [ ] 14.8.3 Record the definition version used.
- [ ] 14.8.4 Test a ratio at a zero-denominator boundary.

#### 14.9 KPIs

- [ ] 14.9.1 Define the KPI set per package.
- [ ] 14.9.2 Record each KPI's source and formula.
- [ ] 14.9.3 Test the KPI against a hand-computed value.

#### 14.10 Management accounts

- [ ] 14.10.1 Define the management pack: P&L by dimension, cash, AR/AP, commentary.
- [ ] 14.10.2 Generate it from Site data.
- [ ] 14.10.3 Include the variance against budget where FP&A provides one.

#### 14.11 Financial commentary

- [ ] 14.11.1 Define what commentary the agent writes and what it must never assert without data.
- [ ] 14.11.2 Require every claim in the commentary to cite the figure it refers to.
- [ ] 14.11.3 Route the commentary through review.
- [ ] 14.11.4 Test that a claim with no supporting figure is refused.

#### 14.12 Supporting schedules

- [ ] 14.12.1 Define the schedules a report needs (fixed assets, debt, tax, related parties).
- [ ] 14.12.2 Generate them from evidence and Site data.
- [ ] 14.12.3 Reconcile each schedule to the statement line it supports.

#### 14.13 Trial balance reconciliation

- [ ] 14.13.1 Reconcile every statement to the trial balance it came from.
- [ ] 14.13.2 Record the reconciliation as part of the report's evidence.
- [ ] 14.13.3 Refuse to release a report that does not reconcile.

#### 14.14 Independent report review

- [ ] 14.14.1 Define RC-04's review checklist for statements.
- [ ] 14.14.2 Prove reviewer independence.
- [ ] 14.14.3 Record the decision with its evidence.

#### 14.15 PDF generation

- [ ] 14.15.1 Render the statements to PDF with the client's branding and the correct language.
- [ ] 14.15.2 Record the renderer, the template version and the output hash.
- [ ] 14.15.3 Test Arabic rendering, including right-to-left tables and numerals.

#### 14.16 Excel generation

- [ ] 14.16.1 Export the statements and schedules to Excel with live formulas where useful.
- [ ] 14.16.2 Record the template version and the output hash.
- [ ] 14.16.3 Test that the Excel figures match the PDF and the Site.

#### 14.17 Report versioning

- [ ] 14.17.1 Version every report and keep prior versions retrievable.
- [ ] 14.17.2 Record what changed between versions and why.
- [ ] 14.17.3 Refuse to overwrite a released report.

#### 14.18 Approval and publication

- [ ] 14.18.1 Route the report for review and approval.
- [ ] 14.18.2 Bind the approval to the rendered artefact's hash.
- [ ] 14.18.3 Record publication with its time and actor.

#### 14.19 Client delivery

- [ ] 14.19.1 Implement delivery: portal publication, email, or both, per the client's preference.
- [ ] 14.19.2 Record delivery state, time, channel and reference.
- [ ] 14.19.3 Record client receipt where the channel supports it.
- [ ] 14.19.4 Test a failed delivery and its retry.

#### 14.20 Functional tests

- [ ] 14.20.1 Build a reporting scenario set: single entity, multi-entity, foreign currency, prior-period adjustment.
- [ ] 14.20.2 Run each against a real Site and record the output.
- [ ] 14.20.3 Record every figure's trace to its source.

### Dependencies

Workstreams 9, 12, 13. Blocks 15, 16, 21.

### Expected deliverables

1. Report definitions per package with line mappings.
2. Statement generation from Site data, reconciled to the trial balance.
3. PDF and Excel rendering, including Arabic.
4. Review, approval, versioning and delivery with tracking.

### Acceptance criteria

- [ ] A client's monthly pack is generated from a closed period, reviewed, approved and delivered.
- [ ] Every figure traces to a Site retrieval and a trial balance line.
- [ ] A report that does not reconcile cannot be released.
- [ ] Arabic rendering is correct and reviewed by a reader of Arabic.
- [ ] Delivery is tracked, including failure.

### Required testing

- [ ] The scenario set in 14.20.
- [ ] Reconciliation refusals.
- [ ] Rendering comparison across PDF, Excel and Site.
- [ ] Delivery failure and retry.

### Evidence of completion

The rendered pack, the reconciliation record, the approval, the delivery record, and the client's receipt where available.

### Deferred decisions

- Which delivery channel the first client wants (an engagement input).
- Whether commentary is agent-written for v1 or template-driven (FD-27).

---

## 15. Build Treasury and Cash Management

### Objective

Tell a client where its cash is, where it will be, and where the gaps are, from real bank and ledger data, without ever moving money.

### Existing implementation status

`Missing`. No cash position, no forecast, no multi-currency balance view, no liquidity analysis, no scenario analysis. Bank statement data exists only as imported files (workstream 12).

### Detailed checklist

#### 15.1 Bank and cash data sources

- [ ] 15.1.1 Define the sources: bank statements, Site ledger, client-provided forecasts.
- [ ] 15.1.2 Record the freshness requirement per source.
- [ ] 15.1.3 Record the accounts covered and the ones excluded.
- [ ] 15.1.4 Test a report generated from a stale source and prove it says so.

#### 15.2 Cash position

- [ ] 15.2.1 Compute the position per account and per currency from the latest statement and the ledger.
- [ ] 15.2.2 Record the as-of time and the source per account.
- [ ] 15.2.3 Present the position with its staleness.
- [ ] 15.2.4 Test a position where the statement is older than the ledger.
- [ ] 15.2.5 Group the cash position by legal entity where the client has more than one, and record the entity on every account.
- [ ] 15.2.6 Record restricted or blocked cash separately from available cash, per account.

#### 15.3 Multi-currency balances

- [ ] 15.3.1 Report balances in the account currency and the functional currency.
- [ ] 15.3.2 Use the Site's rates and record the rate date.
- [ ] 15.3.3 Test a rate change between statement and report.

#### 15.4 Cash flow forecasting

- [ ] 15.4.1 Define the forecast horizon per package.
- [ ] 15.4.2 Build the forecast from receivables, payables and known commitments.
- [ ] 15.4.3 Record the assumptions and their source.
- [ ] 15.4.4 Test the forecast against the following month's actuals.

#### 15.5 Expected receipts

- [ ] 15.5.1 Derive expected receipts from AR aging and payment terms.
- [ ] 15.5.2 Record the confidence per receipt.
- [ ] 15.5.3 Test a receipt that is disputed and should not be counted.

#### 15.6 Upcoming payments

- [ ] 15.6.1 Derive upcoming payments from AP aging and approved proposals.
- [ ] 15.6.2 Distinguish approved from unapproved obligations.
- [ ] 15.6.3 Test a payment that is due before cash arrives.

#### 15.7 Liquidity analysis

- [ ] 15.7.1 Compute the liquidity position over the horizon.
- [ ] 15.7.2 Identify the minimum cash point and its date.
- [ ] 15.7.3 Record the analysis's assumptions.

#### 15.8 Cash shortfall detection

- [ ] 15.8.1 Define the shortfall threshold per client.
- [ ] 15.8.2 Detect and escalate a projected shortfall.
- [ ] 15.8.3 Record the escalation and the client's response.
- [ ] 15.8.4 Test a shortfall that appears only under a delayed receipt.
- [ ] 15.8.5 Produce the recommended actions for a projected shortfall (timing, collections, facilities) and record the client's decision.

#### 15.9 Scenario analysis

- [ ] 15.9.1 Support scenarios: delayed receipts, early payments, currency movement.
- [ ] 15.9.2 Record each scenario's assumptions and output.
- [ ] 15.9.3 Present scenarios side by side with the base case.
- [ ] 15.9.4 Support a scenario that changes the expense and revenue base, not only the timing of receipts and payments.

#### 15.10 Treasury reporting

- [ ] 15.10.1 Produce the treasury report for the client's package.
- [ ] 15.10.2 Route it through review.
- [ ] 15.10.3 Deliver it through workstream 14's path.

#### 15.11 Independent review

- [ ] 15.11.1 Define the treasury review checklist.
- [ ] 15.11.2 Prove reviewer independence.
- [ ] 15.11.3 Record the review decision.

#### 15.12 Restrictions on bank execution

- [ ] 15.12.1 Prove the platform holds no bank credential that can move money.
- [ ] 15.12.2 Prove no agent can initiate a transfer.
- [ ] 15.12.3 Record the boundary in the client agreement and in the portal.
- [ ] 15.12.4 Test an attempted transfer initiation and prove it is refused and audited.

### Dependencies

Workstreams 10, 11, 12. Blocks 16, 21.

### Expected deliverables

1. A cash position with source and staleness per account.
2. A forecast with recorded assumptions.
3. Shortfall detection and escalation.
4. A treasury report delivered through the standard path.

### Acceptance criteria

- [ ] The cash position matches the client's bank statements at the as-of time.
- [ ] The forecast's assumptions are visible and testable.
- [ ] A projected shortfall is detected and escalated.
- [ ] No money movement capability exists in the platform, proven by test.

### Required testing

- [ ] Position accuracy test against a statement.
- [ ] Forecast back-test against actuals.
- [ ] Shortfall detection test.
- [ ] Refusal test for transfer initiation.

### Evidence of completion

The treasury report with its sources, the forecast with assumptions, the escalation record, and the refusal test result.

### Deferred decisions

- Whether bank feeds replace file import for treasury (FD-25).
- Whether the platform ever holds a read-only bank credential (a security decision).

---

## 16. Build Financial Planning and Analysis

### Objective

Give a client a budget, a forecast and a variance analysis that ties to its actual ledger, and profitability views by customer, product, branch and project.

### Existing implementation status

`Missing` for client FP&A. `monitoring.budgets` is agent cost control, not a client budget; there is no budget structure, no template, no forecast, no variance analysis and no profitability view.

### Detailed checklist

#### 16.1 Budget structure

- [ ] 16.1.1 Define the budget dimensions: entity, period, account, cost centre, project.
- [ ] 16.1.2 Define the budget versions (original, revised, approved).
- [ ] 16.1.3 Record who may change a budget and with which approval.
- [ ] 16.1.4 Test a revised budget that keeps the original retrievable.
- [ ] 16.1.5 Add the product or service line as an optional budget dimension where the client budgets by line.

#### 16.2 Budget templates

- [ ] 16.2.1 Build a template per client type, mapped to the chart of accounts.
- [ ] 16.2.2 Support import from the client's spreadsheet.
- [ ] 16.2.3 Validate the import against the chart and the dimensions.
- [ ] 16.2.4 Test an import with an unknown account and with a duplicate line.

#### 16.3 Historical financial data

- [ ] 16.3.1 Use the closed periods from the Site as the baseline.
- [ ] 16.3.2 Record the periods used and their closure state.
- [ ] 16.3.3 Refuse a baseline from an open period.

#### 16.4 Budget assumptions

- [ ] 16.4.1 Capture the assumptions: growth, pricing, headcount, inflation, currency.
- [ ] 16.4.2 Make each assumption a named, editable input.
- [ ] 16.4.3 Record the assumption set version with every budget.
- [ ] 16.4.4 Test a change in one assumption and its effect on the budget.

#### 16.5 Revenue budgets

- [ ] 16.5.1 Build the revenue budget from volume and price assumptions.
- [ ] 16.5.2 Map it to the revenue accounts.
- [ ] 16.5.3 Test a budget with a mix change.

#### 16.6 Expense budgets

- [ ] 16.6.1 Build fixed and variable expense budgets.
- [ ] 16.6.2 Map them to the expense accounts and cost centres.
- [ ] 16.6.3 Test a budget with a step cost mid-year.
- [ ] 16.6.4 Build the capital expenditure budget separately from the operating expense budget, with its own approval.

#### 16.7 Cost centre and project budgets

- [ ] 16.7.1 Build budgets per cost centre and per project.
- [ ] 16.7.2 Reconcile the sum to the entity budget.
- [ ] 16.7.3 Test an allocation that crosses cost centres.

#### 16.8 Budget review and approval

- [ ] 16.8.1 Route the budget for review and approval.
- [ ] 16.8.2 Bind the approval to the budget version's hash.
- [ ] 16.8.3 Record the approval and the effective date.

#### 16.9 Financial forecasting

- [ ] 16.9.1 Build the forecast from actuals plus assumptions, not from the budget alone.
- [ ] 16.9.2 Record the forecast's method and inputs.
- [ ] 16.9.3 Test a forecast revised mid-year.

#### 16.10 Rolling forecasts

- [ ] 16.10.1 Define the rolling horizon and the refresh cadence.
- [ ] 16.10.2 Refresh from the latest closed period.
- [ ] 16.10.3 Record each refresh and its delta.

#### 16.11 Actual versus budget

- [ ] 16.11.1 Compute the variance by account, dimension and period.
- [ ] 16.11.2 Record the source of the actuals and the retrieval time.
- [ ] 16.11.3 Test a variance at a period boundary.

#### 16.12 Actual versus forecast

- [ ] 16.12.1 Compute the variance against the latest forecast.
- [ ] 16.12.2 Record which forecast version was used.

#### 16.13 Variance analysis

- [ ] 16.13.1 Decompose the variance by price, volume and mix where the data allows.
- [ ] 16.13.2 Record the decomposition method.
- [ ] 16.13.3 Require the analysis to state what it cannot explain.

#### 16.14 Profitability by customer

- [ ] 16.14.1 Compute revenue and direct cost per customer.
- [ ] 16.14.2 Record the allocation rules used.
- [ ] 16.14.3 Test a customer with a return and a discount.

#### 16.15 Profitability by product

- [ ] 16.15.1 Compute revenue and cost per product or service line.
- [ ] 16.15.2 Record the allocation rules.
- [ ] 16.15.3 Test a product with shared costs.

#### 16.16 Branch and project profitability

- [ ] 16.16.1 Compute profitability per branch and per project.
- [ ] 16.16.2 Record the allocation basis.
- [ ] 16.16.3 Test a project that spans two periods.

#### 16.17 Scenario analysis

- [ ] 16.17.1 Define the scenarios the client cares about.
- [ ] 16.17.2 Compute each scenario's effect on the statements.
- [ ] 16.17.3 Present the scenarios with their assumptions.

#### 16.18 Management insights

- [ ] 16.18.1 Define the insight set the agent produces (trends, outliers, risks).
- [ ] 16.18.2 Require every insight to cite its figures.
- [ ] 16.18.3 Route insights through review before delivery.

#### 16.19 Evidence and traceability

- [ ] 16.19.1 Record every input, assumption, version and calculation for each output.
- [ ] 16.19.2 Make an output reproducible from its recorded inputs.
- [ ] 16.19.3 Test reproduction of one budget and one variance report.

### Dependencies

Workstreams 14, 15. Blocks 21.

### Expected deliverables

1. A budget model with dimensions, versions and approval.
2. A forecast built from actuals and assumptions.
3. Variance, profitability and scenario outputs.
4. A reproducible evidence trail per output.

### Acceptance criteria

- [ ] A client budget is built, approved and compared against actuals from the Site.
- [ ] Every output is reproducible from its recorded inputs.
- [ ] Profitability views reconcile to the statements.
- [ ] An insight without a cited figure is refused.

### Required testing

- [ ] Reproduction test from recorded inputs.
- [ ] Reconciliation of profitability to the P&L.
- [ ] Scenario consistency tests.

### Evidence of completion

The approved budget, the variance report with its sources, the profitability view with its allocations, and the reproduction record.

### Deferred decisions

- Which allocation method is the default (a professional decision per client).
- Whether FP&A insights are agent-written for v1 (FD-27).

---

## 17. Build Specialized Financial Services

### Objective

Deliver payroll, cost accounting and tax support within the client's contracted scope, with the same review, approval and evidence discipline as the core cycle.

### Existing implementation status

`Missing` for all three. No payroll model, no cost accounting model, no tax module. The roles exist in the workforce specification; nothing executes them.

### Detailed checklist

#### 17.1 Service activation by contracted scope

- [ ] 17.1.1 Record which specialised services each engagement includes.
- [ ] 17.1.2 Refuse a specialised workflow for a client that has not contracted it.
- [ ] 17.1.3 Record the activation and its approver.
- [ ] 17.1.4 Record the system of record and the tools for each specialised service (payroll, cost accounting, tax).

#### 17.2 Payroll: employee master data

- [ ] 17.2.1 Define the employee record: identity, contract, salary structure, bank details, tax identifiers.
- [ ] 17.2.2 Capture it at onboarding and keep it current.
- [ ] 17.2.3 Restrict access to payroll data to the payroll roles only.
- [ ] 17.2.4 Record every read of payroll data in the audit trail.

#### 17.3 Payroll: attendance and leave

- [ ] 17.3.1 Capture attendance and leave inputs per period.
- [ ] 17.3.2 Validate them against the contract terms.
- [ ] 17.3.3 Record the source of each input.

#### 17.4 Payroll: components and calculations

- [ ] 17.4.1 Define the earnings and deduction components per client.
- [ ] 17.4.2 Compute gross, deductions, employer contributions and net.
- [ ] 17.4.3 Record every rate used and its source and effective date.
- [ ] 17.4.4 Test a mid-period joiner, a leaver and a salary change.

#### 17.5 Payroll: variance detection

- [ ] 17.5.1 Compare the period's payroll against the previous period.
- [ ] 17.5.2 Flag an unexplained variance above a threshold.
- [ ] 17.5.3 Record the explanation and its approver.

#### 17.6 Payroll: register and journals

- [ ] 17.6.1 Produce the payroll register.
- [ ] 17.6.2 Prepare the payroll journal with its accounts and cost centres.
- [ ] 17.6.3 Post it through the approved path.
- [ ] 17.6.4 Test the journal against the register total.

#### 17.7 Payroll: review, approval and privacy

- [ ] 17.7.1 Route payroll through independent review and the client's approval.
- [ ] 17.7.2 Define the data privacy rules for payroll, including retention and access.
- [ ] 17.7.3 Prove payroll data never appears in a company-scoped context or an unrelated report.
- [ ] 17.7.4 Record the privacy decision and its owner.

#### 17.8 Cost accounting: cost elements and centres

- [ ] 17.8.1 Define the cost elements and their mapping to accounts.
- [ ] 17.8.2 Define cost centres and their hierarchy.
- [ ] 17.8.3 Record the mapping to the Site's dimensions.

#### 17.9 Cost accounting: direct and indirect costs

- [ ] 17.9.1 Classify costs as direct or indirect per client policy.
- [ ] 17.9.2 Record the classification rules.
- [ ] 17.9.3 Test a cost that changes classification between periods.

#### 17.10 Cost accounting: allocation rules

- [ ] 17.10.1 Define the allocation bases and rules.
- [ ] 17.10.2 Compute the allocations.
- [ ] 17.10.3 Record the allocation and its basis per period.
- [ ] 17.10.4 Test an allocation that leaves a residual balance.

#### 17.11 Cost accounting: unit cost and project costing

- [ ] 17.11.1 Compute unit cost where the client produces goods or services.
- [ ] 17.11.2 Compute project cost and margin.
- [ ] 17.11.3 Record the method and its inputs.
- [ ] 17.11.4 Test a unit cost and a project margin against a hand-computed expectation.

#### 17.12 Cost accounting: cost variance and reporting

- [ ] 17.12.1 Compute the cost variance against standard or budget.
- [ ] 17.12.2 Produce the cost report.
- [ ] 17.12.3 Route it through review and delivery.

#### 17.13 Tax: country-specific setup

- [ ] 17.13.1 Record the tax regime per client jurisdiction, from an authoritative source at a stated date.
- [ ] 17.13.2 Configure the tax codes on the Site.
- [ ] 17.13.3 Record the configuration and its source.

#### 17.14 Tax: periods and data collection

- [ ] 17.14.1 Define the tax periods and deadlines per jurisdiction.
- [ ] 17.14.2 Collect the transaction data per period from the Site.
- [ ] 17.14.3 Record the collection and its completeness checks.

#### 17.15 Tax: reconciliation and calculations

- [ ] 17.15.1 Reconcile accounting profit to taxable profit with the adjustments.
- [ ] 17.15.2 Compute the tax per the applicable rules, recording every rate and reference.
- [ ] 17.15.3 Produce the supporting schedules.
- [ ] 17.15.4 Test a period with a non-deductible expense and a carried-forward loss.

#### 17.16 Tax: deadlines, review and approval

- [ ] 17.16.1 Track the deadlines and escalate before they pass.
- [ ] 17.16.2 Require professional review of every tax computation.
- [ ] 17.16.3 Record the reviewer's qualification and the approval.
- [ ] 17.16.4 Record the boundary: the platform does not file a return or represent the client before an authority.
- [ ] 17.16.5 Test an attempted filing action and prove it is refused.

### Dependencies

Workstreams 9, 12, 13. Blocks 21.

### Expected deliverables

1. Payroll with a register, journal, review and privacy controls.
2. Cost accounting with elements, allocation and variance.
3. Tax support with reconciliation, schedules and a hard boundary at filing.
4. Per-engagement activation that cannot be bypassed.

### Acceptance criteria

- [ ] One payroll period is processed, reviewed, approved and posted with a register that ties to the journal.
- [ ] Payroll data is inaccessible outside the payroll scope, proven by test.
- [ ] Cost allocations reconcile to the ledger.
- [ ] A tax computation is reviewed by a qualified person and recorded as reviewed.
- [ ] No filing or representation action exists in the platform, proven by test.

### Required testing

- [ ] Payroll calculation tests for joiner, leaver and change cases.
- [ ] Privacy and access tests for payroll data.
- [ ] Allocation reconciliation test.
- [ ] Tax reconciliation test with a hand-computed expectation.
- [ ] Refusal test for filing.

### Evidence of completion

The posted payroll journal with its register, the allocation report, the reviewed tax computation with its reviewer, and the refusal test result.

### Deferred decisions

- Which jurisdictions are supported at launch (FD-28).
- Whether payroll is in the first package or an add-on only.

---

## Phase 3: Risk, Operations and Production Scale

**Objective:** make the department independently controlled, fully observable, cleanly separated across applications, and able to run several isolated customers in production.

**Entry condition:** Gate D passed. **Exit condition:** Gate E passed.

---

## 18. Activate Risk, Quality and Compliance

### Objective

Make the Risk & Quality department a working control layer: independent review of real work, controls testing, fraud and anomaly detection, regulatory tracking, and evidence a client or an auditor can inspect.

### Existing implementation status

`Not implemented as an operating department`. RC-01 to RC-08 are registered roles with missions and prohibitions in the workforce specification; the approval engine exists with five queues, segregation of duties and payload-hash binding; the exception module exists. What does not exist: review execution, review evidence packs, controls testing, anomaly detection, regulatory source management, privacy procedures, and any test that independence is enforced.

### Detailed checklist

#### 18.1 Department independence

- [ ] 18.1.1 Define the independence rule in code: a reviewer's identity is never the producer's identity, at agent and at human level.
- [ ] 18.1.2 Define the reporting line: Risk & Quality reports to the founder, not to the finance operations chain.
- [ ] 18.1.3 Remove any permission that would let a Risk & Quality agent write to the work it reviews.
- [ ] 18.1.4 Test independence for each review type.
- [ ] 18.1.5 Record the independence model in an ADR.

#### 18.2 RC-01 to RC-08 responsibilities

- [ ] 18.2.1 Define each role's scope, inputs, outputs and authority from the workforce specification.
- [ ] 18.2.2 Map each role to the workflow stages it reviews.
- [ ] 18.2.3 Record the review checklist per role.
- [ ] 18.2.4 Record the escalation path when a review fails.
- [ ] 18.2.5 Prove each role can execute at least one real review end to end.

#### 18.3 Accounting quality review

- [ ] 18.3.1 Define the sampling method for journals and invoices.
- [ ] 18.3.2 Review a sample against policy, evidence and mapping.
- [ ] 18.3.3 Record the finding, its severity and its remediation.
- [ ] 18.3.4 Test a deliberately defective entry and prove the review catches it.

#### 18.4 Reconciliation audit

- [ ] 18.4.1 Audit a sample of reconciliations for completeness and correctness.
- [ ] 18.4.2 Re-perform the reconciliation independently where the risk warrants it.
- [ ] 18.4.3 Record the result and the difference found.
- [ ] 18.4.4 Audit the supplier, customer and intercompany reconciliations explicitly, not only the bank reconciliation.
- [ ] 18.4.5 Require evidence for every match and treat an unconfirmed automated match as unreconciled.
- [ ] 18.4.6 Record each unresolved difference with its owner and require a decision before the reconciliation is accepted.

#### 18.5 Financial reporting review

- [ ] 18.5.1 Review statements against the trial balance and the disclosed policies.
- [ ] 18.5.2 Check comparatives, rounding and presentation.
- [ ] 18.5.3 Record the review and its conclusion.
- [ ] 18.5.4 Review the material balances, the disclosures and the supporting schedules, not only the statement totals against the trial balance.

#### 18.6 Internal controls testing

- [ ] 18.6.1 Define the control set: segregation of duties, approval completeness, posting authority, master data change.
- [ ] 18.6.2 Test each control on a schedule and record the result.
- [ ] 18.6.3 Record a failed control as a finding with an owner and a date.

#### 18.7 Fraud and anomaly detection

- [ ] 18.7.1 Define the anomaly rules: duplicate payment, unusual supplier, changed bank details, round amounts, after-hours postings.
- [ ] 18.7.2 Run the rules over each period's activity.
- [ ] 18.7.3 Route a hit to a human investigation, never an automatic accusation.
- [ ] 18.7.4 Record the investigation and its outcome.
- [ ] 18.7.5 Test each rule with a seeded case.
- [ ] 18.7.6 Add the missing anomaly rules: abnormal journal entries, unjustified changes to accounts or master data, unusual customer dealings, and possible transaction splitting.

#### 18.8 Compliance research

- [ ] 18.8.1 Define the regulatory questions the company must track per jurisdiction.
- [ ] 18.8.2 Assign each question an owner and a review cadence.
- [ ] 18.8.3 Record each finding with its source, its date and its applicability.
- [ ] 18.8.4 Refuse to state a regulatory requirement without a cited source and a date.

#### 18.9 Regulatory source management

- [ ] 18.9.1 Keep a register of authoritative sources per jurisdiction.
- [ ] 18.9.2 Record when each source was last checked.
- [ ] 18.9.3 Detect and record a change in a source.
- [ ] 18.9.4 Record the impact assessment of a change on existing clients.

#### 18.10 Privacy and data protection

- [ ] 18.10.1 Define the personal data the platform holds and where.
- [ ] 18.10.2 Define the lawful basis and the retention per data class.
- [ ] 18.10.3 Define the subject access and deletion procedures.
- [ ] 18.10.4 Record the cross-border data flows, including any external model or OCR provider.
- [ ] 18.10.5 Test a deletion request end to end, including backups' retention rule.
- [ ] 18.10.6 Protect payroll data and bank account data specifically: who may read them, how they are masked, and what an export may contain.
- [ ] 18.10.7 Record access to every sensitive document class as an audit event and make it reviewable.
- [ ] 18.10.8 Forbid entering client data into any tool or model that has not been approved for that data class.
- [ ] 18.10.9 Record, per data class, which roles may read it, how it is masked and what an export may contain.

#### 18.11 Exception severity and escalation

- [ ] 18.11.1 Define severity levels and their response times.
- [ ] 18.11.2 Route each severity to its owner and its escalation path.
- [ ] 18.11.3 Record the escalation and its resolution.
- [ ] 18.11.4 Test an unacknowledged critical exception and prove it escalates.
- [ ] 18.11.5 Measure exception recurrence and its causes, and report the classes that keep repeating.

#### 18.12 Human review and professional approval

- [ ] 18.12.1 Define which outputs require a qualified human's approval (tax, statutory accounts, payroll).
- [ ] 18.12.2 Record the approver's qualification.
- [ ] 18.12.3 Refuse to release an output that requires qualification without it.
- [ ] 18.12.4 Test the refusal.

#### 18.13 Audit evidence

- [ ] 18.13.1 Define the evidence pack for a client audit: journals, documents, approvals, reconciliations, reviews.
- [ ] 18.13.2 Make the pack exportable per period and per entity.
- [ ] 18.13.3 Test an export and its completeness.
- [ ] 18.13.4 Record the pack's hash so tampering is detectable.

#### 18.14 Independent review tests

- [ ] 18.14.1 Write a test that a producer cannot review its own work, for each review type.
- [ ] 18.14.2 Write a test that a review cannot be recorded without evidence.
- [ ] 18.14.3 Write a test that a failed review blocks the downstream step.
- [ ] 18.14.4 Record the results with the commit.

### Dependencies

Workstreams 9 and 14 (there must be real work to review). Blocks 21.

### Expected deliverables

1. An independence model enforced in code.
2. Review checklists and executed reviews per RC role.
3. Controls testing with a schedule and results.
4. Anomaly rules with investigation records.
5. A regulatory and privacy register with sources and dates.

### Acceptance criteria

- [ ] Each RC role has executed at least one real review with recorded evidence.
- [ ] Independence is enforced by a test that fails if the producer reviews its own work.
- [ ] A failed control becomes a finding with an owner and a date.
- [ ] Every regulatory statement carries a source and a date.
- [ ] An audit evidence pack can be exported and verified.

### Required testing

- [ ] Independence tests per review type.
- [ ] Seeded anomaly cases.
- [ ] Evidence-pack export and completeness test.
- [ ] Deletion request test.

### Evidence of completion

Executed reviews with evidence, the controls register, the anomaly investigations, the regulatory register, and the test results.

### Deferred decisions

- Which qualifications the company requires for statutory approval (FD-29).
- Whether an external audit firm reviews the first year's output.

---

## 19. Build Audit and Monitoring System

### Objective

Make every action attributable, every cost visible, every failure detected, and every client's health observable, with a read surface the founder and a client's auditor can use.

### Existing implementation status

`Partially implemented`. `audit.audit_events` and `audit.access_logs` are append-only, enforced by a trigger and revoked `UPDATE`/`DELETE` (migration 0013); denied requests and failed logins are recorded on their own transaction. `monitoring.usage_records`, `cost_records` and `budgets` exist with warn at 70 percent, throttle at 85, stop at 100. Health endpoints exist. Missing: an audit read API (finding F-07: the audit module has no router), metrics, tracing, alerting, SLA measurement, ERPNext health aggregation, a central operational dashboard, and retention procedures.

### Detailed checklist

#### 19.1 Agent execution logs

- [ ] 19.1.1 Record per run: instance, role, version, client, engagement, model, tokens, tool calls, outcome.
- [ ] 19.1.2 Record per tool call: name, category, approval reference, result.
- [ ] 19.1.3 Make the log queryable by client, agent and time.
- [ ] 19.1.4 Define retention and redaction.
- [ ] 19.1.5 Test that no credential or full document body appears.

#### 19.2 Task and workflow traces

- [ ] 19.2.1 Record every task and workflow transition with its actor and time.
- [ ] 19.2.2 Make a run reconstructable from its trace.
- [ ] 19.2.3 Record the failure point of a failed run explicitly.
- [ ] 19.2.4 Test the reconstruction of one failed run.
- [ ] 19.2.5 Detect a workflow that has stopped advancing, without waiting for a task to fail, and raise it.
- [ ] 19.2.6 Define the safe restart policy for a stuck task, and prove it cannot re-execute a financial operation that already succeeded.

#### 19.3 Client and engagement attribution

- [ ] 19.3.1 Attribute every cost and every action to a client and an engagement.
- [ ] 19.3.2 Refuse an action with no client attribution where one is required.
- [ ] 19.3.3 Test an unattributed run and prove it fails closed.

#### 19.4 Agent performance

- [ ] 19.4.1 Define the metrics: runs, success rate, average duration, tool calls per run, review rejection rate.
- [ ] 19.4.2 Compute them per agent and per client.
- [ ] 19.4.3 Record the baseline before any optimisation claim.
- [ ] 19.4.4 Measure first-pass accuracy and rework rate per agent and per client, not only the success rate.
- [ ] 19.4.5 Measure task adherence and output quality, and record how each is scored.
- [ ] 19.4.6 Compare an agent's performance across its versions, and name the agents that need improvement with the evidence.

#### 19.5 Model usage and token consumption

- [ ] 19.5.1 Record tokens per run, per model, per client.
- [ ] 19.5.2 Detect an anomalous consumption pattern.
- [ ] 19.5.3 Record the anomaly and its response.

#### 19.6 Cost per agent, client and workflow

- [ ] 19.6.1 Extend cost attribution to workflow and client level, not only instance.
- [ ] 19.6.2 Produce the cost report per client per period.
- [ ] 19.6.3 Compare the cost against the package price and record the margin.
- [ ] 19.6.4 Test the attribution on a multi-step workflow.
- [ ] 19.6.5 Report cost by department and the fully loaded cost of each service line.
- [ ] 19.6.6 Report cost per transaction, per client and per workflow, so a package price can be tested against it.

#### 19.7 SLA monitoring

- [ ] 19.7.1 Define the SLA per workflow from the service delivery blueprint.
- [ ] 19.7.2 Measure actual against SLA per client.
- [ ] 19.7.3 Escalate a breach.
- [ ] 19.7.4 Record the breach and its cause.
- [ ] 19.7.5 Measure the SLA in business hours and business days, and separate the time spent waiting on the client from the time spent working.
- [ ] 19.7.6 Alert before a deadline is missed, and issue an SLA report per client.

#### 19.8 ERPNext health monitoring

- [ ] 19.8.1 Aggregate Site health: reachability, latency, version, last error.
- [ ] 19.8.2 Alert on a degraded or unreachable Site.
- [ ] 19.8.3 Record the alert and the recovery.
- [ ] 19.8.4 Test a Site outage and prove the platform degrades without corrupting a posting.
- [ ] 19.8.5 Aggregate each Site's component health: MariaDB, Redis, the background workers, the scheduler, disk space and resource consumption.

#### 19.9 Integration monitoring

- [ ] 19.9.1 Monitor every external integration: model provider, storage, scanner, mail, ERPNext.
- [ ] 19.9.2 Record failures, retries and their outcomes.
- [ ] 19.9.3 Alert on a failure rate above a threshold.

#### 19.10 Failure and retry monitoring

- [ ] 19.10.1 Count failures by class and by workflow step.
- [ ] 19.10.2 Detect a retry storm.
- [ ] 19.10.3 Record the response to each incident class.

#### 19.11 Audit read APIs

- [ ] 19.11.1 Add a tenant-scoped, permission-gated audit read endpoint with pagination and filters (closes F-07).
- [ ] 19.11.2 Prove a client identity sees only its own events.
- [ ] 19.11.3 Prove the founder can read across clients with a corporate scope.
- [ ] 19.11.4 Test the isolation both ways.
- [ ] 19.11.5 Expose each audit event class for reading: user actions, agent actions, document changes, journal reviews, approvals, postings and accounting-policy changes.
- [ ] 19.11.6 Prove the audit log cannot be altered or deleted through any read or write surface, including the read API.

#### 19.12 Central operational dashboard

- [ ] 19.12.1 Build the founder dashboard: clients, Sites, workflows, exceptions, costs, SLA, incidents.
- [ ] 19.12.2 Make every figure sourced and timestamped.
- [ ] 19.12.3 Record what the dashboard does not show.
- [ ] 19.12.4 Aggregate daily operational performance per client and per contracted service line for a stated reporting period: tasks completed and still pending, processing duration, work overdue against its SLA, operational failures, and rework or rejected outputs, each derived from the run, task and SLA records, with the period, the data timestamp and the source records recorded, and any figure the operating model cannot yet supply recorded as a gap rather than shown as a substitute.

#### 19.13 Alerting

- [ ] 19.13.1 Define the alert catalogue with severity and owner.
- [ ] 19.13.2 Route alerts to a channel the founder actually reads.
- [ ] 19.13.3 Record an alert's acknowledgement and resolution.
- [ ] 19.13.4 Test each alert path once.

#### 19.14 Backup monitoring

- [ ] 19.14.1 Monitor platform and Site backups for success and age.
- [ ] 19.14.2 Alert on a missed or failed backup.
- [ ] 19.14.3 Record the last verified restore per system.

#### 19.15 Disaster recovery

- [ ] 19.15.1 Define the DR runbook per failure scenario.
- [ ] 19.15.2 Run one drill and record the time to recover.
- [ ] 19.15.3 Record what the drill did not cover.
- [ ] 19.15.4 Set a recovery point and a recovery time objective per customer tier, with the founder's agreement, and measure a drill against them.

#### 19.16 Operational runbooks

- [ ] 19.16.1 Write a runbook per recurring operation: provisioning, upgrade, restore, incident, offboarding.
- [ ] 19.16.2 Make each runbook executable by someone who did not write it.
- [ ] 19.16.3 Test one runbook with a second operator.

#### 19.17 Retention and deletion policies

- [ ] 19.17.1 Define retention per data class: documents, extractions, sessions, audit, cost, payroll.
- [ ] 19.17.2 Implement the purge jobs with recorded runs.
- [ ] 19.17.3 Prove a purge does not delete audit evidence it must keep.
- [ ] 19.17.4 Test the boundary: a record inside and outside its retention window.

### Dependencies

Workstreams 3 and 9. Blocks 21.

### Expected deliverables

1. An audit read API with proven tenant isolation.
2. Metrics, tracing and an alert catalogue.
3. Cost attribution per agent, workflow and client.
4. SLA measurement per client.
5. Retention and purge jobs with recorded runs.

### Acceptance criteria

- [ ] Any action can be attributed to an actor, a client and a time from the product itself.
- [ ] The founder can read audit events through the API and the console.
- [ ] A client can see only its own events, proven by test.
- [ ] A Site outage raises an alert and does not corrupt a posting.
- [ ] Cost per client per period is available and ties to usage records.
- [ ] Purges run on schedule and are recorded.

### Required testing

- [ ] Audit read isolation tests.
- [ ] Alert path tests.
- [ ] Retention boundary tests.
- [ ] Cost attribution reconciliation against usage records.

### Evidence of completion

The audit endpoint with its isolation tests, the alert catalogue with one tested path each, a cost report reconciled to usage, and purge run records.

### Deferred decisions

- Which alerting channel the founder wants (a preference, not an architecture decision).
- Whether client-facing SLA reporting is in the portal for v1.

---

## 20. Separate Company Admin and Client Portal

### Objective

Deliver two independently built, independently deployed applications with separate authentication, permissions and tenant enforcement, following ADR-001 and its migration strategy.

### Existing implementation status

`Partially implemented`. One Vite application serves a 16-tab founder shell and a 9-tab client portal selected by `frontend/src/root.tsx`; the portal is not an application. A third surface, the published status board under `frontend/file-status/`, carries 21 copies of frontend sources kept in step by `backend/scripts/sync_file_sources.py --check`, which CI enforces. ADR-001 approves three boundaries and a target layout (`apps/company-admin/`, `apps/client-portal/`, `apps/status-dashboard/`, `packages/*`) but nothing under `apps/` or `packages/` exists, and it deliberately defers the monorepo tooling question.

### Detailed checklist

#### 20.1 Company Admin: independent build and deployment

- [ ] 20.1.1 Move or copy the founder application to its own build entry with its own output.
- [ ] 20.1.2 Give it its own deployment target and configuration.
- [ ] 20.1.3 Remove every client-portal route from its bundle.
- [ ] 20.1.4 Record the build artefact and how it is verified.
- [ ] 20.1.5 Test that a portal identity cannot load it.
- [ ] 20.1.6 Define the rollback for each application's deployment and prove it restores the previous build.

#### 20.2 Company Admin: founder dashboard

- [ ] 20.2.1 Client management screens with lifecycle state.
- [ ] 20.2.2 Contracts and packages per client.
- [ ] 20.2.3 Agent registry and workforce views with scope and instance binding.
- [ ] 20.2.4 Task and workflow views with traces.
- [ ] 20.2.5 Approval centre with the five queues.
- [ ] 20.2.6 Internal operations views: exceptions, incidents, runbooks.
- [ ] 20.2.7 Cost monitoring per client, agent and workflow.
- [ ] 20.2.8 Client profitability view.
- [ ] 20.2.9 Central monitoring view.
- [ ] 20.2.10 Show SLA compliance per client in the founder dashboard.

#### 20.3 Client Portal: independent build and deployment

- [ ] 20.3.1 Create the portal application with its own entry and build.
- [ ] 20.3.2 Give it its own deployment target and configuration.
- [ ] 20.3.3 Move the nine existing portal tabs into it.
- [ ] 20.3.4 Remove the portal from the admin bundle.
- [ ] 20.3.5 Test that a founder identity is not the portal's audience and that the portal never renders an internal note.

#### 20.4 Client Portal: client authentication

- [ ] 20.4.1 Define the portal's identity provider and its separation from the admin's.
- [ ] 20.4.2 Bind every portal identity to exactly one client.
- [ ] 20.4.3 Record the invitation, activation and password or SSO flow.
- [ ] 20.4.4 Test a portal identity attempting an admin route.
- [ ] 20.4.5 Record the MFA position for portal users.

#### 20.5 Client Portal: documents

- [ ] 20.5.1 Upload with status per file.
- [ ] 20.5.2 Document list with processing state.
- [ ] 20.5.3 Download of the client's own documents only.
- [ ] 20.5.4 Test cross-client access refusal.

#### 20.6 Client Portal: document status and tasks

- [ ] 20.6.1 Show what arrived, what is processing, what needs the client.
- [ ] 20.6.2 Show open exceptions the client must resolve.
- [ ] 20.6.3 Record the client's resolution.
- [ ] 20.6.4 Show the client's SLA position in the portal: what is on time, what is late, and what is waiting on the client.
- [ ] 20.6.5 Show the client's legal entity data in the portal, including the entities on the engagement and their identifiers.

#### 20.7 Client Portal: accounting tasks and exceptions

- [ ] 20.7.1 Show the client's open items with their status.
- [ ] 20.7.2 Allow a client comment on an item without exposing internal notes.
- [ ] 20.7.3 Test the note isolation.

#### 20.8 Client Portal: journals and reports

- [ ] 20.8.1 Show journals only where the client's permission allows.
- [ ] 20.8.2 Show released reports with their issuance and review states distinct.
- [ ] 20.8.3 Show reconciliations with balances and differences.
- [ ] 20.8.4 Test that a draft report is invisible to the client.

#### 20.9 Client Portal: support, approvals, contract, messages

- [ ] 20.9.1 Support tickets with forward-only status.
- [ ] 20.9.2 Client approvals with the payload they approve visible.
- [ ] 20.9.3 Contract and package view.
- [ ] 20.9.4 Messages scoped to the client's own tickets.

#### 20.10 Application boundaries

- [ ] 20.10.1 Independent authentication and sessions per application.
- [ ] 20.10.2 Application-specific permissions, with no shared session token across applications.
- [ ] 20.10.3 Tenant context enforced server-side on every request, regardless of which application called.
- [ ] 20.10.4 API security: CORS restricted per application origin.
- [ ] 20.10.5 Separate deployment configurations and secrets.
- [ ] 20.10.6 Separate CI verification per application.

#### 20.11 Cross-application isolation tests

- [ ] 20.11.1 Test that an admin token cannot be used on a portal-only endpoint and vice versa.
- [ ] 20.11.2 Test that a portal user cannot enumerate clients.
- [ ] 20.11.3 Test that a portal user cannot read another client's document, report or ticket.
- [ ] 20.11.4 Test that the admin application never renders client-supplied HTML unescaped.
- [ ] 20.11.5 Record the results.

#### 20.12 Shared code and the copies

- [ ] 20.12.1 Record the decision on the sharing mechanism that replaces the 21 copies (ADR-001 open decision).
- [ ] 20.12.2 Record the decision on API type generation from the OpenAPI document.
- [ ] 20.12.3 Record whether a build orchestrator is justified yet.
- [ ] 20.12.4 Keep the sync check green until a replacement exists.

### Dependencies

Workstreams 1, 2, 18. Blocks 21.

### Expected deliverables

1. Two independently built and deployed applications.
2. Separate authentication and permission sets.
3. Isolation tests across applications.
4. Recorded decisions on shared code, type generation and tooling.

### Acceptance criteria

- [ ] Each application builds and deploys on its own.
- [ ] No application imports another application's source.
- [ ] A portal identity cannot reach any admin screen or endpoint.
- [ ] A client sees only its own data, proven by test.
- [ ] CORS and session rules are per application and tested.

### Required testing

- [ ] Build tests per application.
- [ ] Isolation tests from 20.11.
- [ ] A manual browser pass of both applications, screenshotted as evidence.

### Evidence of completion

Both build artefacts, both deployment records, the isolation test results, and the screenshots of each application's sign-in and first screen.

### Deferred decisions

- ADR-001's open items: `apps/` and `packages/` adoption, the sharing mechanism, type generation, the status board's long-term home.

---

## 21. Production Readiness and Scaling

### Objective

Run several isolated customers in production, with tested environments, proven isolation, proven recovery, measured cost and a completed pilot.

### Existing implementation status

`Missing`. Development only: a local compose file with PostgreSQL 16, an API image built in CI, no staging or production deployment, no registry push, no load test, no isolation attack suite, no PITR, and no pilot. The dump/restore test proves dump, restore, digest comparison and RLS survival, which is a starting point, not a recovery capability.

### Detailed checklist

#### 21.1 Environments

- [ ] 21.1.1 Define development, test, staging and production, each with its own data.
- [ ] 21.1.2 Deploy staging with a real Site and a synthetic client.
- [ ] 21.1.3 Deploy production with a change-control gate.
- [ ] 21.1.4 Record the promotion path and who approves it.
- [ ] 21.1.5 Prove no production data reaches a lower environment.

#### 21.2 Egyptian data protection and regulatory requirements

- [ ] 21.2.1 Record the applicable data protection law and its obligations, with a cited source and a date.
- [ ] 21.2.2 Record the accounting and record-keeping obligations per jurisdiction served.
- [ ] 21.2.3 Record where client data may be stored and processed, including any external provider.
- [ ] 21.2.4 Record the client consent and contract terms required.
- [ ] 21.2.5 Record the breach notification procedure.

#### 21.3 Authentication and authorisation security

- [ ] 21.3.1 Move from local password auth to the chosen identity provider in staging and production.
- [ ] 21.3.2 Require MFA for founder and privileged accounts.
- [ ] 21.3.3 Record the session, token lifetime and revocation rules.
- [ ] 21.3.4 Run an authorisation matrix test over every route.
- [ ] 21.3.5 Record the result and every exception.

#### 21.4 Tenant isolation security

- [ ] 21.4.1 Re-run the RLS catalogue walk and record the count of covered tables.
- [ ] 21.4.2 Run a behavioural isolation suite across every client-scoped resource.
- [ ] 21.4.3 Run the isolation suite with a second client created for the purpose.
- [ ] 21.4.4 Record every failure and its fix.

#### 21.5 ERPNext infrastructure verification

- [ ] 21.5.1 Verify each production Site's version, TLS, backup and health configuration.
- [ ] 21.5.2 Verify the API user's least privilege on each Site.
- [ ] 21.5.3 Verify that one Site's credential cannot reach another.
- [ ] 21.5.4 Record the verification per Site.

#### 21.6 Backup and restore tests

- [ ] 21.6.1 Run a platform restore drill with verification.
- [ ] 21.6.2 Run a per-Site restore drill with verification.
- [ ] 21.6.3 Record the elapsed time and the data loss window.
- [ ] 21.6.4 Repeat on a schedule and record each run.

#### 21.7 End-to-end finance tests

- [ ] 21.7.1 Run a full cycle per client: document, journal, approval, posting, close, report, delivery.
- [ ] 21.7.2 Record every artefact and every human intervention.
- [ ] 21.7.3 Run the cycle twice in a period and prove no duplication.
- [ ] 21.7.4 Exercise each contracted service line in the end-to-end cycle: AP, AR, bank reconciliation and FP&A, not only the bookkeeping path.

#### 21.8 Multiple independent customer environments

- [ ] 21.8.1 Provision two real Sites for two synthetic clients.
- [ ] 21.8.2 Run the same workflows for both in parallel.
- [ ] 21.8.3 Prove no data, credential, cost or report crosses.
- [ ] 21.8.4 Record the isolation evidence.

#### 21.9 Parallel agent execution and concurrency

- [ ] 21.9.1 Run many agent runs across clients simultaneously.
- [ ] 21.9.2 Prove correct instance attribution under load.
- [ ] 21.9.3 Prove no shared mutable state corrupts a run.
- [ ] 21.9.4 Record the throughput and the failure rate.

#### 21.10 Cross-tenant isolation attacks

- [ ] 21.10.1 Attempt access with a forged client id in every body and query.
- [ ] 21.10.2 Attempt access with a stolen session from another client.
- [ ] 21.10.3 Attempt access through a tool call with another client's document id.
- [ ] 21.10.4 Attempt access through a report, an export and a download ticket.
- [ ] 21.10.5 Record every attempt's result.

#### 21.11 ERPNext failure isolation

- [ ] 21.11.1 Take one Site offline and prove other clients continue.
- [ ] 21.11.2 Prove the offline client's work queues rather than failing silently.
- [ ] 21.11.3 Prove recovery does not duplicate a posting.

#### 21.12 Failure recovery

- [ ] 21.12.1 Kill a worker mid-run and prove recovery.
- [ ] 21.12.2 Kill the database connection mid-transaction and prove no partial write.
- [ ] 21.12.3 Record each recovery and its duration.

#### 21.13 Idempotent financial posting

- [ ] 21.13.1 Prove a replayed posting creates no duplicate on the Site.
- [ ] 21.13.2 Prove a retry after a timeout resolves to the existing document.
- [ ] 21.13.3 Record the test with the Site's document names.

#### 21.14 Load and performance testing

- [ ] 21.14.1 Define the load target per customer tier.
- [ ] 21.14.2 Run a load test on documents, agent runs and report generation.
- [ ] 21.14.3 Record the latency and the saturation point.
- [ ] 21.14.4 Record the cost of the load test.

#### 21.15 Security testing

- [ ] 21.15.1 Run an authenticated vulnerability scan of both applications and the API.
- [ ] 21.15.2 Review the top findings and fix or accept each.
- [ ] 21.15.3 Test the prompt-injection boundary with a document that contains instructions.
- [ ] 21.15.4 Record the results.

#### 21.16 Financial accuracy testing

- [ ] 21.16.1 Recompute a period's statements independently and compare.
- [ ] 21.16.2 Reconcile every posted journal to its document.
- [ ] 21.16.3 Record the discrepancies and their causes.

#### 21.17 Cost and profitability

- [ ] 21.17.1 Compute AI operating cost per client per month from usage records.
- [ ] 21.17.2 Compute hosting cost per client per month.
- [ ] 21.17.3 Compute package profitability and record the margin.
- [ ] 21.17.4 Record the pricing implication.
- [ ] 21.17.5 Compute the per-client cost of OCR, document storage and backup, not only the model usage.

#### 21.18 Pilot customer

- [ ] 21.18.1 Select the pilot client and record the scope and the package.
- [ ] 21.18.2 Onboard the pilot client through workstream 7.
- [ ] 21.18.3 Run one full month of operations.
- [ ] 21.18.4 Record every human intervention and every failure.

#### 21.19 User acceptance testing

- [ ] 21.19.1 Define the acceptance criteria with the pilot client.
- [ ] 21.19.2 Run the acceptance scenarios with the client.
- [ ] 21.19.3 Record the client's sign-off or the gap list.

#### 21.20 Production readiness gate

- [ ] 21.20.1 Assemble the Gate E evidence pack.
- [ ] 21.20.2 Have the founder review and sign it.
- [ ] 21.20.3 Record every open risk with its mitigation.

#### 21.21 Controlled commercial launch and expansion

- [ ] 21.21.1 Launch with the pilot client only, at a defined scope.
- [ ] 21.21.2 Record the launch criteria for the second client.
- [ ] 21.21.3 Add clients one at a time, with the isolation and recovery evidence re-run each time.
- [ ] 21.21.4 Record the capacity threshold at which infrastructure must scale.

#### 21.22 Improve the platform from operating evidence

- [ ] 21.22.1 Take one documented operating result per month (an exception, a rework case, a failed extraction) and change the agent instruction or tool that caused it, recording the evidence, the change and the measured effect after the change.
- [ ] 21.22.2 Version every workflow definition, and after a test or a pilot month changes one, publish the new version with the test that proves it and record which client runs which version.
- [ ] 21.22.3 Add one contracted service line at a time to a client, with the gate evidence for that line recorded before the next line is added.


### Dependencies

All prior workstreams. Blocks launch.

### Expected deliverables

1. Four environments with a promotion path.
2. A staging deployment with a real Site and a synthetic client.
3. Isolation, recovery and idempotency evidence.
4. A load, security and accuracy test record.
5. A completed pilot with the client's sign-off.

### Acceptance criteria

- [ ] Two synthetic clients run in parallel with no cross-contamination, proven by test.
- [ ] One Site's outage does not affect another client.
- [ ] A restore has been performed and verified, with its data loss window recorded.
- [ ] A replay of a posting creates no duplicate on the Site.
- [ ] The pilot client has accepted the service in writing.
- [ ] Cost per client per month is known and compared against the package price.

### Required testing

- [ ] Every test in 21.9 to 21.16, with results.
- [ ] A full-cycle rehearsal per client before launch.
- [ ] A disaster recovery drill.

### Evidence of completion

The Gate E evidence pack, the pilot sign-off, the isolation and recovery results, the cost model, and the founder's approval.

### Deferred decisions

- The deployment platform (FD-30).
- The second client's profile and timing.

---

## Milestone Acceptance Gates

A gate is a decision point, not a status label. It passes only when every listed criterion has evidence, the evidence has been reviewed by someone other than the producer, and the founder has recorded the pass. A gate that is "nearly there" is a gate that has not passed, and the phase behind it does not start.

### Gate A: Architecture and Security Foundation

| Requirement | Workstreams | Evidence that closes it |
| --- | --- | --- |
| Target architecture established and approved | 1 | `docs/architecture/target-architecture.md` at an approved commit, with the founder's approval recorded |
| Company and client Agent scopes separated | 2 | Classification file with sign-off, scope on every role and instance, cross-scope tests passing |
| Agent Instance isolation verified | 3 | Corrected resolution, uniqueness constraint, concurrency test, regression test that fails on reintroduction |
| Secret management ready | 4 | Interface and two providers, production startup refusal proven, leakage tests passing, no credential in any response, log or prompt |

Gate A cannot pass while any of the following is true: an instance can be selected by role alone; a client-scoped agent can be created without a client binding; production can start without a production secret provider.

### Gate B: ERPNext Integration

| Requirement | Workstreams | Evidence that closes it |
| --- | --- | --- |
| Adapter proven | 5 | Integration tests against a real local Site for create, read, submit, cancel and status; idempotency proof; error classification |
| Local ERPNext integration verified | 5 | The suite run recorded with the Site's version and the date, and the documents it created named |
| Customer provisioning proven | 6 | A lifecycle run: provision, configure, verify, suspend, restore, offboard, run twice |
| Customer accounting onboarding proven | 7 | A full onboarding rehearsal on a non-customer Site with a verified opening trial balance and a signed approval |

Gate B cannot pass on stub-transport tests alone. A Site that was configured by hand does not count as provisioning.

### Gate C: First Working Accounting Cycle

| Requirement | Workstreams | Evidence that closes it |
| --- | --- | --- |
| Document extraction verified | 8 | A real document extracted with field-level evidence and a measured accuracy record |
| Journal preparation verified | 9 | A draft journal with accounts, tax, dimensions and evidence bundle |
| Independent review verified | 9, 18 | A review by a reviewer who is not the producer, with its checklist and decision recorded |
| Approval verified | 9 | An approval bound to the payload hash, with the decision recorded |
| Actual ERPNext posting verified | 9 | The Site's posted document name and its posting date |
| Posting confirmation verified | 9 | The confirmation retrieved from the Site, not asserted by the platform |

Gate C is the mandatory acceptance gate before the accounting department scales. It cannot pass on a synthetic document in a development database: it needs a real client document, a real Site, and a real approver.

### Gate D: Finance Department Completion

| Requirement | Workstreams | Evidence that closes it |
| --- | --- | --- |
| AP operational | 10 | A supplier invoice from document to posted purchase invoice, with matching and duplicate refusal proven |
| AR operational | 11 | A customer invoice prepared, approved, posted, and cash applied |
| Bank reconciliation operational | 12 | A statement imported, matched and reconciled, with an independent review |
| GL and closing operational | 12, 13 | One period closed on a Site with a verified read-back and an archived pack |
| Reporting operational | 14 | A client pack generated, reconciled, approved, delivered and receipted where the channel allows |
| Treasury and FP&A operational | 15, 16 | A cash position and forecast from real data, and a budget compared against actuals |
| Specialised services implemented within scope | 17 | Payroll, cost accounting and tax outputs produced and reviewed for the clients that contracted them |

Gate D cannot pass while any workflow in it depends on a manual step that is not written down and owned.

### Gate E: Production Readiness

| Requirement | Workstreams | Evidence that closes it |
| --- | --- | --- |
| Quality and compliance controls proven | 18 | Executed reviews per RC role, controls tests with results, anomaly investigations, regulatory register with sources |
| Monitoring and auditing proven | 19 | Audit read API with isolation tests, alert catalogue with tested paths, cost per client reconciled to usage |
| Frontend boundaries enforced | 20 | Two independently built and deployed applications, isolation tests, screenshots of both |
| Multi-client isolation proven | 21 | Two synthetic clients in parallel with no cross-contamination, and the attack suite results |
| Backup and recovery proven | 21 | Platform and Site restores performed and verified, with the data loss window recorded |
| Pilot successfully completed | 21 | The pilot month's record, the client's written acceptance, every human intervention listed |

### Gate status today

| Gate | Status | Blocking item |
| --- | --- | --- |
| A | Not passed | No approved target architecture, no scope model, the instance defect open, no secret store |
| B | Not passed | No ERPNext adapter, no provisioning, no onboarding workflow |
| C | Not passed | No extraction provider, no posting path, no chart of accounts |
| D | Not passed | AP, AR, close, reporting delivery, treasury, FP&A and specialised services are missing |
| E | Not passed | No environment beyond local, no isolation suite, no pilot |

---

## Global Production Readiness Criteria

These apply to every client from the first one, and are re-verified for each new client until the process is proven enough to automate.

1. **Isolation.** A client's data, documents, credentials and Site are unreachable from another client's identity, session, agent instance or process. Proven by test, not by design.
2. **Attribution.** Every action, cost and posting is attributable to a client, an engagement, an agent instance and a time.
3. **Authority.** No posting, delivery or master-data change happens without the approval the matrix requires, and no agent approves its own work.
4. **Truth.** No figure is presented as a client's balance without a source retrieval and a timestamp, and no transaction is reported posted without a confirmation from the Site.
5. **Recoverability.** A platform restore and a Site restore have both been performed and verified, with the data loss window stated to the client.
6. **Idempotency.** A retried or replayed operation does not create a second document, a second posting or a second payment record.
7. **Observability.** A failure raises an alert, appears on the dashboard, and has an owner.
8. **Evidence.** Every posted transaction can be reconstructed from its document, extraction, policy, mapping, review, approval and confirmation.
9. **Boundaries.** The platform prepares, records and reports; it does not move money, file a return or represent a client before an authority.
10. **Cost.** The cost per client per month is known, and the package price covers it with the agreed margin.
11. **Privacy.** Personal data has a defined lawful basis, retention and deletion path, and a recorded cross-border flow where a provider is involved.
12. **Recoverability of the team.** Every recurring operation has a runbook that a second person has executed.

---

## Decision Register

Status values: `Decided` (a founder decision is recorded), `Open` (blocks named tasks), `Deferred` (deliberately postponed with a trigger).

### Founder decisions from the gap analysis

| ID | Decision | Status | Effect on this checklist |
| --- | --- | --- | --- |
| FD-01 | Which accounting system holds a client's books | `Decided`: ERPNext, self-hosted per customer, operated by this company (FAD-01, FAD-03) | Closes the largest architectural ambiguity; makes workstreams 5 and 6 the critical path |
| FD-02 | Which secret store holds per-tenant credentials in production | `Open` | Blocks 4.3 and every production start; the interface and the development provider do not wait for it |
| FD-03 | Where a customer's Site lives and who creates it | `Decided` in principle (self-hosted, company-operated); the per-tier topology is `Open` as FD-09 | Unblocks 6.1; the topology choice still gates the first customer's cost |
| FD-04 | How a legal entity maps to an external company | `Open` | Blocks 7.3 and the multi-entity case in 1.7 |
| FD-05 | When the platform accepts real client data | `Open` | Blocks the pilot in 21.18 and any real document in workstream 8 |
| FD-06 | The chart of accounts and the mapping rules | `Open` per client; the mechanism exists | Blocks 7.6, 7.17 and 9.9 for the first client |
| FD-07 | When the client portal becomes its own application | `Decided` as a direction (ADR-001); the timing is `Open` | Gates 20.3 and Gate E |
| FD-08 | Whether the Odoo adapter is retained | `Open` | Gates 5.1.3; FAD-08 forbids extending it into a second product |

### Decisions this document raises

| ID | Decision | Why it blocks | Blocks | Owner |
| --- | --- | --- | --- | --- |
| FD-09 | The infrastructure isolation tier per customer (shared host with containers, or a host per customer) | Sets cost, blast radius and the provisioning design | 1.12, 6.1, 21.17 | Founder |
| FD-10 | Whether the platform may create master data (suppliers, customers, items) on a Site | Determines the adapter's write surface and the approval matrix | 5.10, 10.3, 11.3 | Founder |
| FD-11 | Which document languages are supported at launch beyond Arabic and English | Sets the extraction and review scope | 8.13 | Founder |
| FD-12 | Whether client descriptions may influence classification | Sets a prompt-injection boundary and an evidence rule | 8.3, 8.14 | Founder |
| FD-13 | Whether historical journals are imported or only referenced | Changes onboarding effort and audit surface | 7.10, 7.8 | Founder |
| FD-14 | The ERPNext and Frappe major version, and its support window | Every adapter and provisioning decision depends on it | 1.14, 5.2, 6.4 | Founder, with upstream sources |
| FD-15 | Whether a legal-entity-scoped agent instance is needed before a multi-entity client exists | Changes the instance key and the migration | 2.5, 3.3 | Founder |
| FD-16 | Whether any supervisory role may read client source documents | A privacy and independence decision with an audit consequence | 2.12 | Founder |
| FD-17 | Whether secret access needs a second approver in production | Affects 4.6 and incident response | 4.6 | Founder |
| FD-18 | Which ERPNext doctypes and transaction types are in scope for the first customer | Narrows 5.13 to 5.17 and 9.2 | 5.13, 9.2, Gate B | Founder, with the client |
| FD-19 | Who holds operational on-call for customer Sites | Determines whether a 24-hour SLA can be sold | 6.11, 19.13, 21.21 | Founder |
| FD-20 | Which onboarding documents are mandatory for the first client | Sets the activation gate | 7.23, 6.16 | Founder, with the client |
| FD-21 | Whether OCR and extraction use a self-hosted model or a provider | Data residency, cost and quality | 8.11, 8.12, 18.10 | Founder |
| FD-22 | Who approves routine postings during the pilot | Sets the approval matrix's first configuration | 9.16, 7.19 | Founder, with the client |
| FD-23 | Whether purchase orders and goods receipts are in scope | Changes AP's matching scope | 10.6, 10.7 | Founder, with the client |
| FD-24 | Whether the platform ever sends customer correspondence directly | A representation decision with a compliance consequence | 11.14, 14.19 | Founder |
| FD-25 | Whether bank feeds replace file import | Changes workstream 12 and treasury's freshness | 12.1, 15.1 | Founder |
| FD-26 | Whether the platform may reopen a closed period itself | An accounting control decision | 13.14 | Founder |
| FD-27 | Whether commentary and insights are agent-written for v1 or template-driven | Quality, review load and liability | 14.11, 16.18 | Founder |
| FD-28 | Which jurisdictions and tax regimes are supported at launch | Sets the tax workstream's real scope | 17.13 to 17.16 | Founder |
| FD-29 | Which professional qualifications are required for statutory approval | Determines who may sign what | 18.12 | Founder |
| FD-30 | The deployment platform for staging and production | Gates 21.1 and the cost model | 21.1 | Founder |

Two rules for the register: a decision marked `Decided` must name where it was recorded; a decision that changes reopens every task it gated, and those tasks return to unchecked.

---

## Known Risks and Blockers

### Blockers, in order of what they stop

| # | Blocker | Stops | Owner | Mitigation |
| --- | --- | --- | --- | --- |
| 1 | No ERPNext adapter and no Site | Everything in Phase 2 | Workstream 5, 6 | Sequence 4, 5, 6 before any Phase 2 work; do not build finance features against a platform-owned ledger in the meantime |
| 2 | No secret store | Any production credential | Workstream 4 | Build the interface and the development provider first; the production provider is a founder decision |
| 3 | Agent Instance selection by role only | Correct attribution, client-scoped instances, Gate A | Workstream 3 | Fix before any client-scoped work is built on top of it |
| 4 | No chart of accounts, no posting path | Gate C | Workstreams 5, 7, 9 | Treat the chart as an onboarding artefact, not a code constant |
| 5 | No environment beyond local | Gate E | Workstream 21 | Stand up staging as soon as workstream 6 produces a Site |
| 6 | CI cannot run automatically | Every merge relies on local runs | Repo setting | Run the workflow manually before each merge and record the run; do not describe a change as CI-verified when it was not |

### Risks

| # | Risk | Impact | Mitigation |
| --- | --- | --- | --- |
| R1 | The target and the code describe different products: ERPNext per customer versus a self-contained draft ledger with an Odoo adapter | Every finance milestone built before the adapter is real is built twice | FAD-08: replace, do not extend. Freeze new features on the draft-ledger path |
| R2 | A wrong per-customer isolation assumption (shared Site, shared credential) | A data breach across clients | Gate B and Gate E isolation tests; one Site per client enforced by constraint |
| R3 | Extraction accuracy in Arabic is worse than assumed | Human review load makes the unit economics fail | Measure on a real corpus in 8.24 before pricing the package |
| R4 | Documentation drifts from the tree again | Agents plan work against a false baseline | Each gate requires a documentation check; the data dictionary is generated, never hand-edited |
| R5 | Cost per client exceeds the package price | The business loses money per client at scale | 19.6 and 21.17 make cost visible before launch |
| R6 | Self-hosted ERPNext operations exceed the team's capacity | Sites degrade or go unpatched | 6.11, 6.14, 19.8 and FD-19 force the operational question early |
| R7 | A single-person dependency on the founder for approvals | Throughput ceiling and a key-person risk | 7.19 records named approvers per client; 18.12 defines who else may approve |
| R8 | The status board and the portal are mistaken for working workflows | False confidence in progress | Section 5's rules; gates require executed evidence, not screens |
---

## Implementation Progress Summary

### How progress is counted

The only progress this document recognises is a checked task whose evidence exists and has been reviewed by someone other than the producer. Nothing else moves a number. The counts below are counts of tasks written, not of tasks done: every one of them is unchecked, and section 4 records what code exists at the baseline as a starting condition, not as progress.

### Overall

| Measure | Value |
| --- | --- |
| Phases | 3 |
| Workstreams | 21 |
| Tasks written | 1807 |
| Numbered implementation tasks | 1609 |
| Unnumbered acceptance and testing checkboxes | 198 |
| Tasks verified complete | 0 |
| Gates passed | 0 of 5 |
| Overall status | Not started |

### Phase level

| Phase | Workstreams | Tasks written | Verified complete | Status |
| --- | --- | --- | --- | --- |
| Phase 1: Foundation & Integration | 7 (1, 2, 3, 4, 5, 6, 7) | 683 | 0 | Not started |
| Phase 2: Full Finance Operations | 10 (8, 9, 10, 11, 12, 13, 14, 15, 16, 17) | 800 | 0 | Not started |
| Phase 3: Risk, Operations and Production Scale | 4 (18, 19, 20, 21) | 324 | 0 | Not started |

### Workstream level

| # | Workstream | Tasks written | Verified complete | Baseline state (section 4.3) | Status |
| --- | --- | --- | --- | --- | --- |
| 1 | Finalize Target Architecture | 133 | 0 | Partially implemented | Not started |
| 2 | Separate Company Agents from Client Finance Agents | 85 | 0 | Not implemented as a mechanism | Not started |
| 3 | Fix Agent Instance Isolation and Runtime | 68 | 0 | Implemented with a known defect | Not started |
| 4 | Build Secret Management | 63 | 0 | Missing | Not started |
| 5 | Build the ERPNext Integration Adapter | 119 | 0 | Missing | Not started |
| 6 | Build the ERPNext Provisioning System | 102 | 0 | Missing | Not started |
| 7 | Build Client Accounting Onboarding | 113 | 0 | Scaffold only | Not started |
| 8 | Build the Document Intelligence System | 120 | 0 | Partially implemented | Not started |
| 9 | Implement the First Complete General Ledger Workflow (WF-01) | 113 | 0 | Partially implemented | Not started |
| 10 | Build Accounts Payable | 79 | 0 | Missing | Not started |
| 11 | Build Accounts Receivable | 75 | 0 | Missing | Not started |
| 12 | Build Bank Reconciliation and GL Operations | 80 | 0 | Partially implemented | Not started |
| 13 | Build Month-End and Year-End Closing | 67 | 0 | Missing | Not started |
| 14 | Build Financial and Management Reporting | 77 | 0 | Partially implemented | Not started |
| 15 | Build Treasury and Cash Management | 53 | 0 | Missing | Not started |
| 16 | Build Financial Planning and Analysis | 68 | 0 | Missing | Not started |
| 17 | Build Specialized Financial Services | 68 | 0 | Missing | Not started |
| 18 | Activate Risk, Quality and Compliance | 76 | 0 | Not implemented as an operating department | Not started |
| 19 | Build Audit and Monitoring System | 84 | 0 | Partially implemented | Not started |
| 20 | Separate Company Admin and Client Portal | 69 | 0 | Partially implemented | Not started |
| 21 | Production Readiness and Scaling | 95 | 0 | Missing | Not started |

### What a reader may conclude from this table

- The programme is planned, not begun. The only thing this document proves is that the work is enumerated.
- A workstream with more existing code (9, 12, 14) is not closer to done. Its baseline describes code the gates do not accept as evidence.
- The shortest route to a first real result is workstreams 4, 5, 6, then 7, then 9. Everything else waits on those.

### How to record progress

1. A task is checked only in the change that supplies its evidence, and the evidence is named in that change.
2. A checked task without an evidence reference is reverted to unchecked by the reviewer.
3. A gate is marked passed only in a change that adds its evidence pack and records the founder's approval.
4. A blocked task names its blocker's ID from Known Risks and Blockers in the task line itself.
5. A decision that changes reopens every task it gated; those tasks return to unchecked.

---

## Source Documents and Repository References

### Documents inspected for this checklist

| Document | What it governs | Lines at the baseline |
| --- | --- | --- |
| `README.md` | Repository orientation, limitations, frontend description | 727 |
| `docs/master-blueprint.md` | Company charter, divisions, packages, authority matrix, lifecycle | 2,411 |
| `docs/service-delivery-blueprint.md` | WF-00 to WF-09, delivery procedures, SLAs | 2,142 |
| `docs/agent-workforce-specification.md` | 81 roles, missions, tools, authority, prohibitions | 2,952 |
| `docs/mvp-business-blueprint.md` | Business model, market, packages, pricing intent | 765 |
| `docs/dbi-001.md` | Database blueprint and its additions | 3,595 |
| `docs/data-dictionary.md` | Generated model reference | 999 |
| `docs/api-contracts.md` | API field contracts | 120 |
| `docs/tis-001-coverage.md` | What is unimplemented as distinct from unproven | 305 |
| `docs/architecture/architecture-gap-analysis.md` | Verified current state, gap matrix, findings register | 1,174 |
| `docs/architecture/ADR-001-frontend-application-boundaries.md` | Frontend boundaries and migration strategy | 624 |
| `docs/milestone-6.md` | Approval and security milestone record | 122 |
| `docs/milestone-7-frontend.md` | Founder dashboard milestone record | 109 |
| `docs/milestone-8-reporting-documents.md` | Reporting and documents milestone record | 288 |
| `docs/milestone-9-client-portal.md` | Client portal milestone record | 72 |
| `docs/deployment-config.md` | Deployment configuration and its unproven parts | 158 |
| `docs/operations/runbook.md` | Operations, secrets posture, backup | 104 |
| `docs/pack-v1-diff.md`, `docs/dbi-001-additions.md`, `docs/dbi-001-gap-diff.md`, `docs/dbi-001-spec.json` | Database pack changes | 176, 265, 55 |
| `docs/fo-02-canary.md`, `docs/realtime.md`, `docs/proposals/0001-account-code-mapping-key.md` | Canary, realtime and proposal records | 53, 44 |

### Code read for the baseline in section 4

| Path | What it established |
| --- | --- |
| `backend/app/agent_runtime/runner.py` | The instance selection defect and the run lifecycle |
| `backend/app/agent_runtime/gateway.py` | The 13 tools and their categories |
| `backend/app/modules/agents/models.py` | `AgentRole`, `AgentVersion`, `AgentInstance.client_id` |
| `backend/app/integrations/accounting/registry.py` | The empty adapter registry |
| `backend/app/integrations/accounting/base.py` | The adapter protocol and capability set |
| `backend/app/workflow_engine/engine.py` | The empty executor registry and the fail-closed behaviour |
| `backend/app/core/database.py` | The search path and the eleven schemas |
| `backend/migrations/versions/` | 38 revisions, head `0037_rls_coverage` |
| `backend/tests/` | 62 test files, 482 declared test functions |
| `frontend/file-status/src/status.generated.json` | The last recorded suite result and migration head |
| `.github/workflows/ci.yml` | Five jobs, `workflow_dispatch` only |

### External sources this checklist depends on and has not yet read

| Source | What it must settle | Task |
| --- | --- | --- |
| ERPNext and Frappe release documentation for the chosen version | API surface, support window, upgrade path | 1.14, 5.2 |
| The deployment platform's documentation | Environment, secret manager, object storage options | 4.3, 21.1 |
| The applicable data protection law for the jurisdictions served | Obligations, cross-border rules, breach notification | 21.2 |
| The tax authority guidance for each supported jurisdiction | Rates, deadlines, filing boundaries | 17.13 |

None of these has been read for this document. Each task that depends on one says so, and no figure in this checklist assumes a value from them.

### What was verified while writing this document

- [x] The repository was cloned and read at `4f90663ac65f2c6245e07b3b6b159eb810a01fc7`.
- [x] The counts in section 4.2 were produced by commands run against that tree, not copied from older documents.
- [x] The Agent Instance defect in section 4.4 was read in the current source, not inferred from an older finding.
- [x] All 21 workstreams are present, numbered as the founder's plan numbers them, with no merge or omission.
- [x] Every workstream carries an objective, a verified baseline, numbered tasks, dependencies, deliverables, acceptance criteria, required testing, evidence of completion and deferred decisions.
- [x] Every task is unchecked. No task is marked complete anywhere in this document.
- [x] No application source, model, migration, API contract, workflow, CI file or deployment file is changed by this document.

### What this document does not verify

- It does not verify that any existing capability works. It records what the tree contains and what the gates will require.
- It does not verify the 507-test figure; that is quoted from the generated status file at `6dc5edf` (section 4.5).
- It does not settle any decision in the Decision Register. Those are the founder's.
- It does not estimate effort, cost or calendar time. Those follow from the tasks, and inventing them here would create a promise the work has not earned.