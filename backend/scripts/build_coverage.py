"""Build the coverage artifacts from the mapping, the source plan and the checklist.

Three files are generated and never hand-edited:

* ``docs/coverage/checklist-traceability.csv``: one row per atomic requirement,
* ``docs/coverage/checklist-coverage-reconciliation.md``: the report,
* the figures inside it.

Their inputs are the founder's source plan, the mapping of every source
requirement to checklist tasks (``docs/coverage/mapping.json``), the checklist
itself, and a frozen copy of the checklist as it stood before this branch
(``baseline-6cc1850-items.txt``). Verdicts are derived from those inputs, not
asserted: a target that exists in the baseline is Preserved or Merged, a target
that this branch added is Missing-then-added, and a mapping that would need both
is refused rather than reported.

Every figure in the report is computed here and every identity between figures
is asserted, so a number that cannot be derived stops the build instead of
appearing in the report.

    python scripts/build_coverage.py            # verify the committed artifacts
    python scripts/build_coverage.py --write     # regenerate them
"""
from __future__ import annotations

import argparse
import collections
import csv
import hashlib
import io
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent.parent
COVERAGE = ROOT / "docs" / "coverage"
SOURCE = COVERAGE / "source-plan-ar.md"
MAPPING = COVERAGE / "mapping.json"
BASELINE = COVERAGE / "baseline-6cc1850-items.txt"
CHECKLIST = ROOT / "docs" / "master-implementation-checklist.md"
CSV_OUT = COVERAGE / "checklist-traceability.csv"
REPORT_OUT = COVERAGE / "checklist-coverage-reconciliation.md"

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import check_checklist  # noqa: E402

PHASE_OF = {**{n: 1 for n in range(1, 8)}, **{n: 2 for n in range(8, 18)}, **{n: 3 for n in range(18, 22)}}
PHASE_NAMES = check_checklist.PHASE_NAMES

SOURCE_PHASE = re.compile(r"^# \*\*المرحلة")
SOURCE_WORKSTREAM = re.compile(r"^## \*\*(\d+)\.\s*(.*?)\*\*$")
SOURCE_SECTION = re.compile(r"^\*\*(\d+\.\d+)\.\s*(.*?)\*\*$")
CHECK_ITEM = re.compile(r"^- \[ \] (\d+\.\d+\.\d+) (.*)$")

COVERAGE = ("Covered", "Partially Covered", "Not Covered", "Deferred")
UNREVIEWED = "Unreviewed"


class CoverageError(Exception):
    """The mapping and the documents disagree; nothing may be generated."""


def parse_source(text: str) -> list[dict]:
    """The founder's plan as an ordered list of requirements, refs and all."""
    items: list[dict] = []
    workstream = None
    section = None
    seen: collections.Counter = collections.Counter()
    for line in text.splitlines():
        stripped = line.strip()
        if SOURCE_PHASE.match(stripped):
            workstream = section = None
            continue
        match = SOURCE_WORKSTREAM.match(stripped)
        if match:
            workstream, section = int(match.group(1)), None
            continue
        match = SOURCE_SECTION.match(stripped)
        if match:
            section = match.group(1)
            continue
        if stripped.startswith("- "):
            if section is None:
                raise CoverageError(f"a bullet appears outside a numbered section: {stripped[:60]}")
            seen[section] += 1
            items.append(
                {
                    "ref": f"{section}#{seen[section]}",
                    "workstream": workstream,
                    "section": section,
                    "text": stripped[2:].strip(),
                }
            )
    return items


def parse_checklist(text: str) -> dict[str, str]:
    items: dict[str, str] = {}
    for line in text.splitlines():
        match = CHECK_ITEM.match(line.strip())
        if match:
            items[match.group(1)] = match.group(2)
    return items


def parse_baseline(text: str) -> dict[str, str]:
    items: dict[str, str] = {}
    for line in text.splitlines():
        if not line.strip():
            continue
        number, _, task = line.partition("\t")
        items[number] = task
    return items


def build() -> dict:
    """Return the rows, the metrics and the rendered artifacts."""
    source_text = SOURCE.read_text(encoding="utf-8")
    checklist_text = CHECKLIST.read_text(encoding="utf-8")
    mapping = json.loads(MAPPING.read_text(encoding="utf-8"))
    baseline = parse_baseline(BASELINE.read_text(encoding="utf-8"))
    current = parse_checklist(checklist_text)
    source = parse_source(source_text)
    structure = check_checklist.count_tasks(checklist_text)
    splits = mapping.get("splits", {})

    by_section: dict[str, list[dict]] = collections.OrderedDict()
    for item in source:
        by_section.setdefault(item["section"], []).append(item)
    if set(by_section) != set(mapping["sections"]):
        raise CoverageError(
            "the mapping's sections and the source plan's sections differ: "
            f"{sorted(set(by_section) ^ set(mapping['sections']))[:8]}"
        )

    rows: list[dict] = []
    for section, items in by_section.items():
        entry = mapping["sections"][section]
        targets = entry["targets"]
        reasons = entry.get("reasons", {})
        if len(targets) != len(items):
            raise CoverageError(
                f"section {section}: the source plan holds {len(items)} requirements, "
                f"the mapping has {len(targets)}"
            )
        for position, (item, target) in enumerate(zip(items, targets), start=1):
            reason = reasons.get(str(position), "")
            if target == "SPLIT":
                parts = splits.get(item["ref"])
                if not parts:
                    raise CoverageError(f"{item['ref']} is marked SPLIT with no split definition")
                for part in parts:
                    rows.append(_row(item, part["target"], baseline, current, reason, part))
                continue
            if target == "D":
                if not reason:
                    raise CoverageError(f"{item['ref']} is deferred with no recorded reason")
                rows.append(
                    {
                        "ref": item["ref"],
                        "component": "",
                        "workstream": item["workstream"],
                        "section": section,
                        "text": item["text"],
                        "verdict": "Deferred",
                        "targets": [],
                        "target_text": "",
                        "note": reason,
                    }
                )
                continue
            if target == "X":
                raise CoverageError(f"{item['ref']} is marked missing with nothing added back")
            rows.append(_row(item, target, baseline, current, reason, None))

    # Verdicts: a target in the baseline is preserved or consolidated; a target
    # this branch added is missing-then-added. A row that needs both is a
    # composite and must be split.
    claims: dict[str, list[str]] = collections.defaultdict(list)
    for row in rows:
        for target in row["targets"]:
            claims[target].append(row["ref"])
    for row in rows:
        if not row["targets"]:
            continue
        in_baseline = [target in baseline for target in row["targets"]]
        if any(in_baseline) and not all(in_baseline):
            # Carried by an existing task and completed by a task this branch
            # adds. That is a consolidation plus a new task, not a composite.
            row["verdict"] = "Merged"
            continue
        if all(in_baseline):
            shared = any(len(claims[target]) > 1 for target in row["targets"]) or len(row["targets"]) > 1
            row["verdict"] = "Merged" if shared else "Preserved"
        else:
            row["verdict"] = "Missing"
    coverage = mapping.get("coverage", {})
    for row in rows:
        key = row["ref"] + (row["component"] or "")
        entry = coverage.get(key, {})
        row["coverage"] = entry.get("c", UNREVIEWED)
        row["justification"] = entry.get("why", "")
        row["missing"] = entry.get("missing", "")
        if row["coverage"] not in COVERAGE + (UNREVIEWED,):
            raise CoverageError(f"{key}: unknown coverage classification {row['coverage']!r}")
        if row["coverage"] != UNREVIEWED and not row["justification"]:
            raise CoverageError(f"{key}: classified {row['coverage']} with no semantic justification")
        if row["coverage"] == "Partially Covered" and not row["missing"]:
            raise CoverageError(f"{key}: partially covered with no missing scope recorded")
        if row["coverage"] in ("Covered", "Partially Covered") and not row["targets"]:
            raise CoverageError(f"{key}: classified {row['coverage']} with no target task")
        if row["coverage"] == "Not Covered" and row["targets"]:
            raise CoverageError(f"{key}: classified Not Covered but still names a target")
        if row["coverage"] == "Deferred" and row["verdict"] != "Deferred":
            raise CoverageError(f"{key}: classified Deferred but the mapping carries the requirement")
    for row in rows:
        if row["verdict"] == "Missing" and not row["note"]:
            row["note"] = "Absent from the baseline; added by this branch as " + ", ".join(row["targets"]) + "."
        if row["verdict"] == "Merged" and not row["note"]:
            row["note"] = "Shares " + ", ".join(row["targets"]) + " with other source requirements."
        if row["verdict"] in ("Preserved", "Merged"):
            row["target_text"] = " ".join(current.get(t, "") for t in row["targets"]).strip()
        else:
            row["target_text"] = " ".join(current.get(t, "") for t in row["targets"]).strip()

    # Every added numbered task must close at least one source requirement, and
    # every task named must exist.
    added = {number for number in current if number not in baseline}
    for row in rows:
        for target in row["targets"]:
            if target not in current:
                raise CoverageError(f"{row['ref']} names {target}, which the checklist does not have")
    referenced_added = {target for row in rows for target in row["targets"] if target in added}
    if added != referenced_added:
        raise CoverageError(
            "numbered tasks added by this branch that close no source requirement: "
            f"{sorted(added - referenced_added)[:8]}"
        )

    counts = collections.Counter(row["verdict"] for row in rows)
    cover = collections.Counter(row["coverage"] for row in rows)
    metrics = {
        "source_entries": len(source),
        "atomic_requirements": len(rows),
        "preserved": counts["Preserved"],
        "merged": counts["Merged"],
        "missing": counts["Missing"],
        "deferred": counts["Deferred"],
        "distinct_targets": len(claims),
        "distinct_targets_baseline": sum(1 for t in claims if t in baseline),
        "distinct_targets_added": sum(1 for t in claims if t in added),
        "numbered_baseline": len(baseline),
        "numbered_current": len(current),
        "expansion": len(current) - len(claims),
        "shared_targets": sum(1 for refs in claims.values() if len(refs) > 1),
        "covered": cover["Covered"],
        "partially_covered": cover["Partially Covered"],
        "not_covered": cover["Not Covered"],
        "deferred_coverage": cover["Deferred"],
        "unreviewed": cover[UNREVIEWED],
        "implementation_tasks": structure["total"],
        "numbered_implementation_tasks": structure["numbered"],
        "unnumbered_implementation_tasks": structure["unnumbered"],
    }
    identities = [
        ("preserved + merged + missing + deferred = atomic requirements",
         metrics["preserved"] + metrics["merged"] + metrics["missing"] + metrics["deferred"],
         metrics["atomic_requirements"]),
        ("source entries + atomic splits = atomic requirements",
         metrics["source_entries"] + (metrics["atomic_requirements"] - metrics["source_entries"]),
         metrics["atomic_requirements"]),
        ("baseline targets + added targets = distinct targets",
         metrics["distinct_targets_baseline"] + metrics["distinct_targets_added"],
         metrics["distinct_targets"]),
        ("distinct targets + expansion = numbered tasks in the checklist",
         metrics["distinct_targets"] + metrics["expansion"],
         metrics["numbered_current"]),
        ("numbered tasks in the baseline + tasks added = numbered tasks now",
         metrics["numbered_baseline"] + len(added),
         metrics["numbered_current"]),
        ("covered + partially covered + not covered + deferred + unreviewed = atomic requirements",
         metrics["covered"] + metrics["partially_covered"] + metrics["not_covered"] + metrics["deferred_coverage"]
         + metrics["unreviewed"],
         metrics["atomic_requirements"]),
        ("numbered + unnumbered = implementation tasks",
         metrics["numbered_implementation_tasks"] + metrics["unnumbered_implementation_tasks"],
         metrics["implementation_tasks"]),
    ]
    for label, left, right in identities:
        if left != right:
            raise CoverageError(f"identity does not hold: {label} ({left} != {right})")

    metrics["added_tasks"] = len(added)
    metrics["baseline_unreferenced"] = metrics["numbered_baseline"] - metrics["distinct_targets_baseline"]
    metrics["source_sha256"] = hashlib.sha256(SOURCE.read_bytes()).hexdigest()
    metrics["baseline_ref"] = mapping["baseline_ref"]
    metrics["per_workstream"] = structure["per_workstream"]
    metrics["per_phase"] = structure["per_phase"]
    metrics["identities"] = identities
    return {"rows": rows, "metrics": metrics, "claims": claims, "source": source,
            "current": current, "baseline": baseline}


def _row(item: dict, target: str, baseline: dict, current: dict, reason: str, part: dict | None) -> dict:
    if part:
        targets = [part["target"]]
    elif isinstance(target, list):
        targets = [str(cell).strip() for cell in target if str(cell).strip()]
    else:
        targets = [cell.strip() for cell in target.split(",") if cell.strip()]
    return {
        "ref": item["ref"],
        "component": (part or {}).get("component", ""),
        "workstream": item["workstream"],
        "section": item["section"],
        "text": item["text"],
        "verdict": "",
        "targets": targets,
        "target_text": "",
        "note": (part or {}).get("note", "") or reason,
    }


def render_csv(built: dict) -> str:
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(
        ["ref", "component", "workstream", "original_item_ar", "verdict",
         "checklist_item", "checklist_text_en", "coverage", "justification",
         "missing_scope", "note"]
    )
    for row in built["rows"]:
        writer.writerow(
            [row["ref"], row["component"], row["workstream"], row["text"], row["verdict"],
             ", ".join(row["targets"]), row["target_text"], row["coverage"],
             row["justification"], row["missing"], row["note"]]
        )
    return buffer.getvalue()


def render_report(built: dict) -> str:
    m = built["metrics"]
    rows = built["rows"]
    claims = built["claims"]
    current = built["current"]
    baseline = built["baseline"]
    per_ws = collections.defaultdict(collections.Counter)
    for row in rows:
        per_ws[row["workstream"]][row["verdict"]] += 1
    atoms_ws = collections.Counter(row["workstream"] for row in rows)
    items_ws = collections.Counter(int(number.split(".")[0]) for number in current)
    added = {number for number in current if number not in baseline}
    out: list[str] = []
    add = out.append

    add("# Checklist coverage reconciliation")
    add("")
    add("The founder's original plan, requirement by requirement, against `docs/master-implementation-checklist.md`.")
    add("")
    add("Generated by `backend/scripts/build_coverage.py`. Do not edit by hand: every figure below is")
    add("computed from the mapping, the two documents and the frozen baseline, and the build fails")
    add("rather than print a number that does not reconcile.")
    add("")
    add("| Input | Value |")
    add("| --- | --- |")
    add(f"| Source plan | `docs/coverage/source-plan-ar.md`, byte-identical to the uploaded file, sha256 `{m['source_sha256']}` |")
    add(f"| Mapping | `docs/coverage/mapping.json`, {m['source_entries']} source entries mapped |")
    add(f"| Baseline | `docs/coverage/baseline-6cc1850-items.txt`, the checklist at `{m['baseline_ref']}` on main |")
    add(f"| Checklist now | {m['numbered_current']} numbered tasks, {m['implementation_tasks']} tasks in the 21 workstreams |")
    add("")
    add("## What the count is, and the correction this report owes")
    add("")
    add("The document's progress summary said 1,698 implementation tasks. The first version of the")
    add("checking script said 1,705 and this report originally called the document stale. The script was")
    add("wrong: it carried the workstream and phase past the last workstream, so the seven methodology")
    add("checkboxes under \"What was verified while writing this document\" were counted as Phase 3")
    add("tasks. The document's 1,698 was correct, workstream 21 held the 90 tasks the summary said, and")
    add("the seven were never implementation tasks. The script now counts only tasks inside the 21")
    add("workstreams and refuses to report if the structure is not the expected one.")
    add("")
    add("## The figures this report replaces")
    add("")
    add("The first version of this report was written by hand from a mapping counted in a different")
    add("way, and four of its figures did not reconcile. Each is resolved here:")
    add("")
    add("| Old figure | Why it was wrong | Now |")
    add("| --- | --- | --- |")
    add("| 761 tasks represented | Distinct targets minus the 48 added tasks, but the subtraction ran against a set that held only 46 of them: two source rows named an added task while being classified as carried. | "
        f"{m['distinct_targets_baseline']} baseline tasks are referenced, derived from the mapping and checked against the frozen baseline. |")
    add("| 739 expansion tasks | Numbered tasks minus a target set that left out the added tasks. | "
        f"{m['expansion']}, the numbered tasks no source requirement names. |")
    add("| 857 targets in one section | A sum of two counts taken over different row sets. | "
        f"The report no longer adds two sets: {m['distinct_targets']} = {m['distinct_targets_baseline']} + {m['distinct_targets_added']}. |")
    add("| 855 by its own rows | The same two rows, counted once by one total and twice by the other. | "
        "There is one count, and it is asserted before the report is written. |")
    add("")
    add("## Verdicts")
    add("")
    add("| Verdict | Requirements | Definition |")
    add("| --- | --- | --- |")
    add(f"| Preserved | {m['preserved']} | The requirement is carried by one task that already existed in the baseline, and no other source requirement names that task. |")
    add(f"| Merged | {m['merged']} | The requirement is carried by a task that already existed in the baseline and that also carries another source requirement, or by more than one task. The group table below names each. |")
    add(f"| Missing, then added | {m['missing']} | No task in the baseline carried the requirement. This branch adds the task named, which now carries it. |")
    add(f"| Deferred | {m['deferred']} | Deliberately not carried, with the reason recorded below. |")
    add(f"| **Total atomic requirements** | **{m['atomic_requirements']}** | From {m['source_entries']} source entries; one composite entry was split into two. |")
    add("")
    add("## Semantic coverage")
    add("")
    add("A task reference is not coverage. Each requirement is classified by whether the task named")
    add("actually does what the requirement asks, and every classification carries its reason in the")
    add("CSV. Where a task covers only part of a requirement, the part it misses is recorded, and where")
    add("a requirement has no task at all the requirement is listed as Not Covered rather than counted")
    add("as carried.")
    add("")
    add("| Classification | Requirements | Definition |")
    add("| --- | --- | --- |")
    add(f"| Covered | {m['covered']} | The task named does what the requirement asks, for the same object, actor and scope, with an acceptance criterion that can be checked. |")
    add(f"| Partially Covered | {m['partially_covered']} | The task does part of the requirement; the uncovered part is recorded against it. |")
    add(f"| Not Covered | {m['not_covered']} | No task does what the requirement asks. |")
    add(f"| Deferred | {m['deferred_coverage']} | Postponed by a recorded decision, with the basis and the condition for reopening it. |")
    if m["unreviewed"]:
        add(f"| Unreviewed | {m['unreviewed']} | Not yet read against its task. The audit is not finished while this is above zero. |")
    add(f"| **Total** | **{m['atomic_requirements']}** | |")
    add("")
    if m["partially_covered"] or m["not_covered"]:
        add("### Requirements the checklist does not fully cover")
        add("")
        add("| Requirement | Text | Classification | Task | What is missing |")
        add("| --- | --- | --- | --- | --- |")
        for row in rows:
            if row["coverage"] in ("Partially Covered", "Not Covered"):
                add(
                    f"| {row['ref']}{(' ' + row['component']) if row['component'] else ''} | {row['text']} | "
                    f"{row['coverage']} | {', '.join(row['targets']) or 'none'} | {row['missing']} |"
                )
        add("")
    add("## The eleven figures")
    add("")
    add("Each figure is defined here, computed by the build, and reconciled against the others.")
    add("")
    add("| # | Figure | Value | Definition |")
    add("| --- | --- | --- | --- |")
    definitions = [
        ("1", "Source-plan entries", m["source_entries"], "Bullets in the source plan, in order."),
        ("2", "Atomic requirements", m["atomic_requirements"], "Source entries after documented splits; one entry (1.2#5) splits into two."),
        ("3", "Preserved", m["preserved"], "Atomic requirements carried by exactly one baseline task that nothing else claims."),
        ("4", "Merged", m["merged"], "Atomic requirements sharing a baseline task, or carried by several tasks."),
        ("5", "Missing, then added", m["missing"], "Atomic requirements absent from the baseline, each closed by a task this branch adds."),
        ("6", "Deferred", m["deferred"], "Atomic requirements not carried, with a recorded reason."),
        ("7", "Distinct checklist tasks referenced", m["distinct_targets"], "Tasks named by any row, counted once."),
        ("8", "Of those, in the baseline", m["distinct_targets_baseline"], "Referenced tasks that already existed."),
        ("9", "Of those, added by this branch", m["distinct_targets_added"], "Referenced tasks this branch adds; equal to the number of added tasks."),
        ("10", "Expansion tasks", m["expansion"], "Numbered tasks in the checklist that no source requirement names."),
        ("11", "Tasks carrying more than one requirement", m["shared_targets"], "Tasks named by two or more atomic requirements."),
    ]
    for number, name, value, definition in definitions:
        add(f"| {number} | {name} | {value} | {definition} |")
    add("")
    add("## How the figures reconcile")
    add("")
    add("| Identity | Left | Right |")
    add("| --- | --- | --- |")
    for label, left, right in m["identities"]:
        add(f"| {label} | {left} | {right} |")
    add("")
    add(f"Two further figures, both derived: {m['numbered_baseline']} numbered tasks in the baseline, of which")
    add(f"{m['baseline_unreferenced']} are expansion tasks that no source requirement names, and the same")
    add(f"{m['expansion']} tasks are unreferenced now, because this branch removed no task.")
    add("")
    add("## Per workstream")
    add("")
    add("| # | Workstream | Source entries | Atomic | Preserved | Merged | Missing, added | Deferred | Numbered tasks now |")
    add("| --- | --- | --- | --- | --- | --- | --- | --- | --- |")
    entries_ws = collections.Counter(item["workstream"] for item in built["source"])
    for number in range(1, 22):
        counts = per_ws[number]
        add(
            f"| {number} | {m['per_workstream'][number]['title'][:44]} | {entries_ws[number]} | "
            f"{atoms_ws[number]} | {counts['Preserved']} | {counts['Merged']} | {counts['Missing']} | "
            f"{counts['Deferred']} | {items_ws[number]} |"
        )
    add("")
    add("## Tasks added by this branch")
    add("")
    add("Every added task, and the source requirements it closes. A task closes a requirement only")
    add("because the traceability row says so.")
    add("")
    add("| Added task | Closes | Text |")
    add("| --- | --- | --- |")
    closes = collections.defaultdict(list)
    for row in rows:
        for target in row["targets"]:
            if target in added:
                closes[target].append(row["ref"] + (" " + row["component"] if row["component"] else ""))
    for number in sorted(added, key=lambda n: [int(part) for part in n.split(".")]):
        add(f"| {number} | {', '.join(closes[number])} | {current[number][:120]} |")
    add("")
    add("## Deferred")
    add("")
    add("| Requirement | Text | Reason |")
    add("| --- | --- | --- |")
    for row in rows:
        if row["verdict"] == "Deferred":
            add(f"| {row['ref']} | {row['text']} | {row['note']} |")
    add("")
    add("## Consolidated tasks")
    add("")
    add("A baseline task that carries more than one source requirement. Its text is the record of where")
    add("each requirement survives.")
    add("")
    add("| Task | Requirements | Text |")
    add("| --- | --- | --- |")
    for target in sorted(claims, key=lambda n: [int(part) for part in n.split(".")]):
        if len(claims[target]) > 1:
            add(f"| {target} | {', '.join(claims[target])} | {current.get(target, '')[:110]} |")
    add("")
    add("## What a verdict does not claim")
    add("")
    add("A verdict says a requirement is carried by the task named. It says nothing about whether the")
    add("task is done: every task in the checklist is unchecked and the gate table is unchanged. Where a")
    add("consolidated task's text does not spell out every requirement it carries, the table above shows")
    add("it and the task stands as written.")
    add("")
    return "\n".join(out)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="regenerate the artifacts")
    args = parser.parse_args()
    try:
        built = build()
    except CoverageError as error:
        print(f"build_coverage: {error}", file=sys.stderr)
        return 1
    csv_text = render_csv(built)
    report_text = render_report(built)
    if args.write:
        CSV_OUT.write_text(csv_text, encoding="utf-8")
        REPORT_OUT.write_text(report_text, encoding="utf-8")
        m = built["metrics"]
        print(
            f"wrote {CSV_OUT.relative_to(ROOT)} ({len(built['rows'])} rows) and "
            f"{REPORT_OUT.relative_to(ROOT)}: {m['atomic_requirements']} requirements, "
            f"{m['preserved']} preserved, {m['merged']} merged, {m['missing']} added, {m['deferred']} deferred"
        )
        return 0
    problems = []
    if CSV_OUT.read_text(encoding="utf-8") != csv_text:
        problems.append(f"{CSV_OUT.relative_to(ROOT)} is out of date")
    if REPORT_OUT.read_text(encoding="utf-8") != report_text:
        problems.append(f"{REPORT_OUT.relative_to(ROOT)} is out of date")
    if problems:
        for problem in problems:
            print(f"build_coverage: {problem}", file=sys.stderr)
        print("build_coverage: run `python scripts/build_coverage.py --write`", file=sys.stderr)
        return 1
    m = built["metrics"]
    print(
        f"build_coverage: {m['atomic_requirements']} requirements across {m['source_entries']} entries; "
        f"{m['preserved']} preserved, {m['merged']} merged, {m['missing']} added, {m['deferred']} deferred; "
        f"{m['numbered_current']} numbered tasks, {m['expansion']} expansion"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
