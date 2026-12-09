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
import re
import sys

import pytest

BACKEND = pathlib.Path(__file__).resolve().parent.parent
ROOT = BACKEND.parent
sys.path.insert(0, str(BACKEND / "scripts"))

import build_status  # noqa: E402

STATUS = ROOT / "frontend" / "file-status" / "src" / "status.generated.json"
LOG = ROOT / "frontend" / "file-status" / "status-log.json"
BOARD = ROOT / "frontend" / "file-status" / "src"
LIVE_APP = ROOT / "frontend" / "src"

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
    board = (BOARD / "board.tsx").read_text(encoding="utf-8")
    blueprint = (BOARD / "blueprint.ts").read_text(encoding="utf-8")
    assert "status.generated.json" in board, "the board no longer imports the generated figures"
    assert "export const KPIS" not in blueprint, (
        "a typed KPI block is back in the board's blueprint.ts; the figures come from "
        "status.generated.json, not from source"
    )


def test_the_file_cannot_reach_the_network() -> None:
    """A File is static: the stub answers every call, and nothing fetches."""
    stub = (BOARD / "api" / "client.ts").read_text(encoding="utf-8")
    for banned in ("fetch(", "XMLHttpRequest", "navigator.sendBeacon", "new WebSocket"):
        assert banned not in stub, (
            f"the File's api/client.ts contains {banned!r}; a File cannot reach the backend, "
            "so the stub must answer from seed data only"
        )
    assert "stub/seed" in stub, "the stub no longer answers from the seed file"


def test_the_stub_answers_every_call_the_screens_make() -> None:
    """A screen calling a method the stub lacks fails at run time, not at build time."""
    stub = (BOARD / "api" / "client.ts").read_text(encoding="utf-8")
    called: set[str] = set()
    for path in (BOARD / "live").glob("*.tsx"):
        called.update(re.findall(r"\bapi\.([a-zA-Z]+)", path.read_text(encoding="utf-8")))
    missing = sorted(name for name in called if f"  {name}:" not in stub)
    assert not missing, f"the demo stub does not implement {missing}"


def test_every_screen_carries_the_demo_banner() -> None:
    """The banner is the only thing separating invented figures from measured ones."""
    app = (BOARD / "App.tsx").read_text(encoding="utf-8")
    assert "fs-demo-banner" in app, "the File's app view lost its demo banner"
    assert "مش مقاسة" in app, "the banner no longer says the figures are not measured"


def test_file_copies_match_their_source_of_truth() -> None:
    """The File's copies are build output: they must equal what the sync writes."""
    sys.path.insert(0, str(BACKEND / "scripts"))
    import sync_file_sources

    stale = []
    for path, text in sorted(sync_file_sources.wanted().items()):
        current = path.read_text(encoding="utf-8") if path.exists() else None
        if current != text:
            stale.append(path.relative_to(ROOT).as_posix())
    assert not stale, (
        f"these File copies no longer match frontend/src: {stale}. They are build output, "
        "not source: run `cd backend && python scripts/sync_file_sources.py`."
    )


def test_the_file_carries_every_live_screen() -> None:
    """A screen missing from the File is a screen the published app does not have."""
    for source in sorted((ROOT / "frontend" / "src" / "live").iterdir()):
        if source.suffix not in {".tsx", ".css"}:
            continue
        assert (BOARD / "live" / source.name).exists(), f"{source.name} is not in the File"
