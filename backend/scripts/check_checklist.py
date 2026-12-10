"""The checklist's own progress summary must match the checklist's own body.

Section 14 counts tasks per workstream and per phase. Those figures are typed
by hand, and they drifted: after seven tasks were added to workstream 21 the
summary still said 90, and the published board repeated 1,698 while the file
held 1,705. A reader who counts the tasks gets a different number from the
reader who reads the summary, and the second reader is the one who is wrong.

This script derives every figure from the body and compares it with the
summary, the way ``build_status.py`` treats the board's numbers.

    python scripts/check_checklist.py            # verify, exit 1 on a mismatch
    python scripts/check_checklist.py --write     # rewrite the figures
"""
from __future__ import annotations

import argparse
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent.parent
DOC = ROOT / "docs" / "master-implementation-checklist.md"

ITEM = re.compile(r"^- \[[ xX]\] ")
PHASE_HEADING = re.compile(r"^## (Phase \d+: .+)$")
WORKSTREAM_HEADING = re.compile(r"^## (\d+)\. (.+)$")


def read_counts(text: str) -> tuple[dict[int, int], dict[str, int], int]:
    """Count checked-task lines per workstream and per phase."""
    per_workstream: dict[int, int] = {}
    per_phase: dict[str, int] = {}
    workstream = None
    phase = None
    total = 0
    for line in text.splitlines():
        stripped = line.strip()
        phase_match = PHASE_HEADING.match(stripped)
        if phase_match:
            phase = phase_match.group(1)
            continue
        workstream_match = WORKSTREAM_HEADING.match(stripped)
        if workstream_match:
            workstream = int(workstream_match.group(1))
            per_workstream.setdefault(workstream, 0)
            continue
        if ITEM.match(stripped):
            total += 1
            if workstream is not None:
                per_workstream[workstream] = per_workstream.get(workstream, 0) + 1
            if phase is not None:
                per_phase[phase] = per_phase.get(phase, 0) + 1
    return per_workstream, per_phase, total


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
        value = cells[2] if cells[0].isdigit() else cells[2]
        if re.fullmatch(r"\d[\d,]*", value):
            figures[label] = int(value.replace(",", ""))
    return figures


def check(text: str) -> list[str]:
    per_workstream, per_phase, total = read_counts(text)
    figures = summary_figures(text)
    problems: list[str] = []
    if figures.get("Tasks written") != total:
        problems.append(
            f"the summary says {figures.get('Tasks written')} tasks written; the body holds {total}"
        )
    for phase, count in per_phase.items():
        stated = figures.get(phase)
        if stated is not None and stated != count:
            problems.append(f"{phase}: the summary says {stated}; the body holds {count}")
    for workstream, count in per_workstream.items():
        stated = figures.get(f"workstream {workstream}")
        if stated is not None and stated != count:
            problems.append(
                f"workstream {workstream}: the summary says {stated}; the body holds {count}"
            )
    return problems


def rewrite(text: str) -> str:
    per_workstream, per_phase, total = read_counts(text)
    out: list[str] = []
    for line in text.splitlines():
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if line.startswith("|"):
            replaced = None
            if len(cells) == 2 and cells[0] == "Tasks written":
                cells[1] = str(total)
                replaced = cells
            elif len(cells) >= 4 and cells[0] in per_phase:
                cells[2] = str(per_phase[cells[0]])
                replaced = cells
            elif len(cells) >= 6 and cells[0].isdigit() and int(cells[0]) in per_workstream:
                cells[2] = str(per_workstream[int(cells[0])])
                replaced = cells
            if replaced is not None:
                line = "| " + " | ".join(replaced) + " |"
        out.append(line)
    return "\n".join(out)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="rewrite the summary figures")
    args = parser.parse_args()
    text = DOC.read_text(encoding="utf-8")
    if args.write:
        DOC.write_text(rewrite(text), encoding="utf-8")
        per_workstream, per_phase, total = read_counts(DOC.read_text(encoding="utf-8"))
        print(f"rewrote {DOC.relative_to(ROOT)}: {total} tasks, {len(per_workstream)} workstreams")
        return 0
    problems = check(text)
    for problem in problems:
        print(f"check_checklist: {problem}", file=sys.stderr)
    if problems:
        print("check_checklist: run `python scripts/check_checklist.py --write`", file=sys.stderr)
        return 1
    per_workstream, per_phase, total = read_counts(text)
    print(f"check_checklist: {total} tasks across {len(per_workstream)} workstreams and {len(per_phase)} phases")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
