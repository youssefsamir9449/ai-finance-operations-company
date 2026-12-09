> Corresponds to the published revision `filerevision-01M9E2SF3808NCVYJ7X6YPZKVQ` (generation 20, published 2026-12-09 20:59 EET) of https://files.instinct.com/9b29z7hceo6b; this is a static prototype rendered by the Files renderer, not a build output of `frontend/`.
# office-app — source of the Hosted File at https://files.instinct.com/9b29z7hceo6b

This is the complete source of the "وكالة العمليات المالية" office app page.

- Hosted File ID: file-01M9C0VRPS2W9AJYYM5C9J6J2P
- URL: https://files.instinct.com/9b29z7hceo6b (access: PRIVATE, owner only)
- Revision this archive matches: filerevision-01M9E2SF3808NCVYJ7X6YPZKVQ (generation 20, published 2026-12-09 20:59 EET)
- Archived: 2026-12-09 21:03 EET

## What it is

A platform-hosted static File project, not a Vite build. There is no package.json,
no vite.config, no node_modules and no dev server. The entry is src/main.tsx, which
mounts FileRouter from @instinct/files and renders App. The platform's Files
renderer compiles the .tsx sources with esbuild and renders them in headless Chrome
to produce the published page. There is no backend wiring: no fetch calls, no
import.meta.env, no API client. Every figure on the page comes either from the
blueprint document data in the .ts files or, for the task and approval views, from
state that was entered by hand from real records.

## Contents

- src/main.tsx — entry, mounts FileRouter and App
- src/App.tsx — shell, tabs, founder tab, approvals, tasks, map, structure
- src/blueprint.ts — roles, divisions, agents, task statuses, tasks, approvals, feed, departments
- src/workforce.ts — the AWS-001 81-role workforce spec data
- src/workforce-views.tsx — the agents tab
- src/commercial.ts — clients, markets, tiers, currency helper
- src/commercial-views.tsx — packages, clients, KPI board
- src/ops.ts, src/ops-views.tsx — the operations tab
- src/scene.tsx — the isometric office scene
- src/style.css — all styles
- src/preview.jpg — the link-card image used when publishing
- src/today.ts — older status data, no longer imported by App.tsx

## How it is built and published

1. Build: tools file build --file-id <file id> --path <project dir>
2. Publish: tools file publish --file-id <file id> --generation <current generation>
   --revision-id <built revision> --preview-images src/preview.jpg
Both keep the File PRIVATE. A local render for checking is:
node /skills/platform/files/render/render.mjs --project <dir> --route / --width 1280 --out <png>
