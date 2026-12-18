"""Item 135: every wait for the keyboard honors all three signals of a non-interactive run (open question 2).

The README Terms define a non-interactive run as one in which NOINPUT, HP_NONINTERACTIVE or the CI marker HP_CI_LANE is
set. Until this item, four questions and every "press any key" stop read only HP_CI_LANE, so a run that set NOINPUT or
HP_NONINTERACTIVE (the documented user controls) still waited: the system Python consent (REQ-014.4), the system Python
EXE build (REQ-007.19) and the damaged conda repair (REQ-020.2) waited for Enter with no time limit, the provider cascade
offer waited 30 seconds, and the 15 `pause` stops (REQ-016.8) waited for a key. A scheduled or scripted run with a
console open hung there.

The fix: each of the four questions takes its existing "no answer" outcome when NOINPUT or HP_NONINTERACTIVE is set, and
every `pause` reads one flag, HP_NOPAUSE, which the top of the file clears and then sets from the three signals.

What really happens is shown on Windows by rows in four scripts (self.stoppause.noinput/.nonint,
self.ux.system.gate.noinput/.nonint, self.sysbuild.noinput/.nonint, self.cascade.noinput/.nonint) and in selftest.ps1
(self.corrupt.conda.real_noinput/.real_nonint). These rules read run_setup.bat and those scripts as text, so a gate that
drops a signal, a pause that goes back to reading only the CI marker, or a row that stops being written fails here with a
sentence, before a Windows run is needed. Synthetic cases prove each rule can fail.
"""
import re
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
BATCH = REPO / "run_setup.bat"
TESTS = REPO / "tests"

USER_SIGNALS = ("NOINPUT", "HP_NONINTERACTIVE")
SIGNALS = ("HP_CI_LANE",) + USER_SIGNALS

# (label of the gate, regular expression of its keyboard read, regular expression of the "no answer" outcome that a
#  user signal has to lead to, on the signal's own line or the line after it)
GATES = (
    (":system_python_consent_gate", r'set /p "HP_SYSCON_CHOICE=', r'set "HP_SYSCON_CHOICE=n"'),
    (":system_build_consent_gate", r'set /p "HP_SYSBUILD_RAW=', r'set "HP_SYSBUILD_RAW=n"'),
    (":conda_binary_corrupt", r'set /p "HP_HEAL_RAW=', r'set "HP_HEAL_RAW=n"'),
    (":cascade_consent_gate", r"choice /C YN", r"goto :cascade_consent_ci_decline"),
)

# (script, row ids it has to write literally, the baseline files that have to list them)
ROWS = (
    ("selfapps_stop_pause.ps1", ("self.stoppause.noinput", "self.stoppause.nonint"), ("expected_rows/contract-uv.txt",)),
    ("selfapps_ux_hardening.ps1", ("self.ux.system.gate.noinput", "self.ux.system.gate.nonint"), None),
    ("selfapps_sysbuild.ps1", ("self.sysbuild.noinput", "self.sysbuild.nonint"), None),
    ("selfapps_cascade_timed.ps1", ("self.cascade.noinput", "self.cascade.nonint"), ("expected_rows/conda-full.txt",)),
    ("selftest.ps1", ("self.corrupt.conda.real_noinput", "self.corrupt.conda.real_nonint"), None),
)
# For the scripts above that give None, the new ids go into every baseline file that already lists this sibling row.
SIBLINGS = {
    "selfapps_ux_hardening.ps1": ("self.ux.system.gate.ci", "expected_rows"),
    "selfapps_sysbuild.ps1": ("self.sysbuild.ci_marker", "expected_rows"),
    "selftest.ps1": ("self.corrupt.conda.real_ci", "expected_rows_post"),
}


def lines_of(text):
    return text.replace("\r\n", "\n").split("\n")


def is_comment(line):
    return re.match(r"(?i)\s*(rem\b|::)", line) is not None


def is_pause(line):
    """A live line whose command is `pause` (alone, after an `if`, or inside one-line parentheses)."""
    if is_comment(line):
        return False
    return re.search(r"(?i)(^|[\s(])pause\s*\)?\s*$", line) is not None


def gate_problems(text):
    """One sentence for each gate that reads the keyboard before it has looked at both user signals."""
    out = []
    lines = lines_of(text)
    for label, read, outcome in GATES:
        start = next((i for i, ln in enumerate(lines) if ln.strip() == label), None)
        if start is None:
            out.append("%s: the label is gone, so this rule cannot find the gate" % label)
            continue
        end = next((j for j in range(start + 1, len(lines)) if re.search(read, lines[j]) and not is_comment(lines[j])), None)
        if end is None:
            out.append("%s: no keyboard read matching %r follows the label" % (label, read))
            continue
        block = lines[start:end]
        for sig in USER_SIGNALS:
            hit = next((k for k, ln in enumerate(block)
                        if not is_comment(ln) and re.search(r"(?i)\bif\s+defined\s+%s\b" % sig, ln)), None)
            if hit is None:
                out.append("%s: %s is not read before the keyboard is, so a run with %s set still waits there" % (label, sig, sig))
                continue
            near = " ".join(block[hit:hit + 2])
            if outcome not in near:
                out.append("%s: %s does not lead to the gate's own no-answer outcome (%s)" % (label, sig, outcome))
    return out


def pause_problems(text):
    """One sentence for each pause that does not read HP_NOPAUSE, and for a flag that is not built from all three signals."""
    out = []
    lines = lines_of(text)
    pauses = [i for i, ln in enumerate(lines) if is_pause(ln)]
    if not pauses:
        return ["run_setup.bat holds no pause at all, so this rule found nothing to check"]
    for i in pauses:
        here = lines[i]
        prev = lines[i - 1] if i > 0 else ""
        gated_here = re.search(r"(?i)\bif\s+not\s+defined\s+HP_NOPAUSE\b", here) is not None
        gated_block = re.match(r"(?i)\s*pause\s*$", here) is not None and \
            re.match(r"(?i)\s*if\s+not\s+defined\s+HP_NOPAUSE\s*\(\s*$", prev) is not None
        if not (gated_here or gated_block):
            out.append("line %d: `%s` does not read HP_NOPAUSE, so a run with NOINPUT or HP_NONINTERACTIVE set waits for a key"
                       % (i + 1, here.strip()))
    live = [(i, ln.strip()) for i, ln in enumerate(lines) if not is_comment(ln)]
    clear = [i for i, ln in live if ln == 'set "HP_NOPAUSE="']
    if len(clear) != 1:
        out.append("HP_NOPAUSE is cleared %d times; it has to be cleared once, so an inherited value cannot skip a pause" % len(clear))
    first_pause = pauses[0]
    if clear and clear[0] > first_pause:
        out.append("HP_NOPAUSE is cleared after the first pause (line %d)" % (first_pause + 1))
    for sig in SIGNALS:
        want = 'if defined %s set "HP_NOPAUSE=1"' % sig
        at = [i for i, ln in live if ln == want]
        if len(at) != 1:
            out.append("`%s` stands %d times; it has to stand once" % (want, len(at)))
        elif clear and not (clear[0] < at[0] < first_pause):
            out.append("`%s` is not between the clear and the first pause" % want)
    others = [i for i, ln in live if re.search(r'(?i)\bset\s+"?HP_NOPAUSE=', ln)
              and ln != 'set "HP_NOPAUSE="' and not any(ln == 'if defined %s set "HP_NOPAUSE=1"' % s for s in SIGNALS)]
    for i in others:
        out.append("line %d sets HP_NOPAUSE outside the four lines that build it" % (i + 1))
    return out


def row_problems(script_text, ids, baselines):
    """Ids missing from a script's own Write-NdjsonRow calls, and baseline files that do not list them."""
    out = []
    for rid in ids:
        if ("'%s'" % rid) not in script_text:
            out.append("%s is not named as a quoted id in the script" % rid)
    for name, text in baselines.items():
        listed = set(ln.strip() for ln in lines_of(text))
        for rid in ids:
            if rid not in listed:
                out.append("%s does not list %s, so a lane that stops writing it would not be noticed" % (name, rid))
    return out


def baselines_for(script):
    """The baseline files a script's new rows have to be listed in."""
    entry = next(r for r in ROWS if r[0] == script)
    if entry[2] is not None:
        return {name: (TESTS / name).read_text(encoding="ascii") for name in entry[2]}
    sibling, folder = SIBLINGS[script]
    found = {}
    for path in sorted((TESTS / folder).glob("*.txt")):
        text = path.read_text(encoding="ascii")
        if sibling in set(ln.strip() for ln in lines_of(text)):
            found["%s/%s" % (folder, path.name)] = text
    return found


class RealFile(unittest.TestCase):
    def test_every_gate_reads_both_user_signals_before_the_keyboard(self):
        problems = gate_problems(BATCH.read_text(encoding="ascii"))
        self.assertEqual([], problems, "\n".join(problems))

    def test_every_pause_reads_the_flag_built_from_all_three_signals(self):
        problems = pause_problems(BATCH.read_text(encoding="ascii"))
        self.assertEqual([], problems, "\n".join(problems))

    def test_every_new_row_is_written_and_listed(self):
        problems = []
        for script, ids, _ in ROWS:
            text = (TESTS / script).read_text(encoding="ascii")
            bases = baselines_for(script)
            if not bases:
                problems.append("%s: no baseline file lists its sibling row, so nothing would notice a missing row" % script)
            problems += ["%s: %s" % (script, p) for p in row_problems(text, ids, bases)]
        self.assertEqual([], problems, "\n".join(problems))


GOOD_GATES = "\n".join([
    ":system_python_consent_gate",
    "if defined HP_TEST_SYSCON_ANSWER (",
    ') else if defined HP_CI_LANE (', '  set "HP_SYSCON_CHOICE=n"',
    ') else if defined NOINPUT (', '  set "HP_SYSCON_CHOICE=n"',
    ') else if defined HP_NONINTERACTIVE (', '  set "HP_SYSCON_CHOICE=n"',
    ') else (', '  set /p "HP_SYSCON_CHOICE=Your choice [y/n]: "', ")",
    ":system_build_consent_gate",
    ') else if defined NOINPUT (', '  set "HP_SYSBUILD_RAW=n"',
    ') else if defined HP_NONINTERACTIVE (', '  set "HP_SYSBUILD_RAW=n"',
    ') else (', '  set /p "HP_SYSBUILD_RAW=  Build the standalone EXE now? [Y/N] "', ")",
    ":conda_binary_corrupt",
    ":heal_prompt",
    ') else if defined NOINPUT (', '  set "HP_HEAL_RAW=n"',
    ') else if defined HP_NONINTERACTIVE (', '  set "HP_HEAL_RAW=n"',
    ') else (', '  set /p "HP_HEAL_RAW=  Would you like to delete it and rebuild? [Y/N] "', ")",
    ":cascade_consent_gate",
    "if defined HP_CI_LANE if not defined HP_TEST_FORCE_INTERACTIVE_CASCADE goto :cascade_consent_ci_decline",
    "if defined NOINPUT goto :cascade_consent_ci_decline",
    "if defined HP_NONINTERACTIVE goto :cascade_consent_ci_decline",
    ":cascade_consent_interactive",
    'choice /C YN /N /T %HP_CASCADE_T% /D N /M "  Try the next Python provider to resolve them? "',
])

GOOD_PAUSES = "\n".join([
    "@echo off",
    'set "HP_NOPAUSE="',
    'if defined HP_CI_LANE set "HP_NOPAUSE=1"',
    'if defined NOINPUT set "HP_NOPAUSE=1"',
    'if defined HP_NONINTERACTIVE set "HP_NOPAUSE=1"',
    "if errorlevel 1 (",
    "  if not defined HP_NOPAUSE ( pause )",
    "  exit /b 1",
    ")",
    "rem a comment that says pause",
    "if not defined HP_NOPAUSE pause",
    "if not defined HP_NOPAUSE (",
    "  pause",
    ")",
])


class Synthetic(unittest.TestCase):
    def test_good_texts_pass(self):
        self.assertEqual([], gate_problems(GOOD_GATES))
        self.assertEqual([], pause_problems(GOOD_PAUSES))

    def test_a_gate_without_noinput_fails(self):
        bad = GOOD_GATES.replace(') else if defined NOINPUT (\n  set "HP_SYSCON_CHOICE=n"\n', "", 1)
        self.assertTrue(any("system_python_consent_gate" in p and "NOINPUT" in p for p in gate_problems(bad)))

    def test_a_gate_reading_the_signal_after_the_keyboard_fails(self):
        bad = GOOD_GATES.replace("if defined HP_NONINTERACTIVE goto :cascade_consent_ci_decline\n", "", 1) + \
            "\nif defined HP_NONINTERACTIVE goto :cascade_consent_ci_decline"
        self.assertTrue(any("cascade_consent_gate" in p and "HP_NONINTERACTIVE" in p for p in gate_problems(bad)))

    def test_a_signal_that_leads_somewhere_else_fails(self):
        bad = GOOD_GATES.replace(') else if defined HP_NONINTERACTIVE (\n  set "HP_HEAL_RAW=n"',
                                 ') else if defined HP_NONINTERACTIVE (\n  set "HP_HEAL_RAW=y"', 1)
        self.assertTrue(any("conda_binary_corrupt" in p and "no-answer outcome" in p for p in gate_problems(bad)))

    def test_a_missing_label_fails(self):
        bad = GOOD_GATES.replace(":system_build_consent_gate", ":renamed_gate", 1)
        self.assertTrue(any("label is gone" in p for p in gate_problems(bad)))

    def test_a_pause_on_the_ci_marker_only_fails(self):
        bad = GOOD_PAUSES.replace("if not defined HP_NOPAUSE pause", "if not defined HP_CI_LANE pause", 1)
        self.assertTrue(any("does not read HP_NOPAUSE" in p for p in pause_problems(bad)))

    def test_a_block_pause_on_the_ci_marker_only_fails(self):
        bad = GOOD_PAUSES.replace("if not defined HP_NOPAUSE (\n  pause", "if not defined HP_CI_LANE (\n  pause", 1)
        self.assertTrue(any("does not read HP_NOPAUSE" in p for p in pause_problems(bad)))

    def test_an_ungated_pause_fails(self):
        self.assertTrue(pause_problems(GOOD_PAUSES + "\npause"))

    def test_a_flag_missing_a_signal_fails(self):
        bad = GOOD_PAUSES.replace('if defined HP_NONINTERACTIVE set "HP_NOPAUSE=1"\n', "", 1)
        self.assertTrue(any("HP_NONINTERACTIVE" in p for p in pause_problems(bad)))

    def test_a_flag_that_is_never_cleared_fails(self):
        bad = GOOD_PAUSES.replace('set "HP_NOPAUSE="\n', "", 1)
        self.assertTrue(any("cleared 0 times" in p for p in pause_problems(bad)))

    def test_a_flag_built_after_the_first_pause_fails(self):
        bad = GOOD_PAUSES.replace('if defined NOINPUT set "HP_NOPAUSE=1"\n', "", 1) + '\nif defined NOINPUT set "HP_NOPAUSE=1"'
        self.assertTrue(any("NOINPUT" in p and "first pause" in p for p in pause_problems(bad)))

    def test_a_flag_set_elsewhere_fails(self):
        bad = GOOD_PAUSES + '\nset "HP_NOPAUSE=1"'
        self.assertTrue(any("outside the four lines" in p for p in pause_problems(bad)))

    def test_a_comment_pause_is_not_a_pause(self):
        self.assertFalse(is_pause("rem then pause"))
        self.assertTrue(is_pause("  if not defined HP_NOPAUSE ( pause )"))

    def test_rows(self):
        script = "Write-NdjsonRow ([ordered]@{ id = 'self.a.one'; pass = $true })"
        self.assertEqual([], row_problems(script, ("self.a.one",), {"x.txt": "self.a.one\n"}))
        self.assertTrue(row_problems(script, ("self.a.two",), {}))
        self.assertTrue(row_problems(script, ("self.a.one",), {"x.txt": "self.other\n"}))


if __name__ == "__main__":
    unittest.main()
