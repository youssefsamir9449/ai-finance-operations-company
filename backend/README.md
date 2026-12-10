# AI-COS API — Phase 1 Foundation

Backend for the AI Company Operating System described in **ACOS-001 v1.0** and
**TIS-001 v1.0** (`docs/` in the repository root). This is Phase 1 only, as
ACOS-001 Part 18 defines it: authentication, organization registry, department
registry, agent registry, client registry, database foundation and permission
management.

The repository layout follows TIS-001 Part 3.1 (`backend/`, `frontend/`,
`workers/`, `integrations/`, `shared-contracts/`, `infrastructure/`,
`documentation/`). Where TIS-001 and ACOS-001 disagree on implementation detail,
TIS-001 is followed and the choice is recorded in "TIS-001 conformance" below.

The web app in `frontend/src/` was untouched when this README was written, and the static prototype remains standalone. Since Milestone 7 the live application (`frontend/src/live/`) is served by this API at `/app` and calls it directly (`docs/milestone-7-frontend.md`). *(Annotation added 2026-12-11, replacing "Nothing here is imported by it yet".)*

## Stack

| Piece | Version | Source |
|---|---|---|
| Python + FastAPI | FastAPI 0.162.5 | ACOS-001 Part 3.1 |
| PostgreSQL | 16 | Part 3.1, Part 10.1 |
| SQLAlchemy + Alembic | 2.0.58 / 1.20.1 | Part 10 |
| JWT bearer auth | PyJWT 2.3.0, bcrypt 5.1.0 | Part 15.1 |
| pytest | 9.2.0 | Part 17.3 automated tests |

## Run it from scratch

Requires Python 3.10+ and a PostgreSQL 14+ server.

```bash
cd backend
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements-dev.txt

cp .env.example .env          # then fill in the values
```

In `.env` you need, at minimum:

```ini
DATABASE_URL=postgresql+psycopg2://acos_app:APP_PASSWORD@localhost:5432/acos
DATABASE_ADMIN_URL=postgresql+psycopg2://acos_owner:OWNER_PASSWORD@localhost:5432/acos
JWT_SECRET=<32+ random characters>
BOOTSTRAP_FOUNDER_EMAIL=<the founder's login email>
BOOTSTRAP_FOUNDER_PASSWORD=<a password of 12+ characters>
```

The two database roles must exist before migrating:

```bash
psql -U postgres -c "CREATE ROLE acos_owner LOGIN PASSWORD 'OWNER_PASSWORD';"
psql -U postgres -c "CREATE ROLE acos_app LOGIN PASSWORD 'APP_PASSWORD' NOSUPERUSER NOBYPASSRLS;"
psql -U postgres -c "CREATE DATABASE acos OWNER acos_owner;"
```

Then create the schema, seed it and serve:

```bash
python -m alembic upgrade head      # migrations run as acos_owner
python -m app.shared.seed.bootstrap        # organization, departments, 81 roles, approval matrix
python -m uvicorn app.main:app --port 8000
```

Open http://localhost:8000/docs, or log in directly:

```bash
curl -s -X POST localhost:8000/api/v1/auth/login \
  -H 'Content-Type: application/json' \
  -d '{"email":"FOUNDER_EMAIL","password":"FOUNDER_PASSWORD"}'
```

Run the tests (they start their own PostgreSQL, migrate and seed it):

```bash
pytest -q
```

### Without Docker (bundled PostgreSQL)

`infrastructure/dev/` runs the same stack with neither Docker nor a system
PostgreSQL. `pgserver` — the wheel the test suite already uses to bring its own
server — runs PostgreSQL 16 on a unix socket inside `.pgdata/`, so nothing is
installed system-wide and nothing runs as root.

`boot.py` starts the server, creates the two roles and the database, runs the
migrations and seeds the foundation; every step is idempotent, so a re-run
reuses whatever already exists. Dev passwords default to the role names
(override with `ACOS_OWNER_PASSWORD` / `ACOS_APP_PASSWORD`). `start.sh` runs
`boot.py`, serves the API on `ACOS_API_PORT` (default 8000) with
`DATABASE_URL` / `DATABASE_ADMIN_URL` exported to match the server that just
started, and starts `watchdog.py`, which restarts the API or the database when
either falls over. `backend/.env` is still needed for the identity values
(`JWT_SECRET`, the founder bootstrap account, `CORS_ORIGINS`).

```bash
pip install -r backend/requirements-dev.txt    # pgserver rides along as a dev dep
cp backend/.env.example backend/.env           # fill in the identity values
infrastructure/dev/start.sh                   # ACOS_API_PORT=3000 to change the port
```

### Docker Compose

From the repository root:

```bash
export POSTGRES_OWNER_PASSWORD=... ACOS_APP_PASSWORD=...
cp backend/.env.example backend/.env     # fill it in
docker compose up --build
```

The API container runs `alembic upgrade head` and the seeder before serving.

> The compose file is committed but has not been executed: Docker was not
> available in the environment where this was built. Everything else in this
> README was run against a real PostgreSQL 16 server.

## Schema

32 tables (plus Alembic's own `alembic_version`) is the Phase 1 count. The schema has grown since — 67 modelled tables at the remediation baseline — and the generated `docs/data-dictionary.md` is the authority for the current inventory. Column names follow TIS-001
Part 4.3 wherever it names a column; ACOS-001-only additions are marked below.
The grouping table that follows is the Phase 1 record. *(Annotation added 2026-12-11.)*

| Group | Tables |
|---|---|
| Corporate organization | `organizations`, `departments`, `positions` (ACOS-001 Part 4.1 only), `reporting_relationships` |
| Agent management | `agent_roles`, `agent_instances`, `agent_versions`, `agent_prompts`, `agent_tool_profiles`, `agent_permissions` |
| Client management | `clients`, `client_entities`, `client_contacts`, `engagements`, `contracts`, `service_packages`, `service_scopes`, `client_accounting_configurations`, `client_readiness_checks` |
| Approval management | `approval_policies`, `approval_requests`, `approval_decisions` |
| Identity and permission | `users`, `client_users`, `user_sessions`, `roles`, `permissions`, `role_permissions`, `user_roles`, `idempotency_keys` |
| Audit | `audit_events`, `access_logs` |

Not in Phase 1 (Part 18 puts them later): tasks, workflows, documents,
knowledge, finance operations, cost records. *(Annotation 2026-12-11: tasks,
workflow tables, documents, finance preparation records, reporting and cost
records now exist from Milestone 4 onward — see `docs/data-dictionary.md` and
the milestone records. The line is kept as the Phase 1 record.)*

## Tenancy

`clients.id` is the tenant id. Every tenant-scoped table carries `tenant_id` and has
row level security enabled **and forced**, with policies keyed to two
session settings the server sets per request; `backend/tests/test_rls_coverage.py`
walks the live catalog and fails any client-scoped table without forced RLS and a
policy (the count was twelve at Phase 1 and grew with every migration). *(Annotation 2026-12-11.)*

* `app.tenant_id` — the caller's tenant, from the persisted user record.
* `app.corporate_scope` — `on` only for the founder.

The runtime role `acos_app` owns no table and has no `BYPASSRLS`. Migrations
and seeding use `acos_owner`. Application checks (`ensure_tenant_access`) run
alongside the database policies, as Part 7.3 requires both.

## Permissions

40 permission codes (`read`, `prepare`, `controlled_write`, `restricted_action`
across the API groups; Milestone 6 raised the Phase 1 count of 36, and
`backend/tests/test_seed_source.py` holds the catalog at 40). Every route declares the code it needs; permissions are
read from the database on each request, so a revoked grant stops working
immediately instead of living on inside an issued token.

## Approvals

Three approval types (Part 8.3): `founder`, `client`, `external_professional`.
A restricted action must present an approved request whose stored fingerprint
matches the action, target, amount, currency and beneficiary being executed.
Change any of those and the request is refused with a demand for a new
approval (Part 8.4).

Founder approvals can only be decided by a founder. Client approvals can only
be decided by a user inside that client's tenant — the founder is not a
substitute for the client's own decision-maker (Master Blueprint Part 11.2).
External professional approvals are refused in Phase 1 because no external
professional identity exists yet.

## Identity provider

`AUTH_PROVIDER=local` (default) issues JWTs after a password check.
`AUTH_PROVIDER=oidc` verifies a bearer token from an external OIDC provider
against its JWKS, issuer and audience, then maps the subject to a local user.
Routers only ever see a `Principal`, so switching is configuration, not a
rewrite. See "Deviations" in the project notes: a real OIDC provider is not
provisioned in Phase 1.

## Endpoints

| Area | Routes |
|---|---|
| Identity | `GET /auth/me`, `POST /auth/logout`, `GET /auth/sessions`, `DELETE /auth/sessions/{id}`, `POST /auth/login`, `POST /auth/token`, `GET /auth/users` |
| Organization | `GET /organization`, `GET /organization/chart` (alias `/org-chart`), `/departments`, `/positions`, `/reporting-relationships`, `/organizations` |
| Agents | `/agents`, `/agents/{id}`, `/agents/{id}/activate`, `/agents/{id}/suspend`, `/agents/{id}/status`, `/agents/{id}/versions`, `/agents/{id}/permissions`, `/agent-instances` |
| Clients | `/clients`, `/clients/{id}`, `/clients/{id}/status`, `/clients/{id}/readiness`, `/clients/{id}/entities`, `/clients/{id}/contacts`, `/clients/{id}/engagements`, `/clients/{id}/contracts`, `/clients/{id}/services` (alias `/service-scopes`), `/clients/{id}/accounting-configuration` |
| Permissions | `/permissions`, `/roles`, `/roles/{id}/permissions`, `/users`, `/users/{id}/roles` |
| Approvals | `/approval-policies`, `/approvals`, `/approvals/{id}`, `/approvals/{id}/approve`, `/approvals/{id}/reject`, `/approvals/{id}/expire`, `/approvals/{id}/decide`, `/approvals/{id}/decisions` |
| Health | `/health`, `/health/db` |

All under `API_PREFIX` (default `/api/v1`).

## Response envelope

Every JSON response is wrapped once, in middleware (TIS-001 Part 6.2):

```json
{"success": true, "data": {}, "meta": {"request_id": "…", "timestamp": "…Z"}, "error": null}
{"success": false, "data": null, "meta": {"request_id": "…"},
 "error": {"code": "PERMISSION_DENIED", "message": "…", "details": {}}}
```

`X-Request-ID` echoes `meta.request_id`. Error codes: `VALIDATION_ERROR`,
`UNAUTHORIZED`, `PERMISSION_DENIED`, `NOT_FOUND`, `CONFLICT`, `RULE_VIOLATION`,
`APPROVAL_REQUIRED`, `IDEMPOTENCY_KEY_REUSED`, `INTERNAL_ERROR`.

## Idempotency

Any `POST`/`PUT`/`PATCH`/`DELETE` accepts `Idempotency-Key`. The first response
is stored (`idempotency_keys`); a repeat with the same key and payload returns
the stored response, and a repeat with a different payload returns 409
`IDEMPOTENCY_KEY_REUSED` (TIS-001 Part 7.4).

## TIS-001 conformance

Milestones 1-3 (Application Foundation, Organization & Agent Registry, Client &
Tenant Management) are aligned with TIS-001:

* **Part 3.1 layout** — `backend/app/core`, `backend/app/modules/<module>`,
  `agent_runtime/`, `workflow_engine/`, `tool_gateway/`, `approval_engine/`,
  `security_engine/`, `shared/`, `backend/migrations`, `backend/tests`, plus
  `workers/`, `integrations/`, `shared-contracts/`, `infrastructure/`,
  `documentation/` at the repository root and the web app in `frontend/`.
* **Part 4.3 columns** — `departments.department_code/department_name`,
  `agent_roles.agent_code/agent_name/manager_role_id`,
  `agent_versions.version_number/system_prompt/input_schema/output_schema/configuration/approval_status/approved_at`,
  `agent_instances.client_id/instance_name/runtime_profile`,
  `clients.client_code/organization_name/country_code/preferred_language/reporting_currency/timezone`,
  `client_entities.country_code/reporting_framework/fiscal_year_end/status`,
  `engagements.engagement_code/contract_id/package_id/start_date/end_date`,
  `service_scopes.service_code/transaction_limit/bank_account_limit/delivery_frequency/sla_configuration`,
  `reporting_relationships.subordinate_role_id/manager_role_id/relationship_type(direct|functional)/valid_from/valid_until`,
  `organizations.base_currency/timezone`.
* **Part 4.4 rules** — monetary columns are `NUMERIC`, timestamps are
  `TIMESTAMPTZ`, JSONB only for configuration and schemas, and the Part 4.4
  index list is created for the tables that exist.
* **Part 4.5 tenant-safe relationships** — `engagements` and `contracts` carry a
  unique `(client_id, id)`, and `service_scopes(client_id, engagement_id)` /
  `engagements(client_id, contract_id)` are composite foreign keys, so the
  database rejects a cross-client parent.
* **Part 5** — row level security is enabled and forced on every tenant table;
  the runtime role is not the owner and has no `BYPASSRLS`; tenant context is
  transaction scoped.
* **Part 6** — the response envelope, `/organization`, `/organization/chart`,
  `/agents/{id}/activate`, `/agents/{id}/suspend`, `/clients/{id}/services`,
  `/approvals/{id}/approve|reject|expire` and the `/auth` session endpoints.
* **Part 7** — `payload_hash` binding on approvals, and `Idempotency-Key`.

Deliberate deviations, all in ACOS-001's favour or documented as open:

1. **`positions` stays.** TIS-001 Part 4.3 A has no positions table, but
   ACOS-001 Part 4.1 requires a Position ID in the agent registry. The table is
   kept and `agent_roles.position_id` points at it; reporting lines themselves
   follow TIS-001 and link roles.
2. **`users` is not tenant scoped.** Authentication happens before any tenant is
   known, so a tenant predicate on `users` would make login impossible. Portal
   identities carry their tenant in `client_users`, which is tenant scoped.
3. **Local password authentication still exists** for development. TIS-001 Part
   6.3 requires OIDC and forbids custom auth protocols; `AUTH_PROVIDER=oidc`
   validates issuer, audience, signature, expiry and claims against the
   provider's JWKS, and `assert_runtime_safe()` refuses to start in production
   with the local provider.
4. **`/approvals/{id}/decide` is kept** as an alias beside the Part 6.9
   `approve`/`reject` endpoints, and `/org-chart`, `/service-scopes` remain as
   aliases of the Part 6 paths.
5. **The Phase 1 build did not create** `agent_runs`, `tasks`, `workflows`,
   `documents`, `knowledge`, `exceptions`, `integration_connections`,
   `tool_execution_logs`, `security_incidents`,
   `usage_records`, `cost_records`, `system_health_events`:
   TIS-001 Part 20 puts them in Milestone 4 and later. *(Annotation 2026-12-11:
   tasks, workflow tables, documents, exceptions, agent runs, usage and cost
   records and the knowledge tables now exist; `integration_connections`,
   `tool_execution_logs`, `security_incidents` and `system_health_events` still
   do not. `docs/data-dictionary.md` is the current inventory.)*
6. **`client_users` columns are minimal** (`client_id`, `user_id`, `status`):
   TIS-001 lists the table but not its columns.
7. **Database role separation is partial in development**: the migration role
   and the runtime role exist and are separated; the read-only reporting, backup
   and restricted-integration roles are created by
   `infrastructure/docker/init/01-runtime-role.sh` and granted by migration 0003
   when present.

## Seed data

| Entity | Rows | Source |
|---|---|---|
| Organization | 1 | Master Blueprint title |
| Departments | 7 | Master Blueprint Part 2 |
| Positions | 81 | one per role |
| Agent roles | 81 | Agent Workforce Specification v1.0 |
| Reporting relationships | 81 | `Reports To` of each role |
| Approval policies | 11 | Master Blueprint Part 11.2 |
| Permissions | 40 | Part 8.2 categories across the API groups (Milestone 6 raised the initial 36) |
| Roles | 6 | founder + five client portal roles (Part 13.3) |
| Clients | 0 | the documents describe no client |

Fields a document does not state are stored as `NULL`. Which fields those are,
and every derived mapping, is listed in `app/shared/seed/data/SOURCES.md`.

## Phase 2 seams

*(Annotation 2026-12-11: the paths below were the Phase 1 file layout. The seams
they pointed at now live at `app/core/approvals.py` — the approval gate used by
promotion, release and posting confirmation; `app/modules/agents/models.py` —
agent versions, prompts and tool profiles; and `app/modules/identity/provider.py`
— the OIDC provider. The TIS-001 Part 3.1 packages `agent_runtime/`,
`workflow_engine/`, `tool_gateway/`, `approval_engine/` and `security_engine/`
exist beside `modules/`. The original Phase 1 record follows.)*

* `app/services/approval.py` — the gate Phase 4's approval interface calls.
* `app/models/agent.py` — `agent_versions`, `agent_prompts`,
  `agent_tool_profiles` are in place for the Phase 3 runtime.
* `app/core/identity.py` — OIDC provider ready to be switched on.
* `app/modules/agents/router.py` — `AgentPermission` rows carry `client_scope`,
  `engagement_scope`, `data_classification` and `approval_type` for the
  Tool Gateway.
