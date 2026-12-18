"""Verify progress reporting against small, isolated project records."""

import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).with_name("roadmap_status.py").resolve()
HEADER = (
    "| ID | Description | Priority | Dependencies | Status | Acceptance | Relevant files |"
    " Verification |\n"
    "| --- | --- | --- | --- | --- | --- | --- | --- |\n"
)


def task(identity: str, status: str) -> str:
    return (
        f"| {identity} | Mention DONE and TODO | P1 | None | {status} |"
        r" Read A \| B | notes.md | Previously BLOCKED |"
        "\n"
    )


def run(root: Path, table: str, handoff: str | None = None) -> subprocess.CompletedProcess[str]:
    docs = root / "docs"
    docs.mkdir(exist_ok=True)
    script = root / "scripts" / SCRIPT.name
    script.parent.mkdir(exist_ok=True)
    script.write_bytes(SCRIPT.read_bytes())
    roadmap = docs / "ROADMAP.md"
    roadmap.write_text(table, encoding="utf-8-sig", newline="\r\n")
    original = roadmap.read_bytes()
    command = [sys.executable, str(script)]
    if handoff is not None:
        (docs / "HANDOFF.md").write_text(handoff, encoding="utf-8")
        command.append("--check-handoff")
    result = subprocess.run(command, cwd=docs, capture_output=True, text=True, timeout=5)
    assert roadmap.read_bytes() == original
    if handoff is not None:
        assert (docs / "HANDOFF.md").read_text(encoding="utf-8") == handoff
    return result


def test_counts_only_the_status_column_and_includes_blockers_in_total(tmp_path: Path) -> None:
    table = (
        "# Roadmap\n\n"
        + HEADER
        + task("B02", "BLOCKED")
        + task("B01", "BLOCKED")
        + task("C01", "IN_PROGRESS")
        + task("D01", "TODO")
        + task("A01", "DONE")
        + task("A02", "DONE")
    )
    result = run(tmp_path, table)
    assert result.returncode == 0 and not result.stderr
    assert "33.3% complete (2/6 DONE)" in result.stdout
    assert "2 blocked (B01, B02), 1 in progress (C01), 1 to do (D01)." in result.stdout
    handoff = "## Project Status\n\n" + result.stdout + "\n## Test Status\n"
    assert run(tmp_path, table, handoff).returncode == 0
    # Even if the percentage is identical, the old blocker list is stale.
    changed = run(tmp_path, table.replace("B02", "B03"), handoff)
    assert changed.returncode == 1 and "B03" in changed.stdout
    assert "Update" in changed.stderr


@pytest.mark.parametrize(
    ("table", "message"),
    [
        ("# No rows yet", "nonempty"),
        (HEADER, "nonempty"),
        (HEADER.replace("Status", "Stage"), "header"),
        (HEADER.replace("---", "--", 1), "separator"),
        (HEADER + task("A01", "DONE") * 2, "duplicates"),
        (HEADER + task("A01", "Done"), "unknown task status"),
        (HEADER + task("A01", "TODO").replace("notes.md", ""), "nonempty roadmap fields"),
        (HEADER + task("A01", "TODO").replace("notes.md", "one | two"), "eight"),
        (HEADER + task("A01", "TODO") + "\n" + task("B01", "BLOCKED"), "outside"),
        (HEADER + task("A01", "TODO") + HEADER + task("B02", "DONE"), "unknown task status"),
        (HEADER + task("A01", "DONE") + "broken row\n", "interrupts"),
    ],
)
def test_ambiguous_totals_never_produce_a_percentage(
    tmp_path: Path, table: str, message: str
) -> None:
    result = run(tmp_path, table)
    assert result.returncode == 2 and not result.stdout
    assert message in result.stderr


def test_rejects_missing_duplicate_or_misplaced_handoff_line(tmp_path: Path) -> None:
    table = HEADER + task("A01", "DONE")
    summary = run(tmp_path, table).stdout
    assert "100.0% complete (1/1 DONE)" in summary and "0 blocked" in summary
    for handoff in (
        "## Project Status\n",
        "## Project Status\n" + summary * 2,
        "## Project Status\n## Test Status\n" + summary,
        "## Project Status\n" + summary + "## Project Status\n",
    ):
        assert run(tmp_path, table, handoff).returncode == 1
