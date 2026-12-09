# AI-COS API — Phase 1 Foundation

Backend for the AI Company Operating System described in **ACOS-001 v1.0**
(`docs/` in the repository root). This is Phase 1 only, as Part 18 defines it:
authentication, organization registry, department registry, agent registry,
client registry, database foundation and permission management.

The web app in `frontend/src/` is untouched. Nothing here is imported by it yet.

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

### Docker Compose

From the repository root:

```bash
export POSTGRES_OWNER_PASSWORD=... ACOS_APP_PASSWORD=...
cp api/.env.example api/.env     # fill it in
docker compose up --build
```

The API container runs `alembic upgrade head` and the seeder before serving.

> The compose file is committed but has not been executed: Docker was not
> available in the environment where this was built. Everything else in this
> README was run against a real PostgreSQL 16 server.

## Schema

29 tables (plus Alembic's own `alembic_version`), grouped as ACOS-001 Part 10.2 names them.

| Group | Tables |
|---|---|
| Corporate organization | `organizations`, `departments`, `positions`, `reporting_relationships` |
| Agent management | `agent_roles`, `agent_instances`, `agent_versions`, `agent_prompts`, `agent_tool_profiles`, `agent_permissions` |
| Client management | `clients`, `client_entities`, `client_contacts`, `engagements`, `contracts`, `service_packages`, `service_scopes`, `client_accounting_configurations`, `client_readiness_checks` |
| Approval management | `approval_policies`, `approval_requests`, `approval_decisions` |
| Identity and permission | `users`, `roles`, `permissions`, `role_permissions`, `user_roles` |
| Audit | `audit_events`, `access_logs` |

Not in Phase 1 (Part 18 puts them later): tasks, workflows, documents,
knowledge, finance operations, cost records.

## Tenancy

`clients.id` is the tenant id. Twelve tables carry `tenant_id` and have
row level security enabled **and forced**, with policies keyed to two
session settings the server sets per request:

* `app.tenant_id` — the caller's tenant, from the persisted user record.
* `app.corporate_scope` — `on` only for the founder.

The runtime role `acos_app` owns no table and has no `BYPASSRLS`. Migrations
and seeding use `acos_owner`. Application checks (`ensure_tenant_access`) run
alongside the database policies, as Part 7.3 requires both.

## Permissions

36 permission codes: the nine API groups of Part 11.1 crossed with the four
action categories of Part 8.2 (`read`, `prepare`, `controlled_write`,
`restricted_action`). Every route declares the code it needs; permissions are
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
| Identity | `POST /auth/login`, `POST /auth/token`, `GET /auth/me`, `GET /auth/users` |
| Organization | `/organizations`, `/departments`, `/positions`, `/reporting-relationships`, `/org-chart` |
| Agents | `/agents`, `/agents/{id}`, `/agents/{id}/status`, `/agents/{id}/versions`, `/agents/{id}/permissions`, `/agent-instances` |
| Clients | `/clients`, `/clients/{id}`, `/clients/{id}/status`, `/clients/{id}/readiness`, `/clients/{id}/entities`, `/clients/{id}/contacts`, `/clients/{id}/engagements`, `/clients/{id}/contracts`, `/clients/{id}/service-scopes`, `/clients/{id}/accounting-configuration` |
| Permissions | `/permissions`, `/roles`, `/roles/{id}/permissions`, `/users`, `/users/{id}/roles` |
| Approvals | `/approval-policies`, `/approvals`, `/approvals/{id}`, `/approvals/{id}/decide`, `/approvals/{id}/decisions` |
| Health | `/health`, `/health/db` |

All under `API_PREFIX` (default `/api/v1`).

## Seed data

| Entity | Rows | Source |
|---|---|---|
| Organization | 1 | Master Blueprint title |
| Departments | 7 | Master Blueprint Part 2 |
| Positions | 81 | one per role |
| Agent roles | 81 | Agent Workforce Specification v1.0 |
| Reporting relationships | 81 | `Reports To` of each role |
| Approval policies | 11 | Master Blueprint Part 11.2 |
| Permissions | 36 | Part 8.2 × Part 11.1 |
| Roles | 6 | founder + five client portal roles (Part 13.3) |
| Clients | 0 | the documents describe no client |

Fields a document does not state are stored as `NULL`. Which fields those are,
and every derived mapping, is listed in `app/seed/data/SOURCES.md`.

## Phase 2 seams

* `app/services/approval.py` — the gate Phase 4's approval interface calls.
* `app/models/agent.py` — `agent_versions`, `agent_prompts`,
  `agent_tool_profiles` are in place for the Phase 3 runtime.
* `app/core/identity.py` — OIDC provider ready to be switched on.
* `app/modules/agents/router.py` — `AgentPermission` rows carry `client_scope`,
  `engagement_scope`, `data_classification` and `approval_type` for the
  Tool Gateway.
