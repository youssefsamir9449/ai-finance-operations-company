"""The published board's figures must come from a run, not from memory.

`frontend/file-status/src/status.generated.json` is what the status board shows.
It is written by `backend/scripts/build_status.py` from a junit result, the
alembic revision graph and `frontend/file-status/status-log.json`. It can lie in
four ways, and this module fails on each of them:

* a figure that no longer matches the tree, because a test, a migration or the
  log changed and nobody regenerated (the recorded input hash stops matching),
* a migration head that moved without the file moving,
* a count that disagrees with the rows it summarises,
* a typed count coming back into the board's source.

The fix is always the same command, and every failure message says it.
"""
from __future__ import annotations

import json
import pathlib
import sys

import pytest

BACKEND = pathlib.Path(__file__).resolve().parent.parent
ROOT = BACKEND.parent
sys.path.insert(0, str(BACKEND / "scripts"))

import build_status  # noqa: E402

STATUS = ROOT / "frontend" / "file-status" / "src" / "status.generated.json"
LOG = ROOT / "frontend" / "file-status" / "status-log.json"
BOARD = ROOT / "frontend" / "file-status" / "src"

REGENERATE = (
    "regenerate it: cd backend && python -m pytest -q --junitxml=/tmp/junit.xml "
    "&& python scripts/build_status.py --junit /tmp/junit.xml"
)

# Modules the board shares with the live app's blueprint tab. They are copies, so
# the only thing that keeps them honest is this comparison.
SHARED = (
    "commercial.ts",
    "commercial-views.tsx",
    "ops.ts",
    "ops-views.tsx",
    "scene.tsx",
    "workforce.ts",
    "workforce-views.tsx",
)


@pytest.fixture(scope="module")
def status() -> dict:
    assert STATUS.exists(), f"{STATUS} does not exist; {REGENERATE}"
    return json.loads(STATUS.read_text(encoding="utf-8"))


def test_generated_file_matches_the_current_tree(status: dict) -> None:
    """A change to a test, a migration or the log must move the figures."""
    recorded = status["inputs_hash"]
    current = build_status.inputs_hash(LOG)
    assert recorded == current, (
        "the status figures were generated from a different tree than this one "
        f"(recorded {recorded}, current {current}); {REGENERATE}"
    )


def test_migration_head_is_the_current_head(status: dict) -> None:
    head, revisions = build_status.migration_graph()
    assert status["migrations"]["head"] == head, (
        f"the board shows head {status['migrations']['head']} but the chain is at {head}; "
        f"{REGENERATE}"
    )
    assert status["migrations"]["revisions"] == revisions


def test_suite_counts_add_up(status: dict) -> None:
    suite = status["suite"]
    assert suite["total"] == suite["passed"] + suite["skipped"] + suite["failed"]
    assert suite["total"] > 0, "a suite with no tests is not a result"


def test_every_count_matches_the_rows_it_summarises(status: dict) -> None:
    log = json.loads(LOG.read_text(encoding="utf-8"))
    kpis = {kpi["id"]: kpi for kpi in status["kpis"]}

    assert len(status["defects"]) == len(log["defects"])
    assert len(status["blockers"]) == len(log["blockers"])
    assert kpis["defects"]["value"] == str(len(log["defects"]))
    assert kpis["blockers"]["value"] == str(len(log["blockers"]))
    assert kpis["suite"]["value"] == f"{status['suite']['passed']} / {status['suite']['skipped']}"
    assert status["migrations"]["head"].startswith(kpis["migrations"]["value"]), (
        "the migration figure on the board is not a prefix of the real head"
    )
    assert {row["id"] for row in status["defects"]} == {row["id"] for row in log["defects"]}


def test_no_count_is_typed_into_the_board() -> None:
    """The board reads the generated file; a KPI block in source is the old bug."""
    app = (BOARD / "App.tsx").read_text(encoding="utf-8")
    blueprint = (BOARD / "blueprint.ts").read_text(encoding="utf-8")
    assert "status.generated.json" in app, "the board no longer imports the generated figures"
    assert "export const KPIS" not in blueprint, (
        "a typed KPI block is back in the board's blueprint.ts; the figures come from "
        "status.generated.json, not from source"
    )


@pytest.mark.parametrize("name", SHARED)
def test_shared_module_matches_the_live_app(name: str) -> None:
    """The board carries copies of the live app's modules; they must not drift."""
    board_copy = (BOARD / name).read_text(encoding="utf-8")
    app_copy = (ROOT / "frontend" / "src" / name).read_text(encoding="utf-8")
    assert board_copy == app_copy, (
        f"frontend/file-status/src/{name} and frontend/src/{name} have diverged. "
        "Copy one over the other deliberately, or the board and the app tell "
        "different stories."
    )
