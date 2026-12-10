# file-status: the published status board

This directory is the source of the File published at
<https://files.instinct.com/9b29z7hceo6b> (PRIVATE, owner only).

It is a **File project**, not part of the `frontend/` Vite build and not served
by the backend. The platform's Files renderer compiles these `.tsx` sources with
esbuild and renders them in headless Chrome. There is no `package.json` and no
dev server. Neither view talks to a server: the board reads generated figures
from a checked-in JSON file, and the application view runs on synthetic fixtures
in the page.

## Two views behind one switch

`src/App.tsx` is the page (the Files build also needs `src/main.tsx`, which mounts
the same component). It renders:

* **حالة الشغل**: the status board from `src/board.tsx`, whose figures are
  generated (see below);
* **التطبيق**: the application view, which is the live app's own `Root` from
  `src/root.tsx`, the same gate the app uses.

### What the application view is

It is a demonstration of the real application screens, not a reduced copy: the
same `AuthProvider`, login screen, founder shell and client portal as
`frontend/src/live/`, still kept in step with `frontend/src` by the sync script.
What changed is the data boundary.

`src/api/client.ts` is a **Demo Stub**: the same exports and method signatures the
screens were written against, answered from `src/demo/fixtures.ts` in memory. It
carries no host, no token and no transport — no `fetch`, no `XMLHttpRequest`, no
socket, no beacon — so the demonstration works with no backend running at all and
`backend/tests/test_status_board.py` fails if a host or a transport comes back.

* **Identity**: a synthetic principal per persona, in `src/demo/session.ts`, with
  reserved `.invalid` addresses. The demonstration opens signed in; nothing is
  authenticated, stored or transmitted.
* **Personas**: `src/App.tsx` carries a local switch between the founder shell
  (16 tabs) and the client portal (9 tabs), each with its own synthetic identity.
* **Data**: invented clients, documents, reports, transactions, approvals,
  workflows and exceptions in the payload shapes of `src/api/types.ts`. No record
  from any environment, real or preview, is copied in, and nothing here claims
  what that environment held.
* **Actions**: approving, rejecting, resolving, suspending, creating, pausing,
  uploading, extracting and releasing all apply to the in-memory copy. A reload
  discards them. The banner says so, permanently, on every demonstration screen.
* **Access boundary**: a portal identity asking for another client's records gets
  the 404 the real API would give it. That keeps the portal's own boundary panel
  honest; it is not a security control, because every fixture is already in the
  page.

ADR-001 section 6.2 (FIT-1) is what requires this shape: the Status Dashboard's
application demonstration must use synthetic data through an isolated Demo Stub,
must not reach a real backend or external API, and must be identified as
synthetic. Section 13 of that record marks FIT-1 implemented, with the evidence.

## The copies are build output

The Files build cannot resolve an import from outside the project directory (it
answers `Could not resolve "../../src/..."`), so
`backend/scripts/sync_file_sources.py` writes every copy from `frontend/src` and
applies four renderer adaptations by name, with the reason:

| Copy | Adaptation | Why |
| --- | --- | --- |
| `shell.tsx` | the blueprint tab imports `../deck-app` | the File carries the deck as a copy |
| `ui.tsx` | `useLastRefreshAt` reads through `useState` and `useEffect` | the renderer's React has no `useSyncExternalStore` |
| `login.tsx` | `import.meta.env` lookups replaced by an empty record | no `import.meta.env` in a static bundle |

`root.tsx`, the gate that chooses the founder shell or the client portal, is a
straight copy in the same list, so it cannot drift from `frontend/src/root.tsx`
without the check failing. `api/types.ts` is a copy too: the stub and the screens
must answer the same payload shapes the operational client does.

`src/api/client.ts` is deliberately **not** a copy and no longer appears in the
sync's lists. It is the File's own Demo Stub, hand-maintained here, and the sync
never writes it; the suite fails if it comes back into `COPIES`. `src/api/config.ts`
is gone with it: the File has no API host to configure.

Do not edit a copy: edit `frontend/src` and run

```bash
cd backend && python scripts/sync_file_sources.py
```

CI runs the same script with `--check` and fails when a copy stops matching its
source, and `backend/tests/test_status_board.py` checks it again from the suite,
including the root copy.

## The figures are generated, never typed

`src/status.generated.json` is written by `backend/scripts/build_status.py` from

* the junit XML of a real pytest run (suite passed / skipped / failed),
* the revision graph in `backend/migrations/versions` (migration head),
* `status-log.json` here (defect and blocker rows, which are records of events,
  not counts).

The board imports that file and shows it at the top of the page with the commit
it came from. That recorded commit is the one the run executed on, which is
the commit just before the one that carries the generated file: the file
cannot name the commit that contains it. Nothing on the page is a count a person typed. Two guards keep it
that way:

* `backend/tests/test_status_board.py` fails when the generated file no longer
  matches the tree (a test, a migration or the log changed and nobody
  regenerated), when the migration head moved, when a count disagrees with the
  rows it summarises, or when a typed KPI block comes back.
* CI runs the same generator in `--check` mode against the junit of the run it
  just did, so a merge cannot move the suite count without the board moving with
  it.

Regenerate after a change that moves any of those inputs:

```bash
cd backend
python -m pytest -q --junitxml=/tmp/junit.xml
python scripts/build_status.py --junit /tmp/junit.xml
```

## Publishing

Publishing is a deliberate step by an agent, after CI is green on the commit:

```bash
tools file build --file-id file-01M9C0VRPS2W9AJYYM5C9J6J2P --path frontend/file-status
tools file publish --file-id file-01M9C0VRPS2W9AJYYM5C9J6J2P --generation <current> \
  --revision-id <built revision> --preview-images src/preview.jpg
```

There is no CI publish job, because that would need a Files credential in the
repository and the founder's rule is that no secret lives in the repo.

## What is in here

* `src/App.tsx`: the page, the switch between the two views, the persona switch
  and the permanent synthetic-data banner
* `src/main.tsx`: the entry the Files build requires; mounts the same `App`
* `src/root.tsx`: the founder-or-portal gate, a copy of `frontend/src/root.tsx`
* `src/board.tsx`: the board: tabs, founder view, approvals, tasks, map, structure,
  and the generated status strip at the top
* `src/live/`: the live app's screens, copied from `frontend/src/live/`
* `src/deck-app.tsx`: the blueprint deck the app's blueprint tab renders
* `src/api/client.ts`: the Demo Stub the demonstration's screens call, answering
  from the fixtures below; `src/api/types.ts`: the API's payload types, a copy
* `src/demo/fixtures.ts`: the synthetic records; `src/demo/session.ts`: the two
  synthetic personas and the demonstration's session state
* `src/blueprint.ts`: the blueprint document data (roles, divisions, agents,
  tasks, approvals, departments, memory notes)
* `src/workforce.ts`, `src/workforce-views.tsx`: the agents tab
* `src/commercial.ts`, `src/commercial-views.tsx`: packages, clients, KPI board
* `src/ops.ts`, `src/ops-views.tsx`: the operations tab
* `src/scene.tsx`: the isometric office scene
* `src/style.css`: all styles, including the status strip; `src/demo.css`: styles
  the page loads for the two-view switch
* `src/status.generated.json`: the generated figures (do not edit by hand)
* `status-log.json`: the defect and blocker records the figures are counted from
* `src/preview.jpg`: the link-card image used when publishing

## Relationship to `frontend/`

`frontend/` is the application the backend serves at `/app`, and its blueprint
tab renders the same deck from `frontend/src/`. The view modules here are copies
of `frontend/src/` ones and `backend/tests/test_status_board.py` fails if they
stop matching. `blueprint.ts` is one of those copies: it is listed in `COPIES` and
the check fails if it stops matching `frontend/src/blueprint.ts`, so a change to
the app's blueprint data reaches this File on the next sync.
