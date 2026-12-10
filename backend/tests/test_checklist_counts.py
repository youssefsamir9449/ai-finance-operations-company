"""The checklist's figures and its coverage table must both be true of the file.

Two readers of `docs/master-implementation-checklist.md` get two numbers: the
one who counts the tasks, and the one who reads the progress summary. They
disagreed by 55 tasks, and the summary was the one that was wrong. The
reconciliation in `docs/coverage/` then claims something about every bullet of
the founder's original plan, and a claim like that is worth nothing unless it
is checked against the file it describes.

So this module fails when:

* the progress summary disagrees with the tasks in the body,
* the traceability table does not hold one row per original item,
* a row names a checklist item that does not exist,
* a row's original text is not in the source document.

The fix for the first is `python scripts/check_checklist.py --write`; for the
rest, regenerate the table and keep the numbers honest.
"""
from __future__ import annotations

import csv
import pathlib
import re
import sys

import pytest

BACKEND = pathlib.Path(__file__).resolve().parent.parent
ROOT = BACKEND.parent
sys.path.insert(0, str(BACKEND / "scripts"))

import check_checklist  # noqa: E402

DOC = ROOT / "docs" / "master-implementation-checklist.md"
COVERAGE = ROOT / "docs" / "coverage"
SOURCE = COVERAGE / "source-plan-ar.md"
TRACE = COVERAGE / "checklist-traceability.csv"
VERDICTS = {"Preserved", "Merged", "Missing", "Deferred"}
NUMBERED = re.compile(r"^- \[[ xX]\] (\d+\.\d+\.\d+) ", re.MULTILINE)


@pytest.fixture(scope="module")
def text() -> str:
    return DOC.read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def rows() -> list[dict[str, str]]:
    with TRACE.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def test_summary_matches_the_body(text: str) -> None:
    problems = check_checklist.check(text)
    assert not problems, (
        "the progress summary disagrees with the tasks in the document: "
        + "; ".join(problems)
        + ". Run `python scripts/check_checklist.py --write`."
    )


def test_every_original_item_has_one_verdict(rows: list[dict[str, str]]) -> None:
    refs = [row["ref"] for row in rows]
    assert len(refs) == len(set(refs)), "an original item appears more than once in the table"
    assert all(row["verdict"] in VERDICTS for row in rows), sorted(
        {row["verdict"] for row in rows} - VERDICTS
    )
    assert len(rows) == 1726, f"the source plan holds 1726 items; the table has {len(rows)}"


def test_every_named_checklist_item_exists(text: str, rows: list[dict[str, str]]) -> None:
    items = set(NUMBERED.findall(text))
    missing: list[str] = []
    for row in rows:
        for target in (cell.strip() for cell in row["checklist_item"].split(",") if cell.strip()):
            if target not in items:
                missing.append(f"{row['ref']} -> {target}")
    assert not missing, f"the table names items the checklist does not have: {missing[:10]}"


def test_missing_items_are_named_and_closed(rows: list[dict[str, str]]) -> None:
    unclosed = [row["ref"] for row in rows if row["verdict"] == "Missing" and not row["checklist_item"]]
    assert not unclosed, f"these original items are marked missing with nothing added back: {unclosed[:10]}"


def test_deferred_items_carry_a_reason(rows: list[dict[str, str]]) -> None:
    silent = [row["ref"] for row in rows if row["verdict"] == "Deferred" and not row["note"].strip()]
    assert not silent, f"these original items are deferred with no recorded reason: {silent}"


def test_source_document_holds_the_quoted_items(rows: list[dict[str, str]]) -> None:
    source = SOURCE.read_text(encoding="utf-8")
    absent = [row["ref"] for row in rows if row["original_item_ar"] not in source]
    assert not absent, (
        f"{len(absent)} rows quote text the source document does not contain, "
        f"starting with {absent[:5]}"
    )
