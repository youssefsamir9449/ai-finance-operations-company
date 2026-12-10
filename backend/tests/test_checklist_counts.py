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
import json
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
        if row["verdict"] == "Preserved"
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
        if row["verdict"] == "Preserved"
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


# --- semantic classification (audit spec, workstreams 2, 3 and 6) -----------------
#
# The verdict column says how a requirement was carried. The classification says
# whether the task that carries it does what the requirement asks for, which is a
# judgement and cannot be read out of the English by a test. What a review can
# leave behind is checked here instead: every requirement classified, every
# classification reasoned in its own words and citing the task it names, nothing
# called covered without a task, and no blanket sentence pasted over a group.

CLASSIFICATIONS = {"Covered", "Partially Covered", "Not Covered", "Deferred"}


def test_every_requirement_carries_one_of_the_four_classifications(
    rows: list[dict[str, str]],
) -> None:
    unknown = sorted({row["coverage"] for row in rows} - CLASSIFICATIONS)
    assert not unknown, f"classifications outside the four the review allows: {unknown}"


def test_no_requirement_is_left_unreviewed(built: dict) -> None:
    assert built["metrics"]["unreviewed"] == 0


def test_every_classification_states_its_reasoning(rows: list[dict[str, str]]) -> None:
    empty = [row["ref"] for row in rows if not row["justification"].strip()]
    assert not empty, f"classified with no justification: {empty[:8]}"


def test_a_justification_names_the_task_it_justifies(rows: list[dict[str, str]]) -> None:
    """A justification that does not say what in the task does the job justifies nothing."""
    offenders = [
        row["ref"]
        for row in rows
        if row["checklist_item"].strip()
        and not any(
            cell.strip() in row["justification"] for cell in row["checklist_item"].split(",")
        )
    ]
    assert not offenders, f"the justification never names the task it claims: {offenders[:8]}"


def test_a_deferred_requirement_names_no_task_and_says_why(rows: list[dict[str, str]]) -> None:
    deferred = [row for row in rows if row["coverage"] == "Deferred"]
    assert deferred, "the two recorded deferrals are part of the evidence; none found"
    assert all(not row["checklist_item"].strip() for row in deferred), "a deferral names a task"
    assert all(row["justification"].startswith("Deferred") for row in deferred)


def test_no_requirement_is_marked_covered_without_a_task(rows: list[dict[str, str]]) -> None:
    offenders = [
        row["ref"]
        for row in rows
        if row["coverage"] in {"Covered", "Partially Covered"} and not row["checklist_item"].strip()
    ]
    assert not offenders, f"called covered with nothing to point at: {offenders[:8]}"


def test_a_partial_classification_records_what_is_missing(rows: list[dict[str, str]]) -> None:
    partial = [row for row in rows if row["coverage"] == "Partially Covered"]
    assert all(row["missing_scope"].strip() for row in partial), (
        "a partial verdict without the missing scope is a gap dressed as a classification"
    )


def test_a_shared_task_is_justified_requirement_by_requirement(
    rows: list[dict[str, str]],
) -> None:
    """Many requirements may share one task, but each has to say why in its own right."""
    by_ref = {row["ref"]: row for row in rows}
    groups: dict[str, list[str]] = {}
    for row in rows:
        for cell in row["checklist_item"].split(","):
            if cell.strip():
                groups.setdefault(cell.strip(), []).append(row["ref"])
    unreasoned = [
        target for target, refs in groups.items() if any(not by_ref[ref]["justification"].strip() for ref in refs)
    ]
    assert not unreasoned, f"shared tasks with an unjustified member: {unreasoned[:8]}"
    blanket = [
        target
        for target, refs in groups.items()
        if len(refs) >= 3 and len({by_ref[ref]["justification"] for ref in refs}) == 1
    ]
    assert not blanket, f"one sentence pasted over every requirement on the task: {blanket[:8]}"


def test_the_report_figures_match_the_classifications(
    rows: list[dict[str, str]], built: dict
) -> None:
    report = REPORT.read_text(encoding="utf-8")
    for classification in ("Covered", "Partially Covered", "Not Covered", "Deferred"):
        counted = sum(1 for row in rows if row["coverage"] == classification)
        assert f"| {classification} | {counted} |" in report, classification
    assert sum(1 for row in rows) == built["metrics"]["atomic_requirements"]


def test_source_items_and_target_tasks_are_reported_separately(built: dict) -> None:
    """The 1726 requirements and the 1608 tasks are different populations."""
    report = REPORT.read_text(encoding="utf-8")
    metrics = built["metrics"]
    assert f"{metrics['source_entries']} source entries" in report
    assert f"**{metrics['atomic_requirements']}**" in report
    assert f"{metrics['numbered_current']} numbered tasks" in report
    assert metrics["source_entries"] != metrics["numbered_current"]


def test_the_workstream_and_phase_boundaries_are_parsed_once(built: dict) -> None:
    metrics = built["metrics"]
    per_workstream = metrics["per_workstream"]
    assert sorted(per_workstream) == list(range(1, 22))
    assert sum(entry["numbered"] for entry in per_workstream.values()) == metrics["numbered_current"]
    assert sum(entry["total"] for entry in per_workstream.values()) == metrics["implementation_tasks"]
    assert sum(metrics["per_phase"].values()) == metrics["implementation_tasks"]
    assert sum(entry["unnumbered"] for entry in per_workstream.values()) == metrics[
        "unnumbered_implementation_tasks"
    ]


def test_rebuilding_reproduces_the_committed_artifacts(built: dict) -> None:
    again = build_coverage.build()
    assert again["metrics"] == built["metrics"]
    assert build_coverage.render_csv(again) == TRACE.read_text(encoding="utf-8")
    assert build_coverage.render_report(again) == REPORT.read_text(encoding="utf-8")


@pytest.fixture()
def mapping_patch(tmp_path: pathlib.Path, monkeypatch: pytest.MonkeyPatch):
    """Rewrite the mapping, point the builder at it, and hand back the mapping."""
    original = json.loads(build_coverage.MAPPING.read_text(encoding="utf-8"))

    def patch(change) -> None:
        mapping = json.loads(json.dumps(original))
        change(mapping)
        path = tmp_path / "mapping.json"
        path.write_text(json.dumps(mapping, ensure_ascii=False), encoding="utf-8")
        monkeypatch.setattr(build_coverage, "MAPPING", path)

    return patch


def test_the_builder_refuses_a_classification_with_no_justification(mapping_patch) -> None:
    def strip(mapping: dict) -> None:
        mapping["coverage"]["1.1#1"]["why"] = ""

    mapping_patch(strip)
    with pytest.raises(build_coverage.CoverageError, match="no semantic justification"):
        build_coverage.build()


def test_the_builder_refuses_a_partial_with_no_missing_scope(mapping_patch) -> None:
    def make_partial(mapping: dict) -> None:
        entry = mapping["coverage"]["1.1#1"]
        entry["c"] = "Partially Covered"
        entry.pop("missing", None)

    mapping_patch(make_partial)
    with pytest.raises(build_coverage.CoverageError, match="no missing scope"):
        build_coverage.build()


def test_the_builder_refuses_a_not_covered_row_that_still_names_a_task(mapping_patch) -> None:
    def contradict(mapping: dict) -> None:
        mapping["coverage"]["1.1#1"]["c"] = "Not Covered"

    mapping_patch(contradict)
    with pytest.raises(build_coverage.CoverageError, match="Not Covered but still names a target"):
        build_coverage.build()


# --- regressions the review named explicitly ---------------------------------------


def test_the_workstream_21_growth_requirements_each_name_their_own_task(
    rows: list[dict[str, str]],
) -> None:
    """21.12#7-#10 once all pointed at 21.21.3, which covers onboarding only."""
    expected = {
        "21.12#7": "21.22.1",
        "21.12#8": "21.22.2",
        "21.12#9": "21.22.3",
        "21.12#10": "21.21.3",
    }
    by_ref = {row["ref"]: row for row in rows}
    for ref, target in expected.items():
        assert by_ref[ref]["checklist_item"].strip() == target, ref
        assert by_ref[ref]["coverage"] == "Covered", ref
    assert len({by_ref[ref]["checklist_item"] for ref in expected}) == 4


def test_the_five_erpnext_isolation_requirements_are_mapped_separately(
    rows: list[dict[str, str]],
) -> None:
    refs = ["5.8#1", "5.8#2", "5.8#4", "5.10#10", "6.6#5"]
    by_ref = {row["ref"]: row for row in rows}
    targets = {ref: by_ref[ref]["checklist_item"].strip() for ref in refs}
    assert all(targets.values()), targets
    assert len(set(targets.values())) == len(refs), f"two requirements share a target: {targets}"
    assert all(by_ref[ref]["coverage"] == "Covered" for ref in refs)


def test_daily_operational_performance_is_not_carried_by_infrastructure_health(
    rows: list[dict[str, str]],
) -> None:
    """21.12#2 asks what the day's work did, which Site health does not answer.

    It was once mapped to 19.8.1 (reachability, latency, version, last error) and
    19.9.1 (external integrations): both say whether the machinery is answering,
    neither says what was completed, how long it took, what is overdue against
    its SLA, what failed or what was reworked.
    """
    row = next(row for row in rows if row["ref"] == "21.12#2")
    targets = [cell.strip() for cell in row["checklist_item"].split(",")]
    assert row["coverage"] == "Covered"
    assert "19.12.4" in targets, "the daily operational performance aggregation must be named"
    assert not {"19.8.1", "19.9.1"} & set(targets), (
        "Site health and integration monitoring cannot stand in for operational performance"
    )
    assert "19.12.4" in row["justification"]
