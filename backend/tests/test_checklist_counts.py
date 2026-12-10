"""The checklist's figures, and the coverage claims built on top of them, must be true.

Two readers of `docs/master-implementation-checklist.md` got two numbers: the
one who counted the tasks and the one who read the progress summary. The
summary was right and the counting script was wrong, because it carried the
workstream and phase past the last workstream and counted seven methodology
checkboxes as implementation tasks. A plausible total is worse than no total,
so the script now refuses to report unless the structure is the one it expects,
and these tests hold it to that.

The coverage artifacts make a stronger claim: that every requirement in the
founder's plan is carried by a named task, or added, or deferred with a reason.
A claim like that is worth nothing unless it is derived from the documents and
checked against them, so the tests below recompute it and fail when the
mapping, the CSV, the report and the checklist disagree.

Fixes:
* summary figures: ``python scripts/check_checklist.py --write``
* coverage artifacts: ``python scripts/build_coverage.py --write``
"""
from __future__ import annotations

import csv
import hashlib
import pathlib
import re
import sys

import pytest

BACKEND = pathlib.Path(__file__).resolve().parent.parent
ROOT = BACKEND.parent
sys.path.insert(0, str(BACKEND / "scripts"))

import build_coverage  # noqa: E402
import check_checklist  # noqa: E402

DOC = ROOT / "docs" / "master-implementation-checklist.md"
COVERAGE = ROOT / "docs" / "coverage"
SOURCE = COVERAGE / "source-plan-ar.md"
TRACE = COVERAGE / "checklist-traceability.csv"
REPORT = COVERAGE / "checklist-coverage-reconciliation.md"
BASELINE = COVERAGE / "baseline-6cc1850-items.txt"

# The uploaded source plan, hashed on receipt. If this changes, the source was
# edited, which is not allowed: the reconciliation must not bend the plan.
SOURCE_SHA256 = "86f5ffc06aa3f019a1b718fa7497be549daae35c56f2574fcbd4c35d1f77c1f6"
SOURCE_ENTRIES = 1726


@pytest.fixture(scope="module")
def text() -> str:
    return DOC.read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def structure(text: str) -> dict:
    return check_checklist.count_tasks(text)


@pytest.fixture(scope="module")
def built() -> dict:
    return build_coverage.build()


@pytest.fixture(scope="module")
def rows() -> list[dict[str, str]]:
    with TRACE.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


@pytest.fixture(scope="module")
def baseline() -> dict[str, str]:
    return build_coverage.parse_baseline(BASELINE.read_text(encoding="utf-8"))


# --- counting (review finding A) -------------------------------------------------


def test_the_checklist_has_21_workstreams_in_three_phases(structure: dict) -> None:
    assert sorted(structure["per_workstream"]) == list(range(1, 22))
    assert structure["per_phase"] == {1: structure["per_phase"][1], 2: structure["per_phase"][2], 3: structure["per_phase"][3]}
    assert sum(structure["per_phase"].values()) == structure["total"]
    assert structure["numbered"] + structure["unnumbered"] == structure["total"]


def test_summary_matches_the_body(text: str) -> None:
    problems = check_checklist.check(text)
    assert not problems, (
        "the progress summary disagrees with the tasks in the document: "
        + "; ".join(problems)
        + ". Run `python scripts/check_checklist.py --write`."
    )


def test_methodology_checkboxes_are_not_implementation_tasks(text: str, structure: dict) -> None:
    """Regression: the seven methodology checks were counted as Phase 3 tasks."""
    with_extra = text + "\n- [x] A methodology check added after the last workstream.\n"
    assert check_checklist.count_tasks(with_extra)["total"] == structure["total"]
    assert check_checklist.count_tasks(with_extra)["per_phase"][3] == structure["per_phase"][3]


def test_completed_tasks_still_count(text: str, structure: dict) -> None:
    marked = text.replace("- [ ] 1.1.1 ", "- [x] 1.1.1 ", 1)
    assert check_checklist.count_tasks(marked)["total"] == structure["total"]


def test_workstream_context_does_not_leak_past_its_section() -> None:
    document = (
        "## Phase 1: Foundation & Integration\n"
        "## 1. First\n"
        "#### 1.1 Something\n"
        "- [ ] 1.1.1 A task.\n"
        "## Notes\n"
        "- [ ] A note that is not a task.\n"
    )
    with pytest.raises(check_checklist.StructureError):
        check_checklist.count_tasks(document)


def test_a_numbered_task_outside_a_workstream_is_an_error() -> None:
    document = (
        "## Phase 1: Foundation & Integration\n"
        "## 1. First\n"
        "#### 1.1 Something\n"
        "- [ ] 1.1.1 A task.\n"
        "## Appendix\n"
        "- [ ] 1.1.2 A task in the wrong place.\n"
    )
    with pytest.raises(check_checklist.StructureError):
        check_checklist.count_tasks(document)


def test_malformed_structure_is_refused() -> None:
    duplicated = (
        "## Phase 1: Foundation & Integration\n## 1. First\n#### 1.1 A\n- [ ] 1.1.1 One.\n"
        "## 1. Again\n#### 1.1 A\n- [ ] 1.1.2 Two.\n"
    )
    misplaced = (
        "## Phase 1: Foundation & Integration\n## 1. First\n#### 1.1 A\n- [ ] 1.2.1 Wrong section.\n"
    )
    wrong_phase = (
        "## Phase 1: Foundation & Integration\n## 8. Eighth\n#### 8.1 A\n- [ ] 8.1.1 One.\n"
    )
    duplicate_number = (
        "## Phase 1: Foundation & Integration\n## 1. First\n#### 1.1 A\n"
        "- [ ] 1.1.1 One.\n- [ ] 1.1.1 Again.\n"
    )
    for document in (duplicated, misplaced, wrong_phase, duplicate_number):
        with pytest.raises(check_checklist.StructureError):
            check_checklist.count_tasks(document)


# --- source integrity (review finding E) -----------------------------------------


def test_source_plan_is_byte_identical_to_the_upload() -> None:
    assert hashlib.sha256(SOURCE.read_bytes()).hexdigest() == SOURCE_SHA256


def test_source_plan_still_holds_every_entry(built: dict) -> None:
    assert len(built["source"]) == SOURCE_ENTRIES


def test_artifacts_are_generated_and_current(built: dict) -> None:
    assert TRACE.read_text(encoding="utf-8") == build_coverage.render_csv(built), (
        "the traceability CSV is out of date; run `python scripts/build_coverage.py --write`"
    )
    assert REPORT.read_text(encoding="utf-8") == build_coverage.render_report(built), (
        "the reconciliation report is out of date; run `python scripts/build_coverage.py --write`"
    )


# --- classification (review findings B1 and B2) ----------------------------------


def test_the_composite_requirement_is_split_not_preserved(rows: list[dict[str, str]]) -> None:
    composite = [row for row in rows if row["ref"] == "1.2#5"]
    assert len(composite) == 2, "the composite entry must be represented by two atomic rows"
    assert {row["component"] for row in composite} == {"TIS-001", "DBI-001"}
    assert len({row["original_item_ar"] for row in composite}) == 1, (
        "both atomic rows keep the original Arabic sentence verbatim"
    )
    by_component = {row["component"]: row for row in composite}
    assert by_component["DBI-001"]["verdict"] == "Preserved"
    assert by_component["DBI-001"]["checklist_item"] == "1.2.4"
    assert by_component["TIS-001"]["verdict"] == "Missing"
    assert by_component["TIS-001"]["checklist_item"] == "1.2.9"


def test_no_task_is_classified_twice(rows: list[dict[str, str]]) -> None:
    """Regression: 8.18.5 and 19.6.6 were named as both Missing and Preserved."""
    for task in ("8.18.5", "19.6.6"):
        verdicts = {
            row["verdict"]
            for row in rows
            if task in (cell.strip() for cell in row["checklist_item"].split(","))
        }
        assert verdicts <= {"Missing"}, f"{task} is classified as {sorted(verdicts)}"
    added = {row["checklist_item"] for row in rows if row["verdict"] == "Missing"}
    preserved = {
        cell.strip()
        for row in rows
        if row["verdict"] in ("Preserved", "Merged")
        for cell in row["checklist_item"].split(",")
        if cell.strip()
    }
    assert not added & preserved, f"tasks classified both ways: {sorted(added & preserved)[:8]}"


def test_preserved_and_merged_tasks_existed_before_this_branch(
    rows: list[dict[str, str]], baseline: dict[str, str]
) -> None:
    offenders = [
        f"{row['ref']} -> {cell.strip()}"
        for row in rows
        if row["verdict"] in ("Preserved", "Merged")
        for cell in row["checklist_item"].split(",")
        if cell.strip() and cell.strip() not in baseline
    ]
    assert not offenders, f"classified as carried but absent from the baseline: {offenders[:8]}"


def test_missing_tasks_did_not_exist_before_this_branch(
    rows: list[dict[str, str]], baseline: dict[str, str]
) -> None:
    offenders = [
        f"{row['ref']} -> {cell.strip()}"
        for row in rows
        if row["verdict"] == "Missing"
        for cell in row["checklist_item"].split(",")
        if cell.strip() and cell.strip() in baseline
    ]
    assert not offenders, f"classified as added but already in the baseline: {offenders[:8]}"


def test_every_missing_requirement_has_a_task_added_for_it(rows: list[dict[str, str]]) -> None:
    unclosed = [row["ref"] for row in rows if row["verdict"] == "Missing" and not row["checklist_item"].strip()]
    assert not unclosed, f"marked missing with nothing added back: {unclosed[:8]}"


def test_deferred_requirements_carry_a_reason(rows: list[dict[str, str]]) -> None:
    silent = [row["ref"] for row in rows if row["verdict"] == "Deferred" and not row["note"].strip()]
    assert not silent, f"deferred with no recorded reason: {silent}"


def test_every_added_task_closes_a_requirement(built: dict) -> None:
    added = {number for number in built["current"] if number not in built["baseline"]}
    referenced = {target for row in built["rows"] for target in row["targets"]}
    assert added <= referenced, f"added tasks that close nothing: {sorted(added - referenced)[:8]}"


# --- CSV integrity (review finding B3) -------------------------------------------


def test_every_source_entry_has_one_verdict(rows: list[dict[str, str]]) -> None:
    refs = [row["ref"] for row in rows]
    assert len(set(refs)) == SOURCE_ENTRIES, "every source entry must appear"
    split = {row["ref"] for row in rows if row["component"]}
    assert all(refs.count(ref) == (2 if ref in split else 1) for ref in set(refs)), (
        "an entry appears more than once without a documented split"
    )
    assert all(row["verdict"] in {"Preserved", "Merged", "Missing", "Deferred"} for row in rows)


def test_arabic_text_is_quoted_exactly(rows: list[dict[str, str]]) -> None:
    source = SOURCE.read_text(encoding="utf-8")
    absent = [row["ref"] for row in rows if row["original_item_ar"] not in source]
    assert not absent, f"rows quote text the source plan does not contain: {absent[:5]}"


def test_named_tasks_exist_and_their_text_matches(rows: list[dict[str, str]], built: dict) -> None:
    offenders = [
        f"{row['ref']} -> {cell.strip()}"
        for row in rows
        for cell in row["checklist_item"].split(",")
        if cell.strip() and cell.strip() not in built["current"]
    ]
    assert not offenders, f"rows name tasks the checklist does not have: {offenders[:8]}"
    mismatched = [
        row["ref"]
        for row in rows
        if row["checklist_item"].strip()
        and row["checklist_text_en"]
        != " ".join(built["current"][cell.strip()] for cell in row["checklist_item"].split(",")).strip()
    ]
    assert not mismatched, f"the quoted task text differs from the checklist: {mismatched[:5]}"


# --- arithmetic (review finding C) ------------------------------------------------


def test_every_figure_reconciles(built: dict) -> None:
    metrics = built["metrics"]
    assert metrics["preserved"] + metrics["merged"] + metrics["missing"] + metrics["deferred"] == metrics[
        "atomic_requirements"
    ]
    assert metrics["distinct_targets_baseline"] + metrics["distinct_targets_added"] == metrics["distinct_targets"]
    assert metrics["distinct_targets"] + metrics["expansion"] == metrics["numbered_current"]
    assert metrics["numbered_baseline"] + metrics["added_tasks"] == metrics["numbered_current"]
    assert (
        metrics["numbered_implementation_tasks"] + metrics["unnumbered_implementation_tasks"]
        == metrics["implementation_tasks"]
    )


def test_the_report_states_the_computed_figures(built: dict) -> None:
    """Regression: the report once showed 761, 739, 857 and 855 together."""
    report = REPORT.read_text(encoding="utf-8")
    metrics = built["metrics"]
    for figure in (
        metrics["source_entries"],
        metrics["atomic_requirements"],
        metrics["preserved"],
        metrics["merged"],
        metrics["missing"],
        metrics["deferred"],
        metrics["distinct_targets"],
        metrics["distinct_targets_baseline"],
        metrics["distinct_targets_added"],
        metrics["expansion"],
        metrics["shared_targets"],
    ):
        assert str(figure) in report
    # The old figures may appear only in the table that explains why they were wrong.
    for line in report.splitlines():
        if "855" in line or "857" in line:
            assert "| 857" in line or "| 855" in line, line


def test_every_added_task_in_the_report_is_in_the_traceability_data(built: dict) -> None:
    report = REPORT.read_text(encoding="utf-8")
    added = {number for number in built["current"] if number not in built["baseline"]}
    closed = {target for row in built["rows"] for target in row["targets"]}
    for number in added:
        assert f"| {number} |" in report, f"added task {number} is missing from the report"
        assert number in closed, f"added task {number} closes no source requirement"
