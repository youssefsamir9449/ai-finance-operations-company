# Frontend: live founder dashboard

The founder dashboard no longer reads sample data. Every screen below loads from
the API at request time, and none of them renders without a session. The one
exception is the blueprint deck, which is static reference material and says so on
the page.

## What exists

Sixteen founder tabs, all in `frontend/src/live/shell.tsx`, chosen by the hash,
all behind the session gate in `src/root.tsx`. They are listed here in the order
the navigation shows them; the screens this milestone shipped are marked (M7) and
the rest were added by later milestones.

| Tab | Route (hash) | Backend |
| --- | --- | --- |
| Company overview (F-01) | `#overview` | `GET /dashboard/company` (M7) |
| Approval center (F-07) | `#approvals` | `GET /approvals/queues`, `POST /approvals/{id}/approve`, `POST /approvals/{id}/reject` (M7) |
| Reports | `#reports` | `api.reportingRuns`, `approvedApprovals`, `submitReport`, `validateReport`, `releaseReport` |
| Documents | `#documents` | `initiateUpload`, `documents`, `documentVersions`, `requestExtraction`, `validateExtraction`, `downloadUrl` |
| Ledger | `#ledger` | `transactionDrafts`, `journalDrafts`, `journalEvidence`, `promoteTransaction`, `accountCodeMappings` |
| Task center (F-05) | `#tasks` | `GET /tasks` (M7) |
| Agent monitoring (F-09) | `#agents` | `GET /agents`, `GET /dashboard/agents`, `agentsPerformance` (M7) |
| Organization (F-02) | `#organization` | `departments`, `positions`, `reportingRelationships` |
| Workforce (F-03) | `#workforce` | `agentInstances`, `agentVersions`, `activateAgent`, `suspendAgent` |
| Clients (F-04) | `#clients` | `clients`, `createClient`, `updateClient` |
| Workflows (F-06) | `#workflows` | `workflows`, `workflowRuns`, `pauseWorkflowRun`, `resumeWorkflowRun`, `cancelWorkflowRun` |
| System health (F-10) | `#health` | `systemHealth`, `controls` |
| Exception center (F-08) | `#exceptions` | `GET /exceptions`, `POST /exceptions/{id}/escalate`, `POST /exceptions/{id}/resolve` (M7) |
| Budgets | `#budgets` | `budgets` |
| Security controls (Part 14.6) | `#security` | `GET /security/controls`, engage / release (M7) |
| Blueprint deck | `#blueprint` | none: static reference material, labelled as such on the page (M7) |

*(Annotation added 2026-12-11: the tab named Ledger follows the founder's workflow vocabulary; everything behind it — `transactionDrafts`, `journalDrafts`, `journalEvidence`, `accountCodeMappings` — is preparation, staging and evidence data. No ledger lives in the platform: each customer's books live in that customer's ERPNext Site (`docs/architecture/master-architecture-blueprint.md`, section 3).)*

Backend entries with no `GET /…` path are methods on the client in
`frontend/src/api/client.ts`.

Login is not a tab: `src/root.tsx` renders the login screen in place of the shell
until `AuthProvider` has a session (`POST /auth/login`, `GET /auth/me`).

The client portal is a second navigation in the same bundle, not a founder tab:
`frontend/src/live/portal.tsx` has nine tabs, and `src/root.tsx` gives it to any
identity without corporate scope, so a portal user never reaches the founder
screens. `docs/milestone-9-client-portal.md` records what stands behind each tab.

## The client (`frontend/src/api/client.ts`)

- One base path, `VITE_API_BASE`, default `/api/v1`.
- Unwraps the standard envelope (`success` / `data` / `meta` / `error`) and throws
  `ApiError` with the server's code and message, so a screen never renders a
  failure as if it were data.
- Sends `Idempotency-Key` on every `POST`/`PUT`/`PATCH`/`DELETE` unless the
  caller supplies one.
- Holds the bearer token in session storage, so closing the tab ends the session.
- A `401` clears the token and drops the caller back to the login screen.

## Authentication

`AuthProvider` resolves the session before anything renders. With no token, or a
token the API rejects, the only thing on the page is the login form.

The development bootstrap account can prefill the form, but only when the build
is a development build (`import.meta.env.DEV`) **and** both
`VITE_DEV_LOGIN_EMAIL` and `VITE_DEV_LOGIN_PASSWORD` are set. A production build
replaces `import.meta.env.DEV` with `false`, so the hint cannot appear in one.
The credentials themselves come from the backend's `BOOTSTRAP_FOUNDER_*`
environment variables and are never in the repository.

## New backend surface added for these screens

- `GET /dashboard/company`, `/dashboard/approvals`, `/dashboard/exceptions`,
  `/dashboard/costs`, `/dashboard/agents`, `/dashboard/system-health`
  (TIS-001 Part 6.12). Counts are measured at request time; the response carries
  the exact window starts rather than an implied definition of "today".
  Corporate scope is required: a client portal user gets `403`, not a partial
  total.
- `GET /exceptions`, `GET /exceptions/{id}`, `POST /exceptions`,
  `POST /exceptions/{id}/assign`, `/resolve`, `/escalate` (TIS-001 Part 6.11).
  No document states the vocabulary of `status`, `severity` or `category`, so
  the API stores what the caller sends and the operations apply only the fields
  they are given.

## How it was verified

A scratch Postgres (`pgserver`), `alembic upgrade head`, the seed, then uvicorn
serving both the API and the built dashboard at `/app`. Records were created
through the API itself (client, engagement, service scope, three tasks, two
approval requests raised by a second founder, three exceptions). Headless Chrome
then:

1. opened `/app/#approvals` signed out and found only the login form
   (`.lv-login` present, no shell, zero panels);
2. signed in and read eight KPI cards and five panels on the overview;
3. opened the approval center and found five queues with three request rows;
4. approved the first request from the UI, and the row left both queues it
   belonged to (3 rows → 1).

Screenshots: `live-01-login.png` … `live-07-after-approval.png`.

## Still not done

- Auth0 (Staging and Production) is not wired; local auth is the only provider in
  this build, and it is the provider the environment guard refuses outside
  development (see `docs/deployment-config.md`).
- The blueprint deck keeps its sample data on purpose; it is reference material
  for the design, and the page says so above it.
- Client-facing screens exist as the portal (nine tabs, see
  `docs/milestone-9-client-portal.md`), not inside the founder navigation. What the
  portal does not have: email or multi-party threads, invoice and billing detail
  beyond the contract record, and report delivery.
