"""README REQ-018.43: every fc.exe call in run_setup.bat runs with <nul, so it cannot take the program's stdin.

fc.exe reads its standard input to the end when that input is redirected (a probe on windows-latest:
`( fc a.txt b.txt >nul 2>&1 & python -c "print(input())" ) < answers.txt` left the reader at end-of-file,
while the same group with pipreqs, uv, powershell or copy in fc's place left the first answer in place). The
dependency scan compares requirements.txt with requirements.auto.txt with fc, so a program that reads its
answers with input() got none (the real-world guessing game, #566). The behavior is proven by
`self.interactive.stdin.depscan`; this is the static guard that keeps the NUL redirect on every fc line,
the same rule as tests/test_elevation_stdin.py for fsutil. It scans run_setup.bat text only.
"""
from __future__ import annotations

import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent

FC_CALL = re.compile(r'(?:^|[\s(&])fc(?:\.exe)?\s+"', re.IGNORECASE)


def _live_fc_lines(text: str) -> list[str]:
    lines = []
    for ln in text.splitlines():
        s = ln.strip()
        if not s or s.lower().startswith(("rem ", "::")):
            continue
        if FC_CALL.search(s):
            lines.append(s)
    return lines


def _missing_nul(lines: list[str]) -> list[str]:
    return [ln for ln in lines if "<nul" not in ln.replace(" ", "").lower()]


def _batch_text() -> str:
    return (REPO_ROOT / "run_setup.bat").read_text(encoding="utf-8", errors="replace")


def test_the_bootstrapper_has_fc_calls_to_guard():
    # The dependency-scan diff and the runtime.txt write-back check; if both go away, retire this file.
    assert len(_live_fc_lines(_batch_text())) >= 2, _live_fc_lines(_batch_text())


def test_every_fc_call_gets_nul_for_stdin():
    assert _missing_nul(_live_fc_lines(_batch_text())) == []


def test_the_guard_can_fail():
    sample = '\n'.join([
        'rem fc "a" "b" in a comment is not a call',
        '  fc "requirements.txt" "requirements.auto.txt" > "~pipreqs.diff.txt" 2>&1',
        'fc "runtime.txt" "~runtime_writeback.txt" <nul >nul 2>&1',
    ])
    live = _live_fc_lines(sample)
    assert len(live) == 2
    assert _missing_nul(live) == ['fc "requirements.txt" "requirements.auto.txt" > "~pipreqs.diff.txt" 2>&1']
