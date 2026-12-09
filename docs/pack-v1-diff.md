# Database Build Pack v1.0: execution record, diff and reconciliation

Source: `aifo_database_build_pack_v1.0` (supplied 9 December 2026 as a 34 KB zip,
`file-264404ad.bin`). The pack's own README says its SQL was only statically
reviewed and never executed against a live PostgreSQL, so it was treated as
untested input. This file records what actually ran, what broke, how the pack
differs from our schema, and what was adopted.

## 1. What ran

| Item | Value |
| --- | --- |
| Server | PostgreSQL 16.2 (bundled `pgserver`), not 19 |
| uuidv7() | shim installed in the scratch database before the migrations, copied from `backend/app/core/uuidv7.py`; the pack's own files were not modified |
| Database | scratch `aifo`, never the working database |
| Roles | created by `sql/bootstrap/0000_create_group_roles.sql` as a superuser |
| Migrations | each `.sql` file run by `psql -v ON_ERROR_STOP=1` after `SET ROLE aifo_owner`, the same role the pack's Alembic wrapper assumes |
| Python | 3.10, SQLAlchemy 2.x, Alembic 1.x, psycopg 3.3.10 |

Results, in the pack's own order:

| Step | Exit | Result |
| --- | --- | --- |
| `sql/bootstrap/0000_create_group_roles.sql` | 0 | four NOLOGIN group roles created |
| `sql/migrations/0001_core.sql` | 0 | schemas and core tables created |
| `sql/migrations/0002_operations.sql` | 0 | operational, document, finance, audit and monitoring tables created |
| `sql/migrations/0003_seed_reference_data.sql` | 0 | 1 organization, 7 departments, 81 agent roles, 12 services, 6 packages, 10 workflows |
| `sql/migrations/0004_security_rls.sql` | 0 | grants, 36 tables with row level security enabled and forced |
| `sql/migrations/0005_indexes_and_integrity.sql` | 0 | 38 indexes, 2 functions, 4 triggers |
| `sql/tests/schema_acceptance.sql` | **3** | failed on the last statement, see 1.1 |
| `sql/tests/validate_seed.sql` | 0 | passed |
| `sql/tests/rls_isolation.sql` | 0 | passed: tenant A sees only its own document, a cross-tenant insert is refused, `aifo_api_runtime` is neither SUPERUSER nor BYPASSRLS |
| `tests/test_seed_contract.py` | 0 | 3 passed (static, no database) |

The database ends with 54 base tables and 558 columns across
`core, identity, security, ops, docs, knowledge, finance, integrations, audit,
monitoring`. That matches the pack's stated 54.

### 1.1 Failure: `schema_acceptance.sql`

```
psql:.../sql/tests/schema_acceptance.sql:29: ERROR:  column "forcerowsecurity" does not exist
LINE 1: SELECT schemaname, tablename, rowsecurity, forcerowsecurity
                                                   ^
HINT:  Perhaps you meant to reference the column "c.relforcerowsecurity".
```

This is a defect in the pack, not a PostgreSQL 16 limitation: the `pg_tables`
view has only `rowsecurity` in PostgreSQL 19 as well
(<https://www.postgresql.org/docs/19/view-pg-tables.html>), and `FORCE ROW LEVEL
SECURITY` is exposed as `pg_class.relforcerowsecurity`. The failure does not
block anything else: it is the file's last statement, and the missing-table
check before it passed. With that one word replaced in a copy
(`/tmp/acceptance_fixed.sql`, pack untouched) the script runs and lists the 36
tables whose RLS is enabled and forced.

### 1.2 Failure: the Alembic wrapper

```
python -m alembic upgrade head   # DATABASE_URL=postgresql+psycopg://...@/aifo_wrap
psycopg.errors.ObjectInUse: cannot CREATE INDEX "agent_roles" because it has pending trigger events
```

`alembic/env.py` sets `transaction_per_migration=False` and each revision
executes its whole `.sql` file in one transaction, so the seed rows inserted by
0003 leave pending foreign-key trigger events that block the `CREATE INDEX`
statements in 0005. The run is atomic, so the failed attempt left **0 tables**:
the wrapper as shipped cannot produce a database at all.

With `transaction_per_migration=True` in a copy of the pack, the wrapper reaches
`0005_indexes (head)` and produces the same 54 tables and the same seed rows as
the `psql` route. That one line is the whole difference.

### 1.3 Minor: the wrapper's logging

Every log record raises `Logging error: TypeError: not enough arguments for
format string`, because the formatters in `alembic.ini` combine `%(levelname)s`
with `%`-style placeholders Alembic passes positionally. Cosmetic: the migration
still completes.

### 1.4 What stayed unverified

* PostgreSQL 19 itself. Only 14 and 16 are installable in this environment, so
  everything above is 16 plus the uuidv7() shim.
* `docker-compose.yml` and the pack's container path: `docker info` fails here.

## 2. Diff against our schema

Numbers before reconciliation: pack 54 tables / 558 columns, ours 52 / 671.
After: ours 55 / 693, and every pack table exists.

### 2.1 Tables

* Pack only: `core.service_catalog`, `core.package_services`,
  `core.package_prices`. Adopted (see 3).
* Ours only: `ops.task_handoffs` (Milestone 4 engine). Kept.

### 2.2 Columns on the 51 shared tables

28 tables differ. The pattern in almost every case is the same: our tables carry
`tenant_id`, `created_at`, `updated_at`, `record_version`, retry and lease
columns that the pack does not have, because our RLS policies, the API and the
workflow engine read them. The pack's tables carry `client_id` where we carry
`tenant_id`.

Where the pack is newer or more specific, and what happened:

| Pack column | Ours | Decision |
| --- | --- | --- |
| `ops.agent_runs.agent_role_id` (NOT NULL) | derived from the version | adopted: column added, backfilled from `core.agent_versions`, made NOT NULL with an FK; the runner now writes it |
| `knowledge.knowledge_versions.client_id` | absent | adopted as a nullable FK to `core.clients` |
| `core.service_packages.package_code VARCHAR(60)` | `VARCHAR(32)` | adopted: widened |
| `core.service_packages` CHECKs on market, transactions, bank accounts | absent | adopted |
| `core.engagements.package_id` | `service_package_id` | kept ours: same concept, and `service_package_id` is the DBI-001 name the code and API use |
| `ops.approval_decisions.client_id` | `tenant_id` | kept ours: same concept, and every RLS policy reads `tenant_id` |
| `ops.exception_events.client_id`, `actor_type`, `actor_id` | absent | not adopted. `client_id` would duplicate the parent exception's client and needs the pack's composite FK; `actor_type`/`actor_id` raise a question about our audit convention (we record the actor on `audit.audit_events`) that is not mine to settle |

Where ours is better, and stayed:

* `core.agent_roles`: 21 further columns from the workforce specification
  (responsibilities, inputs, outputs, tools, authority, prohibitions, kpis,
  escalation, reporting fields).
* `ops.approval_requests`: amount, currency, beneficiary, evidence, policy,
  requesting agent, requester, execution status (DBI-001 Part 13).
* `ops.tasks`, `ops.workflow_runs`, `ops.workflow_steps`: retry policy, lease and
  `record_version` columns the Milestone 4 engine uses.
* `identity.users`: `password_hash` for local authentication, which the pack
  does not model.
* `security.approval_policies`: the Master Blueprint approval matrix columns.

Where they simply disagree, with no clear winner:

* Tenant context: the pack's policies read `app.current_client_id` and
  `app.actor_type`; ours read `app.tenant_id` and `app.corporate_scope`. Both
  cover the same 36 tables. Kept ours, because the API middleware, every
  repository and the test harness set ours.
* Package naming: the Master Blueprint's three packages are *Essential Finance
  Operations*, *Business Finance Operations* and *Finance Intelligence*. The pack
  names its six *Essential*, *Growth*, *Finance Partner* (Egypt) and the same
  three *International*. The tiers line up; the names do not.

## 3. What was adopted

Migration `0021_pack_catalogue` imports the pack's deltas into our own chain
(our chain is applied and tested; the pack's wrapper is not used):

* `core.service_catalog`, `core.package_services`, `core.package_prices`, exactly
  as the pack states them, with grants for the runtime role.
* `core.service_packages.package_code` widened to 60 characters, plus the pack's
  three CHECK constraints.
* `ops.agent_runs.agent_role_id` and `knowledge.knowledge_versions.client_id`.
* ORM models for the three new tables, and the package columns the ORM was
  missing (`market`, `currency`, `included_transactions`,
  `included_bank_accounts`, `package_configuration`, `starting_price`). The
  seeder could not have inserted a package before this: those columns existed in
  the database but not on the model.

Seeded from the pack's own seed values (`backend/app/shared/seed/data/catalogue.json`,
copied verbatim):

* 12 services `FIN-01` to `FIN-12`.
* 6 packages: `EG-ESSENTIAL` (EGP, 100 transactions, 1 bank account),
  `EG-GROWTH` (EGP, 300, 3), `EG-FINANCE-PARTNER` (EGP, 800, 5),
  `INT-ESSENTIAL` (USD, 100, 1), `INT-GROWTH` (USD, 300, 3),
  `INT-FINANCE-PARTNER` (USD, 800, 5). Status `draft`, as the pack's own default.

Left empty on purpose:

* `core.package_prices`: the pack seeds no price. No price is invented.
* `core.package_services`: the pack seeds no package-to-service links either.
* `core.service_packages.starting_price`: NULL for all six.

## 4. Test count

`cd backend && python3 -m pytest -q` → 113 passed, 1 skipped (the live model
call, skipped because no `OPENAI_API_KEY` is in the process).
