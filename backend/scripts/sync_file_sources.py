"""Write the File project's copies from the app, and check they still match.

The Files build cannot resolve an import from outside the project directory — the
build answers `Could not resolve "../../src/..."` — so `frontend/file-status` has
to carry its own copies of the modules the status board reads from
`frontend/src`. Copies are where drift lives, so they are not source: this script
writes them from `frontend/src`, and the check mode fails when a copy differs
from what it would write.

The live app is no longer copied: a hosted File cannot call the API (see
`docs/deployment-config.md`), so the File shows a signpost instead.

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
    "blueprint.ts": "blueprint.ts",
    "commercial.ts": "commercial.ts",
    "commercial-views.tsx": "commercial-views.tsx",
    "ops.ts": "ops.ts",
    "ops-views.tsx": "ops-views.tsx",
    "scene.tsx": "scene.tsx",
    "workforce.ts": "workforce.ts",
    "workforce-views.tsx": "workforce-views.tsx",
}

# No adaptations are needed: the modules copied above are plain modules that the
# renderer compiles unchanged.
PATCHES: dict[str, list[tuple[str, str, str]]] = {}
PREPEND: dict[str, str] = {}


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
    return out


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check", action="store_true", help="fail if a copy differs from what this script writes"
    )
    args = parser.parse_args()

    files = wanted()
    if args.check:
        stale = [
            path
            for path, text in files.items()
            if not path.exists() or path.read_text(encoding="utf-8") != text
        ]
        if stale:
            print(f"{len(stale)} File copies do not match their source:", file=sys.stderr)
            for path in stale:
                print(f"  {path.relative_to(ROOT)}", file=sys.stderr)
            return 1
        print(f"all {len(files)} File copies match frontend/src")
        return 0

    for path, text in files.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    print(f"wrote {len(files)} files from frontend/src into frontend/file-status/src")
    return 0


if __name__ == "__main__":
    sys.exit(main())
