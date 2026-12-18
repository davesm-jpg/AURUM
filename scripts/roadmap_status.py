"""Report task completion from the roadmap and optionally check the handoff."""

import argparse
import re
import sys
from pathlib import Path

DOCS = Path(__file__).resolve().parents[1] / "docs"
HEADER = (
    "ID",
    "Description",
    "Priority",
    "Dependencies",
    "Status",
    "Acceptance",
    "Relevant files",
    "Verification",
)
STATUSES = ("DONE", "BLOCKED", "IN_PROGRESS", "TODO")
PREFIX = "- Roadmap progress — "


def cells(line: str) -> tuple[str, ...]:
    # Keep an escaped pipe inside the cell. The roadmap uses one line per task.
    body = line.strip().removeprefix("|").removesuffix("|")
    return tuple(part.strip() for part in re.split(r"(?<!\\)\|", body))


def read_tasks(document: str) -> dict[str, str]:
    """Validate the single task table before counting any status."""
    tasks: dict[str, str] = {}
    found = False
    separator = False
    ended = False
    for number, line in enumerate(document.splitlines(), start=1):
        if not line.strip():
            if found:
                ended = True
            continue
        if "|" not in line:
            if found and not ended:
                raise ValueError(f"line {number} interrupts the roadmap table")
            continue
        row = cells(line)
        if (not found or ended) and not line.lstrip().startswith("|") and len(row) < 3:
            continue
        if not found:
            if row != HEADER:
                raise ValueError(f"line {number} has an unexpected roadmap header")
            found = True
            continue
        if ended:
            raise ValueError(f"line {number} falls outside the single roadmap table")
        if not separator:
            if len(row) != len(HEADER) or not all(re.fullmatch(r":?-{3,}:?", c) for c in row):
                raise ValueError(f"line {number} has an invalid table separator")
            separator = True
            continue
        if len(row) != len(HEADER) or not all(row):
            raise ValueError(f"line {number} requires eight nonempty roadmap fields")
        task_id, status = row[0], row[4]
        if not re.fullmatch(r"[A-Z][A-Z0-9_-]*", task_id):
            raise ValueError(f"line {number} has an invalid task ID")
        if task_id in tasks:
            raise ValueError(f"line {number} duplicates task {task_id}")
        if status not in STATUSES:
            raise ValueError(f"line {number} has an unknown task status")
        tasks[task_id] = status
    if not tasks:
        raise ValueError("the roadmap needs a nonempty task table")
    return tasks


def status_line(tasks: dict[str, str]) -> str:
    done = sum(value == "DONE" for value in tasks.values())
    total = len(tasks)

    def group(status: str, label: str) -> str:
        ids = sorted(key for key, value in tasks.items() if value == status)
        suffix = f" ({', '.join(ids)})" if ids else ""
        return f"{len(ids)} {label}{suffix}"

    return (
        f"{PREFIX}**{done / total:.1%} complete ({done}/{total} DONE)**. "
        f"{group('BLOCKED', 'blocked')}, {group('IN_PROGRESS', 'in progress')}, "
        f"{group('TODO', 'to do')}."
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check-handoff",
        action="store_true",
        help="fail if Project Status lacks exactly one matching progress line",
    )
    args = parser.parse_args()
    try:
        tasks = read_tasks((DOCS / "ROADMAP.md").read_text(encoding="utf-8-sig"))
        summary = status_line(tasks)
        print(summary)
        if args.check_handoff:
            handoff = (DOCS / "HANDOFF.md").read_text(encoding="utf-8-sig")
            sections = re.split(r"(?m)^## ", handoff)
            status = [s for s in sections[1:] if s.split("\n", 1)[0].strip() == "Project Status"]
            lines = [s for s in handoff.splitlines() if s.strip().startswith(PREFIX)]
            if len(status) != 1 or lines != [summary] or summary not in status[0].splitlines():
                print("Update the Project Status line in docs/HANDOFF.md.", file=sys.stderr)
                return 1
    except (OSError, ValueError) as error:
        print(f"Cannot verify project records — {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
