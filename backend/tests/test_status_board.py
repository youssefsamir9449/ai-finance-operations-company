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
    """No figure on the page is typed into source.

    The status section that read `status.generated.json` is off the page now, but
    the rule it protected still holds: the blueprint must not carry a hand-typed
    KPI block.
    """
    blueprint = (BOARD / "blueprint.ts").read_text(encoding="utf-8")
    assert "export const KPIS" not in blueprint, (
        "a typed KPI block is back in the board's blueprint.ts; the figures come from "
        "status.generated.json, not from source"
    )


def test_the_api_base_url_lives_in_one_constant() -> None:
    """One configurable constant, not scattered literals."""
    config = (BOARD / "api" / "config.ts").read_text(encoding="utf-8")
    hosts = re.findall(r"https?://[a-z0-9.\-]+", config)
    assert hosts, "api/config.ts no longer names an API host"
    for path in BOARD.rglob("*"):
        if path.is_file() and path.suffix in {".ts", ".tsx"} and path.name != "config.ts":
            text = path.read_text(encoding="utf-8")
            for host in hosts:
                assert host not in text, (
                    f"{path.relative_to(ROOT)} hard-codes the API host {host}; it belongs in "
                    "api/config.ts alone"
                )


def test_no_credential_is_stored_in_the_file() -> None:
    """The File carries the login screen, never the account."""
    literal = re.compile(r"""password\s*[:=]\s*['"][^'"]+['"]""")
    for path in BOARD.rglob("*"):
        if not path.is_file() or path.suffix not in {".ts", ".tsx", ".json", ".md", ".css"}:
            continue
        text = path.read_text(encoding="utf-8")
        assert not literal.search(text), f"{path.relative_to(ROOT)} carries a password literal"
        assert "founder@aicos" not in text, f"{path.relative_to(ROOT)} carries the founder account"
        assert not re.search(r"(ghp_[A-Za-z0-9]{20,}|sk-[A-Za-z0-9]{20,})", text), (
            f"{path.relative_to(ROOT)} carries a token"
        )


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


def test_the_file_root_is_a_copy_of_the_app_root() -> None:
    """The gate that picks founder or portal in the File is the app's own root.

    `frontend/file-status/src/root.tsx` decides which surface the published File
    renders, so a hand-kept twin could send a portal identity to the founder shell
    with nothing failing. It belongs in the sync's `COPIES`, and this checks both
    that it stays there and that the copy on disk is what the sync would write.
    """
    import sync_file_sources

    assert sync_file_sources.COPIES.get("root.tsx") == "root.tsx", (
        "root.tsx is not in the sync's COPIES; the File's founder-or-portal gate can "
        "drift from frontend/src/root.tsx without failing a build"
    )
    expected = sync_file_sources.wanted()[BOARD / "root.tsx"]
    current = (BOARD / "root.tsx").read_text(encoding="utf-8")
    assert current == expected, (
        "frontend/file-status/src/root.tsx no longer matches frontend/src/root.tsx; "
        "run `cd backend && python scripts/sync_file_sources.py`"
    )


def test_the_file_carries_every_live_screen() -> None:
    """A screen missing from the File is a screen the published app does not have."""
    for source in sorted((ROOT / "frontend" / "src" / "live").iterdir()):
        if source.suffix not in {".tsx", ".css"}:
            continue
        assert (BOARD / "live" / source.name).exists(), f"{source.name} is not in the File"


def test_the_page_keeps_the_board_and_the_app_but_not_the_status_block() -> None:
    """He asked for the status block to come off the page, not for the board.

    The header, the note, the nine tabs and the blueprint stay, and the app stays
    one click away behind its tab. What went is the generated status section.
    """
    page = (BOARD / "App.tsx").read_text(encoding="utf-8")
    assert "StatusBoard" in page and "from './root'" in page
    board = (BOARD / "board.tsx").read_text(encoding="utf-8")
    assert "hq-status" not in board
    assert "status.generated.json" not in board
