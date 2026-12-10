"""Write the File project's copies from the live app, and check they still match.

The Files build cannot resolve an import from outside the project directory — the
build answers `Could not resolve "../../src/..."` — so `frontend/file-status` has
to carry its own copies of the app's modules. Copies are where drift lives, so
they are not source: this script writes them from `frontend/src`, and the check
mode fails when a copy differs from what it would write.

Nothing here is hand-edited. The renderer adaptations are applied by this script,
by name, with the reason, so a copy that stops matching is a build failure rather
than a mystery.

One file is deliberately *not* a copy: the File's API client. ADR-001 section 6.2
(FIT-1) requires the published demonstration to run on synthetic local data, so
`frontend/file-status/src/api/client.ts` is a Demo Stub that answers from
`frontend/file-status/src/demo/fixtures.ts` and has no network transport at all.
It used to be a copy of `frontend/src/api/client.ts` with its base URL patched to
an external host; it is now hand-maintained for the Files project, this script
never writes it, and `backend/tests/test_status_board.py` fails if it comes back
into `COPIES`. The payload types stay synchronized: the stub and the screens must
agree on the API contract, and that contract lives in `api/types.ts`.

    python scripts/sync_file_sources.py            # write the copies
    python scripts/sync_file_sources.py --check    # fail if any copy differs
"""
from __future__ import annotations

import argparse
import pathlib
import sys

BACKEND = pathlib.Path(__file__).resolve().parent.parent
ROOT = BACKEND.parent
APP = ROOT / "frontend" / "src"
FILE = ROOT / "frontend" / "file-status" / "src"

# Straight copies: identical in the app and in the File.
COPIES = {
    # The founder-or-portal gate. A copy, not a twin: it decides which surface the
    # File renders, so drift here changes what a visitor sees without failing a build.
    "root.tsx": "root.tsx",
    "blueprint.ts": "blueprint.ts",
    "commercial.ts": "commercial.ts",
    "commercial-views.tsx": "commercial-views.tsx",
    "ops.ts": "ops.ts",
    "ops-views.tsx": "ops-views.tsx",
    "scene.tsx": "scene.tsx",
    "workforce.ts": "workforce.ts",
    "workforce-views.tsx": "workforce-views.tsx",
    "App.tsx": "deck-app.tsx",
    # The API contract, still a copy: the File's Demo Stub and the screens must
    # answer the same shapes the operational client does.
    "api/types.ts": "api/types.ts",
    # api/client.ts is intentionally absent: the File carries a hand-maintained
    # Demo Stub there (ADR-001 6.2 / FIT-1), not a copy of the live client.
}

# The live app's screens, copied and then adapted for the Files renderer.
LIVE = (
    "auth.tsx",
    "login.tsx",
    "portal.tsx",
    "shell.tsx",
    "ui.tsx",
    "views-finance.tsx",
    "views-foundation.tsx",
    "views.tsx",
    "live.css",
)

# Prepended to a copy after its patches: the import a patch relies on.
PREPEND: dict[str, str] = {}

# name -> [(source text, replacement, why)]
PATCHES: dict[str, list[tuple[str, str, str]]] = {
    "shell.tsx": [
        (
            "import { App as BlueprintApp } from '../App';",
            "import { App as BlueprintApp } from '../deck-app';",
            "the blueprint tab renders the deck copy the File carries",
        ),
    ],
    "ui.tsx": [
        (
            "import { useCallback, useEffect, useRef, useState, useSyncExternalStore } from 'react';",
            "import { useCallback, useEffect, useRef, useState } from 'react';",
            "the renderer's React has no useSyncExternalStore",
        ),
        (
            """/** When the last successful read landed, in this browser's clock. */
export function useLastRefreshAt(): number {
  return useSyncExternalStore(subscribeRefresh, () => lastRefreshAt, () => 0);
}""",
            """/**
 * When the last successful read landed, in this browser's clock.
 *
 * Adapted for the Files renderer: its React stand-in has no
 * `useSyncExternalStore`, so the same subscription is read through state. The
 * behaviour is the same — subscribe on mount, read the current value, update on
 * every refresh — and the live app keeps the original hook.
 */
export function useLastRefreshAt(): number {
  const [value, setValue] = useState(lastRefreshAt);
  useEffect(() => {
    setValue(lastRefreshAt);
    return subscribeRefresh(() => setValue(lastRefreshAt));
  }, []);
  return value;
}""",
            "no useSyncExternalStore in the renderer",
        ),
    ],
    "login.tsx": [
        (
            """const DEV_EMAIL = (import.meta.env.VITE_DEV_LOGIN_EMAIL as string | undefined) ?? '';
const DEV_PASSWORD = (import.meta.env.VITE_DEV_LOGIN_PASSWORD as string | undefined) ?? '';
const DEV_HINT_ENABLED = import.meta.env.DEV && Boolean(DEV_EMAIL && DEV_PASSWORD);""",
            """// Adapted for the File build: it compiles these sources to a static bundle with
// no `import.meta.env` at all, so the environment is empty here and the
// development hint is always off. The live app keeps the real lookup.
const ENV: Record<string, string | boolean | undefined> = {};
const DEV_EMAIL = (ENV.VITE_DEV_LOGIN_EMAIL as string | undefined) ?? '';
const DEV_PASSWORD = (ENV.VITE_DEV_LOGIN_PASSWORD as string | undefined) ?? '';
const DEV_HINT_ENABLED = ENV.DEV === true && Boolean(DEV_EMAIL && DEV_PASSWORD);""",
            "no import.meta.env in a static bundle",
        ),
    ],
}


def wanted() -> dict[pathlib.Path, str]:
    """Every file the sync writes, as target path -> expected text."""
    out: dict[pathlib.Path, str] = {}
    for source, target in COPIES.items():
        text = (APP / source).read_text(encoding="utf-8")
        for old, new, why in PATCHES.get(source, []):
            if old not in text:
                raise SystemExit(
                    f"sync_file_sources: {source} no longer contains the text the adaptation "
                    f"replaces ({old.splitlines()[0][:60]!r}) for {why}. Fix the adaptation, "
                    "do not edit the copy."
                )
            text = text.replace(old, new, 1)
        out[FILE / target] = PREPEND.get(source, "") + text
    for name in LIVE:
        text = (APP / "live" / name).read_text(encoding="utf-8")
        for old, new, _why in PATCHES.get(name, []):
            if old not in text:
                raise SystemExit(
                    f"sync_file_sources: the source of {name} no longer contains the text the "
                    f"adaptation replaces ({old.splitlines()[0][:60]!r}). Fix the adaptation, "
                    "do not edit the copy."
                )
            text = text.replace(old, new, 1)
        out[FILE / "live" / name] = text
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="fail if a copy differs from its source")
    args = parser.parse_args(argv)

    expected = wanted()
    if args.check:
        stale = []
        for path, text in sorted(expected.items()):
            current = path.read_text(encoding="utf-8") if path.exists() else None
            if current != text:
                stale.append(path.relative_to(ROOT).as_posix())
        if stale:
            print("these File copies no longer match frontend/src:", file=sys.stderr)
            for name in stale:
                print(f"  {name}", file=sys.stderr)
            print("run: cd backend && python scripts/sync_file_sources.py", file=sys.stderr)
            return 1
        print(f"all {len(expected)} File copies match frontend/src")
        return 0

    for path, text in expected.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        if not path.exists() or path.read_text(encoding="utf-8") != text:
            path.write_text(text, encoding="utf-8")
    print(f"wrote {len(expected)} files from frontend/src into frontend/file-status/src")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
