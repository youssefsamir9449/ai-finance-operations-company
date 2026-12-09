"""Turn a test run into the figures the published status board shows.

The board used to carry hand-typed numbers, and it kept them after the numbers
changed: it said 459 passed while the suite was at 470. A figure a person types
is a claim nobody re-checks. This script derives every figure from something
that just ran or from the tree itself:

* the suite counts come from the junit XML of a real pytest run (nothing is
  inferred from a log line),
* the migration head comes from the revision graph in ``alembic/versions``,
* the defect and blocker rows come from ``frontend/file-status/status-log.json``,
  which records events, not counts: the counts are computed from its rows.

It writes ``frontend/file-status/src/status.generated.json``, which the board
imports. It also records a hash of the inputs the figures came from, so the
freshness test can tell when a test, a migration or the log changed and the
figures were not regenerated.

    # write the figures (run the suite with junit first)
    python -m pytest -q --junitxml=/tmp/junit.xml
    python scripts/build_status.py --junit /tmp/junit.xml

    # verify the committed figures match this tree and this run
    python scripts/build_status.py --junit /tmp/junit.xml --check

``--check`` exits 1 when the committed file disagrees with what this run and
this tree produce, and prints which figure disagrees. That is the CI gate: a
merge cannot move the suite count without the board moving with it.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import pathlib
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from typing import Any, NoReturn

BACKEND = pathlib.Path(__file__).resolve().parent.parent
ROOT = BACKEND.parent
DEFAULT_LOG = ROOT / "frontend" / "file-status" / "status-log.json"
DEFAULT_OUT = ROOT / "frontend" / "file-status" / "src" / "status.generated.json"
VERSIONS = BACKEND / "migrations" / "versions"
CAIRO = dt.timezone(dt.timedelta(hours=2))


def fail(message: str) -> NoReturn:
    print(f"build_status: {message}", file=sys.stderr)
    raise SystemExit(2)


def read_suite(junit: pathlib.Path) -> dict[str, int]:
    """Count test cases from a junit XML produced by a real pytest run."""
    if not junit.exists():
        fail(
            f"{junit} does not exist. Run the suite with --junitxml first; the "
            "board's figures come from a run, never from a default."
        )
    tree = ET.parse(junit)
    root = tree.getroot()
    cases = list(root.iter("testcase"))
    if not cases:
        fail(f"{junit} holds no test cases, so it is not a suite result")
    passed = skipped = failed = 0
    for case in cases:
        if case.find("skipped") is not None:
            skipped += 1
        elif case.find("failure") is not None or case.find("error") is not None:
            failed += 1
        else:
            passed += 1
    return {
        "passed": passed,
        "skipped": skipped,
        "failed": failed,
        "total": passed + skipped + failed,
    }


_REVISION = re.compile(r"^revision(?::\s*str)?\s*=\s*['\"]([^'\"]+)['\"]", re.M)
_DOWN = re.compile(r"^down_revision(?::\s*[^=]+)?\s*=\s*(.+)$", re.M)


def migration_graph() -> tuple[str, int]:
    """Return (head revision, number of revisions) from the versions directory."""
    if not VERSIONS.is_dir():
        fail(f"{VERSIONS} is missing")
    revisions: dict[str, set[str]] = {}
    for path in sorted(VERSIONS.glob("*.py")):
        text = path.read_text(encoding="utf-8")
        rev = _REVISION.search(text)
        if not rev:
            fail(f"{path.name} declares no revision")
        downs: set[str] = set()
        down = _DOWN.search(text)
        if down:
            downs = set(re.findall(r"['\"]([^'\"]+)['\"]", down.group(1)))
        revisions[rev.group(1)] = downs
    referenced = {d for downs in revisions.values() for d in downs}
    heads = [rev for rev in revisions if rev not in referenced]
    if len(heads) != 1:
        fail(f"expected one head revision, found {sorted(heads)}")
    return heads[0], len(revisions)


def read_log(path: pathlib.Path) -> dict[str, list[dict[str, str]]]:
    if not path.exists():
        fail(f"{path} is missing")
    data = json.loads(path.read_text(encoding="utf-8"))
    for key in ("defects", "blockers"):
        rows = data.get(key)
        if not isinstance(rows, list) or not rows:
            fail(f"{path} has no {key}; the board cannot show a count of nothing")
        for row in rows:
            for field in ("id", "ar", "short"):
                if not row.get(field):
                    fail(f"{path}: a {key} row is missing {field}")
    for row in data["defects"]:
        if not row.get("fixed_by"):
            fail(f"{path}: defect {row['id']} has no fixed_by")
    return data


def inputs_hash(log_path: pathlib.Path) -> str:
    """Hash the inputs the figures summarise: tests, migrations, and the log."""
    digest = hashlib.sha256()
    files: list[pathlib.Path] = []
    for base, pattern in ((BACKEND / "tests", "**/*.py"), (VERSIONS, "*.py")):
        files.extend(p for p in sorted(base.glob(pattern)) if "__pycache__" not in p.parts)
    files.append(log_path)
    for path in files:
        rel = path.relative_to(ROOT).as_posix()
        digest.update(rel.encode("utf-8"))
        digest.update(b"\0")
        digest.update(hashlib.sha256(path.read_bytes()).hexdigest().encode("ascii"))
        digest.update(b"\0")
    return "sha256:" + digest.hexdigest()


def source_commit() -> str:
    try:
        out = subprocess.run(
            ["git", "-C", str(ROOT), "rev-parse", "HEAD"],
            capture_output=True,
            text=True,
            check=True,
        )
    except (subprocess.CalledProcessError, FileNotFoundError):
        return "unknown"
    return out.stdout.strip()


def build(junit: pathlib.Path, log_path: pathlib.Path) -> dict[str, Any]:
    suite = read_suite(junit)
    head, revision_count = migration_graph()
    log = read_log(log_path)
    defects = [
        {"id": row["id"], "ar": row["ar"], "fixed_by": row["fixed_by"], "short": row["short"]}
        for row in log["defects"]
    ]
    blockers = [{"id": row["id"], "ar": row["ar"], "short": row["short"]} for row in log["blockers"]]
    kpis = [
        {
            "id": "suite",
            "ar": "حزمة الاختبارات",
            "value": f"{suite['passed']} / {suite['skipped']}",
            "sub": f"{suite['passed']} عدّت، {suite['skipped']} متخطّي، {suite['failed']} فشل",
        },
        {
            "id": "migrations",
            "ar": "رأس الهجرات",
            # The number is a prefix of the real revision id, not a separate
            # figure: the full id is shown underneath it.
            "value": head.split("_")[0],
            "sub": f"{head}، {revision_count} هجرة في السلسلة",
        },
        {
            "id": "defects",
            "ar": "عيوب اتكشفت واتصلحت",
            "value": str(len(defects)),
            "sub": "اتصلحوا في " + " و".join(row["fixed_by"] for row in defects),
        },
        {
            "id": "blockers",
            "ar": "مستني قرارك",
            "value": str(len(blockers)),
            "sub": "، ".join(row["short"] for row in blockers),
        },
    ]
    return {
        "generated_at": dt.datetime.now(CAIRO).isoformat(timespec="seconds"),
        "source_commit": source_commit(),
        "inputs_hash": inputs_hash(log_path),
        "suite": suite,
        "migrations": {"head": head, "revisions": revision_count},
        "kpis": kpis,
        "defects": defects,
        "blockers": blockers,
    }


VOLATILE = ("generated_at", "source_commit")


def comparable(payload: dict[str, Any]) -> dict[str, Any]:
    return {k: v for k, v in payload.items() if k not in VOLATILE}


def check(committed: dict[str, Any], fresh: dict[str, Any]) -> int:
    a, b = comparable(committed), comparable(fresh)
    if a == b:
        print("status figures match this run and this tree")
        return 0
    print("the committed status figures do not match this run and this tree:", file=sys.stderr)
    for key in sorted(set(a) | set(b)):
        if a.get(key) != b.get(key):
            print(f"  {key}:\n    committed: {a.get(key)}\n    this run:  {b.get(key)}", file=sys.stderr)
    print(
        "regenerate with: python scripts/build_status.py --junit <junit.xml>",
        file=sys.stderr,
    )
    return 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--junit", required=True, type=pathlib.Path, help="junit XML from the suite run")
    parser.add_argument("--log", default=DEFAULT_LOG, type=pathlib.Path)
    parser.add_argument("--out", default=DEFAULT_OUT, type=pathlib.Path)
    parser.add_argument("--check", action="store_true", help="compare with the committed file")
    args = parser.parse_args(argv)

    fresh = build(args.junit, args.log)
    if args.check:
        if not args.out.exists():
            print(f"{args.out} does not exist; nothing to check", file=sys.stderr)
            return 1
        committed = json.loads(args.out.read_text(encoding="utf-8"))
        return check(committed, fresh)

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(fresh, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    suite = fresh["suite"]
    print(
        f"wrote {args.out.relative_to(ROOT)}: {suite['passed']} passed, "
        f"{suite['skipped']} skipped, {suite['failed']} failed, head {fresh['migrations']['head']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
