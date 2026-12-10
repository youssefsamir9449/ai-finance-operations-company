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
| Services | Backend API, Agent Workers, Workflow Workers, PostgreSQL (16 now, 19 targeted), Redis. |
| Volumes | Persistent volume for PostgreSQL and for document storage. |
| Environments | Development, Staging, Production, kept separate. |
| PostgreSQL | Target is 19, and it is unverified: the suite and the local stack run 16. Provisioning 19 is not authorized yet; when it happens, the suite and the migration chain have to run there before the target becomes a claim. |
| SLA | Railway publishes no uptime SLA, so this is a pilot platform, not a guaranteed-availability financial service. |

The repository carries no Railway project file: a service definition written
without an account to test it against would be a guess, and the deployment
differences (backup and PITR behaviour) depend on which image the account can
actually run.

## The accepted ERPNext architecture (target state — added 2026-12-11)

*(Post-redesign documentation remediation. The section above records the platform-hosting decisions of 2026-12-09; this section records what the accepted architecture adds on top. Nothing in either section is provisioned. Note the tension this leaves: the checklist Decision Register lists the staging and production deployment platform as `Open` (FD-30), so the 2026-12-09 Railway choice is pending reconfirmation under the accepted architecture.)*

| Piece | Intended architecture (target state, none provisioned) |
| --- | --- |
| Central platform | One backend API, the founder dashboard, the client portal and the shared platform PostgreSQL database — the operational control plane, never a ledger. |
| Platform database | One shared PostgreSQL with forced row-level security per tenant (implemented today in the local stack), separate from every customer's ERPNext database. |
| Customer accounting | An independently provisioned, company-operated ERPNext Site and database **per customer**; several legal companies of the same customer may live inside one Site. No Site is shared between customers; vendor-hosted or customer-operated instances are never production (FAD-01). |
| Isolation tier | Shared host with containers vs a host per customer is the open decision FD-09. |
| Secrets | A secret store interface holding per-Site credentials by reference; the production provider is the open decision FD-02. Today secrets are environment variables only and no per-customer credential exists. |
| Backups | Platform backups plus per-Site backups and restore drills, with the data-loss window stated to the client (Gate E). The B2 decisions above cover the platform side only. |
| ERPNext provisioning | An automated provisioning system creating and configuring each customer's Site (checklist workstream 6); the ERPNext/Frappe major version is the open decision FD-14. No provisioning code exists. |
| Monitoring | Platform health, per-Site health, integration health, cost per client, alerting with owners (checklist workstreams 19 and 21). |
| Operational responsibility | Installation, upgrades, maintenance, backup, restore and recovery of every Site are the company's responsibility, proven by runbooks and drills (FAD-01). |

Implemented today, kept strictly separate from every row above: a local `docker-compose.yml` stack (PostgreSQL 16 + the API), no ERPNext service, no Redis service, no worker service, no staging or production environment, and no deploy job in CI. No statement in this document may be read as a production-readiness claim.

## Environment guards (implemented, tested)

`app/core/config.py` refuses to boot when the environment and configuration
disagree, and `app/core/pg_version.py` refuses to run against the wrong server.

| Guard | Behaviour | Test |
| --- | --- | --- |
| Local auth outside Development | `ENVIRONMENT=staging|production` with `AUTH_PROVIDER=local` raises at startup. Auth0 (OIDC) is required there, with `OIDC_ISSUER` and `OIDC_AUDIENCE`. | `tests/test_deployment_guards.py` |
| Weak JWT secret | A secret shorter than 32 characters or the development default is refused outside Development. | same |
| PostgreSQL version report | `report_postgres_version` reads `SELECT version()` and logs one line naming the server's actual major version and the target (19). It runs before Alembic applies any migration (`migrations/env.py`) and when the API process starts (`app/main.py`). It never refuses to run: a version is a fact to report, not a permission to grant. | `tests/test_deployment_guards.py` |
| Version bypass | There is none. The earlier hard pin and its override variable were removed by founder decision on 9 December 2026, because every environment bypassed them and a gate everyone bypasses only teaches people to set the variable. A test fails if the variable is reintroduced anywhere in the backend. | same |
| Real client data | While `ALLOW_REAL_CLIENT_DATA` is off, `POST /clients` refuses any record whose `data_classification` is not `synthetic`. The column is a code-only addition to `core.clients`. | same |
| Secrets | Nothing secret is in the repository; every value comes from the environment. | `.gitignore`, `.env.example` |

**PostgreSQL, stated plainly: tested locally on 16, targeted at 19, unverified on 19.** *(Correction 2026-12-11: this line previously read "tested and deployed on 16" — inaccurate, since nothing has been deployed; the suite and the local stack run 16.)*
CI runs `postgres:16` and the local compose stack is pinned to 16 for the same reason.
Nothing has run on 19. Closing that gap means provisioning a 19 server, running the full
suite against it, running the migration chain up and back down there, and only then
changing the word "unverified" in this document. Until then no document should say 19
as if it had run.

## Cross-origin access (CORS)

The API answers a browser only for origins on `CORS_ORIGINS` (exact strings,
comma separated) plus `CORS_ORIGIN_REGEX` (a pattern, empty by default, for a
host whose page origin changes per build). Anything else fails at the preflight,
which the browser sends before any request carrying `Authorization` or a JSON
body.

**A hosted File cannot call the API.** The Files renderer serves the File inside
an iframe sandboxed without `allow-same-origin`, so the page has no origin and
every request from it arrives as `Origin: null`. Measured on 2026-12-09 against
the deployed host: `OPTIONS /api/v1/auth/login` with `Origin: null` answers
**HTTP 400 `Disallowed CORS origin`**. That response still carries
`access-control-allow-origin: null` and `access-control-allow-credentials: true`,
so the headers look right and only the status is wrong: the origin is not on the
allow-list, so the preflight is refused and the browser stops there. A simple GET
passes, because it needs no preflight; sign-in and every authenticated call do
not. The same sandbox makes `sessionStorage` and `localStorage` throw
`SecurityError`, so a session could not survive a reload there either.

The fix is adding `null` to `CORS_ORIGINS`. The repository does not do it, and
the default here stays closed: `Origin: null` is what *any* sandboxed iframe on
the web sends, so the allow-list would cover every sandboxed page rather than
this one File, and the protection would rest on the bearer token alone.

**Founder decision, 2026-12-09:** he enabled it himself, in `backend/.env` on his
sandbox deployment only, deliberately not in this repository. Measured after the
change: the preflight for `Origin: null` answers 200 with
`access-control-allow-origin: null`, the login POST answers 200, and any other
origin still gets 400, so `null` was opened and nothing else. With that in place
the File's app tab runs the real dashboard against the API again, signing in on
its own login screen; no frontend change was needed, because the client already
falls back to an in-memory token when storage throws inside the sandbox. A
deployment that wants the same behaviour sets the same variable in its own
environment.

**That exception is no longer needed by the File, and the default stays closed.**
Since FIT-1 the Status Dashboard's application demonstration runs on synthetic
fixtures through a Demo Stub and makes no API call, so nothing in the published
File depends on `Origin: null`. The measurement above is kept because it is the
reason the repository default refuses that origin: a sandboxed iframe anywhere
would be covered by allowing it, and the bearer token would be the only
protection left.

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
