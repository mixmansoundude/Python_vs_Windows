"""Argument hint after a failed check run (README REQ-016.10, the next step of CLAUDE.md Item 97 follow-up (a)).

The check run of a fresh build sends the program's output to ~run.out.txt and ~run.err.txt, not to the window, so a person who
double-clicked run_setup.bat never sees the program's own "usage:" line (argparse, click) or the EOFError of an input() that got
no keyboard. Item 97 follow-up (a) (PR #542) already reads that saved ~run.err.txt instead of starting the program again. This
hint reuses the same file for one more message in the two briefings that say the run could not be confirmed (the caveat briefing
of REQ-016.7 and the no-EXE caveat of REQ-027):

  1. first, how to pass launch arguments through the bootstrapper (the same Usage line REQ-002 prints for a bad first argument,
     with the real entry file);
  2. then at most two of the program's own lines, printed from the file as they are, and where the rest is.

It is a message only: it starts nothing, asks nothing, and prints nothing when the file has neither pattern.

REQ-016.21 and .22 (the json_to_csv_drop program of PR #604): a program that prints its usage line to standard output and stops gets
the same hint, read from ~run.out.txt, and when an EXE exists the two argument notes say that a file can be dropped onto it.

These rules read run_setup.bat, tests/selfapps_args_hint.ps1, batch-check.yml, docs/agent-ndjson.md and README.md as text, and
replay the real lines of :pfb_args_hint on the stderr of real Python programs (argparse and input() run here with the
interpreter that runs this test) and on synthetic texts. A pattern that stops matching, a reminder that moves below the quoted
lines, a quoted line that goes through a variable, a third quoted line, a hint that appears without a pattern, a caller that
disappears or a row that stops being written fails here before a Windows run is needed. Synthetic mutations prove each rule can
fail. tests/selfapps_args_hint.ps1 shows the real thing on Windows (row self.postflight.argshint, contract-uv lane).
"""
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
BATCH = REPO / "run_setup.bat"
SCRIPT = REPO / "tests" / "selfapps_args_hint.ps1"
WORKFLOW = REPO / ".github" / "workflows" / "batch-check.yml"
REGISTRY = REPO / "docs" / "agent-ndjson.md"
README = REPO / "README.md"

LABEL = ":pfb_args_hint"
CALL = "call :pfb_args_hint"
ROW_ID = "self.postflight.argshint"
SHALL = "REQ-016.10"
# CodeRabbit on PR #574: one subject and one predicate per shall, so the hint is four shalls and the row names all four.
SHALLS = ("REQ-016.10", "REQ-016.11", "REQ-016.12", "REQ-016.13", "REQ-016.14", "REQ-016.15", "REQ-016.16",
          "REQ-016.17", "REQ-016.18", "REQ-016.19", "REQ-016.21", "REQ-016.22")
ROW_TAG = ", ".join(SHALLS)
ERR_FILE = "~run.err.txt"
OUT_FILE = "~run.out.txt"
REMINDER = '   Usage: run_setup.bat "app.py" [arguments for your program]'
DROP_LINE = " If all it needs is a file, the EXE may already work: drop the file onto dist\\app.exe."
MAX_QUOTED = 2
STEP_IF = "if: ${{ !cancelled() && matrix.mode == 'contract-uv' }}"
UPLOAD = "tests/~selftest_argshint/~ah_*"
# What the hint may never do: start the program or anything else, ask, or send a program line through a variable or :log.
FORBIDDEN = (r"(?i)\bcall\s+:", r"(?i)%HP_PY%", r"(?i)\bset\s+/p\b", r"(?i)\bchoice\b", r"(?i)\bstart\s", r"(?i)dist\\",
             r"(?i)\.exe\b", r"(?i)powershell")


def norm(text):
    return text.replace("\r\n", "\n")


def is_comment(line):
    return re.match(r"(?i)\s*(rem\b|::)", line) is not None


def batch_text():
    return norm(BATCH.read_text(encoding="utf-8", errors="replace"))


def sub_body(batch, label=LABEL):
    """The live lines of a subroutine: from its label to the next label at column 0, comments and blank lines left out."""
    lines = batch.split("\n")
    starts = [i for i, ln in enumerate(lines) if ln.strip() == label]
    if len(starts) != 1:
        return None
    out = []
    for ln in lines[starts[0] + 1:]:
        if ln.startswith(":") and not ln.startswith("::"):
            break
        if ln.strip() and not is_comment(ln):
            out.append(ln.rstrip())
    return out


def between(batch, start_label, end_label):
    lines = batch.split("\n")
    try:
        a = next(i for i, ln in enumerate(lines) if ln.strip() == start_label)
        b = next(i for i, ln in enumerate(lines) if i > a and ln.strip() == end_label)
    except StopIteration:
        return None
    return [ln.rstrip() for ln in lines[a + 1:b] if ln.strip() and not is_comment(ln)]


# --- findstr and the subroutine, replayed ------------------------------------------------------------------------------------

def findstr(flags, pattern, text):
    """The lines of text that `findstr FLAGS /c:"pattern"` prints: /b anchors at the start, /i ignores case, /l is literal."""
    flags = flags.lower()
    if "/r" in flags:
        raise AssertionError("the replay knows literal findstr only (/l); the hint uses no regular expression")
    rows = norm(text).split("\n")
    if rows and rows[-1] == "":
        rows.pop()
    out = []
    for row in rows:
        hay, needle = (row.lower(), pattern.lower()) if "/i" in flags else (row, pattern)
        if (hay.startswith(needle) if "/b" in flags else needle in hay):
            out.append(row)
    return out


FINDSTR = r'findstr\s+((?:/[a-zA-Z]\s+)*)/c:"([^"]*)"\s+"(~run\.(?:err|out)\.txt|%HP_AH_F%)"'


def simulate(batch, err_text, entry="app.py", body=None, out_text="", exe=True):
    """What :pfb_args_hint prints and logs when ~run.err.txt holds err_text (None: the file does not exist) and ~run.out.txt
    holds out_text; exe says whether dist\\app.exe exists."""
    body = sub_body(batch) if body is None else body
    assert body is not None, "run_setup.bat has no single %s label" % LABEL
    env, errorlevel, printed, logged = {"HP_ENTRY": entry, "ENVNAME": "app"}, 0, [], []

    def saved(name):
        return {ERR_FILE: err_text, OUT_FILE: out_text}[env["HP_AH_F"] if name == "%HP_AH_F%" else name] or ""

    for raw in body:
        ln = raw.strip()
        skip = False
        while True:
            m = re.match(r'(?i)if\s+not\s+exist\s+"~run\.err\.txt"\s+(.*)$', ln)
            if m:
                if err_text is not None:
                    skip = True
                ln = m.group(1)
                break
            m = re.match(r"(?i)if\s+(not\s+)?defined\s+(\S+)\s+(.*)$", ln)
            if m:
                if (m.group(2) in env) == bool(m.group(1)):
                    skip = True
                    break
                ln = m.group(3)
                continue
            m = re.match(r'(?i)if\s+not\s+exist\s+"dist\\%ENVNAME%\.exe"\s+(.*)$', ln)
            if m:
                if exe:
                    skip = True
                    break
                ln = m.group(1)
                continue
            m = re.match(r"(?i)if\s+(not\s+)?errorlevel\s+1\s+(.*)$", ln)
            if m:
                if (errorlevel >= 1) == bool(m.group(1)):
                    skip = True
                    break
                ln = m.group(2)
                continue
            m = re.match(r'(?i)if\s+"%([A-Za-z_]+)%"=="([^"]*)"\s+(.*)$', ln)
            if m:
                if env.get(m.group(1), "") != m.group(2):
                    skip = True
                    break
                ln = m.group(3)
                continue
            break
        if skip:
            continue
        if re.match(r"(?i)exit\s+/b\b", ln):
            break
        m = re.match(r'(?i)set\s+"([A-Za-z_]+)=(.*)"$', ln)
        if m:
            if m.group(2) == "":
                env.pop(m.group(1), None)
            else:
                env[m.group(1)] = m.group(2)
            continue
        m = re.match(r"(?i)" + FINDSTR + r"\s+>nul\s+2>&1$", ln)
        if m:
            errorlevel = 0 if findstr(m.group(1), m.group(2), saved(m.group(3))) else 1
            continue
        m = re.match(r'(?i)for\s+/f\s+"usebackq delims="\s+%%L\s+in\s+\(`' + FINDSTR +
                     r'`\)\s+do\s+if\s+not\s+defined\s+(\S+)\s+\(set\s+"\4=1"&\s*echo\s(.*)%%L\)$', ln)
        if m:
            flag_var, prefix = m.group(4), m.group(5)
            for row in findstr(m.group(1), m.group(2), saved(m.group(3))):
                if row == "" or row.startswith(";"):
                    continue  # for /f drops empty lines and lines that start with its eol character
                if flag_var not in env:
                    env[flag_var] = "1"
                    printed.append(prefix + row)
            continue
        m = re.match(r'(?i)>>\s+"%LOG%"\s+echo\s(.*)$', ln)
        if m:
            logged.append(re.sub(r"%([A-Za-z_]+)%", lambda mm: env.get(mm.group(1), ""), m.group(1)))
            continue
        if re.match(r"(?i)echo\.$", ln):
            printed.append("")
            continue
        m = re.match(r"(?i)echo\s(.*)$", ln)
        if m:
            text = m.group(1)
            assert "%%" not in text, "a plain echo of the hint holds a for variable: %r" % ln
            for name in re.findall(r"%([A-Za-z_][A-Za-z0-9_]*)%", text):
                assert name in env, "the hint echoes %%%s%%, which it does not set: %r" % (name, ln)
            printed.append(re.sub(r"%([A-Za-z_][A-Za-z0-9_]*)%", lambda mm: env[mm.group(1)], text))
            continue
        raise AssertionError("the replay of %s does not know the line %r" % (LABEL, ln))
    return printed, logged


def real_stderr(code, stdin_devnull=False):
    r = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=60,
                       stdin=subprocess.DEVNULL if stdin_devnull else None)
    return r.stderr


def real_stderr_of_file(code):
    """The stderr of code run as a file, app.py: a traceback shows a file's source lines on every Python, while `-c`
    code shows none before Python 3.13 (the check run starts a real .py file or its EXE next to that file)."""
    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / "app.py"
        path.write_text(code, encoding="utf-8")
        r = subprocess.run([sys.executable, str(path)], capture_output=True, text=True, timeout=60, cwd=d)
        return r.stderr


ARGPARSE_REQUIRED = "import argparse\np = argparse.ArgumentParser()\np.add_argument('infile')\np.parse_args()\n"
ARGPARSE_EXTRA = "import argparse, sys\nsys.argv += ['--bogus']\np = argparse.ArgumentParser()\np.parse_args()\n"
INPUT_EOF = "name = input('Your name: ')\nprint('hi', name)\n"
VALUE_ERROR = "raise ValueError('bad value: not an argument problem')\n"
CLICK_TEXT = "Usage: todo.py [OPTIONS] COMMAND [ARGS]...\nTry 'todo.py --help' for help.\n\nError: Missing command.\n"
# REQ-016.14 (Item 136 batch 3, image_to_pdf_argv): a program that reads sys.argv[1] and was started with no argument.
ARGV_INDEX = "import sys\nfilepath = sys.argv[1]\nprint(filepath)\n"
INDEX_ERROR = "items = []\nprint(items[3])\n"
# REQ-016.15 (Item 136 batch 3, excel_read_xlrd): the last two lines xlrd 2 prints for an .xlsx (the run of PR #579).
XLRD_TEXT = ("Traceback (most recent call last):\n  File \"read_excel_file.py\", line 13, in <module>\n"
             "    wb = xlrd.open_workbook(loc)\n  File \"xlrd\\__init__.py\", line 170, in open_workbook\n"
             "xlrd.biffh.XLRDError: Excel xlsx file; not supported\n"
             "[PYI-9380:ERROR] Failed to execute script 'read_excel_file' due to unhandled exception!\n")
# Kinds whose hint shows the reminder of how to pass launch arguments; the xlrd hint is about the file, not the arguments.
REMINDER_KINDS = ("args", "input", "argv")
# Kinds whose hint says that a file can be dropped onto the EXE (REQ-016.22), when there is one.
DROP_KINDS = ("args", "argv")
# REQ-016.21 (json_to_csv_drop, PR #604): what a script prints to standard output when it checks len(sys.argv) itself.
PRINTED_USAGE = "import sys\nif len(sys.argv) < 2:\n    print('Usage: convert <input_file.json>')\n    sys.exit(1)\n"


def quoted(printed):
    """The program lines the hint quoted: the lines after 'Your program printed:' up to the closing line about the file."""
    try:
        a = next(i for i, ln in enumerate(printed) if ln.strip() == "Your program printed:")
    except StopIteration:
        return None
    rest = printed[a + 1:]
    end = next((i for i, ln in enumerate(rest) if ln.startswith(" The rest of its ")), len(rest))
    return rest[:end]


def hint_problems(printed, logged, want_kind, want_quoted, rest=ERR_FILE, exe=True):
    """What is wrong with one replayed hint. want_kind None means nothing may be printed or logged; rest is the file the hint
    must name for the rest of the output, exe says whether the replay had an EXE."""
    out = []
    if want_kind is None:
        if printed or logged:
            out.append("a hint was printed for a file with neither pattern: %r" % (printed + logged,))
        return out
    if not printed:
        return ["no hint was printed for a %s pattern" % want_kind]
    if printed[0] != "":
        out.append("the hint does not start with an empty line")
    if len(printed) < 4 or not printed[1].startswith(" NOTE: "):
        out.append("the hint does not open with a NOTE line")
    if want_kind in REMINDER_KINDS and REMINDER not in printed:
        out.append("the hint does not show the reminder %r" % REMINDER)
    if want_kind not in REMINDER_KINDS and any("Usage: run_setup.bat" in ln for ln in printed):
        out.append("the %s hint shows the launch-argument reminder, which does not apply to it" % want_kind)
    want_drop = exe and want_kind in DROP_KINDS
    if want_drop and DROP_LINE not in printed:
        out.append("the hint does not say that a file can be dropped onto the EXE: %r" % DROP_LINE)
    if not want_drop and any("drop the file onto" in ln for ln in printed):
        out.append("the hint names the EXE as a place to drop a file, which does not apply here")
    q = quoted(printed)
    if q is None:
        out.append("the hint does not introduce the program's lines with 'Your program printed:'")
    else:
        if REMINDER in printed and printed.index(REMINDER) > 3:
            out.append("the reminder is not the first thing under the NOTE line (it is line %d)" % printed.index(REMINDER))
        if q != ["   " + w for w in want_quoted]:
            out.append("the quoted lines are %r, expected %r" % (q, ["   " + w for w in want_quoted]))
        if len(q) > MAX_QUOTED:
            out.append("the hint quotes %d program lines; at most %d" % (len(q), MAX_QUOTED))
    if not any(rest in ln for ln in printed[-1:]):
        out.append("the hint does not end by naming %s for the rest" % rest)
    if len(logged) != 1 or ("(%s)" % want_kind) not in logged[0]:
        out.append("the setup log does not get exactly one line naming the kind (%s): %r" % (want_kind, logged))
    return out


class Replay(unittest.TestCase):
    """The real lines of :pfb_args_hint on real and synthetic error output."""

    @classmethod
    def setUpClass(cls):
        cls.batch = batch_text()

    def check(self, err_text, kind, want):
        printed, logged = simulate(self.batch, err_text)
        self.assertEqual(hint_problems(printed, logged, kind, want), [], "\n".join(printed))
        return printed

    def test_argparse_missing_argument_quotes_its_usage_and_error_lines(self):
        err = real_stderr(ARGPARSE_REQUIRED)
        lines = norm(err).strip().split("\n")
        self.assertTrue(lines[0].startswith("usage: "), err)
        self.check(err, "args", [lines[0], lines[1]])

    def test_argparse_unknown_argument_is_an_argument_hint_too(self):
        err = real_stderr(ARGPARSE_EXTRA)
        lines = norm(err).strip().split("\n")
        self.check(err, "args", [lines[0], lines[1]])

    def test_click_usage_and_error_lines_match_in_any_case(self):
        self.check(CLICK_TEXT, "args", ["Usage: todo.py [OPTIONS] COMMAND [ARGS]...", "Error: Missing command."])

    def test_a_usage_line_without_an_error_line_quotes_the_usage_line_alone(self):
        self.check("Usage: app.py INPUT OUTPUT\n", "args", ["Usage: app.py INPUT OUTPUT"])

    def test_input_with_no_keyboard_quotes_the_eof_line_only(self):
        err = real_stderr(INPUT_EOF, stdin_devnull=True)
        self.assertIn("EOFError", err)
        printed = self.check(err, "input", ["EOFError: EOF when reading a line"])
        self.assertIn("keyboard input", printed[1])

    def test_many_matching_lines_still_quote_one_of_each(self):
        err = "usage: a.py x\na.py: error: one\n" * 5
        self.check(err, "args", ["usage: a.py x", "a.py: error: one"])

    def test_a_line_with_shell_operators_is_quoted_as_text(self):
        line = 'usage: app.py [-h] <in> | out & %PATH% ^x) "q"'
        self.check(line + "\n", "args", [line])

    def test_an_ordinary_traceback_prints_nothing(self):
        self.check(real_stderr(VALUE_ERROR), None, [])

    def test_an_empty_or_missing_file_prints_nothing(self):
        self.check("", None, [])
        printed, logged = simulate(self.batch, None)
        self.assertEqual((printed, logged), ([], []))

    def test_a_usage_word_inside_a_line_is_not_a_pattern(self):
        self.check("RuntimeError: see usage: notes in the README\n", None, [])

    def test_sys_argv_index_error_quotes_the_line_and_the_error(self):
        # REQ-016.14: Python 3.11 and later print a caret line under the source line; it holds no sys.argv and is not quoted.
        err = real_stderr_of_file(ARGV_INDEX)
        self.assertIn("IndexError: list index out of range", err)
        src = next(ln for ln in norm(err).split("\n") if "sys.argv[" in ln)
        printed = self.check(err, "argv", [src, "IndexError: list index out of range"])
        self.assertIn("sys.argv", printed[1])

    def test_an_index_error_without_sys_argv_prints_nothing(self):
        self.check(real_stderr(INDEX_ERROR), None, [])

    def test_sys_argv_without_an_index_error_prints_nothing(self):
        self.check("    name = sys.argv[1]\nKeyError: 'x'\n", None, [])

    def test_a_usage_line_wins_over_sys_argv(self):
        # The usage pattern is looked for first; its case-blind "error: " line then finds the IndexError line, as before.
        self.check("usage: a.py FILE\n    f = sys.argv[1]\nIndexError: list index out of range\n", "args",
                   ["usage: a.py FILE", "IndexError: list index out of range"])

    def test_xlrd_xlsx_refusal_names_xls_and_openpyxl_and_quotes_the_error(self):
        printed = self.check(XLRD_TEXT, "xlrd", ["xlrd.biffh.XLRDError: Excel xlsx file; not supported"])
        text = "\n".join(printed)
        self.assertIn(".xls", printed[1])
        # REQ-016.16 (CodeRabbit on PR #585): every remedy the shall names, and where the pin goes.
        for needle in ("xlrd==1.2.0 the only xlrd line in requirements.txt", "openpyxl", "pandas"):
            self.assertIn(needle, text)
        # REQ-016.19 (CodeRabbit on PR #585): xlrd 1.2.0 calls getiterator() when defusedxml is installed, and Python 3.9
        # removed it, so the pin fails there; the note says so.
        self.assertIn("xlrd 1.2.0 fails on Python 3.9 and later when the defusedxml package is installed; "
                      "openpyxl and pandas do not.", text)
        # A second xlrd line is erased or ignored by the dependency merge, so "add the line" does not work when the
        # file already names xlrd (it does after a run that found the package itself).
        self.assertIn("make xlrd==1.2.0 the only xlrd line in requirements.txt", text)
        self.assertNotIn("add the line", text)
        self.assertIn("or have the program read .xlsx with openpyxl or pandas", text)

    def test_the_sys_argv_pair_wins_over_the_xlrd_line(self):
        # REQ-016.15 (CodeRabbit on PR #585): with both in the output, the argv note and its reminder, not the xlrd note.
        err = "    f = sys.argv[1]\nIndexError: list index out of range\n" + XLRD_TEXT
        printed = self.check(err, "argv", ["    f = sys.argv[1]", "IndexError: list index out of range"])
        self.assertNotIn("xlrd", "\n".join(printed))

    def test_a_usage_line_wins_over_the_xlrd_line(self):
        err = "usage: a.py FILE\na.py: error: the following arguments are required: FILE\n" + XLRD_TEXT
        printed = self.check(err, "args", ["usage: a.py FILE", "a.py: error: the following arguments are required: FILE"])
        self.assertNotIn("xlrd", "\n".join(printed))

    def check_out(self, out_text, err_text, kind, want, rest=OUT_FILE, exe=True):
        printed, logged = simulate(self.batch, err_text, out_text=out_text, exe=exe)
        self.assertEqual(hint_problems(printed, logged, kind, want, rest, exe), [], "\n".join(printed))
        return printed

    def test_a_usage_line_on_standard_output_gets_the_usage_note(self):
        # REQ-016.21: the program checks sys.argv itself, prints its usage line and exits 1; its error output is empty.
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "app.py"
            path.write_text(PRINTED_USAGE, encoding="utf-8")
            r = subprocess.run([sys.executable, str(path)], capture_output=True, text=True, timeout=60, cwd=d)
        self.assertEqual((r.returncode, r.stderr), (1, ""))
        printed = self.check_out(r.stdout, r.stderr, "args", ["Usage: convert <input_file.json>"])
        self.assertEqual(printed[-1], " The rest of its output is in ~run.out.txt.")

    def test_an_error_line_on_standard_output_is_quoted_with_the_usage_line(self):
        self.check_out("Error: no file given\nusage: app.py FILE\n", "", "args", ["usage: app.py FILE", "Error: no file given"])

    def test_a_usage_line_on_standard_output_does_not_explain_a_traceback(self):
        # A program that greets with its usage line and then crashes stopped on the crash, not on a missing argument.
        self.check_out("Usage: type a number and press Enter\n", real_stderr(VALUE_ERROR), None, [])

    def test_error_output_without_a_traceback_leaves_the_usage_line_in_charge(self):
        self.check_out("Usage: app.py FILE\n", "UserWarning: old setting\n", "args", ["Usage: app.py FILE"])

    def test_a_pattern_in_the_error_output_wins_over_standard_output(self):
        self.check_out("Usage: from stdout\n", "usage: from stderr\n", "args", ["usage: from stderr"], rest=ERR_FILE)
        self.check_out("Usage: from stdout\n", "    f = sys.argv[1]\nIndexError: list index out of range\n", "argv",
                       ["    f = sys.argv[1]", "IndexError: list index out of range"], rest=ERR_FILE)

    def test_standard_output_without_a_usage_line_prints_nothing(self):
        self.check_out("see usage: in the README\n", "", None, [])

    def test_no_exe_means_no_word_about_dropping_a_file(self):
        # REQ-016.22 speaks of the EXE that was built; the no-EXE briefing has none.
        self.check_out("Usage: app.py FILE\n", "", "args", ["Usage: app.py FILE"], exe=False)
        self.check_out("", "    f = sys.argv[1]\nIndexError: list index out of range\n", "argv",
                       ["    f = sys.argv[1]", "IndexError: list index out of range"], rest=ERR_FILE, exe=False)

    def test_the_readme_states_the_first_match_order(self):
        # CodeRabbit on PR #585: a usage line wins over the sys.argv pair, and both win over the xlrd line.
        readme = README.read_text(encoding="utf-8")
        line14 = next(ln for ln in readme.splitlines() if ln.startswith("- **REQ-016.14**"))
        line15 = next(ln for ln in readme.splitlines() if ln.startswith("- **REQ-016.15**"))
        self.assertIn("no pattern of REQ-016.10 matches", line14)
        self.assertIn("no pattern of REQ-016.10 or REQ-016.14 matches", line15)


class Shape(unittest.TestCase):
    """Where the hint is called and what it may not do."""

    @classmethod
    def setUpClass(cls):
        cls.batch = batch_text()
        cls.body = sub_body(cls.batch)

    def test_the_subroutine_exists_once(self):
        self.assertIsNotNone(self.body, "run_setup.bat has no single %s label" % LABEL)

    def test_it_starts_and_asks_nothing(self):
        # The words a line prints are not commands, and asking whether the EXE exists does not start it.
        code = [re.split(r"(?i)\becho\b", ln)[0].replace('if not exist "dist\\%ENVNAME%.exe"', "") for ln in self.body]
        for pat in FORBIDDEN:
            hits = [ln for ln in code if re.search(pat, ln)]
            self.assertEqual(hits, [], "the hint may only read the saved file and print: %s" % pat)

    def test_it_reads_only_the_two_saved_output_files(self):
        files = set(re.findall(r'"(~[^"]+)"', "\n".join(self.body)))
        self.assertEqual(files, {ERR_FILE, OUT_FILE}, files)

    def test_it_returns_before_printing_when_no_pattern_matched(self):
        first_echo = next(i for i, ln in enumerate(self.body) if re.match(r"(?i)\s*(if\s.*\s)?echo", ln))
        self.assertIn("if not defined HP_AH_KIND exit /b 0", [ln.strip() for ln in self.body[:first_echo]])

    def test_the_caveat_briefing_and_the_no_exe_caveat_call_it_and_nothing_else_does(self):
        self.assertEqual(self.batch.count(CALL), 2, "expected exactly two callers of %s" % LABEL)
        caveat = between(self.batch, ":pfb_caveat", ":pfb_runapp")
        noexe = between(self.batch, ":noexe_caveat", ":noexe_runapp")
        self.assertIsNotNone(caveat)
        self.assertIsNotNone(noexe)
        self.assertIn(CALL, [ln.strip() for ln in caveat])
        self.assertIn(CALL, [ln.strip() for ln in noexe])


class RulesCanFail(unittest.TestCase):
    """Each rule is shown to fail on a mutated copy of the real file."""

    @classmethod
    def setUpClass(cls):
        cls.batch = batch_text()
        cls.err = real_stderr(ARGPARSE_REQUIRED)
        cls.lines = norm(cls.err).strip().split("\n")

    def problems(self, batch, err=None, kind="args", want=None):
        err = self.err if err is None else err
        want = [self.lines[0], self.lines[1]] if want is None else want
        printed, logged = simulate(batch, err)
        return hint_problems(printed, logged, kind, want)

    def mutate(self, old, new):
        self.assertIn(old, self.batch)
        return self.batch.replace(old, new, 1)

    def test_a_pattern_that_loses_its_case_rule_stops_click(self):
        bad = self.mutate('findstr /b /i /l /c:"usage:" "~run.err.txt" >nul', 'findstr /b /l /c:"usage:" "~run.err.txt" >nul')
        printed, logged = simulate(bad, CLICK_TEXT)
        self.assertTrue(hint_problems(printed, logged, "args", ["Usage: todo.py [OPTIONS] COMMAND [ARGS]...", "Error: Missing command."]))

    def test_a_hint_without_the_early_return_is_red_on_an_ordinary_error(self):
        bad = self.mutate("if not defined HP_AH_KIND exit /b 0\n", "")
        printed, logged = simulate(bad, "ValueError: x\n")
        self.assertTrue(hint_problems(printed, logged, None, []))

    def test_a_reminder_moved_below_the_quoted_lines_is_red(self):
        body = sub_body(self.batch)
        rem = next(ln for ln in body if "Usage: run_setup.bat" in ln)
        moved = [ln for ln in body if ln != rem]
        idx = next(i for i, ln in enumerate(moved) if "rest of its error output" in ln)
        moved.insert(idx, rem)
        printed, logged = simulate(self.batch, self.err, body=moved)
        self.assertTrue(any("reminder is not the first" in p for p in hint_problems(printed, logged, "args", [self.lines[0], self.lines[1]])))

    def test_a_third_quoted_line_is_red(self):
        body = sub_body(self.batch)
        loop = next(ln for ln in body if "for /f" in ln and "error: " in ln)
        extra = loop.replace("HP_AH_E", "HP_AH_X")
        body = body[:body.index(loop) + 1] + [extra] + body[body.index(loop) + 1:]
        printed, logged = simulate(self.batch, self.err, body=body)
        self.assertTrue(hint_problems(printed, logged, "args", [self.lines[0], self.lines[1]]))

    def test_a_quoted_line_sent_through_a_variable_is_refused_by_the_replay(self):
        bad = self.mutate('echo    %%L)', 'echo    %%L %HP_AH_LINE%)')
        with self.assertRaises(AssertionError):
            simulate(bad, self.err)

    def test_a_hint_that_reads_past_a_traceback_is_red(self):
        bad = self.mutate('/c:"Traceback (most recent call last):" "~run.err.txt"', '/c:"No such line" "~run.err.txt"')
        printed, logged = simulate(bad, real_stderr(VALUE_ERROR), out_text="Usage: x\n")
        self.assertTrue(hint_problems(printed, logged, None, []))

    def test_a_dropped_caller_is_red(self):
        bad = self.batch.replace(CALL + "\n", "", 1)
        self.assertNotEqual(bad.count(CALL), 2)

    def test_a_forbidden_line_is_seen(self):
        self.assertTrue(any(re.search(p, 'call :run_failfast_probe interpreter') for p in FORBIDDEN))
        self.assertTrue(any(re.search(p, '"%HP_PY%" "%HP_ENTRY%"') for p in FORBIDDEN))


class ScriptWorkflowRegistry(unittest.TestCase):
    """The Windows row is written, run, uploaded, registered and traced to the shall."""

    def test_the_script_writes_the_row_with_the_shall_tag_at_every_site(self):
        text = norm(SCRIPT.read_text(encoding="utf-8"))
        ids = re.findall(r"\bid\s*=\s*'([^']+)'", text)
        self.assertTrue(ids and set(ids) == {ROW_ID}, ids)
        tags = re.findall(r"\breq\s*=\s*'([^']+)'", text)
        self.assertEqual(len(tags), len(ids))
        self.assertEqual(set(tags), {ROW_TAG})
        self.assertTrue(text.startswith("# ASCII only"))
        text.encode("ascii")

    def test_the_script_runs_the_seven_programs(self):
        text = SCRIPT.read_text(encoding="utf-8")
        for needle in ("argparse", "input(", "sys.exit(3)", "SETUP COMPLETE -- WITH A CAVEAT", "< nul", "sys.argv[1]",
                       "xlrd.open_workbook", "Excel xlsx file", "xlrd", "Usage: convert <input_file.json>"):
            self.assertIn(needle, text)

    def test_a_no_exe_case_reaches_the_no_exe_briefing(self):
        # REQ-016.11: the no-EXE caller is shown by a run that has no EXE (both builds forced to fail) and a failing program.
        text = SCRIPT.read_text(encoding="utf-8")
        self.assertRegex(text, r"(?m)^\s*noexe\s*=")
        for needle in ("HP_TEST_FORCE_PYINSTALLER_FAIL", "HP_TEST_FORCE_NUITKA_FAIL",
                       "NO STANDALONE .EXE -- AND WE CAN'T CONFIRM YOUR CODE RAN CLEANLY"):
            self.assertIn(needle, text)

    def test_the_printed_case_drops_a_file_on_the_exe(self):
        # REQ-016.22: the advice is tried, not only printed: the EXE is started with a file and must write its result.
        text = SCRIPT.read_text(encoding="utf-8")
        for needle in ("orders.json", "orders.txt", "drop the file onto dist"):
            self.assertIn(needle, text)

    def test_every_case_counts_the_starts_of_its_program(self):
        # REQ-016.12: each program writes a line to a ledger first, and every case needs exactly one start.
        text = SCRIPT.read_text(encoding="utf-8")
        self.assertIn("~ah_starts.txt", text)
        self.assertRegex(text, r"\$Starts\s+-ne\s+1")

    def test_a_contract_uv_step_runs_the_script(self):
        wf = WORKFLOW.read_text(encoding="utf-8")
        blocks = re.split(r"\n\s*- name: ", wf)
        hit = [b for b in blocks if "tests\\selfapps_args_hint.ps1" in b]
        self.assertEqual(len(hit), 1, "exactly one step runs tests\\selfapps_args_hint.ps1")
        self.assertIn(STEP_IF, hit[0])

    def test_the_work_files_are_uploaded(self):
        self.assertIn(UPLOAD, WORKFLOW.read_text(encoding="utf-8"))

    def test_the_row_is_registered(self):
        self.assertIn("\n" + ROW_ID + "\n", REGISTRY.read_text(encoding="utf-8"))

    def test_the_readme_has_the_twelve_shalls(self):
        readme = README.read_text(encoding="utf-8")
        verbs = ("shall", "shall", "shall not", "shall not", "shall", "shall", "shall", "shall", "shall not", "shall",
                 "shall", "shall")
        self.assertEqual(len(SHALLS), len(verbs))  # zip would skip a shall without a verb
        for sid, verb in zip(SHALLS, verbs):
            self.assertRegex(readme, r"(?m)^- \*\*" + re.escape(sid) + r"\*\* \[minor\] The bootstrapper \*\*" + verb + r"\*\*[ ,]")


if __name__ == "__main__":
    unittest.main()
