"""The checklist's progress summary must be derived from its own structure.

Section 14 counts tasks per workstream and per phase. Those figures were typed
by hand and then read by a dashboard, so two readers of the same document got
different numbers: the one who counted the tasks, and the one who read the
summary.

The first version of this script made that worse. It carried the workstream and
phase forward past the end of the last workstream, so the seven methodology
checkboxes under "What was verified while writing this document" were counted
as Phase 3 implementation tasks, and it reported 1,705 where the document held
1,698. A plausible total is worse than no total, so this version refuses to
report anything unless the structure it counts is the structure it expects:

* exactly the 21 workstreams, each numbered once, each under its own phase,
* every task inside a workstream subsection whose number matches the task,
* every task number unique across the document.

A checkbox outside the 21 workstreams (methodology, appendices, progress notes)
is not an implementation task and is not counted. A checkbox that looks like an
implementation task but sits outside a workstream is a structural error.

    python scripts/check_checklist.py            # verify, exit 1 on a mismatch
    python scripts/check_checklist.py --write     # rewrite the summary figures
"""
from __future__ import annotations

import argparse
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent.parent
DOC = ROOT / "docs" / "master-implementation-checklist.md"

PHASE_OF = {
    **{number: 1 for number in range(1, 8)},
    **{number: 2 for number in range(8, 18)},
    **{number: 3 for number in range(18, 22)},
}
PHASE_NAMES = {
    1: "Phase 1: Foundation & Integration",
    2: "Phase 2: Full Finance Operations",
    3: "Phase 3: Risk, Operations and Production Scale",
}

PHASE_HEADING = re.compile(r"^## (Phase (\d): .+)$")
WORKSTREAM_HEADING = re.compile(r"^## (\d{1,2})\. (.+)$")
SECTION_HEADING = re.compile(r"^#### (\d{1,2})\.(\d{1,2}) ")
ANY_HEADING = re.compile(r"^(#{1,6}) ")
CHECKBOX = re.compile(r"^- \[[ xX]\] ")
NUMBERED_TASK = re.compile(r"^- \[[ xX]\] (\d{1,2})\.(\d{1,2})\.(\d{1,3}) ")


class StructureError(Exception):
    """The document is not shaped like the checklist this script can count."""


def count_tasks(text: str) -> dict:
    """Return the task structure, or raise StructureError."""
    workstreams: dict[int, dict] = {}
    tasks: list[dict] = []
    stray: list[str] = []
    phase = None
    workstream = None
    section = None
    workstream_phase: dict[int, int] = {}
    seen_numbers: dict[str, int] = {}

    for number, raw in enumerate(text.splitlines(), start=1):
        line = raw.strip()
        if ANY_HEADING.match(line):
            phase_match = PHASE_HEADING.match(line)
            if phase_match:
                phase = int(phase_match.group(2))
                workstream = section = None
                continue
            workstream_match = WORKSTREAM_HEADING.match(line)
            if workstream_match:
                number_of = int(workstream_match.group(1))
                if number_of in workstreams:
                    raise StructureError(f"workstream {number_of} appears more than once")
                if phase is None:
                    raise StructureError(f"workstream {number_of} is not under a phase heading")
                workstreams[number_of] = {"title": workstream_match.group(2), "tasks": []}
                workstream_phase[number_of] = phase
                workstream, section = number_of, None
                continue
            section_match = SECTION_HEADING.match(line)
            if section_match:
                if workstream is None:
                    raise StructureError(f"line {number}: subsection {line} is outside a workstream")
                if int(section_match.group(1)) != workstream:
                    raise StructureError(
                        f"line {number}: subsection {line} sits inside workstream {workstream}"
                    )
                section = (int(section_match.group(1)), int(section_match.group(2)))
                continue
            # Any other heading ends the workstream and phase context.
            if line.startswith("## ") or line.startswith("# "):
                workstream = section = None
                phase = None
            continue

        if not CHECKBOX.match(line):
            continue

        numbered = NUMBERED_TASK.match(line)
        if workstream is None:
            if numbered:
                stray.append(f"line {number}: numbered task outside the workstreams: {line[:80]}")
            continue
        if section is None:
            raise StructureError(f"line {number}: task is not inside a subsection of workstream {workstream}")
        if not numbered:
            tasks.append({"line": number, "workstream": workstream, "numbered": False, "number": None})
            continue
        found = (int(numbered.group(1)), int(numbered.group(2)), int(numbered.group(3)))
        if found[0] != workstream or found != section + (found[2],):
            raise StructureError(
                f"line {number}: task {found} does not belong to subsection {section[0]}.{section[1]} "
                f"of workstream {workstream}"
            )
        label = ".".join(str(part) for part in found)
        if label in seen_numbers:
            raise StructureError(f"line {number}: task {label} already appears on line {seen_numbers[label]}")
        seen_numbers[label] = number
        tasks.append({"line": number, "workstream": workstream, "numbered": True, "number": label})

    if sorted(workstreams) != list(range(1, 22)):
        raise StructureError(
            f"expected workstreams 1 to 21 exactly once; found {sorted(workstreams)}"
        )
    for number, phase_of in workstream_phase.items():
        if phase_of != PHASE_OF[number]:
            raise StructureError(
                f"workstream {number} sits under phase {phase_of}; it belongs to phase {PHASE_OF[number]}"
            )
    if stray:
        raise StructureError("; ".join(stray))

    per_workstream = {}
    for number in sorted(workstreams):
        rows = [task for task in tasks if task["workstream"] == number]
        if not rows:
            raise StructureError(f"workstream {number} has no tasks")
        per_workstream[number] = {
            "title": workstreams[number]["title"],
            "total": len(rows),
            "numbered": sum(1 for row in rows if row["numbered"]),
            "unnumbered": sum(1 for row in rows if not row["numbered"]),
        }
    per_phase = {
        phase: sum(
            row["total"] for number, row in per_workstream.items() if PHASE_OF[number] == phase
        )
        for phase in (1, 2, 3)
    }
    return {
        "per_workstream": per_workstream,
        "per_phase": per_phase,
        "total": len(tasks),
        "numbered": sum(1 for task in tasks if task["numbered"]),
        "unnumbered": sum(1 for task in tasks if not task["numbered"]),
        "task_numbers": sorted(seen_numbers),
    }


def summary_figures(text: str) -> dict[str, int]:
    """Read the figures section 14 states, keyed by row label."""
    figures: dict[str, int] = {}
    for line in text.splitlines():
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if len(cells) == 2 and re.fullmatch(r"\d[\d,]*", cells[1]):
            figures[cells[0]] = int(cells[1].replace(",", ""))
            continue
        if len(cells) < 3:
            continue
        label = cells[0] if not cells[0].isdigit() else f"workstream {cells[0]}"
        value = cells[2]
        if re.fullmatch(r"\d[\d,]*", value):
            figures[label] = int(value.replace(",", ""))
    return figures


def check(text: str) -> list[str]:
    structure = count_tasks(text)
    figures = summary_figures(text)
    problems: list[str] = []
    expected = {
        "Tasks written": structure["total"],
        "Numbered implementation tasks": structure["numbered"],
        "Unnumbered acceptance and testing checkboxes": structure["unnumbered"],
    }
    for label, value in expected.items():
        if label in figures and figures[label] != value:
            problems.append(f"the summary says {figures[label]} for '{label}'; the body holds {value}")
    if "Tasks written" not in figures:
        problems.append("the summary has no 'Tasks written' row")
    for phase, name in PHASE_NAMES.items():
        if name in figures and figures[name] != structure["per_phase"][phase]:
            problems.append(f"{name}: the summary says {figures[name]}; the body holds {structure['per_phase'][phase]}")
    for number, row in structure["per_workstream"].items():
        label = f"workstream {number}"
        if label in figures and figures[label] != row["total"]:
            problems.append(f"workstream {number}: the summary says {figures[label]}; the body holds {row['total']}")
    return problems


def rewrite(text: str) -> str:
    structure = count_tasks(text)
    out: list[str] = []
    for line in text.splitlines():
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if line.startswith("|"):
            if len(cells) == 2 and cells[0] == "Tasks written":
                cells[1] = str(structure["total"])
                line = "| " + " | ".join(cells) + " |"
            elif len(cells) == 2 and cells[0] == "Numbered implementation tasks":
                cells[1] = str(structure["numbered"])
                line = "| " + " | ".join(cells) + " |"
            elif len(cells) == 2 and cells[0] == "Unnumbered acceptance and testing checkboxes":
                cells[1] = str(structure["unnumbered"])
                line = "| " + " | ".join(cells) + " |"
            elif len(cells) >= 4 and cells[0] in PHASE_NAMES.values():
                cells[2] = str(structure["per_phase"][next(k for k, v in PHASE_NAMES.items() if v == cells[0])])
                line = "| " + " | ".join(cells) + " |"
            elif len(cells) >= 6 and cells[0].isdigit() and int(cells[0]) in structure["per_workstream"]:
                cells[2] = str(structure["per_workstream"][int(cells[0])]["total"])
                line = "| " + " | ".join(cells) + " |"
        out.append(line)
    return "\n".join(out)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="rewrite the summary figures")
    args = parser.parse_args()
    text = DOC.read_text(encoding="utf-8")
    if args.write:
        DOC.write_text(rewrite(text), encoding="utf-8")
        structure = count_tasks(DOC.read_text(encoding="utf-8"))
        print(
            f"rewrote {DOC.relative_to(ROOT)}: {structure['total']} tasks "
            f"({structure['numbered']} numbered, {structure['unnumbered']} unnumbered) "
            f"across {len(structure['per_workstream'])} workstreams"
        )
        return 0
    try:
        problems = check(text)
        structure = count_tasks(text)
    except StructureError as error:
        print(f"check_checklist: {error}", file=sys.stderr)
        return 1
    for problem in problems:
        print(f"check_checklist: {problem}", file=sys.stderr)
    if problems:
        print("check_checklist: run `python scripts/check_checklist.py --write`", file=sys.stderr)
        return 1
    for phase, name in PHASE_NAMES.items():
        print(f"  {name}: {structure['per_phase'][phase]}")
    print(
        f"check_checklist: {structure['total']} tasks ({structure['numbered']} numbered, "
        f"{structure['unnumbered']} unnumbered) across {len(structure['per_workstream'])} workstreams"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
