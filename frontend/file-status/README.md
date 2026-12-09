# file-status — the published status board

This directory is the source of the File published at
<https://files.instinct.com/9b29z7hceo6b> (PRIVATE, owner only).

It is a **File project**, not part of the `frontend/` Vite build and not served
by the backend. The platform's Files renderer compiles these `.tsx` sources with
esbuild and renders them in headless Chrome. There is no `package.json`, no dev
server and no backend wiring: the page reads nothing at run time.

## Two views behind one switch

`src/App.tsx` is the page (the Files build also needs `src/main.tsx`, which mounts
the same component). It renders:

* **حالة الشغل** — the status board from `src/board.tsx`, whose figures are
  generated (see below);
* **التطبيق** — the live app's own screens from `frontend/src/live/`, running
  against a demo stub instead of the backend.

A File is static and cannot reach the API, so `src/api/client.ts` here is a stub
that answers every call the screens make from `src/stub/seed.ts`. It exports the
same names with the same signatures as `frontend/src/api/client.ts`: switching
back to the real backend is replacing that one file. The seed is invented to
exercise the screens, it is never measured, and every screen that reads it sits
under a sticky banner that says so in Arabic, above the app, on every tab.

The copies are build output, not source. The Files build cannot resolve an import
from outside the project directory (it answers `Could not resolve "../../src/..."`),
so `backend/scripts/sync_file_sources.py` writes every copy from `frontend/src`
and applies the four renderer adaptations by name, with the reason: `shell.tsx`
(the blueprint tab points at `deck-app.tsx`), `ui.tsx` (the renderer's React has
no `useSyncExternalStore`), `login.tsx` (no `import.meta.env` in a static bundle)
and `views.tsx` (the hint lines that claimed a direct read from `ops.tasks` and
friends now say the data is demo).

Do not edit a copy: edit `frontend/src` and run

```bash
cd backend && python scripts/sync_file_sources.py
```

CI runs the same script with `--check` and fails when a copy stops matching its
source, and `backend/tests/test_status_board.py` checks it again from the suite.

## The figures are generated, never typed

`src/status.generated.json` is written by `backend/scripts/build_status.py` from

* the junit XML of a real pytest run (suite passed / skipped / failed),
* the revision graph in `backend/alembic/versions` (migration head),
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

* `src/App.tsx` — the page: the switch, the demo banner, and the two views
* `src/main.tsx` — the entry the Files build requires; mounts the same `App`
* `src/board.tsx` — the board: tabs, founder view, approvals, tasks, map, structure,
  and the generated status strip at the top
* `src/live/` — the live app's screens, copied from `frontend/src/live/`
* `src/deck-app.tsx` — the blueprint deck the app's blueprint tab renders
* `src/api/client.ts` — the demo stub; `src/api/types.ts` — the API's types
* `src/stub/seed.ts` — the demo data, invented, never measured
* `src/blueprint.ts` — the blueprint document data (roles, divisions, agents,
  tasks, approvals, departments, memory notes)
* `src/workforce.ts`, `src/workforce-views.tsx` — the agents tab
* `src/commercial.ts`, `src/commercial-views.tsx` — packages, clients, KPI board
* `src/ops.ts`, `src/ops-views.tsx` — the operations tab
* `src/scene.tsx` — the isometric office scene
* `src/style.css` — all styles, including the status strip
* `src/status.generated.json` — the generated figures (do not edit by hand)
* `status-log.json` — the defect and blocker records the figures are counted from
* `src/preview.jpg` — the link-card image used when publishing

## Relationship to `frontend/`

`frontend/` is the application the backend serves at `/app`, and its blueprint
tab renders the same deck from `frontend/src/`. The view modules here are copies
of `frontend/src/` ones and `backend/tests/test_status_board.py` fails if they
stop matching. `blueprint.ts` is deliberately *not* pinned: this copy is the
published revision's data, and `frontend/src/blueprint.ts` carries a newer set of
sample tasks. Unifying the two data sets is a decision, not a copy.
