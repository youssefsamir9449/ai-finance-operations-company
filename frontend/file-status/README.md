# file-status — the published status board

This directory is the source of the File published at
<https://files.instinct.com/9b29z7hceo6b> (PRIVATE, owner only).

It is a **File project**, not part of the `frontend/` Vite build and not served
by the backend. The platform's Files renderer compiles these `.tsx` sources with
esbuild and renders them in headless Chrome. There is no `package.json`, no dev
server and no backend wiring: the page reads nothing at run time.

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

* `src/main.tsx` — entry, mounts `FileRouter` from `@instinct/files` and renders `App`
* `src/App.tsx` — the board: tabs, founder view, approvals, tasks, map, structure,
  and the generated status strip at the top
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
