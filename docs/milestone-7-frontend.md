# Frontend: live founder dashboard

The founder dashboard no longer reads sample data. Every screen below loads from
the API at request time, and none of them renders without a session.

## What exists

| Screen | Route (hash) | Backend |
| --- | --- | --- |
| Login | — | `POST /auth/login`, `GET /auth/me` |
| Company overview (F-01) | `#overview` | `GET /dashboard/company` |
| Approval center (F-07) | `#approvals` | `GET /approvals/queues`, `POST /approvals/{id}/approve`, `POST /approvals/{id}/reject` |
| Task center (F-05) | `#tasks` | `GET /tasks` |
| Agent monitoring (F-09) | `#agents` | `GET /agents`, `GET /dashboard/agents` |
| Exception center (F-08) | `#exceptions` | `GET /exceptions`, `POST /exceptions/{id}/escalate`, `POST /exceptions/{id}/resolve` |
| Security controls (Part 14.6) | `#security` | `GET /security/controls`, engage / release |
| Blueprint deck | `#blueprint` | none: static reference material, labelled as such on the page |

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
- Client-facing screens (client approvals, document views) are not built; only
  the founder screens named above are live.
