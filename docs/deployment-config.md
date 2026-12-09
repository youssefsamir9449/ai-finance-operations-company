# Deployment configuration and environment guards

Everything here is configuration that is **ready but never provisioned**. No
Railway service, Auth0 tenant, Backblaze bucket or paid account exists. The
parts that can be proven locally are proven by tests; the parts that need those
accounts are listed at the end as unproven.

Founder decisions recorded on 2026-12-09 are the source for every value below.

## Target topology (not provisioned)

| Piece | Decision |
| --- | --- |
| Host | Railway Pro, region `europe-west4-drams3a` (Amsterdam). No VPS. |
| Services | Backend API, Agent Workers, Workflow Workers, PostgreSQL 19, Redis. |
| Volumes | Persistent volume for PostgreSQL and for document storage. |
| Environments | Development, Staging, Production, kept separate. |
| PostgreSQL | Pinned to 19. If the Railway template does not offer 19, use the official PostgreSQL 19 image with a persistent volume and document the backup/PITR differences. |
| SLA | Railway publishes no uptime SLA, so this is a pilot platform, not a guaranteed-availability financial service. |

The repository carries no Railway project file: a service definition written
without an account to test it against would be a guess, and the deployment
differences (backup and PITR behaviour) depend on which image the account can
actually run.

## Environment guards (implemented, tested)

`app/core/config.py` refuses to boot when the environment and configuration
disagree, and `app/core/pg_version.py` refuses to run against the wrong server.

| Guard | Behaviour | Test |
| --- | --- | --- |
| Local auth outside Development | `ENVIRONMENT=staging|production` with `AUTH_PROVIDER=local` raises at startup. Auth0 (OIDC) is required there, with `OIDC_ISSUER` and `OIDC_AUDIENCE`. | `tests/test_deployment_guards.py` |
| Weak JWT secret | A secret shorter than 32 characters or the development default is refused outside Development. | same |
| PostgreSQL 19 pin | `assert_postgres_19` reads `SELECT version()` and raises unless the major version is 19. It runs before Alembic applies any migration (`migrations/env.py`) and when the API process starts (`app/main.py`). | same |
| Version override | `ALLOW_POSTGRES_VERSION_MISMATCH` is refused in Staging and Production, and the guard re-checks the environment itself so the override cannot be smuggled in. | same |
| Real client data | While `ALLOW_REAL_CLIENT_DATA` is off, `POST /clients` refuses any record whose `data_classification` is not `synthetic`. The column is a code-only addition to `core.clients`. | same |
| Secrets | Nothing secret is in the repository; every value comes from the environment. | `.gitignore`, `.env.example` |

This sandbox runs PostgreSQL 16, so the test suite sets
`ALLOW_POSTGRES_VERSION_MISMATCH=true` and `ENVIRONMENT=test`. That is the only
place the override is used, and the guard's refusal path is itself tested.

## Identity

- Staging and Production: Auth0 as the OIDC provider. Founder account with
  mandatory MFA; client users as members of their Auth0 Organization; the
  backend maps the Auth0 subject to `identity.users` and the organization to the
  client membership.
- Development: local password auth, the provider this repository ships.
- Application RBAC and client isolation stay inside AI-COS. Auth0 is identity,
  not authorization.
- Google Workspace SSO is a later connection, not now.

The OIDC path exists in `app/modules/identity/provider.py`; the Auth0 tenant
itself is unproven because no tenant exists.

## Cost limits

The limits are data, not settings: `monitoring.budgets` seeded from
`app/shared/seed/data/budgets.json`.

| Scope | Per run | Daily | Monthly |
| --- | --- | --- | --- |
| Company | — | 3 USD | 75 USD |
| FO-02 canary | 0.25 USD | 0.50 USD | 10 USD |
| Manager / coordinator category | — | 1 USD | 20 USD |
| Standard specialist category | — | 0.50 USD | 10 USD |
| Document / research heavy category | — | 2 USD | 30 USD |

FO-02 also carries 2 retries and 10 tool calls per task.

Thresholds: 70% warns (the run proceeds and the warning is written on the run),
85% throttles (a new run is refused unless it is marked critical), 100% is a
hard stop for new runs. Raising a limit needs an approval request that is
approved by a second founder, and the change is audited
(`POST /budgets/{code}/request-increase`, then `/increase`).

Cost is attributed per agent, client, workflow and model:
`monitoring.cost_records` now carries `model_name` alongside `agent_instance_id`,
`client_id` and `workflow_run_id`.

## Backups and recovery (scripts not written yet)

- Nightly encrypted logical PostgreSQL backups to Backblaze B2 (EU Central,
  S3-compatible), retention 35 daily, 12 weekly, 12 monthly.
- Object Lock in Governance mode for 30 days, only after a test on a scratch
  bucket; backup credentials kept separate from application credentials.
- RPO 1 hour only once PITR or WAL archiving is implemented and verified. Until
  then a nightly backup gives a day-level RPO. RTO 8 hours, monthly restore
  drill.

These are documented decisions; no backup script, bucket or drill exists yet,
and nothing has been run against B2.

## Egyptian data-protection gate

No real client financial data until the privacy, cross-border transfer,
contractual and retention reviews are done. The `ALLOW_REAL_CLIENT_DATA` guard
enforces this in code; turning it on is a Founder decision.

## What stays unproven until the accounts exist

1. Railway services, volumes, and the PostgreSQL 19 image (no account).
2. Auth0 tenant, MFA policy, Organizations and the OIDC mapping (no tenant).
3. Backblaze B2 buckets, Object Lock, backup and restore scripts, the restore
   drill, and therefore the RPO/RTO claims.
4. Anything about Railway's backup and PITR behaviour, which the founder asked
   to document as a difference.
5. Postgres 19 itself: this sandbox has 14 and 16 only, so every test runs on 16
   with the override on.
