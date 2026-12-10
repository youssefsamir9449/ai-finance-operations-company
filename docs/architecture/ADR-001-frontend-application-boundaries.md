# ADR-001: Frontend Application Boundaries and Monorepo Strategy

| Field | Value |
| --- | --- |
| ID | ADR-001 |
| Title | Frontend Application Boundaries and Monorepo Strategy |
| Status | Accepted as a decision record; the target layout it names is not implemented |
| Date | 2026-12-10 |
| Decision owner | Youssef Samir (founder) |
| Written by | Documentation agent `agent-01M9FNBEHJ44XPZ1ECYRWZD0XE` |
| Repository | `youssefsamir9449/ai-finance-operations-company`, branch `main` at `7797c01` |
| Supersedes | Nothing. No earlier architecture decision record exists in this repository. |
| Findings register | Section 2.6. Every defect, stale claim, uncovered file and unresolved assumption the inspection turned up, each with its path, the claim as written, what the code does, and the consequence of leaving it alone. |
| Deviation, resolved | Section 6.2's application-view requirement was recorded as a deviation from 2026-12-10 and is now met: FIT-1 is implemented and published as generation 29 (section 13, evidence in section 14.4). The pre-FIT-1 state is kept in section 6.2 as labelled history. |
| Related | `docs/milestone-7-frontend.md`, `docs/milestone-9-client-portal.md`, `docs/deployment-config.md`, `frontend/file-status/README.md`, `README.md` |

Every claim below carries one of three labels:

- **[CURRENT]** observed in the code and configuration of this repository, at the commit named above. Paths are given so it can be re-checked.
- **[DECISION]** the architecture the founder has chosen. It binds future work whether or not the code matches it yet.
- **[PROPOSED]** a future option, recorded so it is not re-litigated, and explicitly not built.

Nothing in this document authorizes moving, renaming or restructuring a file. The `apps/` and `packages/` layout in section 3 is a target, not a description of the tree.

Every problem found during the inspection is written down in the findings register in section 2.6, including the ones that did not change the decision. That record fixed none of them: the documents that were wrong were described as wrong, not edited. A later change, FIT-1, fixed five of them (D1, D2, P1, P2, A2) and each of those carries a `[CLOSED by FIT-1]` marker; the rest of the register still stands as written.

---

## 1. Context and existing architecture

### 1.1 What the repository is today

**[CURRENT]** The repository is already a monorepo. Its top level is:

```
backend/            FastAPI service, PostgreSQL schema and migrations, 38 revisions, head 0037_rls_coverage
frontend/           the founder dashboard and client portal, a Vite + React app served by the API at /app
frontend/file-status/  an independent Instinct Files project: the published status board
shared-contracts/   placeholder READMEs only; nothing imports them
integrations/       placeholder READMEs per integration family
workers/            placeholder READMEs per worker
infrastructure/     docker init scripts and deployment assets
docs/               the specification documents (TIS-001, DBI-001, SDB-001, AWS-001, milestone notes)
documentation/      the TIS-001 Part 3.1 documentation tree; mostly placeholder READMEs
```

`backend/README.md` line 9 states the layout follows TIS-001 Part 3.1 with `backend/`, `frontend/` and `documentation/` at the root, and the tree matches that statement.

### 1.2 The two frontend code trees that exist

**[CURRENT]** There are two frontend trees, built and hosted by different systems:

| | `frontend/` | `frontend/file-status/` |
| --- | --- | --- |
| What it is | Vite + React application served by the API at `/app` | An Instinct Files project, published to a Files URL |
| Build | `vite build` (`frontend/package.json`), output `frontend/dist` | The platform's Files renderer compiles the `.tsx` sources with esbuild in headless Chrome |
| Entry | `frontend/index.html` → `frontend/src/main.tsx` | `frontend/file-status/src/App.tsx` (and `src/main.tsx` for the hosted build) |
| Dependencies | `react`, `react-dom` only (`package.json` dependencies) | No `package.json`; the renderer supplies React |
| API access | `frontend/src/api/client.ts`, base from `VITE_API_BASE`, default `/api/v1` | none: `frontend/file-status/src/api/client.ts` is a Demo Stub answering from synthetic fixtures in the page |
| Served by | The backend, `app.mount("/app", StaticFiles(directory=frontend/dist))` in `backend/app/main.py` | The Files platform; the repository has no publish job |
| Purpose | The operational application | The published status board and, behind a tab, the app's own screens |

### 1.3 How the two trees stay related

**[CURRENT]** The Files build cannot resolve an import from outside the project directory. The sync script states the error it produces: `Could not resolve "../../src/..."`. So `frontend/file-status` carries copies, and `backend/scripts/sync_file_sources.py` writes those copies from `frontend/src`.

- 11 straight copies (`COPIES`): `blueprint.ts`, `commercial.ts`, `commercial-views.tsx`, `ops.ts`, `ops-views.tsx`, `scene.tsx`, `workforce.ts`, `workforce-views.tsx`, `App.tsx` → `deck-app.tsx`, `api/types.ts`, `api/client.ts`.
- 9 live-screen copies (`LIVE`): `auth.tsx`, `login.tsx`, `portal.tsx`, `shell.tsx`, `ui.tsx`, `views-finance.tsx`, `views-foundation.tsx`, `views.tsx`, `live.css`.
- 20 files in total. `python3 backend/scripts/sync_file_sources.py --check` printed `all 20 File copies match frontend/src` and exited 0 when run for this document.
- Three adaptations, applied by name in `PATCHES`. `api/client.ts` is no longer copied at all (see section 2.2), so the fourth adaptation and the prepended import are gone:

| File | Adaptation | Reason recorded in the script |
| --- | --- | --- |
| `shell.tsx` | blueprint tab imports `../deck-app` instead of `../App` | the blueprint tab renders the deck copy the File carries |
| `ui.tsx` | `useLastRefreshAt` reads the refresh timestamp through `useState`/`useEffect` instead of `useSyncExternalStore` | the renderer's React has no `useSyncExternalStore` |
| `login.tsx` | `import.meta.env` lookups replaced by an empty `ENV` record | no `import.meta.env` in a static bundle |

The script refuses to write a copy when the text an adaptation replaces has disappeared: it raises `SystemExit` naming the file and the missing anchor, and tells the reader to fix the adaptation rather than the copy.

---

## 2. Verified current-state architecture

### 2.1 Company Admin (today's `frontend/`)

**[CURRENT]** The application the backend serves at `/app` is a single React bundle. Its runtime chain:

```
index.html
  → src/main.tsx        createRoot(...).render(<FileRouter><Root /></FileRouter>)
  → src/root.tsx        <AuthProvider><Gate /></AuthProvider>
      Gate: status "checking"  → boot line, nothing else renders
            status "anonymous" → <LoginScreen />
            principal without corporate_scope → <PortalShell />
            otherwise → <Shell />
```

- **Authentication gate.** `src/root.tsx` renders nothing below `AuthProvider` until `GET /auth/me` resolves against the stored token (`src/live/auth.tsx`). A rejected token clears storage and returns the login screen.
- **Two surfaces, one bundle.** The founder shell (`src/live/shell.tsx`) and the client portal (`src/live/portal.tsx`) are chosen by `principal.corporate_scope`, which the API sets from `user.is_founder` (`backend/app/modules/identity/provider.py` line 76). The portal's own header comment says it is "a different surface from the founder dashboard, not a tab of it".
- **Founder navigation.** `shell.tsx` defines 16 tabs: overview, approvals, reports, documents, ledger, tasks, agents, organization, workforce, clients, workflows, health, exceptions, budgets, security, blueprint. Selection is a `window.location.hash` read (`tabFromHash`), with no routing library; `package.json` lists no router.
- **Blueprint deck.** `src/App.tsx` (1086 lines) is the founder deck built from `src/blueprint.ts` sample data. It is rendered inside the blueprint tab behind a banner saying it does not read from the API. It imports `FileCard` from `@instinct/files`, which is why `frontend/vite.config.ts` aliases that package to `frontend/dev/instinct-files-shim.tsx` for local builds.
- **Client portal navigation.** `portal.tsx` defines 9 tabs, all wired in the render: overview, documents, reports, service status, reconciliations, support, approvals, contract, messages.
- **API client.** One module, `src/api/client.ts`: unwraps the standard envelope so a screen sees `data` or a thrown `ApiError`; sends `Idempotency-Key` on `POST`/`PUT`/`PATCH`/`DELETE`; keeps the bearer token in `sessionStorage` and falls back to an in-memory token when storage throws (`memoryToken ?? getToken()`), which is what lets it run inside the sandboxed File.
- **Types.** `src/api/types.ts` (10,651 bytes) is hand-maintained TypeScript that mirrors the API. Nothing generates it, and nothing imports `shared-contracts/`, whose subdirectories are placeholder READMEs.

### 2.2 Status Dashboard (today's `frontend/file-status/`)

**[CURRENT]** This directory is an Instinct Files project, not a Vite app and not part of the `/app` bundle. It presents two different things, and they must not be confused: the generated engineering-status board, and an application demonstration that runs on synthetic local fixtures through an isolated Demo Stub. Since FIT-1 the second half meets the decision in section 6.2; before that it was the real application pointed at an external API host, and that earlier state is kept in section 6.2 as history.

- No `package.json` and no Vite config. `frontend/file-status/tsconfig.json` sets `"types": []` and aliases `@instinct/files` to `../dev/instinct-files-shim.tsx`.
- `src/App.tsx` is the page: a two-way switch between the status board (`src/board.tsx`) and the app's own `Root` (`src/root.tsx`), opened on the app view when the route is `/app` or the hash is `#app`.
- The app view renders the real application's own screens, not a reduced copy: it is the same `Root`, `AuthProvider`, `Shell` and `PortalShell` as `frontend/src`, with the same 16 founder tabs and 9 portal tabs, and its data comes from the Demo Stub below rather than from a server.
- The application demonstration's data boundary is `frontend/file-status/src/api/client.ts`, a Demo Stub with the operational client's exports and method signatures, answering from `frontend/file-status/src/demo/fixtures.ts` in memory. It has no host, no token and no transport: `backend/tests/test_status_board.py::test_the_file_names_no_external_api_host` fails on any `http(s)` host in the File's sources and `test_the_file_has_no_application_network_transport` fails on `fetch`, `XMLHttpRequest`, `WebSocket`, `EventSource`, `sendBeacon`, `axios` or `import.meta.env`. `src/api/config.ts` no longer exists.
- Identity is synthetic and local: `src/demo/session.ts` holds two personas with reserved `.invalid` addresses, the founder (`corporate_scope: true`) and one client (`corporate_scope: false`). `src/App.tsx` switches between them, and the demonstration opens signed in without a login request.
- A permanent Arabic banner sits in the page chrome, outside the scrolling application window, so it cannot scroll away or be skipped by a screen: "عرض تجريبي ببيانات اصطناعية فقط. لا يوجد اتصال بالخادم أو ببيانات العملاء الحقيقية. الإجراءات محاكاة محلية وتُمسح عند إعادة التحميل."
- `backend/scripts/sync_file_sources.py` no longer copies `api/client.ts`; the stub is hand-maintained in the File, and `test_the_demo_stub_is_not_overwritten_by_the_sync` fails if it returns to `COPIES`. The screens and `api/types.ts` are still copies.
- The board's figures are generated, never typed: `src/status.generated.json` is written by `backend/scripts/build_status.py` from the junit XML of a pytest run, the alembic revision graph, and `src/status-log.json`. The file at this commit records `generated_at 2026-12-09T22:44:21+02:00`, `source_commit 0701a59`, suite `485 passed / 1 skipped / 0 failed`, migration head `0037_rls_coverage`, 38 revisions.
- `src/status-log.json` holds the defect and blocker rows the counts summarise.
- Published from an external hosting platform at `https://files.instinct.com/9b29z7hceo6b`. `frontend/file-status/README.md` records the publication as PRIVATE; that is the platform's reported setting and nothing more, and this record does not independently verify how the platform enforces it or whether any other access path exists. Publishing is a manual step (`tools file build`, `tools file publish`); no CI job publishes.

### 2.3 What the tests and CI enforce about the File

**[CURRENT]** `backend/tests/test_status_board.py`:

| Test | What it refuses |
| --- | --- |
| `test_generated_file_matches_the_current_tree` | figures generated from a different tree (input hash over `backend/tests/**`, the migrations, and `status-log.json`) |
| `test_migration_head_is_the_current_head` | a board that shows a head the chain has moved past |
| `test_suite_counts_add_up`, `test_every_count_matches_the_rows_it_summarises` | a count that disagrees with the rows behind it |
| `test_no_count_is_typed_into_the_board` | a typed KPI block returning to `blueprint.ts` |
| `test_the_file_names_no_external_api_host` | any external host in the File's application sources, whatever it is called |
| `test_the_file_has_no_application_network_transport` | `fetch`, `XMLHttpRequest`, `WebSocket`, `EventSource`, `sendBeacon`, `axios` or a build-time environment read |
| `test_the_file_client_is_the_demo_stub` | a File client that stops answering from the synthetic fixtures, or a screen that stops importing it |
| `test_the_demo_stub_is_not_overwritten_by_the_sync` | the stub coming back into the sync's `COPIES`, or `api/config.ts` returning |
| `test_the_demonstration_uses_no_real_authentication` | a bearer header, browser-stored session, or a demonstration identity outside `.invalid` |
| `test_the_synthetic_banner_is_persistent` | the banner text, its marker, or its position outside the scrolling app window |
| `test_both_demonstration_personas_are_reachable` | one of the two personas disappearing from the switch |
| `test_the_board_does_not_depend_on_the_demonstration` | the status board reading the demonstration's data layer |
| `test_the_fixtures_carry_only_invented_identities` | a fixture address that is not a reserved `.invalid` one |
| `test_no_credential_is_stored_in_the_file` | a password literal, the founder account, a `ghp_`/`sk-` token in the File's sources |
| `test_file_copies_match_their_source_of_truth` | a copy that no longer equals what `sync_file_sources.wanted()` would write |
| `test_the_file_carries_every_live_screen` | a screen in `frontend/src/live/` that never reached the File |
| `test_the_page_keeps_the_board_and_the_app_but_not_the_status_block` | the board and app tabs disappearing, or the generated status block coming back onto the page |

`.github/workflows/ci.yml` has five jobs: `backend` (pytest, then `build_status.py --check`, then `sync_file_sources.py --check`), `frontend` (`npm ci`, `npm run typecheck` for both projects, `npm run build`), `migrations` (empty database to head, seed, then a check that the runtime role sees zero rows without a tenant scope), `secrets` (a credential-shape scan over the tree), and `image` (docker build of the API).

### 2.4 Backend enforcement, which the frontends do not duplicate

**[CURRENT]**

- `backend/app/core/deps.py::get_principal` reads the bearer token, resolves the principal, and calls `apply_scope(db, principal.tenant_id, principal.corporate_scope)`. The scope comes from the persisted user record, never from a header or body field.
- `apply_scope` sets `app.tenant_id` and `app.corporate_scope` as transaction-local Postgres settings (`backend/app/core/database.py`).
- Row level security is forced on every table carrying `client_id`, with a policy per table (`backend/migrations/versions/0002_row_level_security_and_grants.py`, `0037_rls_coverage.py`). `backend/tests/test_rls_coverage.py` walks the catalog and fails when a new `client_id` table arrives without a forced policy and at least one policy. What that establishes, and what it does not, is set out in section 8.
- Application-level checks sit beside RLS: `require(permission)`, `require_any(...)`, `require_corporate`, `ensure_tenant_access` (which answers 404, not 403, so existence is not disclosed), `effective_tenant_filter`.
- Deployment configuration keeps CORS closed by default: `CORS_ORIGINS` plus an optional `CORS_ORIGIN_REGEX` (`docs/deployment-config.md`, "Cross-origin access"). The repository does not add `null`.
- `backend/app/main.py` serves the built dashboard from `frontend/dist` at `/app` when that directory exists, so in the normal deployment the browser and the API share one origin and no CORS exception is involved. Without a build, `/` returns a small JSON service description instead.

### 2.5 Documentation that describes the frontend

**[CURRENT]** Five documents, and their state matters for this decision:

| Document | Describes | State |
| --- | --- | --- |
| `README.md` (Arabic) | the nine-tab prototype, the live app, the difference between the published File and `/app` | current on the two-trees split (lines 63 to 68, 379 to 428) |
| `docs/milestone-7-frontend.md` | the live founder dashboard: screens, the client, authentication, verification | accurate on the client and the auth gate; its screen table lists 7 screens for an application with 16 tabs (finding D6) |
| `docs/milestone-9-client-portal.md` | the portal, document submission, deliverables, support, the accounting seam | mostly current; says the portal has "five screens", the code has nine tabs (finding D5) |
| `docs/deployment-config.md` | CORS, the File sandbox, identity providers, cost limits, backups | current, and the authoritative text on why a hosted File has no origin |
| `frontend/file-status/README.md` | the File project, the sync mechanism, the generated figures, publishing | four statements no longer match the tree (findings D1 to D4) |

`documentation/architecture/README.md` contains only `Placeholder (TIS-001 Part 3.1).`, and `docs/` had no `architecture/` directory before this file. A repository-wide search for `monorepo`, `apps/`, `packages/` and `ADR-` returned nothing, so this record does not contradict an earlier architecture document.

### 2.6 Findings register

**[CURRENT]** Everything the inspection turned up, including what did not change the decision. Each finding gives the path, the claim as written, what the code actually does, and what happens if it is left alone. None of it is fixed here: the documents are described as wrong, not edited, and no source, CI or deployment file is touched.

**Closure, added by FIT-1.** Five of these findings are closed by the change that implemented FIT-1, and each is marked `[CLOSED by FIT-1]` where it is described: **D1** (the File was described as a stub and was not), **D2** (the README contradicted itself about the app view), **P1** (the temporary preview host in `api/config.ts`), **P2** (the app tab's dependency on a `null` CORS allowance), and **A2** (whether that host answered). The text under each stays as it was written at the baseline; the marker says it no longer describes the tree. Nothing else in the register is closed.

The IDs are stable so a later change can cite them. **D** is a documentation claim that no longer matches the code, **U** an uncovered file, **P** a deployment fact that lives in code, **V** a provenance inconsistency that reads like a defect, **A** an assumption that could not be verified.

#### D1. The File is described as a demo stub; it is the real application `[CLOSED by FIT-1]`

- Path: `frontend/file-status/README.md`, section "Two views behind one switch".
- Claim as written: "`src/api/client.ts` here is a stub that answers every call the screens make from `src/stub/seed.ts`", and "every screen that reads it sits under a sticky banner that says so in Arabic, above the app, on every tab".
- What the code does: `find frontend/file-status -type f` shows no `src/stub/` directory and no seed file. `frontend/file-status/src/api/client.ts` is the real client, written by `backend/scripts/sync_file_sources.py`, with `BASE = API_BASE_URL` from `src/api/config.ts`, and that constant names a live API host. `frontend/file-status/src/App.tsx` renders the real `Root` with no banner, and its tab is labelled as connected to the real API.
- If left alone: a reader or an agent concludes the published page cannot reach a backend and carries only invented data, when it in fact calls an external preview API host whose backing environment this record does not verify. That belief is what makes the deviation in section 6.2 easy to miss, and it hides the deployment dependency in P2, which is what makes the app view work at all.
- Recorded as the deviation in section 6.2, with its restoration carried as FIT-1 in section 13.

#### D2. The fourth renderer adaptation is named wrong

- Path: `frontend/file-status/README.md`, paragraph beginning "The copies are build output".
- Claim as written: the four adaptations are `shell.tsx`, `ui.tsx`, `login.tsx` and `views.tsx`, the last described as "the hint lines that claimed a direct read from `ops.tasks` and friends now say the data is demo".
- What the code does: `PATCHES` in `backend/scripts/sync_file_sources.py` names `shell.tsx`, `ui.tsx`, `login.tsx` and `api/client.ts`. `diff frontend/src/live/views.tsx frontend/file-status/src/live/views.tsx` is empty: the two files are byte-identical.
- If left alone: a maintainer "fixing" `views.tsx` in the File edits a copy that the next sync overwrites, and never learns that `api/client.ts` is the file carrying an adaptation, which is the one whose base URL actually differs.

#### D3. `blueprint.ts` is described as not pinned; it is pinned

- Path: `frontend/file-status/README.md`, final paragraph.
- Claim as written: "`blueprint.ts` is deliberately *not* pinned: this copy is the published revision's data, and `frontend/src/blueprint.ts` carries a newer set of sample tasks."
- What the code does: `blueprint.ts` is in `COPIES`, and `python3 backend/scripts/sync_file_sources.py --check` passes, so the two files are byte-identical.
- If left alone: someone changing the application's sample data expects the published board to keep its own older set and it will not, so the board's blueprint content changes without anyone deciding that it should. The reverse misleads too: someone trying to preserve the published data will not know a sync overwrites it.

#### D4. One comment contradicts itself about the backend

- Path: `frontend/file-status/src/App.tsx`, header comment.
- Claim as written: "the app view is the live app's own `Root` ... running against the demo stub in `api/client.ts` because a File cannot reach the backend", two paragraphs above "The app view talks to the backend named in `api/config.ts`."
- What the code does: there is no stub (D1). The view talks to the host in `api/config.ts`, and the tab label says so.
- If left alone: the first thing a maintainer reads about the File is wrong, and a contradiction inside a single comment makes both halves untrustworthy.

#### D5. The portal is recorded as five screens; it has nine

- Path: `docs/milestone-9-client-portal.md`, "Not built, and named as such", paragraph "Portal frontend".
- Claim as written: "Five screens: overview, documents (with upload), reports, support, approvals", with reconciliations, contract and billing, communications and service-status detail named as "unbuilt portal functions".
- What the code does: `frontend/src/live/portal.tsx` defines 9 tabs and wires all 9 in its render: overview, documents, reports, service, reconciliations, support, approvals, contract, messages.
- If left alone: the record of what exists understates the portal by four screens, so a plan can commission work that is already built, and the ADR's statement in section 6.3 that the portal's functional surface already exists looks unsupported to anyone reading the milestone document instead.

#### D6. The milestone-7 screen table no longer matches the shell

- Path: `docs/milestone-7-frontend.md`, "What exists" table and "Still not done" list.
- Claim as written: 7 screens (login, overview, approvals, tasks, agents, exceptions, security, blueprint), and "Client-facing screens (client approvals, document views) are not built".
- What the code does: `frontend/src/live/shell.tsx` defines 16 tabs, and `frontend/src/live/portal.tsx` contains the client-facing screens with upload, reports, support and approvals.
- If left alone: the document cannot be used to check the application's scope, and its "not done" list is wrong in the direction that hides work that exists.

#### U1. The File's auth gate is a duplicate that no check covers

- Path: `frontend/file-status/src/root.tsx`.
- Claim: none, which is the problem. The file is byte-identical to `frontend/src/root.tsx` (`diff` is empty) and appears in neither `COPIES` nor `LIVE` in `backend/scripts/sync_file_sources.py`.
- What the code does: `test_file_copies_match_their_source_of_truth` compares only what `wanted()` returns, and `test_the_file_carries_every_live_screen` walks only `frontend/src/live/`. Neither sees `root.tsx`, so no test and no CI step would notice the two diverging.
- If left alone: the gate that chooses the founder shell or the portal in the published File can drift from the application's gate with nothing failing. The API would still refuse a portal identity's founder requests, so the visible failure is a broken-looking File rather than a leak, which is exactly why it would go unnoticed.

#### P1. The File's API host is a temporary preview URL `[CLOSED by FIT-1]`

- Path: `frontend/file-status/src/api/config.ts`.
- Claim as written: `export const API_BASE_URL = 'https://preview-chat-29dc44b7-7813-4a6d-af4d-ad1d5e294ac3.space-z.ai/api/v1'`.
- What the code does: that constant is the entire configuration, and `test_the_api_base_url_lives_in_one_constant` keeps the host out of every other file. It cannot keep the host correct.
- If left alone: the published page's behaviour depends on a host that is not part of the repository. When the host moves, the page still loads and its app tab stops working, with no failing check anywhere.

#### P2. The File's app tab depends on a CORS allowance the repository refuses `[CLOSED by FIT-1]`

- Path: `docs/deployment-config.md`, "Cross-origin access"; `backend/app/core/config.py` (`cors_origins`, `cors_origin_regex`).
- Claim as written: the document records that the File sends `Origin: null`, that the repository default refuses it, and that the founder enabled `null` in one deployment's `backend/.env`.
- What the code does: the default is closed, and nothing in the repository records that the published File depends on the exception.
- If left alone: a fresh clone or a new deployment reproduces the page but not the app tab, and the reason lives in one paragraph of one document.

#### P3. The API types are hand-maintained

- Path: `frontend/src/api/types.ts`; `shared-contracts/`.
- Claim as written: the types mirror the API. `shared-contracts/{api,enums,schemas,events}` are placeholder READMEs and nothing imports them.
- What the code does: no generator and no contract test. A field renamed in the API and not in the types reads as `undefined` at runtime instead of failing a build.
- If left alone: the drift reaches a screen rather than CI. Carried as open decision 5.

#### V1. The board's recorded commit is behind the branch, by design

- Path: `frontend/file-status/src/status.generated.json`.
- Claim as written: `source_commit 0701a59`, while `main` is at `7797c01`.
- What the code does: the generator cannot name the commit that contains the file it writes, so it records the commit the run executed on. `frontend/file-status/README.md` says so.
- If left alone: a reader compares the board to the branch, concludes the figures are three commits stale, and either distrusts them or "corrects" the recorded commit and breaks the generator's check.

#### A1. The suite's state at this commit was not measured for this document

- The `485 passed / 1 skipped / 0 failed` figure is quoted as the content of `status.generated.json`, from the run on `0701a59`. No pytest run was performed to write this file.
- If wrong: the ADR would describe an older tree. The recorded run in section 14.2 is historical evidence for its named head. The workflow now requires a manual `workflow_dispatch`, so a later pull request will not run it automatically.

#### A2. Whether the File's API host answers today `[CLOSED by FIT-1]`

- Not checked at the baseline. If it did not, the app tab was dead and no document said so. On 2026-12-10 at 12:25 EET it answered HTTP 502; the File no longer names it.

#### A3. Whether the Files platform can build from `apps/status-dashboard`

- Unknown. If it cannot, stage 2 of the migration in section 10 is impossible and the dashboard stays at `frontend/file-status` permanently.

#### A4. Whether the Auth0 path runs

- `docs/deployment-config.md` records it as specified and unproven; no tenant exists. No screen or test exercises it.

---

## 3. The problem being addressed

**[CURRENT]** Three pressures, all visible in the tree:

1. **Boundaries are documented per directory, not per application.** `frontend/` today contains a founder dashboard, a client portal and a static design deck in one bundle, with the portal separated only by the `corporate_scope` branch in `src/root.tsx`. A future agent asked to "add a client screen" has no document saying whether that belongs in `frontend/src/live/portal.tsx`, in a new app, or nowhere.
2. **The published File and the operational app share code through copies.** 20 files are copies, four of them patched by text replacement. That mechanism is disciplined and CI-checked, but it is invisible to anyone reading the tree, and the README that explains it is partly stale (section 2.6).
3. **The File could reach a live backend, and one document said it could not.** `api/config.ts` named an external API host, the app view signed in against it, and `docs/deployment-config.md` explained why that only works where the deployment deliberately opens `Origin: null`. The decision requires the demonstration to run on synthetic data through a Demo Stub, so that arrangement was a deviation from it. FIT-1 removed the host and the stub now answers in the page; this paragraph is kept as the problem statement the decision was made against.

The decision below fixes what each application is responsible for, where a new one may be added, and what may never cross a boundary. It deliberately does not move anything.

---

## 4. Considered alternatives

### 4.1 One combined frontend

Everything in `frontend/`, with the portal as tabs inside the founder shell, and the status board either served from `/app` or dropped.

Rejected. The founder and client surfaces differ in identity, navigation, language register and data scope, and the portal's own header comment records the reason it is a separate surface. The case for separation is about application boundaries, payload, maintainability and user experience: a client should not download founder code, and a change to one surface should not be able to render the other. It is not about data access. Bundling two surfaces in one bundle does not by itself expose client data, because what a caller can read is decided by backend authorization and tenant isolation, which apply whatever the frontend layout is. The same reasoning cuts the other way: a separate bundle buys no security on its own either, and a combined shell would still be safe on data and worse on every other axis.

### 4.2 Multiple frontend applications in one repository

The chosen option. Each application owns its own build, entry point and deployment target, while sharing one backend contract, one CI run and one review history. It is also the smallest change from the current tree, because the two surfaces that are already separate, the app served at `/app` and the externally hosted Files project, keep their own builds either way.

### 4.3 Separate repositories

Rejected for now. The frontend's API types, permission codes and envelope shape are defined in `backend/`; a separate repository would need a published contract package and a version negotiation process before the first screen works. Today `src/api/types.ts` is hand-maintained and the sync script is the only cross-tree coupling. Nothing in the tree shows a concrete technical blocker that a single repository cannot carry. The status board is already hosted on an external platform rather than served from the repository, so hosting separation does not require repository separation.

---

## 5. Decision

**[DECISION]** One repository, with independently bounded frontend applications inside it.

1. A single monorepo is the target, and the repository already is one. No split into multiple repositories, and no new repository, without a documented blocker.
2. Frontend applications are bounded by responsibility, not by folder convenience. Three boundaries are approved: **Company Admin**, **Status Dashboard**, and a future **Client Portal**.
3. Each application owns its entry point, its build, and its deployment target. No application imports another application's source.
4. The long-term target layout is `apps/company-admin/`, `apps/client-portal/`, `apps/status-dashboard/`, `packages/{ui,design-tokens,api-contracts,shared-utils}/`, plus the existing `backend/` and `docs/`. **[PROPOSED]** Nothing under `apps/` or `packages/` exists, and creating it requires its own approved change.
5. No Turborepo, Nx, workspace tooling or other build orchestrator is introduced until an actual need is demonstrated (a third application, or a package that two applications must build together). Two applications with two build systems do not demonstrate it.
6. The existing synchronization mechanism between `frontend/src` and `frontend/file-status/src` is preserved as it is. It is not replaced, and no package is extracted, in the change that records this decision.

---

## 6. Responsibilities and boundaries of each application

### 6.1 Company Admin

- **Location now:** `frontend/` **[CURRENT]**
- **Target location:** `apps/company-admin/` **[PROPOSED]**, not created.
- **Responsibilities [DECISION]:** internal company operations; the founder and management dashboard; client management; agent registry and workforce management; task and workflow management; approvals and escalations; commercial operations and financial KPIs; internal operational configuration.
- **Boundary [DECISION]:** it is the primary operational frontend and the only one connected to the real backend with corporate scope. It may show internal notes, costs, budgets and other clients' aggregates. It never serves a client identity; the portal identity is routed away from it in `src/root.tsx`.
- **State [CURRENT]:** built and in use. 16 founder tabs behind the auth gate, 9 portal tabs in the same bundle, the blueprint deck as static reference material behind a banner.

### 6.2 Status Dashboard

- **Location now:** `frontend/file-status/` **[CURRENT]**
- **Target location:** `apps/status-dashboard/`, and only if the Files platform can host it from there. Until then it stays where it is. **[PROPOSED]**
- **Responsibilities [DECISION]:** development progress monitoring; test and CI status presentation; migration and defect status; engineering limitations and blockers; a controlled demonstration of selected application screens.
- **Constraints [DECISION]:** it remains an independent Files project; it must not become a second source of truth for application screens; it must not connect to real client production data; it must retain its Demo Stub and clearly identify sample data; it must not be treated as the actual operational frontend; its platform-specific build and runtime constraints must be respected.
- **State [CURRENT]:** built, published, and compliant with this decision since FIT-1. The engineering-status board half presents generated figures, a status log, and a board that renders them. The application demonstration half is the same `Root`, `AuthProvider`, `Shell` and `PortalShell` as the operational app, with the same 16 founder tabs and 9 portal tabs, but its data boundary is the File's own Demo Stub over synthetic fixtures: no host, no token, no transport, no backend. Both personas are reachable from a local switch, the synthetic-data banner is permanent, and every action is an in-memory simulation that a reload discards. Section 14.4 records the evidence.
- **Historical state, before FIT-1 [HISTORICAL]:** the demonstration was the real application against an external API host named in `src/api/config.ts`, with no stub, no seed and no demonstration label. That was recorded here as a deviation from the decision, with FIT-1 carrying the repair. It is kept so the earlier text is not silently rewritten; it no longer describes the implementation. Nothing in either state asserts what that external preview host was backed by: the environment was never verified, and this record makes no claim about its contents.

### 6.3 Client Portal

- **Location now:** none of its own. The portal screens live at `frontend/src/live/portal.tsx` inside the Company Admin bundle and are selected by `corporate_scope`. **[CURRENT]**
- **Target location:** `apps/client-portal/` **[PROPOSED]**, not created.
- **Responsibilities [DECISION]:** client-specific financial dashboards; financial reports and deliverables; document exchange; client requests and task tracking; client approvals; organization-specific accounting information.
- **Requirements [DECISION]:** an independent frontend application; separate client-facing navigation and UX; tenant context established and enforced by the backend; strict tenant isolation; a user reaches only the organizations and legal entities authorized for their identity; frontend filtering is never a security boundary.
- **State [CURRENT]:** the functional surface exists, but not as an application: it lives inside the Company Admin bundle at `frontend/src/live/portal.tsx` and is chosen by `corporate_scope`, so a client identity downloads the same bundle as a founder and is routed to a different shell. It has 9 wired tabs (overview, documents, reports, service status, reconciliations, support, approvals, contract, messages), document upload with a scan gate, released-report review, and client decisions, all backed by server-side tenant scoping. `docs/milestone-9-client-portal.md` records the proof, including a cross-tenant read answering 404.

### 6.4 Boundary rules that follow

**[DECISION]**

1. No application imports another application's source. Today the portal lives inside the Company Admin bundle, so the rule holds trivially there; the File is the exception, and its copies are the mechanism in rule 2. The portal's move is what will test the rule for real.
2. `frontend/file-status` may carry copies of Company Admin source only through `backend/scripts/sync_file_sources.py`, never by hand.
3. The status board's figures come from `status.generated.json`, and the board is the only place they are rendered.
4. A screen is built once. If two applications need it, it becomes a shared package (section 7) or it stays in the application that owns it.

---

## 7. Shared packages strategy

**[DECISION]** No package is extracted now. The candidates, in the order they should be considered when a second application exists:

| Package | What it would hold | Why it is not now |
| --- | --- | --- |
| `packages/api-contracts` | the envelope, the endpoint paths and the TypeScript types in `frontend/src/api/types.ts` | one consumer; `shared-contracts/` is placeholders and nothing imports it; a generated contract needs a decision about generating from OpenAPI |
| `packages/ui` | `Panel`, `Pill`, `Loading`, `Failure`, `money`, `when` from `live/ui.tsx`, and the styles in `live/live.css` | one consumer; the File's copy is patched for a renderer difference that a shared package would have to carry anyway |
| `packages/design-tokens` | the palette and spacing in `style.css` and `live/live.css` | no second consumer, and no design tool consuming tokens |
| `packages/shared-utils` | formatting helpers now inside `ui.tsx` | too small to be worth a package boundary |

**[DECISION] The Files renderer constraint governs any sharing mechanism.** The renderer cannot resolve an import from outside the project directory (`Could not resolve "../../src/..."`, recorded in `sync_file_sources.py`'s docstring). Any proposal for sharing must answer it. The three routes, none chosen:

1. Keep the sync mechanism, and extend it to copy a built package's output into the File. Costs: the copies stay copies, and the adaptation list grows.
2. Get a platform change that lets a File project resolve a path outside itself. Costs: outside this repository, no date.
3. Stop sharing source and let the File render only the board, which removes the application demonstration. This conflicts with the decision in section 6.2 that the dashboard keeps a demonstration, so it is not a route this record supports.

Until one is chosen, the sync script is the sharing mechanism, and it stays as it is.

---

## 8. Data ownership and security boundaries

**[DECISION]** The required access, per application:

| Application | Data access |
| --- | --- |
| Company Admin | Internal operational data according to employee permissions |
| Client Portal | Only the authenticated client's authorized tenant and legal entities |
| Status Dashboard | Engineering status and synthetic demonstration data |

The five things this decision keeps distinct, because conflating any two of them is how a boundary fails quietly:

1. **Authentication** answers who the caller is. Today: a bearer token, validated per request by `get_principal`, with the session row checked for revocation; the local password provider is the only one shipped, and Auth0 is specified but unproven (`docs/deployment-config.md`, "Identity").
2. **Authorization** answers what that caller may do. Today: permission codes checked by `require(...)` on the route, and `require_corporate` for registry maintenance.
3. **Tenant isolation** answers which rows exist for that caller. Today: Postgres row level security forced on every `client_id` table, driven by `app.tenant_id` and `app.corporate_scope` set from the persisted user record, with `ensure_tenant_access` answering 404 for a cross-tenant read.
4. **Frontend routing** decides what the browser draws. Today: the `corporate_scope` branch in `src/root.tsx` and the hash tab selection. It is a user-experience decision.
5. **Backend enforcement** is the only boundary that holds. A route guard that hides a button, or a tab a client cannot reach, changes nothing about what the API will answer.

**[DECISION]** Frontend route guards and hidden UI elements do not replace backend authorization, and no document may claim a tenant isolation guarantee the backend does not enforce.

**What the tests establish, and what they do not.** Five different things get collapsed into the phrase "tenant isolation". This record keeps them apart:

1. **RLS coverage, which is structural.** `backend/tests/test_rls_coverage.py::test_every_client_scoped_table_has_forced_row_level_security` and `::test_every_client_scoped_table_has_a_policy` walk `pg_class` and `pg_policy` and fail when a table carrying `client_id` lacks enabled and forced row level security, or has no policy at all. This proves a fence exists on every table that has the column. It does not prove the fence is in the right place, because a policy can exist with a predicate that does not constrain the tenant.
2. **Policy correctness, which is argued by reading the predicates.** Each policy is written by hand in a migration (`0002_row_level_security_and_grants.py`, `0037_rls_coverage.py`, and the per-module migrations). Two shapes are used: `corporate_scope OR client_id = tenant`, and a derived form for `ops.task_dependencies` that reaches the tenant through its task. No test enumerates the predicates and proves each is tenant-correct, so correctness rests on review plus the behavioural tests below.
3. **Behavioural tenant isolation, which is a sample.** `backend/tests/test_tenant_isolation.py` states that it implements "the eight required checks" of TIS-001 Part 5.4, one test each: cross-client read, cross-client modify, cross-client document access, cross-client knowledge retrieval, cross-client task access, rejected cross-client relationships, rejected unauthorized tenant changes, and no tenant context leaking through connection pooling. `test_rls_coverage.py::test_a_dependency_row_is_invisible_to_another_tenant` adds a direct probe of the table that had no policy. These are samples of endpoints and tables, not an exhaustive matrix, and nothing adds a case when a new endpoint arrives.
4. **Application-level authorization, which is spread across the suite.** `require(permission)`, `require_any(...)`, `require_corporate`, `ensure_tenant_access` (404 for a cross-tenant read) and `effective_tenant_filter` in `backend/app/core/deps.py`, exercised wherever the routes that use them are exercised. That is most of the 460 test functions under `backend/tests`, but it is not a permission matrix either.
5. **The remaining gaps.** No test proves every tenant-scoped table's predicate is correct. No test proves every endpoint checks the permission it should. Corporate identities bypass tenant filters by design, so isolation does not apply to them at all. The OIDC path in `backend/app/modules/identity/provider.py` has never run against a real tenant. A future statement about isolation should name which of these five it rests on.

**[DECISION]** The Status Dashboard is the application with the weakest claim: an externally hosted static page. Its engineering-status board presents generated figures; its application demonstration presents synthetic data through a Demo Stub and must not connect to real client production data. Since FIT-1 that is what it does: the demonstration answers from synthetic fixtures in the page, carries no host and no network transport, and needs no CORS allowance at all. Before FIT-1 it carried the real API client against an external preview API host (the deviation section 6.2 keeps as history), and nothing in this record asserted what that host was backed by, neither production nor synthetic; that environment was never verified. The `Origin: null` allowance it once needed was a deployment decision taken outside this repository (`docs/deployment-config.md`), and this record did not change it.

---

## 9. Build, deployment and synchronization implications

**[CURRENT] and [DECISION] together:**

1. **Company Admin** builds with `vite build` to `frontend/dist`, and the API serves it at `/app` from the same origin. `npm run typecheck` covers both `frontend/` and `frontend/file-status/` tsconfig projects, which is why a File-only type error fails the frontend CI job.
2. **Status Dashboard** is built by the Files platform from `frontend/file-status`, and published manually after CI is green. There is no publish job, because a publish credential in the repository would break the founder's rule that no secret lives in the tree (`frontend/file-status/README.md`, "Publishing").
3. **Synchronization** runs in two places: the `backend` CI job runs `sync_file_sources.py --check`, and `test_status_board.py` re-derives the same comparison from the suite. Both fail when a copy differs from `frontend/src`.
4. **Adding a third application** under `apps/` would add a third build to CI and a second deploy target. That is the point at which a build orchestrator becomes worth discussing, not before.
5. **A deployment that serves the File's application view** must have `null` in `CORS_ORIGINS`. The repository default is closed. This is a property of the deployment, not of the code, and it must be stated wherever the File is described.

---

## 10. Migration strategy

**[PROPOSED]** No step below is executed, scheduled or approved by this document. Each is a separate change with its own review, and each leaves the repository working.

**Stage 0, now.** Documentation only. The boundary, the responsibilities and the target layout are recorded. No file moves.

**Stage 1, the client portal becomes its own application.** The portal is not a directory waiting to be renamed. Import analysis of `frontend/src/live/portal.tsx` (632 lines) gives a closure of five modules: `portal.tsx` itself, `live/auth.tsx`, `live/ui.tsx`, `api/client.ts` and `api/types.ts`, plus `live/live.css`, which `root.tsx` imports rather than the portal. Four of those modules are shared with the founder shell, so a second application needs either a shared package or a duplicate of each. The prerequisites are:

- a dedicated entry point and a second Vite build, because the portal currently mounts through the same `root.tsx` gate as the founder shell;
- a decision on authentication and session behaviour for a second origin, because `AuthProvider` and the login screen are shared today and the token lives in `sessionStorage`;
- the API client and shared UI extracted or duplicated (section 7), with the File's copies kept in step;
- permission and tenant-context handling unchanged, because it is server-side: a portal application makes the same requests the portal makes now;
- removal of the portal branch from `frontend/src/root.tsx`, so the Company Admin bundle stops carrying the client surface;
- CI coverage for the new build, and a deployment for the second application;
- `backend/scripts/sync_file_sources.py` updated, because the File carries `portal.tsx` and the screens it imports as copies.

How large that change is has not been measured: no import or dependency analysis exists for a target layout, so the move is not claimed to be a directory rename.

**Stage 2, the status dashboard moves only if the platform allows it.** Preconditions: the Files platform can build a project from `apps/status-dashboard`, and the published File can be re-pointed to the new path without changing its URL. If either fails, the dashboard stays at `frontend/file-status` and the target layout simply does not include it. This is the one application whose location is decided by a platform constraint rather than by preference.

**Stage 3, Company Admin moves to `apps/company-admin/`.** Last, because it is the application with a live deployment, the largest surface, and the copies the File depends on. Its move must keep `frontend/dist` or update `backend/app/main.py`'s static mount, and must keep `sync_file_sources.py`'s source paths correct.

Each stage is reversible by reverting one change. No stage is a prerequisite for the next except stage 1 before `packages/*`.

---

## 11. Consequences and trade-offs

**Gains**

- A new screen has one documented home, so an agent does not have to infer a boundary from the folder it happens to sit in.
- One repository keeps the API contract, the permission codes and the screens that use them in one review.
- The status board keeps its figures generated from a real run, which no separate repository would make easier.

**Costs and accepted trade-offs**

- Two build systems, a copy step, and a document (the sync script) that must be updated whenever the app's source stops containing the text an adaptation replaces. Accepted because the Files renderer cannot import across directories.
- One CI run gates both builds, so a documentation-only or File-only change still runs the backend suite. Accepted while the suite is fast.
- One bundle contains both the founder shell and the portal, so a client identity downloads code it will never run. Accepted as a payload concern, not a security one, because the API decides what it answers.
- The boundaries are recorded before the code matches them, so for a while the document describes a target and the tree describes something else. That gap is the reason every section above is labelled.

---

## 12. Risks and mitigations

Each risk comes from a finding in the register in section 2.6, and the register holds the path, the claim and the consequence in full. This table is the consequence view.

| Risk | Evidence it is real | Mitigation |
| --- | --- | --- |
| A copy drifts from `frontend/src` and the File shows stale behaviour | the mechanism is 20 copies, four of them text-patched | `sync_file_sources.py --check` in CI, plus `test_file_copies_match_their_source_of_truth`; the script refuses to write when an adaptation anchor disappears |
| A duplicate is not covered by the sync at all | `frontend/file-status/src/root.tsx` is byte-identical to `frontend/src/root.tsx` and is in neither `COPIES` nor `LIVE` | add `root.tsx` to the sync list, or delete the copy and let `App.tsx` import it, as a small separate change |
| The File's app view reaches a real backend | closed: the view answers from a Demo Stub over synthetic fixtures and the File names no host | the checks in section 2.3 that fail on any host, transport or real authentication; `test_no_credential_is_stored_in_the_file` still keeps an account out of the tree |
| The File's API constant breaks silently | the constant names a temporary preview host; a restarted tunnel changes the host | a named tunnel or a stable server, and a document that says the constant is a deployment fact, not code |
| The File's app tab cannot sign in on a normal deployment | the File sends `Origin: null`; the repository default refuses it | the deployment must add `null` deliberately; `docs/deployment-config.md` states the trade-off |
| Documentation describes a tree that no longer exists | four stale statements in `frontend/file-status/README.md`, one in `docs/milestone-9-client-portal.md`, one in `docs/milestone-7-frontend.md` | correct them in a documentation change; the sync script's `PATCHES` table is the source of truth for adaptations |
| The proposed layout is mistaken for the tree | nothing under `apps/` or `packages/` exists | every mention carries **[PROPOSED]**; section 10 says no stage is executed |
| A tenant isolation claim outruns the enforcement | the portal shares a bundle with the admin app | section 8 states what the tests establish and what they do not, and keeps routing, authorization and isolation apart |
| Hand-maintained API types drift from the backend | `src/api/types.ts` is not generated | open decision 5 in section 13; finding P3 |

---

## 13. Open decisions and the one deferred implementation

This record decides none of the items below and does not propose that it will. Each names the finding it comes from.

**Implemented, no longer deferred**

- **FIT-1, the isolated demonstration in the Status Dashboard: implemented.** The decision in section 6.2 stands unchanged. What the task required, and what was done:
  - the stub had to come out of the sync, because `frontend/file-status/src/api/client.ts` was written from `frontend/src/api/client.ts` through `COPIES` plus a `PATCHES` entry. It is now hand-maintained in the File, the sync no longer writes it, and `test_the_demo_stub_is_not_overwritten_by_the_sync` fails if it returns;
  - `src/api/config.ts` is gone, because the host it existed to hold is gone;
  - `test_the_api_base_url_lives_in_one_constant` is replaced by checks that fail on any external host, on any network transport, and on a real authentication flow;
  - the demonstration labelling the decision requires is in the page chrome, above the screens and outside their scroll container;
  - `test_the_file_carries_every_live_screen` still passes: the screens stay, only their data source changed.
  Evidence, including the build and the published generation, is in section 14.4.

**Open decisions**

1. **When does the client portal become its own application?** (D5) The screens exist inside `frontend/`; stage 1 in section 10 lists the prerequisites and is not scheduled.
2. **Does the repository adopt `apps/` and `packages/`?** The target is approved as a direction; the change that creates the directories is not, and nothing under either path exists.
3. **Does a build orchestrator ever become necessary?** Not before a third application or a real cross-application build.
4. **Which sharing mechanism replaces the copies, if any?** (D2, U1) Section 7 lists three routes and chooses none; the copies and the uncovered `root.tsx` are what the choice is about.
5. **Do API types become generated from the OpenAPI document?** (P3) That would make `packages/api-contracts` meaningful, and it needs a decision about where generation runs.
6. **Is `frontend/file-status/` the long-term home of the status board?** (A3) Its path is bound to the Files project, which makes the location a platform question.
7. **Are the stale documents corrected, and in which change?** (D1 to D6, V1) This record describes them as wrong; correcting `frontend/file-status/README.md`, `docs/milestone-7-frontend.md` and `docs/milestone-9-client-portal.md` is a separate documentation change, and the `PATCHES` table in `sync_file_sources.py` is the source of truth for what the adaptations are.
8. **When is Auth0 wired?** (A4) Specified in `docs/deployment-config.md`, unproven, and outside this decision.

---

## 14. What was verified for this document

Two kinds of check are kept apart: what the author of this document ran, and what CI ran on the pull request.

### 14.1 Run by the author, in a fresh clone of `main` at `7797c01`

This subsection records the state at that commit, before FIT-1. Two of its rows are superseded by 14.4: the File now does carry a Demo Stub, and `api/config.ts` no longer exists.

| Check | Command or method | Result |
| --- | --- | --- |
| the File's copies match their source | `python3 backend/scripts/sync_file_sources.py --check` | `all 20 File copies match frontend/src`, exit 0 |
| which files are patched | per-file `diff` of every copy against `frontend/src` | four files differ (`shell.tsx`, `ui.tsx`, `login.tsx`, `api/client.ts`); `live/views.tsx`, `portal.tsx` and the rest are identical |
| the File has no demo stub | `find frontend/file-status -type f` and a search for `stub`, `seed`, `demo` | no `src/stub/` directory; `demo.css` only |
| the duplicate `root.tsx` | `diff frontend/src/root.tsx frontend/file-status/src/root.tsx` | identical, and absent from the sync list |
| the API base constant | `frontend/file-status/src/api/config.ts` | one exported constant naming one host |
| the entry chain and gates | `index.html`, `src/main.tsx`, `src/root.tsx`, `src/live/shell.tsx`, `src/live/portal.tsx` read in full | as described in section 2.1 |
| backend enforcement | `deps.py`, `database.py`, `0037_rls_coverage.py`, `test_rls_coverage.py`, `test_tenant_isolation.py` read | as described in sections 2.4 and 8 |
| the portal's dependency surface | import analysis of `frontend/src/live/portal.tsx` | 5 modules (`portal.tsx`, `live/auth.tsx`, `live/ui.tsx`, `api/client.ts`, `api/types.ts`) plus `live.css`, imported by `root.tsx` |
| CI jobs | `.github/workflows/ci.yml` read in full | five jobs, as described in section 2.3 |
| no earlier architecture record | search for `monorepo`, `apps/`, `packages/`, `ADR-`, `architecture decision` across `README.md`, `docs/`, `documentation/`, `backend/README.md`; `documentation/architecture/README.md` read | nothing but a placeholder |
| tree size for the two apps | file and line counts under `frontend/src` and `frontend/file-status/src` | 24 source files / 16,175 lines, and 28 files / 17,575 lines |

### 14.2 Run by CI on this pull request

The head this revision was written against is `032deb7101438ecd6177b5b3189e3ad3ffb2bc2b`. GitHub Actions run #68 (run id `48519345883`, event `pull_request`) completed with conclusion `success`, and all five jobs succeeded:

| Job | Result |
| --- | --- |
| backend tests (pytest, then `build_status.py --check`, then `sync_file_sources.py --check`) | success |
| migration chain from an empty database | success |
| no credentials in the tree | success |
| frontend typecheck and build | success |
| build the API image | success |

At the time of the recorded run, pushes started new runs. The current workflow is manual-only (`workflow_dispatch`), so later pushes do not start runs automatically. This record names the historical run that tested the commit it was reviewed at.

### 14.3 Not verified, and therefore not claimed

- Whether the suite is green at the commit that carries this file. The figure `485 passed / 1 skipped / 0 failed` is what `status.generated.json` records from the run on `0701a59`, and it is quoted as the file's content, not as a run performed by the author. Section 14.2 records a historical run for its named head. The current workflow is manual-only, so this pull request does not run the suite automatically.
- Whether the external API host the demonstration used before FIT-1 answers today. The File no longer names it, and nothing here depends on the answer.
- What that external preview host was backed by. It is not claimed to have held production data and not claimed to have held synthetic data; the environment was never verified.
- Whether the platform renders the published File identically to the browser build that was checked. The evidence in 14.4 is a browser measurement of a Files build of the same tree, plus the same-origin resource timeline; the renderer's behaviour at any later platform version is not asserted.
- Whether a Files project can be built from a path other than the one the published File was created from (section 10, stage 2).
- Anything about the Auth0 tenant, which does not exist.

### 14.4 FIT-1: the implementation, measured

Run on the branch that implements FIT-1, in the repository's own working tree, not quoted from an earlier record.

| Check | Command or method | Result |
| --- | --- | --- |
| the File's copies match their source | `python3 backend/scripts/sync_file_sources.py --check` | `all 20 File copies match frontend/src`, exit 0 |
| which files the sync still patches | `sync_file_sources.py` read | three copies patched (`shell.tsx`, `ui.tsx`, `login.tsx`); `api/client.ts` is no longer copied and `api/config.ts` does not exist |
| the File has a Demo Stub | `find frontend/file-status/src -type f` and a read of `api/client.ts` | `src/api/client.ts` is the stub; `src/demo/fixtures.ts` and `src/demo/session.ts` hold the synthetic records and personas |
| no external host, no transport | `python3 -m pytest -q tests/test_status_board.py` | the host, transport, stub, sync, authentication, banner, persona, board-independence and fixture-identity tests pass |
| the screens still all arrive | the same run | `test_the_file_carries_every_live_screen` passes: 16 founder tabs and 9 portal tabs still present |
| the File typechecks as a Files project | `npx tsc -p file-status --noEmit` | exit 0 |
| the published page makes no external request | the built File opened in a browser; `performance.getEntriesByType('resource')` read from the frame | 16 resource entries, every one same-origin on the Files host; zero external origins. Founder: 16 tabs render with data and no error text. Client: 9 tabs render. Banner visible in both. Console clean. A simulated approval moved the pending count 3 to 2 |
| the demonstration's organization | `frontend/file-status/src/demo/organization.ts` read, and eight tests in `test_status_board.py` over the blueprint data itself | divisions, roles and agents derive from `DIVISIONS`, `ROLES` and `AGENTS`; 7 divisions, 83 roles, 20 active, 63 inactive, 6 agents; every division's stated counts reconcile with the roles filed under it; every role has a division; every chief and every agent-role assignment names a defined role |
| the rendered organization | the published File opened in a browser, the organization tab walked | 7 department rows; their position counts sum to 83; heads AG-01 to AG-05; the technology and corporate-services divisions show no recorded head, because the blueprint assigns those chief roles no agent; the workforce tab lists the six blueprint agents, all active |
| publication | `tools file build`, then `tools file publish` | generation **31**, revision `filerevision-01M9G0E9NPZ0DSMGAM6M4RE44B`, access `PRIVATE`, https://files.instinct.com/9b29z7hceo6b |
| earlier publications, kept as history | the same two commands, earlier in the same pull request | generation **30**, revision `filerevision-01M9FZDJHC357BYPR870TKV3MA`, the blueprint-alignment publication, and generation **29**, revision `filerevision-01M9FY6B3994QM4SVHM3Y39AEH`, the first FIT-1 publication before the alignment |
| the published page itself | the plain File URL opened in a browser after publication; `performance.getEntriesByType('resource')` read again | redirects to revision `01M9G0E9NPZ0DSMGAM6M4RE44B`; 16 resource entries, all same-origin; banner and blueprint summary present; 7 departments whose position counts sum to 83, 6 agents on the workforce tab; both personas present; no error text |

The demonstration was verified in a browser against a Files build of the same tree, before publication: both personas, every tab, the permanent banner, the blueprint summary, the organization and workforce tabs, the in-memory simulation (approving one request moved the pending count from 3 to 2), the portal's access-boundary panel answering "مرفوض (404)" for another client's records, three client records and three pending approvals, and the resource timeline above. The same revision was then published as generation 31 and checked again at the plain File URL, which serves it.

CI on the head `d559114`, run `48547771139` (event `pull_request`, pull request #6), concluded `success` with all five jobs green: backend tests (`507 passed, 1 skipped`, then `status figures match this run and this tree` and `all 20 File copies match frontend/src`), no credentials in the tree, migration chain from an empty database, frontend typecheck and build, and the API image build. The head before it, `b67a25f`, passed the same five jobs in run `48544117916` with `499 passed, 1 skipped`.

---

## 15. Evidence: exact paths and references

**Applications and entry points**

- `frontend/index.html`, `frontend/src/main.tsx`, `frontend/src/root.tsx`
- `frontend/src/live/shell.tsx` (16 founder tabs, hash routing, blueprint banner), `frontend/src/live/portal.tsx` (9 portal tabs), `frontend/src/live/auth.tsx` (session gate)
- `frontend/src/App.tsx`, `frontend/src/blueprint.ts` (static deck and its sample data)
- `frontend/file-status/src/App.tsx` (page and two-view switch), `frontend/file-status/src/main.tsx` (hosted entry), `frontend/file-status/src/board.tsx` (status board), `frontend/file-status/src/root.tsx`, `frontend/file-status/src/api/client.ts` (the Demo Stub), `frontend/file-status/src/demo/fixtures.ts`, `frontend/file-status/src/demo/session.ts`, `frontend/file-status/src/status.generated.json`, `frontend/file-status/status-log.json`

**Build and type checking**

- `frontend/package.json` (`build`, `typecheck` covering both projects), `frontend/vite.config.ts` (`base: '/app/'`, the `@instinct/files` alias, the `/api` dev proxy), `frontend/tsconfig.json`, `frontend/file-status/tsconfig.json`, `frontend/dev/instinct-files-shim.tsx`

**Client and types**

- `frontend/src/api/client.ts` (envelope, `Idempotency-Key`, token storage with an in-memory fallback), `frontend/src/api/types.ts`, `frontend/file-status/src/api/client.ts`

**Synchronization**

- `backend/scripts/sync_file_sources.py` (`COPIES`, `LIVE`, `PATCHES`, `PREPEND`, `wanted()`, `--check`)
- `backend/tests/test_status_board.py` (the checks listed in section 2.3)
- `backend/scripts/build_status.py` (`inputs_hash` over `backend/tests/**`, the migrations and `status-log.json`)

**Backend enforcement and deployment**

- `backend/app/core/deps.py`, `backend/app/core/database.py` (`apply_scope`, `current_scope`)
- `backend/app/modules/identity/provider.py` (`corporate_scope = bool(user.is_founder)`), `backend/app/modules/identity/router.py`
- `backend/migrations/versions/0002_row_level_security_and_grants.py`, `backend/migrations/versions/0037_rls_coverage.py`, `backend/tests/test_rls_coverage.py`
- `backend/app/main.py` (the `/app` static mount and the fallback root), `backend/app/core/config.py` (`cors_origin_list`, `cors_origin_regex_value`)
- `docker-compose.yml`, `.github/workflows/ci.yml`

**Documentation**

- `README.md` (lines 63 to 68, 379 to 428: the published File versus `/app`), `docs/milestone-7-frontend.md`, `docs/milestone-9-client-portal.md`, `docs/deployment-config.md` ("Cross-origin access", "Identity"), `frontend/file-status/README.md`, `backend/README.md` (line 9, the TIS-001 Part 3.1 layout)
- `documentation/architecture/README.md` (placeholder), `documentation/office-prototype-static/` (the historical snapshot of published version 20)
- `docs/proposals/0001-account-code-mapping-key.md` (the repository's existing decision-record convention: a status line, then why, what changes, and what is not applied)

---

## 16. Summary of the decision in one paragraph

One repository, several frontend applications with responsibilities that do not overlap: Company Admin as the only application connected to the operational backend, the Status Dashboard as a separate, externally hosted Files project that reports engineering state from generated figures and demonstrates screens from synthetic data through a Demo Stub, and a Client Portal that will become its own application when its own build and deployment justify it. Shared code moves into packages only when a second consumer exists and the Files renderer's inability to import across directories has an answer. Nothing moves, and nothing new is created, until a change says so. The Status Dashboard's application view is the case that proved it: it used to call an external API host, that was recorded here as a deviation, and FIT-1 replaced it with the Demo Stub over synthetic fixtures this decision requires (section 13, evidence in section 14.4).

Everything the inspection found, including what did not change the decision, is in the findings register in section 2.6; the five findings FIT-1 closed are marked there. Every item still open is in section 13, which no longer carries a deferred implementation: FIT-1 is done.
