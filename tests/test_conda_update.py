"""The periodic conda base update (:conda_base_update) and the text its messages may hold.

:log echoes its argument without quotes, so cmd.exe reads a < > | or & inside a message as an operator. Both "Conda base
update" messages held one: the skip line failed with "The system cannot find the file specified." and the running line
went into a new file named 30 in the user's folder. The behavior is shown on Windows by
tests/selfapps_conda_update.ps1 (self.conda.base.update*); the pins here run everywhere.
"""

import re
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
BATCH = (REPO / "run_setup.bat").read_text(encoding="ascii", errors="replace").replace("\r\n", "\n")
SCRIPT = (REPO / "tests" / "selfapps_conda_update.ps1").read_text(encoding="ascii").replace("\r\n", "\n")
WORKFLOW = (REPO / ".github" / "workflows" / "batch-check.yml").read_text(encoding="utf-8").replace("\r\n", "\n")

# Subroutines that print their first argument through an unquoted echo.
ECHOING = ("log", "die", "handle_conda_failure", "warn_build_incomplete")
CALL = re.compile(r'call\s+:(' + "|".join(ECHOING) + r')\s+"([^"]*)"', re.IGNORECASE)
ROW_IDS = (
    "self.conda.base.update",
    "self.conda.base.update.skip",
    "self.conda.base.update.failed",
    "self.conda.base.update.crashed",
)


def operator_messages(text: str) -> list[str]:
    """Each message handed to an echoing subroutine that cmd.exe would not print as written."""
    found = []
    for number, line in enumerate(text.split("\n"), 1):
        stripped = line.strip()
        if stripped.lower().startswith("rem"):
            continue
        for call in CALL.finditer(stripped):
            if re.search(r"[<>|&]", call.group(2)):
                found.append(f"run_setup.bat:{number}: {call.group(2)}")
    return found


def test_no_message_holds_a_shell_operator() -> None:
    assert operator_messages(BATCH) == []


@pytest.mark.parametrize("operator", ["<", ">", "|", "&"])
def test_the_operator_rule_can_fail(operator: str) -> None:
    bad = f'  call :log "[INFO] skipped (last update {operator} 30 days ago)."\n'
    assert len(operator_messages(bad)) == 1
    assert operator_messages("rem " + bad.strip() + "\n") == []


def test_the_blocks_the_script_cuts_exist_once() -> None:
    lines = [line.strip() for line in BATCH.split("\n")]
    for start, end in ((":log", ":write_runtime_txt"), (":conda_base_update", ":merge_git_config")):
        assert lines.count(start) == 1 and lines.count(end) == 1, (start, end)
        assert lines.index(start) < lines.index(end), (start, end)
        assert f"-StartLabel '{start}' -EndLabel '{end}'" in SCRIPT


def test_the_script_writes_the_four_rows() -> None:
    for row in ROW_IDS:
        assert f"id = '{row}'; req = 'REQ-003';" in SCRIPT, row
    assert "if ($script:AnyRowFailed) { exit 1 }\nexit 0\n" in SCRIPT


def test_the_step_runs_and_gates_on_contract_uv() -> None:
    steps = re.split(r"\n      - ", WORKFLOW)
    mine = [s for s in steps if "tests\\selfapps_conda_update.ps1" in s]
    assert len(mine) == 1
    assert "matrix.mode == 'contract-uv' && !cancelled()" in mine[0]
    assert "continue-on-error" not in mine[0]
