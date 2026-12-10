# Architecture Gap Analysis and Implementation Roadmap

| Field | Value |
| --- | --- |
| Document | Architecture gap analysis against ADR-001 and the AI Finance Operations Agency target |
| Repository | `youssefsamir9449/ai-finance-operations-company` |
| Branch | `docs/architecture-gap-analysis`, cut from `main` at `100001f51b81b6078dccb416e4b7da957fb661a8` |
| Starting `main` SHA | `100001f51b81b6078dccb416e4b7da957fb661a8` ("Merge pull request #2 from youssefsamir9449/docs/maintenance-reconcile-frontend-docs-and-sync-root", committed 2026-12-10 12:21:24 +0200) |
| Analysis date | 2026-12-10 |
| Scope | Analysis and documentation only. No source, test, migration, CI or deployment file is modified by this change. |
| Supersedes | Nothing. It reconciles the findings register in ADR-001 section 2.6 and adds new findings. |
| Reference architecture | `docs/architecture/ADR-001-frontend-application-boundaries.md` on `main` at the SHA above |

Every claim carries the path it came from. Where a claim rests on a document rather than on code, the document is named. Where something could not be verified, it is labelled **UNVERIFIED** and the exact check that would settle it is given. Nothing in this document is a production-readiness statement.

Two conventions used throughout:

- **Status** is one of `Implemented`, `Partially implemented`, `Missing`, `Inconsistent`, `Unverified`, `Deferred by decision`, as section 5 of the task defines them.
- **Confidence** is `High` (read in code and exercised by a test), `Medium` (read in code, not behaviourally tested), `Low` (inferred from documentation or incomplete evidence).

---

## 0. Preflight, as required by section 1 of the task

| Check | Result | Evidence |
| --- | --- | --- |
| Current branch and working tree at the start | `main`, clean, no local modifications | `git status --porcelain` empty before the branch was created |
| PR #1 merged into `main` | Yes | merge commit `50d3ad7` "Merge pull request #1 from youssefsamir9449/docs/adr-001-frontend-application-boundaries"; PR head `af68fed` |
| PR #2 merged into `main` | Yes | merge commit `100001f`, which is the current `main` head; PR head `dd63dc2` |
| Starting from the latest `main` | Yes | branch `docs/architecture-gap-analysis` created from `100001f` |
| Exact starting SHA recorded | `100001f51b81b6078dccb416e4b7da957fb661a8` | `git rev-parse HEAD` after checkout |
| ADR-001 exists on `main` | Yes | `git cat-file -e origin/main:docs/architecture/ADR-001-frontend-application-boundaries.md` succeeds; 579 lines |
| Complete ADR read | Yes | Read in full, including the findings register in section 2.6, the security section 8 and the open decisions in section 13 |
| No earlier agent report used as evidence | Yes | Every statement below was re-derived from the tree at `100001f`; the prior task reports were not treated as facts about the repository |

The founder's message states PR #2 is merged. It was verified rather than taken as given: the merge commit is the current `main` head, and PR #2's own commit `dd63dc2` is its second parent.

---

## 1. Executive Summary

### 1.1 What this repository is today

It is a single-repository, single-database operations platform for an AI finance agency, with a working backend skeleton and a live frontend, and no accounting system connected to it at all.

Verified in code: 67 mapped tables across eleven Postgres schemas, 38 Alembic revisions (head `0037_rls_coverage`), 175 route registrations, 40 permission codes, 13 agent tools behind a gateway, a workflow engine with leases and a transactional outbox, an approval engine with payload-hash binding, agent sessions with a 30-day content retention rule, and forced row level security on every table that carries `client_id`. The backend is 17,855 lines under `backend/app`. The frontend is 12,358 lines under `frontend/src`, serving 16 founder tabs and 9 client portal tabs behind one authentication gate. CI has five jobs and is started manually with `workflow_dispatch` (not automatically on pull requests).

Verified absent: any reference to ERPNext anywhere in the repository (`grep -ri erpnext` returns nothing), any provisioning code, any per-customer database or site, any configured accounting provider, any chart of accounts, any invoice ingestion, any report rendering or delivery, any secret store, and any environment beyond local development.

### 1.2 Maturity, stated without a score

The platform is a **strong internal-operations foundation with no client books behind it**. The parts that decide who may see what, what an agent may do, and what an approval must record are built and tested. The parts that connect the agency to a client's actual accounting system are absent, so every finance screen today shows records the platform itself created, not data from a customer's ledger.

That is the correct reading of the code. A screen exists for the general ledger, accounts payable work, reconciliations, reporting and closing, and the tables behind several of them are real. None of it reaches an external accounting system, and no document in the repository claims otherwise: `docs/tis-001-coverage.md` states that nothing is ever posted to an external system and that no chart of accounts exists.

### 1.3 Main architectural strengths

1. **Tenant isolation is enforced in the data layer, not the UI.** `clients.id` is the tenant; every client-scoped table carries `tenant_id`; RLS is enabled and forced; the runtime role `acos_app` owns nothing and has no `BYPASSRLS`; scope is set per transaction from the persisted user record (`backend/app/core/deps.py::get_principal` calls `apply_scope`). CI proves the runtime role sees zero rows without a scope (`.github/workflows/ci.yml`, migrations job).
2. **Authorisation is checked per route, and the check is itself tested.** `backend/tests/test_permission_coverage.py` walks the routers with `ast` and fails a route that declares no `require(...)`; `backend/tests/test_permission_matrix.py` walks the live app and fails a route that answers a caller lacking its permission; `backend/tests/test_body_tenant_guards.py` fails a handler that accepts a `client_id` in a body without reaching `ensure_tenant_access` or `effective_tenant_filter`.
3. **Agent actions cannot authorise themselves.** The tool gateway is the only route from a model to a protected system (`backend/app/agent_runtime/gateway.py`), every restricted tool refuses without an approved request, and the approval engine compares a canonical payload hash at execution time (`backend/app/approval_engine/service.py::payload_hash`).
4. **The workflow engine is durable by construction.** Every transition writes a `task_events` row and an outbox row in the same transaction; runs are claimed with a conditional `UPDATE` lease (`backend/app/workflow_engine/engine.py`), so a stopped worker loses nothing.
5. **Figures and copies are generated, not typed.** The status board's numbers come from a pytest junit and the Alembic graph (`backend/scripts/build_status.py`), and the File's 21 source copies are written by `backend/scripts/sync_file_sources.py`, with both checked in CI.
6. **The documents state what is unproven.** `docs/tis-001-coverage.md`, `docs/deployment-config.md` and `docs/operations/runbook.md` label each capability PROVEN, UNPROVEN or NEEDS ACCOUNT. That is rare and it is the reason this analysis could be done quickly and honestly.

### 1.4 Main blockers

| Blocker | Why it blocks | Evidence |
| --- | --- | --- |
| No accounting system integration, and no ERPNext reference at all | The business operates client books in an isolated ERPNext Site per customer. Nothing in the repository names ERPNext, and the only adapter written is Odoo, which is unregistered and has never been connected. | `grep -ri erpnext .` empty; `backend/app/integrations/accounting/registry.py` `_ADAPTERS = {}`; `backend/app/integrations/accounting/odoo.py` |
| No provisioning path from a client to an isolated Site or database | Multi-tenant target is one Site and database per customer. Today there is one shared database and no code that creates anything per customer. | no `provision` in `backend/`; `core.client_accounting_configurations` holds only free-text `accounting_system` and `external_entity_reference` |
| No secret storage | A per-customer ERPNext key cannot be held today: configuration is environment variables only, and no secret manager exists. | `backend/app/core/config.py` (env only); `docs/operations/runbook.md` line 97: secrets management UNPROVEN |
| No chart of accounts, no invoices, no report rendering or delivery | Journal promotion refuses without mapping rules; accounts payable has no invoice object; a released report is never rendered or sent. | `docs/milestone-8-reporting-documents.md` sections 4 and 6; `docs/milestone-9-client-portal.md` "Not built" |
| The Status Dashboard's app view depended on a host outside the repository | Until FIT-1 the published File's application tab signed in against an external API host. On 2026-12-10 at 12:25 EET that host answered HTTP 502. The demonstration now runs on synthetic fixtures with no host and no transport, so the dependency is gone; the 502 stays as a dated observation in F-06. | `frontend/file-status/src/api/client.ts`; section 8.2 |

### 1.5 Top risks

1. **The target architecture and the code are describing different products.** The target is ERPNext per customer; the code is a self-contained ledger-lite with an Odoo adapter. Every finance milestone built before this is settled will be built twice.
2. **Credentials without a secret store.** The moment a real per-customer ERPNext key exists, it must live somewhere that is not `backend/.env` and not a database column. No such place exists.
3. **A published page that depended on a tunnel (resolved by FIT-1).** Until FIT-1 the File's app view was coupled to a preview host outside the repository, and the coupling was invisible to CI; it materialised as HTTP 502 on 2026-12-10 at 12:25 EET. FIT-1 removed the host and the network dependency: the demonstration now answers from synthetic fixtures in the page, CI fails if a host or a transport returns to the File's sources, and finding F-06 is closed. The 502 stays recorded as a dated observation.
4. **Documentation that contradicted code in four places, now corrected** (section 5, findings F-01 to F-04, resolved by R4 in section 8.4 and evidenced in section 13.9). Each one was the kind that makes an agent or a person do the wrong work confidently. F-05 is a dated ADR observation that is deliberately preserved, not an unresolved active contradiction. This is not a claim that every historical documentation issue in the repository has been eliminated: section 5.3 records the contradiction R4 left standing because it fell outside its scope, and its closure by R5.
5. **The client-facing surface is inside the founder bundle.** A client identity downloads founder code today. ADR-001 records the boundary; the code does not yet honour it.

### 1.6 Recommended next milestone

**Milestone 10: Accounting Integration Foundation: a secure per-client accounting binding behind a secret store.** Named once, with its reasoning, in section 8.5. What it establishes: a per-client accounting binding that resolves to one provider, one Site reference and one credential reference held by name; the secret store interface with a local development provider and a refusal to start outside development without a production provider; one provider adapter behind the existing protocol; and a connection verification path proven against a stub transport. What it does not establish is a live connection to a customer's books: a real Site and a production credential need the hosting decision FD-3, the secret provider recorded as FD-2, and M11's provisioning. One safety fix was sequenced before it and is not a milestone: R1, the missing-executor fail-closed guard in section 8.1. It has landed (PR #4, merge `1fea6c3`), so an unregistered task type now fails explicitly and non-retryably instead of completing a step it did no work for; what it did not do is register a business executor, which is M12.

It comes first because the product's core promise is that the agency operates a client's books, and today there is no path from a client record to any accounting system. Everything downstream in the target architecture (accounts payable, close, reporting with real numbers, agent workflows over real ledgers) is blocked behind it, and it is the only milestone that both creates a new capability and closes the two P1 security gaps (no secret store, no per-tenant integration identity) that the capability would otherwise create.

---

## 2. Verified current-state architecture

Everything in this section was read in the tree at `100001f`. Tests are named where they exist; where a behaviour rests on code without a test, the confidence is Medium.

### 2.1 Applications

```mermaid
flowchart TB
  subgraph repo["One repository"]
    A["frontend/ (Vite + React)<br/>index.html to src/main.tsx<br/>src/root.tsx gate"]
    A -->|corporate_scope true| S["Shell: 16 founder tabs"]
    A -->|corporate_scope false| P["PortalShell: 9 client tabs"]
    A --> B["App.tsx blueprint deck<br/>static sample data"]
    F["frontend/file-status/<br/>Instinct Files project"]
    F --> F1["board.tsx<br/>generated status board"]
    F --> F2["root.tsx<br/>the real app, same gate"]
    F2 --> F3["api/client.ts<br/>Demo Stub over synthetic<br/>fixtures, no network"]
    B2["backend/ FastAPI"] --> DB[("PostgreSQL 16<br/>9 schemas, 67 tables<br/>RLS forced")]
    S -->|/api/v1| B2
    P -->|/api/v1| B2
    B2 -->|static mount /app| A
    B2 --> AR["agent_runtime<br/>runner, gateway, budgets"]
    B2 --> WE["workflow_engine<br/>lease, outbox, retry"]
    B2 --> AE["approval_engine"]
    B2 --> SE["security_engine<br/>5 kill switches"]
    AR -->|httpx, OPENAI_API_KEY| M["OpenAI chat completions"]
    B2 --> INT["integrations/<br/>adapter protocol + Transport seam<br/>registry EMPTY"]
    INT -.->|nothing connected| EXT["no accounting system"]
  end
```

| Application | Build | Entry | Serves | State |
| --- | --- | --- | --- | --- |
| Company Admin (`frontend/`) | `vite build`, output `frontend/dist` | `frontend/index.html` to `src/main.tsx` to `src/root.tsx` | the API mounts it at `/app` (`backend/app/main.py`) | Implemented, in use |
| Client Portal | none of its own | `frontend/src/live/portal.tsx`, selected by `root.tsx` | inside the Company Admin bundle | Partially implemented: 9 wired tabs, not a separate application |
| Status Dashboard (`frontend/file-status/`) | Files platform renderer | `src/App.tsx` | `https://files.instinct.com/9b29z7hceo6b` | Implemented and published; the application demonstration runs on synthetic fixtures through a Demo Stub and reaches no host (FIT-1, ADR-001 section 6.2) |

### 2.2 Backend structure

`backend/app/api.py` includes 20 routers: health, auth (identity), organization, agents, clients, permissions, security, approvals, budgets, tasks, workflows, documents, finance, integrations, reporting, support, sessions, exceptions, dashboard, and the task run router. That is 175 route registrations in total (170 in `modules/*/router.py`, 3 in `tasks/run_router.py`, 2 in `core/health.py`).

Engines sit beside the modules and are imported by them, not the other way round: `agent_runtime/`, `approval_engine/`, `security_engine/`, `workflow_engine/`. `backend/app/tool_gateway/` exists as a package holding only an empty `__init__.py`; the gateway itself is `agent_runtime/gateway.py`.

Separation, assessed against the six responsibilities the task names:

| Responsibility | Where it lives | Assessment |
| --- | --- | --- |
| Identity and access management | `modules/identity`, `core/security.py`, `core/deps.py`, `modules/permissions` | Clean seam: two providers behind one `IdentityProvider` protocol; permissions reloaded per request |
| Agency control plane | `modules/organization`, `modules/clients`, `modules/engagements`, `modules/budgets`, `modules/agents` | Exists, but "control plane" stops at records; nothing provisions or controls an external system |
| Customer and tenant management | `modules/clients` (`core.clients`, `core.client_entities`) plus `identity.client_memberships` | Present as data; no lifecycle automation, no offboarding |
| Accounting integration layer | `integrations/accounting/{base,odoo,registry}.py`, `integrations/transport.py`, `modules/integrations/router.py` | Seam only. Registry empty, no transport implementation |
| Agent and workflow execution | `agent_runtime/`, `workflow_engine/`, `modules/tasks`, `modules/workflows` | Real execution machinery; no business executors registered |
| Audit and operational monitoring | `modules/audit`, `modules/dashboard`, `monitoring.*` tables | Append-only audit exists; no read API, no metrics export, no alerting |

Oversized modules worth noting, with line counts: `modules/finance/router.py` (858), `shared/seed/bootstrap.py` (637), `modules/documents/router.py` (545), `modules/clients/router.py` (531), `workflow_engine/engine.py` (517), `integrations/accounting/odoo.py` (507), `agent_runtime/gateway.py` (451), `modules/agents/router.py` (461).

### 2.3 Identity, sessions and authorisation

- **Providers.** `LocalPasswordProvider` (bcrypt + HS256 JWT, 60-minute access token) and `OIDCProvider` (JWKS, issuer, audience) behind `IdentityProvider` (`backend/app/modules/identity/provider.py`). `AUTH_PROVIDER` selects one. `Settings.assert_runtime_safe` refuses to boot outside development with local auth, a short `JWT_SECRET`, or missing OIDC issuer and audience (`backend/app/core/config.py`).
- **Principal.** Built server-side from the persisted user: `corporate_scope = bool(user.is_founder)`, `tenant_id` from the user row, permissions loaded per request (`load_permissions`), so a revoked grant takes effect immediately.
- **Session revocation.** `_assert_session_active` refuses a token whose `identity.user_sessions` row is missing or revoked (`backend/app/core/deps.py`). OIDC tokens carry no local session and skip the check, by design.
- **Permission model.** 40 codes: 10 resources times 4 action categories, generated by `build_catalog()` in `backend/app/core/permissions.py` and seeded into `security.permission_catalog`. `require(...)`, `require_any(...)`, `require_corporate` guard routes; `ensure_tenant_access` answers 404, not 403.
- **Gaps.** No MFA, no workload identity per agent (TIS-001 Part 14.3), no secrets manager (Part 14.4). The OIDC path has never run against a tenant.

### 2.4 Tenant model and isolation

- One PostgreSQL database, one set of schemas (`core`, `identity`, `security`, `ops`, `docs`, `knowledge`, `finance`, `integrations`, `audit`, `monitoring`, `app`).
- `core.clients.id` **is** the tenant id (`backend/app/modules/clients/models.py` docstring). `TenantScopedMixin` adds `tenant_id` to client-scoped tables. `core.client_entities` models legal entities under a client, with `is_primary`, `functional_currency`, `accounting_framework`.
- `apply_scope` sets `app.tenant_id` and `app.corporate_scope` as transaction-local settings; policies read them. Two predicate shapes are used: `corporate_scope OR client_id = tenant`, and a derived predicate for `ops.task_dependencies` that reaches the tenant through its task (`backend/migrations/versions/0037_rls_coverage.py`).
- `backend/tests/test_rls_coverage.py` walks `pg_class`/`pg_policy` and fails when a `client_id` table lacks forced RLS or any policy, and probes `ops.task_dependencies` directly.
- What this proves and does not prove is set out in section 6.

### 2.5 Client and organisation management

| Capability | State | Evidence |
| --- | --- | --- |
| Customers | Implemented as records | `core.clients`, 9 lifecycle states (`prospect` to `archived`) |
| Legal entities | Implemented as records | `core.client_entities` |
| Departments, positions, reporting lines | Implemented | `core.departments`, `core.positions`, `core.reporting_relationships`, seeded from `backend/app/shared/seed/data/departments.json` |
| Users, memberships, roles | Implemented | `identity.users`, `identity.client_memberships`, `identity.user_roles`, `identity.roles` |
| Onboarding | Partial | `core.client_readiness_checks` exists; no workflow drives it |
| Offboarding and data retention | Missing | `docs/tis-001-coverage.md` Part 18 scenario 12: "no offboarding path, no data-retention procedure" |
| Client accounting configuration | Partial | `core.client_accounting_configurations`: `accounting_system` (free text), `external_entity_reference`, `base_currency`, `fiscal_year_start_month`, `status`. Nothing consumes it |

### 2.6 AI agent workforce

| Capability | State | Evidence |
| --- | --- | --- |
| Agent registry | Implemented | `core.agent_roles`, `agent_versions`, `agent_prompts`, `agent_tool_profiles`, `agent_instances`, `agent_permissions`; 81 roles seeded from `backend/app/shared/seed/data/roles.json` |
| Identity and versions | Implemented | role to version to prompt; `POST /agents/{id}/versions`, `/approve` |
| Capabilities and tools | Implemented, narrow | 13 tools in `agent_runtime/gateway.py`: 4 read, 1 preparation, 2 controlled write, 6 restricted (5 refuse unconditionally, `execute_payment` refuses without an approval and has no payment path behind it) |
| Execution lifecycle | Implemented | `agent_runtime/runner.py`: load, build context, call model, route tools, validate output, record usage and cost |
| Model provider abstraction | Partial | `ModelClient` protocol with `OpenAIClient`; an OpenAI Agents SDK adapter exists (`agent_runtime/sdk.py`) but the runner uses the direct client and no live call has ever run |
| Budgets and cost | Implemented | `monitoring.budgets`, `usage_records`, `cost_records`; warn 70, throttle 85, stop 100 percent; increase needs a second founder's approval |
| Human-in-the-loop | Implemented | gateway asks `approval_engine` before a controlled or restricted action; payload hash re-checked at execution |
| Safety and output validation | Implemented | `jsonschema` validation, prompt-injection labelling of document content, secrets excluded from prompts (`tests/test_security_controls.py`) |
| Agent sessions | Implemented | `core.agent_sessions`, `_turns`, `_metadata`; 30-day content purge, 12-month metadata purge (`modules/sessions/retention.py`) |
| Evaluation, execution history UI, governed activation | Missing | `docs/tis-001-coverage.md` Part 15 lists them as not built |

The honest summary: this is a real execution engine for one agent at a time, with no business task types wired to it. `POST /tasks/{id}/run` reaches `runner.run_task`, which needs an OpenAI key that no environment holds; without one it answers 503 (`MissingApiKey` is mapped to `Unavailable`).

### 2.7 Tasks, workflows and approvals

- **Tasks.** Create, list, get, patch, assign, cancel, retry, events, evidence; `ops.task_dependencies` with dependency types; `ops.task_handoffs`. State changes write `ops.task_events`.
- **Workflows.** `ops.workflow_definitions`, `workflow_versions`, `workflow_runs`, `workflow_steps`; create, version, activate, start run, pause, resume, cancel.
- **Execution.** `workflow_engine/engine.py` claims a run with a lease, executes only on `ready -> in_progress`, writes task events and outbox rows in one transaction. Retry policy classifies failures (`workflow_engine/retry.py`). The consumer is idempotent through `ops.consumed_events`.
- **The gap that matters.** At the baseline, `EXECUTORS` was an empty registry and `executor_for()` fell back to `_default_executor`, which returned `{"status": "ok", "task_code": ...}`: no business step did any work, and the run recorded that it did. The registry is still empty, so no business step does any work now either. What R1 changed (PR #4, section 8.1) is the consequence of that: `executor_for()` raises `MissingExecutor` for an unregistered task type and the step, the task and the run are recorded failed. A workflow run still does not bookkeep, reconcile, extract, or post anything, and it no longer claims that it did.
- **Queue.** In-process by default; a Redis transport is written but has never run (no Redis in the environment). The worker is a process someone starts (`python -m app.workflow_engine.worker`), not a daemon.
- **Approvals.** `security.approval_policies`, `approval_requests`, `approval_decisions`; five named queues; segregation of duties; expiry; escalation; payload-hash binding; audit event per transition (`modules/approvals`, `approval_engine/service.py`).

### 2.8 Accounting operations, capability by capability

The task asks for seven levels per area. This is what the tree supports.

| Area | UI | API and persistence | Business logic | External system | Automated or agent-driven | Validation and approval | End-to-end tested |
| --- | --- | --- | --- | --- | --- | --- | --- |
| General ledger | Yes (`#ledger`) | Yes (`journal_drafts`, `journal_draft_lines`) | Yes: balanced draft enforced in `finance/service.py` | No | Tool `save_journal_draft` exists; no posting path | Promotion needs an approved request | Yes for drafts (`tests/test_transaction_drafts.py`, `test_promotion.py`) |
| Accounts payable | No | No invoice object | No | No | No | No | No (`docs/tis-001-coverage.md`: "no invoice ingestion exists") |
| Accounts receivable | No | No | No | No | No | No | No |
| Bank reconciliation | Yes (`#reconciliations`) | Yes (`reconciliation_runs`, `reconciliation_items`) | Partial: unmatched items kept, completion endpoint | No feed; CSV statement import only (`integrations/banking/statements.py`) | No | No | Yes for the API (`tests/test_banking_statements.py`) |
| Financial close | No dedicated screen | `finance.closing_periods` model only | No | No | No | No | No |
| Financial reporting | Yes (`#reports`, portal Reports) | Yes (`reporting_runs`) | Two states: review and delivery | No rendering, no delivery | No | Release needs an approved request | Yes for the state machine (`tests/test_reporting.py`) |
| Fixed assets | No | No | No | No | No | No | No |
| Tax operations | No | No | No | No | No | No | No |
| Management reporting | Partial, dashboard only | `dashboard/*` endpoints | Counts, not statements | No | No | No | Yes for the counts |
| Budgeting and forecasting (client) | No | `monitoring.budgets` is agent cost control, not client budgets | No | No | No | Increase needs approval | Cost budgets only |
| Document processing | Yes (`#documents`) | `docs.documents`, `document_versions`, `document_extractions` | Checksums, scan gate, extraction queue | No | Extraction provider is `none` | Validation decision per extraction | Yes for upload, scan gate, versions (`tests/test_documents_api.py`) |
| Journal preparation and validation | Yes | `finance.transaction_staging` to journal draft | Deterministic mapping rules, refusal paths | No | Classification provider is `none` | Promotion needs an approved request | Yes (`tests/test_promotion.py`) |

Two things this table must not be read as saying: a filled "UI" cell means a screen exists, not that the workflow behind it runs, and a filled "API and persistence" cell means the platform can store its own records, not that a client's books are anywhere in it.

### 2.9 Documents and financial data

Implemented: upload ticket (15 minutes, signed, tenant-named), content stored on a filesystem path (`DOCUMENT_STORAGE_PATH`, default `var/documents`), sha256 checksums compared on write, versions, download ticket, scan gate that fails closed (`pending_scan` stays until a scanner verdict; no scanner provisioned means `POST /documents/{id}/scan` answers 503 and extraction is refused), extraction queue with a review decision, tenant check on every document read (404 for another tenant's document).

Missing: object storage, real malware scanning, OCR or model extraction (`EXTRACTION_PROVIDER` is `none`), retention and deletion policy, download audit beyond the audit event written on scan.

### 2.10 Audit, observability and operations

- **Audit.** `audit.audit_events` and `audit.access_logs`; `modules/audit/service.py::record`; append-only enforced by a trigger and revoked `UPDATE`/`DELETE` for the runtime role (migration 0013). Denied requests and failed logins are recorded on their own transaction so a rollback cannot erase them. **No read API**: `modules/audit` has `models.py` and `service.py` only, no router, so audit events cannot be read through the API at all.
- **Logging.** Structured logging in the worker and version reporting (`core/pg_version.py`). No log shipping.
- **Metrics, tracing, alerting, SLA.** Absent (`docs/tis-001-coverage.md` Part 16).
- **Health.** `GET /health` and `GET /health/db` (server version, runtime role, count of tables with RLS).
- **Backup and restore.** `tests/test_dump_restore.py` proves dump, restore, per-table digest comparison, RLS and grant survival. No PITR, no WAL archiving, no script, no bucket.
- **Environment separation.** Development exists; staging and production are documented and never deployed (`docs/operations/runbook.md`).
- **Secrets.** Environment variables only. CI scans the working tree for credential shapes (`.github/workflows/ci.yml`, `secrets` job).

### 2.11 Testing and delivery

| Item | Value | Evidence |
| --- | --- | --- |
| Backend test files | 64 | `backend/tests/*.py` |
| Test functions declared | 461 | `grep -c "^def test_"` across the suite |
| Last recorded suite result | 486 passed, 1 skipped, 0 failed | `frontend/file-status/src/status.generated.json`, generated 2026-12-10T12:15:14+02:00 from a run at `50d3ad7` |
| Migration chain | 38 revisions, head `0037_rls_coverage` | `backend/migrations/versions/` |
| CI jobs | 5: backend tests, frontend typecheck and build, migration chain from an empty database, credential scan, API image build | `.github/workflows/ci.yml` |
| Frontend checks | `npm run typecheck` covers both tsconfig projects; `npm run build` | `frontend/package.json` |
| Synchronization check | `python3 backend/scripts/sync_file_sources.py --check` prints "all 21 File copies match frontend/src" | run in this analysis, exit 0 |

The 486 figure is **quoted from the generated file, not measured by this analysis**. Dependencies are not installed in the analysis environment and installing them is prohibited by section 11 of the task, so no test was executed here. What was run is listed in section 13.3.

---

## 3. Target-state architecture

This section translates ADR-001 and the founder's working business architecture into one picture, and labels each element `current`, `target`, or `deferred`. It changes none of the founder's assumptions. Where the repository contradicts one, the conflict is recorded in section 3.3 and carried as a finding.

```mermaid
flowchart TB
  subgraph FE["Frontend applications (ADR-001)"]
    CA["Company Admin<br/>current: frontend/<br/>target: apps/company-admin/"]
    CP["Client Portal<br/>current: portal.tsx inside the admin bundle<br/>target: apps/client-portal/"]
    SD["Status Dashboard<br/>current: frontend/file-status/<br/>target: apps/status-dashboard/ if the platform allows"]
  end
  subgraph BE["Central platform (control plane)"]
    API["FastAPI /api/v1"]
    IDN["Identity and permissions<br/>current: local JWT + OIDC seam"]
    TR["Tenant registry<br/>current: core.clients + client_entities"]
    AWR["Agent and workflow runtime<br/>current: real machinery, no business executors"]
    AUD["Audit and monitoring"]
    PROV["Provisioning service<br/>TARGET, absent"]
    SEC["Secret store<br/>TARGET, absent"]
  end
  subgraph TEN["Per customer"]
    S1["ERPNext Site + database (customer A)<br/>TARGET, absent"]
    S2["ERPNext Site + database (customer B)<br/>TARGET, absent"]
    E1["Legal entities inside one Site<br/>current: core.client_entities rows only"]
  end
  CA --> API
  CP --> API
  SD -.->|synthetic data only, FIT-1| SD
  API --> IDN
  API --> TR
  API --> AWR
  API --> AUD
  PROV -->|creates and configures| S1
  PROV -->|creates and configures| S2
  SEC -->|per-tenant credentials| PROV
  AWR -->|adapter calls, via Transport| S1
  AWR -->|adapter calls, via Transport| S2
  TR --- E1
  DB[("Platform database<br/>current: one shared PostgreSQL with RLS<br/>target: stays the control plane, not client books")]
  API --> DB
```

### 3.1 The target, element by element

| Element | Target | Current | Label |
| --- | --- | --- | --- |
| Company Admin | internal operating system: founder dashboard, client management, agent registry, tasks, workflows, approvals, commercial operations, audit | `frontend/`, 16 tabs, 15 wired to the API and the blueprint deck static | current, in the right place by responsibility |
| Client Portal | separate application with its own build and deployment | `frontend/src/live/portal.tsx`, 9 tabs, inside the admin bundle | current but wrongly bundled |
| Status Dashboard | engineering status from generated figures, plus a synthetic demonstration through a Demo Stub | published File, board generated, demonstration on synthetic fixtures with no network call | current and compliant since FIT-1 (R2) |
| Central backend | control plane: identity, tenant registry, agents, workflows, approvals, audit | exists, minus provisioning and credentials | partial |
| Tenant registry | customer, legal entities, memberships, lifecycle | `core.clients`, `core.client_entities`, `identity.client_memberships` | partial: data model yes, lifecycle automation no |
| Identity and permissions | OIDC in staging and production, RBAC, tenant context per request | local JWT plus OIDC seam, 40 permission codes, per-request scope | partial: mechanism built, no tenant exists |
| Agent and workflow runtime | execution engine over real client books with human gates | engine, gateway, approvals, budgets built; no business executors; no external system | partial |
| ERPNext integration | per-customer Site, adapter, credentials, health | no ERPNext reference; one unregistered Odoo adapter | missing |
| Provisioning | create and configure a Site and database per customer | nothing | missing |
| Multiple legal entities per Site | one Site, several companies, each mapped | `core.client_entities` rows with no external mapping | partial |
| Audit and monitoring | audit trail, metrics, alerting, per-tenant visibility | append-only audit with no read API; no metrics or alerting | partial |
| Shared packages | only when a second consumer exists | none, and none justified yet | deferred by decision |

### 3.2 What the target does not require

Recording this so a later agent does not build it: the target does not require `apps/` or `packages/` to exist now (ADR-001 section 5.5 and 10), does not require microservices, and does not require the platform database to hold client books. In the target, the platform database stays the control plane and the client's ledger lives in that client's ERPNext Site. That distinction is what makes the ERPNext gap the central one rather than a detail.

### 3.3 Conflicts between the target and the repository

| ID | Conflict | Consequence | Where it goes |
| --- | --- | --- | --- |
| C-01 | Target: each customer has an independently isolated ERPNext Site and database. Repository: one shared PostgreSQL, tenant isolation by row, no accounting instance anywhere. | The platform can store records about a client but cannot hold, read or write that client's books. Every finance workflow is a rehearsal until this exists. | P1, roadmap M10 and M11 |
| C-02 | Target names ERPNext. The only accounting adapter in the repository is Odoo (`backend/app/integrations/accounting/odoo.py`, 507 lines, 28 tests), and `grep -ri erpnext` over the whole tree returns nothing, including every specification document. | If ERPNext is the decision, the Odoo adapter is a second provider to keep or retire; if Odoo is acceptable, the target assumption is wrong. Building further on either without a decision risks doing it twice. | Founder decision FD-1 |
| C-03 | Target: the platform manages onboarding, provisioning and operational monitoring per customer. Repository: lifecycle states and readiness checks exist; no provisioning, no offboarding, no retention procedure. | A customer can be recorded but not stood up or wound down. | P1, roadmap M11 and M12 |
| C-04 | Target: one customer Site can contain several legal entities. Repository: legal entities are rows (`core.client_entities`), and the only external reference (`core.client_accounting_configurations.external_entity_reference`) sits on the client, not the entity. | With one Site holding several companies, the mapping has to be entity-level or two entities will resolve to one external company. | P1, roadmap M10 |
| C-05 | Target: tenant isolation enforced by backend and data layer. Repository: it is. | No conflict. Recorded because it is the platform's strongest asset and the foundation the rest can be built on. | strength |
| C-06 | Target: the Status Dashboard demonstrates through a synthetic Demo Stub. Repository: it does, since FIT-1, with no host and no transport. | No conflict now. It was a P1 deviation until the stub landed; the dated 502 observation is kept in F-06 rather than deleted. | closed by R2/FIT-1; F-06 records the history |

---

## 4. Domain-by-domain gap matrix

Status vocabulary and confidence are as defined at the top. "Evidence" names the path that decides the cell.

| Domain | Current state | Target state | Gap | Status | Priority | Evidence | Confidence |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Frontend boundaries | 3 surfaces in 2 builds, portal inside the admin bundle, File carries 21 copies | 3 independently built applications, no cross-imports | Portal is not an application; the File's sharing mechanism is copy-based | Partially implemented | P2 | `frontend/src/root.tsx`, `frontend/src/live/portal.tsx`, `backend/scripts/sync_file_sources.py`, ADR-001 sections 5 and 10 | High |
| API contracts and types | `frontend/src/api/types.ts` hand-maintained, nothing generates it, `shared-contracts/` placeholders | one contract source consumed by all applications | Drift reaches a screen, not CI | Inconsistent | P2 | `frontend/src/api/types.ts`; `shared-contracts/{api,enums,schemas,events}/README.md` | High |
| Identity | local password + JWT, OIDC seam, per-request permission load, session revocation | OIDC in staging and production with MFA | No tenant, no MFA, OIDC path unproven, no workload identity | Partially implemented | P1 | `backend/app/modules/identity/provider.py`, `backend/app/core/config.py::assert_runtime_safe`, `docs/deployment-config.md` "Identity" | High |
| Tenant model | shared database, `clients.id` is tenant, RLS forced, corporate scope bypasses filters by design | platform control plane with per-tenant books | Platform tenancy exists; per-tenant books do not | Partially implemented | P1 | `backend/app/modules/clients/models.py`, `backend/app/core/database.py::apply_scope`, `backend/migrations/versions/0002_row_level_security_and_grants.py` | High |
| RLS structural coverage | every `client_id` table forced, at least one policy each, catalog walk in CI | same | none found | Implemented | P2 | `backend/tests/test_rls_coverage.py`, `0037_rls_coverage.py`, CI migrations job | High |
| RLS policy correctness | hand-written predicates, two shapes, no enumerating test | predicates proven per table | correctness rests on review plus behavioural samples | Partially implemented | P1 | `0002_...py`, `0037_...py`, `backend/tests/test_tenant_isolation.py` | Medium |
| Application authorisation | `require(...)` per route, AST coverage test, live 403 matrix test, body tenant guard test | same | none found | Implemented | P2 | `test_permission_coverage.py`, `test_permission_matrix.py`, `test_body_tenant_guards.py` | High |
| Organisation and client management | records for customers, entities, departments, positions, memberships | lifecycle with onboarding and offboarding | no provisioning, no offboarding, no retention procedure | Partially implemented | P1 | `core.clients`, `core.client_entities`, `core.client_readiness_checks`; `docs/tis-001-coverage.md` Part 18 #12 | High |
| ERPNext integration | nothing, anywhere | per-customer Site through an adapter | total absence | Missing | P1 | `grep -ri erpnext` empty; `backend/app/integrations/accounting/registry.py` | High |
| Accounting adapter framework | protocol, capability set, registry, Transport seam, one Odoo adapter, stub-transport tests | at least one registered, connected provider | nothing registered, no transport implementation, no credentials | Partially implemented | P1 | `integrations/accounting/{base,odoo,registry}.py`, `integrations/transport.py`, `tests/test_odoo_adapter.py` | High |
| Tenant provisioning | nothing | create and configure a Site and database per customer | absent | Missing | P1 | no `provision` anywhere in `backend/` | High |
| Secrets management | environment variables, tree scanned for credential shapes | a store per environment, per-tenant credentials referenced not embedded | absent | Missing | P1 | `backend/app/core/config.py`; `docs/operations/runbook.md` line 97 | High |
| Agent registry | roles, versions, prompts, tool profiles, instances, permissions; 81 roles seeded | same plus governed activation and evaluation | activation is a status change, not an approval; no evaluation | Partially implemented | P2 | `modules/agents`, `backend/app/shared/seed/data/roles.json` | High |
| Agent runtime | runner, gateway, validation, usage and cost, sessions, budgets | same, wired to real systems | no business executors, no live model call, tools stop at the platform's own tables | Partially implemented | P1 | `agent_runtime/runner.py`, `agent_runtime/gateway.py` | High |
| Tasks and dependencies | create, assign, retry, cancel, events, dependencies, handoffs | same | none found | Implemented | P3 | `modules/tasks`, `ops.task_dependencies` | High |
| Workflow execution | lease, outbox, consumer, retry, pause/resume/cancel; an unregistered task type fails closed (R1, PR #4) | steps that do business work | `EXECUTORS` still empty, so no business step runs; a missing executor now fails the step, the task and the run instead of completing them | Partially implemented | P1 | `workflow_engine/engine.py` (`executor_for`), `workflow_engine/retry.py` (`MissingExecutor`); `tests/test_workflow_engine.py` | High |
| Approvals | policies, requests, decisions, SoD, hash binding, queues, expiry, escalation | same, plus a read surface for audit | none found in the mechanism | Implemented | P3 | `modules/approvals`, `approval_engine/service.py`, `tests/test_approvals.py` | High |
| General ledger | journal drafts with balance enforcement, no chart of accounts, no posting | posting to the client's ERPNext ledger | no chart of accounts, no posting, no external ledger | Partially implemented | P1 | `modules/finance`, `docs/milestone-8-reporting-documents.md` section 4 | High |
| Accounts payable and receivable | nothing | invoice ingestion, matching, aging | absent | Missing | P1 | `docs/tis-001-coverage.md` Part 18 #4 | High |
| Bank reconciliation | runs and items, CSV statement import | feeds, matching, exceptions | no feed, no matching engine | Partially implemented | P2 | `modules/finance/router.py`, `integrations/banking/statements.py` | High |
| Financial close | `closing_periods` table only | close checklist and lock | absent | Missing | P2 | `modules/finance/models.py` | High |
| Financial reporting | reporting runs with review and delivery states | rendering, delivery, client receipt | no rendering, no delivery, no receipt | Partially implemented | P2 | `modules/reporting`, `docs/api-contracts.md` | High |
| Fixed assets, tax, client budgeting | nothing | in scope per the business blueprint | absent | Missing | P3 | `grep` for asset, tax, forecast in `backend/app` returns no module | Medium |
| Documents | upload, checksums, versions, scan gate that fails closed, extraction queue | object storage, real scanning, extraction, retention | no storage abstraction, no scanner, no extraction, no retention | Partially implemented | P2 | `modules/documents`, `docs/milestone-8-reporting-documents.md` section 6 | High |
| Audit | append-only events, denials and logins recorded, no read API | readable audit trail per tenant | no read surface at all | Partially implemented | P1 | `modules/audit` (no `router.py`), migration 0013 | High |
| Observability | health endpoints, structured logs, cost records | metrics, tracing, alerting, SLA | absent | Missing | P2 | `docs/tis-001-coverage.md` Part 16 | High |
| Backup and recovery | dump, restore, digest comparison, RLS and grant checks proven | PITR, WAL, drills, off-site | no PITR, no script, no bucket | Partially implemented | P1 | `tests/test_dump_restore.py`, `docs/operations/runbook.md` section 2 | High |
| Environments and deployment | local only; compose with postgres 16 and the API | staging and production on a chosen platform | never deployed; no service definition | Missing | P1 | `docker-compose.yml`, `docs/deployment-config.md` | High |
| CI | five jobs: backend suite and two figure checks, frontend typecheck and build, migration chain from an empty database, credential scan, image build | same plus a deployment job | no registry push, no frontend image, no deploy job | Implemented | P3 | `.github/workflows/ci.yml`; green on `df3a74a` in run 48529239519 (run 75), all five jobs, backend job 486 passed, 1 skipped, 0 failed. That run is the latest completed validation of this branch before this documentation-only update, and the commit carrying this sentence is not claimed to have passed anything | High |
| Status Dashboard | board generated and published, platform reporting access PRIVATE; demonstration on synthetic fixtures through a Demo Stub, no host, no network call | generated board plus synthetic demonstration | compliant with ADR-001 section 6.2 since FIT-1; no external dependency to be inconsistent with | Implemented | - | `frontend/file-status/src/api/client.ts`, `src/demo/`, section 8.2 of this document | High |
| Documentation accuracy | five statements contradict the tree | documents describe the tree | see F-01 to F-05 | Inconsistent | P2 | section 5 | High |

---

## 5. Findings register

ADR-001 section 2.6 is the historical register. Its status is verified below first, then the new findings are added with their own stable IDs. `F` numbers are new; `D`, `U`, `P`, `V` and `A` keep the ADR's identifiers so a later change can cite either.

### 5.1 Reconciliation of the ADR register against `main` at `100001f`

This table is a dated reconciliation and describes the tree at `100001f`, before FIT-1. Five of its rows no longer describe the code: **D1** and **D2** (the README now describes the Demo Stub, which exists), **P1** (there is no `api/config.ts` and no host), **P2** (the File no longer calls the API at all) and **A2** (the host is gone from the File; the 502 remains a dated observation). ADR-001 section 2.6 carries the same closure markers, and section 8.2 below records the implementation.

| Finding | Expected status | Verified status on `main` | Evidence |
| --- | --- | --- | --- |
| D1 | Resolved by PR #2 | Resolved | `frontend/file-status/README.md` now says the view renders the real screens, that `api/client.ts` is the real client, that no `src/stub/` exists, and records the ADR deviation |
| D2 | Resolved by PR #2 | Resolved | README adaptation list names `shell.tsx`, `ui.tsx`, `login.tsx`, `api/client.ts`; `PATCHES` in `backend/scripts/sync_file_sources.py` matches |
| D3 | Resolved by PR #2 | Resolved | README no longer claims `blueprint.ts` is unpinned; it is in `COPIES` and `--check` passes |
| D4 | Resolved by PR #2 | Resolved | `frontend/file-status/src/App.tsx` header describes the real client and the config constant, with no stub claim |
| D5 | Resolved by PR #2 | Resolved | `docs/milestone-9-client-portal.md` lists nine wired tabs |
| D6 | Resolved by PR #2 | Resolved | `docs/milestone-7-frontend.md` lists 16 tabs with the backend behind each |
| U1 | Resolved by PR #2 | Resolved | `root.tsx` is in the sync list; `--check` prints "all 21 File copies match frontend/src"; `test_the_file_root_is_a_copy_of_the_app_root` exists |
| FIT-1 | Implemented: the demonstration runs on a Demo Stub over synthetic fixtures | Approved requirement, implemented in the change that carries this line | ADR-001 sections 6.2 and 13; `src/api/client.ts` is the stub, `src/demo/` holds the fixtures and personas, `api/config.ts` is gone, and `test_status_board.py` fails on any host or transport |
| P1 | External configuration dependency | Open, and now failing | the host answers 502 (section 11.2) |
| P2 | `Origin: null` deployment dependency | Open | `docs/deployment-config.md` "Cross-origin access"; repository default stays closed |
| P3 | API types hand-maintained | Open | `frontend/src/api/types.ts`; `shared-contracts/` placeholders |
| V1 | Generated `source_commit` intentional | Still intentional | `frontend/file-status/src/status.generated.json` records `50d3ad7`, the run's commit, not the commit that carries the file |
| A1 | Historical | Superseded | CI on PR #2 recorded a green run; the figures file now reads 486 passed, 1 skipped, 0 failed |
| A2 | Preview host availability unverified | Now verified: not answering | section 11.2, HTTP 502 on 2026-12-10 12:25 EET |
| A3 | Files platform build from `apps/status-dashboard` unverified | Still unverified | no evidence either way in the repository or on the platform |
| A4 | Auth0 path unproven | Still unproven | no tenant exists; `OIDCProvider` has never run against one |

### 5.2 New findings

| ID | Finding | Type | Evidence | Impact | Priority | Recommended action | Depends on |
| --- | --- | --- | --- | --- | --- | --- | --- |
| F-01 | **RESOLVED by R4 (sections 5.3 and 13.9).** `docs/tis-001-coverage.md` states "No QuickBooks Online, Xero, Zoho Books or Odoo adapter is written" and, in the client portal milestone, "an adapter does not exist"; `docs/milestone-9-client-portal.md` repeats it. An Odoo adapter exists with 28 tests. | Defect (documentation) | `backend/app/integrations/accounting/odoo.py`, `backend/tests/test_odoo_adapter.py` (28 tests), against `docs/tis-001-coverage.md` Part 13 and `docs/milestone-9-client-portal.md` "Not built" | An agent planning integration work concludes the seam is empty and may rewrite what exists | P2 | Correct both documents to say the Odoo adapter exists, is unregistered, and has never connected | none |
| F-02 | **RESOLVED by R4 (sections 5.3 and 13.9).** `docs/deployment-config.md` and `docs/tis-001-coverage.md` Part 19 say `docker-compose.yml` pins `postgres:19`; the file pins 16, deliberately, and its own comment explains why. | Defect (documentation) | `docker-compose.yml` header comment and `image: postgres:16` | A reader concludes the local stack targets an untested major version, or "fixes" the pin | P2 | Correct both statements to "16, matching what the suite runs on; 19 is the target and is unverified" | none |
| F-03 | **RESOLVED by R4 (sections 5.3 and 13.9).** `docs/api-contracts.md` contradicts itself on the reporting field name: the table says the API exposes `delivery_status`, a later section says `publication_status`. The code exposes `publication_status` (`ReportingRunOut`), and a test forbids the column names in responses. | Defect (documentation) | `docs/api-contracts.md` first table versus "Reporting runs: the two names"; `backend/app/modules/reporting/router.py` line 86 | A client built to the table sends or reads a field that does not exist | P2 | Correct the table to `publication_status` and keep the single translation note | none |
| F-04 | **RESOLVED by R4 (sections 5.3 and 13.9).** `README.md` still says there is no client data isolation and no multi-tenancy (lines 611 and 625) and that 12 tables carry RLS (line 481). RLS is forced on every `client_id` table and the catalog walk enforces it; migration 0002 alone covered 12 tables and later migrations added more. | Defect (documentation) | `README.md` lines 481, 611, 625 against `backend/tests/test_rls_coverage.py` and migrations 0002 to 0037 | The founder-facing document understates the platform's strongest control and describes the tenant model backwards | P1 | Correct those three statements, or scope them explicitly to the frontend prototype section they belong to | none |
| F-05 | ADR-001 section 1.3 lists 20 File copies and U1 records `root.tsx` as uncovered. PR #2 added it, so the count is 21. The ADR is a dated record and is right for its commit; nothing in it says the number is live. | Risk (documentation staleness) | `sync_file_sources.py --check` prints 21; ADR-001 section 1.3 and U1 | A reader treats 20 as current and misses that the gate file is now covered | P3 | No change to the ADR; this document records the current number. If the ADR is ever revised, update section 1.3 | none |
| F-06 | **RESOLVED by FIT-1.** The published Status Dashboard's application view depended on an external preview API host. Observed 2026-12-10 at 12:25 EET: HTTP 502 on both the health path and the root. That observation is kept as history, not as a standing availability claim. The File no longer names any host: the demonstration runs on synthetic fixtures through a Demo Stub, so there is no dependency left to fail, and CI now fails if a host or a network transport returns to the File's sources. | Architectural risk, closed | `frontend/file-status/src/api/client.ts`, `src/demo/`; section 8.2 | None now. While it was open, the app tab could not sign in and a reader of the board would conclude the app was broken rather than that a tunnel moved | - | closed; nothing further | none |
| F-07 | No audit read surface: `backend/app/modules/audit/` contains `models.py` and `service.py` only, no router. Audit events are written and cannot be read through the API by anyone, founder included. | Missing capability | `ls backend/app/modules/audit`; `backend/app/api.py` includes no audit router | "Audit and operational monitoring" cannot be evidenced to a client, an auditor or the founder from the product | P1 | Add a tenant-scoped, permission-gated read endpoint with pagination and filters, and a test that a client identity sees only its own events | none |
| F-08 | Two things recorded as one, and only one of them is closed. **Resolved defect:** at the baseline, `executor_for()` fell back to `_default_executor`, which returned `{"status": "ok", "task_code": ...}`, so `advance()` marked a step and a run completed with no business logic behind them. **Still open:** `EXECUTORS` remains an empty registry, so no workflow step does any business work. | Defect (correctness), resolved by R1; missing capability, open | `backend/app/workflow_engine/engine.py` (`executor_for`, `_fail_step`), `backend/app/workflow_engine/retry.py` (`MissingExecutor`, `FailureCategory.UNREGISTERED_EXECUTOR`), `backend/tests/test_workflow_engine.py`, `backend/tests/test_workflow_worker.py` | The false success is gone: an unregistered task type fails the step, the task and the run, non-retryably, and the failure names the task type. The capability gap is unchanged: a run cannot yet bookkeep, reconcile, extract or post anything | P1 | R1 is implemented (PR #4, merge `1fea6c3`, implementation `26a908b`); the regression tests are `test_executor_lookup_fails_closed_and_the_failure_is_non_retryable`, `test_a_task_type_with_no_executor_fails_the_step_and_the_run` and `test_the_same_workflow_completes_once_an_executor_is_registered`. What remains is M12: register the first real business executor. R1 is not business capability and must not be read as it | M12 for the business executor; nothing outstanding for R1 |
| F-09 | Client accounting binding is client-level, not entity-level: `core.client_accounting_configurations.external_entity_reference` sits on the client row while `core.client_entities` has no external reference. | Architectural risk | `backend/app/modules/engagements/models.py` lines 104 to 116; `backend/app/modules/clients/models.py` lines 131 to 146 | With one Site holding several legal entities, two entities cannot be told apart in the external system | P1 | Move or duplicate the external reference onto `core.client_entities`, with a uniqueness constraint per client | FD-4 |
| F-10 | `core.client_accounting_configurations.accounting_system` is free text with no provider vocabulary, and nothing consumes the row. | Missing capability | same file, line 111 | The registry, the adapter and the binding cannot be checked against each other; a typo is a silent misconfiguration | P1 | Constrain the column to the provider codes the registry accepts, and resolve the binding at connection time | M10 |
| F-11 | No secret storage of any kind; configuration is environment variables, and a per-tenant credential has nowhere to live. | Missing capability (security) | `backend/app/core/config.py`; `docs/operations/runbook.md` line 97 | The first real ERPNext key would go into an env file or a database column | P1 | Build a secret store seam with a local development implementation and a production provider, credentials referenced by name | FD-2 |
| F-12 | The knowledge module is an empty package: `backend/app/modules/knowledge/` contains only `__init__.py`, while `knowledge.knowledge_versions` exists in the schema and in the search path. The test named for knowledge retrieval (since renamed, see section 8.3) does not touch that table: it drives `gateway.execute("read_document")` against another tenant's document, so it proves cross-tenant document-tool isolation and nothing about knowledge rows. Behavioural isolation of `knowledge.knowledge_versions` is therefore unproven; only its structural RLS coverage is. | Inconsistent, corrected by R3; behavioural isolation still unproven | `ls backend/app/modules/knowledge`; `backend/tests/test_tenant_isolation.py` lines 84 to 107; `backend/app/core/database.py` search path | A table with a tenant policy exists with no owning code, and the test that reads as its coverage covers a different path, so a knowledge retrieval path would look covered when it is not | P3 | R3 (section 8.3), done: the test is renamed to what it proves, and the table is recorded as reserved in `backend/app/modules/knowledge/__init__.py`; behavioural isolation stays unproven until a real retrieval path exists | none |
| F-13 | No client-facing delivery of anything: a released report is never rendered or sent, and email integration does not exist. | Missing capability | `docs/milestone-9-client-portal.md` "Not built"; no mail provider in `backend/requirements.txt` | "Review deliverables" works only inside the product; nothing reaches a client | P2 | Rendering and delivery as their own milestone, after the ledger is real | M10 |

### 5.3 Resolution of F-01 to F-04 by R4

F-01 to F-04 were documentation defects: the code was right and the documents described a tree that no longer existed. R4 (section 8.4, evidence in section 13.9) corrected the documents and changed nothing else. Each row keeps the claim as the baseline recorded it, states what the tree actually does, and names the path that decides it.

| ID | Claim at the baseline | Verified repository state | Corrected in R4 | Source of truth |
| --- | --- | --- | --- | --- |
| F-01 | "No QuickBooks Online, Xero, Zoho Books or Odoo adapter is written", and "an adapter does not exist" | The Odoo adapter exists: eleven operations, both entry styles Odoo documents, one company scope resolved at `connect`. Its 28 tests run against a recording stub transport and contact no instance. The registry is empty, so no provider is registered or configured and the verify endpoint answers 503 for every provider. No real transport exists, no instance has been contacted, and no chart of accounts has been retrieved. | `docs/tis-001-coverage.md` Part 13 and the closing list; `docs/milestone-9-client-portal.md` "Not built"; the module docstring of `backend/app/integrations/transport.py`, which still said no adapter was written | `backend/app/integrations/accounting/odoo.py`; `backend/tests/test_odoo_adapter.py` (28 tests); `backend/app/integrations/accounting/registry.py` (`_ADAPTERS = {}`); `backend/app/modules/integrations/router.py` (503 through `registry.get`) |
| F-02 | `docker-compose.yml` pins `postgres:19`, and `docs/deployment-config.md` is named as repeating it | It pins `postgres:16`, deliberately, and its own header comment says why. CI's migration job runs `postgres:16` and the suite brings PostgreSQL 16. 19 is the target and is unverified: nothing has run on it. The half of F-02 that names `docs/deployment-config.md` did not hold: that file was already accurate at the analysis baseline, stating 16 as tested and 19 as the unverified target, so R4 changed nothing there. | `docs/tis-001-coverage.md` Part 19; `README.md` database section | `docker-compose.yml` (`image: postgres:16` and its comment); `.github/workflows/ci.yml`; `docs/deployment-config.md` |
| F-03 | The API exposes the reporting field as `delivery_status` | `ReportingRunOut` exposes `review_status` and `publication_status`; `validation_status` and `release_status` are the columns, translated in that one class, and a test forbids either column name in a reporting response. | `docs/api-contracts.md`: the field table, the OpenAPI paragraph, the release endpoint row and the section heading | `backend/app/modules/reporting/router.py` lines 85 to 108; `backend/tests/test_reporting.py` |
| F-04 | `README.md` said 12 tables carry RLS using `tenant_id`, that there is no client data isolation, and that there is no enforced tenant isolation or permissions | The key the policies and the catalogue walk read is `client_id`, not `tenant_id`. Every table carrying `client_id` has RLS enabled and forced and at least one policy, and the tests find those tables by walking `pg_class`/`pg_policy` instead of a written list. The second and third statements described the browser-only prototype, not the backend API, which implements tenant context, per-route authorization and database RLS. | `README.md`: the backend summary, a scope line under `## Limitations`, and limitation items 3 and 17 | `backend/tests/test_rls_coverage.py`; `backend/tests/test_tenant_isolation.py`; `backend/app/core/deps.py` |

Two limits on what this resolution claims. The catalogue checks prove that every client-scoped table is fenced and policied; they do not prove that every business operation is isolated behaviourally, which is section 6.3's subject and stays as 6.3 states it. And F-03's wrong field name also appears in `docs/milestone-8-reporting-documents.md` and in `docs/data-dictionary.md`, which `backend/scripts/generate_data_dictionary.py` generates. F-03 named `docs/api-contracts.md` only, and editing a generator script was outside R4's documentation-only scope, so those two are recorded here as a known remaining contradiction rather than corrected silently.

**Closed by R5** (evidence in section 13.10). Both remaining places now name the API
field `publication_status`: `docs/milestone-8-reporting-documents.md` in its field
table, its translation paragraph, its lifecycle list and its delivery bullet, and
`backend/scripts/generate_data_dictionary.py` in the note it emits for
`release_status`. `docs/data-dictionary.md` was regenerated by that script rather than
edited by hand, which also brought the file to the current models: it had been
generated at `b54c02a` and now states 59 modelled tables where it said 55. The three
things stay distinct: `release_status` is the database column, `publication_status` is
the API field, and delivery, sending the report to the client, is still not built and
is not claimed by any field.

---

## 6. Security and tenant isolation assessment

Five different claims get collapsed into the phrase "tenant isolation". They are kept apart here, because a statement about one is not a statement about another.

### 6.1 Structural RLS coverage

**What is proven.** Every table carrying `client_id` has row level security enabled and forced, and at least one policy. `backend/tests/test_rls_coverage.py::test_every_client_scoped_table_has_forced_row_level_security` and `::test_every_client_scoped_table_has_a_policy` walk `pg_class` and `pg_policy`, so a new `client_id` table without a policy fails the suite. CI adds a second, independent proof: after migrating and seeding an empty database, a query as the runtime role `acos_app` with no tenant scope must return zero rows from `core.clients` (`.github/workflows/ci.yml`, migrations job).

**What it does not prove.** That the policy is in the right place. A policy can exist with a predicate that does not constrain the tenant, and the structural test would pass.

### 6.2 Policy correctness

Predicates are hand-written in migrations. Two shapes exist: `corporate_scope OR client_id = tenant`, and a derived predicate for `ops.task_dependencies` that reaches the tenant through its task (`backend/migrations/versions/0037_rls_coverage.py`). Migration 0002 applies the first shape to 12 tables including the client registry itself, where the predicate keys on `id` rather than `client_id`. Later migrations add per-module policies.

**Gap.** No test enumerates the predicates and proves each one is tenant-correct. Correctness rests on review plus the behavioural sample below. A predicate that reads `OR true`, or that compares the wrong column, would pass both the structural test and, if the sampled endpoints do not touch that table, the behavioural tests too.

### 6.3 Behavioural tenant isolation

TIS-001 Part 5.4 describes eight tenant-isolation requirements. `backend/tests/test_tenant_isolation.py` carries eight tests whose names map to them one to one. Every name now describes what runs: R3 renamed the one that did not (below), and the other seven were already accurate. All eight exercise tenant isolation through the HTTP API or the runtime engine, and they do not all prove the same thing: five assert an explicit refusal, two assert the absence of another tenant's rows, and one asserts that another tenant's identifier never takes effect. `test_rls_coverage.py::test_a_dependency_row_is_invisible_to_another_tenant` adds a direct probe of the table that had no policy before migration 0037.

| Test | What it exercises | Evidence type |
| --- | --- | --- |
| `test_client_a_cannot_read_client_b_records` | `GET /api/v1/clients/{b}` as client A | explicit refusal: 404 with `NOT_FOUND` |
| `test_client_a_cannot_modify_client_b_records` | `PATCH /api/v1/clients/{b}` as client A | explicit refusal: 403 or 404, `success: false` |
| `test_client_a_cannot_access_client_b_documents` | `docs.documents` read as the runtime role under each tenant's scope | absence: client B's document is missing from client A's rows and present in client B's |
| `test_client_a_agent_cannot_retrieve_client_b_document_through_the_tool` | `gateway.execute("read_document")` scoped to client A, asking for client B's document | explicit refusal: `tenant_violation` from the tool gateway |
| `test_client_a_cannot_access_client_b_tasks` | `GET /api/v1/tasks/{b}` as client A | explicit refusal: 403 or 404, `success: false` |
| `test_cross_client_relationships_are_rejected` | `POST /api/v1/clients/{a}/engagements` carrying client B's `client_id` | the foreign identifier never takes effect: created under client A, or refused with 404, 409 or 422 |
| `test_unauthorized_tenant_changes_are_rejected` | `POST /api/v1/tasks` as a client user, naming client B | explicit refusal: 403 or 404, `success: false` |
| `test_tenant_context_is_not_leaked_through_connection_pooling` | three `GET /api/v1/clients` calls, then two scoped reads on one reused connection | absence: each caller's list and each read hold only its own tenant's row |

Four different claims sit in this section and they are not interchangeable. A refusal is the API or the tool gateway declining a request. An absence is a scoped read that returns no row belonging to the other tenant, which is the policy's own evidence observed through the runtime role rather than through an application check. Structural RLS coverage is section 6.1, which walks `pg_class` and `pg_policy` instead of running a query. Behavioural isolation of a specific application path is what a test proves only when it exercises that path, which is why `knowledge.knowledge_versions` has none (below).

The eighth used to carry a name that overstated what it proves: it was named for knowledge retrieval but drove `gateway.execute("read_document")` against a document owned by another tenant and asserted a `tenant_violation`. R3 renamed it `test_client_a_agent_cannot_retrieve_client_b_document_through_the_tool`, with a docstring that says which path it exercises; the body and the assertions did not change. It is a cross-tenant **document tool** isolation test. It never queries `knowledge.knowledge_versions`, and no test in the suite does. So:

- the tool-level isolation it proves is real and valuable: an agent scoped to one tenant cannot read another tenant's document through the tool gateway;
- the behavioural isolation of `knowledge.knowledge_versions` remains **unproven**, and so does the TIS-001 requirement the old name claimed: cross-client knowledge retrieval has no behavioural test, because there is no retrieval path to test. The table is reserved, with no owning code (section 8.3, evidence in section 13.8). It has a forced policy from migration 0037 and passes the structural walk, and nothing exercises it at runtime.

**Gap.** These are samples of endpoints and tables, not a matrix, and nothing adds a case when a new endpoint arrives. The compensating control is `test_permission_matrix.py`, which does walk every GET route without a path parameter, but it tests permission refusal rather than cross-tenant row visibility. Finding F-12 carries the naming and coverage correction.

### 6.4 Application-level authorisation

`require(permission)`, `require_any(...)`, `require_corporate`, `ensure_tenant_access` (404 for a cross-tenant read, so existence is not disclosed) and `effective_tenant_filter` in `backend/app/core/deps.py`. Three static or live checks hold it in place:

| Test | What it refuses |
| --- | --- |
| `test_permission_coverage.py` | a route that declares no `require(...)`, with an explicit allow-list for the auth endpoints and the two ticket-authorised document routes |
| `test_permission_matrix.py` | a route that answers a caller whose role lacks its declared permission; the list comes from the app, so a new route joins the check the day it is added |
| `test_body_tenant_guards.py` | a handler that reads a `client_id` or `tenant_id` from a body without reaching `ensure_tenant_access` or `effective_tenant_filter` |

This is stronger than most codebases at this stage, and it is the reason the authorisation row in section 4 reads Implemented. What it does not cover: whether the declared permission is the right one for the route. That is a design judgement, and no test can make it.

### 6.5 Authentication and session security

Local password auth (bcrypt) issuing HS256 JWTs, 60-minute access tokens, session rows checked for revocation on every request, permissions reloaded per request so a revoked grant takes effect immediately. The OIDC path verifies issuer, audience and JWKS but has never run against a tenant.

**Gaps, in order of consequence:** no MFA anywhere, which the deployment document requires for the founder account in staging and production; no workload identity per agent (TIS-001 Part 14.3), so an agent acts with the process's authority plus the gateway's checks rather than its own credential; no secret manager (Part 14.4); and no key rotation or token lifetime policy beyond the 60-minute access token.

### 6.6 File and document isolation

Content lives on a filesystem path (`DOCUMENT_STORAGE_PATH`). Access is by a signed, tenant-named, 15-minute ticket, and the backend streams the bytes; no presigned object-store URL exists. Uploads store a sha256 and compare it on write. A scan gate holds every file at `pending_scan` and fails closed: with no scanner provisioned, `POST /documents/{id}/scan` answers 503 and extraction is refused.

**Gaps.** No object storage, so no per-tenant bucket or prefix isolation and no server-side encryption policy. No real scanner. No retention or deletion procedure, so a document lives until someone deletes it. No download audit beyond the scan event.

### 6.7 Operational and privileged access

The runtime role `acos_app` owns nothing, has no `BYPASSRLS` and no DDL; migrations and seeding run as `acos_owner` (`docker-compose.yml`, `infrastructure/docker/init/01-runtime-role.sh`). CORS is closed by default: `CORS_ORIGINS` plus an optional `CORS_ORIGIN_REGEX`, and the repository does not add `null` (`docs/deployment-config.md` "Cross-origin access"). Five kill switches can be engaged from the application or forced by environment variable; releasing one is a founder action with an audit record.

**Gaps.** Corporate scope bypasses tenant filters by design, so the founder identity can read every tenant's rows and no test asserts a narrower rule. Environment variables hold every secret. There is no staging or production deployment, so no separation exists to test.

### 6.8 The Status Dashboard's external dependency

Until FIT-1 the File's application view signed in against one host, named in `frontend/file-status/src/api/config.ts`, and a test kept that host out of every other file but could not keep it correct or available; on 2026-12-10 at 12:25 EET it answered HTTP 502 for both `/api/v1/health` and `/`. Since FIT-1 the File names no host at all and the demonstration answers from synthetic fixtures in the page, so no external availability question reaches the published File. The 502 is kept as a dated observation in F-06 and A-2.

This is not asserted to be a data exposure, and nothing here claims the host held production data. What is asserted is narrower and fully evidenced: the published page's demonstration depends on a host outside the repository, that host was not serving when checked on 2026-12-10 at 12:25 EET, and no check anywhere notices either state.

### 6.9 What must be true before real client data is used

1. A secret store holds per-tenant credentials, and no credential appears in a row, a log or a prompt.
2. Policy predicates are proven per table, not only structurally covered.
3. The OIDC provider runs against a real tenant with MFA for the founder account.
4. Object storage with per-tenant isolation replaces the filesystem path, and a retention and deletion procedure exists.
5. The Egyptian data-protection review is complete and `ALLOW_REAL_CLIENT_DATA` is turned on deliberately (`backend/app/core/config.py`).
6. An audit read surface exists, so an access can be evidenced after the fact (F-07).
7. A staging environment exists, and the kill switch has been practised there (`docs/operations/runbook.md`: UNPROVEN).

Until all seven hold, the platform's own guard is correct and should stay on: only synthetic client records may be created.

---

## 7. Integration and infrastructure gaps

### 7.1 ERPNext and tenant provisioning

Nothing exists. There is no reference to ERPNext in the repository, no provisioning service, no Site model, no database-per-customer concept, and no credential model. What exists is a well-shaped seam that a provider can be dropped into:

- `backend/app/integrations/accounting/base.py`: the normalized operations (`connect`, `verify_connection`, `get_company_profile`, `get_chart_of_accounts`, `get_suppliers`, `get_customers`, `get_transactions`, `get_bank_transactions`, `create_draft_journal`, `get_transaction_status`, `refresh_credentials`) and one structured result per call.
- `backend/app/integrations/accounting/registry.py`: a registry that refuses an unknown provider with 503 and refuses a capability the specification does not define.
- `backend/app/integrations/transport.py`: the `Transport` protocol every adapter talks through. No implementation exists.
- `backend/app/integrations/accounting/odoo.py`: one real adapter, 507 lines, tested against a stub transport, unregistered and never connected. It documents Odoo's own constraints honestly: keys expire within three months and cannot be rotated by this adapter, there is no webhook, and one database can hold several companies so the scope must be resolved at connect time.

The mapping a provisioning service would need already half exists as data: `core.client_accounting_configurations` names an `accounting_system` and an `external_entity_reference`, and `core.client_entities` holds the legal entities. What is missing is a Site and database reference, an entity-level external reference, a credential reference, a lifecycle, and any code that creates anything.

### 7.2 Database isolation, credentials and environments

| Requirement | State | Evidence |
| --- | --- | --- |
| One database per customer | Missing | one shared PostgreSQL; tenancy by row |
| Per-tenant database role | Missing | one runtime role for the whole platform |
| Per-tenant credential storage | Missing | environment only |
| Environment separation | Missing beyond development | `docs/operations/runbook.md` section 1 |
| Service definition for a real host | Missing | no Railway or other project file; `docs/deployment-config.md` explains why |
| PostgreSQL major version | Tested on 16, target 19, unverified on 19 | `docker-compose.yml` header, `.github/workflows/ci.yml`, `backend/app/core/pg_version.py` |

### 7.3 Backups, restore and monitoring

Proven: dump, restore into a fresh database, per-table row-count and content digest comparison, RLS survival, grant survival (`backend/tests/test_dump_restore.py`). The runbook records the trap that made this worth building: a dump taken with `--no-privileges` restores the data and drops the grants.

Absent: point-in-time recovery, WAL archiving, an off-site bucket, a scheduled job, a restore drill, and any monitoring of whether a backup happened. RPO 1 hour and RTO 8 hours are documented targets with nothing behind them (`docs/deployment-config.md` "Backups and recovery (scripts not written yet)").

### 7.4 External service dependencies

| Dependency | Purpose | State |
| --- | --- | --- |
| OpenAI | agent model calls | configured as a key name only; no key in any environment; `MissingApiKey` answers 503 |
| Accounting provider | client books | none configured |
| Bank feed | statements | none; CSV import only |
| Email provider | client delivery | none, and no mail library in `backend/requirements.txt` |
| Object storage | document content | none; filesystem path |
| Redis | workflow queue | transport written, never run |
| Auth0 | OIDC identity | no tenant |
| Files platform | the published status board | in use; the platform reports access PRIVATE (section 11.2) |

---

## 8. Implementation Roadmap

The work is organised in four tracks, because the items differ in kind and must not be sequenced as if they were one chain.

| Track | Items | When | Why it sits here |
| --- | --- | --- | --- |
| Immediate safety remediation | R1 missing-executor guard (landed, PR #4), R2 FIT-1 (landed in the pull request that carries this line), R3 knowledge isolation coverage (landed, PR #7), R4 documentation corrections (landed in the pull request that carries this line) | before or alongside M10 | each removes a way the system can mislead, and none depends on a founder decision or on the accounting work |
| Critical-path accounting foundation | M10, M11, M12, M13 | in order | the product's core capability, and each step needs the one before it |
| Parallel engineering | M14 audit read and monitoring | alongside M10 | independent, cheap, and it makes every later verification possible |
| Deferred frontend restructuring | M15 client portal application | last | real work with a deployment cost that blocks nothing today |

Each item below is written so it can be handed to a future agent as its whole prompt.

### 8.1 R1 (immediate, before M10): fail closed when a workflow executor is missing

**Status: implemented and merged.** PR #4 (`fix/workflow-executor-fail-closed`) is on `main` as merge commit `1fea6c3227c17c63e85a3645c461f0479b85498e`; the implementation commit is `26a908bea4577b92e68e045b5e0695b23c467fcb` and `9c421c7b2171f80276e4db576fa9668f8dfaad68` regenerates the board figures against it. Five files, +200/-18. What follows keeps the analysis as written at the baseline, then states what the merged code does; the historical root cause is labelled as the condition at `100001f` and is not a claim about today.

**Objective.** A workflow step whose task type has no registered executor must fail explicitly and non-retryably. It must never complete.

**Why it is a safety fix and not a feature.** At the analysis baseline (`100001f`) `EXECUTORS` was empty and `executor_for()` returned `_default_executor`, which answered `{"status": "ok", "task_code": ...}` (`backend/app/workflow_engine/engine.py`). `advance()` therefore marked the step completed and the run completed. A run that did no work reported success, and the screen and the run record both agreed with it. That was a correctness defect independent of which business executors existed, and it is finding F-08.

**What the merged code does.** `executor_for()` reads the registry and raises `MissingExecutor` when the task type is absent; `_default_executor` is deleted, not kept behind a flag. `MissingExecutor` is a `StepError` carrying `FailureCategory.UNREGISTERED_EXECUTOR`, whose policy entry is `(0, 0)`, so `decide()` never retries it. The raise lands in `advance()`'s existing `except StepError` branch, so `_fail_step()` records the step failed, the task failed through `_transition()` (task event plus `task.failed` outbox row, the event data carrying the task type) and the run failed with a `workflow.run.failed` outbox row, in the same transaction and under the same lease. `FAILED` is terminal, so the loop stops and the completion block cannot run. Nothing else in the execution path changed: no lease, outbox, retry category or state-transition behaviour.

**Scope, as specified at the baseline.**
1. `executor_for()` (or its caller) raises a typed error naming the unregistered task type instead of returning a default executor.
2. The error maps to a non-retryable failure category in `workflow_engine/retry.py`, so the run does not spin.
3. The step is recorded failed, the run is recorded failed, and the task event carries the task type and the reason.
4. The default success path is deleted, not left behind a flag.

**Files the implementation touched.** `backend/app/workflow_engine/engine.py`, `backend/app/workflow_engine/retry.py`, `backend/tests/test_workflow_engine.py`, `backend/tests/test_workflow_worker.py`, and the regenerated `frontend/file-status/src/status.generated.json`.

**Deliverables.** The guard, and a regression test that proves it. Both merged in PR #4.

**Acceptance criteria, and where each is proved.**
1. A run whose step type has no registered executor ends with the step failed and the run not completed.
2. The failure is non-retryable: the run is not requeued and the attempt count does not increase indefinitely.
3. The recorded failure names the task type.
4. A step type with a registered executor still completes, so the guard does not break the engine.

Criteria 1 and 2 are proved by `test_a_task_type_with_no_executor_fails_the_step_and_the_run` and `test_executor_lookup_fails_closed_and_the_failure_is_non_retryable`; criterion 3 by that test's assertions on the failed task event (`event_data["task_type"]`) and on the run's failure reason; criterion 4 by `test_the_same_workflow_completes_once_an_executor_is_registered`, which fails the first run and completes a second one once an executor is registered.

**Tests required.** The regression test above (unregistered executor cannot produce a completed step or a successful run); a positive test with an explicitly registered stub executor; a test that the failure reason reaches `ops.task_events`.

**Risks.** Tests that quietly relied on the default executor will fail once it is gone. That is the intended outcome, and each such test should register a stub executor rather than have the default restored. That is what PR #4 did.

**Out of scope.** Registering any business executor, which is M12. No change to leases, the outbox or the retry categories beyond the new non-retryable mapping. The merged PR kept to that scope: `EXECUTORS` is still empty, no accounting or other business executor is registered, and that half of F-08 is M12's.

### 8.2 R2: FIT-1, the Status Dashboard demonstration on synthetic data

**Status: implemented in the change that carries this line.** ADR-001 section 6.2 decides that the dashboard's demonstration uses synthetic data through an isolated Demo Stub, must not connect to real client production data, and must be identified as synthetic. Section 13 of that record carried restoring it as FIT-1; it is now implemented and that section records it as done. What follows keeps the requirement, the prerequisites as they were analysed, and what the implementation did with each.

**Objective.** The File's application view renders from a Demo Stub, makes no network call, and is labelled as synthetic data.

**Technical prerequisites, as verified in the tree before the work.** None of them was a founder decision, and each is answered below:
1. `frontend/file-status/src/api/client.ts` was written by `backend/scripts/sync_file_sources.py` (`COPIES` plus a `PATCHES` entry), so a stub had to arrive through the sync or the File's client had to stop being a generated copy. **Done:** the client stopped being a copy. It is hand-maintained in the File, removed from `COPIES` and from `PATCHES`, and `test_the_demo_stub_is_not_overwritten_by_the_sync` fails if it returns.
2. `frontend/file-status/src/api/config.ts` lost the host it existed for, and `test_the_api_base_url_lives_in_one_constant` had to be replaced. **Done:** `config.ts` is deleted, and three checks replace the old one: no external host, no network transport, and no real authentication flow.
3. `test_the_file_carries_every_live_screen` must keep passing. **Done:** it passes; the screens stay, only their data source changed.
4. The board and the demonstration stay separate. **Done:** `test_the_board_does_not_depend_on_the_demonstration` fails if the board reaches into the demonstration's data layer.

**What the implementation is.** `src/api/client.ts` answers every call from `src/demo/fixtures.ts` in memory, with the operational client's exports and method signatures, and returns the API's own 404 for a client asking for another client's records. `src/demo/session.ts` holds two synthetic personas (founder, one client) with reserved `.invalid` addresses, and `src/App.tsx` switches between them. A permanent Arabic banner sits in the page chrome outside the scrolling application window. Every action is a simulation on the in-memory copy and a reload discards it. Nothing was added to the backend, and `Origin: null` was not enabled.

**Acceptance criteria, and where each was measured.** The page makes no network call (a browser measurement of the built File: 16 resource entries, every one same-origin on the Files host, zero external origins); the demonstration renders from synthetic data (both personas, all 16 founder tabs and all 9 client tabs, no error text); a label appears on every screen of the demonstration (the banner is outside the scrolling window and carries the text the tests pin); a test fails if any external host returns (three tests, listed above); the File is republished with a new generation (recorded in the pull request and in ADR-001 section 14.4).

**Out of scope.** Any change to the operational frontend, and any change to the Demo Stub's data beyond what the demonstration needs.

**Why it was sequenced here rather than last.** It removed finding F-06 (a published page whose app tab depended on a host outside the repository, answering 502 when checked), and it is small compared with any milestone. The external environment behind that host (A-1) stopped mattering when the stub landed, which was the point.

### 8.3 R3: knowledge isolation coverage

**Status: implemented in the change that carries this line.** PR #6 was merged into `main` before this branch was cut, so the dependency gate in the task was satisfied. The read-path investigation found no application-level path to `knowledge.knowledge_versions`, so this took Outcome B: the test is renamed to what it proves and the table is recorded as reserved. Behavioural isolation of that table is not claimed, here or anywhere else in this document.

**Objective.** Make the claim match the evidence. Either `knowledge.knowledge_versions` gets a behavioural cross-tenant test, or it is recorded as unproven and the test that reads as its coverage is renamed to what it proves.

**Scope.** Rename the test that claims knowledge retrieval so its name describes cross-tenant document-tool isolation; if a knowledge read path is implemented, add a test that a tenant cannot read another tenant's knowledge rows; if it is not implemented, record the table as reserved in the module that would own it.

**Acceptance criteria.** No test name claims knowledge retrieval it does not exercise; section 6.3 of this document and finding F-12 agree with the tests; if a knowledge path exists, it has a cross-tenant test.

**Dependencies.** none.

**Out of scope.** Building a knowledge retrieval feature.

**What was done.** The test named for knowledge retrieval is now `test_client_a_agent_cannot_retrieve_client_b_document_through_the_tool`, with a docstring naming the path it exercises; its body and assertions are unchanged, and no other file referenced the old name. `backend/app/modules/knowledge/__init__.py` now carries a docstring recording the table as reserved: no model, no repository, no route, no agent tool, structural RLS coverage only, behavioural isolation unproven until a real retrieval path arrives with its own cross-tenant test. Section 13.8 records the checks and the publication.

**Why not Outcome A.** There is no production or agent retrieval path that accepts a tenant context and reads the table. Writing one to make a test possible is a speculative capability, and querying the table directly from a test would prove the policy rather than an application path. The task names both as unacceptable, so neither was done.

### 8.4 R4: documentation corrections F-01 to F-04

**Status: implemented in the pull request that carries this line, documentation only.** PR #7 was merged into `main` before this branch was cut, so the dependency gate in the task was satisfied, and the branch was cut from the merge commit that carries the final R3 documentation correction. What follows keeps the analysis as written at the baseline, then records what the change actually did; section 13.9 holds the checks, the CI result and the commit.

**Objective.** Four statements in four documents contradict the tree. Correct them in one documentation change, citing the code that decides each one.

| Finding | File | Correction |
| --- | --- | --- |
| F-01 | `docs/tis-001-coverage.md` Part 13, `docs/milestone-9-client-portal.md` "Not built" | Say the Odoo adapter exists and is unregistered, instead of saying no adapter is written |
| F-02 | `docs/deployment-config.md`, `docs/tis-001-coverage.md` Part 19 | Say the local stack and CI pin `postgres:16` because that is what the suite runs on, and that 19 is the target and unverified |
| F-03 | `docs/api-contracts.md` | Correct the reporting field table to `publication_status`, matching `ReportingRunOut` |
| F-04 | `README.md` lines 481, 611, 625 | Correct the claims that there is no client isolation and no multi-tenancy, and the count of 12 RLS tables |

**Acceptance criteria.** Each corrected sentence is traceable to a path in this document; no other statement in those files changes.

**What was done.** F-01: Part 13 of `docs/tis-001-coverage.md` now states that the Odoo adapter exists, that its 28 tests run against a recording stub transport, that the registry is empty so no provider is registered or configured, and that no real transport or connection exists; the same file's closing list and the "Not built" bullet in `docs/milestone-9-client-portal.md` were corrected to match, and the stale module docstring in `backend/app/integrations/transport.py` now says the Odoo adapter exists and uses the seam while no real transport or connection does. The adapter test count in Part 13 was verified against the tree rather than repeated: `test_integration_adapters.py` holds 7 tests, not the 8 the document claimed, and now says 7. F-02: Part 19 of `docs/tis-001-coverage.md` and the database section of `README.md` now say Compose pins `postgres:16` and CI runs 16, with 19 as the unverified target; `docs/deployment-config.md` was inspected and already said that, so it was not changed. F-03: the four places in `docs/api-contracts.md` that named the field `delivery_status` now say `publication_status`, with the database column names and the single translation note untouched. F-04: the `README.md` backend summary now names `client_id` and describes the catalogue-driven structural guarantee without a hardcoded table count, `## Limitations` now says at its head that it describes the browser-only prototype, and items 3 and 17 say the prototype does not implement tenant isolation while the backend API does. No application behavior, API contract, schema, migration, CI logic, test, generated figure or File publication changed.

**Out of scope.** Rewriting any of the four documents.

### 8.5 M10 (recommended next milestone on the accounting critical path): Accounting Integration Foundation

**Objective.** Make it possible for the platform to hold one client's accounting system connection safely: a per-tenant binding to an external Site, a credential that lives behind a secret store interface and never in a row, and a first provider adapter that can be verified without pretending a connection exists. Acceptance runs against a stub transport; this milestone does not open a connection to a real customer Site, which needs M11 and the hosting decision FD-3.

**Why this one first.** Three independent lines of evidence converge on it. The business operates client books, and no code path reaches any accounting system (C-01, section 3.3). The binding data that exists is client-level and free text, so it cannot survive a second legal entity or a provider change (F-09, F-10). And the first credential creates a security requirement that does not exist yet (F-11). Every later milestone reads or writes a client's ledger, so this one is on the critical path of all of them, while it can be built and proven without a live ERPNext instance.

**Scope.**
1. **Secret store interface, with no provider assumption.** One interface; a local development provider; credentials referenced by name, never by value; and a startup refusal, outside development, when no production provider is configured. That refusal mirrors `Settings.assert_runtime_safe`, which already refuses to boot with local auth outside development. Selecting the concrete production provider is deliberately not part of this milestone: the provider choice follows the hosting decision FD-3 and is recorded as FD-2, because a managed secret manager is usually chosen from the hosting platform.
2. **Entity-level external binding.** An external company reference on `core.client_entities` (or a new table keyed by entity), a provider code constrained to the registry's vocabulary, and a Site reference on the client's accounting configuration.
3. **A provider adapter** behind the existing `AccountingAdapter` protocol and `Transport`, with declared capabilities, following the pattern `odoo.py` already sets. Which provider is FD-1.
4. **A working `verify_connection` path, proven against a stub transport.** `POST /integrations/accounting/{provider}/verify` returns a typed result for a configured binding and a typed refusal for an unconfigured one, and the refusal names what is missing. No live accounting system is contacted.
5. **A connection health record per client**, so the founder's dashboard can answer which clients are connected.

**Gaps resolved.** F-09, F-10, F-11, and the adapter half of C-01.

**Dependencies.** FD-1 for the adapter. The secret store interface and the binding need no founder decision. The production secret provider waits on FD-3 and is not a prerequisite for this milestone's acceptance.

**Files likely affected.** `backend/app/integrations/accounting/` (adapter, registry), `backend/app/integrations/transport.py` (first real implementation), a new secret store module under `backend/app/core/`, `backend/app/core/config.py` for the startup guard, `backend/app/modules/engagements/models.py`, `backend/app/modules/clients/models.py`, one migration, `backend/app/modules/integrations/router.py`, `backend/app/modules/dashboard/router.py`, `frontend/src/live/views-foundation.tsx` or `views-finance.tsx` for the health surface, `backend/scripts/sync_file_sources.py` if a File copy changes.

**Deliverables.** One migration; the secret store interface with its local provider and the startup guard; the entity binding; the adapter; the verify endpoint returning real typed results; a health row per client; the tests below; documentation updated in `docs/deployment-config.md` and `docs/tis-001-coverage.md`, which also resolves F-01.

**Acceptance criteria.**
1. A client with a configured binding and a stored credential verifies successfully against a stub transport, and the same call against an unconfigured client answers 503 naming the missing pieces.
2. No secret appears in any response body, any log line, any audit payload or any prompt; a test sets a sentinel credential and asserts its absence in all four.
3. A cross-tenant read of a binding answers 404, and the tenant isolation test file gains a case for the new table.
4. Two legal entities of the same client can resolve to two different external companies.
5. A provider code outside the registry's vocabulary is refused at write time, not at connect time.
6. Outside development, the application refuses to start when no production secret provider is configured, and a test proves it.

**Tests required.** Adapter against a stub transport for every declared capability, including the refusal path for an unsupported operation; secret store round trip and refusal when a credential is absent; startup refusal with no production provider outside development; entity binding uniqueness and tenant isolation; verify endpoint success and refusal; sentinel-credential absence test; migration chain from empty to head with the new revision.

**Risks.** A local provider reaching production is the obvious failure mode, which is why the startup guard is an acceptance criterion rather than a note. A provider adapter written against documentation that has moved is a real risk, which is why the capability declaration and the typed refusal matter more than the happy path.

**Out of scope.** Selecting or provisioning a production secret manager (after FD-3). Creating a Site or a database (M11). Any posting of journals to an external system. Any client-facing delivery. Any change to the agent runtime.

### 8.6 M11: Tenant provisioning and lifecycle

**Objective.** Create, configure and retire a customer's isolated Site and database from the platform, with the binding M10 introduced.

**Scope.** A provisioning service with an idempotent create, a Site and database reference recorded per client, per-tenant credentials issued through the M10 secret store interface and stored with the production provider chosen after FD-3, health checks, and an offboarding path that revokes credentials and schedules data deletion under a stated retention rule. Readiness checks (`core.client_readiness_checks`) become the gate on activation instead of a record.

**Gaps resolved.** C-01, C-03, the provisioning half of section 7.1, and TIS-001 Part 18 scenario 12 (offboarding).

**Dependencies.** M10; FD-3 (where Sites are hosted, who creates them, and therefore which production secret provider is available).

**Files likely affected.** a new `backend/app/modules/provisioning/`, `core.clients` lifecycle transitions, `core.client_readiness_checks`, `identity.client_memberships` for activation, `docs/operations/runbook.md`.

**Acceptance criteria.** A client can be taken from `prospect` to `active` with a Site created, a credential stored, a health check passing and an audit event per step; the same call twice creates nothing twice; an offboarding run revokes the credential, marks the client `archived`, and records what will be deleted and when.

**Tests required.** Idempotency of create; failure and retry when the provider refuses; credential revocation on offboarding; a state-machine test that refuses an illegal transition; a cross-tenant test that one client's provisioning cannot touch another's records.

**Risks.** Provisioning is the first capability that creates state outside the repository, so a failure leaves a half-built Site. Idempotency and a recorded intent are the mitigations. The hosting decision may arrive with cost and contractual constraints that change the design.

**Out of scope.** Data migration from an existing system for a customer. Billing.

### 8.7 M12: Real ledger operations for one client

**Objective.** Make the general ledger real for one pilot client: a chart of accounts read from the client's Site, transaction preparation that maps to it, and posting that reaches the external system through an approval.

**Scope.** Chart of accounts retrieval and storage; the mapping rules the founder supplies (the five questions in `docs/milestone-8-reporting-documents.md` section 4); **the first real business executor registered in the workflow engine**, which is the capability the R1 guard deliberately left unbuilt; posting confirmation tied to the external reference; reconciliation against the imported statements.

**Gaps resolved.** The business-executor half of F-08, the general ledger row of section 4, and the "no posting path" gap behind TIS-001 Part 21 F.

**Dependencies.** M10 and M11; FD-6 (mapping rules); a pilot client with a Site; R1 already landed, so an unregistered executor can no longer complete a step.

**Acceptance criteria.** A prepared transaction becomes a balanced journal draft using the client's own chart of accounts, an approval authorises posting, the posting reaches the Site and returns an external reference, and the confirmation hash still verifies afterwards.

**Tests required.** Mapping resolution specificity order; posting refusal without an approval; idempotent posting under a repeated delivery (Part 18 scenario 7, currently untested); a failure path that leaves the draft unposted and the run failed rather than succeeded.

**Out of scope.** Accounts payable and receivable (M13).

### 8.8 M13: Accounts payable and receivable

**Objective.** Invoice ingestion, duplicate detection, vendor and customer matching, and aging.

**Gaps resolved.** The AP and AR rows of section 4, and Part 18 scenario 4 (duplicate invoice), which today cannot occur because no invoice object exists.

**Dependencies.** M12 for the ledger and the chart of accounts.

**Acceptance criteria.** An invoice document produces a payable record with its evidence attached, a duplicate is refused by a rule that names the original, and an aging report is computed from records rather than typed.

**Out of scope.** Payment execution, which stays a refusing tool by design.

### 8.9 M14: Audit read surface and operational monitoring (parallel)

**Objective.** Make the audit trail readable and the system observable: a tenant-scoped audit endpoint, metrics, and alerting on the conditions that matter (failed runs, budget stops, kill switch engagement, backup age).

**Gaps resolved.** F-07, the observability row of section 4.

**Dependencies.** none. It can run in parallel with M10 and does not touch the accounting chain.

**Acceptance criteria.** The founder can read audit events filtered by tenant, actor and type; a client identity sees only its own; a metric endpoint reports the counts the dashboard already computes; an alert fires on a stopped agent run.

**Out of scope.** A full observability stack. Log shipping without a host to ship to.

### 8.10 M15: Client portal as its own application (deferred)

**Objective.** Execute stage 1 of ADR-001 section 10: the portal becomes a separately built and deployed application, and the admin bundle stops carrying it.

**Gaps resolved.** The frontend boundaries row of section 4 and ADR open decision 1.

**Dependencies.** ADR-001 section 10 prerequisites: a second build, an authentication decision for a second origin, extraction or duplication of the shared client and UI modules, and an update to the sync script. Nothing in the accounting chain waits on this, which is why it is last.

**Acceptance criteria.** Two builds in CI; a client identity downloads no founder code; the File's copies still pass `sync_file_sources.py --check`.

**Out of scope.** `packages/` and `apps/` unless this milestone demonstrates the need (ADR-001 section 5.5).

## 9. Priority and Critical Path

### 9.1 Distribution

Counts are exact: findings and conflicts first, then the domain rows of section 4.

| Priority | Findings and conflicts | Domain rows | Total |
| --- | --- | --- | --- |
| P0 | 0 | 0 | 0 |
| P1 | 10: C-01, C-03, C-06, F-04, F-06, F-07, F-08, F-09, F-10, F-11 | 16: identity, tenant model, RLS policy correctness, organisation and client management, ERPNext integration, accounting adapter framework, tenant provisioning, secrets management, agent runtime, workflow execution, general ledger, AP and AR, audit, backup and recovery, environments and deployment, Status Dashboard | 26 |
| P2 | 4: F-01, F-02, F-03, F-13 | 11: frontend boundaries, API contracts, RLS structural coverage, application authorisation, agent registry, bank reconciliation, financial close, financial reporting, documents, observability, documentation accuracy | 15 |
| P3 | 2: F-05, F-12 | 4: tasks, approvals, fixed assets and tax and client budgeting, CI | 6 |

**Not counted above.** C-02 and C-04 carry no priority in this table: C-02 is a founder decision (FD-1) rather than a finding, and C-04 is scoped inside M10. C-05 is recorded as a strength. Every other row of section 4 and every finding of section 5 appears in exactly one row of the table above, so the totals reconcile: 47 rows, 0 at P0.

**Why there is no P0, and what that rests on.** The controls that would normally carry a P0 are present and tested: forced row level security with a catalog walk in CI, application authorisation checked by three static or live tests, a real-data guard that refuses any client record not marked synthetic, and no confirmed evidence that any deployment holds real client data. That last clause is deliberately narrow. The external preview API's backing environment was never established (A-1), so this document draws no conclusion about what that environment held, in either direction: it is not claimed to have held real client data, and it is not claimed to have held only synthetic data. Since FIT-1 the published File makes no request to it, so that environment no longer bears on what the File shows. If A-1 resolves to an environment holding real client data with the current controls, this distribution changes before anything else in it does.

### 9.2 Dependency table

| Task | Depends on | Why |
| --- | --- | --- |
| R1 missing-executor guard | none | a correctness fix inside the engine; no decision, no external system |
| R2 FIT-1 | none (approved in ADR-001 section 6.2) | the prerequisites are technical and internal to the File and the sync script |
| R3 knowledge isolation coverage | none | a test and naming correction |
| R4 documentation corrections | none | four sentences |
| M10 binding, adapter and secret store interface | FD-1 (provider); no founder decision for the interface or the binding | the adapter needs to know which system it speaks to; the secret store interface and the startup guard do not |
| Production secret provider | FD-3, recorded as FD-2 | a managed provider is usually chosen from the hosting platform, so the host decides it |
| M11 provisioning | M10, FD-3, and the production secret provider chosen after FD-3 (FD-2) | a Site needs somewhere to be created and a credential to be held for real |
| M12 real ledger | M10, M11, FD-6, R1 landed | a chart of accounts comes from the Site; mapping rules are the founder's; and the first real executor must not be able to "succeed" through a default |
| M13 AP and AR | M12 | invoices resolve against a real chart of accounts |
| M14 audit read and monitoring | none | independent, and may run in parallel with M10 |
| M15 portal application | ADR-001 section 10 prerequisites | second build, second origin authentication, shared module extraction |
| Client-facing delivery (F-13) | M12 | there is nothing worth delivering before the ledger is real |
| PITR and off-site backup | FD-3 | depends on what the platform offers |
| Object storage and scanning | FD-3 | same |

```mermaid
flowchart LR
  subgraph REM["Immediate safety remediation"]
    R1[R1 executor guard]
    R2[R2 FIT-1 demo]
    R3[R3 knowledge coverage]
    R4[R4 doc corrections]
  end
  subgraph ACC["Accounting critical path"]
    FD1[FD-1 provider] --> M10
    M10 --> M11
    FD3[FD-3 hosting] --> M11
    FD3 --> SP[production secret provider]
    SP --> M11
    M11 --> M12
    FD6[FD-6 mapping rules] --> M12
    R1 --> M12
    M12 --> M13
    M12 --> DEL[client delivery]
  end
  subgraph PAR["Parallel"]
    M14[audit read + monitoring]
  end
  subgraph DEF["Deferred frontend"]
    M15[portal application]
  end
  FD5[FD-5 real data gate] --> PROD[any real client data]
  M11 --> PROD
  M12 --> PROD
  M14 -.-> M12
  M15 -.-> M12
```

### 9.3 The critical path, stated plainly

The accounting chain is **FD-1, then M10, then M11 (which also needs FD-3 and the production secret provider), then M12 (which also needs FD-6)**. Everything that makes the product a finance operations agency rather than an operations CRM sits behind it. One founder decision, FD-1, gates the first step of it; FD-3 gates provisioning and the production secret provider, and FD-6 gates the first real posting.

R1 has landed (PR #4, merge `1fea6c3`), before M10 begins, which is where it belonged: it was small, it removed a way the engine reported success without doing work, and leaving it until M12 would have meant every workflow written in between inherited the false success. It did not build any business capability, and M12 is still the milestone that registers the first real executor.

Work that runs in parallel and should: R2, R3 and R4 (safety and accuracy, none of them touching the accounting chain), M14 (audit read and monitoring), and the predicate-correctness test that section 6.2 identifies.

Work that should not begin yet: `apps/` and `packages/` (no second consumer and no answer to the Files renderer constraint), a build orchestrator, microservices, and any payment execution. Each is deferred by ADR-001 or by TIS-001 Part 22, not by preference. M15 is deferred by sequencing rather than by decision: nothing blocks it except its own cost.

## 10. Founder Decisions Required

Only decisions that need the founder are listed. Each one is a choice between defensible options that the repository cannot make for him, and each names the work it blocks. Technical questions that repository evidence can settle are answered in the body of this document instead, not here. FIT-1 is not in this list: ADR-001 section 6.2 already decided it, and section 13 of that record carries the implementation.

*(Register note, added 2026-12-11: the live decision register is now the Master Implementation Checklist's Decision Register, FD-01 to FD-30; this section's FD-1 to FD-7 correspond to FD-01 to FD-07 there. FD-1 and FD-3 are decided — see the notes on them below — and the post-redesign reconciliation is section 14.)*

### FD-1. Which accounting system holds a client's books?

- **Question.** Is ERPNext the system of record for client ledgers, as the working target architecture states, or is another system acceptable for the first clients?
- **Alternatives.** (a) ERPNext per customer Site, as the target says. (b) Odoo, for which an adapter already exists in this repository. (c) One system now and the other later, behind the adapter interface.
- **Recommended option.** (a), ERPNext, because it is what the target architecture names and it is the only option that matches the multi-Site, multi-company, per-customer isolation model the business is designed around. Keep the Odoo adapter as a second provider rather than deleting it: it costs nothing while unregistered and it is the only worked example of the adapter contract.
- **Evidence and trade-offs.** `grep -ri erpnext` over the whole repository returns nothing, including every specification document, so the target is not reflected in any code or design document yet. The Odoo adapter (507 lines, 28 tests) is real work that either becomes a second provider or is retired. ERPNext's own API, Site model and multi-company behaviour have not been examined in this repository at all, so choosing it starts from zero knowledge of its API.
- **Blocked until decided.** M10 (the adapter), M11 (provisioning), M12 (posting).

*(Decided since this analysis was written — annotation added 2026-12-11. FD-1 is settled: ERPNext, self-hosted per customer, operated by this company; recorded as `Decided` in the checklist Decision Register as FD-01, and as FAD-01 and FAD-03 there. The question, alternatives and evidence above are kept unchanged as the record of the decision's context. See section 14.)*

### FD-2. Which secret store holds per-tenant credentials in production?

- **Question.** Once the platform has a real host, which secret store holds per-customer accounting credentials, and who can rotate them?
- **Alternatives.** (a) A managed secret manager from the hosting platform. (b) An encrypted column in the platform database with a key held outside it. (c) Environment variables per deployment, one deployment per tenant.
- **Recommended option.** (a), a managed secret manager, chosen once FD-3 settles the host. (b) is the fallback if the host offers nothing; (c) does not scale past a handful of clients and makes rotation a redeploy.
- **What does not wait for this decision.** M10 builds the interface, a local development provider, credential references rather than values, and a startup refusal outside development when no production provider is configured. That work is deliberately decision-free, so the accounting path does not stall on hosting.
- **What this decision adds.** The concrete provider, and the verification of rotation, access control, auditing and recovery behaviour against it.
- **Evidence and trade-offs.** Today every secret is an environment variable and there is no store (`backend/app/core/config.py`, `docs/operations/runbook.md` line 97). The session encryption design already reached the same conclusion for a different secret: the founder's 2026-12-09 decision recorded that a session key must live somewhere a database backup does not reach, which is why `SESSION_KEY_PROVIDER` defaults to `none` rather than to a column. The same reasoning applies to accounting credentials.
- **Blocked until decided.** Storing a real per-tenant credential with a production provider, and therefore any real client connection.

### FD-3. Where does a customer's Site live, and who creates it?

- **Question.** Are customer Sites hosted by the agency, by a managed ERPNext host, or on the customer's own infrastructure, and does the platform create them or does a person?
- **Alternatives.** (a) Agency-hosted, one Site per customer, created by the platform. (b) Managed ERPNext hosting, created by the platform through the provider's API. (c) Customer-hosted, connected but not created by the platform.
- **Recommended option.** (a) for the first pilot clients, with the platform creating the Site, because it is the only option where the platform can guarantee configuration, backups and isolation. (c) should stay supported as a connection mode, since some clients will insist on it.
- **Evidence and trade-offs.** No hosting decision exists in the repository: `docs/deployment-config.md` records a Railway topology for the platform itself and says plainly that nothing is provisioned. Provisioning introduces cost per Site and an operational burden (upgrades, backups, monitoring) that does not exist today. Option (c) moves that burden to the client but weakens the isolation and backup guarantees the business sells. This decision also settles the production secret provider in FD-2, and it is the reason the secret provider is not a prerequisite for M10.
- **Blocked until decided.** M11, the production secret provider, PITR and off-site backup, and object storage.

*(Decided in principle since this analysis was written — annotation added 2026-12-11. Agency-hosted, company-operated Sites: checklist FD-03, `Decided` in principle, with the per-tier topology split out as the open decision FD-09. A customer-hosted Site remains at most a supported connection mode; treating a customer-operated instance as production is forbidden (FAD-01). The question and alternatives above are kept unchanged as history. See section 14.)*

### FD-4. How does a legal entity map to an external company?

- **Question.** When one customer Site holds several companies, is the mapping one legal entity to one external company, and which side owns the mapping when they disagree?
- **Alternatives.** (a) One to one, enforced by a unique constraint. (b) Many legal entities to one external company, for groups that consolidate. (c) Free mapping with a review step.
- **Recommended option.** (a), one to one, with the mapping recorded on the legal entity. It is the simplest rule that prevents two entities silently posting into one company's books.
- **Evidence and trade-offs.** Today the external reference sits on the client (`core.client_accounting_configurations.external_entity_reference`) and legal entities have no external reference at all (F-09), so the current model cannot express (a), (b) or (c) correctly. Enforcing one to one makes a future consolidation model a deliberate change rather than an accident.
- **Blocked until decided.** M10's binding design, M11's activation checks.

### FD-5. When does the platform accept real client data?

- **Question.** What has to be true before `ALLOW_REAL_CLIENT_DATA` is turned on?
- **Alternatives.** (a) After the Egyptian data-protection review and the security work in section 6.9. (b) For one pilot client, with a written exception and the same controls. (c) Not until staging exists and a restore drill has run.
- **Recommended option.** (c), which contains (a): the review, the controls, staging, and one successful restore drill. A pilot under (b) before a restore drill means the first real client's books are less recoverable than the test fixture's.
- **Evidence and trade-offs.** The guard is implemented and refuses a non-synthetic client record while the flag is off (`backend/app/core/config.py`, `docs/deployment-config.md` "Egyptian data-protection gate"). Backup is proven only as a dump and restore into a fresh database; PITR, WAL archiving and a drill do not exist.
- **Blocked until decided.** Every milestone after M12 in a real deployment.

### FD-6. The chart of accounts and the mapping rules

- **Question.** The five questions in `docs/milestone-8-reporting-documents.md` section 4: which field a rule keys on, the debit and credit account per key, whether rules are per client, per currency or shared, what happens when no rule exists, and what a promoted draft needs before it can post.
- **Alternatives.** As stated in that document; the mechanism supports all three scopes and refuses ambiguity rather than guessing.
- **Recommended option.** Rules scoped per client, keyed on `transaction_type` first with `proposed_account_code` as the tie-breaker, and a refusal (not a fallback account) when no rule exists. That keeps an unmapped transaction visible instead of posting it somewhere plausible.
- **Evidence and trade-offs.** `finance.account_code_mappings` ships empty and the promotion refuses until rules exist (`docs/milestone-8-reporting-documents.md` section 4). A fallback account would make the ledger look complete while hiding unmapped work, which is the failure mode a finance operation cannot afford.
- **Blocked until decided.** M12, and any real transaction preparation.

### FD-7. When does the client portal become its own application?

- **Question.** Is the portal split into its own build and deployment now, or after the ledger work?
- **Alternatives.** (a) Now, as ADR-001 stage 1. (b) After M12. (c) Never, and the portal stays a surface inside the admin bundle.
- **Recommended option.** (b). The split is real work with a deployment cost, and nothing a client sees today is blocked by it; doing it after the ledger means the portal is split once, around screens that are final.
- **Evidence and trade-offs.** ADR-001 section 10 lists the prerequisites, including a decision on authentication for a second origin, because `AuthProvider` and the login screen are shared today. Doing it now also touches `sync_file_sources.py`, since the File carries `portal.tsx` and its screens as copies.
- **Blocked until decided.** M15.

## 11. Deferred Work

### 11.1 Deferred implementation

| Item | What it is | Why deferred | Where it is recorded |
| --- | --- | --- | --- |
| `apps/` and `packages/` | The target directory layout and the four candidate packages | No second consumer exists; the Files renderer cannot resolve an import outside its project directory, and none of the three routes in ADR-001 section 7 is chosen | ADR-001 sections 5 and 7 |
| Build orchestrator | Turborepo, Nx or similar | Two applications with two build systems do not demonstrate the need | ADR-001 section 5.5 |
| API type generation | Generating `frontend/src/api/types.ts` from the OpenAPI document | Needs a decision on where generation runs; today the types are hand-maintained (P3) | ADR-001 open decision 5 |
| Payment execution | Any path that moves money | Refused by design: `execute_payment` is a restricted tool that always refuses, and TIS-001 Part 22 lists payment execution as a non-goal | `backend/app/agent_runtime/gateway.py`, `docs/tis-001-coverage.md` Part 22 |
| Real-time push | SSE or WebSocket for approvals and exceptions | Polling at 30 seconds is sufficient, and `docs/realtime.md` states the condition that would justify push | `docs/realtime.md` |
| Object storage migration | Moving document content off the filesystem | Needs the hosting decision (FD-3) and a provider account | `docs/deployment-config.md` |
| PITR and WAL archiving | Continuous backup | Same hosting decision; the nightly dump path is the only proven one | `docs/deployment-config.md` "Backups and recovery" |

FIT-1 was in this table until the change that carries this line. It is implemented; section 8.2 records what was done and how it was measured.

### 11.2 Unverified external assumptions

The seven assumptions the task named, each with what this analysis could establish and the exact check that would settle the rest. Nothing below is inferred to be fine.

**A-1. What environment backed the external preview API host the File used to name?**
**UNVERIFIED, and no longer load-bearing.** The repository recorded the host and nothing else: no owner, no deployment description, no infrastructure file. It is not claimed to have been production and not claimed to have been synthetic, and no conclusion about the data classification of that environment is drawn. Since FIT-1 the File names no host and makes no request, so nothing in the published page depends on the answer. **How to check, if it ever matters again:** ask the founder which environment the tunnel exposed, or read the platform project that served that subdomain; the repository cannot answer it.

**A-2. Did the preview host answer?**
**VERIFIED: no, at the time measured.** Two requests on 2026-12-10 at 12:25 EET, `GET /api/v1/health` and `GET /`, both answered HTTP 502 with the hosting platform's error page (6.6 s and 7.3 s). The domain resolved and the platform answered; the upstream behind it was not serving. That is a dated observation and not a claim about the host now, which no longer matters to the File: FIT-1 removed the dependency. Recorded as finding F-06.

**A-3. What access controls protect the external Files publication?**
**PARTLY VERIFIED, and only to the extent of one reported setting.** For `https://files.instinct.com/9b29z7hceo6b` the hosting platform returned `access: PRIVATE` at generation 28, published revision `filerevision-01M9E914K3AM6G1GNC9VV1SFKT`. That value is recorded exactly as the platform returned it. It is not an independently verified owner-only guarantee: how the platform enforces it, what a shared link permits, whether reads are logged, and whether any other access path exists are all **unverified**. **How to check:** the platform's access log and its documentation for the `PRIVATE` setting, neither of which the repository can reach.

**A-4. Can the Files platform build from a path such as `apps/status-dashboard`?**
**UNVERIFIED.** Nothing in the repository or the platform evidence answers it. **How to check:** create a scratch File, point it at a copy of the project placed at that path, and build. This is a platform experiment, not a repository change, and it should not be run against the published File.

**A-5. What is the actual state of the Auth0 integration path?**
**UNVERIFIED, and no tenant exists.** What the repository shows: `OIDCProvider` verifies issuer, audience and JWKS; `assert_runtime_safe` refuses to boot outside development with local auth or without issuer and audience; `docs/deployment-config.md` records Auth0 as the staging and production provider. No tenant, no client id, no MFA policy, and no run against a real provider. **How to check:** provision a development Auth0 tenant and run the login path against it, which needs an account and credentials that do not exist.

**A-6. What infrastructure is available for isolated customer ERPNext Sites and databases?**
**UNVERIFIED.** The repository contains none, and no hosting decision exists beyond a documented but unprovisioned Railway topology for the platform itself. **How to check:** FD-3, then a provisioning experiment against whatever host is chosen.

**A-7. What secrets-management and deployment capabilities exist today?**
**VERIFIED for secrets: none.** Configuration is environment variables (`backend/app/core/config.py`), CI scans the tree for credential shapes, and `docs/operations/runbook.md` marks secrets management UNPROVEN. **Verified for deployment:** local development only; staging and production are documented and never deployed; no service definition exists in the repository.

### 11.3 Future architectural decisions

Not deferred implementations but decisions that will have to be taken later, recorded so they are not re-litigated by accident: whether the platform database ever holds client ledger data (the target says no), whether a second accounting provider is kept long term (FD-1), whether corporate scope ever narrows below "the founder sees every tenant", and whether the Files renderer constraint is answered by a platform change rather than by copies (ADR-001 section 7).

---

## 12. Acceptance Criteria for the Next Milestone

Milestone 10 (section 8.5) is complete when all of the following hold. This is the definition a future agent should be handed with the milestone. It assumes R1 (section 8.1) has landed first, and it has (PR #4, merge `1fea6c3`): M10 adds capability on top of a workflow engine that no longer reports success for a step it did not execute.

**Capability**
1. A client's accounting configuration resolves to one provider, one Site reference and one credential reference, and two legal entities of that client can resolve to two different external companies.
2. `POST /integrations/accounting/{provider}/verify` returns a typed success against a stub transport for a configured client, and a typed refusal naming the missing pieces for an unconfigured one.
3. `GET /integrations/accounting/adapters` lists the provider the registry actually holds, and the registry refuses an unknown provider with 503 rather than an empty success.
4. A client whose connection fails is visible as failed on the founder dashboard, with the failure reason, and the reason contains no secret material.

**Secret store**
5. Credentials are stored and read only by name through one interface; a local development provider implements it, and no credential value is ever written to a database column or a configuration file by the new code.
6. Outside development, the application refuses to start when no production secret provider is configured, and a test proves that refusal. Which production provider to use is FD-2 and is not part of this milestone.

**Security**
7. No credential value appears in any response body, log line, audit payload, prompt or database column; a sentinel-credential test asserts all five.
8. A cross-tenant read of a binding answers 404, and `backend/tests/test_tenant_isolation.py` gains a case for the new table.
9. The provider code is constrained at write time to the registry's vocabulary.
10. The new table carries `client_id`, forced row level security and a policy, and `test_rls_coverage.py` passes without modification.

**Correctness and delivery**
11. The migration upgrades from an empty database to head and downgrades cleanly; CI's migration job passes.
12. The backend suite passes with no new skips, and `build_status.py --check` passes because `frontend/file-status/src/status.generated.json` was regenerated from the same run.
13. `sync_file_sources.py --check` passes if any File copy changed.
14. `docs/tis-001-coverage.md` and `docs/deployment-config.md` describe the new capability and no longer contain the statements behind F-01 and F-02.
15. Nothing outside the milestone's scope is modified: no `apps/`, no `packages/`, no CI workflow change beyond what the milestone needs, no change to the agent runtime, no posting path.

**Evidence**
16. The pull request body states which acceptance criteria are proven by which test, and names anything unproven. A criterion without a test is reported as unproven, not as done.

## 13. Evidence and Verification

### 13.1 Exact sources

**Architecture and specifications**
- `docs/architecture/ADR-001-frontend-application-boundaries.md` (read in full, 579 lines)
- `docs/master-blueprint.md`, `docs/service-delivery-blueprint.md`, `docs/agent-workforce-specification.md`, `docs/dbi-001.md`, `docs/data-dictionary.md`, `docs/mvp-business-blueprint.md`
- `docs/milestone-6.md`, `docs/milestone-7-frontend.md`, `docs/milestone-8-reporting-documents.md`, `docs/milestone-9-client-portal.md`
- `docs/api-contracts.md`, `docs/deployment-config.md`, `docs/realtime.md`, `docs/tis-001-coverage.md`, `docs/operations/runbook.md`
- `README.md` (Arabic; lines 481, 611, 625 quoted in F-04), `backend/README.md`
- `frontend/file-status/README.md`

**Backend**
- `backend/app/api.py`, `backend/app/main.py`, `backend/app/core/{config,deps,database,permissions,health,pg_version}.py`
- `backend/app/modules/{identity,clients,organization,agents,tasks,workflows,approvals,documents,finance,reporting,support,sessions,exceptions,dashboard,security,budgets,permissions,engagements,integrations}/`
- `backend/app/modules/audit/{models,service}.py` (no router: F-07)
- `backend/app/agent_runtime/{runner,gateway,client,sdk,loader,context,validation,budget,cost,models}.py`
- `backend/app/workflow_engine/{engine,worker,consumer,publisher,queue,outbox,retry}.py`
- `backend/app/approval_engine/service.py`, `backend/app/security_engine/kill_switch.py`
- `backend/app/integrations/accounting/{base,odoo,registry}.py`, `backend/app/integrations/transport.py`, `backend/app/integrations/banking/statements.py`
- `backend/app/shared/seed/bootstrap.py`, `backend/app/shared/seed/data/*.json` (81 roles in `roles.json`)

**Migrations** (38 revisions, head `0037_rls_coverage`): `backend/migrations/versions/0002_row_level_security_and_grants.py`, `0013_dbi001_audit_events.py`, `0022_security_controls.py`, `0024_account_code_mappings.py`, `0025_transaction_status.py`, `0027_cost_attribution.py`, `0028_agent_sessions.py`, `0032_session_retention.py`, `0033_session_content_store.py`, `0035_task_code_uniqueness.py`, `0036_catalogue_uniqueness.py`, `0037_rls_coverage.py`

**Tests** (64 files, 461 declared test functions): `test_rls_coverage.py`, `test_tenant_isolation.py`, `test_permission_coverage.py`, `test_permission_matrix.py`, `test_body_tenant_guards.py`, `test_odoo_adapter.py`, `test_integration_adapters.py`, `test_banking_statements.py`, `test_agent_runtime.py`, `test_workflow_engine.py`, `test_workflow_worker.py`, `test_approvals.py`, `test_kill_switch.py`, `test_security_controls.py`, `test_documents_api.py`, `test_reporting.py`, `test_transaction_drafts.py`, `test_promotion.py`, `test_mapping_rules.py`, `test_dump_restore.py`, `test_status_board.py`, `test_deployment_guards.py`, `test_cost_attribution.py`, `test_budgets.py`, `test_session_retention.py`, `test_session_crypto.py`, `test_founder_decisions.py`

**Frontend**
- `frontend/index.html`, `frontend/src/main.tsx`, `frontend/src/root.tsx`, `frontend/src/live/{shell,portal,auth,login,ui,views,views-finance,views-foundation}.tsx`, `frontend/src/api/{client,types}.ts`, `frontend/vite.config.ts`, `frontend/package.json`
- `frontend/file-status/src/{App,board,root,main}.tsx`, `frontend/file-status/src/api/{client,config,types}.ts`, `frontend/file-status/src/status.generated.json`, `frontend/file-status/status-log.json`, `frontend/file-status/tsconfig.json`
- `backend/scripts/sync_file_sources.py`, `backend/scripts/build_status.py`

**Configuration and delivery**
- `.github/workflows/ci.yml`, `docker-compose.yml`, `backend/Dockerfile`, `backend/requirements.txt`, `backend/requirements-dev.txt`, `infrastructure/docker/init/01-runtime-role.sh`, `infrastructure/dev/{boot,watchdog}.py`, `infrastructure/dev/start.sh`
- Placeholders read and confirmed empty: `workers/`, `integrations/`, `shared-contracts/`, `documentation/` (README files only)

### 13.2 Starting point

`main` at `100001f51b81b6078dccb416e4b7da957fb661a8`, branch `docs/architecture-gap-analysis` cut from it, working tree clean at the cut. The document's CI evidence was last validated at branch head `df3a74a5634eb2c9206fcc61de78da79c92b5e50`, where run 48529239519 (run number 75) passed all five jobs. That commit is the parent of the commit that carries this sentence. The sentence's own commit is a documentation-only change and no CI result is claimed for it here; the run it triggers is reported outside the document rather than inside it, because a file cannot record the result of the run that produced it.

### 13.3 Checks actually run, with results

| Check | Command or method | Result |
| --- | --- | --- |
| Both pull requests merged | `git log --oneline` on `origin/main`; merge commits `50d3ad7` and `100001f` | merged |
| ADR present on `main` | `git cat-file -e origin/main:docs/architecture/ADR-001-frontend-application-boundaries.md` | present |
| File copies in step with `frontend/src` | `python3 backend/scripts/sync_file_sources.py --check` | `all 21 File copies match frontend/src`, exit 0 |
| No ERPNext anywhere | `grep -ri erpnext` over the tree | no matches |
| Adapter registry empty | read `backend/app/integrations/accounting/registry.py` | `_ADAPTERS = {}` |
| Workflow executors empty (baseline) | read `backend/app/workflow_engine/engine.py` at `100001f` | `EXECUTORS = {}`, `_default_executor` returned `{"status": "ok"}` |
| R1 present on `main` | `git log --oneline origin/main`; read `backend/app/workflow_engine/{engine,retry}.py` on `main` | merge `1fea6c3` (PR #4), implementation `26a908b`: `executor_for()` raises `MissingExecutor`, `_default_executor` is gone, and `UNREGISTERED_EXECUTOR` is a `(0, 0)` policy entry |
| R1 regression tests on `main` | `python -m pytest -q tests/test_workflow_engine.py tests/test_workflow_worker.py` | pass; an unregistered task type fails the step, the task and the run with no retry, and a registered executor still completes |
| Audit has no router | `ls backend/app/modules/audit` | `__init__.py`, `models.py`, `service.py` only |
| Route count | route decorators counted per module router with grep | 175 total |
| Table count | `grep -rh "__tablename__" backend/app` | 67 mapped tables |
| Permission catalogue | `build_catalog()` in `backend/app/core/permissions.py` | 40 codes, 10 resources by 4 categories |
| Migration chain | `ls backend/migrations/versions` | 38 revisions, head `0037_rls_coverage` |
| Test inventory | `grep -rh "^def test_" backend/tests` | 461 declared test functions in 64 files |
| Frontend navigation | read `frontend/src/live/shell.tsx` and `portal.tsx` | 16 founder tabs, 9 portal tabs |
| Preview host availability | `curl` to `https://preview-chat-29dc44b7-7813-4a6d-af4d-ad1d5e294ac3.space-z.ai/api/v1/health` and `/` | HTTP 502 both, 2026-12-10 12:25 EET |
| Files publication access | read the File's publication metadata from the hosting platform for https://files.instinct.com/9b29z7hceo6b | platform returned `access: PRIVATE`, generation 28, revision `filerevision-01M9E914K3AM6G1GNC9VV1SFKT` (a reported setting, not an enforced guarantee) |
| Line counts | `wc -l` over `backend/app` and `frontend/src` | 17,855 and 12,358 |
| CI on the validated head | GitHub Actions run 48529239519 (run 75, pull_request event) at `df3a74a` | success; all five jobs passed, backend job 486 passed, 1 skipped, 0 failed. Latest completed validation before this documentation-only update |

### 13.4 What was not run, and why

- **The backend test suite, locally.** Its dependencies are not installed in this analysis environment, and section 11 of the task prohibits installing dependencies, so no test was run here by hand. Two different things are often confused in that sentence, so they are separated here. The generated figures file `frontend/file-status/src/status.generated.json` records a run at `50d3ad7`, which is its own source commit and is not the head of this pull request. CI on this pull request's head `df3a74a` ran the suite itself in run 48529239519 (run 75) and reported 486 passed, 1 skipped, 0 failed. That CI run is the executed test evidence for the validated head; the figures file was not regenerated by this documentation change and still names `50d3ad7` as its source. Neither result measures the claims in this document, only the repository at those commits.
- **`build_status.py --check`.** It requires a junit file from a pytest run, so it could not be executed without the suite.
- **The frontend build and typecheck.** `npm ci` installs dependencies, which the task prohibits.
- **Anything against a live ERPNext, Odoo, Auth0 or bank.** None exists, and none is authorized.
- **Any change to a File, a deployment, a credential or an external service.** None was made. The only platform interaction was reading the File's publication metadata.

### 13.5 Files created or modified by this change

One file: `docs/architecture/architecture-gap-analysis.md`. No source, test, migration, CI or deployment file is touched, and no other documentation file is edited. The findings that ask for documentation corrections (F-01 to F-04) are recorded here rather than applied, because the task limits this change to one document.

Two commits, both on `docs/architecture-gap-analysis`, both in the same pull request: the analysis itself, then a consistency pass that corrects the F-08 sequencing, the FIT-1 framing, the knowledge-isolation claim, the P0 and publication-access wording, the secret store split, and the milestone order into tracks. Both commits touch this file only.

### 13.6 R1 after merge

R1 (section 8.1) is implemented on `main`. PR #4 merged as `1fea6c3227c17c63e85a3645c461f0479b85498e`; `26a908bea4577b92e68e045b5e0695b23c467fcb` carries the guard and its tests, and `9c421c7b2171f80276e4db576fa9668f8dfaad68` regenerates the board figures against `26a908b`. CI on `9c421c7` was run 48536620721 (run 79): all five jobs passed, the backend job reported 490 passed, 1 skipped, 0 failed, and both gates inside it passed (`status figures match this run and this tree`, `all 21 File copies match frontend/src`).

What this document claims about R1 stops there: an unregistered task type no longer produces a completed step or a successful run. It does not claim a business executor exists. `EXECUTORS` is still empty, no `_default_executor` remains anywhere under `backend/`, and the first real ledger executor stays M12's deliverable.

One piece of the evidence behind that needed correcting, and it is recorded here rather than quietly fixed: the worker test that proves a transient failure is retried raised `TransientError` without importing it, so what the engine classified was a `NameError` and the test passed for the wrong reason. The same change that carries this paragraph imports the symbol and asserts the recorded category and reason, so the test now fails if the import goes away.

### 13.7 FIT-1 after implementation

R2/FIT-1 (section 8.2) is implemented in the pull request that carries this section, on branch `feat/status-dashboard-synthetic-demo`. The code, the sync script, the File's tests, the File's own client and two architecture documents changed; nothing in the backend application changed, and no migration was added.

| Check | Command | Result |
| --- | --- | --- |
| the suite | `python3 -m pytest -q --junitxml=...` in `backend/` | `499 passed, 1 skipped, 0 failed` |
| the board's figures | `python3 scripts/build_status.py --junit ... --check` | `status figures match this run and this tree` |
| the File's copies | `python3 scripts/sync_file_sources.py --check` | `all 20 File copies match frontend/src` |
| the File's tests | `python3 -m pytest -q tests/test_status_board.py` | 19 passed |
| the File's TypeScript | `npx tsc -p file-status --noEmit` in `frontend/` | exit 0, no output |
| the published page | a Files build of this tree opened in a browser; every tab walked, `performance.getEntriesByType('resource')` read | 16 resource entries, all same-origin on the Files host, zero external; 16 founder tabs and 9 client tabs render with data and no error text; the banner is visible in both; console clean; a simulated approval moved the pending count from 3 to 2; the portal's access-boundary panel answered `مرفوض (404)` for another client's records |
| the demonstration's organization | `frontend/file-status/src/demo/organization.ts` read, and eight drift tests over the blueprint data in `test_status_board.py` | 7 divisions, 83 roles, 20 active, 63 inactive, 6 agents, all derived from `DIVISIONS`, `ROLES` and `AGENTS`; division totals reconcile; every role, chief and agent-role assignment names a defined record |
| publication | `tools file build`, then `tools file publish` | generation **31**, revision `filerevision-01M9G0E9NPZ0DSMGAM6M4RE44B`, access `PRIVATE`, https://files.instinct.com/9b29z7hceo6b; the plain URL was reopened afterwards and served that revision with the banner, the blueprint summary, 7 departments summing to 83 positions, 6 agents, and zero external origins |
| earlier publications, kept as history | the same two commands, earlier in the same pull request | generation **30**, revision `filerevision-01M9FZDJHC357BYPR870TKV3MA` (the blueprint alignment), and generation **29**, revision `filerevision-01M9FY6B3994QM4SVHM3Y39AEH` (the first FIT-1 publication) |
| CI on the head | GitHub Actions run `48547771139` on `d559114`, pull request #6 | `success`; all five jobs green; backend `507 passed, 1 skipped, 0 failed`, and both gates inside it passed |

What this section does not claim: that the platform renders the File identically to the build that was measured, that any fixture record corresponds to a real one (none does, by design), or that the operational frontend behaves differently. It did not change.

### 13.8 R3 after implementation

R3 (section 8.3) is implemented in pull request #7, branch `test/knowledge-tenant-isolation-coverage`, cut from `main` at the merge of PR #6 (`c4de5cc`). The dependency gate was checked before any branch existed: PR #6 is merged (`merged: true`, 2026-12-10T13:12:14Z, merge commit `c4de5cc`, head `23a7278`), its final CI on `23a7278` was green (run 48552941700), and `main` at `c4de5cc` contains the FIT-1 implementation, the blueprint alignment, the strengthened assignment test and the generation 31 documentation. CI on that `main` head was also green (run 48553665969).

**The read-path finding.** `knowledge.knowledge_versions` has no application read path. `backend/app/modules/knowledge/` held only an empty `__init__.py` and now carries a docstring; there is no SQLAlchemy model for any `knowledge` table (`grep -rn 'schema="knowledge"' backend/app` returns nothing), no repository, no route, and no agent tool (`TOOLS` in `backend/app/agent_runtime/gateway.py` holds 13 tools, none of them knowledge). The table is reached only by migrations `0008` (creation), `0021` (the `client_id` column) and `0037` (forced RLS and the `tenant_isolation` policy), and by `test_pack_catalogue.py::test_knowledge_versions_carry_a_client`, which reads a column list from the catalogue rather than a row.

**Outcome B, and why.** With no application-level path that accepts a tenant context and reads the table, there is nothing to exercise behaviourally. Adding a retrieval endpoint or a service to make a test possible is a speculative capability, and a raw SQL probe would prove the policy rather than an application path. The task excludes both, so neither was done. The table is recorded as **reserved, with no active application retrieval path**, and its behavioural isolation remains **unproven**. What is proven is structural: the table carries `client_id`, RLS is enabled and forced, and a policy exists, which `test_rls_coverage.py` walks from `pg_class` and `pg_policy` for every client-scoped table.

**The rename.** The test named for knowledge retrieval is now `test_client_a_agent_cannot_retrieve_client_b_document_through_the_tool`, with a docstring naming the path it exercises and what it does not. Its body and assertions are unchanged: an agent scoped to client A asks the gateway for client B's document and gets `tenant_violation`. No other file referenced the old name, and the old name no longer appears anywhere in the tree.

| Check | Command | Result |
| --- | --- | --- |
| the old name is gone | `grep -rn test_client_a_agent_cannot_retrieve_client_b_knowledge` over the tree | no matches |
| the renamed test and its file | `python3 -m pytest -q tests/test_tenant_isolation.py` | 8 passed |
| focused, with the structural and File checks | `python3 -m pytest -q tests/test_tenant_isolation.py tests/test_rls_coverage.py tests/test_status_board.py` | 38 passed |
| the full suite | `python3 -m pytest -q --junitxml=...` in `backend/` | `507 passed, 1 skipped, 0 failed` |
| the board's figures | `python3 scripts/build_status.py --junit ... --check` | `status figures match this run and this tree` |
| the File's copies | `python3 scripts/sync_file_sources.py --check` | `all 20 File copies match frontend/src` |
| CI on the head | GitHub Actions run 48554884292 on `34d61f1`, pull request #7 | `success`; all five jobs green |
| publication | `tools file build`, then `tools file publish` | generation **32**, revision `filerevision-01M9G1WSJ5K59XFYTNFY0AHHCA`, access `PRIVATE`, https://files.instinct.com/9b29z7hceo6b; the plain URL was reopened afterwards and served that revision, with the synthetic-data banner, the blueprint summary (7 departments, 83 positions, 6 agents) and both demonstration personas |

**What the page does not show.** The published page does not render `status.generated.json`: the generated status section was taken off the page at the founder's request in an earlier round, and `test_the_page_keeps_the_board_and_the_app_but_not_the_status_block` fails if it returns. So the figures above are verified by the generator's `--check` and by the freshness test in `test_status_board.py`, not by the page. Republishing was still required, because the artifact is part of the tree the File is built from and the generation has to name the tree that carries the current figures.

**What this does not claim.** That knowledge retrieval exists, that it is behaviourally isolated, or that the policy's predicate is correct under load. The predicate is reviewed in section 6.2 and is the standard `corporate_scope OR client_id = tenant` shape. The first real retrieval path must arrive with its own cross-tenant test.

### 13.9 R4 after implementation

R4 (section 8.4) is implemented in pull request #8, branch `docs/reconcile-verified-implementation`, cut from `main` at the merge of PR #7 (`82f610f`). The dependency gate was checked before any branch existed: PR #7 is merged (merge commit `82f610ff4dd97ef050919678b8bbca7d15f07c85`, "Merge pull request #7"), `git merge-base --is-ancestor a7b14d4 origin/main` exits 0 so the merged tree carries the final R3 documentation correction, and CI on that merge commit was green (run 48558753479). The gate was decided on the git graph and that run, not on the GitHub integration's `merged` field, which reported `false` for every pull request in this repository, including #6, which is merged.

**Files modified.** Six: `docs/tis-001-coverage.md`, `docs/milestone-9-client-portal.md`, `docs/api-contracts.md`, `README.md`, `docs/architecture/architecture-gap-analysis.md`, and one module docstring in `backend/app/integrations/transport.py`. No test, migration, router, model, generator, CI file, figure or File source changed. `docs/deployment-config.md` was inspected and left alone, because it was already accurate.

| Check | Command | Result |
| --- | --- | --- |
| the File's copies | `python3 scripts/sync_file_sources.py --check` | `all 20 File copies match frontend/src` |
| the adapter test counts | `grep -c "def test_"` over `backend/tests/test_integration_adapters.py` and `backend/tests/test_odoo_adapter.py` | 7 and 28 |
| the registry is empty | `grep -rn "_ADAPTERS\|register(" backend/app` | `_ADAPTERS = {}` in `registry.py`; apart from that module's own definition the only `register(` in `backend/app` is the workflow queue registrar in `workflow_engine/consumer.py`, so no accounting provider is ever registered |
| the verify endpoint refuses | `backend/app/modules/integrations/router.py` read | `registry.get(provider)` raises `AdapterUnavailable` (503) before any adapter call |
| the reporting field | `grep -n "review_status\|publication_status\|delivery_status" backend/app/modules/reporting/router.py` | `ReportingRunOut` carries `review_status` and `publication_status`; no `delivery_status` |
| the RLS walk | `backend/tests/test_rls_coverage.py` read | walks `pg_class`/`pg_policy` for every table carrying a `client_id` column, plus one behavioural probe on `ops.task_dependencies` |
| the corrected claims are gone | `grep -rn "Odoo adapter is written\|an adapter does not exist" docs README.md`, and the same over `docs/` and `README.md` for `postgres:19` and for `delivery_status` in `docs/api-contracts.md` | no matches outside the findings register, which keeps them as history |
| CI on the documentation commit | GitHub Actions run 48560012473 on `6a1650e`, pull request #8 | `success`; `backend tests`, `migration chain from an empty database`, `frontend typecheck and build`, `no credentials in the tree` and `build the API image` all green |

The backend suite was not run locally: its dependencies are not installed in this environment and installing packages is outside the task's scope, so the CI run is the executed test evidence for this head and no local suite result is claimed. The job logs need repository admin rights through this session, so the per-job conclusions above are the workflow run's own record rather than a transcript of each job.

**What this does not claim.** No live Odoo, ERPNext, QuickBooks, Xero or Zoho connection was made; Odoo remains unregistered and no credential, real transport or provider was added; PostgreSQL 19 was not run and stays unverified; reporting delivery is still unbuilt; and the frontend prototype limitations stay distinct from the backend's enforcement. `status.generated.json` was not regenerated and no Files project was rebuilt or republished, so the published page is unchanged and does not carry these corrections.

### 13.10 R5 after implementation

R5 closes the contradiction section 5.3 recorded as still open: the reporting API field named `delivery_status` in `docs/milestone-8-reporting-documents.md` and in the generator that writes `docs/data-dictionary.md`. It is implemented in pull request #9, branch `docs/close-publication-status-contradiction`, cut from `main` at the merge of PR #8 (`a099fb8`). The ordering rule was checked before any branch existed: PR #8 is merged (merge commit `a099fb88006437b810b01bca38006eeaa21a49cd`, "Merge pull request #8"), `git merge-base --is-ancestor 6664b81 origin/main` exits 0 so the merged tree carries R4's final documentation correction, and `main` HEAD was that merge commit when the branch was cut. As in section 13.9, the gate was decided on the git graph, not on the GitHub integration's `merged` field, which reported `false` for every pull request in this repository, including #6 and #8, both of which are merged.

**Files modified.** Four: `docs/milestone-8-reporting-documents.md`, `backend/scripts/generate_data_dictionary.py`, `docs/data-dictionary.md` (the script's output, not an edit), and this file. No API, database, migration, test, router, model, CI file, figure or File source changed.

| Check | Command | Result |
| --- | --- | --- |
| the API field name in the code | `grep -n "review_status\|publication_status\|delivery_status" backend/app/modules/reporting/router.py` | `ReportingRunOut` carries `review_status` and `publication_status`; the module contains no `delivery_status` |
| the wrong name is gone from the documents | `grep -rn "delivery_status" docs README.md backend frontend` | three matches, all historical: the findings register rows for F-03, R4's own "what was done" record, and `backend/tests/test_founder_decisions.py`, which asserts the field is absent from a reporting response |
| the dictionary is the script's output | `cd backend && python3 scripts/generate_data_dictionary.py`, run twice at the same head | the second run leaves the file byte-identical |
| the dictionary's nullability against a real schema | started PostgreSQL 16 through `pgserver`, `python -m alembic upgrade head` (head `0037_rls_coverage`), then compared `information_schema.columns` with the model metadata for every column of every modelled table | 0 nullability mismatches; 12 model tables declare no schema and were not compared |
| the File's copies | `python3 scripts/sync_file_sources.py --check` | `all 20 File copies match frontend/src` |
| CI on the documentation commit | GitHub Actions run 48562530776 on `f6fc1a3`, pull request #9 | `success`; `backend tests`, `migration chain from an empty database`, `frontend typecheck and build`, `no credentials in the tree` and `build the API image` all green |

**What the regeneration carried beyond the field name.** The committed `docs/data-dictionary.md` had been generated at `b54c02a` (9 December 2026) and not regenerated since, so running the script also brought it to the current models: `Tables: 55` became `Tables: 59`, with `core.agent_sessions`, `core.agent_session_turns`, `core.agent_session_metadata` and `finance.client_accounts` appearing for the first time; columns added by migrations 0031 to 0035 appeared; and 25 existing lines changed nullability or type. The file changed by 115 insertions and 25 deletions, of which two lines are the field-name correction itself. These lines are the script's output, not edits, and the nullability of every one of them was checked against the migrated schema with no mismatch. The check also showed two things this change does not fix and does not hide: the dictionary maps the 59 modelled tables while the migrated schema carries 78, so 19 tables with no model are still absent from it, and two columns disagree between the model and the migrated column (`core.client_accounting_configurations.fiscal_year_start_month` is `INTEGER` in the model and `numeric` in the database; `core.contracts.contract_document_id` is `STRING` in the model and `uuid` in the database). Both are recorded here as observations, not corrected: the dictionary states the models, which is its documented source.

**One addition beyond the task's letter.** The generator's note for `finance.transaction_staging.transaction_status` said the column "stays NULL". Migration `0025` made it NOT NULL with a default of `staged` and a CHECK over six values, so the regenerated line would have read `Null: no` beside "stays NULL". The note now states what the column is. Two related stale statements were deliberately left alone: `docs/milestone-8-reporting-documents.md` section 3 and founder question 5 still say the column stays NULL, which is prose about a different column and outside R5's scope, and the generated header still carries the old regeneration instruction (`python3 /tmp/gen_dd.py`) although the script's own docstring names `scripts/generate_data_dictionary.py`. Both are candidates for a later change; R6 made it (section 13.11).

**What this does not claim.** No API, schema, migration, test or application behaviour changed. Delivery of a report to a client is still not built and no field claims it: `publication_status = released` means the report was issued inside the system, and that reading is now stated in `docs/milestone-8-reporting-documents.md` as well as in `docs/api-contracts.md`. `status.generated.json` was not regenerated and no Files project was rebuilt or republished.

### 13.11 R6 after implementation

R6 corrects the statements section 13.10 left standing: the two sentences saying a prepared transaction's `transaction_status` stays NULL, the same claim in the transaction-drafts row of `docs/api-contracts.md` (which contradicted that file's own later section), the same claim in the `create_transaction_draft` docstring, and the data dictionary's regeneration instruction. It is implemented in pull request #14, branch `docs/transaction-status-and-generation-instructions`, cut from `main` at the merge of PR #12 (`24ec75b`). The gate was checked before the branch existed: PR #9 is merged (merge commit `37410dc`, "Merge pull request #9"), `git merge-base --is-ancestor c374fa91 origin/main` exits 0, and `main` was at `24ec75b` when the branch was cut. This record itself landed in a
follow-up pull request, because #14 was merged at its corrections commit before the
record was pushed.

**Files modified.** Six: `docs/milestone-8-reporting-documents.md`, `docs/api-contracts.md`, `backend/app/modules/finance/router.py` (the docstring of `create_transaction_draft` only), `backend/scripts/generate_data_dictionary.py`, `docs/data-dictionary.md` (the script's output, not an edit), and this file. No model, migration, schema, test, API or CI change.

**What the code enforces, and where that is stated.** Migration `0025_transaction_status` makes the column NOT NULL with a server default of `staged` and a CHECK, `ck_transaction_staging_status`, over `staged`, `mapping_required`, `ready_for_promotion`, `promoted`, `rejected` and `cancelled`; `posted` is absent from it deliberately, because posting is a state of the journal entry. `backend/tests/test_founder_decisions.py` asserts that a created draft is `staged`, that the column is not nullable and defaults to `staged`, that the constraint allows exactly those six values, and that an update to `posted` is refused. The router sets `mapping_required` when a mapping is missing and `promotion.py` sets `promoted`.

| Check | Command | Result |
| --- | --- | --- |
| the stale statements are gone | `grep -rn "stays NULL" docs backend frontend README.md` and `grep -rn "not stated by any document" docs backend` | no hit about `transaction_status`: what remains is this record's history, two unrelated modules (the exceptions schemas and the catalogue note on `starting_price`), and the exceptions router's note about `severity` and `category` |
| the old instruction is gone | `grep -rn "gen_dd" . --exclude-dir=.git --exclude-dir=node_modules` | one hit, in section 13.10's record of R5's state, which is history |
| the dictionary is the script's output | `cd backend && python3 scripts/generate_data_dictionary.py`, run twice | the second run is byte-identical; the only change to `docs/data-dictionary.md` is the header line, now wrapped over two lines |
| the suite | `python -m pytest -q` in `backend/`, Python 3.10 locally, PostgreSQL 16 through `pgserver` | 512 passed, 1 skipped, 51.69s |
| the published figures | `python scripts/build_status.py --junit /tmp/junit-r6.xml --check` | `status figures match this run and this tree` |
| the File's copies | `python scripts/sync_file_sources.py --check` | `all 20 File copies match frontend/src` |

**CI.** None exists for this head, and none can while the repository's Actions stay disabled: `GET /repos/youssefsamir9449/ai-finance-operations-company/actions/permissions` returns `enabled: false`, which is the state left by the change that made the workflow `workflow_dispatch` only (PR #10) and the setting being turned off. A run dispatched on this head (48589823676) stayed queued because of that setting. The local run above is therefore the executed test evidence here, on Python 3.10 rather than CI's 3.12 and on the same PostgreSQL 16.

**What this does not claim.** No model, migration, schema, test, API or CI change. `transaction_status=None` in the create path is left as it is. The model-versus-database column type drift and the 19 tables that carry no model are untouched, so the dictionary is still a map of the modelled tables and not a complete index of the database.

---

## 14. Post-redesign reconciliation (added 2026-12-11)

This section was added by the post-redesign documentation remediation. It reconciles this document with the accepted architecture and with the tree at the remediation baseline without rewriting anything above it: sections 0 to 13 are the analysis as it stood at `100001f` and remain the historical record of that audit, exactly as written.

### 14.1 Baselines, stated separately

| Baseline | Commit | What it is |
| --- | --- | --- |
| This document's audit baseline | `100001f51b81b6078dccb416e4b7da957fb661a8` | The tree every claim in sections 1 to 13 was read from |
| The checklist's inspection baseline | `4f90663ac65f2c6245e07b3b6b159eb810a01fc7` | The tree the master implementation checklist's section 4 was read from (2026-12-10) |
| The remediation baseline | `fc61ad75ac98824427688626786fe0e98567589c` | `main` at the time this section was written; every statement in this section was read from that tree |

The three are not interchangeable, and a claim scoped to one of them is not wrong because the tree has moved on.

### 14.2 The decisions this document asked for

| FD here | Question | Status at the remediation baseline |
| --- | --- | --- |
| FD-1 | Which accounting system holds a client's books | `Decided`: ERPNext, self-hosted per customer, operated by this company (checklist FD-01; FAD-01, FAD-03) |
| FD-2 | Production secret store | `Open` (checklist FD-02) |
| FD-3 | Where a customer's Site lives | `Decided` in principle: self-hosted, company-operated (checklist FD-03); per-tier topology `Open` as FD-09 |
| FD-4 | Legal entity to external company mapping | `Open` (checklist FD-04) |
| FD-5 | When real client data may be accepted | `Open` (checklist FD-05) |
| FD-6 | Chart of accounts and mapping rules | `Open` per client; the mechanism exists — mapping rules v2, migration `0031` (checklist FD-06) |
| FD-7 | Portal as its own application | Direction decided (ADR-001); timing `Open` (checklist FD-07) |

The live register is the checklist's Decision Register (FD-01 to FD-30). This document's FD-1 to FD-7 correspond to FD-01 to FD-07 there; nothing in either register contradicts the other.

### 14.3 The findings register, re-read at `fc61ad75`

| Finding | Status at `fc61ad75` |
| --- | --- |
| F-01 to F-04 | Closed by R4; closure records in section 13.9. Still history, not live defects. |
| F-05 | Unchanged: a dated ADR observation, deliberately preserved. |
| F-06 | Closed by FIT-1 (section 13.7). |
| F-07 | Still open: no audit read surface exists; carried as checklist workstream 19. |
| F-08 | The resolved half stands (R1, section 13.6). The open half stands: `EXECUTORS` is still empty, no workflow step does business work; carried as workstream 9 and Gate C. |
| F-09 | Still open: the external accounting reference is still client-level, not entity-level; carried as FD-04 and workstream 7. |
| F-10 | Still open: `accounting_system` remains free text and unconsumed. |
| F-11 | Still open: no secret store exists; carried as FD-02 and workstream 4. |
| F-12 | As corrected by R3: structural coverage real; behavioural isolation of the knowledge tables still unproven. |
| F-13 | Still open: no rendering or delivery exists; carried as workstream 14. |

### 14.4 Statements superseded as current-state descriptions, kept as history

- Sections 1.1, 1.4 and FD-1's evidence state that no reference to ERPNext exists anywhere in the repository. That was verified at `100001f` and stays as written. At `fc61ad75` the phrase appears in eight files — the master implementation checklist, this document, the generated coverage artifacts under `docs/coverage/`, and one test that counts checklist rows (`backend/tests/test_checklist_counts.py`) — and still in **no code, no configuration, no migration and no adapter**. The substantive claim (nothing is implemented) stands; the grep claim is superseded as a description of the current tree.
- The roadmap milestones M10 to M15 are superseded as the execution plan: the master implementation checklist, with its 21 workstreams in three phases, is the execution layer above this document, as its own header records. This document remains the findings and evidence record.
- The suite figures quoted in sections 13.9 and 13.11 (507, then 512 passed) are superseded by the generated status board's last recorded result, 565 passed and 1 skipped, at a later commit. This section did not re-run the suite.

### 14.5 What changed in the tree between the audit baseline and the remediation baseline

- Alembic grew from 38 revisions (head `0037_rls_coverage`) to 39 (head `0038_agent_instance_tenant`): agent instances are now bound per `(agent_role_id, client_id, instance_name)` with a unique index, and the runner resolves an instance inside the task's tenant, with isolation tests. The instance-selection defect the checklist's section 4.4 recorded at `4f90663` is fixed in code; the checklist's workstream 3 remains the acceptance authority for that work and its tasks stay unchecked.
- The documentation corrections R4 to R6 landed, and the master implementation checklist and its generated coverage artifacts now exist as the execution authority above this document.
- `docs/data-dictionary.md` was regenerated at R5 to 59 tables and carries generated figures only.

### 14.6 Capabilities still unimplemented, verified at `fc61ad75`

No ERPNext adapter; no provisioning; no per-customer Site or database; no secret store; no posting path to any accounting system (the only `posted` transition writes a human-supplied reference); no chart of accounts for any client; no report rendering or delivery; no environment beyond local. Section 7's gap statements therefore still describe the tree. The authoritative status for each is the corresponding checklist workstream (4, 5, 6, 7, 9, 14, 21), and the accepted architecture itself is consolidated in `docs/architecture/master-architecture-blueprint.md`.

**What this section does not claim.** It re-derives nothing by running anything: every statement is a read of the tree at `fc61ad75` or a citation of another document. It does not reopen any decision, close any finding, or mark any checklist task complete.
