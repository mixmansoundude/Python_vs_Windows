"""REQ-008: the repair loop reads "Could not locate a VISA implementation" as a missing NI-VISA driver.

Maintainer field run (2026-12-16): a program whose only pyvisa import sat in a comma list ("import sys, os, pyvisa, csv") was not
seen as needing NI-VISA, so the driver step never ran. The check run then stopped with pyvisa's own error,
"ValueError: Could not locate a VISA implementation. Install either the IVI binary or pyvisa-py.", and the repair loop logged
"[INFO] Repair loop: the error of the check run names no installed package" and did nothing else. The scan fix
(tests/test_detect_visa.py CommaImportList) closes that one gap; this file covers every other way the scan can miss: when the check
run's own output holds pyvisa's error and the NI-VISA step did not run in this invocation, the repair loop runs the step.

The step is the real block (:visa_wanted up to :visa_done), entered by `call` from the repair loop. The block leaves by
`goto visa_done`, so the line right after :visa_done returns to the caller when HP_VISA_REPAIR_CALL is set; the main flow never sets
it, so the main flow goes on as before.

What is pinned here:
  * static: the subroutine :visa_repair_from_error, the call of it from :hidden_import_noread before the "names no installed
    package" line, and the return line right after :visa_done;
  * runtime (Windows only, through cmd): the real subroutine with stubs for :visa_wanted and :log, once for each case: the error
    in ~run.err.txt, in ~run.out.txt, in neither, with NEED_VISA already 1 (the step ran) and with NEED_VISA 2 (the subfolder
    question had its answer).

ASCII only.
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from judge_support import label_section, lines_of, live_bat  # noqa: E402

REPO = Path(__file__).resolve().parent.parent
BATCH = REPO / "run_setup.bat"
VISA_ERROR = "Could not locate a VISA implementation"
SUB = ":visa_repair_from_error"
RETURN_LINE = "if defined HP_VISA_REPAIR_CALL exit /b 0"
NOREAD_LOG = 'call :log "[INFO] Repair loop: the error of the check run names no installed package'


def _batch():
    return BATCH.read_text(encoding="ascii", errors="replace")


def _sub_lines(text):
    """The subroutine from its label up to, not including, the next label that starts a line."""
    lines = lines_of(text)
    start = next((i for i, ln in enumerate(lines) if ln.strip() == SUB), None)
    if start is None:
        return None
    end = next((j for j in range(start + 1, len(lines)) if re.match(r"^:[A-Za-z_]", lines[j])), len(lines))
    return lines[start:end]


class RepairStatic(unittest.TestCase):
    def setUp(self):
        self.text = _batch()
        self.live = [ln.strip() for ln in live_bat(lines_of(self.text))]

    def test_the_subroutine_exists_once(self):
        self.assertEqual(sum(1 for ln in self.live if ln == SUB), 1)

    def test_the_subroutine_reads_both_output_files_for_pyvisas_error(self):
        sub = _sub_lines(self.text)
        self.assertIsNotNone(sub)
        live = "\n".join(live_bat(sub))
        for name in ("~run.out.txt", "~run.err.txt"):
            self.assertRegex(live, r'findstr /i /c:"%s" "%s"' % (re.escape(VISA_ERROR), re.escape(name)))

    def test_the_subroutine_enters_the_real_block_by_call(self):
        live = [ln.strip() for ln in live_bat(_sub_lines(self.text) or [])]
        self.assertIn('set "HP_VISA_REPAIR_CALL=1"', live)
        self.assertIn("call :visa_wanted", live)
        self.assertIn('set "HP_VISA_REPAIR_CALL="', live)
        self.assertLess(live.index('set "HP_VISA_REPAIR_CALL=1"'), live.index("call :visa_wanted"))
        self.assertLess(live.index("call :visa_wanted"), live.index('set "HP_VISA_REPAIR_CALL="'))

    def test_the_line_after_visa_done_returns_to_a_repair_call(self):
        lines = [ln.strip() for ln in lines_of(self.text)]
        at = [i for i, ln in enumerate(lines) if ln == ":visa_done"]
        self.assertEqual(len(at), 1)
        nxt = next(ln for ln in lines[at[0] + 1:] if ln and not re.match(r"(?i)(rem\b|::)", ln))
        self.assertEqual(nxt, RETURN_LINE)
        self.assertEqual(sum(1 for ln in self.live if ln == RETURN_LINE), 1)

    def test_the_noread_path_calls_the_subroutine_before_its_log_line(self):
        section = label_section([ln.strip() for ln in lines_of(self.text)], ":hidden_import_noread")
        live = live_bat(section)
        self.assertIn("call " + SUB, live)
        log_at = next(i for i, ln in enumerate(live) if ln.startswith(NOREAD_LOG))
        self.assertLess(live.index("call " + SUB), log_at)


@unittest.skipUnless(os.name == "nt" and shutil.which("cmd"), "runs the batch subroutine through cmd.exe, Windows only")
class RepairRun(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        sub = _sub_lines(_batch())
        if sub is None:
            raise AssertionError("the label %s is not in run_setup.bat" % SUB)
        cls.sub = sub

    def _run(self, need_visa, out_text="", err_text=""):
        tmp = tempfile.mkdtemp(prefix="visa_repair_")
        try:
            if out_text:
                Path(tmp, "~run.out.txt").write_text(out_text, encoding="ascii")
            if err_text:
                Path(tmp, "~run.err.txt").write_text(err_text, encoding="ascii")
            head = ["@echo off", "setlocal",
                    'set "LEDGER=%s"' % os.path.join(tmp, "~ledger.txt"),
                    'set "LOG=%s"' % os.path.join(tmp, "~driver.log"),
                    'set "NEED_VISA=%s"' % need_visa, 'set "HP_VISA_REPAIR_CALL="',
                    '>"%LEDGER%" echo START',
                    "call " + SUB,
                    '>>"%LEDGER%" echo AFTER NEED_VISA=%NEED_VISA% REPAIR_CALL=%HP_VISA_REPAIR_CALL%',
                    "exit /b 0"]
            tail = [":visa_wanted",
                    '>>"%LEDGER%" echo VISA_STEP NEED_VISA=%NEED_VISA% REPAIR_CALL=%HP_VISA_REPAIR_CALL%',
                    "goto visa_done",
                    ":visa_done",
                    RETURN_LINE,
                    '>>"%LEDGER%" echo FELL_INTO_MAIN_FLOW',
                    "exit /b 0",
                    ":log", "setlocal", 'set "MSG=%~1"', '>>"%LEDGER%" echo LOG %MSG%', "endlocal", "exit /b 0"]
            bat = os.path.join(tmp, "~driver.bat")
            with open(bat, "w", encoding="ascii", newline="") as f:
                f.write("\r\n".join(head + self.sub + tail) + "\r\n")
            subprocess.run(["cmd", "/c", "call", bat], cwd=tmp, stdin=subprocess.DEVNULL, capture_output=True, timeout=60)
            with open(os.path.join(tmp, "~ledger.txt"), encoding="ascii", errors="replace") as f:
                return [ln.strip() for ln in f.read().splitlines() if ln.strip()]
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    ERR = ("Traceback (most recent call last):\n  File \"main.py\", line 3, in <module>\n"
           "ValueError: Could not locate a VISA implementation. Install either the IVI binary or pyvisa-py.\n")

    def test_error_in_stderr_runs_the_step_and_returns(self):
        lines = self._run("0", err_text=self.ERR)
        self.assertIn("VISA_STEP NEED_VISA=1 REPAIR_CALL=1", lines)
        self.assertNotIn("FELL_INTO_MAIN_FLOW", lines)
        self.assertEqual(lines[-1], "AFTER NEED_VISA=1 REPAIR_CALL=", lines)
        self.assertTrue([ln for ln in lines if ln.startswith("LOG [VISA] repair:")], lines)

    def test_error_in_stdout_runs_the_step(self):
        lines = self._run("0", out_text=self.ERR)
        self.assertIn("VISA_STEP NEED_VISA=1 REPAIR_CALL=1", lines)

    def test_no_error_does_nothing(self):
        lines = self._run("0", err_text="ModuleNotFoundError: No module named 'foo'\n")
        self.assertEqual(lines, ["START", "AFTER NEED_VISA=0 REPAIR_CALL="])

    def test_no_output_files_does_nothing(self):
        lines = self._run("0")
        self.assertEqual(lines, ["START", "AFTER NEED_VISA=0 REPAIR_CALL="])

    def test_step_already_ran_is_not_run_again(self):
        lines = self._run("1", err_text=self.ERR)
        self.assertFalse([ln for ln in lines if ln.startswith("VISA_STEP")], lines)
        self.assertTrue([ln for ln in lines if ln.startswith("LOG [VISA] repair:")], lines)

    def test_subfolder_answer_stands(self):
        lines = self._run("2", err_text=self.ERR)
        self.assertFalse([ln for ln in lines if ln.startswith("VISA_STEP")], lines)
        self.assertTrue([ln for ln in lines if ln.startswith("LOG [VISA] repair:")], lines)


if __name__ == "__main__":
    unittest.main()
