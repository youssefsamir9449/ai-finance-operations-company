# Database and Integrations Architecture Audit — Revised Baseline Report

Audited baseline: fc61ad75ac98824427688626786fe0e98567589c

**Repository:** `youssefsamir9449/ai-finance-operations-company`
**Report revision:** 4, with a consistency pass. Revision 2 replaced the A–H draft with this 12-section structure; revision 3 applied a reviewer's final correction list; revision 4 reclassifies the 62 logical references by opening their writers and records the executed client-deletion behaviour; the consistency pass reconciles the target subtotals to the 62 detail rows and corrects three statements that disagreed with them. Every figure below was re-derived from a live catalog at this commit, not carried over.
**Audit date:** 10 December 2026
**Mode:** report-only. The audit itself was read-only: no application source, model, migration, test or configuration file was changed, and no branch, merge or new pull request was created. Revision 4 edits **this report file only** and pushes it to the existing branch. The database used for every catalog and behaviour fact was a throwaway instance built from the repository's own migration chain in a temporary directory and deleted afterwards.

**What changed in this revision, and why.** Revision 2 replaced the A–H draft with the required 12-section structure, opened on the confirmed baseline, added the complete constraint and index inventory (section 12), and rebuilt the ER diagram from the catalog rather than from the models. Revision 3 corrected eight things a reviewer identified. Revision 4 does the work that was still asserted rather than tested: it classifies each of the 62 logical references from the code that writes it — 38 are written, 24 are not, and one of the four revision 3 called unused is written after all — splits the "18 client references" into three kinds, and records five executed client-deletion cases, which show that a client whose document has been versioned or extracted cannot be deleted at all. Section 1.6 is the original corrections register; 1.7 is revision 3's; 1.8 is this revision's. Nothing was changed silently, and no entry was added to make a total come out even.

---

## 1. Authoritative Baseline and Audit Method

### 1.1 The baseline

`fc61ad75ac98824427688626786fe0e98567589c` is the audited baseline, and it is settled. I verified it from the repository rather than taking it on trust: `git ls-remote` returns `refs/heads/main = fc61ad75…`, `HEAD` and `origin/main` both resolve to `fc61ad75…` in a fresh clone, the commit date is `2026-12-10 19:53:20 +0200`, and the subject is "Merge pull request #16 from youssefsamir9449/docs/checklist-coverage-reconciliation". Main has not moved since PR #16. Everything in this report describes that commit and nothing later.

Unmerged branches (`fix/agent-instance-isolation`, `feat/status-dashboard-synthetic-demo`, `ci/manual-workflows`, `test/knowledge-tenant-isolation-coverage`, `docs/*` and others) are **not** part of this baseline. Where a branch would fix something described here, that is said in the finding, not assumed into the state of main.

### 1.2 How the evidence was produced

Two independent kinds of evidence, kept apart throughout:

1. **Static reading** of the repository at that commit: application code, models, migrations, tests, configuration, Docker and CI files. Every claim about behaviour cites a file and line range.
2. **Execution of the repository's own machinery** in a throwaway environment: its pinned dependencies installed, the database built from an empty state by applying the full Alembic chain, the resulting **live PostgreSQL catalog** dumped (columns, primary keys, foreign keys with ON DELETE actions, unique constraints, unique and non-unique indexes with predicates, CHECK constraints with definitions, row-level security state and policies, triggers), the repository's own drift checker run against that database, and its test suite run.

The catalog dump is the source of every structural figure in sections 3, 4, 5, 8 and 12. It is a fresh build, so it describes what the migrations actually create at this commit, not what the models claim or what the documentation says.

**Verified catalog totals at `fc61ad75`** (application tables only, `public.alembic_version` excluded):

| Measure | Count |
|---|---|
| Tables created by the migration chain | 77 (78 objects including `public.alembic_version`) |
| Foreign key constraints | 120, across 101 distinct child→parent table pairs |
| Unique constraints | 29 |
| CHECK constraints | 74 |
| Indexes (all kinds) | 133 |
| Tables with `ENABLE`+`FORCE ROW LEVEL SECURITY` | 46, each with one `tenant_isolation` policy |
| Alembic revisions in the chain | 39, linear, head `0038_agent_instance_tenant` |

### 1.3 Environment facts, stated so nothing here overclaims

- **PostgreSQL version.** The chain and the suite were exercised on **PostgreSQL 16.2**, the version string the server returned. `docker-compose.yml:14-31` pins `postgres:16`. The code targets 19: `backend/app/core/pg_version.py` compares the server's major against `TARGET_MAJOR = 19` and **logs a warning instead of gating**, so the application runs happily on 16. **19 is declared and unverified**; no claim in this report depends on 19 behaviour.
- **CI is unavailable, not green.** `.github/workflows/ci.yml` defines five jobs (backend tests, frontend typecheck and build, migration chain from empty, secrets scan, image build) but its only trigger is `workflow_dispatch` (`.github/workflows/ci.yml:11-12`), and GitHub Actions is disabled repo-wide. Every acceptance criterion phrased as "CI passes" is reported as unavailable.
- **Python version.** My run used 3.10 because that is what the environment provides; CI pins 3.12. Suite results are indicative, not the CI-identical run.
- **Suite result at this commit:** `565 passed, 1 skipped` in 43.28s (re-run for revision 3; an earlier run took 44s). The skip is `tests/test_agent_runtime_live.py`, which needs `OPENAI_API_KEY`; `backend/tests/conftest.py:94-105` fails the session on any other skip, so the skip is accounted for by the harness rather than ignored.
- **Nothing here is a claim about a deployment, a production database or any environment beyond a local build from this commit.** Section 11 lists the limits in full.

### 1.4 Verification discipline for this revision

The reviewer's corrections were treated as **claims to verify, not edits to apply**. For each numeric claim I recomputed the figure from the catalog with an explicit counting rule, then either confirmed it or corrected it and stated why their figure was wrong. No table, constraint or column was added to make a stated total come out even; where a previous draft's total was wrong, the total changed.

### 1.5 Read-only compliance

No implementation work: no edits to application source, models, migrations, tests, configuration or infrastructure, and no fix for any finding in section 9 — including the two schema behaviour defects in 4.7, which are documented rather than repaired. The helper scripts that dumped the catalog, counted relationships and exercised the delete actions live outside the repository, in a temporary working directory, and were not added to it. The databases and all temporary artifacts are disposable and were not left behind in the repository.

The only file this audit has ever changed in the repository is this report, and the only write to the remote is the commit that carries it onto the existing branch `docs/db-integrations-baseline-audit-fc61ad75`. The audited baseline is untouched: `main` is still `fc61ad75`.

### 1.6 Corrections register

| # | Reviewer claim | Verdict | Counting rule / evidence |
|---|---|---|---|
| 1 | "12, not 11" tables in the clients, catalogue and engagements group | **Confirmed: 12** | Counted every table whose tenant or subject is a client or the commercial catalogue. The previous draft's heading said 11 while its own rows listed 12 — an arithmetic error in the heading, not a missing table. Full group table in 3.2. |
| 2 | "10, not 9" tables in the tasks and workflows group | **Confirmed: 10** | `ops.tasks`, `task_events`, `task_dependencies`, `task_handoffs`, `workflow_definitions`, `workflow_versions`, `workflow_runs`, `workflow_steps`, `outbox_events`, `consumed_events`. The previous heading said 9 and its rows listed 10. |
| 3 | "the 18" tables with a tenant column and no foreign key to `core.clients` | **Confirmed: 18** | Rule: a table counts if **none** of its tenant columns (`client_id`, `tenant_id`) carries a foreign key to `core.clients.id`. 45 tables carry a tenant column; 18 fail that test. Of the 18, four derive ownership through a composite foreign key to a parent (`docs.document_extractions`, `docs.document_versions`, `finance.journal_draft_lines`, `finance.reconciliation_items`) and 14 are direct-ownership gaps. Detail in 8.2. |
| 4 | Drift figures (56 hard, 51 soft, 67 modelled, 77 migrated) | **Confirmed at this commit** | Re-ran `backend/scripts/schema_drift.py` against the freshly migrated database: exit code 1, `verdict: DRIFT`, and those four numbers. Section 5.3. |
| 5 | ER diagram must separate real foreign keys from logical references | **Accepted and applied** | Re-derived from `pg_constraint` and `pg_attribute`, not from the models: real constraints are drawn solid and logical references dashed, with the code that writes them listed. The diagram draws the principal solid edges and all 62 dashed ones; Appendix A carries every one of the 120 constraints. Section 4. |
| 6 | Describe the drift checker for exactly what it compares | **Accepted and applied** | Two tools exist and differ: `backend/tests/test_schema_matches_models.py` (in the suite, model→database only) and `backend/scripts/schema_drift.py` (not in the suite, both directions, exit 1). Section 5.4. |
| 7 | "The app enforces role separation" | **Corrected** | The application does not enforce it. `backend/app/core/database.py:130` and `backend/migrations/env.py:28` both fall back to `database_url` when `database_admin_url` is absent, and no check anywhere compares the two DSNs. Separation exists because `docker-compose.yml:38-39` supplies two different DSNs. Section 2.3. |
| 8 | ERPNext versus Odoo as the ledger decision | **Not reopened** | Recorded as accepted target architecture in section 10, kept strictly separate from current implementation (section 6) and from gaps (section 9). |

### 1.7 Corrections applied in revision 3

Each row states the wrong claim, the correction, and the evidence that settles it. Section references point at the corrected text.

| # | Previous claim | Correction | Evidence |
|---|---|---|---|
| 1 | Section 2.1: "Two DSNs, both required, neither defaulted in code" | The settings fields default to empty strings; `get_engine()` requires `DATABASE_URL`; `get_admin_engine()` uses `DATABASE_ADMIN_URL` when supplied and otherwise **falls back** to `DATABASE_URL`; Alembic uses the same fallback. A separate administrator DSN is not mandatory in every configuration, and role separation is a property of the deployment's configuration, not an application invariant. | `backend/app/core/config.py:39-41`, `backend/app/core/database.py:113-140`, `backend/migrations/env.py:28`, `docker-compose.yml:38-39` |
| 2 | Section 4.3: all nine composite foreign keys listed as `CASCADE` | Three are not: `core.engagements → core.contracts` is `SET NULL`, `finance.account_code_mappings → core.client_entities` is `RESTRICT`, `ops.tasks → ops.workflow_runs` is `SET NULL`. The whole table was re-derived from `pg_constraint`, not just those three rows. | `pg_constraint.confdeltype` on a database built from the chain; `0003_tis001_conformance.py`, `0004_task_workflow_engine.py`, `0019_dbi001_finance_document_keys.py`, `0031_mapping_rules_v2.py` |
| 3 | Section 4.4: "62 logical references across 29 tables", against a diagram that drew 60 | 62 is correct as a count of (child column → target table) relationships across 29 child tables, and the diagram now draws all 62. The previous draft's category subtotals summed to 60 because two `client_id` references were missing from the prose and one drawn edge (`audit_events.actor_id`) belonged in the excluded polymorphic set. Subtotals in 4.4 now sum to 62. | Catalog scan plus a line-by-line comparison of the diagram against it; see 4.4 and 4.7 |
| 4 | Section 9.1: two unmapped attributes | Three: `accounting_framework`, `chart_of_accounts_reference` **and** `functional_currency`. The failure requires the handler to execute and return at least one row. | `backend/app/agent_runtime/gateway.py:171-189`; `backend/app/modules/engagements/models.py:104-116` |
| 5 | Section 6: Odoo as "(4) mocked", Redis as "(5) configured, not implemented" | Both are **partially implemented**: real code, incomplete transport or dependency, no observed live use. | `odoo.py`, `transport.py:1-9`, `registry.py:20`; `queue.py:42-68`, `consumer.py:139-149` |
| 6 | Section 7.5: the optional OpenAI call is the only possible outbound HTTP request | Also possible: OIDC JWKS retrieval when the OIDC verification path runs with the real key resolver. No live identity-provider connection was observed. | `backend/app/modules/identity/provider.py:114-140` |
| 7 | Appendix A: `fk_agent_roles_position` → `None.positions` | `public.positions`. The extractor rendered an unqualified target; resolved from `pg_constraint` and `pg_namespace` rather than from SQLAlchemy's string. It was the only such artifact. | Disposable-database query on `pg_constraint`/`pg_namespace`; see 5.7 |
| 8 | Implicit: "the delete actions behave as declared" | They do not in two cases. Deleting a contract with an engagement **fails**; deleting a document leaves its versions and extractions behind with `document_id` NULL. Both are recorded as findings in 4.7 and 9.12, not fixed. | Disposable-database behaviour checks, 4.7 |

### 1.8 Corrections applied in revision 4

This revision tested the two claims that were still asserted from reading the schema rather than executing or opening the code: what the 62 references are in practice, and what a client delete does.

| # | Previous claim | Correction | Evidence |
|---|---|---|---|
| 9 | Section 4.1: a dashed edge means "the application is the only thing maintaining it" | A dashed edge means only that no foreign key covers the column. 24 of the 62 are written by no code path at all, so for those nothing maintains the reference. The legend now says what the line asserts. | The writer of each of the 62 opened and read; 4.4 |
| 10 | Section 4.4: "the four that nothing writes" | 24 of the 62 are never written, in three groups (7 unmapped tables, 2 on a table with no writer, 15 columns no mapped writer assigns). One of the four previously named — `public.agent_permissions.approval_request_id` — **is** written, from an approval the service has already validated. | `agents/router.py:379-394`; the writer table in 4.4 |
| 11 | Section 4.4: "To `core.clients` (18)" as one category | Three kinds: 4 unchecked duplicates of a `tenant_id` that carries the FK (and 3 of those 4 never write `client_id` at all), 14 genuine unanchored references (8 written, 6 not), 0 enforced through a composite FK. The 18 here and the 18 tables in 8.2 are different sets, overlapping in 14. | Catalog plus writers; 4.4 and 8.2 |
| 12 | Section 8.5: "deleting a client orphans documents" | Deleting a client **fails** with SQLSTATE `23503` as soon as its document has a version or an extraction. It succeeds only when the document has no children, and then the document is orphaned with `client_id` NULL. | Five executed cases in a disposable database; 4.7 (C1–C5), 8.5 |
| 13 | Not previously stated | `core.contracts.contract_document_id` is `uuid` in the database and `String(300)` in the model and API schema. A text reference is rejected with SQLSTATE `22P02`; a UUID is accepted with no document behind it. Neither drift checker compares types. | Probe in a disposable database; `models.py:48`, `clients/schemas.py:128`, `0009:39`, `0015:21`; 4.4, 5.4, 9.12 |
| 14 | Section 4.4 subtotal: `core.clients` 18 relationships, 12 written, 6 never written | The detail rows give **9 written and 9 never written**. Of the four duplicate columns beside an enforced `tenant_id`, only `audit.audit_events.client_id` is written; `ops.approval_requests`, `ops.task_events` and `ops.workflow_steps` never assign `client_id`. Of the 14 unanchored, 8 are written and 6 are not. Every target row was then recalculated from the 62 detail rows, not from the old subtotal table. | The 62 writer rows in 4.4, recounted; `audit/service.py:36`, `approval_engine/service.py:74-101`, `tasks/router.py:116`, `workflow_engine/engine.py:169-175` |
| 15 | Section 4.4: `ops.tasks` subtotal 4 written / 3 never, and the prose calling `core.agent_session_metadata.task_id` never written | It is written: `modules/sessions/retention.py:96` assigns `task_id=session.task_id` when the row is built. The source is nullable, so the column can hold NULL, but an assignment is a write under this report's rule. Corrected to **7 relationships, 5 written, 2 never** — `finance.reconciliation_runs.task_id` and `ops.approval_requests.task_id` — and the rule ("written" means assigned, not guaranteed non-NULL) is now stated in 4.4. | `sessions/retention.py:96`; `finance/schemas.py:63-70`; `approval_engine/service.py:74-101` |
| 16 | Section 4.4: "10 taken straight from a request body with no existence check", and "two of the 62 are checked against the target" | Sixteen of the 38 take their value from a request body on at least one path, and **three** are checked against the target: `finance.transaction_staging.document_id`, `ops.tasks.engagement_id` and `public.agent_permissions.approval_request_id`. The thirteen unchecked body-supplied ones are named in 4.4. `ops.tasks.engagement_id` was missing from the checked set: the handler rejects a missing engagement, another client's engagement, and one with no service scope. | `tasks/router.py:80-92`, `finance/router.py:307-308`, `agents/router.py:379-386`, `workflows/router.py:218-219` |
| 17 | Sections 4.7 and 8.5: "five clients, each with its own document" | Five **independent client fixtures**; C1 has no document, C2–C5 each have one. Every observed SQLSTATE, constraint name and rollback result is unchanged. | 4.7 (C1–C5), 8.5 |

---

## 2. Database Configuration and Infrastructure

### 2.1 Technology and connection configuration

PostgreSQL, one database, one cluster. No document store, no search engine, no cache used as a system of record. `backend/requirements.txt` pins `SQLAlchemy==2.0.58`, `alembic==1.20.1`, `psycopg2-binary==2.9.13`.

- **Two DSN settings, one of them optional:** `database_url` (runtime role) and `database_admin_url` (owner role) at `backend/app/core/config.py:39-41`. Both fields default to the empty string, despite the comment above them saying "No defaults"; the enforcement lives in the engine factories, not in the settings object. `get_engine()` refuses to build without `DATABASE_URL` (`backend/app/core/database.py:113-121`). `get_admin_engine()` uses `database_admin_url` **when it is set and otherwise falls back to `database_url`** (`database.py:124-134`), and Alembic uses the same fallback (`backend/migrations/env.py:28`). So a single-DSN configuration is valid and starts; it simply means the owner and runtime roles are the same role. A separate administrator DSN is not mandatory, and role separation is a property of the deployment's configuration rather than something the application requires (2.3).
- **Two engines**, `backend/app/core/database.py:113-140`. Both pin the same `search_path` through `connect_args` at lines 122 and 136: `public,core,identity,security,ops,docs,knowledge,finance,integrations,audit,monitoring,app`. This is load-bearing: it is what lets the 14 tables that were never moved out of `public` resolve at all (section 5.2), and what makes any connection string that omits it resolve different tables.
- **One transaction per request**, commit on success, rollback on error: `get_db()` at `backend/app/core/database.py:145-158`.
- **Initialization order** in `docker-compose.yml:45-48`: `alembic upgrade head`, then `python -m app.shared.seed.bootstrap`, then uvicorn. The seed is idempotent by construction and covers the corporate registry only — permissions, roles, organization, departments, agent roles, department heads, positions, reporting lines, approval policies, the founder account, agent versions, service packages, catalogue, budgets (`backend/app/shared/seed/bootstrap.py:379-418`). No client rows are seeded.

### 2.2 ORM and migration tooling

SQLAlchemy 2.0 declarative with a single `Base` (`backend/app/core/database.py:37-40`), typed `mapped_column` throughout. Alembic with `target_metadata = Base.metadata` (`backend/migrations/env.py:31`). Shared column patterns are mixins: `UUIDPrimaryKeyMixin` (UUIDv7, database-generated, lines 43-49), `TimestampMixin` (57-67), `OptionalTenantMixin` (70-83), `TenantScopedMixin` (86-95).

### 2.3 Role separation: deployment configuration, not application enforcement

This is the correction to the previous draft, which described separation as real without qualifying where it comes from.

**What is true:** migrations and seeding connect as the owner, because `backend/migrations/env.py:1-40` sets `sqlalchemy.url` from `database_admin_url or database_url` (line 28). The API is intended to serve as `acos_app`, which is created `NOSUPERUSER NOBYPASSRLS NOCREATEDB NOCREATEROLE` (`backend/tests/conftest.py:33-52`, and the same SQL in the CI migration job at `.github/workflows/ci.yml:95-104`), and `backend/migrations/versions/0002_row_level_security_and_grants.py:75-88` grants that role DML only — no DDL, no ownership. When that arrangement is in place, RLS cannot be bypassed by the serving role.

**What is not true:** that the application enforces the arrangement. The runtime engine is built from `database_url` alone (`backend/app/core/database.py:113-140`), and `backend/app/core/database.py:130` and `backend/migrations/env.py:28` both fall back to `database_url` when `database_admin_url` is absent. There is **no comparison of the two DSNs anywhere in `backend/app`** — no startup assertion, no check that the runtime role differs from the owner, no rejection of a superuser runtime connection. `assert_runtime_safe` (`backend/app/core/config.py:147-176`) guards the identity provider and other production settings, not the database roles.

**What follows:** separation holds in this deployment because `docker-compose.yml:38-39` passes two distinct DSNs (`DATABASE_URL` for `acos_app`, `DATABASE_ADMIN_URL` for `acos_owner`). It is a property of the deployment configuration, and a single-DSN deployment — the fallback path — silently collapses both roles into one connection while everything still starts, migrates and passes tests. Whether the serving role can bypass RLS is a fact about the connection string, not about the code.

### 2.4 Test database setup and isolation

`backend/tests/conftest.py:20-30` starts a private PostgreSQL in a temporary directory per session; lines 33-52 create both roles and a fresh `acos_test` database; lines 82-92 run the full chain and seed; lines 54-68 point the application at the **runtime** role, so RLS is exercised rather than bypassed. `backend/scripts/schema_drift.py:34-70` repeats the same setup for the drift check. This is the reason the isolation tests are meaningful: they run as the constrained role, not as the owner.

### 2.5 Tenancy model, as built

One shared database, one shared set of schemas, row-level security per tenant, with `core.clients.id` as the tenant identifier.

- 77 tables; **46 have `ENABLE` and `FORCE ROW LEVEL SECURITY`, each with exactly one policy named `tenant_isolation`** (46 policies in total, all named the same). Every table that carries a `client_id` column is among the 46 — I walked the live catalog to check that, and the repository's own `backend/tests/test_rls_coverage.py:40-47` asserts the same from the live schema and passes.
- The predicate is `corporate_scope = 'on' OR tenant_id = current_setting('app.tenant_id')`, introduced in `0002_row_level_security_and_grants.py:47-55` and extended in `0004_task_workflow_engine.py:47-50`, `0020_runtime_grants.py`, `0031_mapping_rules_v2.py:173` and `0037_rls_coverage.py:30-51`. Where the tenant column is named `client_id`, the policy reads `client_id`; both forms appear in the catalog.
- The scope is set per request from the **persisted user record**, never from a header or body: `backend/app/core/deps.py:19-34` calls `apply_scope(db, principal.tenant_id, principal.corporate_scope)` (setter at `backend/app/core/database.py:181-192`).
- There is **no database-per-tenant and no schema-per-tenant**: no per-tenant connection, no per-tenant role, no tenant-routed engine. Documents written by architecture documents that describe per-customer instances describe the ERPNext target (section 10), not this code.

### 2.6 Queue and object storage configuration

- **Queue.** `backend/app/workflow_engine/queue.py:42-68` defines `RedisQueue`, which imports `redis` lazily. `redis` appears in neither `backend/requirements.txt` nor `backend/requirements-dev.txt`, so the import fails, the exception is swallowed into a warning, and `get_queue()` falls back to `InlineQueue`, which delivers synchronously in-process. `backend/app/workflow_engine/worker.py:1-30` states that Redis/Celery are the documented production transport and are not installed. Beyond the missing dependency, `RedisQueue` implements only `publish` (an `rpush`); `consumer.register()` calls `subscribe` through `getattr`, which `RedisQueue` does not have — so even with `redis` installed, a configured `REDIS_URL` would produce a queue that publishes and never consumes. Detail in 7.4 and 9.8.
- **Object storage.** Document bytes are not in the database. They are files under `document_storage_path` (default `var/documents`), keyed `local://<client>/<document>/content`, with an HMAC-signed, TTL-limited access link (`backend/app/modules/documents/uploads.py:60-110`, `backend/app/core/config.py:45-49`). The storage key is a literal `local://` prefix. Backblaze B2 is named in a config comment as "a configuration change"; no client, SDK or credential exists (section 6, item 9).

---

## 3. Complete Table Inventory

### 3.1 Counting rules

- **77 application tables.** Rule: every table that exists in the database after `alembic upgrade head` at this commit, excluding `public.alembic_version` (Alembic's own bookkeeping, which is the 78th object).
- **67 ORM-modelled, 10 with no ORM model.** Rule: modelled means a class in `backend/app/modules/**/models.py` (or `backend/app/core/database.py`) is mapped to that table in `Base.metadata`. The 10 are listed in 3.10 and every one of them appears in Appendix A.
- **Usage** is classified from source, not from intent: **verified use** means at least one read or write in `backend/app`; **test-only** means referenced only from `backend/tests` or a docstring; **unused** means no reference outside the migration that creates it.
- Every table appears in Appendix A with its full constraint, index, RLS and trigger inventory. **No table is omitted from this inventory or from Appendix A, and none is collapsed into another.**

The 77 tables partition into eight groups that sum to 77:

| Group | Count | Section |
|---|---|---|
| Identity and access | 7 | 3.2 |
| Organisation, workforce and agents | 10 | 3.3 |
| Clients, commercial catalogue and engagements | **12** | 3.4 |
| Documents | 3 | 3.5 |
| Finance | 9 | 3.6 |
| Tasks and workflows | **10** | 3.7 |
| Approvals, audit, security, support, sessions, monitoring | 16 | 3.8 |
| Integrations, knowledge, exceptions, idempotency | 10 | 3.9 |
| **Total** | **77** | |

The two bolded counts are the reviewer's corrections, and both are confirmed. Each was an arithmetic error in the previous draft's group heading whose own rows already listed the correct number of tables; the overall total was 77 in both drafts, and the per-group breakdown now reconciles to it: `7+10+12+3+9+10+16+10 = 77`.

### 3.2 Identity and access (7)

| Table | Purpose | Defined in | PK | FK / UQ | Tenant column | Usage |
|---|---|---|---|---|---|---|
| `identity.users` | Staff and portal identities | `f31d3656004d` | id | 1 FK→`core.clients` (tenant_id, SET NULL); UQ email, external_subject | tenant_id | verified use |
| `identity.client_memberships` | Portal identity bound to one client | `0003_tis001_conformance` (as `client_users`, renamed in `0003b`) | id | 2 FK; UQ (client_id, user_id) | client_id, tenant_id, user_id | verified use |
| `public.roles` | Named roles | `f31d3656004d` | id | UQ code | none | verified use |
| `public.user_roles` | User↔role | `f31d3656004d` | composite | 2 FK; composite UQ | none | verified use |
| `public.role_permissions` | Role↔permission | `f31d3656004d` | composite | 2 FK; composite UQ | none | verified use |
| `public.user_sessions` | Authenticated sessions | `0003_tis001_conformance` | id | 2 FK; UQ token_id; forced RLS | client_id, tenant_id | verified use |
| `security.permission_catalog` | Permission vocabulary | `f31d3656004d` | id | UQ permission_code | none | verified use |

### 3.3 Organisation, workforce and agents (10)

| Table | Purpose | Defined in | FK / UQ | Tenant column | Usage |
|---|---|---|---|---|---|
| `core.organizations` | The agency itself | `f31d3656004d` | UQ name | none (corporate) | verified use |
| `core.departments` | Departments; two paths to `agent_roles` (`head_agent_code` FK enforced, `head_agent_role_id` unenforced) created `use_alter` | `f31d3656004d`, `0006` | 3 FK; UQ department_code | none (corporate) | verified use |
| `public.positions` | Logical positions | `f31d3656004d` | 1 FK; UQ code | none | verified use |
| `public.reporting_relationships` | Versioned manager/subordinate lines | `f31d3656004d` | 2 FK | none | verified use |
| `core.agent_roles` | The 81-role workforce registry, 31 columns of job spec | `f31d3656004d` | 3 FK; UQ agent_code | none (corporate) | verified use |
| `core.agent_versions` | Versioned, approvable agent spec | `f31d3656004d` | 1 FK; UQ (agent_role_id, version_number) | none | verified use |
| `core.agent_instances` | Operational instance, optionally one client | `f31d3656004d`, `0038` | 3 FK; unique index (role, client, name) NULLS NOT DISTINCT | client_id | verified use |
| `public.agent_permissions` | What a role may do, where, with what approval | `f31d3656004d` | 3 FK (`agent_role_id`, `client_scope`, `granted_by_user_id`) | client_scope (FK to clients) | verified use |
| `public.agent_prompts` | Prompt history | `f31d3656004d` | 1 FK | none | **mapped, never read or written** |
| `public.agent_tool_profiles` | Named tool profiles | `f31d3656004d` | 1 FK | none | **mapped, never read or written** |

### 3.4 Clients, commercial catalogue and engagements (12)

| Table | Purpose | Defined in | FK / UQ | Tenant column | Usage |
|---|---|---|---|---|---|
| `core.clients` | **The tenant registry** | `f31d3656004d` | 1 FK→`organizations`; UQ client_code | self | verified use |
| `core.client_entities` | Legal entities of a client | `f31d3656004d` | 2 FK; UQ (client_id, id) | client_id, tenant_id | verified use |
| `public.client_contacts` | Client-side people | `f31d3656004d` | 2 FK | client_id, tenant_id | verified use |
| `core.contracts` | Signed contracts | `f31d3656004d` | 2 FK; UQ (client_id, id) | client_id, tenant_id | verified use |
| `core.engagements` | Engagement per client; composite FK keeps the contract in the same client | `f31d3656004d`, `0016` | 4 FK; 2 UQ | client_id, tenant_id, entity_id | verified use |
| `core.service_scopes` | Scope, limits and SLA per engagement | `f31d3656004d` | 3 FK, including a composite FK to the engagement | client_id, tenant_id | verified use |
| `core.client_accounting_configurations` | Per-client accounting setup | `f31d3656004d` | 2 FK | client_id, tenant_id, entity_id | verified use (site of finding 9.1) |
| `public.client_readiness_checks` | Contract, onboarding, security and service readiness | `f31d3656004d` | 2 FK | client_id, tenant_id | verified use |
| `core.service_packages` | Commercial package | `f31d3656004d` | UQ package_code | none (corporate) | verified use (seed-written) |
| `core.service_catalog` | Service definitions | `0021_pack_catalogue` | UQ on code | none | verified use (read; no writer beyond seed) |
| `core.package_services` | Package↔service | `0021_pack_catalogue` | 2 FK; UQ (package_id, service_id) | none | verified use (read; no writer beyond seed) |
| `core.package_prices` | Price ranges per package | `0021_pack_catalogue` | 1 FK | none | verified use (read; no writer beyond seed) |

This is the commercial spine: client → contract → engagement → service scope, with composite keys making a cross-client scope impossible at the database (4.3).

### 3.5 Documents (3)

| Table | Purpose | Defined in | FK / UQ | Tenant column | Usage |
|---|---|---|---|---|---|
| `docs.documents` | The record of a file | `0008_dbi001_missing_tables` | 1 FK→`core.clients` (SET NULL); UQ (client_id, id) | client_id, tenant_id, entity_id | verified use |
| `docs.document_versions` | Immutable versions | `0008`, `0019` | composite FK (client_id, document_id)→`documents` CASCADE **plus** a single-column FK (document_id)→`documents` SET NULL, which is what actually fires (4.7) | client_id (via composite FK) | verified use |
| `docs.document_extractions` | What a reading of the document produced | `0008`, `0019` | composite FK (client_id, document_id)→`documents` CASCADE **plus** a single-column FK (document_id)→`documents` SET NULL, which is what actually fires (4.7) | client_id (via composite FK) | verified use |

Content bytes are outside the database (2.6). `documents.entity_id` is a logical reference with no foreign key (4.4).

### 3.6 Finance (9)

| Table | Purpose | Defined in | FK / UQ | Tenant column | Usage |
|---|---|---|---|---|---|
| `finance.transaction_staging` | Prepared transactions, 25 columns, state machine `staged→mapping_required→ready_for_promotion→promoted/rejected/cancelled` | `0008`, `0025` | 2 FK only (`document_extraction_id`, `journal_draft_id`); no FK on `client_id`, `entity_id`, `engagement_id`, `task_id`, `document_id` | client_id | verified use |
| `finance.journal_drafts` | Balanced journal draft; **preparation record, never posted by the application** | `0008` | **0 FK**; UQ (client_id, id) | client_id | verified use |
| `finance.journal_draft_lines` | Debit/credit lines | `0008`, `0019` | composite FK (client_id, journal_draft_id) CASCADE; `source_reference` UUID unenforced | client_id (via composite FK) | verified use |
| `finance.reconciliation_runs` | Reconciliation run | `0008`, `0019` | **0 FK**; UQ (client_id, id) | client_id | verified use |
| `finance.reconciliation_items` | Matched and unmatched items | `0008`, `0019` | composite FK (client_id, reconciliation_run_id) CASCADE; `evidence_reference` UUID unenforced | client_id (via composite FK) | verified use |
| `finance.closing_periods` | Period close state | `0008` | **0 FK** | client_id | **mapped, never read or written** |
| `finance.reporting_runs` | Report generation records | `0008` | **0 FK** | client_id | verified use |
| `finance.client_accounts` | A client's chart of accounts | `0031_mapping_rules_v2` | 3 FK, including composite FK (client_id, entity_id)→`client_entities`; UQ (client, entity, code) | client_id, entity_id | verified use |
| `finance.account_code_mappings` | Approved mapping rules with lifecycle | `0024`, rebuilt in `0031` | 5 FK; UQ on the approved key; trigger `account_code_mapping_guard` | client_id, entity_id | verified use |

Five of the nine finance tables have no foreign key at all, or none on their tenant column. Finance is where the logical-reference pattern is densest (4.4, 8.2).

### 3.7 Tasks and workflows (10)

| Table | Purpose | Defined in | FK / UQ | Tenant column | Usage |
|---|---|---|---|---|---|
| `ops.tasks` | Unit of work; 25 columns, optimistic `record_version` | `0004`, `0030` | 6 FK, including a composite FK to `workflow_runs`; UQ (client_id, id); `engagement_id` unenforced | client_id, tenant_id | verified use |
| `ops.task_events` | Append-style transition log | `0004` | 2 FK | client_id | verified use |
| `ops.task_dependencies` | Blocked-by edges | `0004` | 2 FK to `tasks`; UQ pair; self-dependency CHECK | client_id (no FK) | verified use |
| `ops.task_handoffs` | Handover between agents | `0004` | 3 FK | client_id | **mapped, never read or written** |
| `ops.workflow_definitions` | Workflow template | `0004` | 1 FK; UQ workflow_code | none | verified use |
| `ops.workflow_versions` | Versioned workflow | `0004` | 2 FK; UQ version | none | verified use |
| `ops.workflow_runs` | A run, with a lease (`locked_by`, `lease_expires_at`) | `0004`, `0035` | 2 FK; UQ (client_id, id); `engagement_id` unenforced | client_id, tenant_id | verified use |
| `ops.workflow_steps` | Steps of a run | `0004` | 4 FK; UQ (run, step_code); `assigned_agent_instance_id` unenforced | client_id | verified use |
| `ops.outbox_events` | Transactional outbox | `0004` | 0 FK; polymorphic `aggregate_id` | none | verified use |
| `ops.consumed_events` | Consumer ledger, idempotent by primary key | `0004` | 1 FK to the outbox; polymorphic `aggregate_id` | none | verified use |

### 3.8 Approvals, audit, security, support, sessions and monitoring (16)

| Table | Purpose | Defined in | FK / UQ | Tenant column | Usage |
|---|---|---|---|---|---|
| `security.approval_policies` | Which activity needs which approval; 18 columns | `0005`, `0007` | UQ activity | none | verified use |
| `ops.approval_requests` | 29 columns; `payload_hash` binds an approval to one exact action | `0004` | 4 FK; 4 CHECK; `client_id` and `task_id` unenforced | tenant_id (FK), client_id (no FK) | verified use |
| `ops.approval_decisions` | Decisions on a request | `0004` | 2 FK; `approver_user_id` unenforced | client_id | verified use |
| `audit.audit_events` | Audit trail, append-only by trigger `audit_events_append_only` | `0013_dbi001_audit_events` | 1 FK on `tenant_id`; `client_id`, `actor_id` unenforced; `entity_id` polymorphic text | tenant_id (FK), client_id (no FK) | verified use |
| `public.access_logs` | Access trail | `0013` | 2 FK | client_id, tenant_id | **mapped, never read or written** |
| `security.system_controls` | Five kill switches | `0022` | 2 FK | none | verified use |
| `security.agent_tool_grants` | Per-agent tool grants | `0022` | 1 FK | none | **no ORM model** |
| `core.support_requests` | Support tickets | `0026` | 1 FK | client_id, tenant_id | verified use |
| `core.agent_sessions` | A conversation with an agent instance | `0028` | 4 FK; `task_id`, `workflow_run_id` unenforced | client_id | verified use |
| `core.agent_session_turns` | Turns within a session | `0028` | 1 FK | none (via session) | verified use |
| `core.agent_session_metadata` | Session survival metadata | `0032`, `0033` | 1 FK; five unenforced UUID references | client_id (no FK) | verified use |
| `ops.agent_runs` | One agent execution | `0011` | 6 FK | client_id | verified use |
| `monitoring.usage_records` | Usage metering | `0008`, `0027` | 0 FK | client_id (no FK) | verified use |
| `monitoring.cost_records` | Cost per run | `0008`, `0027` | 0 FK | client_id (no FK) | verified use |
| `monitoring.budgets` | Budget caps | `0023` | 0 FK | none (corporate) | verified use |
| `monitoring.system_health_events` | Health events | `0008` | 0 FK | none | **no ORM model**, referenced only by tests |

### 3.9 Integrations, knowledge, exceptions and idempotency (10)

| Table | Purpose | Defined in | FK / UQ | Tenant column | Usage |
|---|---|---|---|---|---|
| `integrations.integration_connections` | A provider connection with a credential reference | `0008` | 0 FK; forced RLS | client_id (no FK) | **no ORM model**, referenced nowhere |
| `integrations.external_object_mappings` | Local↔external id map | `0008` | 0 FK; forced RLS | client_id (no FK) | **no ORM model**, referenced nowhere |
| `knowledge.knowledge_documents` | Knowledge base documents | `0029` | 1 FK; forced RLS | client_id (no FK) | **no ORM model**, referenced nowhere |
| `knowledge.knowledge_versions` | Versioned knowledge | `0029` | 2 FK | client_id (no FK) | **no ORM model**, referenced only by tests |
| `ops.exceptions` | Operational exceptions | `0008` | **0 FK**; `client_id`, `task_id`, `assigned_agent_role_id` all unenforced | client_id | verified use |
| `ops.exception_events` | Events on an exception | `0008` | 1 FK | none | **no ORM model**, referenced only by tests |
| `ops.idempotency_records` | Idempotency ledger | `0008` | 0 FK | none | **no ORM model**, referenced nowhere |
| `public.idempotency_keys` | Idempotency keys | `0004` | 0 FK | none | verified use |
| `audit.tool_execution_logs` | Per-tool-call log | `0008` | 0 FK; forced RLS | client_id (no FK) | **no ORM model**, referenced nowhere |
| `core.agent_evaluations` | Agent evaluation results | `0008` | 2 FK | none | **no ORM model**, referenced nowhere |

### 3.10 The 10 tables with no ORM model, and the 5 mapped-but-unused tables

**No ORM model (10):** `audit.tool_execution_logs`, `core.agent_evaluations`, `integrations.external_object_mappings`, `integrations.integration_connections`, `knowledge.knowledge_documents`, `knowledge.knowledge_versions`, `monitoring.system_health_events`, `ops.exception_events`, `ops.idempotency_records`, `security.agent_tool_grants`. Three of them (`monitoring.system_health_events`, `ops.exception_events`, `knowledge.knowledge_versions`) are touched only by tests or docstrings; the other seven are referenced nowhere outside the migration that creates them.

**Mapped but never read or written (5):** `finance.closing_periods`, `ops.task_handoffs`, `public.access_logs`, `public.agent_prompts`, `public.agent_tool_profiles`.

`finance.closing_periods` is the one that matters commercially: period close has a table and no code path, so any claim that period close is "supported at the database level" is describing a table, not a capability. `public.access_logs` is the one that matters for control: it exists with forced RLS and nothing writes it, so there is no access trail in the database (9.6).

---

## 4. Relationship and ER Architecture

### 4.1 Legend, and where each edge comes from

Every edge in the diagram below was re-derived from the **catalog** (`pg_constraint`, `pg_attribute`, `pg_index`) of the freshly migrated database, not from the SQLAlchemy models. That distinction matters here: 46 database columns are missing from the models (section 5.3), so a diagram drawn from the models would show relationships the database does not enforce and hide ones it does.

| Line | Meaning | Count |
|---|---|---|
| **Solid** `\|\|--o{` | A real foreign key constraint exists in the database, with the stated ON DELETE action. | 120 constraints over 101 distinct child→parent table pairs |
| **Dashed** `\|\|..o{` | A column holds another table's identifier, and **no foreign key exists**. Nothing in the database requires the value to name a row. | 62 logical references across 29 child tables (4.4) |

A dashed line does not assert that the application maintains the reference. It asserts only that no constraint covers it. Of the 62, 38 are written by code and 24 are not written by anything at this commit (4.4); the diagram draws all 62 because the column is declared either way.

Two further kinds of reference are not drawn at all, because they are polymorphic rather than relational: text `entity_id` / `target_id` / `actor_id` columns and free-form UUID pointers (4.5).

The diagram draws **all 62** dashed relationships and the principal solid ones; it is not a complete graph of the 120 foreign keys, because the corporate-registry edges would swamp the tenant spine. Appendix A lists every constraint per table, and 4.3 and 4.4 give the complete solid and dashed inventories. Where a pair has both a solid and a dashed edge — `clients`→`audit_events` on `tenant_id` and `client_id`, for instance — both are drawn, because they are two different facts.

### 4.2 ER diagram

```mermaid
erDiagram
    ORGANIZATIONS ||--o{ DEPARTMENTS : has
    ORGANIZATIONS ||--o{ CLIENTS : serves
    DEPARTMENTS ||--o{ POSITIONS : contains
    DEPARTMENTS ||--o{ DEPARTMENTS : "parent of"
    AGENT_ROLES ||--o{ DEPARTMENTS : "head of (head_agent_code)"
    DEPARTMENTS ||--o{ AGENT_ROLES : "staffed by"
    AGENT_ROLES ||--o{ AGENT_VERSIONS : versioned
    AGENT_ROLES ||--o{ AGENT_INSTANCES : instantiated
    AGENT_ROLES ||--o{ AGENT_PERMISSIONS : granted
    AGENT_ROLES ||--o{ REPORTING_RELATIONSHIPS : "subordinate of"
    AGENT_VERSIONS ||--o{ AGENT_INSTANCES : "runs as"
    CLIENTS ||--o{ AGENT_INSTANCES : "scoped to"
    CLIENTS ||--o{ CLIENT_ENTITIES : owns
    CLIENTS ||--o{ CLIENT_CONTACTS : owns
    CLIENTS ||--o{ CONTRACTS : signs
    CLIENTS ||--o{ ENGAGEMENTS : buys
    CONTRACTS ||--o{ ENGAGEMENTS : "governs (composite FK)"
    ENGAGEMENTS ||--o{ SERVICE_SCOPES : "delivers (composite FK)"
    CLIENTS ||--o{ CLIENT_ACCOUNTING_CONFIGURATIONS : configures
    CLIENTS ||--o{ CLIENT_READINESS_CHECKS : checks
    SERVICE_PACKAGES ||--o{ ENGAGEMENTS : "sold as"
    SERVICE_PACKAGES ||--o{ PACKAGE_SERVICES : includes
    SERVICE_CATALOG ||--o{ PACKAGE_SERVICES : "listed in"
    SERVICE_PACKAGES ||--o{ PACKAGE_PRICES : priced
    CLIENTS ||--o{ DOCUMENTS : owns
    DOCUMENTS ||--o{ DOCUMENT_VERSIONS : "versioned (composite FK)"
    DOCUMENTS ||--o{ DOCUMENT_EXTRACTIONS : "read as (composite FK)"
    DOCUMENT_EXTRACTIONS ||--o{ TRANSACTION_STAGING : produces
    JOURNAL_DRAFTS ||--o{ TRANSACTION_STAGING : "promoted from"
    JOURNAL_DRAFTS ||--o{ JOURNAL_DRAFT_LINES : "balanced by (composite FK)"
    RECONCILIATION_RUNS ||--o{ RECONCILIATION_ITEMS : "explained by (composite FK)"
    CLIENT_ENTITIES ||--o{ CLIENT_ACCOUNTS : "chart of (composite FK)"
    CLIENT_ENTITIES ||--o{ ACCOUNT_CODE_MAPPINGS : "validates (composite FK)"
    CLIENTS ||--o{ CLIENT_ACCOUNTS : owns
    CLIENTS ||--o{ ACCOUNT_CODE_MAPPINGS : owns
    USERS ||--o{ ACCOUNT_CODE_MAPPINGS : "approves"
    CLIENTS ||--o{ TASKS : owns
    WORKFLOW_RUNS ||--o{ TASKS : "spawns (composite FK)"
    TASKS ||--o{ TASK_EVENTS : logs
    TASKS ||--o{ TASK_DEPENDENCIES : "blocked by"
    TASKS ||--o{ TASK_HANDOFFS : hands over
    TASKS ||--o{ WORKFLOW_STEPS : "carried by"
    TASKS ||--o{ AGENT_RUNS : "executed as"
    WORKFLOW_DEFINITIONS ||--o{ WORKFLOW_VERSIONS : versioned
    WORKFLOW_VERSIONS ||--o{ WORKFLOW_RUNS : executes
    WORKFLOW_RUNS ||--o{ WORKFLOW_STEPS : "stepped through"
    AGENT_INSTANCES ||--o{ AGENT_RUNS : runs
    AGENT_INSTANCES ||--o{ AGENT_SESSIONS : converses
    AGENT_SESSIONS ||--o{ AGENT_SESSION_TURNS : "made of"
    AGENT_SESSIONS ||--o| AGENT_SESSION_METADATA : "survives as"
    APPROVAL_POLICIES ||--o{ APPROVAL_REQUESTS : "classified by"
    APPROVAL_REQUESTS ||--o{ APPROVAL_DECISIONS : decided
    USERS ||--o{ APPROVAL_REQUESTS : requests
    OUTBOX_EVENTS ||--o| CONSUMED_EVENTS : "delivered once"
    USERS ||--o{ USER_SESSIONS : "authenticated by"
    USERS ||--o{ USER_ROLES : holds
    ROLES ||--o{ USER_ROLES : granted
    ROLES ||--o{ ROLE_PERMISSIONS : holds
    PERMISSION_CATALOG ||--o{ ROLE_PERMISSIONS : granted
    USERS ||--o{ CLIENT_MEMBERSHIPS : "portal identity"
    CLIENTS ||--o{ CLIENT_MEMBERSHIPS : "portal of"
    CLIENTS ||--o{ SUPPORT_REQUESTS : raises
    CLIENTS ||--o{ AUDIT_EVENTS : "recorded against (tenant_id)"
    CLIENTS ||--o{ ACCESS_LOGS : "access by"
    KNOWLEDGE_DOCUMENTS ||--o{ KNOWLEDGE_VERSIONS : versioned
    CLIENTS ||--o{ KNOWLEDGE_VERSIONS : owns
    CLIENTS ||..o{ TRANSACTION_STAGING : "client_id (no FK)"
    CLIENTS ||..o{ JOURNAL_DRAFTS : "client_id (no FK)"
    CLIENTS ||..o{ RECONCILIATION_RUNS : "client_id (no FK)"
    CLIENTS ||..o{ REPORTING_RUNS : "client_id (no FK)"
    CLIENTS ||..o{ CLOSING_PERIODS : "client_id (no FK)"
    CLIENTS ||..o{ EXCEPTIONS : "client_id (no FK)"
    CLIENTS ||..o{ USAGE_RECORDS : "client_id (no FK)"
    CLIENTS ||..o{ COST_RECORDS : "client_id (no FK)"
    CLIENTS ||..o{ INTEGRATION_CONNECTIONS : "client_id (no FK)"
    CLIENTS ||..o{ EXTERNAL_OBJECT_MAPPINGS : "client_id (no FK)"
    CLIENTS ||..o{ KNOWLEDGE_DOCUMENTS : "client_id (no FK)"
    CLIENTS ||..o{ TOOL_EXECUTION_LOGS : "client_id (no FK)"
    CLIENTS ||..o{ AGENT_SESSION_METADATA : "client_id (no FK)"
    CLIENTS ||..o{ TASK_DEPENDENCIES : "client_id (no FK)"
    CLIENTS ||..o{ APPROVAL_REQUESTS : "client_id (unchecked copy)"
    CLIENTS ||..o{ AUDIT_EVENTS : "client_id (no FK)"
    CLIENTS ||..o{ TASK_EVENTS : "client_id (no FK)"
    CLIENTS ||..o{ WORKFLOW_STEPS : "client_id (no FK)"
    CLIENT_ENTITIES ||..o{ ENGAGEMENTS : entity_id
    CLIENT_ENTITIES ||..o{ DOCUMENTS : entity_id
    CLIENT_ENTITIES ||..o{ CLIENT_ACCOUNTING_CONFIGURATIONS : entity_id
    CLIENT_ENTITIES ||..o{ TRANSACTION_STAGING : entity_id
    CLIENT_ENTITIES ||..o{ JOURNAL_DRAFTS : entity_id
    CLIENT_ENTITIES ||..o{ RECONCILIATION_RUNS : entity_id
    CLIENT_ENTITIES ||..o{ REPORTING_RUNS : entity_id
    CLIENT_ENTITIES ||..o{ CLOSING_PERIODS : entity_id
    ENGAGEMENTS ||..o{ TASKS : engagement_id
    ENGAGEMENTS ||..o{ WORKFLOW_RUNS : engagement_id
    ENGAGEMENTS ||..o{ TRANSACTION_STAGING : engagement_id
    ENGAGEMENTS ||..o{ JOURNAL_DRAFTS : engagement_id
    ENGAGEMENTS ||..o{ AGENT_PERMISSIONS : engagement_scope
    TASKS ||..o{ APPROVAL_REQUESTS : task_id
    TASKS ||..o{ TRANSACTION_STAGING : task_id
    TASKS ||..o{ JOURNAL_DRAFTS : task_id
    TASKS ||..o{ RECONCILIATION_RUNS : task_id
    TASKS ||..o{ EXCEPTIONS : task_id
    TASKS ||..o{ AGENT_SESSIONS : task_id
    TASKS ||..o{ AGENT_SESSION_METADATA : task_id
    WORKFLOW_RUNS ||..o{ AGENT_SESSIONS : workflow_run_id
    WORKFLOW_RUNS ||..o{ AGENT_SESSION_METADATA : workflow_run_id
    WORKFLOW_RUNS ||..o{ COST_RECORDS : workflow_run_id
    APPROVAL_REQUESTS ||..o{ JOURNAL_DRAFTS : approval_request_id
    APPROVAL_REQUESTS ||..o{ AGENT_PERMISSIONS : approval_request_id
    APPROVAL_REQUESTS ||..o{ TOOL_EXECUTION_LOGS : approval_request_id
    DOCUMENTS ||..o{ TRANSACTION_STAGING : document_id
    DOCUMENTS ||..o{ REPORTING_RUNS : document_id
    DOCUMENTS ||..o{ CONTRACTS : contract_document_id
    CLOSING_PERIODS ||..o{ REPORTING_RUNS : source_closing_period_id
    AGENT_INSTANCES ||..o{ USAGE_RECORDS : agent_instance_id
    AGENT_INSTANCES ||..o{ COST_RECORDS : agent_instance_id
    AGENT_INSTANCES ||..o{ AGENT_SESSION_METADATA : agent_instance_id
    AGENT_INSTANCES ||..o{ WORKFLOW_STEPS : assigned_agent_instance_id
    AGENT_RUNS ||..o{ USAGE_RECORDS : agent_run_id
    AGENT_RUNS ||..o{ DOCUMENT_EXTRACTIONS : agent_run_id
    AGENT_RUNS ||..o{ TOOL_EXECUTION_LOGS : agent_run_id
    AGENT_ROLES ||..o{ DEPARTMENTS : "head_agent_role_id"
    AGENT_ROLES ||..o{ EXCEPTIONS : assigned_agent_role_id
    AGENT_ROLES ||..o{ KNOWLEDGE_DOCUMENTS : owner_agent_role_id
    AGENT_ROLES ||..o{ AGENT_SESSION_METADATA : agent_role_id
    AGENT_VERSIONS ||..o{ AGENT_SESSION_METADATA : agent_version_id
    USAGE_RECORDS ||..o{ COST_RECORDS : usage_record_id
    USERS ||..o{ APPROVAL_DECISIONS : approver_user_id
```

### 4.3 The solid edges: what the database itself enforces

120 foreign key constraints over 101 distinct child→parent pairs (Appendix A lists each one with its source columns and ON DELETE action). The part worth naming is the set of **composite** foreign keys, because those are what make cross-tenant relationships impossible at the database rather than in application code:

| Child | Composite key | Target | ON DELETE |
|---|---|---|---|
| `core.engagements` | (client_id, contract_id) | `core.contracts` (client_id, id) | **SET NULL** |
| `core.service_scopes` | (client_id, engagement_id) | `core.engagements` (client_id, id) | CASCADE |
| `docs.document_versions` | (client_id, document_id) | `docs.documents` (client_id, id) | CASCADE |
| `docs.document_extractions` | (client_id, document_id) | `docs.documents` (client_id, id) | CASCADE |
| `finance.journal_draft_lines` | (client_id, journal_draft_id) | `finance.journal_drafts` (client_id, id) | CASCADE |
| `finance.reconciliation_items` | (client_id, reconciliation_run_id) | `finance.reconciliation_runs` (client_id, id) | CASCADE |
| `finance.client_accounts` | (client_id, entity_id) | `core.client_entities` (client_id, id) | CASCADE |
| `finance.account_code_mappings` | (client_id, entity_id) | `core.client_entities` (client_id, id) | **RESTRICT** |
| `ops.tasks` | (client_id, workflow_run_id) | `ops.workflow_runs` (client_id, id) | **SET NULL** |

Each of these requires a matching unique key on the parent, which is why `contracts`, `engagements`, `documents`, `journal_drafts`, `reconciliation_runs` and `workflow_runs` each carry a `(client_id, id)` unique constraint (`0019_dbi001_finance_document_keys.py:17-82`, `0004_task_workflow_engine.py:60-72`). This is the strongest integrity mechanism in the schema, and it covers the commercial spine and the document and workflow spines.

The nine composite keys do not share one delete action: **six are `CASCADE`** (`service_scopes`, both document children, both finance children, `client_accounts`), **two are `SET NULL`** (`engagements`→`contracts`, `tasks`→`workflow_runs`) and **one is `RESTRICT`** (`account_code_mappings`→`client_entities`). Revision 2 listed all nine as `CASCADE`; that was wrong for three of them. The values here come from `pg_constraint.confdeltype` on a database built from this commit's chain, and they agree with the migrations that create them (`0003_tis001_conformance.py`, `0004_task_workflow_engine.py`, `0019_dbi001_finance_document_keys.py`, `0031_mapping_rules_v2.py`). What those actions actually do when a parent is deleted is a separate question, and the answer is not what the schema intends — 4.7.

What the solid edges do **not** cover is the finance and monitoring spine above the draft, the engagement link on tasks and workflow runs, and every entity-level reference. Those are dashed.

### 4.4 The logical references: 62 relationships across 29 child tables

Rule for inclusion: a UUID column that holds another table's primary key, where the catalog has no foreign key covering that column.

**How "written" was decided in this revision.** Not by a grep hit. For each of the 62 the writer was opened and the value it assigns read: the constructor call or attribute assignment that inserts the row, not the column name appearing somewhere in a module. A column whose only occurrences are its model declaration, a schema field and an `audit.record(entity_id=...)` call on a different table counts as never written. Assigning the column counts as written even when the source value can be NULL; whether the value is guaranteed non-NULL is a separate question, noted where it differs (`core.agent_session_metadata.task_id`). On that standard **38 of the 62 are written and 24 are not**. Revision 3 said four were unwritten; that was wrong in both directions — `public.agent_permissions.approval_request_id` is written (`agents/router.py:394`, from an approval the service has already validated), and 21 columns it did not name are never written.

| Column | Written | Writer, and the value it writes |
|---|---|---|
| `audit.audit_events.client_id` | yes | `modules/audit/service.py:36` — `client_id=tenant_id`, the same value as the `tenant_id` that carries the FK |
| `audit.tool_execution_logs.client_id` | **no** | no ORM model (3.10), no code reference |
| `audit.tool_execution_logs.agent_run_id` | **no** | same |
| `audit.tool_execution_logs.approval_request_id` | **no** | same |
| `core.agent_session_metadata.client_id` | yes | `modules/sessions/retention.py:91` — `session.client_id`, copied at retention time |
| `core.agent_session_metadata.agent_role_id` | yes | `modules/sessions/retention.py:92` — `session.agent_role_id` |
| `core.agent_session_metadata.agent_version_id` | yes | `modules/sessions/retention.py:93` — `session.agent_version_id` |
| `core.agent_session_metadata.agent_instance_id` | yes | `modules/sessions/retention.py:94` — `session.agent_instance_id` |
| `core.agent_session_metadata.task_id` | yes | `modules/sessions/retention.py:96` — `session.task_id` |
| `core.agent_session_metadata.workflow_run_id` | yes | `modules/sessions/retention.py:97` — `session.workflow_run_id` |
| `core.agent_sessions.task_id` | yes | `modules/sessions/router.py:164` — `payload.task_id`, unchecked |
| `core.agent_sessions.workflow_run_id` | yes | `modules/sessions/router.py:164` — `payload.workflow_run_id`; also `agent_runtime/runner.py:326` — `task.workflow_run_id` |
| `core.client_accounting_configurations.entity_id` | **no** | `clients/router.py:517` passes `**payload.model_dump()`, and `AccountingConfigurationCreate` (`clients/schemas.py:166-173`) has no `entity_id` |
| `core.contracts.contract_document_id` | yes | `modules/clients/router.py:426` — `ContractCreate.contract_document_id`, declared `str \| None, max_length=300` (`clients/schemas.py:128`) into a `uuid` column; see the type defect below |
| `core.departments.head_agent_role_id` | yes | `shared/seed/bootstrap.py:270` — `department.head_agent_role_id = head.id` |
| `core.engagements.entity_id` | **no** | `clients/router.py:389` passes `**payload.model_dump()`, and `EngagementCreate` (`clients/schemas.py:96-106`) has no `entity_id` |
| `docs.document_extractions.agent_run_id` | **no** | the three `DocumentExtraction(...)` writers set `client_id` and `document_id` only (`documents/router.py:180`, `:475`, `finance/extraction.py:197`) |
| `docs.documents.entity_id` | **no** | `DocumentCreate` (`documents/schemas.py:9-18`) has no `entity_id`; it is read out at `:23` and written nowhere |
| `finance.closing_periods.client_id` | **no** | no `ClosingPeriod(...)` anywhere in `backend/app`; the table has no writer at all (3.10) |
| `finance.closing_periods.entity_id` | **no** | same |
| `finance.journal_drafts.client_id` | yes | `modules/finance/service.py:59` — the path's `client_id`; `modules/finance/promotion.py:194` — `staging.client_id` |
| `finance.journal_drafts.entity_id` | yes | `modules/finance/promotion.py:196` — `staging.entity_id`; the manual create path (`service.py:59-72`) does not set it |
| `finance.journal_drafts.engagement_id` | yes | `modules/finance/promotion.py:197` — `staging.engagement_id` |
| `finance.journal_drafts.task_id` | yes | `modules/finance/promotion.py:198` — `staging.task_id` |
| `finance.journal_drafts.approval_request_id` | **no** | no assignment in `backend/app`; an approval names its target as text (`approval_engine/service.py:74-101`) |
| `finance.reconciliation_runs.client_id` | yes | `modules/finance/router.py:184` — the path's `client_id` |
| `finance.reconciliation_runs.entity_id` | **no** | `ReconciliationCreate` (`finance/schemas.py:63-72`) has no `entity_id`, so `**payload.model_dump()` cannot supply it |
| `finance.reconciliation_runs.task_id` | **no** | same |
| `finance.reporting_runs.client_id` | yes | `modules/reporting/router.py:163` — the path's `client_id` |
| `finance.reporting_runs.entity_id` | yes | `modules/reporting/router.py:163` — `payload.entity_id`, no check that the entity exists or belongs to the client |
| `finance.reporting_runs.source_closing_period_id` | yes | `modules/reporting/router.py:169` — `payload.source_closing_period_id`, no check; the target table has no writer |
| `finance.reporting_runs.document_id` | **no** | not in `ReportingRunCreate` (`reporting/router.py:56-63`) and not set by the constructor at `:163` |
| `finance.transaction_staging.client_id` | yes | `modules/finance/extraction.py:214` — `document.client_id`; `modules/finance/router.py:310` — the path's `client_id` |
| `finance.transaction_staging.entity_id` | yes | `modules/finance/extraction.py:216` — `document.entity_id` (itself never set); `finance/router.py:310-316` — `payload.entity_id` |
| `finance.transaction_staging.engagement_id` | yes | `modules/finance/router.py:310-316` — `TransactionDraftCreate.engagement_id` (`finance/schemas.py:140`), unchecked |
| `finance.transaction_staging.task_id` | yes | `modules/finance/router.py:310-316` — `payload.task_id` (`finance/schemas.py:141`), unchecked |
| `finance.transaction_staging.document_id` | yes | `modules/finance/extraction.py:214` — `document.id`; on the request path `finance/router.py:307-308` calls `_evidence_document(...)` first |
| `integrations.external_object_mappings.client_id` | **no** | no ORM model, no code reference |
| `integrations.integration_connections.client_id` | **no** | same |
| `knowledge.knowledge_documents.client_id` | **no** | same |
| `knowledge.knowledge_documents.owner_agent_role_id` | **no** | same |
| `monitoring.cost_records.client_id` | yes | `agent_runtime/cost.py:65-75` — `record_cost(...)`, from the caller's `client_id` (`runner.py:322`) |
| `monitoring.cost_records.agent_instance_id` | yes | `agent_runtime/cost.py:67`; `runner.py:323` passes `run.agent_instance_id` |
| `monitoring.cost_records.workflow_run_id` | yes | `agent_runtime/cost.py` `record_cost`; `runner.py:324` passes `task.workflow_run_id` |
| `monitoring.cost_records.usage_record_id` | yes | `agent_runtime/runner.py:330` — `usage.id` |
| `monitoring.usage_records.client_id` | yes | `agent_runtime/runner.py:307` — `task.client_id` |
| `monitoring.usage_records.agent_instance_id` | **no** | the `UsageRecord(...)` at `runner.py:307-316` does not set it, and nothing else inserts one |
| `monitoring.usage_records.agent_run_id` | yes | `agent_runtime/runner.py:309` — `run.id` |
| `ops.approval_decisions.approver_user_id` | yes | `approval_engine/service.py:126` — `approver_user_id` |
| `ops.approval_requests.client_id` | **no** | `ApprovalRequest(...)` (`approval_engine/service.py:74-101`) sets `tenant_id` only |
| `ops.approval_requests.task_id` | **no** | same |
| `ops.exceptions.client_id` | yes | `agent_runtime/gateway.py:195` — `ctx.client_id`; `modules/exceptions/router.py:97`; `finance/classification.py:259`; `finance/router.py:790` |
| `ops.exceptions.task_id` | yes | `agent_runtime/gateway.py:195` — `ctx.task_id`; `ExceptionCreate.task_id` (`exceptions/schemas.py:26`) |
| `ops.exceptions.assigned_agent_role_id` | yes | `modules/exceptions/router.py:130` — `payload.assigned_agent_role_id` |
| `ops.task_dependencies.client_id` | **no** | `TaskDependency(...)` (`workflow_engine/engine.py:202-207`) sets the two task ids only |
| `ops.task_events.client_id` | **no** | `TaskEvent(...)` sets `tenant_id` (`tasks/router.py:115`, `:242`, `:269`, `:308`; `workflow_engine/engine.py:96`) |
| `ops.tasks.engagement_id` | yes | `modules/tasks/router.py:97` — `payload.engagement_id`, checked at `:80-92` (exists, belongs to the client, has a service scope); `workflow_engine/engine.py:179` — the run's `engagement_id` |
| `ops.workflow_runs.engagement_id` | yes | `workflow_engine/engine.py:154` — the `engagement_id` the run is started with; `modules/workflows/router.py:218-219` takes it from the request body with no check |
| `ops.workflow_steps.client_id` | **no** | `WorkflowStep(...)` (`workflow_engine/engine.py:169-175`) sets `tenant_id=client_id` only |
| `ops.workflow_steps.assigned_agent_instance_id` | **no** | not set at `workflow_engine/engine.py:169-175`, and nothing assigns it later |
| `public.agent_permissions.engagement_scope` | yes | `modules/agents/router.py:394` — `item.engagement_scope` from the request, no check that the engagement exists |
| `public.agent_permissions.approval_request_id` | yes | `modules/agents/router.py:394` — `request.id`, from `approval_service.require_approved(...)` at `:379-386`, which checks status, action and target first |

**The 24 that nothing writes**, in three groups:

- **No model and no code at all (7):** `audit.tool_execution_logs.client_id`, `.agent_run_id`, `.approval_request_id`; `integrations.external_object_mappings.client_id`; `integrations.integration_connections.client_id`; `knowledge.knowledge_documents.client_id`; `knowledge.knowledge_documents.owner_agent_role_id`.
- **A table with no writer at all (2):** `finance.closing_periods.client_id`, `.entity_id`.
- **A column no mapped writer assigns (15):** `docs.document_extractions.agent_run_id`, `docs.documents.entity_id`, `core.client_accounting_configurations.entity_id`, `core.engagements.entity_id`, `finance.journal_drafts.approval_request_id`, `finance.reconciliation_runs.entity_id`, `.task_id`, `finance.reporting_runs.document_id`, `monitoring.usage_records.agent_instance_id`, `ops.approval_requests.client_id`, `.task_id`, `ops.task_dependencies.client_id`, `ops.task_events.client_id`, `ops.workflow_steps.client_id`, `.assigned_agent_instance_id`.

A never-written column is a declaration, not a maintained relationship. It is still counted, because the column names a specific row in a specific table and a writer that used it would be correct to do so; it is flagged so the 62 is not read as "62 references the application keeps true".

**The 18 `client_id` columns, three ways.** This is the heading revision 3 stated as one category. It is three:

| Kind | Count | Which |
|---|---|---|
| Unchecked duplicate of a `tenant_id` that carries the FK | 4 | 1 written: `audit.audit_events` (its writer puts the same value in both columns). 3 never written: `ops.approval_requests`, `ops.task_events`, `ops.workflow_steps` (all three set `tenant_id` only, so `client_id` stays NULL) |
| Genuine unanchored reference | 14 | 8 written: `finance.journal_drafts`, `finance.reconciliation_runs`, `finance.reporting_runs`, `finance.transaction_staging`, `monitoring.cost_records`, `monitoring.usage_records`, `ops.exceptions`, `core.agent_session_metadata`. 6 never written: `finance.closing_periods`, `integrations.external_object_mappings`, `integrations.integration_connections`, `knowledge.knowledge_documents`, `ops.task_dependencies`, `audit.tool_execution_logs` |
| Enforced indirectly through a composite FK | 0 | none |

So the 18 split 9 written / 9 never written: 1 + 8 written, 3 + 6 never. A duplicate is not counted as written because its `tenant_id` sibling is populated; `ops.approval_requests`, `ops.task_events` and `ops.workflow_steps` never assign `client_id`, so the column is NULL on every row the current code inserts.

The zero is a fact about the counting rule, not a gap in the search. The columns whose client is pinned by a composite foreign key — `docs.document_versions.client_id`, `docs.document_extractions.client_id`, `finance.journal_draft_lines.client_id`, `finance.reconciliation_items.client_id`, `core.service_scopes.client_id`, `finance.client_accounts.client_id` — are themselves FK columns, so they never entered the 62. The consequence is that **the 18 columns here and the 18 tables in 8.2 are two different sets of 18, overlapping in 14**: 8.2's four extra are the composite-FK tables, and this subsection's four extra are the duplicate-tenant tables, which pass 8.2's table-level test because their `tenant_id` does carry the foreign key.

**Where the written values come from.** Sixteen of the 38 take their value from a request body on at least one writer path: `core.agent_sessions.task_id` and `.workflow_run_id` (`sessions/router.py:164`; the handler validates the agent version and instance at `:140-161`, not the task or the run), `core.contracts.contract_document_id`, `finance.reporting_runs.entity_id` and `.source_closing_period_id`, `finance.transaction_staging.entity_id`, `.engagement_id`, `.task_id` and `.document_id`, `ops.tasks.engagement_id`, `ops.workflow_runs.engagement_id` (`workflows/router.py:218-219`, no check), `ops.exceptions.client_id`, `.task_id` and `.assigned_agent_role_id`, and `public.agent_permissions.engagement_scope` and `.approval_request_id`. Three of those sixteen are checked against the target before insert (next paragraph); the other thirteen are not. The remaining 22 are copied from a row the code already holds, from a path parameter the handler has already validated, or from the authenticated principal: the task, the run, the session, the document, the row's own `tenant_id`, or the calling user.

Three questions are kept apart throughout this subsection, because they have different answers for the same column: **where the value comes from** (request body or a row already held), **whether the code assigns the column at all** (38 do, 24 do not), and **whether the target is validated** (3 of the 38 are). A fourth, asked only of the ones written from a request body, is whether the assigned value can be NULL.

**Three of the 62 are checked against the target before insert.** `finance.transaction_staging.document_id` through `_evidence_document(db, payload.document_id, client_id)` (`finance/router.py:307-308`); `ops.tasks.engagement_id` through an explicit lookup that rejects a missing engagement, an engagement of another client, and an engagement with no service scope (`tasks/router.py:80-92`); and `public.agent_permissions.approval_request_id` through `require_approved(...)` (`agents/router.py:379-386`), which checks status, action and target. One more is checked for a different thing: `ops.exceptions.client_id` is rejected when the client is not one the caller can see (`exceptions/router.py:95-96`), which is an authorisation check rather than an existence check on the referenced row. Everything else relies on the caller.

**One written reference cannot hold what its API accepts.** `core.contracts.contract_document_id` is declared `Mapped[str | None] = mapped_column(String(300))` (`modules/engagements/models.py:48`) and accepted as a 300-character string (`clients/schemas.py:128`), while the column is `uuid`: `0009` adds it as `sa.UUID(as_uuid=True)` and `0015` fills it from the old `document_reference` text column (`0009_dbi001_missing_columns.py:39`, `0015_dbi001_core_renames.py:21`). Probed in a disposable database: a text value fails with SQLSTATE `22P02` (`invalid input syntax for type uuid`), and a random UUID is accepted with no document behind it. Neither drift checker compares column types (5.4), so nothing reports this.

**To `core.client_entities` (8).** `core.client_accounting_configurations.entity_id`, `core.engagements.entity_id`, `docs.documents.entity_id`, `finance.closing_periods.entity_id`, `finance.journal_drafts.entity_id`, `finance.reconciliation_runs.entity_id`, `finance.reporting_runs.entity_id`, `finance.transaction_staging.entity_id`. Only three of the eight are ever written (`journal_drafts`, `reporting_runs`, `transaction_staging`). Consequence for the two that are declared: an engagement *could* name another client's entity, because `engagements.entity_id` has no foreign key while `engagements.client_id` does — but no code path sets it at this commit, so the exposure is latent rather than live. Probed: a random UUID in `engagements.entity_id` is accepted.

**To `core.engagements` (5).** `finance.journal_drafts.engagement_id`, `finance.transaction_staging.engagement_id`, `ops.tasks.engagement_id`, `ops.workflow_runs.engagement_id`, `public.agent_permissions.engagement_scope`. All five are written. A task or a workflow run can therefore point at another client's engagement; `tasks.engagement_id` comes from the request and is not checked.

**To `ops.tasks` (7).** `core.agent_sessions.task_id`, `core.agent_session_metadata.task_id`, `finance.journal_drafts.task_id`, `finance.reconciliation_runs.task_id`, `finance.transaction_staging.task_id`, `ops.approval_requests.task_id`, `ops.exceptions.task_id`. Five are written, two are not. `core.agent_session_metadata.task_id` is assigned at `modules/sessions/retention.py:96` (`task_id=session.task_id`); the source is nullable, so the column can hold NULL, but the assignment exists and it counts as written under the rule stated above — "written" means the code assigns the column, not that the value is guaranteed non-NULL. Whether a value is guaranteed is a separate question, and this is the one entry where the two answers differ. The two never written are `finance.reconciliation_runs.task_id` (`ReconciliationCreate`, `finance/schemas.py:63-70`, has no `task_id`, so `**payload.model_dump()` cannot supply it) and `ops.approval_requests.task_id` (`ApprovalRequest(...)`, `approval_engine/service.py:74-101`, sets `tenant_id` only).

**To `ops.workflow_runs` (3).** `core.agent_sessions.workflow_run_id`, `core.agent_session_metadata.workflow_run_id`, `monitoring.cost_records.workflow_run_id`. All three are written, all from a value the code already holds.

**To `ops.approval_requests` (3).** `audit.tool_execution_logs.approval_request_id` (never written, unmapped table), `finance.journal_drafts.approval_request_id` (never written: only the inverse direction exists, `ApprovalDecision.approval_request_id`), `public.agent_permissions.approval_request_id` (written, and the only one of the three validated). Revision 3 grouped all three as unused; that was wrong for the third.

**To `docs.documents` (3).** `finance.reporting_runs.document_id` (never written), `finance.transaction_staging.document_id` (written, and validated), `core.contracts.contract_document_id` (written, and type-mismatched as above).

**To `core.agent_instances` (4).** `monitoring.usage_records.agent_instance_id` (never written), `monitoring.cost_records.agent_instance_id`, `core.agent_session_metadata.agent_instance_id`, `ops.workflow_steps.assigned_agent_instance_id` (never written).

**To `core.agent_roles` (4) and `core.agent_versions` (1).** `core.agent_session_metadata.agent_role_id`, `ops.exceptions.assigned_agent_role_id`, `knowledge.knowledge_documents.owner_agent_role_id` (never written), `core.departments.head_agent_role_id` (written by the seed; the department head is reachable two ways — an enforced FK on `head_agent_code` and this unenforced UUID), and `core.agent_session_metadata.agent_version_id`.

**To `ops.agent_runs` (3).** `audit.tool_execution_logs.agent_run_id` (never written), `docs.document_extractions.agent_run_id` (never written), `monitoring.usage_records.agent_run_id` (written).

**To `monitoring.usage_records` (1), `finance.closing_periods` (1), `identity.users` (1).** `monitoring.cost_records.usage_record_id` (written); `finance.reporting_runs.source_closing_period_id` (written from the request; probed with a random UUID and accepted, and the target table is empty after the whole migration chain); `ops.approval_decisions.approver_user_id` (written).

**The subtotals, and why they add to 62:**

| Target table | Relationships | Written | Never written |
|---|---|---|---|
| `core.clients` | 18 | 9 | 9 |
| `core.client_entities` | 8 | 3 | 5 |
| `ops.tasks` | 7 | 5 | 2 |
| `core.engagements` | 5 | 5 | 0 |
| `core.agent_roles` | 4 | 3 | 1 |
| `core.agent_instances` | 4 | 2 | 2 |
| `ops.workflow_runs` | 3 | 3 | 0 |
| `ops.approval_requests` | 3 | 1 | 2 |
| `docs.documents` | 3 | 2 | 1 |
| `ops.agent_runs` | 3 | 1 | 2 |
| `core.agent_versions` | 1 | 1 | 0 |
| `monitoring.usage_records` | 1 | 1 | 0 |
| `finance.closing_periods` | 1 | 1 | 0 |
| `identity.users` | 1 | 1 | 0 |
| **Total** | **62** | **38** | **24** |

The counting rule, stated so it can be checked: **one relationship is one (child column → target table) pair**, on a column of UUID type whose name is `*_id`, `*_scope` or `entity_id`, that no foreign key in the catalog covers, and that is not a polymorphic identifier (4.5). Distinct child tables: 29. Distinct columns: 62, because no two of these columns point at the same target from the same table.

Revision 2's prose listed only 60 of the 62 (`ops.task_events.client_id` and `ops.workflow_steps.client_id` were missing from the enumeration), and its diagram drew 60 edges of which one — `audit.audit_events.actor_id` — is an actor identifier that the rule excludes. Both are reconciled: the diagram draws the 62, the prose enumerates the 62, and the excluded identifiers are named in 4.5. The count was not moved to 60 to match the picture, and the picture was not left at 60 to avoid editing it.

### 4.5 Polymorphic and text references (not edges)

These columns hold identifiers of no single table, so they cannot be foreign keys and are excluded from the counts above:

- `audit.audit_events.entity_type` + `entity_id` (VARCHAR 120): a type-tagged pointer to any row.
- `ops.approval_requests.target_id` (VARCHAR 120) with `scope_type`: the object an approval authorises.
- `ops.outbox_events.aggregate_id` and `ops.consumed_events.aggregate_id` (UUID): the aggregate a domain event refers to.
- `audit.audit_events.actor_id` (UUID) with `actor_type`, and `ops.task_events.actor_id` (VARCHAR 64), `ops.idempotency_records.actor_id`, `public.idempotency_keys.actor_id`: an actor that may be a user or an agent, so no single table owns it. `audit_events.actor_id` was drawn as a dashed edge in revision 2 and counted nowhere, which is how the diagram and the total came apart; it is excluded from the 62 for this reason.
- `finance.journal_draft_lines.source_reference` (UUID) and `finance.reconciliation_items.evidence_reference` (UUID): pointers to whatever produced a line or justified a match.
- `integrations.external_object_mappings.local_record_id` (UUID) with `external_record_id` (VARCHAR 200): the whole point of the table.
- `finance.journal_drafts.external_posting_id` and `finance.transaction_staging.external_system_id` (VARCHAR): identifiers typed by a human or copied from an external system, not verified against one (section 7.1).

### 4.6 Cardinalities that carry business meaning

- **Client → contract → engagement → service scope** is the commercial spine, fully enforced by composite keys.
- **Document → extraction → prepared transaction → journal draft** is the finance spine. It is enforced down to the draft through composite keys, and then it **stops**: `journal_drafts` has no child representing posting and no foreign key at all.
- **Workflow run → step → task** is the execution spine, with `tasks.workflow_run_id` carrying a composite FK so a task cannot point at another client's run. The `engagement_id` alongside it is unenforced.
- **Approval request → decision** is one-to-many, and the request carries `payload_hash`, so an approval authorises one exact action rather than a class of action.
- **Tenant ownership is not uniform**: 18 tables carry a tenant column with no foreign key to `core.clients` (8.2), and 62 references in total have no database-level guard, of which 24 are not written by any code path (4.4).

### 4.7 What the composite delete actions actually do (disposable-database checks)

Reading `confdeltype` says what the schema declares. It does not say what happens, and for three of the nine composite relationships the two differ. I built a throwaway PostgreSQL from this commit's migration chain, inserted the minimum synthetic rows for one client, contract, engagement, workflow definition, version, run, task, document, document version, document extraction and client entity, and deleted each parent inside a savepoint, recording the outcome. The database was disposed of afterwards and nothing was written into the repository.

| # | Delete attempted | Declared action | Observed result |
|---|---|---|---|
| A | a `core.contracts` row that an `core.engagements` row points at | composite `SET NULL` on (client_id, contract_id) | **Failed.** `NotNullViolation: null value in column "client_id" of relation "engagements"`. The engagement row was unchanged. |
| B | an `ops.workflow_runs` row that an `ops.tasks` row points at | composite `SET NULL` on (client_id, workflow_run_id), plus a single-column `SET NULL` on `workflow_run_id` | **Succeeded.** The run was deleted; the task kept its `client_id` and its `workflow_run_id` became NULL. |
| C | a `docs.documents` row that a `docs.document_versions` row and a `docs.document_extractions` row point at | composite `CASCADE` on (client_id, document_id), plus a single-column `SET NULL` on `document_id`, on both children | **Succeeded, and both children survived.** The document was deleted; the version and the extraction remain with `document_id` NULL and `client_id` intact. |
| D | a `core.client_entities` row that a `finance.account_code_mappings` row points at | composite `RESTRICT` | **Failed, as declared:** `ForeignKeyViolation` on `fk_account_mapping_entity`. Deletion blocked. |
| E | namespace of the `fk_agent_roles_position` target | — | Resolved to **`public.positions`**; Appendix A corrected (5.7). |

**What this means, in the schema's own terms.**

- **A is a real defect.** `engagements.client_id` is `NOT NULL` and `contract_id` is nullable, so the composite `SET NULL` tries to null both columns and PostgreSQL rejects the delete. A contract can never be deleted while any engagement references it, even though the declared action says "set null". The intent that a nullable `contract_id` expresses — an engagement without a contract — is unreachable through the composite key.
- **B is a quiet defect of a different kind.** The redundant single-column foreign key `tasks_workflow_run_id_fkey` nulls `workflow_run_id` first; under `MATCH SIMPLE` a row with a NULL key column no longer matches the composite key, so the composite action never applies and `client_id` survives. Preserving the tenant column is the good outcome, but it happens by accident of constraint ordering rather than by design, and the same structure produced the opposite outcome in A. The mechanism is inferred from the observation; the observation is what the table records.
- **C is a real defect, and the most consequential of the four.** The declared composite `CASCADE` never fires, for the same reason: the single-column `SET NULL` nulls `document_id` first, so the composite key stops matching. Deleting a document therefore leaves orphaned `document_versions` and `document_extractions` rows whose `document_id` is NULL. They remain tenant-scoped, so RLS still keeps them apart, but they belong to no document and nothing in the application will find them again. The intent — children removed with their document — is not what the database does.
- **D behaves as declared**, which is worth recording because it shows these checks could produce a pass.

**Client deletion, checked the same way (revision 4).** The same harness, with fixtures committed first and each delete attempted in its own transaction, rolled back and then re-verified: five independent client fixtures, C1 with no document and C2–C5 each with one, in cases C1–C5.

| # | Client's data | Observed result of `DELETE FROM core.clients` |
|---|---|---|
| C1 | no documents | **Succeeded**; the client row was gone inside the transaction. |
| C2 | a document, no versions or extractions | **Succeeded**; the document survived with `client_id` NULL, invisible under tenant scope and visible under corporate scope. |
| C3 | a document plus one version | **Failed**, SQLSTATE `23503`, `fk_document_version_same_client`. |
| C4 | a document plus one extraction | **Failed**, SQLSTATE `23503`, `fk_document_extraction_same_client`. |
| C5 | a document plus a version and an extraction | **Failed**, SQLSTATE `23503`, `fk_document_version_same_client`. |

Every rollback restored the fixture exactly (client, document, version and extraction counts checked after each case), so the failures are the database's decision and not damaged setup. The mechanism: `documents.client_id` is `ON DELETE SET NULL`, so the client delete issues an UPDATE of the document's `client_id` to NULL, and the child's composite key is `ON UPDATE NO ACTION`, so PostgreSQL rejects the update while a child still references the old key. A client whose document has ever been versioned or extracted is therefore undeletable until the children are removed first. Recorded as a gap in 8.5 and a defect in 9.12.

**These are documented, not fixed.** No migration, model or test was changed (section 11). The remediation space belongs to whoever owns the schema: drop the redundant single-column foreign keys so the composite action is the only one, or make the composite columns nullable so `SET NULL` can complete, or replace the two `SET NULL` composites with `RESTRICT` and state the intent honestly. Finding 9.12 records the same facts as a defect.

**One code comment contradicts the catalog.** `backend/app/workflow_engine/consumer.py:100-103` says "A run cannot disappear: `ops.workflow_runs` is referenced by RESTRICT from everything downstream." The catalog says `SET NULL` from `ops.tasks` and `CASCADE` from the run's own children; nothing downstream of a run uses `RESTRICT`. Check B shows a run can be deleted while a task points at it. The comment describes an invariant the schema does not enforce.

---

## 5. Migration and Schema Consistency

### 5.1 The chain

39 revision files, one linear chain, head `0038_agent_instance_tenant`. I applied it from an empty database: it succeeds, `alembic current` equals `alembic heads`, and there is no branching, no merge revision and no `depends_on`. The chain runs as the owner role (`backend/migrations/env.py:28`).

### 5.2 Schema placement is inconsistent, and works only because of a connection option

**13 application tables live in `public`** while their domain siblings live in a named schema: `access_logs`, `agent_permissions`, `agent_prompts`, `agent_tool_profiles`, `client_contacts`, `client_readiness_checks`, `idempotency_keys`, `positions`, `reporting_relationships`, `role_permissions`, `roles`, `user_roles`, `user_sessions` (plus `alembic_version`, which belongs there). `0003b_dbi001_schemas.py:31-51` moved 19 tables into schemas but never moved these, and no later migration does.

This works today because `search_path` names `public` first (`backend/app/core/database.py:122,136`). Any connection that does not copy that option — a migration run by hand, a reporting tool, a second application, a future service — resolves a different set of tables. It is a portability trap rather than a live defect.

### 5.3 The drift, confirmed at this commit

I ran the repository's own checker, `backend/scripts/schema_drift.py`, against a database built from the chain at this commit:

```
tables modelled: 67, tables in the migrated database: 77
hard findings: 56
soft findings: 51
verdict: DRIFT      (exit code 1)
```

All four figures hold. The 56 hard findings are exactly two kinds, and they add up:

1. **10 tables no model declares** — the list in 3.10.
2. **46 columns that exist in the database and are missing from the model.** The largest concentrations are `core.client_accounting_configurations` (11: `accounting_framework`, `chart_of_accounts_reference`, `accounting_policies`, `approved_at`, `approved_by`, `approved_status`, `configuration_version`, `entity_id`, `fiscal_year_start`, `functional_currency`, `reporting_currency`), `security.approval_policies` (8), `ops.approval_requests` (5: `client_id`, `scope_type`, `task_id`, `action_payload`, `requested_at`), `core.agent_instances` (3), `core.agent_versions` (3), `core.service_scopes` (3), `core.contracts` (3: `monthly_fee`, `currency`, `billing_frequency`), `core.clients` (2: `trading_name`, `industry`), `core.client_entities` (2: `fiscal_year_end_month`, `fiscal_year_end_day`), and singles elsewhere. `10 + 46 = 56`.

The direction matters. A column in the database that the ORM does not map is invisible to every ORM query: a feature that needs it either cannot be built on the model or gets built against the wrong column. It is exactly what produced finding 9.1.

The 51 soft findings are all index or uniqueness presence differences in either direction: indexes that exist in the database and not in the model, and model-declared indexes the database does not have (for example `docs.documents.client_id`, `docs.document_versions.client_id`, `docs.document_extractions.client_id`, `finance.journal_draft_lines.client_id`, `finance.closing_periods.client_id`, and `core.agent_roles.manager_role_id`). Those are performance, not correctness — with one exception the suite already covers: a model-declared **unique constraint** the database does not enforce would be a correctness hole, and 5.4 shows that direction is tested and empty.

### 5.4 The two tools, exactly what each compares, and why the suite is green over a drifted schema

This is the distinction the reviewer asked to be spelled out. There are two checkers, and they are not the same tool at different strengths.

**`backend/tests/test_schema_matches_models.py` — in the suite, one direction only.** It compares ORM metadata against the live database and asserts four things:

1. Every table a model declares exists in the migrated database (`:29-37`).
2. Every column a model declares exists in that table (`:40-46`).
3. Every `UniqueConstraint` a model declares is enforced by the database, accepting a narrower unique constraint, a unique index, or a primary key over the same columns as enforcement (`:49-80`).
4. Model and database agree on nullability for every mapped column (`:83-97`).

**What it does not compare:** anything the database has that the models do not. No missing table, no unmapped column, no index presence, no type, no foreign key, no CHECK, no RLS policy. Its own docstring says so, and says the open direction is an inventory rather than a runtime failure (`:1-12`).

**`backend/scripts/schema_drift.py` — not in the suite, both directions, exit 1.** It compares the two descriptions and classifies findings:

- **Hard:** a table in the database that no model declares; a column in the database that the mapped model does not declare. These are what produce 56.
- **Soft:** an index or unique constraint present on one side only, in either direction. These are what produce 51.
- **What it does not compare:** column types, default values, foreign keys and their ON DELETE actions, CHECK constraint definitions, row-level security state or policies, triggers, or schema placement. A foreign key that exists in the database and not in the model — precisely the pattern in 4.4 — is **invisible to both tools**. The 62 logical references were found by reading the catalog directly, not by either checker.

**Why the suite is green while the schema is drifted:** the suite runs only the first tool, and the direction it checks is genuinely empty at this commit. The second tool would fail a build with exit 1, but nothing runs it, and CI cannot run anything because Actions is disabled. Any claim of the form "tests pass, so the schema is consistent" is a statement about model→database, not about database→model, and not about constraints at all.

**A type disagreement that both tools miss, as a concrete instance.** `core.contracts.contract_document_id` is `uuid` in the database and `String(300)` in the model (`modules/engagements/models.py:48`). `test_schema_matches_models.py` compares presence and nullability, not type; `schema_drift.py` does not compare types at all. The mismatch was found by probing the column, not by either checker: a text value is rejected with SQLSTATE `22P02` (4.4).

### 5.5 Migration-authoring risks, from the code

1. **`0004_task_workflow_engine.py:53-58` builds its DDL from live ORM metadata** (`Base.metadata.create_all(tables=[...])`). A historical migration whose meaning changes when a model changes is not a frozen description of history: re-running the chain in a year creates whatever the models say then, not what shipped.
2. **`0003_tis001_conformance.py` and `0009_dbi001_missing_columns.py` are paired add/drop migrations over the same columns** (`fiscal_year_end` added then dropped; `fiscal_year_end_month`/`_day` added later), which is part of how the unmapped-column inventory grew.
3. **`0011_dbi001_checks.py:31-51` adds CHECK constraints on columns the models do not map** (`contracts.monthly_fee`, `client_entities.fiscal_year_end_month`/`_day`, `service_packages.starting_price`). The database enforces rules the application cannot see.
4. **`0019` and `0031` guard with `_has_constraint()` before adding**, which makes them idempotent but also means a partially applied earlier state passes silently.

### 5.6 Uniqueness facts worth having on record

29 unique constraints in the catalog. Exactly **one partial unique index** exists: `uq_account_mapping_active_key` on `finance.account_code_mappings (client_id, entity_id, transaction_type, proposed_account_code, currency_code) NULLS NOT DISTINCT WHERE status IN ('draft','approved')`. It is what stops two live mapping rules for the same key while letting superseded rows accumulate. Every other unique index is unconditional.

### 5.7 One extraction artifact in Appendix A, corrected

Appendix A is generated from the catalog through SQLAlchemy's inspector. For one foreign key the inspector returned the target relation without its namespace, which rendered as `None.positions`; the catalog itself is unambiguous. Queried directly against `pg_constraint` and `pg_namespace`, `fk_agent_roles_position` targets **`public.positions` (id)**, `ON DELETE SET NULL`. The appendix now says so. A sweep for every other foreign key whose target schema the inspector left unqualified found exactly one — this one — so no other row in Appendix A carries the artifact.

---

## 6. Integration Inventory

Status vocabulary, applied strictly: **(1)** implemented and demonstrably invoked; **(2)** implemented, not demonstrably invoked; **(3) partially implemented** — real code exists, but a transport, dependency or call path is missing, and it has been exercised only against stubs; **(4)** mocked or simulated only, with no implementation behind the mock; **(5)** configured or documented only, with no code; **(6)** not found. "Demonstrably invoked" means a call path exists **and** something exercised it against a real external system.

Revision 2 used (4) for Odoo and (5) for Redis. Both were too low: each has a real implementation, and each is short of a working transport for a stated reason. Both are now (3), with the reason named in the row. Nothing in this audit observed a live external connection of any kind.

| # | External system | Purpose | Code location | Auth | Status | Evidence |
|---|---|---|---|---|---|---|
| 1 | **Odoo** (accounting) | connect, verify, company profile, chart of accounts, suppliers, customers, transactions, bank statement lines, create **draft** journal, transaction status | `backend/app/integrations/accounting/odoo.py` (507 lines) | Per-user API key; `json2` bearer plus `X-Odoo-Database`, or `jsonrpc` login (`odoo.py:94-157`, `connect` at `219-259`) | **(3) partially implemented** — adapter logic complete, transport mocked, never called live | 28 tests in `tests/test_odoo_adapter.py` all drive a `RecordingTransport` stub (`:20-41`). No `Transport` implementation exists anywhere (`transport.py:1-9` says so), `registry._ADAPTERS = {}` (`registry.py:20`), and the only registration happens inside a test (`test_odoo_adapter.py:254`). |
| 2 | **QuickBooks Online, Xero, Zoho Books** | Named candidates for the same interface | `backend/app/integrations/accounting/base.py:20-32`, `backend/app/integrations/__init__.py:1-13`, `integrations/accounting/README.md` | n/a | **(6) not found** beyond the operation list | No adapter class, no client, no configuration key. |
| 3 | **ERPNext** | Accepted target system of record per customer (section 10) | — | — | **(6) not found in this codebase** | `grep -ri erpnext` over the whole tree returns only `docs/architecture/architecture-gap-analysis.md` discussing its absence. No code, no configuration, no table, no provisioning, no credential, no call path. The target is decided; the implementation does not exist. |
| 4 | **Bank feeds / Open Banking** | Statement ingestion | `backend/app/integrations/banking/statements.py` (135 lines) | none | **(3) partial, offline only** | A CSV normaliser with a caller-supplied column map, imported only by `tests/test_banking_statements.py`. No route, no adapter, no provider, no credentials. The Odoo adapter's own docstring notes Odoo offers no third-party bank feed (`odoo.py:20-22`). |
| 5 | **OpenAI (chat completions)** | Agent model calls | `backend/app/agent_runtime/client.py:53-132`; wired into the run at `runner.py:166`; exposed at `POST /tasks/{id}/run` (`modules/tasks/run_router.py:68-77`) | `OPENAI_API_KEY` from the environment, `Authorization: Bearer` | **(2) implemented, not demonstrably invoked** | Real `httpx.post`, 90s timeout, status and token parsing. No key is configured anywhere; the one live test is skipped without a key (`tests/test_agent_runtime_live.py:22-25`); every other runtime test injects a scripted client. No retry or backoff in the client; `agent_max_retries` bounds the agent loop, not the HTTP call. |
| 6 | **OpenAI Agents SDK** (`openai-agents==0.26.2`) | Would run the agent loop with every tool routed through the gateway | `backend/app/agent_runtime/sdk.py:1-30` | inherits #5 | **(2) implemented, not demonstrably invoked — and not on the production path** | `CosModel` adapts the SDK to the repository's own client so cost accounting stays single-path. The module is imported **only** by `backend/tests/test_agents_sdk.py`; the production runner uses `agent_runtime/runner.py` with `agent_runtime/client.py`. |
| 7 | **OIDC identity provider** (Auth0 named for staging and production) | Bearer-token verification against JWKS, issuer and audience | `backend/app/modules/identity/provider.py:114-167` | JWKS via `PyJWKClient`, RS256/ES256 | **(2) implemented, not demonstrably invoked** | Real verification code plus a hard guard that staging and production must use it (`core/config.py:147-176`, `assert_runtime_safe`). The default provider is `local`; no test verifies a token (tests assert the config guard only, `tests/test_deployment_guards.py:30-50`). `identity.users.external_subject` links a local user to a subject. |
| 8 | **Redis / Celery** (job transport) | Queue wake-ups between the outbox and the consumer | `backend/app/workflow_engine/queue.py:42-68` | URL only | **(3) partially implemented** — queue class exists, dependency missing, no consumption path | `redis` is in neither requirements file, so the lazy import always fails and `get_queue()` falls back to `InlineQueue`, swallowing the error into a warning. Beyond that, `RedisQueue` implements only `publish`; the consumer subscribes through `getattr`, which it lacks (9.8). |
| 9 | **Object storage (Backblaze B2 named)** | Document content | `backend/app/core/config.py:45-49`; `modules/documents/uploads.py:79-110` | none | **(5) configured seam only** | Content goes to the local filesystem under a literal `local://` key. The config comment calls moving to B2 "a configuration change"; no B2 client, SDK or credential exists. |
| 10 | **Webhooks / callbacks / event ingress** | Push from any provider | — | — | **(6) not found** | No route, no signature verification, no receiver. The only occurrence of the word is `odoo.py:18`, stating Odoo offers none. All integration-shaped sync would be pull-only, and no pull loop exists either. |
| 11 | **Secret store / KMS** | Holding per-client credentials | — | — | **(6) not found** | Configuration is environment variables only (`core/config.py`). No vault client, no KMS, no encrypted credential column. `modules/sessions/crypto.py` describes a key-provider seam whose only implementations are `none` and a test-only `memory`. |
| 12 | **Email / SMS / Slack / CRM / e-signature** | — | — | — | **(6) not found** | No client, SDK dependency or configuration key for any of them. |

**What is deliberately absent, and says so.** The adapter interface refuses an operation a provider does not support by name rather than returning an empty success (`base.py:74-79`); the Odoo adapter refuses `refresh_credentials` because Odoo keys expire and are re-keyed rather than refreshed (`odoo.py:473-483`); it refuses to create a duplicate when the same idempotency reference is already in the books (`odoo.py:401-418`); it refuses to write into a company the connection is not scoped to (`odoo.py:420-426`); it refuses to return a truncated read (`odoo.py:198-201`); and it verifies a created entry is still `draft` before reporting success (`odoo.py:435-442`). That is good design. It is also the design of code that has never met a live instance.

**The integrations schema exists without an inhabitant.** `integrations.integration_connections` (connection, credential reference) and `integrations.external_object_mappings` (local↔external id map) are exactly the tables a working integration layer needs. Both exist with forced RLS, both are mapped by no model, and both are written by nothing.

---

## 7. Actual Integration Data Flows

Only one of the four flows below can reach anything outside the process, and only when a key is configured. This section describes what the code does at this commit, not what the architecture intends.

### 7.1 Accounting: prepare → approve → record a posting reference

```
POST /journal-drafts (or an agent tool) → finance.service.build_journal_draft
  backend/app/modules/finance/service.py:29-91
  validates one-sided lines and debits == credits, writes journal_drafts + journal_draft_lines
        │
        ▼
POST /transaction-drafts/{id}/promote → finance.promotion.promote
  backend/app/modules/finance/promotion.py:160-231
  resolves an approved mapping rule for the exact key, checks the three account codes are in
  that client's chart, writes a DRAFT plus two lines, sets transaction_staging.journal_draft_id
  and status = promoted
        │  (nothing posts; posting is a separate, later approval)
        ▼
POST /journal-drafts/{id}/posting-confirmation  {external_posting_id, approval_request_id}
  backend/app/modules/reporting/router.py:379-422
  requires an approved approval request bound to this exact draft (payload_hash), then stores
  the reference a human typed and sets journal_status = "posted"
```

**Where it stops, precisely.** At `reporting/router.py:399`, `draft.external_posting_id = payload.external_posting_id` records a string a human supplied. **No adapter is called, no HTTP request leaves the process, and nothing verifies the reference exists in any accounting system.** A row marked `posted` means "a person told us this was posted", not "this was posted". `GET /journal-drafts/{id}/posting-confirmation` (`router.py:359-376`) computes a sha256 over the draft and its lines, so the claim is tamper-evident; tamper-evident is not verified. `journal_drafts` is a preparation record throughout, and `external_posting_id` is a manual annotation on it.

If the intended provider were Odoo, the code that would create a journal exists and is unreachable: `OdooAdapter.create_draft_journal` (`odoo.py:390-445`) creates a **draft** and refuses to post it; `registry.get()` raises `AdapterUnavailable` (HTTP 503) for every provider because `_ADAPTERS` is empty (`registry.py:42-49`); the only HTTP surface is `GET /integrations/accounting/adapters` and `POST /integrations/accounting/{provider}/verify` (`modules/integrations/router.py:20-45`); and nothing constructs an `OdooAdapter` outside a test.

### 7.2 Document → prepared transaction

```
POST /documents (multipart) → modules/documents/router.py → uploads.write_content
  bytes to the filesystem, sha256 into documents.checksum_sha256, storage_key local://…
        │
        ▼
finance.extraction.extract_to_drafts(provider=build_provider())
  backend/app/modules/finance/extraction.py:128-141, 151-256
  build_provider() returns None for the default setting "none" and RAISES for any other value,
  so the only provider that exists is StubExtractionProvider, used by tests
        │
        ▼
  TransactionStaging rows in status staged, each pointing at a document and an extraction
        │
        ▼
finance.classification.classify(provider=build_provider())
  classification.py:122-137 — "none" proposes nothing; any other value raises ValueError
```

**Stops at `build_provider()`.** There is no model-backed extractor and no model-backed classifier, by design: the seam is real, the provider is not. Stub output is marked in the row (`proposed_account_source = "stub:v0"`, evidence `{"stub": true}`) so it cannot later be read as a model's judgement. Nothing here is an external call.

### 7.3 Agent run with a model

```
POST /tasks/{id}/run → runner.run_task → client_from_environment()
  agent_runtime/runner.py:117-166 → client.py:125-132 (raises MissingApiKey when unset)
        → gateway.execute() per tool call (gateway.py:353-451): identity, permission, kill switch,
          JSON-schema validation, approval requirement, idempotency, audit event, then the handler
        → usage_records + cost_records written from the same response (agent_runtime/cost.py:65-75)
```

**Stops at `OPENAI_API_KEY`.** Without a key the run fails cleanly at the first model call; with a key the path is complete. No key exists in the repository and the live test is skipped. This is one of two outbound HTTP paths in the code; the other is OIDC JWKS retrieval, and neither was observed making a live request (7.5).

### 7.4 Workflow execution

```
task/workflow change + ops.outbox_events written in one transaction (outbox.emit, outbox.py:43-61)
  → publisher publishes to the queue → consumer claims the event id in ops.consumed_events
    (consumer.py:1-20, idempotent by primary key) → engine advances the run under a lease
    (workflow_runs.locked_by, lease_expires_at)
```

**Stops at the queue, and it is also not started for you.** With no `redis` package installed, `InlineQueue` delivers synchronously in-process (`queue.py:25-39`). The worker exists (`workflow_engine/worker.py`, `--once` and `--loop`), but `docker-compose.yml` defines only `db` and `api` — no worker service — so in the default deployment nothing runs the publish-and-consume pass at all; the repository's own gap analysis says as much (`docs/architecture/architecture-gap-analysis.md:198`: "The worker is a process someone starts ... not a daemon"). **Installing the `redis` package would not fix this, and neither would setting `REDIS_URL`:** the class publishes with `rpush` and has no consumption method, so the two together still give a queue that accepts messages and never delivers them (9.8). Nothing external is contacted; this is internal plumbing, listed here because it is the seam a real queue would occupy.

### 7.5 Outbound network calls: what is possible, what was observed

Revision 2 said the optional OpenAI call in 7.3 was the only outbound HTTP request the running service could make. That was wrong: **OIDC token verification can fetch a JWKS document over the network.**

- **OpenAI (7.3).** A real `httpx.post` to the chat-completions endpoint, taken only when `OPENAI_API_KEY` is set. **Code path: yes. Observed live call: none** (no key exists in the repository; the one live test is skipped).
- **OIDC JWKS.** `backend/app/modules/identity/provider.py:114-140`: when no `key_resolver` is injected, the provider builds `jwt.PyJWKClient(settings.oidc_jwks_url)` and resolves the signing key per token, which fetches the JWKS document from that URL. It is reached only when `AUTH_PROVIDER=oidc` and a bearer token is verified. **Code path: yes. Test: no test exercises it** — tests inject a resolver or assert the configuration guard (`backend/tests/test_deployment_guards.py`), and the provider's own docstring says `key_resolver` exists so tests need not fetch a JWKS document. **Observed live call: none**, because no OIDC provider is configured and none was contacted during this audit.
- **Accounting, banking, storage.** No outbound call is implemented at all: no ERPNext adapter, no Odoo transport, no bank provider, no object-store client (section 6).

So the accurate statement is: **two outbound paths exist in code — OpenAI chat completions and OIDC JWKS retrieval — and neither was observed making a live external request during this audit.** The distinction between a code path, a test that substitutes for the network, and an observed live call is kept deliberately, because only the last one would be evidence of a working integration.

**What no flow does:** no inbound webhook, no polling loop, no scheduled sync, and no credential for any accounting, banking or identity system. Every "integration" in section 6 is a seam, a stub, or a schema.

---

## 8. Tenant Isolation and Data Integrity

### 8.1 What is enforced, and verified as enforced

Row-level security is **forced on 46 of 77 tables**, each with one `tenant_isolation` policy, and every table that carries a `client_id` column is among the 46. The runtime role cannot bypass it when deployed as designed (2.3). The scope comes from the persisted user record, never from a header or request body (`backend/app/core/deps.py:19-34`). Application checks sit on top: `ensure_tenant_access` returns 404 rather than 403 so existence is not disclosed (`core/deps.py:94-103`).

Three pieces of evidence rather than assertion:

- `backend/tests/test_rls_coverage.py:40-47` walks the **live schema** (not a hard-coded list) and fails if a table with a tenant column lacks forced RLS. It passes.
- `backend/tests/test_tenant_isolation.py` exercises behavioural cases: cross-client document reads through an agent tool, cross-client task access, cross-client relationship creation, and tenant context leaking through connection pooling. They pass, running as the constrained role.
- The composite foreign keys in 4.3 make a cross-tenant child row impossible at the database for the commercial, document and workflow spines, independently of RLS.

Of everything in this audit, tenant isolation is the part I would defend most confidently. The gaps below are about what happens **around** it, not about the isolation predicate itself.

### 8.2 Gap: 18 tables carry a tenant column with no foreign key to `core.clients`

Rule: a table counts if none of its tenant columns carries a foreign key to `core.clients.id`. 45 tables carry a tenant column; **18 fail that test**, which confirms the reviewer's figure.

**14 direct-ownership gaps:** `finance.journal_drafts`, `finance.reconciliation_runs`, `finance.reporting_runs`, `finance.closing_periods`, `finance.transaction_staging`, `monitoring.usage_records`, `monitoring.cost_records`, `core.agent_session_metadata`, `ops.task_dependencies`, `ops.exceptions`, plus the four unmapped integration and knowledge tables (`integrations.integration_connections`, `integrations.external_object_mappings`, `knowledge.knowledge_documents`, `audit.tool_execution_logs`).

**4 that derive ownership through a composite foreign key to a parent:** `docs.document_extractions` and `docs.document_versions` (via `documents`), `finance.journal_draft_lines` (via `journal_drafts`), `finance.reconciliation_items` (via `reconciliation_runs`). These are weaker but not unanchored — with one caveat: `journal_drafts` and `reconciliation_runs` are themselves unanchored, so the chain terminates in a client id nothing checks.

**Why it matters.** RLS decides *who may see* a row. Nothing decides *whether the tenant exists*. A journal draft can carry a `client_id` that is not a client, and every child of it inherits that. A foreign key on the 14 mapped tables is a cheap fix; the four unmapped tables need models before they can have one.

**This count is not the same 18 as 4.4's.** This subsection counts tables whose tenant columns carry no foreign key to `core.clients`; 4.4 counts `client_id` columns with no foreign key. The two sets share 14 members and differ by four in each direction: the four composite-FK tables here are not in 4.4's list (their `client_id` is an FK column), and the four duplicate-tenant tables there are not in this list (their `tenant_id` is enforced). The duplicate-tenant case is 8.3.

### 8.3 Gap: duplicate tenant columns, one enforced and one not

Four tables carry both a `tenant_id` that has a foreign key to `core.clients` and a `client_id` that does not: `ops.approval_requests`, `ops.task_events`, `ops.workflow_steps` and `audit.audit_events`. What each writer actually does with the second column differs, and the difference matters more than the declaration:

- `audit.audit_events` writes **the same value into both** (`modules/audit/service.py:36`, `client_id=tenant_id`). The two cannot diverge, and the copy carries no information the row did not already have.
- `ops.approval_requests`, `ops.task_events` and `ops.workflow_steps` **never write `client_id` at all** (`approval_engine/service.py:74-101`, `tasks/router.py:115`, `workflow_engine/engine.py:169`). The column stays NULL on every row the current code inserts, so it is a declaration with no data behind it.

RLS does not read the duplicate: all four policies key on `tenant_id` (`pg_policies`, verified on the migrated database), while the finance and document policies key on `client_id`. So the unchecked copy is inert today, and would become wrong the first time a writer populated it from a different source than `tenant_id`. `core.departments` has the same shape for its head agent: `head_agent_code` with an enforced FK, `head_agent_role_id` with none, and the seed writes both (`shared/seed/bootstrap.py:266-273`).

### 8.4 Gap: enum discipline is uneven

74 CHECK constraints exist, so this is uneven rather than absent. Constrained: `transaction_status`, `support_requests.status`, `agent_sessions.status`, `system_controls`, the mapping-rule lifecycle. Free text: `ops.exceptions.status`, `journal_drafts.journal_status`, `reporting_runs.release_status`, `documents.processing_status`. `journal_drafts.journal_status` matters most: it is the column that carries the word "posted".

### 8.5 Gap: `documents.client_id` is `ON DELETE SET NULL`, and deleting a client whose document has children fails

Executed in a disposable database built from the chain, not inferred from the declared actions. Five independent client fixtures — C1 with no document, C2–C5 each with one — each delete attempted in its own transaction and rolled back:

| Case | Client's data | Result of `DELETE FROM core.clients` |
|---|---|---|
| A | no documents | **succeeds** |
| B | a document, no versions or extractions | **succeeds**; the document survives with `client_id` NULL |
| C | a document plus one version | **fails**, SQLSTATE `23503`, constraint `fk_document_version_same_client` |
| D | a document plus one extraction | **fails**, SQLSTATE `23503`, constraint `fk_document_extraction_same_client` |
| E | a document plus a version and an extraction | **fails**, SQLSTATE `23503` on `fk_document_version_same_client` |

The mechanism is the same ordering problem as 4.7, one level up. `documents.client_id` is `ON DELETE SET NULL`, so deleting the client issues an UPDATE of `documents.client_id` to NULL; the child's composite key `(client_id, document_id) → documents(client_id, id)` is `ON UPDATE NO ACTION`, so the update is rejected while any version or extraction still references the old key. PostgreSQL checks the update, not the delete, and refuses.

Two consequences, both stated as observed rather than intended:

1. **A client with a processed document cannot be deleted at all.** Any client whose document has ever had a version or an extraction is undeletable by `DELETE` until those children are removed first. Revision 3 said deleting a client orphans documents; that is true only in case B, where the document has no children.
2. **In case B the document is orphaned, not removed**: `client_id` NULL, visible to no tenant (RLS compares `client_id = tenant` against NULL) and visible only under corporate scope. Verified by reading the row under both scopes after the delete and before the rollback: corporate saw the document, tenant scope saw nothing.

The same table is on the other side of a defect: deleting a **document** is declared to cascade to `docs.document_versions` and `docs.document_extractions`, but the single-column `SET NULL` foreign key on each child fires first and the composite `CASCADE` never runs, so the children survive with `document_id` NULL (4.7, 9.12). A client-offboarding routine that removes documents first therefore leaves version and extraction rows behind, tenant-scoped but attached to nothing — and one that deletes the client first fails outright.

### 8.6 Gap: there is no access log in the database

`public.access_logs` exists, has forced RLS, is mapped by a model, and nothing writes it. If access logging is a control the architecture relies on, it is not being produced. The append-only audit trail that does exist is `audit.audit_events` (trigger `audit_events_append_only`, `0013_dbi001_audit_events.py:19-30`), which records business events, not reads.

### 8.7 Handled but fragile: the department/agent-role cycle

`departments.head_agent_role_id` ↔ `agent_roles.department_id`, plus a third path through `departments.head_agent_code` (a FK onto `agent_roles.agent_code`). The models create them with `use_alter` (`modules/organization/models.py:51-69`) so the cycle is deferred, and seeding has to insert departments, then roles, then bind heads (`bootstrap.py:254-273`). It works; it is fragile to reorder.

### 8.8 Uniqueness claims that only one side believes

The 51 soft findings include model-declared indexes the database lacks. Those are performance. The correctness direction — a unique constraint a model declares that the database does not enforce — is tested (`test_schema_matches_models.py:49-80`) and empty. The reverse — a unique constraint in the database that no model knows about — is invisible to the ORM but enforced anyway, which is safe but undocumented; the partial unique index in 5.6 is the one that matters.

---

## 9. Architectural Findings and Risks

Ordered by what would bite first. Each states what is wrong, what it affects, and what would settle it. One entry is out of severity order because it was added by revision 3: **9.12**, a schema defect proved by execution, ranks with 9.1 in practical consequence.

### 9.1 Bug, latent and untested: `get_chart_of_accounts` will raise `AttributeError` the first time it executes and returns a row

`backend/app/agent_runtime/gateway.py:171-189` builds its result by reading **three** attributes from each `ClientAccountingConfiguration` row: **`row.accounting_framework`**, **`row.chart_of_accounts_reference`** and **`row.functional_currency`**. Revision 2 named only the first two.

- **All three columns exist in the database.** They are part of the 11 unmapped columns on `core.client_accounting_configurations` (5.3).
- **None of the three is mapped by the model.** `ClientAccountingConfiguration` (`backend/app/modules/engagements/models.py:104-116`) maps `accounting_system`, `external_entity_reference`, `base_currency`, `fiscal_year_start_month` and `status`. `base_currency` is the closest thing to `functional_currency` and is not the same attribute, so the tool would fail on the first row even for a client whose configuration is complete.
- **The exact condition for the failure.** The handler must actually execute (it must pass the permission, kill-switch, schema and approval gates in `gateway.execute`, `gateway.py:353-451`) **and** its query must return at least one `ClientAccountingConfiguration` row for the client. The query is `select(...).where(client_id == ctx.client_id)`; with no rows the list comprehension never evaluates an attribute and the tool returns an empty `configurations` list successfully. So the tool is not always broken — it is broken for every client that has an accounting configuration, which is the case that matters.
- **The exception escapes.** `gateway.execute` catches `ToolError` and `DomainError` (`gateway.py:438-451`) and nothing else. `AttributeError` is neither, so it propagates out of the tool call and kills the run instead of returning a structured failure to the model. The audit event for the tool is written only on the success path (`gateway.py:425-436`), so a failed call also leaves no `tool.<name>.failed` record.
- **No test reaches the success path.** The only test that names the tool asserts it is blocked by permissions before the handler runs (`backend/tests/test_agent_runtime.py:160-171`). `get_chart_of_accounts` also appears in the Odoo adapter and its tests (`app/integrations/accounting/odoo.py:297`, `tests/test_integration_adapters.py:21-33`), which exercise a different method with the same name and never touch the gateway handler. The suite is therefore green over a code path that cannot execute.

**Remediation directions, without choosing one** (each is defensible and the repository does not settle which is intended):

1. **Map the three columns in the model.** They exist in the database, so the schema was built to hold them; the drift would shrink by three and the tool would read what the blueprint specifies.
2. **Read the attributes the model actually has** (`accounting_system`, `external_entity_reference`, `base_currency`), accepting that the tool then reports different facts than the database columns of the same name suggest.
3. **Map the columns and rename the tool's output keys** to match the blueprint, if `accounting_framework` and `functional_currency` are the terms the product should use.

Whichever is chosen, two things should change with it: the handler should raise a `ToolError` rather than an `AttributeError` when a field is absent, and a test should execute the handler with one configuration row so the success path is covered.

### 9.2 The accounting integration is a shape with no provider, and the accepted target has no adapter

There is an Odoo adapter that has never run, an empty registry, no transport, no credential, no secret store, and no ERPNext code of any kind (section 6). Under the accepted architecture (section 10) ERPNext is the system of record, so what is missing is not a decision but a provider: an adapter, a transport, a credential path, provisioning for a Site and database per customer, and a call path from the promotion and posting flow. Until then every finance workflow above the draft is a rehearsal. This is the largest implementation gap in the audit; it is **not** an open decision, and section 10 records it as settled.

### 9.3 The drift is real, and the tool that detects it is not part of any gate

`backend/scripts/schema_drift.py` exits 1 at this commit with 56 hard findings (5.3). The suite passes because it checks only the harmless direction (5.4). The concrete consequence is already live: 46 columns the ORM cannot see, one of which produced 9.1. Either the drift is closed or the tool is wired into a check that fails a merge — and since Actions is disabled, that check currently has nowhere to run.

### 9.4 62 references have no database-level guard, including every tenant anchor outside the core spine

The 18 tenant columns in 8.2 and the 62 logical references in 4.4 mean the database enforces the commercial, document and workflow spines and leaves the finance, monitoring and session layers to application discipline. The 62 are not 62 live links: 38 are written by code and 24 are declared but never written, and only three of the 38 are checked against their target before insert (4.4). The highest-value individual fixes: a FK from `finance.journal_drafts.client_id` and `finance.transaction_staging.client_id` (they are the roots of the finance spine), and a composite FK from `engagements.entity_id` to `client_entities (client_id, id)` — no code writes that column today, so the exposure is latent, but nothing would stop a writer from doing it.

### 9.5 Five modelled tables are dead and ten have no model

`finance.closing_periods`, `ops.task_handoffs`, `public.access_logs`, `public.agent_prompts`, `public.agent_tool_profiles` are declared and never read or written; the ten in 3.10 have no model at all. Period close in particular has a table and no code path, so a status report that says period close is "supported at the database level" is describing a table, not a capability.

### 9.6 No access trail is produced

See 8.6. This is a control gap rather than a defect: the table exists and the code that would write it does not.

### 9.7 `0004_task_workflow_engine` creates its tables from live ORM metadata

See 5.5, item 1. Low urgency now, high confusion later, and it undermines the premise that the chain is a frozen record.

### 9.8 The queue publishes but never consumes, and the default deployment never starts a worker

Three separate defects, in `backend/app/workflow_engine/` and the deployment:

1. **The dependency is missing.** `redis` is in neither `backend/requirements.txt` nor `backend/requirements-dev.txt`, so `RedisQueue.__init__` raises `ImportError`, which `get_queue()` catches and turns into a warning before falling back to `InlineQueue` (`queue.py:56-68`).
2. **There is no consumption path.** `RedisQueue` implements only `publish` (an `rpush`) and its docstring says workers "block on it with BRPOP", but no BRPOP exists. `consumer.register()` looks for `subscribe` through `getattr` and, finding none on `RedisQueue`, attaches nothing (`consumer.py:139-149`). A deployment that installs `redis` and sets `REDIS_URL` therefore gets a queue that accepts messages and never delivers them — silently, because the missing attribute is never an error.
3. **No worker runs by default.** `docker-compose.yml` defines only `db` and `api`; the worker is a command someone types (`python -m app.workflow_engine.worker --once|--loop`). `backend/app/workflow_engine/worker.py:1-30` and `docs/architecture/architecture-gap-analysis.md:198` both say so plainly.

**Installing the missing package is not sufficient, and neither is setting `REDIS_URL`.** Getting a working cross-process queue needs the dependency, a consumption method on the queue class (or a worker that BRPOPs the topic directly), and a process that runs it. Until then the outbox is delivered in-process and only when something calls the worker.

### 9.9 The OpenAI Agents SDK is not on the production path

`backend/app/agent_runtime/sdk.py` is imported **only** by `backend/tests/test_agents_sdk.py`. The production runner is `agent_runtime/runner.py` calling `agent_runtime/client.py`. Any description of the agent runtime as "built on the OpenAI Agents SDK" describes a tested module that nothing in the serving path uses.

### 9.10 Thirteen tables live in `public` because `search_path` starts there

See 5.2. Works today; depends on a connection option set in two places; silently resolves different tables for any connection that omits it.

### 9.11 Two claims in the repository's own documents are weaker than they read

- `backend/tests/test_schema_matches_models.py:5-7` says the dangerous drift direction "is empty now". True for the direction the test checks; false for the direction the script checks (9.3).
- `backend/tests/test_odoo_adapter.py:1-8` is honest that nothing contacts Odoo, but "28 tests" next to an adapter invites the reading that the integration is tested. What is tested is the adapter's request shape against a recording stub.
- `docs/architecture/architecture-gap-analysis.md` documents several of the gaps above; I verified its claims against code rather than repeating them, and it is broadly accurate.

### 9.12 Schema behaviour defects: declared delete actions that do not happen, one orphan, and a client deletion that fails

Found by executing the deletes in a disposable database (4.7), not by reading the schema.

- **`core.engagements → core.contracts` (composite `SET NULL`) cannot complete.** `engagements.client_id` is `NOT NULL`, so PostgreSQL rejects the delete of a referenced contract with `NotNullViolation`. A contract is undeletable while any engagement references it. Declared intent: detach. Actual behaviour: block.
- **`docs.document_versions` and `docs.document_extractions` (`CASCADE` + `SET NULL` on the same parent) cascade nothing.** The single-column `SET NULL` nulls `document_id` first, the composite key stops matching under `MATCH SIMPLE`, and the `CASCADE` never fires. Deleting a document leaves both children behind with `document_id` NULL — orphaned rows that stay tenant-scoped but belong to no document.
- **A client with a processed document cannot be deleted.** `DELETE FROM core.clients` fails with SQLSTATE `23503` on `fk_document_version_same_client` or `fk_document_extraction_same_client` as soon as the client's document has a version or an extraction (cases C3–C5 in 4.7). The `ON DELETE SET NULL` on `documents.client_id` turns the delete into an UPDATE of a key column that the child's composite `ON UPDATE NO ACTION` key refuses. A client whose document has no children does delete, and leaves that document with `client_id` NULL (case C2). Any offboarding procedure that starts with the client row will fail for exactly the clients that have been used most.
- **`ops.tasks → ops.workflow_runs` (composite `SET NULL`)** happens to leave the tenant column intact for the same ordering reason, which is the outcome one would want, arrived at by accident.

**One schema defect of a different kind, found while classifying the references (4.4).** `core.contracts.contract_document_id` is `uuid` in the database and `String(300)` in the model and the API schema (`modules/engagements/models.py:48`, `clients/schemas.py:128`). A text reference fails at the database with SQLSTATE `22P02`; a UUID is stored with nothing checking that a document has it. Neither drift checker compares column types (5.4), so this disagreement is reported nowhere.

These are reported, not fixed: no migration, model or test was touched (section 11). They matter because a data-retention or client-offboarding routine that deletes a client's documents will silently leave versions and extractions behind, one that deletes contracts will fail at the first engagement, and one that deletes the client first will fail on any client with a processed document.

---

## 10. Founder Decisions and Accepted Architectural Constraints

This section records decisions that are **settled**, and keeps them separate from what is currently implemented (section 6, section 7) and from what is missing (section 9). Nothing here is reopened by this audit.

### 10.1 Accepted target architecture

1. **ERPNext is the target system of record for each customer.** Self-hosted. **One Site and one database per customer.** Multiple legal companies may exist **within** one Site.
2. **The platform is an operational control plane, not a competing ledger.** It prepares, validates, routes, approves, evidences and reports. It does not become the book of record, and it must not present itself as one.
3. **`journal_drafts` are preparation records.** They hold what was extracted, mapped and balanced, awaiting a decision. They are not a ledger, not a posting, and not evidence that anything reached a ledger.
4. **A manually recorded `external_posting_id` is not verified external posting.** The application records what a human says happened (7.1). The design is deliberate: posting is an approved, human-attested act today. It is never to be described, in product copy or in status reporting, as the platform having posted to a ledger.
5. **Odoo is an existing but unconnected adapter.** It is not the chosen replacement, and its presence in the tree is not evidence of a decision in its favour. Under the accepted architecture it is either a secondary provider for clients who use Odoo, or dead code to be retired — an engineering call, not an architectural one.

### 10.2 Two tenancy planes, both true, in different places

- **Today, in this codebase:** one shared database, one set of schemas, RLS per tenant, `core.clients.id` as the tenant (2.5). There is no database-per-tenant and no schema-per-tenant in the application.
- **In the accepted target:** one ERPNext Site and database per customer, with legal companies inside a Site.

These are not contradictory, because they describe different planes: the control plane keeps one operational database with row-level isolation, and the system of record is provisioned per customer. What follows is that **"one database per customer" must never be used to describe the current application**, and equally that the current shared database is not a deviation from the target. Any document that conflates the two planes is wrong in one direction or the other.

### 10.3 What the decisions settle, and what they do not

**Settled by them:** the direction of the accounting integration (build toward ERPNext, not toward Odoo); the meaning of `journal_drafts` and `external_posting_id`; the fact that the platform is not a ledger; the shape of the eventual provisioning model.

**Not settled, and outside this audit's authority:**

1. **Where per-client credentials live** before a secret store exists. Today: environment variables only (6, item 11). This is a prerequisite for any ERPNext connection, since each customer Site needs its own credential.
2. **Whether the platform must ever write to ERPNext itself**, or whether human-attested posting remains the mechanism for the first customers. The current code says the latter, deliberately; the target architecture implies the former eventually.
3. **Whether PostgreSQL 19 is a hard requirement for the first client**, or 16 is acceptable with 19 deferred. Everything proven here is 16.2.
4. **Whether the drift inventory is closed or accepted and documented.** If accepted, the 46 unmapped columns need a named owner, because one of them already produced 9.1.
5. **Which extraction and classification provider is intended** for real documents (7.2). The seam exists; the provider does not.
6. **What the production queue is.** Installing Redis does not make the current code work, and the default deployment starts no worker at all (9.8).
7. **Which way to repair the composite foreign keys** now that their behaviour is known: drop the redundant single-column keys so the composite action governs, make the composite columns nullable so `SET NULL` can complete, or replace the two `SET NULL` composites with `RESTRICT` and accept that contracts cannot be deleted while engagements exist (4.7, 9.12). Each changes what deletion means for client offboarding, so it is the founder's call, not an implementation detail. The same decision now covers client deletion itself: today a client whose document has a version or an extraction cannot be deleted at all, so "can a client be deleted?" has to be answered before the constraint repair is chosen (4.7, 8.5).

These are engineering decisions with cost attached, not questions about the architecture above them.

---

## 11. Audit Limitations

Stated plainly, so the report is not read as stronger than it is.

1. **No external system was contacted.** No credential exists for any provider, and the adapters have no transport implementation. Every integration finding is a finding about code, not about a live connection.
2. **No CI observation.** GitHub Actions is disabled repo-wide and the workflow is `workflow_dispatch`-only, so I could not observe a CI run, and no criterion phrased as "CI passes" is evaluated here.
3. **Suite run on Python 3.10 against PostgreSQL 16.2**, not the CI-pinned 3.12. The result (`565 passed, 1 skipped`) is indicative, not the CI-identical run.
4. **PostgreSQL 19 is unverified.** The code targets 19 and warns rather than gates; everything proven here is 16.2. No claim depends on 19 behaviour.
5. **The catalog is a local build from this commit**, not a production database. It shows what the migrations create, which is the correct subject for a schema audit, but it says nothing about any deployed instance's state.
6. **Both drift checkers have blind spots** (5.4). Column types, foreign keys, CHECK definitions, RLS policies and triggers are compared by neither. Where those matter in this report — section 4 in particular — the finding comes from reading the catalog directly.
7. **Usage classification is grep-based.** "Verified use", "test-only" and "unused" reflect references in `backend/app`, `backend/tests` and scripts. Dynamically constructed table names, reflection, or use through raw SQL in a string would be missed. I found no evidence of reflection over these tables, but I did not prove its absence.
8. **Appendix A is machine-derived** from the catalog and joined to model names and usage classes. The constraint, index, RLS and trigger facts are exact; the "usage" line and the "ORM model" line carry the limits in item 7.
9. **No claim is made about the unmerged branches.** Where a branch appears to address a finding, that is noted as a possibility, not as the state of main.
10. **This audit did not evaluate product correctness, business logic accuracy, security beyond the database and authorisation layer described, or performance.** It evaluates structure, configuration, integration reality, isolation and consistency.
11. **No external identity-provider request was made.** The OIDC JWKS path in 7.5 is a code path; tests substitute a key resolver, and no provider was configured or contacted.
12. **The delete-behaviour checks used synthetic rows in a disposable database**, not a copy of any real data, and they exercise the constraints only: they do not prove what the application would do with the resulting state (for example, how a promotion run behaves against an orphaned extraction).
13. **What was actually executed for this revision**, so no claim of "tests pass" is taken on trust: the full Alembic chain from empty on PostgreSQL 16.2, to head `0038_agent_instance_tenant`, five times — once for the catalog dump, once for the drift script, once for the reference probes, and once for each version of the client-deletion harness; `backend/scripts/schema_drift.py` against a database built from that chain, exit code 1, `tables modelled: 67, tables in the migrated database: 77, hard findings: 56, soft findings: 51, verdict: DRIFT`; the composite delete checks in 4.7 (cases A–D) and the client-deletion checks (C1–C5), all in disposable databases; the five reference probes in 4.4 and 8.5; and the repository's test suite, re-run for this revision: `565 passed, 1 skipped` in 44.20s on Python 3.10 against PostgreSQL 16.2. The skip is `tests/test_agent_runtime_live.py`, which needs `OPENAI_API_KEY`. CI was not run and could not be: Actions is disabled and the workflow is `workflow_dispatch`-only. The consistency pass that followed re-read the writers and the validation paths quoted in 4.4 and corrected arithmetic and wording only; it executed no new database work and ran neither the suite nor the drift script, so every execution figure above still comes from the run described here. The first version of the client-deletion harness rolled its fixture back together with the case, so its post-rollback readings proved nothing; the cases were rebuilt with the fixtures committed first and every result quoted in 4.7 and 8.5 is from the rebuild, which reproduced the same failures.
14. The bash output pipeline strips literal [m sequences; use the Read tool for precise content.
15. **The 62 "written" verdicts come from reading the inserting code path** — the constructor call or attribute assignment that creates the row — not from counting occurrences of a column name. A value written through raw SQL, reflection or a dynamically built statement would be missed; the search for such a path found none, but its absence was not proven.
---

## 12. Appendix A — Complete Database Constraint and Index Inventory


Every application table in the migrated database at `fc61ad75`, in schema order. All constraint, index, RLS and trigger facts come from the live PostgreSQL catalog of a database built by applying the full migration chain (`alembic upgrade head` -> `0038_agent_instance_tenant`) on PostgreSQL 16.2, inspected with SQLAlchemy's `inspect()` plus direct queries against `pg_constraint`, `pg_indexes`, `pg_policies`, `pg_class` and `pg_trigger`. ORM model names come from the repository's model modules; usage comes from grepping application, script and test sources. `FK->` gives source columns, target and ON DELETE. Where a table has no index beyond its primary key, it says so.

#### `audit.audit_events`

- **ORM model:** AuditEvent
- **Usage:** Read/written in app (3 call sites)
- **Primary key:** (id) — type UUID
- **Tenant / ownership columns:** client_id, tenant_id, entity_id
- **Row level security:** ENABLED, FORCED
  - policy `tenant_isolation` (ALL) USING `((COALESCE(current_setting('app.corporate_scope'::text, true), 'off'::text) = 'on'::text) OR (tenant_id = (NULLIF(current_setting('app.tenant_id'::text, true), ''::text))::uuid))` WITH CHECK `((COALESCE(current_setting('app.corporate_scope'::text, true), 'off'::text) = 'on'::text) OR (tenant_id = (NULLIF(current_setting('app.tenant_id'::text, true), ''::text))::uuid))`
- **Foreign keys:**
  - `audit_events_tenant_id_fkey`: (tenant_id) -> `core.clients` (id) ON DELETE CASCADE
- **Unique constraints:** none
- **Unique indexes:** none
- **Non-unique indexes:** `ix_audit_events_event_type` (event_type); `ix_audit_events_tenant_id` (tenant_id)
- **CHECK constraints:** none
- **Triggers:** `audit_events_append_only`

#### `audit.tool_execution_logs`

- **ORM model:** No ORM model
- **Usage:** Unused (no reference outside its migration)
- **Primary key:** (id) — type UUID
- **Tenant / ownership columns:** client_id
- **Row level security:** ENABLED, FORCED
  - policy `tenant_isolation` (ALL) USING `((COALESCE(current_setting('app.corporate_scope'::text, true), 'off'::text) = 'on'::text) OR (client_id = (NULLIF(current_setting('app.tenant_id'::text, true), ''::text))::uuid))` WITH CHECK `((COALESCE(current_setting('app.corporate_scope'::text, true), 'off'::text) = 'on'::text) OR (client_id = (NULLIF(current_setting('app.tenant_id'::text, true), ''::text))::uuid))`
- **Foreign keys:** none
- **Unique constraints:** none
- **Unique indexes:** none
- **Non-unique indexes:** none beyond the primary key
- **CHECK constraints:** none

#### `core.agent_evaluations`

- **ORM model:** No ORM model
- **Usage:** Unused (no reference outside its migration)
- **Primary key:** (id) — type UUID
- **Tenant / ownership columns:** none (corporate or none)
- **Row level security:** not enabled, not forced
  - no policy
- **Foreign keys:**
  - `fk_agent_evaluations_agent_role_id`: (agent_role_id) -> `core.agent_roles` (id) ON DELETE SET NULL
  - `fk_agent_evaluations_agent_version_id`: (agent_version_id) -> `core.agent_versions` (id) ON DELETE SET NULL
- **Unique constraints:** none
- **Unique indexes:** none
- **Non-unique indexes:** none beyond the primary key
- **CHECK constraints:** none

#### `core.agent_instances`

- **ORM model:** AgentInstance
- **Usage:** Read/written in app (19 call sites)
- **Primary key:** (id) — type UUID
- **Tenant / ownership columns:** client_id
- **Row level security:** ENABLED, FORCED
  - policy `tenant_isolation` (ALL) USING `((COALESCE(current_setting('app.corporate_scope'::text, true), 'off'::text) = 'on'::text) OR (client_id = (NULLIF(current_setting('app.tenant_id'::text, true), ''::text))::uuid))` WITH CHECK `((COALESCE(current_setting('app.corporate_scope'::text, true), 'off'::text) = 'on'::text) OR (client_id = (NULLIF(current_setting('app.tenant_id'::text, true), ''::text))::uuid))`
- **Foreign keys:**
  - `agent_instances_agent_role_id_fkey`: (agent_role_id) -> `core.agent_roles` (id) ON DELETE CASCADE
  - `agent_instances_agent_version_id_fkey`: (agent_version_id) -> `core.agent_versions` (id) ON DELETE SET NULL
  - `agent_instances_tenant_id_fkey`: (client_id) -> `core.clients` (id) ON DELETE CASCADE
- **Unique constraints:** none
- **Unique indexes:** `uq_agent_instance_name` (agent_role_id, client_id, instance_name)
- **Non-unique indexes:** `ix_agent_instances_agent_role_id` (agent_role_id); `ix_agent_instances_client_id` (client_id); `ix_agent_instances_tenant_id` (client_id)
- **CHECK constraints:** `ck_agent_instances_status_values` CHECK (((status)::text = ANY ((ARRAY['proposed'::character varying, 'development'::character varying, 'testing'::character varying, 'pilot'::character varying, 'active'::character varying, 'suspended'::character varying, 'retired'::character varying])::text[])))

#### `core.agent_roles`

- **ORM model:** AgentRole
- **Usage:** Read/written in app (49 call sites)
- **Primary key:** (id) — type UUID
- **Tenant / ownership columns:** none (corporate or none)
- **Row level security:** not enabled, not forced
  - no policy
- **Foreign keys:**
  - `agent_roles_department_id_fkey`: (department_id) -> `core.departments` (id) ON DELETE RESTRICT
  - `agent_roles_reports_to_role_id_fkey`: (manager_role_id) -> `core.agent_roles` (id) ON DELETE SET NULL
  - `fk_agent_roles_position`: (position_id) -> `public.positions` (id) ON DELETE SET NULL
- **Unique constraints:** none
- **Unique indexes:** `ix_agent_roles_code` (agent_code)
- **Non-unique indexes:** `ix_agent_roles_created_at` (created_at); `ix_agent_roles_department_id` (department_id); `ix_agent_roles_position_id` (position_id)
- **CHECK constraints:** `ck_agent_roles_role_status_values` CHECK (((role_status)::text = ANY ((ARRAY['proposed'::character varying, 'development'::character varying, 'testing'::character varying, 'pilot'::character varying, 'active'::character varying, 'suspended'::character varying, 'retired'::character varying])::text[])))

#### `core.agent_session_metadata`

- **ORM model:** AgentSessionMetadata
- **Usage:** Read/written in app (4 call sites)
- **Primary key:** (session_id) — type UUID
- **Tenant / ownership columns:** client_id
- **Row level security:** ENABLED, FORCED
  - policy `tenant_isolation` (ALL) USING `((COALESCE(current_setting('app.corporate_scope'::text, true), 'off'::text) = 'on'::text) OR (client_id = (NULLIF(current_setting('app.tenant_id'::text, true), ''::text))::uuid))` WITH CHECK `((COALESCE(current_setting('app.corporate_scope'::text, true), 'off'::text) = 'on'::text) OR (client_id = (NULLIF(current_setting('app.tenant_id'::text, true), ''::text))::uuid))`
- **Foreign keys:**
  - `agent_session_metadata_session_id_fkey`: (session_id) -> `core.agent_sessions` (id) ON DELETE CASCADE
- **Unique constraints:** none
- **Unique indexes:** none
- **Non-unique indexes:** `ix_core_agent_session_metadata_client_id` (client_id); `ix_core_agent_session_metadata_expires_at` (expires_at)
- **CHECK constraints:** `ck_session_metadata_cost` CHECK (((cost_amount IS NULL) OR (cost_amount >= (0)::numeric))); `ck_session_metadata_tokens` CHECK (((total_tokens IS NULL) OR (total_tokens >= 0)))

#### `core.agent_session_turns`

- **ORM model:** AgentSessionTurn
- **Usage:** Read/written in app (21 call sites)
- **Primary key:** (id) — type UUID
- **Tenant / ownership columns:** none (corporate or none)
- **Row level security:** ENABLED, FORCED
  - policy `tenant_isolation` (ALL) USING `(EXISTS ( SELECT 1
   FROM core.agent_sessions s
  WHERE ((s.id = agent_session_turns.session_id) AND ((COALESCE(current_setting('app.corporate_scope'::text, true), 'off'::text) = 'on'::text) OR (s.client_id = (NULLIF(current_setting('app.tenant_id'::text, true), ''::text))::uuid)))))` WITH CHECK `(EXISTS ( SELECT 1
   FROM core.agent_sessions s
  WHERE ((s.id = agent_session_turns.session_id) AND ((COALESCE(current_setting('app.corporate_scope'::text, true), 'off'::text) = 'on'::text) OR (s.client_id = (NULLIF(current_setting('app.tenant_id'::text, true), ''::text))::uuid)))))`
- **Foreign keys:**
  - `agent_session_turns_session_id_fkey`: (session_id) -> `core.agent_sessions` (id) ON DELETE CASCADE
- **Unique constraints:** `uq_agent_session_turn_sequence` (session_id, sequence)
- **Unique indexes:** `uq_agent_session_turn_sequence` (session_id, sequence)
- **Non-unique indexes:** `ix_core_agent_session_turns_session_id` (session_id)
- **CHECK constraints:** `ck_agent_session_turn_content_or_ref` CHECK (((content IS NULL) <> (content_ref IS NULL))); `ck_agent_session_turn_sequence` CHECK ((sequence >= 1)); `ck_agent_session_turn_speaker` CHECK (((speaker)::text = ANY ((ARRAY['agent'::character varying, 'user'::character varying, 'system'::character varying, 'tool'::character varying])::text[])))

#### `core.agent_sessions`

- **ORM model:** AgentSession
- **Usage:** Read/written in app (23 call sites)
- **Primary key:** (id) — type UUID
- **Tenant / ownership columns:** client_id
- **Row level security:** ENABLED, FORCED
  - policy `tenant_isolation` (ALL) USING `((COALESCE(current_setting('app.corporate_scope'::text, true), 'off'::text) = 'on'::text) OR (client_id = (NULLIF(current_setting('app.tenant_id'::text, true), ''::text))::uuid))` WITH CHECK `((COALESCE(current_setting('app.corporate_scope'::text, true), 'off'::text) = 'on'::text) OR (client_id = (NULLIF(current_setting('app.tenant_id'::text, true), ''::text))::uuid))`
- **Foreign keys:**
  - `agent_sessions_agent_instance_id_fkey`: (agent_instance_id) -> `core.agent_instances` (id) ON DELETE SET NULL
  - `agent_sessions_agent_role_id_fkey`: (agent_role_id) -> `core.agent_roles` (id) ON DELETE CASCADE
  - `agent_sessions_agent_version_id_fkey`: (agent_version_id) -> `core.agent_versions` (id) ON DELETE SET NULL
  - `agent_sessions_client_id_fkey`: (client_id) -> `core.clients` (id) ON DELETE CASCADE
- **Unique constraints:** none
- **Unique indexes:** none
- **Non-unique indexes:** `ix_core_agent_sessions_agent_role_id` (agent_role_id); `ix_core_agent_sessions_client_id` (client_id); `ix_core_agent_sessions_task_id` (task_id); `ix_core_agent_sessions_workflow_run_id` (workflow_run_id)
- **CHECK constraints:** `ck_agent_session_closed_at` CHECK (((((status)::text = 'open'::text) AND (closed_at IS NULL)) OR (((status)::text = 'closed'::text) AND (closed_at IS NOT NULL)))); `ck_agent_session_context_turn_limit` CHECK ((context_turn_limit >= 0)); `ck_agent_session_status` CHECK (((status)::text = ANY ((ARRAY['open'::character varying, 'closed'::character varying])::text[]))); `ck_agent_session_turn_count` CHECK ((turn_count >= 0))

#### `core.agent_versions`

- **ORM model:** AgentVersion
- **Usage:** Read/written in app (26 call sites)
- **Primary key:** (id) — type UUID
- **Tenant / ownership columns:** none (corporate or none)
- **Row level security:** not enabled, not forced
  - no policy
- **Foreign keys:**
  - `agent_versions_agent_role_id_fkey`: (agent_role_id) -> `core.agent_roles` (id) ON DELETE CASCADE
- **Unique constraints:** `uq_agent_version_number` (agent_role_id, version_number)
- **Unique indexes:** `uq_agent_version_number` (agent_role_id, version_number)
- **Non-unique indexes:** `ix_agent_versions_agent_role_id` (agent_role_id)
- **CHECK constraints:** none

#### `core.client_accounting_configurations`

- **ORM model:** ClientAccountingConfiguration
- **Usage:** Read/written in app (9 call sites)
- **Primary key:** (id) — type UUID
- **Tenant / ownership columns:** client_id, tenant_id, entity_id
- **Row level security:** ENABLED, FORCED
  - policy `tenant_isolation` (ALL) USING `((COALESCE(current_setting('app.corporate_scope'::text, true), 'off'::text) = 'on'::text) OR (tenant_id = (NULLIF(current_setting('app.tenant_id'::text, true), ''::text))::uuid))` WITH CHECK `((COALESCE(current_setting('app.corporate_scope'::text, true), 'off'::text) = 'on'::text) OR (tenant_id = (NULLIF(current_setting('app.tenant_id'::text, true), ''::text))::uuid))`
- **Foreign keys:**
  - `client_accounting_configurations_client_id_fkey`: (client_id) -> `core.clients` (id) ON DELETE CASCADE
  - `client_accounting_configurations_tenant_id_fkey`: (tenant_id) -> `core.clients` (id) ON DELETE CASCADE
- **Unique constraints:** none
- **Unique indexes:** none
- **Non-unique indexes:** `ix_client_accounting_configurations_client_id` (client_id); `ix_client_accounting_configurations_external_entity_reference` (external_entity_reference); `ix_client_accounting_configurations_tenant_id` (tenant_id)
- **CHECK constraints:** none

#### `core.client_entities`

- **ORM model:** ClientEntity
- **Usage:** Read/written in app (7 call sites)
- **Primary key:** (id) — type UUID
- **Tenant / ownership columns:** client_id, tenant_id
- **Row level security:** ENABLED, FORCED
  - policy `tenant_isolation` (ALL) USING `((COALESCE(current_setting('app.corporate_scope'::text, true), 'off'::text) = 'on'::text) OR (tenant_id = (NULLIF(current_setting('app.tenant_id'::text, true), ''::text))::uuid))` WITH CHECK `((COALESCE(current_setting('app.corporate_scope'::text, true), 'off'::text) = 'on'::text) OR (tenant_id = (NULLIF(current_setting('app.tenant_id'::text, true), ''::text))::uuid))`
- **Foreign keys:**
  - `client_entities_client_id_fkey`: (client_id) -> `core.clients` (id) ON DELETE CASCADE
  - `client_entities_tenant_id_fkey`: (tenant_id) -> `core.clients` (id) ON DELETE CASCADE
- **Unique constraints:** none
- **Unique indexes:** `uq_client_entities_client_id_id` (client_id, id)
- **Non-unique indexes:** `ix_client_entities_client_id` (client_id); `ix_client_entities_tenant_id` (tenant_id)
- **CHECK constraints:** `ck_client_entities_fiscal_day` CHECK (((fiscal_year_end_day >= 1) AND (fiscal_year_end_day <= 31))); `ck_client_entities_fiscal_month` CHECK (((fiscal_year_end_month >= 1) AND (fiscal_year_end_month <= 12)))

#### `core.clients`

- **ORM model:** Client
- **Usage:** Read/written in app (36 call sites)
- **Primary key:** (id) — type UUID
- **Tenant / ownership columns:** none (corporate or none)
- **Row level security:** ENABLED, FORCED
  - policy `tenant_isolation` (ALL) USING `((COALESCE(current_setting('app.corporate_scope'::text, true), 'off'::text) = 'on'::text) OR (id = (NULLIF(current_setting('app.tenant_id'::text, true), ''::text))::uuid))` WITH CHECK `((COALESCE(current_setting('app.corporate_scope'::text, true), 'off'::text) = 'on'::text) OR (id = (NULLIF(current_setting('app.tenant_id'::text, true), ''::text))::uuid))`
- **Foreign keys:**
  - `clients_organization_id_fkey`: (organization_id) -> `core.organizations` (id) ON DELETE RESTRICT
- **Unique constraints:** `clients_code_key` (client_code)
- **Unique indexes:** `clients_code_key` (client_code)
- **Non-unique indexes:** `ix_clients_created_at` (created_at); `ix_clients_organization_id` (organization_id)
- **CHECK constraints:** `ck_clients_status_values` CHECK (((status)::text = ANY ((ARRAY['prospect'::character varying, 'qualified'::character varying, 'proposal'::character varying, 'contract_pending'::character varying, 'onboarding'::character varying, 'active'::character varying, 'suspended'::character varying, 'offboarding'::character varying, 'archived'::character varying])::text[])))

#### `core.contracts`

- **ORM model:** Contract
- **Usage:** Read/written in app (6 call sites)
- **Primary key:** (id) — type UUID
- **Tenant / ownership columns:** client_id, tenant_id
- **Row level security:** ENABLED, FORCED
  - policy `tenant_isolation` (ALL) USING `((COALESCE(current_setting('app.corporate_scope'::text, true), 'off'::text) = 'on'::text) OR (tenant_id = (NULLIF(current_setting('app.tenant_id'::text, true), ''::text))::uuid))` WITH CHECK `((COALESCE(current_setting('app.corporate_scope'::text, true), 'off'::text) = 'on'::text) OR (tenant_id = (NULLIF(current_setting('app.tenant_id'::text, true), ''::text))::uuid))`
- **Foreign keys:**
  - `contracts_client_id_fkey`: (client_id) -> `core.clients` (id) ON DELETE CASCADE
  - `contracts_tenant_id_fkey`: (tenant_id) -> `core.clients` (id) ON DELETE CASCADE
- **Unique constraints:** `uq_contract_client_id_id` (client_id, id)
- **Unique indexes:** `uq_contract_client_id_id` (client_id, id)
- **Non-unique indexes:** `ix_contracts_client_id` (client_id); `ix_contracts_tenant_id` (tenant_id)
- **CHECK constraints:** `ck_contracts_dates` CHECK (((end_date IS NULL) OR (end_date >= start_date))); `ck_contracts_monthly_fee` CHECK ((monthly_fee >= (0)::numeric))

#### `core.departments`

- **ORM model:** Department
- **Usage:** Read/written in app (30 call sites)
- **Primary key:** (id) — type UUID
- **Tenant / ownership columns:** none (corporate or none)
- **Row level security:** not enabled, not forced
  - no policy
- **Foreign keys:**
  - `departments_organization_id_fkey`: (organization_id) -> `core.organizations` (id) ON DELETE CASCADE
  - `departments_parent_department_id_fkey`: (parent_department_id) -> `core.departments` (id) ON DELETE SET NULL
  - `fk_department_head_agent`: (head_agent_code) -> `core.agent_roles` (agent_code) ON DELETE SET NULL
- **Unique constraints:** `departments_code_key` (department_code)
- **Unique indexes:** `departments_code_key` (department_code)
- **Non-unique indexes:** `ix_departments_organization_id` (organization_id)
- **CHECK constraints:** `ck_departments_status_values` CHECK (((status)::text = ANY ((ARRAY['active'::character varying, 'inactive'::character varying, 'archived'::character varying])::text[])))

#### `core.engagements`

- **ORM model:** Engagement
- **Usage:** Read/written in app (9 call sites)
- **Primary key:** (id) — type UUID
- **Tenant / ownership columns:** client_id, tenant_id, entity_id
- **Row level security:** ENABLED, FORCED
  - policy `tenant_isolation` (ALL) USING `((COALESCE(current_setting('app.corporate_scope'::text, true), 'off'::text) = 'on'::text) OR (tenant_id = (NULLIF(current_setting('app.tenant_id'::text, true), ''::text))::uuid))` WITH CHECK `((COALESCE(current_setting('app.corporate_scope'::text, true), 'off'::text) = 'on'::text) OR (tenant_id = (NULLIF(current_setting('app.tenant_id'::text, true), ''::text))::uuid))`
- **Foreign keys:**
  - `engagements_client_id_fkey`: (client_id) -> `core.clients` (id) ON DELETE CASCADE
  - `engagements_service_package_id_fkey`: (service_package_id) -> `core.service_packages` (id) ON DELETE SET NULL
  - `engagements_tenant_id_fkey`: (tenant_id) -> `core.clients` (id) ON DELETE CASCADE
  - `fk_engagement_contract_same_client`: (client_id, contract_id) -> `core.contracts` (client_id, id) ON DELETE SET NULL
- **Unique constraints:** `uq_engagement_client_id_id` (client_id, id); `uq_engagement_code` (engagement_code)
- **Unique indexes:** `uq_engagement_client_id_id` (client_id, id); `uq_engagement_code` (engagement_code)
- **Non-unique indexes:** `ix_engagements_client_id` (client_id); `ix_engagements_tenant_id` (tenant_id)
- **CHECK constraints:** none

#### `core.organizations`

- **ORM model:** Organization
- **Usage:** Read/written in app (24 call sites)
- **Primary key:** (id) — type UUID
- **Tenant / ownership columns:** none (corporate or none)
- **Row level security:** not enabled, not forced
  - no policy
- **Foreign keys:** none
- **Unique constraints:** `organizations_name_key` (name)
- **Unique indexes:** `organizations_name_key` (name)
- **Non-unique indexes:** none beyond the primary key
- **CHECK constraints:** `ck_organizations_status_values` CHECK (((status)::text = ANY ((ARRAY['active'::character varying, 'inactive'::character varying, 'archived'::character varying])::text[])))

#### `core.package_prices`

- **ORM model:** PackagePrice
- **Usage:** Read/written in app (2 call sites)
- **Primary key:** (id) — type UUID
- **Tenant / ownership columns:** none (corporate or none)
- **Row level security:** not enabled, not forced
  - no policy
- **Foreign keys:**
  - `package_prices_package_id_fkey`: (package_id) -> `core.service_packages` (id) ON DELETE NO ACTION
- **Unique constraints:** none
- **Unique indexes:** none
- **Non-unique indexes:** none beyond the primary key
- **CHECK constraints:** `package_prices_check` CHECK ((maximum_monthly_fee >= minimum_monthly_fee)); `package_prices_check1` CHECK (((effective_until IS NULL) OR (effective_until >= effective_from))); `package_prices_minimum_monthly_fee_check` CHECK ((minimum_monthly_fee >= (0)::numeric))

#### `core.package_services`

- **ORM model:** PackageService
- **Usage:** Read/written in app (2 call sites)
- **Primary key:** (id) — type UUID
- **Tenant / ownership columns:** none (corporate or none)
- **Row level security:** not enabled, not forced
  - no policy
- **Foreign keys:**
  - `package_services_package_id_fkey`: (package_id) -> `core.service_packages` (id) ON DELETE NO ACTION
  - `package_services_service_id_fkey`: (service_id) -> `core.service_catalog` (id) ON DELETE NO ACTION
- **Unique constraints:** `package_services_package_id_service_id_key` (package_id, service_id)
- **Unique indexes:** `package_services_package_id_service_id_key` (package_id, service_id)
- **Non-unique indexes:** none beyond the primary key
- **CHECK constraints:** none

#### `core.service_catalog`

- **ORM model:** ServiceCatalog
- **Usage:** Read/written in app (4 call sites)
- **Primary key:** (id) — type UUID
- **Tenant / ownership columns:** none (corporate or none)
- **Row level security:** not enabled, not forced
  - no policy
- **Foreign keys:** none
- **Unique constraints:** `service_catalog_service_code_key` (service_code)
- **Unique indexes:** `service_catalog_service_code_key` (service_code)
- **Non-unique indexes:** none beyond the primary key
- **CHECK constraints:** none

#### `core.service_packages`

- **ORM model:** ServicePackage
- **Usage:** Read/written in app (5 call sites)
- **Primary key:** (id) — type UUID
- **Tenant / ownership columns:** none (corporate or none)
- **Row level security:** not enabled, not forced
  - no policy
- **Foreign keys:** none
- **Unique constraints:** none
- **Unique indexes:** `uq_service_packages_code` (package_code)
- **Non-unique indexes:** none beyond the primary key
- **CHECK constraints:** `ck_service_packages_accounts` CHECK ((included_bank_accounts >= 0)); `ck_service_packages_bank_accounts` CHECK ((included_bank_accounts >= 0)); `ck_service_packages_market` CHECK (((market)::text = ANY ((ARRAY['EG'::character varying, 'INTERNATIONAL'::character varying])::text[]))); `ck_service_packages_price` CHECK ((starting_price >= (0)::numeric)); `ck_service_packages_transactions` CHECK ((included_transactions >= 0))

#### `core.service_scopes`

- **ORM model:** ServiceScope
- **Usage:** Read/written in app (7 call sites)
- **Primary key:** (id) — type UUID
- **Tenant / ownership columns:** client_id, tenant_id
- **Row level security:** ENABLED, FORCED
  - policy `tenant_isolation` (ALL) USING `((COALESCE(current_setting('app.corporate_scope'::text, true), 'off'::text) = 'on'::text) OR (tenant_id = (NULLIF(current_setting('app.tenant_id'::text, true), ''::text))::uuid))` WITH CHECK `((COALESCE(current_setting('app.corporate_scope'::text, true), 'off'::text) = 'on'::text) OR (tenant_id = (NULLIF(current_setting('app.tenant_id'::text, true), ''::text))::uuid))`
- **Foreign keys:**
  - `fk_service_scope_engagement_same_client`: (client_id, engagement_id) -> `core.engagements` (client_id, id) ON DELETE CASCADE
  - `service_scopes_client_id_fkey`: (client_id) -> `core.clients` (id) ON DELETE CASCADE
  - `service_scopes_tenant_id_fkey`: (tenant_id) -> `core.clients` (id) ON DELETE CASCADE
- **Unique constraints:** none
- **Unique indexes:** none
- **Non-unique indexes:** `ix_service_scopes_client_id` (client_id); `ix_service_scopes_engagement_id` (engagement_id); `ix_service_scopes_tenant_id` (tenant_id)
- **CHECK constraints:** `ck_service_scopes_accounts` CHECK ((bank_account_limit >= 0)); `ck_service_scopes_transactions` CHECK ((transaction_limit >= 0))

#### `core.support_requests`

- **ORM model:** SupportRequest
- **Usage:** Read/written in app (8 call sites)
- **Primary key:** (id) — type UUID
- **Tenant / ownership columns:** client_id
- **Row level security:** ENABLED, FORCED
  - policy `tenant_isolation` (ALL) USING `((COALESCE(current_setting('app.corporate_scope'::text, true), 'off'::text) = 'on'::text) OR (client_id = (NULLIF(current_setting('app.tenant_id'::text, true), ''::text))::uuid))` WITH CHECK `((COALESCE(current_setting('app.corporate_scope'::text, true), 'off'::text) = 'on'::text) OR (client_id = (NULLIF(current_setting('app.tenant_id'::text, true), ''::text))::uuid))`
- **Foreign keys:**
  - `support_requests_client_id_fkey`: (client_id) -> `core.clients` (id) ON DELETE CASCADE
- **Unique constraints:** none
- **Unique indexes:** none
- **Non-unique indexes:** `ix_core_support_requests_client_id` (client_id)
- **CHECK constraints:** `ck_support_request_status` CHECK (((status)::text = ANY ((ARRAY['open'::character varying, 'in_progress'::character varying, 'resolved'::character varying, 'closed'::character varying])::text[])))

#### `docs.document_extractions`

- **ORM model:** DocumentExtraction
- **Usage:** Read/written in app (22 call sites)
- **Primary key:** (id) — type UUID
- **Tenant / ownership columns:** client_id
- **Row level security:** ENABLED, FORCED
  - policy `tenant_isolation` (ALL) USING `((COALESCE(current_setting('app.corporate_scope'::text, true), 'off'::text) = 'on'::text) OR (client_id = (NULLIF(current_setting('app.tenant_id'::text, true), ''::text))::uuid))` WITH CHECK `((COALESCE(current_setting('app.corporate_scope'::text, true), 'off'::text) = 'on'::text) OR (client_id = (NULLIF(current_setting('app.tenant_id'::text, true), ''::text))::uuid))`
- **Foreign keys:**
  - `fk_document_extraction_same_client`: (client_id, document_id) -> `docs.documents` (client_id, id) ON DELETE CASCADE
  - `fk_document_extractions_document_id`: (document_id) -> `docs.documents` (id) ON DELETE SET NULL
- **Unique constraints:** none
- **Unique indexes:** none
- **Non-unique indexes:** none beyond the primary key
- **CHECK constraints:** none

#### `docs.document_versions`

- **ORM model:** DocumentVersion
- **Usage:** Read/written in app (12 call sites)
- **Primary key:** (id) — type UUID
- **Tenant / ownership columns:** client_id
- **Row level security:** ENABLED, FORCED
  - policy `tenant_isolation` (ALL) USING `((COALESCE(current_setting('app.corporate_scope'::text, true), 'off'::text) = 'on'::text) OR (client_id = (NULLIF(current_setting('app.tenant_id'::text, true), ''::text))::uuid))` WITH CHECK `((COALESCE(current_setting('app.corporate_scope'::text, true), 'off'::text) = 'on'::text) OR (client_id = (NULLIF(current_setting('app.tenant_id'::text, true), ''::text))::uuid))`
- **Foreign keys:**
  - `fk_document_version_same_client`: (client_id, document_id) -> `docs.documents` (client_id, id) ON DELETE CASCADE
  - `fk_document_versions_document_id`: (document_id) -> `docs.documents` (id) ON DELETE SET NULL
- **Unique constraints:** none
- **Unique indexes:** none
- **Non-unique indexes:** none beyond the primary key
- **CHECK constraints:** none

#### `docs.documents`

- **ORM model:** Document
- **Usage:** Read/written in app (27 call sites)
- **Primary key:** (id) — type UUID
- **Tenant / ownership columns:** client_id, entity_id
- **Row level security:** ENABLED, FORCED
  - policy `tenant_isolation` (ALL) USING `((COALESCE(current_setting('app.corporate_scope'::text, true), 'off'::text) = 'on'::text) OR (client_id = (NULLIF(current_setting('app.tenant_id'::text, true), ''::text))::uuid))` WITH CHECK `((COALESCE(current_setting('app.corporate_scope'::text, true), 'off'::text) = 'on'::text) OR (client_id = (NULLIF(current_setting('app.tenant_id'::text, true), ''::text))::uuid))`
- **Foreign keys:**
  - `fk_documents_client_id`: (client_id) -> `core.clients` (id) ON DELETE SET NULL
- **Unique constraints:** `uq_document_client_id_id` (client_id, id)
- **Unique indexes:** `uq_document_client_id_id` (client_id, id)
- **Non-unique indexes:** none beyond the primary key
- **CHECK constraints:** `ck_documents_file_size` CHECK ((file_size >= 0))

#### `finance.account_code_mappings`

- **ORM model:** AccountCodeMapping
- **Usage:** Read/written in app (21 call sites)
- **Primary key:** (id) — type UUID
- **Tenant / ownership columns:** client_id, entity_id
- **Row level security:** ENABLED, FORCED
  - policy `tenant_isolation` (ALL) USING `((COALESCE(current_setting('app.corporate_scope'::text, true), 'off'::text) = 'on'::text) OR (client_id = (NULLIF(current_setting('app.tenant_id'::text, true), ''::text))::uuid))` WITH CHECK `((COALESCE(current_setting('app.corporate_scope'::text, true), 'off'::text) = 'on'::text) OR (client_id = (NULLIF(current_setting('app.tenant_id'::text, true), ''::text))::uuid))`
- **Foreign keys:**
  - `account_code_mappings_approved_by_fkey`: (approved_by) -> `identity.users` (id) ON DELETE RESTRICT
  - `account_code_mappings_client_id_fkey`: (client_id) -> `core.clients` (id) ON DELETE CASCADE
  - `account_code_mappings_created_by_fkey`: (created_by) -> `identity.users` (id) ON DELETE RESTRICT
  - `account_code_mappings_retired_by_fkey`: (retired_by) -> `identity.users` (id) ON DELETE RESTRICT
  - `fk_account_mapping_entity`: (client_id, entity_id) -> `core.client_entities` (client_id, id) ON DELETE RESTRICT
- **Unique constraints:** none
- **Unique indexes:** `uq_account_mapping_active_key` (client_id, entity_id, transaction_type, proposed_account_code, currency_code) WHERE ((status)::text = ANY ((ARRAY['draft'::character varying, 'approved'::character varying])::text[]))
- **Non-unique indexes:** `ix_finance_account_code_mappings_client_id` (client_id); `ix_finance_account_code_mappings_entity_id` (entity_id)
- **CHECK constraints:** `ck_account_mapping_accounts_present` CHECK (((length(TRIM(BOTH FROM debit_account_code)) > 0) AND (length(TRIM(BOTH FROM credit_account_code)) > 0))); `ck_account_mapping_currency` CHECK (((currency_code IS NULL) OR (char_length(currency_code) = 3))); `ck_account_mapping_lifecycle` CHECK (((((status)::text = 'draft'::text) AND (approved_by IS NULL) AND (approved_at IS NULL) AND (retired_by IS NULL) AND (retired_at IS NULL)) OR (((status)::text = 'approved'::text) AND (approved_by IS NOT NULL) AND (approved_at IS NOT NULL) AND (retired_by IS NULL) AND (retired_at IS NULL)) OR (((status)::text = 'retired'::text) AND (retired_by IS NOT NULL) AND (retired_at IS NOT NULL)))); `ck_account_mapping_separation` CHECK (((approved_by IS NULL) OR (approved_by <> created_by))); `ck_account_mapping_status` CHECK (((status)::text = ANY ((ARRAY['draft'::character varying, 'approved'::character varying, 'retired'::character varying])::text[])))
- **Triggers:** `account_code_mapping_guard`

#### `finance.client_accounts`

- **ORM model:** ClientAccount
- **Usage:** Read/written in app (13 call sites)
- **Primary key:** (id) — type UUID
- **Tenant / ownership columns:** client_id, entity_id
- **Row level security:** ENABLED, FORCED
  - policy `tenant_isolation` (ALL) USING `((COALESCE(current_setting('app.corporate_scope'::text, true), 'off'::text) = 'on'::text) OR (client_id = (NULLIF(current_setting('app.tenant_id'::text, true), ''::text))::uuid))` WITH CHECK `((COALESCE(current_setting('app.corporate_scope'::text, true), 'off'::text) = 'on'::text) OR (client_id = (NULLIF(current_setting('app.tenant_id'::text, true), ''::text))::uuid))`
- **Foreign keys:**
  - `client_accounts_client_id_fkey`: (client_id) -> `core.clients` (id) ON DELETE CASCADE
  - `client_accounts_created_by_fkey`: (created_by) -> `identity.users` (id) ON DELETE RESTRICT
  - `fk_client_accounts_entity`: (client_id, entity_id) -> `core.client_entities` (client_id, id) ON DELETE CASCADE
- **Unique constraints:** `uq_client_account_key` (client_id, entity_id, account_code)
- **Unique indexes:** `uq_client_account_key` (client_id, entity_id, account_code)
- **Non-unique indexes:** `ix_finance_client_accounts_client_id` (client_id); `ix_finance_client_accounts_entity_id` (entity_id)
- **CHECK constraints:** `ck_client_account_code` CHECK ((length(TRIM(BOTH FROM account_code)) > 0))

#### `finance.closing_periods`

- **ORM model:** ClosingPeriod
- **Usage:** Unused
- **Primary key:** (id) — type UUID
- **Tenant / ownership columns:** client_id, entity_id
- **Row level security:** ENABLED, FORCED
  - policy `tenant_isolation` (ALL) USING `((COALESCE(current_setting('app.corporate_scope'::text, true), 'off'::text) = 'on'::text) OR (client_id = (NULLIF(current_setting('app.tenant_id'::text, true), ''::text))::uuid))` WITH CHECK `((COALESCE(current_setting('app.corporate_scope'::text, true), 'off'::text) = 'on'::text) OR (client_id = (NULLIF(current_setting('app.tenant_id'::text, true), ''::text))::uuid))`
- **Foreign keys:** none
- **Unique constraints:** none
- **Unique indexes:** none
- **Non-unique indexes:** none beyond the primary key
- **CHECK constraints:** none

#### `finance.journal_draft_lines`

- **ORM model:** JournalDraftLine
- **Usage:** Read/written in app (20 call sites)
- **Primary key:** (id) — type UUID
- **Tenant / ownership columns:** client_id
- **Row level security:** ENABLED, FORCED
  - policy `tenant_isolation` (ALL) USING `((COALESCE(current_setting('app.corporate_scope'::text, true), 'off'::text) = 'on'::text) OR (client_id = (NULLIF(current_setting('app.tenant_id'::text, true), ''::text))::uuid))` WITH CHECK `((COALESCE(current_setting('app.corporate_scope'::text, true), 'off'::text) = 'on'::text) OR (client_id = (NULLIF(current_setting('app.tenant_id'::text, true), ''::text))::uuid))`
- **Foreign keys:**
  - `fk_journal_line_same_client`: (client_id, journal_draft_id) -> `finance.journal_drafts` (client_id, id) ON DELETE CASCADE
- **Unique constraints:** none
- **Unique indexes:** none
- **Non-unique indexes:** none beyond the primary key
- **CHECK constraints:** `ck_journal_line_non_negative` CHECK ((((debit_amount IS NULL) OR (debit_amount >= (0)::numeric)) AND ((credit_amount IS NULL) OR (credit_amount >= (0)::numeric)))); `ck_journal_line_single_sided` CHECK (((debit_amount IS NULL) OR (credit_amount IS NULL))); `ck_journal_lines_credit` CHECK ((credit_amount >= (0)::numeric)); `ck_journal_lines_debit` CHECK ((debit_amount >= (0)::numeric)); `ck_journal_lines_one_side` CHECK ((NOT ((debit_amount > (0)::numeric) AND (credit_amount > (0)::numeric))))

#### `finance.journal_drafts`

- **ORM model:** JournalDraft
- **Usage:** Read/written in app (15 call sites)
- **Primary key:** (id) — type UUID
- **Tenant / ownership columns:** client_id, entity_id
- **Row level security:** ENABLED, FORCED
  - policy `tenant_isolation` (ALL) USING `((COALESCE(current_setting('app.corporate_scope'::text, true), 'off'::text) = 'on'::text) OR (client_id = (NULLIF(current_setting('app.tenant_id'::text, true), ''::text))::uuid))` WITH CHECK `((COALESCE(current_setting('app.corporate_scope'::text, true), 'off'::text) = 'on'::text) OR (client_id = (NULLIF(current_setting('app.tenant_id'::text, true), ''::text))::uuid))`
- **Foreign keys:** none
- **Unique constraints:** `uq_journal_draft_client_id_id` (client_id, id)
- **Unique indexes:** `uq_journal_draft_client_id_id` (client_id, id)
- **Non-unique indexes:** none beyond the primary key
- **CHECK constraints:** none

#### `finance.reconciliation_items`

- **ORM model:** ReconciliationItem
- **Usage:** Read/written in app (8 call sites)
- **Primary key:** (id) — type UUID
- **Tenant / ownership columns:** client_id
- **Row level security:** ENABLED, FORCED
  - policy `tenant_isolation` (ALL) USING `((COALESCE(current_setting('app.corporate_scope'::text, true), 'off'::text) = 'on'::text) OR (client_id = (NULLIF(current_setting('app.tenant_id'::text, true), ''::text))::uuid))` WITH CHECK `((COALESCE(current_setting('app.corporate_scope'::text, true), 'off'::text) = 'on'::text) OR (client_id = (NULLIF(current_setting('app.tenant_id'::text, true), ''::text))::uuid))`
- **Foreign keys:**
  - `fk_reconciliation_item_same_client`: (client_id, reconciliation_run_id) -> `finance.reconciliation_runs` (client_id, id) ON DELETE CASCADE
- **Unique constraints:** none
- **Unique indexes:** none
- **Non-unique indexes:** none beyond the primary key
- **CHECK constraints:** none

#### `finance.reconciliation_runs`

- **ORM model:** ReconciliationRun
- **Usage:** Read/written in app (11 call sites)
- **Primary key:** (id) — type UUID
- **Tenant / ownership columns:** client_id, entity_id
- **Row level security:** ENABLED, FORCED
  - policy `tenant_isolation` (ALL) USING `((COALESCE(current_setting('app.corporate_scope'::text, true), 'off'::text) = 'on'::text) OR (client_id = (NULLIF(current_setting('app.tenant_id'::text, true), ''::text))::uuid))` WITH CHECK `((COALESCE(current_setting('app.corporate_scope'::text, true), 'off'::text) = 'on'::text) OR (client_id = (NULLIF(current_setting('app.tenant_id'::text, true), ''::text))::uuid))`
- **Foreign keys:** none
- **Unique constraints:** `uq_reconciliation_client_id_id` (client_id, id)
- **Unique indexes:** `uq_reconciliation_client_id_id` (client_id, id)
- **Non-unique indexes:** none beyond the primary key
- **CHECK constraints:** `ck_reconciliation_period_order` CHECK (((period_start IS NULL) OR (period_end IS NULL) OR (period_start <= period_end))); `ck_reconciliation_runs_period` CHECK ((period_end >= period_start))

#### `finance.reporting_runs`

- **ORM model:** ReportingRun
- **Usage:** Read/written in app (8 call sites)
- **Primary key:** (id) — type UUID
- **Tenant / ownership columns:** client_id, entity_id
- **Row level security:** ENABLED, FORCED
  - policy `tenant_isolation` (ALL) USING `((COALESCE(current_setting('app.corporate_scope'::text, true), 'off'::text) = 'on'::text) OR (client_id = (NULLIF(current_setting('app.tenant_id'::text, true), ''::text))::uuid))` WITH CHECK `((COALESCE(current_setting('app.corporate_scope'::text, true), 'off'::text) = 'on'::text) OR (client_id = (NULLIF(current_setting('app.tenant_id'::text, true), ''::text))::uuid))`
- **Foreign keys:** none
- **Unique constraints:** none
- **Unique indexes:** none
- **Non-unique indexes:** none beyond the primary key
- **CHECK constraints:** none

#### `finance.transaction_staging`

- **ORM model:** TransactionStaging
- **Usage:** Read/written in app (21 call sites)
- **Primary key:** (id) — type UUID
- **Tenant / ownership columns:** client_id, entity_id
- **Row level security:** ENABLED, FORCED
  - policy `tenant_isolation` (ALL) USING `((COALESCE(current_setting('app.corporate_scope'::text, true), 'off'::text) = 'on'::text) OR (client_id = (NULLIF(current_setting('app.tenant_id'::text, true), ''::text))::uuid))` WITH CHECK `((COALESCE(current_setting('app.corporate_scope'::text, true), 'off'::text) = 'on'::text) OR (client_id = (NULLIF(current_setting('app.tenant_id'::text, true), ''::text))::uuid))`
- **Foreign keys:**
  - `fk_transaction_staging_extraction`: (extraction_id) -> `docs.document_extractions` (id) ON DELETE SET NULL
  - `transaction_staging_journal_draft_id_fkey`: (journal_draft_id) -> `finance.journal_drafts` (id) ON DELETE SET NULL
- **Unique constraints:** none
- **Unique indexes:** none
- **Non-unique indexes:** `ix_transaction_staging_extraction_id` (extraction_id)
- **CHECK constraints:** `ck_transaction_staging_confidence` CHECK (((proposed_account_confidence IS NULL) OR ((proposed_account_confidence >= (0)::numeric) AND (proposed_account_confidence <= (1)::numeric)))); `ck_transaction_staging_status` CHECK (((transaction_status)::text = ANY ((ARRAY['staged'::character varying, 'mapping_required'::character varying, 'ready_for_promotion'::character varying, 'promoted'::character varying, 'rejected'::character varying, 'cancelled'::character varying])::text[])))

#### `identity.client_memberships`

- **ORM model:** ClientUser
- **Usage:** Read/written in app (8 call sites)
- **Primary key:** (id) — type UUID
- **Tenant / ownership columns:** client_id, tenant_id, user_id
- **Row level security:** ENABLED, FORCED
  - policy `tenant_isolation` (ALL) USING `((COALESCE(current_setting('app.corporate_scope'::text, true), 'off'::text) = 'on'::text) OR (tenant_id = (NULLIF(current_setting('app.tenant_id'::text, true), ''::text))::uuid))` WITH CHECK `((COALESCE(current_setting('app.corporate_scope'::text, true), 'off'::text) = 'on'::text) OR (tenant_id = (NULLIF(current_setting('app.tenant_id'::text, true), ''::text))::uuid))`
- **Foreign keys:**
  - `client_users_client_id_fkey`: (client_id) -> `core.clients` (id) ON DELETE CASCADE
  - `client_users_tenant_id_fkey`: (tenant_id) -> `core.clients` (id) ON DELETE CASCADE
  - `client_users_user_id_fkey`: (user_id) -> `identity.users` (id) ON DELETE CASCADE
- **Unique constraints:** `uq_client_user` (client_id, user_id)
- **Unique indexes:** `uq_client_user` (client_id, user_id)
- **Non-unique indexes:** `ix_client_users_client_id` (client_id); `ix_client_users_tenant_id` (tenant_id); `ix_client_users_user_id` (user_id)
- **CHECK constraints:** `ck_client_memberships_status_values` CHECK (((status)::text = ANY ((ARRAY['active'::character varying, 'suspended'::character varying, 'retired'::character varying])::text[])))

#### `identity.users`

- **ORM model:** User
- **Usage:** Read/written in app (20 call sites)
- **Primary key:** (id) — type UUID
- **Tenant / ownership columns:** tenant_id
- **Row level security:** not enabled, not forced
  - no policy
- **Foreign keys:**
  - `users_tenant_id_fkey`: (tenant_id) -> `core.clients` (id) ON DELETE SET NULL
- **Unique constraints:** `uq_users_identity_provider_subject` (identity_provider, external_subject); `users_external_subject_key` (external_subject)
- **Unique indexes:** `ix_users_email` (email); `uq_users_identity_provider_subject` (identity_provider, external_subject); `users_external_subject_key` (external_subject)
- **Non-unique indexes:** `ix_users_tenant_id` (tenant_id)
- **CHECK constraints:** `ck_users_status_values` CHECK (((status)::text = ANY ((ARRAY['active'::character varying, 'suspended'::character varying, 'retired'::character varying])::text[])))

#### `integrations.external_object_mappings`

- **ORM model:** No ORM model
- **Usage:** Unused (no reference outside its migration)
- **Primary key:** (id) — type UUID
- **Tenant / ownership columns:** client_id
- **Row level security:** ENABLED, FORCED
  - policy `tenant_isolation` (ALL) USING `((COALESCE(current_setting('app.corporate_scope'::text, true), 'off'::text) = 'on'::text) OR (client_id = (NULLIF(current_setting('app.tenant_id'::text, true), ''::text))::uuid))` WITH CHECK `((COALESCE(current_setting('app.corporate_scope'::text, true), 'off'::text) = 'on'::text) OR (client_id = (NULLIF(current_setting('app.tenant_id'::text, true), ''::text))::uuid))`
- **Foreign keys:** none
- **Unique constraints:** none
- **Unique indexes:** none
- **Non-unique indexes:** none beyond the primary key
- **CHECK constraints:** none

#### `integrations.integration_connections`

- **ORM model:** No ORM model
- **Usage:** Unused (no reference outside its migration)
- **Primary key:** (id) — type UUID
- **Tenant / ownership columns:** client_id
- **Row level security:** ENABLED, FORCED
  - policy `tenant_isolation` (ALL) USING `((COALESCE(current_setting('app.corporate_scope'::text, true), 'off'::text) = 'on'::text) OR (client_id = (NULLIF(current_setting('app.tenant_id'::text, true), ''::text))::uuid))` WITH CHECK `((COALESCE(current_setting('app.corporate_scope'::text, true), 'off'::text) = 'on'::text) OR (client_id = (NULLIF(current_setting('app.tenant_id'::text, true), ''::text))::uuid))`
- **Foreign keys:** none
- **Unique constraints:** none
- **Unique indexes:** none
- **Non-unique indexes:** none beyond the primary key
- **CHECK constraints:** none

#### `knowledge.knowledge_documents`

- **ORM model:** No ORM model
- **Usage:** Unused (no reference outside its migration)
- **Primary key:** (id) — type UUID
- **Tenant / ownership columns:** client_id
- **Row level security:** ENABLED, FORCED
  - policy `tenant_isolation` (ALL) USING `((COALESCE(current_setting('app.corporate_scope'::text, true), 'off'::text) = 'on'::text) OR (client_id = (NULLIF(current_setting('app.tenant_id'::text, true), ''::text))::uuid))` WITH CHECK `((COALESCE(current_setting('app.corporate_scope'::text, true), 'off'::text) = 'on'::text) OR (client_id = (NULLIF(current_setting('app.tenant_id'::text, true), ''::text))::uuid))`
- **Foreign keys:** none
- **Unique constraints:** none
- **Unique indexes:** none
- **Non-unique indexes:** none beyond the primary key
- **CHECK constraints:** `ck_knowledge_documents_scope` CHECK (((((scope_type)::text = 'client'::text) AND (client_id IS NOT NULL)) OR (((scope_type)::text = 'organization'::text) AND (client_id IS NULL))))

#### `knowledge.knowledge_versions`

- **ORM model:** No ORM model
- **Usage:** Referenced only by tests/docs, not by app code
- **Primary key:** (id) — type UUID
- **Tenant / ownership columns:** client_id
- **Row level security:** ENABLED, FORCED
  - policy `tenant_isolation` (ALL) USING `((COALESCE(current_setting('app.corporate_scope'::text, true), 'off'::text) = 'on'::text) OR (client_id = (NULLIF(current_setting('app.tenant_id'::text, true), ''::text))::uuid))` WITH CHECK `((COALESCE(current_setting('app.corporate_scope'::text, true), 'off'::text) = 'on'::text) OR (client_id = (NULLIF(current_setting('app.tenant_id'::text, true), ''::text))::uuid))`
- **Foreign keys:**
  - `fk_knowledge_versions_knowledge_document_id`: (knowledge_document_id) -> `knowledge.knowledge_documents` (id) ON DELETE SET NULL
  - `knowledge_versions_client_id_fkey`: (client_id) -> `core.clients` (id) ON DELETE NO ACTION
- **Unique constraints:** none
- **Unique indexes:** none
- **Non-unique indexes:** none beyond the primary key
- **CHECK constraints:** none

#### `monitoring.budgets`

- **ORM model:** Budget
- **Usage:** Read/written in app (22 call sites)
- **Primary key:** (id) — type UUID
- **Tenant / ownership columns:** none (corporate or none)
- **Row level security:** not enabled, not forced
  - no policy
- **Foreign keys:** none
- **Unique constraints:** `budgets_code_key` (code)
- **Unique indexes:** `budgets_code_key` (code)
- **Non-unique indexes:** `ix_budgets_scope_key` (scope, scope_key)
- **CHECK constraints:** none

#### `monitoring.cost_records`

- **ORM model:** CostRecord
- **Usage:** Read/written in app (21 call sites)
- **Primary key:** (id) — type UUID
- **Tenant / ownership columns:** client_id
- **Row level security:** ENABLED, FORCED
  - policy `tenant_isolation` (ALL) USING `((COALESCE(current_setting('app.corporate_scope'::text, true), 'off'::text) = 'on'::text) OR (client_id = (NULLIF(current_setting('app.tenant_id'::text, true), ''::text))::uuid))` WITH CHECK `((COALESCE(current_setting('app.corporate_scope'::text, true), 'off'::text) = 'on'::text) OR (client_id = (NULLIF(current_setting('app.tenant_id'::text, true), ''::text))::uuid))`
- **Foreign keys:** none
- **Unique constraints:** none
- **Unique indexes:** none
- **Non-unique indexes:** none beyond the primary key
- **CHECK constraints:** `ck_cost_record_amount_not_negative` CHECK ((amount >= (0)::numeric)); `ck_cost_records_amount` CHECK ((amount >= (0)::numeric))

#### `monitoring.system_health_events`

- **ORM model:** No ORM model
- **Usage:** Referenced only by tests/docs, not by app code
- **Primary key:** (id) — type UUID
- **Tenant / ownership columns:** none (corporate or none)
- **Row level security:** not enabled, not forced
  - no policy
- **Foreign keys:** none
- **Unique constraints:** none
- **Unique indexes:** none
- **Non-unique indexes:** none beyond the primary key
- **CHECK constraints:** none

#### `monitoring.usage_records`

- **ORM model:** UsageRecord
- **Usage:** Read/written in app (12 call sites)
- **Primary key:** (id) — type UUID
- **Tenant / ownership columns:** client_id
- **Row level security:** ENABLED, FORCED
  - policy `tenant_isolation` (ALL) USING `((COALESCE(current_setting('app.corporate_scope'::text, true), 'off'::text) = 'on'::text) OR (client_id = (NULLIF(current_setting('app.tenant_id'::text, true), ''::text))::uuid))` WITH CHECK `((COALESCE(current_setting('app.corporate_scope'::text, true), 'off'::text) = 'on'::text) OR (client_id = (NULLIF(current_setting('app.tenant_id'::text, true), ''::text))::uuid))`
- **Foreign keys:** none
- **Unique constraints:** none
- **Unique indexes:** none
- **Non-unique indexes:** none beyond the primary key
- **CHECK constraints:** none

#### `ops.agent_runs`

- **ORM model:** AgentRun
- **Usage:** Read/written in app (21 call sites)
- **Primary key:** (id) — type UUID
- **Tenant / ownership columns:** client_id
- **Row level security:** ENABLED, FORCED
  - policy `tenant_isolation` (ALL) USING `((COALESCE(current_setting('app.corporate_scope'::text, true), 'off'::text) = 'on'::text) OR (client_id = (NULLIF(current_setting('app.tenant_id'::text, true), ''::text))::uuid))` WITH CHECK `((COALESCE(current_setting('app.corporate_scope'::text, true), 'off'::text) = 'on'::text) OR (client_id = (NULLIF(current_setting('app.tenant_id'::text, true), ''::text))::uuid))`
- **Foreign keys:**
  - `agent_runs_session_id_fkey`: (session_id) -> `core.agent_sessions` (id) ON DELETE SET NULL
  - `fk_agent_runs_agent_instance_id`: (agent_instance_id) -> `core.agent_instances` (id) ON DELETE SET NULL
  - `fk_agent_runs_agent_role_id`: (agent_role_id) -> `core.agent_roles` (id) ON DELETE NO ACTION
  - `fk_agent_runs_agent_version_id`: (agent_version_id) -> `core.agent_versions` (id) ON DELETE SET NULL
  - `fk_agent_runs_client_id`: (client_id) -> `core.clients` (id) ON DELETE SET NULL
  - `fk_agent_runs_task_id`: (task_id) -> `ops.tasks` (id) ON DELETE SET NULL
- **Unique constraints:** none
- **Unique indexes:** none
- **Non-unique indexes:** `ix_agent_runs_session_id` (session_id)
- **CHECK constraints:** none

#### `ops.approval_decisions`

- **ORM model:** ApprovalDecision
- **Usage:** Read/written in app (7 call sites)
- **Primary key:** (id) — type UUID
- **Tenant / ownership columns:** tenant_id
- **Row level security:** ENABLED, FORCED
  - policy `tenant_isolation` (ALL) USING `((COALESCE(current_setting('app.corporate_scope'::text, true), 'off'::text) = 'on'::text) OR (tenant_id = (NULLIF(current_setting('app.tenant_id'::text, true), ''::text))::uuid))` WITH CHECK `((COALESCE(current_setting('app.corporate_scope'::text, true), 'off'::text) = 'on'::text) OR (tenant_id = (NULLIF(current_setting('app.tenant_id'::text, true), ''::text))::uuid))`
- **Foreign keys:**
  - `approval_decisions_approval_request_id_fkey`: (approval_request_id) -> `ops.approval_requests` (id) ON DELETE CASCADE
  - `fk_approval_decisions_tenant`: (tenant_id) -> `core.clients` (id) ON DELETE CASCADE
- **Unique constraints:** none
- **Unique indexes:** none
- **Non-unique indexes:** `ix_approval_decisions_approval_request_id` (approval_request_id); `ix_approval_decisions_tenant_id` (tenant_id)
- **CHECK constraints:** `ck_approval_decisions_decision_values` CHECK (((decision)::text = ANY ((ARRAY['approved'::character varying, 'rejected'::character varying])::text[])))

#### `ops.approval_requests`

- **ORM model:** ApprovalRequest
- **Usage:** Read/written in app (44 call sites)
- **Primary key:** (id) — type UUID
- **Tenant / ownership columns:** client_id, tenant_id
- **Row level security:** ENABLED, FORCED
  - policy `tenant_isolation` (ALL) USING `((COALESCE(current_setting('app.corporate_scope'::text, true), 'off'::text) = 'on'::text) OR (tenant_id = (NULLIF(current_setting('app.tenant_id'::text, true), ''::text))::uuid))` WITH CHECK `((COALESCE(current_setting('app.corporate_scope'::text, true), 'off'::text) = 'on'::text) OR (tenant_id = (NULLIF(current_setting('app.tenant_id'::text, true), ''::text))::uuid))`
- **Foreign keys:**
  - `approval_requests_policy_id_fkey`: (policy_id) -> `security.approval_policies` (id) ON DELETE SET NULL
  - `approval_requests_requested_by_user_id_fkey`: (requested_by_user_id) -> `identity.users` (id) ON DELETE SET NULL
  - `approval_requests_requesting_agent_role_id_fkey`: (requesting_agent_role_id) -> `core.agent_roles` (id) ON DELETE SET NULL
  - `approval_requests_tenant_id_fkey`: (tenant_id) -> `core.clients` (id) ON DELETE CASCADE
- **Unique constraints:** none
- **Unique indexes:** none
- **Non-unique indexes:** `ix_approval_requests_status` (status); `ix_approval_requests_tenant_id` (tenant_id)
- **CHECK constraints:** `ck_approval_requests_approval_type_values` CHECK (((approval_type)::text = ANY ((ARRAY['founder'::character varying, 'client'::character varying, 'external_professional'::character varying])::text[]))); `ck_approval_requests_execution_status_values` CHECK (((execution_status)::text = ANY ((ARRAY['not_started'::character varying, 'executed'::character varying, 'failed'::character varying])::text[]))); `ck_approval_requests_scope` CHECK (((((scope_type)::text = 'client'::text) AND (client_id IS NOT NULL)) OR (((scope_type)::text = 'organization'::text) AND (client_id IS NULL)))); `ck_approval_requests_status_values` CHECK (((status)::text = ANY ((ARRAY['pending'::character varying, 'approved'::character varying, 'rejected'::character varying, 'cancelled'::character varying, 'expired'::character varying])::text[])))

#### `ops.consumed_events`

- **ORM model:** ConsumedEvent
- **Usage:** Read/written in app (4 call sites)
- **Primary key:** (event_id) — type UUID
- **Tenant / ownership columns:** none (corporate or none)
- **Row level security:** not enabled, not forced
  - no policy
- **Foreign keys:** none
- **Unique constraints:** none
- **Unique indexes:** none
- **Non-unique indexes:** `ix_ops_consumed_events_aggregate_id` (aggregate_id)
- **CHECK constraints:** `ck_consumed_event_outcome` CHECK (((outcome)::text = ANY ((ARRAY['processed'::character varying, 'ignored'::character varying])::text[])))

#### `ops.exception_events`

- **ORM model:** No ORM model
- **Usage:** Referenced only by tests/docs, not by app code
- **Primary key:** (id) — type UUID
- **Tenant / ownership columns:** none (corporate or none)
- **Row level security:** not enabled, not forced
  - no policy
- **Foreign keys:**
  - `fk_exception_events_exception_id`: (exception_id) -> `ops.exceptions` (id) ON DELETE CASCADE
- **Unique constraints:** none
- **Unique indexes:** none
- **Non-unique indexes:** `ix_exception_events_exception_id` (exception_id)
- **CHECK constraints:** none
- **Triggers:** `exception_events_append_only`

#### `ops.exceptions`

- **ORM model:** ExceptionRecord
- **Usage:** Read/written in app (30 call sites)
- **Primary key:** (id) — type UUID
- **Tenant / ownership columns:** client_id
- **Row level security:** ENABLED, FORCED
  - policy `tenant_isolation` (ALL) USING `((COALESCE(current_setting('app.corporate_scope'::text, true), 'off'::text) = 'on'::text) OR (client_id = (NULLIF(current_setting('app.tenant_id'::text, true), ''::text))::uuid))` WITH CHECK `((COALESCE(current_setting('app.corporate_scope'::text, true), 'off'::text) = 'on'::text) OR (client_id = (NULLIF(current_setting('app.tenant_id'::text, true), ''::text))::uuid))`
- **Foreign keys:** none
- **Unique constraints:** none
- **Unique indexes:** none
- **Non-unique indexes:** none beyond the primary key
- **CHECK constraints:** `ck_exceptions_scope` CHECK (((((scope_type)::text = 'client'::text) AND (client_id IS NOT NULL)) OR (((scope_type)::text = 'organization'::text) AND (client_id IS NULL))))

#### `ops.idempotency_records`

- **ORM model:** No ORM model
- **Usage:** Unused (no reference outside its migration)
- **Primary key:** (id) — type UUID
- **Tenant / ownership columns:** none (corporate or none)
- **Row level security:** not enabled, not forced
  - no policy
- **Foreign keys:** none
- **Unique constraints:** `uq_idempotency_operation_key` (operation_code, idempotency_key)
- **Unique indexes:** `uq_idempotency_operation_key` (operation_code, idempotency_key)
- **Non-unique indexes:** none beyond the primary key
- **CHECK constraints:** none

#### `ops.outbox_events`

- **ORM model:** OutboxEvent
- **Usage:** Read/written in app (5 call sites)
- **Primary key:** (id) — type UUID
- **Tenant / ownership columns:** none (corporate or none)
- **Row level security:** not enabled, not forced
  - no policy
- **Foreign keys:** none
- **Unique constraints:** none
- **Unique indexes:** none
- **Non-unique indexes:** `ix_ops_outbox_events_aggregate_id` (aggregate_id); `ix_ops_outbox_events_event_type` (event_type); `ix_outbox_events_status` (status, available_at)
- **CHECK constraints:** `ck_outbox_events_status_values` CHECK (((status)::text = ANY ((ARRAY['pending'::character varying, 'published'::character varying, 'failed'::character varying])::text[])))

#### `ops.task_dependencies`

- **ORM model:** TaskDependency
- **Usage:** Read/written in app (3 call sites)
- **Primary key:** (id) — type UUID
- **Tenant / ownership columns:** client_id
- **Row level security:** ENABLED, FORCED
  - policy `tenant_isolation` (ALL) USING `((COALESCE(current_setting('app.corporate_scope'::text, true), 'off'::text) = 'on'::text) OR (EXISTS ( SELECT 1
   FROM ops.tasks t
  WHERE ((t.id = task_dependencies.task_id) AND (t.client_id = (NULLIF(current_setting('app.tenant_id'::text, true), ''::text))::uuid)))))` WITH CHECK `((COALESCE(current_setting('app.corporate_scope'::text, true), 'off'::text) = 'on'::text) OR (EXISTS ( SELECT 1
   FROM ops.tasks t
  WHERE ((t.id = task_dependencies.task_id) AND (t.client_id = (NULLIF(current_setting('app.tenant_id'::text, true), ''::text))::uuid)))))`
- **Foreign keys:**
  - `task_dependencies_depends_on_task_id_fkey`: (depends_on_task_id) -> `ops.tasks` (id) ON DELETE CASCADE
  - `task_dependencies_task_id_fkey`: (task_id) -> `ops.tasks` (id) ON DELETE CASCADE
- **Unique constraints:** `uq_task_dependency` (task_id, depends_on_task_id)
- **Unique indexes:** `uq_task_dependency` (task_id, depends_on_task_id)
- **Non-unique indexes:** `ix_ops_task_dependencies_depends_on_task_id` (depends_on_task_id); `ix_ops_task_dependencies_task_id` (task_id)
- **CHECK constraints:** `ck_task_dependencies_dependency_type_values` CHECK (((dependency_type)::text = 'finish_to_start'::text)); `ck_task_dependency_not_self` CHECK ((task_id <> depends_on_task_id))

#### `ops.task_events`

- **ORM model:** TaskEvent
- **Usage:** Read/written in app (10 call sites)
- **Primary key:** (id) — type UUID
- **Tenant / ownership columns:** client_id, tenant_id
- **Row level security:** ENABLED, FORCED
  - policy `tenant_isolation` (ALL) USING `((COALESCE(current_setting('app.corporate_scope'::text, true), 'off'::text) = 'on'::text) OR (tenant_id = (NULLIF(current_setting('app.tenant_id'::text, true), ''::text))::uuid))` WITH CHECK `((COALESCE(current_setting('app.corporate_scope'::text, true), 'off'::text) = 'on'::text) OR (tenant_id = (NULLIF(current_setting('app.tenant_id'::text, true), ''::text))::uuid))`
- **Foreign keys:**
  - `task_events_task_id_fkey`: (task_id) -> `ops.tasks` (id) ON DELETE CASCADE
  - `task_events_tenant_id_fkey`: (tenant_id) -> `core.clients` (id) ON DELETE SET NULL
- **Unique constraints:** none
- **Unique indexes:** none
- **Non-unique indexes:** `ix_ops_task_events_task_id` (task_id); `ix_ops_task_events_tenant_id` (tenant_id); `ix_task_events_created_at` (created_at)
- **CHECK constraints:** none

#### `ops.task_handoffs`

- **ORM model:** TaskHandoff
- **Usage:** Unused
- **Primary key:** (id) — type UUID
- **Tenant / ownership columns:** tenant_id
- **Row level security:** ENABLED, FORCED
  - policy `tenant_isolation` (ALL) USING `((COALESCE(current_setting('app.corporate_scope'::text, true), 'off'::text) = 'on'::text) OR (tenant_id = (NULLIF(current_setting('app.tenant_id'::text, true), ''::text))::uuid))` WITH CHECK `((COALESCE(current_setting('app.corporate_scope'::text, true), 'off'::text) = 'on'::text) OR (tenant_id = (NULLIF(current_setting('app.tenant_id'::text, true), ''::text))::uuid))`
- **Foreign keys:**
  - `task_handoffs_from_agent_role_id_fkey`: (from_agent_role_id) -> `core.agent_roles` (id) ON DELETE SET NULL
  - `task_handoffs_task_id_fkey`: (task_id) -> `ops.tasks` (id) ON DELETE CASCADE
  - `task_handoffs_tenant_id_fkey`: (tenant_id) -> `core.clients` (id) ON DELETE SET NULL
  - `task_handoffs_to_agent_role_id_fkey`: (to_agent_role_id) -> `core.agent_roles` (id) ON DELETE SET NULL
- **Unique constraints:** none
- **Unique indexes:** none
- **Non-unique indexes:** `ix_ops_task_handoffs_task_id` (task_id); `ix_ops_task_handoffs_tenant_id` (tenant_id); `ix_ops_task_handoffs_to_agent_role_id` (to_agent_role_id)
- **CHECK constraints:** none

#### `ops.tasks`

- **ORM model:** Task
- **Usage:** Read/written in app (48 call sites)
- **Primary key:** (id) — type UUID
- **Tenant / ownership columns:** client_id, tenant_id
- **Row level security:** ENABLED, FORCED
  - policy `tenant_isolation` (ALL) USING `((COALESCE(current_setting('app.corporate_scope'::text, true), 'off'::text) = 'on'::text) OR (tenant_id = (NULLIF(current_setting('app.tenant_id'::text, true), ''::text))::uuid))` WITH CHECK `((COALESCE(current_setting('app.corporate_scope'::text, true), 'off'::text) = 'on'::text) OR (tenant_id = (NULLIF(current_setting('app.tenant_id'::text, true), ''::text))::uuid))`
- **Foreign keys:**
  - `fk_task_workflow_run_same_client`: (client_id, workflow_run_id) -> `ops.workflow_runs` (client_id, id) ON DELETE SET NULL
  - `tasks_assigned_agent_instance_id_fkey`: (assigned_agent_instance_id) -> `core.agent_instances` (id) ON DELETE SET NULL
  - `tasks_client_id_fkey`: (client_id) -> `core.clients` (id) ON DELETE CASCADE
  - `tasks_supervising_agent_role_id_fkey`: (supervising_agent_role_id) -> `core.agent_roles` (id) ON DELETE SET NULL
  - `tasks_tenant_id_fkey`: (tenant_id) -> `core.clients` (id) ON DELETE SET NULL
  - `tasks_workflow_run_id_fkey`: (workflow_run_id) -> `ops.workflow_runs` (id) ON DELETE SET NULL
- **Unique constraints:** `uq_task_client_id_id` (client_id, id)
- **Unique indexes:** `uq_task_client_id_id` (client_id, id); `uq_task_code` (task_code)
- **Non-unique indexes:** `ix_ops_tasks_client_id` (client_id); `ix_ops_tasks_due_at` (due_at); `ix_ops_tasks_engagement_id` (engagement_id); `ix_ops_tasks_idempotency_key` (idempotency_key); `ix_ops_tasks_supervising_agent_role_id` (supervising_agent_role_id); `ix_ops_tasks_task_code` (task_code); `ix_ops_tasks_tenant_id` (tenant_id); `ix_ops_tasks_workflow_run_id` (workflow_run_id); `ix_tasks_created_at` (created_at); `ix_tasks_status` (status)
- **CHECK constraints:** `ck_tasks_priority_values` CHECK (((priority)::text = ANY ((ARRAY['P1'::character varying, 'P2'::character varying, 'P3'::character varying, 'P4'::character varying])::text[]))); `ck_tasks_scope` CHECK (((((scope_type)::text = 'client'::text) AND (client_id IS NOT NULL)) OR (((scope_type)::text = 'organization'::text) AND (client_id IS NULL)))); `ck_tasks_status_values` CHECK (((status)::text = ANY ((ARRAY['pending'::character varying, 'ready'::character varying, 'assigned'::character varying, 'in_progress'::character varying, 'waiting_handoff'::character varying, 'completed'::character varying, 'failed'::character varying, 'cancelled'::character varying, 'interrupted'::character varying])::text[])))

#### `ops.workflow_definitions`

- **ORM model:** WorkflowDefinition
- **Usage:** Read/written in app (14 call sites)
- **Primary key:** (id) — type UUID
- **Tenant / ownership columns:** none (corporate or none)
- **Row level security:** not enabled, not forced
  - no policy
- **Foreign keys:**
  - `workflow_definitions_owner_agent_role_id_fkey`: (owner_agent_role_id) -> `core.agent_roles` (id) ON DELETE SET NULL
- **Unique constraints:** none
- **Unique indexes:** `ix_ops_workflow_definitions_workflow_code` (workflow_code)
- **Non-unique indexes:** none beyond the primary key
- **CHECK constraints:** `ck_workflow_definitions_status_values` CHECK (((status)::text = ANY ((ARRAY['draft'::character varying, 'active'::character varying, 'retired'::character varying])::text[])))

#### `ops.workflow_runs`

- **ORM model:** WorkflowRun
- **Usage:** Read/written in app (32 call sites)
- **Primary key:** (id) — type UUID
- **Tenant / ownership columns:** client_id, tenant_id
- **Row level security:** ENABLED, FORCED
  - policy `tenant_isolation` (ALL) USING `((COALESCE(current_setting('app.corporate_scope'::text, true), 'off'::text) = 'on'::text) OR (tenant_id = (NULLIF(current_setting('app.tenant_id'::text, true), ''::text))::uuid))` WITH CHECK `((COALESCE(current_setting('app.corporate_scope'::text, true), 'off'::text) = 'on'::text) OR (tenant_id = (NULLIF(current_setting('app.tenant_id'::text, true), ''::text))::uuid))`
- **Foreign keys:**
  - `workflow_runs_client_id_fkey`: (client_id) -> `core.clients` (id) ON DELETE CASCADE
  - `workflow_runs_tenant_id_fkey`: (tenant_id) -> `core.clients` (id) ON DELETE SET NULL
  - `workflow_runs_workflow_version_id_fkey`: (workflow_version_id) -> `ops.workflow_versions` (id) ON DELETE RESTRICT
- **Unique constraints:** `uq_workflow_run_client_id_id` (client_id, id)
- **Unique indexes:** `uq_workflow_run_client_id_id` (client_id, id)
- **Non-unique indexes:** `ix_ops_workflow_runs_client_id` (client_id); `ix_ops_workflow_runs_correlation_id` (correlation_id); `ix_ops_workflow_runs_engagement_id` (engagement_id); `ix_ops_workflow_runs_tenant_id` (tenant_id); `ix_ops_workflow_runs_workflow_version_id` (workflow_version_id); `ix_workflow_runs_status` (status)
- **CHECK constraints:** `ck_workflow_runs_status_values` CHECK (((status)::text = ANY ((ARRAY['pending'::character varying, 'running'::character varying, 'paused'::character varying, 'completed'::character varying, 'failed'::character varying, 'cancelled'::character varying, 'interrupted'::character varying])::text[])))

#### `ops.workflow_steps`

- **ORM model:** WorkflowStep
- **Usage:** Read/written in app (20 call sites)
- **Primary key:** (id) — type UUID
- **Tenant / ownership columns:** client_id, tenant_id
- **Row level security:** ENABLED, FORCED
  - policy `tenant_isolation` (ALL) USING `((COALESCE(current_setting('app.corporate_scope'::text, true), 'off'::text) = 'on'::text) OR (tenant_id = (NULLIF(current_setting('app.tenant_id'::text, true), ''::text))::uuid))` WITH CHECK `((COALESCE(current_setting('app.corporate_scope'::text, true), 'off'::text) = 'on'::text) OR (tenant_id = (NULLIF(current_setting('app.tenant_id'::text, true), ''::text))::uuid))`
- **Foreign keys:**
  - `workflow_steps_assigned_agent_role_id_fkey`: (assigned_agent_role_id) -> `core.agent_roles` (id) ON DELETE SET NULL
  - `workflow_steps_task_id_fkey`: (task_id) -> `ops.tasks` (id) ON DELETE SET NULL
  - `workflow_steps_tenant_id_fkey`: (tenant_id) -> `core.clients` (id) ON DELETE SET NULL
  - `workflow_steps_workflow_run_id_fkey`: (workflow_run_id) -> `ops.workflow_runs` (id) ON DELETE CASCADE
- **Unique constraints:** `uq_workflow_step_code` (workflow_run_id, step_code)
- **Unique indexes:** `uq_workflow_step_code` (workflow_run_id, step_code)
- **Non-unique indexes:** `ix_ops_workflow_steps_tenant_id` (tenant_id); `ix_ops_workflow_steps_workflow_run_id` (workflow_run_id); `ix_workflow_steps_status` (status)
- **CHECK constraints:** `ck_workflow_steps_status_values` CHECK (((status)::text = ANY ((ARRAY['pending'::character varying, 'ready'::character varying, 'in_progress'::character varying, 'completed'::character varying, 'failed'::character varying, 'retry_scheduled'::character varying, 'skipped'::character varying, 'cancelled'::character varying, 'interrupted'::character varying])::text[])))

#### `ops.workflow_versions`

- **ORM model:** WorkflowVersion
- **Usage:** Read/written in app (23 call sites)
- **Primary key:** (id) — type UUID
- **Tenant / ownership columns:** none (corporate or none)
- **Row level security:** not enabled, not forced
  - no policy
- **Foreign keys:**
  - `workflow_versions_approved_by_user_id_fkey`: (approved_by_user_id) -> `identity.users` (id) ON DELETE SET NULL
  - `workflow_versions_workflow_definition_id_fkey`: (workflow_definition_id) -> `ops.workflow_definitions` (id) ON DELETE CASCADE
- **Unique constraints:** `uq_workflow_version` (workflow_definition_id, version_number)
- **Unique indexes:** `uq_workflow_version` (workflow_definition_id, version_number)
- **Non-unique indexes:** `ix_ops_workflow_versions_workflow_definition_id` (workflow_definition_id)
- **CHECK constraints:** none

#### `public.access_logs`

- **ORM model:** AccessLog
- **Usage:** Unused
- **Primary key:** (id) — type UUID
- **Tenant / ownership columns:** tenant_id, user_id
- **Row level security:** ENABLED, FORCED
  - policy `tenant_isolation` (ALL) USING `((COALESCE(current_setting('app.corporate_scope'::text, true), 'off'::text) = 'on'::text) OR (tenant_id = (NULLIF(current_setting('app.tenant_id'::text, true), ''::text))::uuid))` WITH CHECK `((COALESCE(current_setting('app.corporate_scope'::text, true), 'off'::text) = 'on'::text) OR (tenant_id = (NULLIF(current_setting('app.tenant_id'::text, true), ''::text))::uuid))`
- **Foreign keys:**
  - `access_logs_tenant_id_fkey`: (tenant_id) -> `core.clients` (id) ON DELETE CASCADE
  - `access_logs_user_id_fkey`: (user_id) -> `identity.users` (id) ON DELETE SET NULL
- **Unique constraints:** none
- **Unique indexes:** none
- **Non-unique indexes:** `ix_access_logs_tenant_id` (tenant_id)
- **CHECK constraints:** none

#### `public.agent_permissions`

- **ORM model:** AgentPermission
- **Usage:** Read/written in app (12 call sites)
- **Primary key:** (id) — type UUID
- **Tenant / ownership columns:** none (corporate or none)
- **Row level security:** not enabled, not forced
  - no policy
- **Foreign keys:**
  - `agent_permissions_agent_role_id_fkey`: (agent_role_id) -> `core.agent_roles` (id) ON DELETE CASCADE
  - `agent_permissions_client_scope_fkey`: (client_scope) -> `core.clients` (id) ON DELETE CASCADE
  - `agent_permissions_granted_by_user_id_fkey`: (granted_by_user_id) -> `identity.users` (id) ON DELETE SET NULL
- **Unique constraints:** none
- **Unique indexes:** none
- **Non-unique indexes:** `ix_agent_permissions_agent_role_id` (agent_role_id)
- **CHECK constraints:** `ck_agent_permissions_approval_type_values` CHECK (((approval_type)::text = ANY ((ARRAY['founder'::character varying, 'client'::character varying, 'external_professional'::character varying])::text[])))

#### `public.agent_prompts`

- **ORM model:** AgentPrompt
- **Usage:** Unused
- **Primary key:** (id) — type UUID
- **Tenant / ownership columns:** none (corporate or none)
- **Row level security:** not enabled, not forced
  - no policy
- **Foreign keys:**
  - `agent_prompts_agent_role_id_fkey`: (agent_role_id) -> `core.agent_roles` (id) ON DELETE CASCADE
- **Unique constraints:** none
- **Unique indexes:** none
- **Non-unique indexes:** `ix_agent_prompts_agent_role_id` (agent_role_id)
- **CHECK constraints:** none

#### `public.agent_tool_profiles`

- **ORM model:** AgentToolProfile
- **Usage:** Unused
- **Primary key:** (id) — type UUID
- **Tenant / ownership columns:** none (corporate or none)
- **Row level security:** not enabled, not forced
  - no policy
- **Foreign keys:**
  - `agent_tool_profiles_agent_role_id_fkey`: (agent_role_id) -> `core.agent_roles` (id) ON DELETE CASCADE
- **Unique constraints:** none
- **Unique indexes:** none
- **Non-unique indexes:** `ix_agent_tool_profiles_agent_role_id` (agent_role_id)
- **CHECK constraints:** none

#### `public.client_contacts`

- **ORM model:** ClientContact
- **Usage:** Read/written in app (5 call sites)
- **Primary key:** (id) — type UUID
- **Tenant / ownership columns:** client_id, tenant_id
- **Row level security:** ENABLED, FORCED
  - policy `tenant_isolation` (ALL) USING `((COALESCE(current_setting('app.corporate_scope'::text, true), 'off'::text) = 'on'::text) OR (tenant_id = (NULLIF(current_setting('app.tenant_id'::text, true), ''::text))::uuid))` WITH CHECK `((COALESCE(current_setting('app.corporate_scope'::text, true), 'off'::text) = 'on'::text) OR (tenant_id = (NULLIF(current_setting('app.tenant_id'::text, true), ''::text))::uuid))`
- **Foreign keys:**
  - `client_contacts_client_id_fkey`: (client_id) -> `core.clients` (id) ON DELETE CASCADE
  - `client_contacts_tenant_id_fkey`: (tenant_id) -> `core.clients` (id) ON DELETE CASCADE
- **Unique constraints:** none
- **Unique indexes:** none
- **Non-unique indexes:** `ix_client_contacts_client_id` (client_id); `ix_client_contacts_tenant_id` (tenant_id)
- **CHECK constraints:** none

#### `public.client_readiness_checks`

- **ORM model:** ClientReadinessCheck
- **Usage:** Read/written in app (12 call sites)
- **Primary key:** (id) — type UUID
- **Tenant / ownership columns:** client_id, tenant_id
- **Row level security:** ENABLED, FORCED
  - policy `tenant_isolation` (ALL) USING `((COALESCE(current_setting('app.corporate_scope'::text, true), 'off'::text) = 'on'::text) OR (tenant_id = (NULLIF(current_setting('app.tenant_id'::text, true), ''::text))::uuid))` WITH CHECK `((COALESCE(current_setting('app.corporate_scope'::text, true), 'off'::text) = 'on'::text) OR (tenant_id = (NULLIF(current_setting('app.tenant_id'::text, true), ''::text))::uuid))`
- **Foreign keys:**
  - `client_readiness_checks_client_id_fkey`: (client_id) -> `core.clients` (id) ON DELETE CASCADE
  - `client_readiness_checks_tenant_id_fkey`: (tenant_id) -> `core.clients` (id) ON DELETE CASCADE
- **Unique constraints:** none
- **Unique indexes:** none
- **Non-unique indexes:** `ix_client_readiness_checks_client_id` (client_id); `ix_client_readiness_checks_tenant_id` (tenant_id)
- **CHECK constraints:** `ck_client_readiness_checks_check_type_values` CHECK (((check_type)::text = ANY ((ARRAY['contract'::character varying, 'onboarding'::character varying, 'security'::character varying, 'service_readiness'::character varying])::text[]))); `ck_client_readiness_checks_status_values` CHECK (((status)::text = ANY ((ARRAY['pending'::character varying, 'passed'::character varying, 'failed'::character varying])::text[])))

#### `public.idempotency_keys`

- **ORM model:** IdempotencyKey
- **Usage:** Read/written in app (6 call sites)
- **Primary key:** (id) — type UUID
- **Tenant / ownership columns:** none (corporate or none)
- **Row level security:** not enabled, not forced
  - no policy
- **Foreign keys:** none
- **Unique constraints:** `uq_idempotency_key` (key, endpoint, actor_id)
- **Unique indexes:** `uq_idempotency_key` (key, endpoint, actor_id)
- **Non-unique indexes:** `ix_idempotency_keys_key` (key)
- **CHECK constraints:** none

#### `public.positions`

- **ORM model:** Position
- **Usage:** Read/written in app (15 call sites)
- **Primary key:** (id) — type UUID
- **Tenant / ownership columns:** none (corporate or none)
- **Row level security:** not enabled, not forced
  - no policy
- **Foreign keys:**
  - `positions_department_id_fkey`: (department_id) -> `core.departments` (id) ON DELETE CASCADE
- **Unique constraints:** `positions_code_key` (code)
- **Unique indexes:** `positions_code_key` (code)
- **Non-unique indexes:** `ix_positions_department_id` (department_id)
- **CHECK constraints:** `ck_positions_status_values` CHECK (((status)::text = ANY ((ARRAY['active'::character varying, 'inactive'::character varying, 'archived'::character varying])::text[])))

#### `public.reporting_relationships`

- **ORM model:** ReportingRelationship
- **Usage:** Read/written in app (10 call sites)
- **Primary key:** (id) — type UUID
- **Tenant / ownership columns:** none (corporate or none)
- **Row level security:** not enabled, not forced
  - no policy
- **Foreign keys:**
  - `fk_reporting_manager_role`: (manager_role_id) -> `core.agent_roles` (id) ON DELETE SET NULL
  - `fk_reporting_subordinate_role`: (subordinate_role_id) -> `core.agent_roles` (id) ON DELETE CASCADE
- **Unique constraints:** none
- **Unique indexes:** none
- **Non-unique indexes:** `ix_reporting_relationships_manager_role_id` (manager_role_id); `ix_reporting_relationships_subordinate_role_id` (subordinate_role_id)
- **CHECK constraints:** `ck_reporting_relationships_relationship_type_values` CHECK (((relationship_type)::text = ANY ((ARRAY['direct'::character varying, 'functional'::character varying])::text[]))); `relationship_type` CHECK (((relationship_type)::text = ANY ((ARRAY['direct'::character varying, 'functional'::character varying])::text[])))

#### `public.role_permissions`

- **ORM model:** RolePermission
- **Usage:** Read/written in app (9 call sites)
- **Primary key:** (role_id, permission_id) — type UUID
- **Tenant / ownership columns:** none (corporate or none)
- **Row level security:** not enabled, not forced
  - no policy
- **Foreign keys:**
  - `role_permissions_permission_id_fkey`: (permission_id) -> `security.permission_catalog` (id) ON DELETE CASCADE
  - `role_permissions_role_id_fkey`: (role_id) -> `public.roles` (id) ON DELETE CASCADE
- **Unique constraints:** none
- **Unique indexes:** none
- **Non-unique indexes:** none beyond the primary key
- **CHECK constraints:** none

#### `public.roles`

- **ORM model:** Role
- **Usage:** Read/written in app (15 call sites)
- **Primary key:** (id) — type UUID
- **Tenant / ownership columns:** none (corporate or none)
- **Row level security:** not enabled, not forced
  - no policy
- **Foreign keys:** none
- **Unique constraints:** `roles_code_key` (code)
- **Unique indexes:** `roles_code_key` (code)
- **Non-unique indexes:** none beyond the primary key
- **CHECK constraints:** none

#### `public.user_roles`

- **ORM model:** UserRole
- **Usage:** Read/written in app (10 call sites)
- **Primary key:** (user_id, role_id) — type UUID
- **Tenant / ownership columns:** user_id
- **Row level security:** not enabled, not forced
  - no policy
- **Foreign keys:**
  - `user_roles_role_id_fkey`: (role_id) -> `public.roles` (id) ON DELETE CASCADE
  - `user_roles_user_id_fkey`: (user_id) -> `identity.users` (id) ON DELETE CASCADE
- **Unique constraints:** none
- **Unique indexes:** none
- **Non-unique indexes:** none beyond the primary key
- **CHECK constraints:** none

#### `public.user_sessions`

- **ORM model:** UserSession
- **Usage:** Read/written in app (10 call sites)
- **Primary key:** (id) — type UUID
- **Tenant / ownership columns:** tenant_id, user_id
- **Row level security:** ENABLED, FORCED
  - policy `tenant_isolation` (ALL) USING `((COALESCE(current_setting('app.corporate_scope'::text, true), 'off'::text) = 'on'::text) OR (tenant_id = (NULLIF(current_setting('app.tenant_id'::text, true), ''::text))::uuid))` WITH CHECK `((COALESCE(current_setting('app.corporate_scope'::text, true), 'off'::text) = 'on'::text) OR (tenant_id = (NULLIF(current_setting('app.tenant_id'::text, true), ''::text))::uuid))`
- **Foreign keys:**
  - `user_sessions_tenant_id_fkey`: (tenant_id) -> `core.clients` (id) ON DELETE CASCADE
  - `user_sessions_user_id_fkey`: (user_id) -> `identity.users` (id) ON DELETE CASCADE
- **Unique constraints:** `user_sessions_token_id_key` (token_id)
- **Unique indexes:** `user_sessions_token_id_key` (token_id)
- **Non-unique indexes:** `ix_user_sessions_tenant_id` (tenant_id); `ix_user_sessions_token_id` (token_id); `ix_user_sessions_user_id` (user_id)
- **CHECK constraints:** none

#### `security.agent_tool_grants`

- **ORM model:** No ORM model
- **Usage:** Unused (no reference outside its migration)
- **Primary key:** (id) — type UUID
- **Tenant / ownership columns:** none (corporate or none)
- **Row level security:** not enabled, not forced
  - no policy
- **Foreign keys:**
  - `fk_agent_tool_grants_agent_role_id`: (agent_role_id) -> `core.agent_roles` (id) ON DELETE SET NULL
- **Unique constraints:** none
- **Unique indexes:** none
- **Non-unique indexes:** none beyond the primary key
- **CHECK constraints:** none

#### `security.approval_policies`

- **ORM model:** ApprovalPolicy
- **Usage:** Read/written in app (8 call sites)
- **Primary key:** (id) — type UUID
- **Tenant / ownership columns:** none (corporate or none)
- **Row level security:** not enabled, not forced
  - no policy
- **Foreign keys:** none
- **Unique constraints:** `approval_policies_activity_key` (activity)
- **Unique indexes:** `approval_policies_activity_key` (activity)
- **Non-unique indexes:** none beyond the primary key
- **CHECK constraints:** `ck_approval_policies_approval_type_values` CHECK (((approval_type)::text = ANY ((ARRAY['founder'::character varying, 'client'::character varying, 'external_professional'::character varying])::text[]))); `ck_approval_policies_authority_level_values` CHECK (((authority_level)::text = ANY ((ARRAY['level_1_autonomous'::character varying, 'level_2_controlled'::character varying, 'level_3_human_or_client_approval'::character varying, 'level_4_human_only'::character varying])::text[])))

#### `security.permission_catalog`

- **ORM model:** Permission
- **Usage:** Read/written in app (12 call sites)
- **Primary key:** (id) — type UUID
- **Tenant / ownership columns:** none (corporate or none)
- **Row level security:** not enabled, not forced
  - no policy
- **Foreign keys:** none
- **Unique constraints:** none
- **Unique indexes:** `uq_permission_catalog_code` (permission_code)
- **Non-unique indexes:** none beyond the primary key
- **CHECK constraints:** none

#### `security.system_controls`

- **ORM model:** SystemControl
- **Usage:** Read/written in app (2 call sites)
- **Primary key:** (control_code) — type VARCHAR(60)
- **Tenant / ownership columns:** none (corporate or none)
- **Row level security:** not enabled, not forced
  - no policy
- **Foreign keys:**
  - `system_controls_engaged_by_fkey`: (engaged_by) -> `identity.users` (id) ON DELETE SET NULL
  - `system_controls_released_by_fkey`: (released_by) -> `identity.users` (id) ON DELETE SET NULL
- **Unique constraints:** none
- **Unique indexes:** none
- **Non-unique indexes:** none beyond the primary key
- **CHECK constraints:** none
