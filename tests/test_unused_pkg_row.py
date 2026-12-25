"""Tests for the row of README REQ-007.12, Item 131: self.collect.unused.

README REQ-007.12 says a curated package (sklearn, matplotlib, scipy, plotly) is collected into the EXE only when the program uses it
and the interpreter has it installed, so an unused library never enters the build. Until Item 131 the shall was a unit-only entry:
tests/test_collect_submodules.py (GatingMatrix) proves the double gate on the helper's own output, and no row ever looked into an EXE.

tests/selfapps_unused_pkg.ps1 closes that on Windows (contract-uv lane, gating from its first run). It bootstraps, through the real
default path of run_setup.bat, a program that uses the standard library only, in a folder whose requirements.txt names plotly, so the
package is installed and never imported. It requires, each from something the product wrote or the EXE printed:
  * the listing of the contents of the EXE (PyInstaller's archive viewer, read recursively) names no module of the package,
  * the setup log shows no pre-build --collect-submodules for the package,
  * the EXE, started by the row, reports that it cannot load the package,
  * and a control EXE of the same program, built by hand with --collect-submodules=plotly, names the package more than a hundred
    times and loads it, so a listing that cannot see the package would not pass the first three by accident.

What this file holds, and why:
  * The script's judging functions run through a real pwsh in strict mode on synthetic runs shaped after real listings (PyInstaller
    6.22.3, plotly 7.2.0, CPython 3.13: 124 entries without the flag, 1831 with it) and real console text, one case for each
    comparison, so a judge that could not go red is found here and not by a green Windows run that proved nothing.
  * One mutation case for each comparison and each rule: a copy of the script with that one comparison removed or loosened must change
    the verdict of the case built for it. Each is its own test, so a failure names the comparison.
  * The program of the row is run by a real Python with the package present and absent, so what it prints is what the judges read.
  * The script read as text: the row id and its tag at all three sites, the package, the program, the control's command line, the
    launch variables, the closed standard input, every wait bounded, the judge calls matching the functions, the verdict, the ending.
  * The batch lines the row assumes (the interpreter line, the pre-build log line, the environment-name derivation, the skip hooks),
    the curated list, the workflow step and its upload patterns, the registry line and the shall list.

ASCII only.
"""

import ast
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from judge_support import PWSH, case, lines_of, live_bat, mutate, norm, registry_ids, run_cases, step_block  # noqa: E402

REPO = Path(__file__).resolve().parent.parent
SCRIPT = REPO / "tests" / "selfapps_unused_pkg.ps1"
SHALL_TRACE = REPO / "tests" / "test_req_shall_trace.py"
BATCH = REPO / "run_setup.bat"
WORKFLOW = REPO / ".github" / "workflows" / "batch-check.yml"
REGISTRY = REPO / "docs" / "agent-ndjson.md"
COLLECT = REPO / "tools" / "collect_submodules.py"

ROW = "self.collect.unused"
TAG = "REQ-007.12"
PACKAGE = "plotly"
FOLDER = "~selftest_unused"
CONTROL_NAME = "unusedctl"
JUDGES = [
    "Get-InterpreterPath",
    "Get-ListingFacts",
    "Test-PackageFrozen",
    "Get-UnusedProblems",
    "Get-ControlProblems",
    "Get-Excerpt",
]
UPLOADED = [
    "~unused_console.log",
    "~setup.log",
    "~dependency_installed.txt",
    "requirements.txt",
    "~unused_default_listing.txt",
    "~unused_default_listing.err.txt",
    "~unused_exe.out.txt",
    "~unused_exe.err.txt",
    "~unused_control_build.log",
    "~unused_control_build.err.txt",
    "~unused_control_listing.txt",
    "~unused_control_listing.err.txt",
    "~unused_control_exe.out.txt",
    "~unused_control_exe.err.txt",
]
# What the program of the row must contain, piece by piece (the here-string of the script is the one copy).
PROGRAM_PARTS = [
    '"".join(("plot", "ly"))',
    "importlib.util.find_spec",
    'getattr(sys, "frozen", False)',
    "json.dumps([1, 2])",
    "UNUSED_APP_RAN",
    "UNUSED_PROBE",
    'present("json")',
]
LAUNCH_ONES = {"HP_SKIP_PIPREQS", "HP_SKIP_AUTOPEP_DISCOVERY", "HP_SKIP_NIVISA"}
LAUNCH_CLEARED = {
    "HP_SKIP_ENTRY_SMOKE",
    "HP_SKIP_EXE_SMOKERUN",
    "HP_TEST_FORCE_EMIT_FAIL",
    "HP_TEST_REPAIR_ANSWER",
    "HP_TEST_LASTCHANCE_ANSWER",
    "HP_TEST_CHECKPOINT_ANSWER",
    "HP_TEST_RTM_ANSWER",
    "HP_PVW_KNOWN_IDEMPOTENT",
    "PVW_BUILDER",
    "PVW_PROVIDER",
}
ROW_KEYS = ["problems", "packageLines", "controlPackageLines", "setupCollectLine", "exeOutput", "controlOutput"]
# The workflow side: the step's own condition, the line that runs the script and the step whose path list uploads the files.
STEP_IF = "if: ${{ !cancelled() && matrix.mode == 'contract-uv' }}"
RUN_LINE = "& tests\\selfapps_unused_pkg.ps1"
UPLOAD_STEP = "      - name: Upload test logs"


def lf(text):
    return text.replace("\r\n", "\n")


def crlf(text):
    return lf(text).replace("\n", "\r\n")


def derive_env_name(folder):
    """The name run_setup.bat derives from the program folder (the for /f line that builds the environment name)."""
    s = folder.replace("&", "and")
    s = re.sub(r"[^A-Za-z0-9_-]", "_", s)
    s = re.sub(r"^-+", "_", s)
    if len(s) > 64:
        s = s[:64].rstrip("_-")
    return s


# ---------------------------------------------------------------------------------------------------------------------------
# Fixtures shaped after real runs. PYZ is the real PYZ section of PyInstaller 6.22.3 on CPython 3.13 for the program of the row
# (112 modules of the standard library and no more); the listings are what the archive viewer prints with -l -r -b.
# ---------------------------------------------------------------------------------------------------------------------------
PYZ = """
    __future__ _colorize _compat_pickle _compression _opcode_metadata _py_abc _pydatetime _pydecimal
    _strptime _threading_local argparse ast base64 bisect bz2 calendar contextlib contextvars copy csv
    dataclasses datetime decimal dis email email._encoded_words email._header_value_parser
    email._parseaddr email._policybase email.base64mime email.charset email.contentmanager
    email.encoders email.errors email.feedparser email.generator email.header email.headerregistry
    email.iterators email.message email.parser email.policy email.quoprimime email.utils fnmatch
    fractions getopt gettext glob gzip hashlib importlib importlib._abc importlib._bootstrap
    importlib._bootstrap_external importlib.abc importlib.machinery importlib.metadata
    importlib.metadata._adapters importlib.metadata._collections importlib.metadata._functools
    importlib.metadata._itertools importlib.metadata._meta importlib.metadata._text importlib.readers
    importlib.resources importlib.resources._adapters importlib.resources._common
    importlib.resources._functional importlib.resources._itertools importlib.resources.abc
    importlib.resources.readers importlib.util inspect ipaddress json json.decoder json.encoder
    json.scanner logging lzma numbers opcode pathlib pathlib._abc pathlib._local pickle pprint
    py_compile quopri random selectors shutil signal socket statistics string stringprep subprocess
    tarfile tempfile textwrap threading token tokenize tracemalloc typing urllib urllib.parse zipfile
    zipfile._path zipfile._path.glob
""".split()

CARCHIVE = [
    "struct",
    "pyimod01_archive",
    "pyimod02_importers",
    "pyimod03_ctypes",
    "pyiboot01_bootstrap",
    "pyi_rth_inspect",
    "app",
    "libpython3.13.so.1.0",
    "python3.13/lib-dynload/zlib.cpython-313-x86_64-linux-gnu.so",
    "base_library.zip",
    "PYZ.pyz",
]
DIST_INFO = [
    "plotly-7.2.0.dist-info/" + n
    for n in ("INSTALLER", "METADATA", "RECORD", "REQUESTED", "WHEEL", "entry_points.txt", "licenses/LICENSE.txt")
]
DATASETS = ["plotly/package_data/datasets/%s.csv.gz" % n for n in ("carshare", "gapminder", "iris", "tips", "wind")]
PLOTLY_PYZ = ["plotly", "plotly.graph_objs", "_plotly_utils", "_plotly_utils.basevalidators"] + [
    "plotly.graph_objs._trace%03d" % i for i in range(150)
]
CONTROL_CARCHIVE = CARCHIVE[:6] + ["pyi_rth_pkgutil"] + CARCHIVE[6:-1] + DIST_INFO + DATASETS + [CARCHIVE[-1]]


def listing(name, carchive, pyz, eol="\n"):
    rows = ["Options in '%s' (PKG/CArchive):" % name, " pyi-contents-directory _internal", "Contents of '%s' (PKG/CArchive):" % name]
    rows += [" " + n for n in carchive]
    rows += ["", "Contents of 'PYZ.pyz' (PYZ):"]
    rows += [" " + n for n in pyz]
    return eol.join(rows) + eol


DEFAULT_LISTING = listing("_selftest_unused", CARCHIVE, PYZ)
CONTROL_LISTING = listing("unusedctl", CONTROL_CARCHIVE, sorted(PYZ + PLOTLY_PYZ))

STAMP = "12/11/2026  9:00:%02d.00 "
APP_OUT = "UNUSED_APP_RAN frozen=True items=[1, 2]\r\n"
PROBE_ABSENT = "UNUSED_PROBE stdlib=True unused=False\r\n"
PROBE_PRESENT = "UNUSED_PROBE stdlib=True unused=True\r\n"
EXE_OUT = APP_OUT + PROBE_ABSENT
CTL_OUT = APP_OUT + PROBE_PRESENT
SETUP_OK = (STAMP % 0) + "[INFO] Python file count: 1\r\n"


def collect_line(flags):
    return (STAMP % 1) + "[INFO] Pre-build collect-submodules:" + flags + " -- PyInstaller options for the standalone EXE\r\n"


COLLECT_REAL = SETUP_OK + collect_line("--collect-submodules=matplotlib --collect-submodules=plotly")
COLLECT_EXPRESS = SETUP_OK + collect_line("--collect-submodules=plotly.express")
COLLECT_END = SETUP_OK + (STAMP % 1) + "[INFO] Pre-build collect-submodules:--collect-submodules=plotly"
COLLECT_PREFIX = SETUP_OK + collect_line("--collect-submodules=plotly_express")
COLLECT_OTHER = SETUP_OK + collect_line("--collect-submodules=matplotlib")
OTHER_LINE_FLAG = (STAMP % 2) + "[INFO] PyInstaller command: --collect-submodules=plotly\r\n"


def real_collect_line():
    """The log line of run_setup.bat for the pre-build flags, as the setup log holds it when the package is collected."""
    for ln in live_bat(lines_of(BATCH.read_text(encoding="utf-8", errors="replace"))):
        m = re.search(r'call :log "(\[INFO\] Pre-build collect-submodules:[^"]*)"', ln)
        if m:
            return (STAMP % 1) + m.group(1).replace("%HP_PYI_COLLECT%", "--collect-submodules=" + PACKAGE) + "\r\n"
    return None


REAL_LINE = real_collect_line()

UNUSED_GOOD = dict(
    Finished=True,
    BootstrapExit=0,
    StatusState="ok",
    ExeExists=True,
    Installed=True,
    ListingRan=True,
    Entries=124,
    HasJson=True,
    PackageLines=0,
    SetupLog=SETUP_OK,
    ExeFinished=True,
    ExeOut=EXE_OUT,
    Package=PACKAGE,
)
CONTROL_GOOD = dict(Built=True, ListingRan=True, PackageLines=1522, ExeFinished=True, ExeOut=CTL_OUT, Package=PACKAGE)

EVERYTHING_ELSE_BAD = dict(
    ExeExists=False, Installed=False, ListingRan=False, Entries=0, HasJson=False, SetupLog=COLLECT_REAL, ExeFinished=False, ExeOut=""
)

# (name, overrides of UNUSED_GOOD, number of problems, words each of which some problem holds)
UNUSED_TABLE = [
    ("good", {}, 0, ()),
    ("good_lf_only", dict(ExeOut=lf(EXE_OUT), SetupLog=lf(SETUP_OK)), 0, ()),
    ("entries_40", dict(Entries=40), 0, ()),
    ("not_finished", dict(Finished=False), 1, ("did not finish within the time limit",)),
    (
        "not_finished_everything_else_bad",
        dict(EVERYTHING_ELSE_BAD, Finished=False, BootstrapExit=1, StatusState="error"),
        1,
        ("did not finish within the time limit",),
    ),
    ("exit_nonzero", dict(BootstrapExit=1), 1, ("exit code 1, not 0",)),
    ("status_error", dict(StatusState="error"), 1, ('state "error"', 'not "ok"')),
    ("status_missing", dict(StatusState=""), 1, ('state ""',)),
    ("no_exe", dict(ExeExists=False), 1, ("nothing to look into",)),
    ("no_exe_everything_else_bad", dict(EVERYTHING_ELSE_BAD), 1, ("nothing to look into",)),
    (
        "bootstrap_failed_no_exe",
        dict(BootstrapExit=1, StatusState="error", ExeExists=False),
        3,
        ("exit code 1", 'state "error"', "nothing to look into"),
    ),
    ("not_installed", dict(Installed=False), 1, ("does not list plotly", "premise")),
    ("listing_not_run", dict(ListingRan=False, Entries=0, HasJson=False, PackageLines=0), 1, ("did not run",)),
    ("entries_39", dict(Entries=39), 1, ("only 39 entries",)),
    ("no_json", dict(HasJson=False), 1, ("does not hold json",)),
    ("package_in_exe_many", dict(PackageLines=1522), 1, ("carries plotly", "1522 lines")),
    ("package_in_exe_one", dict(PackageLines=1), 1, ("carries plotly", "1 lines")),
    ("log_real_flag", dict(SetupLog=COLLECT_REAL), 1, ("pre-build step collecting plotly", "--collect-submodules=plotly")),
    (
        "log_real_line_of_the_batch",
        dict(SetupLog=SETUP_OK + (REAL_LINE or COLLECT_REAL)),
        1,
        ("pre-build step collecting plotly", "--collect-submodules=plotly"),
    ),
    ("log_express", dict(SetupLog=COLLECT_EXPRESS), 1, ("pre-build step collecting plotly",)),
    ("log_end_of_line", dict(SetupLog=COLLECT_END), 1, ("pre-build step collecting plotly",)),
    ("log_other_package_prefix", dict(SetupLog=COLLECT_PREFIX), 0, ()),
    ("log_matplotlib_only", dict(SetupLog=COLLECT_OTHER), 0, ()),
    ("log_flag_on_other_line", dict(SetupLog=SETUP_OK + OTHER_LINE_FLAG), 0, ()),
    ("log_flag_on_next_line", dict(SetupLog=COLLECT_OTHER + OTHER_LINE_FLAG), 0, ()),
    (
        "exe_not_finished",
        dict(ExeFinished=False, ExeOut=""),
        3,
        ("the EXE, started by the row", "frozen program", "got: no UNUSED_PROBE line"),
    ),
    ("exe_unfinished_isolated", dict(ExeFinished=False), 1, ("the EXE, started by the row",)),
    ("app_line_missing", dict(ExeOut=PROBE_ABSENT), 1, ("frozen program",)),
    ("not_frozen", dict(ExeOut="UNUSED_APP_RAN frozen=False items=[1, 2]\r\n" + PROBE_ABSENT), 1, ("frozen program",)),
    ("app_line_json_missing", dict(ExeOut="UNUSED_APP_RAN frozen=True items=None\r\n" + PROBE_ABSENT), 1, ("frozen program",)),
    (
        "probe_unused_true",
        dict(ExeOut=APP_OUT + PROBE_PRESENT),
        1,
        ("cannot load plotly", "got: UNUSED_PROBE stdlib=True unused=True"),
    ),
    (
        "probe_stdlib_false",
        dict(ExeOut=APP_OUT + "UNUSED_PROBE stdlib=False unused=False\r\n"),
        1,
        ("got: UNUSED_PROBE stdlib=False unused=False",),
    ),
    ("probe_missing", dict(ExeOut=APP_OUT), 1, ("got: no UNUSED_PROBE line",)),
    (
        "all_wrong",
        dict(
            BootstrapExit=1,
            StatusState="error",
            Installed=False,
            Entries=3,
            HasJson=False,
            PackageLines=7,
            SetupLog=COLLECT_REAL,
            ExeFinished=False,
            ExeOut="",
        ),
        10,
        ("exit code 1", 'state "error"', "does not list plotly", "only 3 entries", "does not hold json", "carries plotly"),
    ),
]

# (name, overrides of CONTROL_GOOD, number of problems, words)
CONTROL_TABLE = [
    ("control_good", {}, 0, ()),
    ("control_good_lf_only", dict(ExeOut=lf(CTL_OUT)), 0, ()),
    ("control_few_100", dict(PackageLines=100), 0, ()),
    ("control_not_built", dict(Built=False), 1, ("was not produced",)),
    (
        "control_not_built_everything_else_bad",
        dict(Built=False, ListingRan=False, PackageLines=0, ExeFinished=False, ExeOut=""),
        1,
        ("was not produced",),
    ),
    ("control_listing_not_run", dict(ListingRan=False, PackageLines=0), 1, ("did not run",)),
    ("control_few_99", dict(PackageLines=99), 1, ("names plotly only 99 times",)),
    ("control_not_finished", dict(ExeFinished=False, ExeOut=""), 2, ("control EXE did not finish", "did not load plotly")),
    ("control_unfinished_isolated", dict(ExeFinished=False), 1, ("control EXE did not finish",)),
    ("control_cannot_load", dict(ExeOut=APP_OUT + PROBE_ABSENT), 1, ("did not load plotly",)),
    ("control_stdlib_false", dict(ExeOut=APP_OUT + "UNUSED_PROBE stdlib=False unused=True\r\n"), 1, ("did not load plotly",)),
    ("control_all_wrong", dict(PackageLines=3, ExeFinished=False, ExeOut=""), 3, ("only 3 times", "did not finish", "did not load")),
]

PY1 = r"C:\work\.uv_env\Scripts\python.exe"
PY2 = r"C:\Users\Public\Documents\Miniconda3\envs\x\python.exe"
PY_SPACES = r"C:\Program Files\x y\python.exe"
FALLBACK = r"C:\fallback\python.exe"

# (name, console, fallback, the one path expected)
INTERP_TABLE = [
    ("interp_single", "setup started\r\nInterpreter: " + PY1 + "\r\nmore\r\n", FALLBACK, PY1),
    ("interp_last_wins", "Interpreter: " + PY1 + "\r\nInterpreter: " + PY2 + "\r\n", FALLBACK, PY2),
    ("interp_fallback", "nothing here\r\n", FALLBACK, FALLBACK),
    ("interp_trim", "Interpreter: " + PY_SPACES + "  \r\n", FALLBACK, PY_SPACES),
    ("interp_timestamped", "12/11/2026  9:00:00.12 [INFO] Interpreter: " + PY1 + "\r\n", FALLBACK, FALLBACK),
    ("interp_empty_line", "Interpreter: \r\n", FALLBACK, FALLBACK),
    ("interp_no_space", "Interpreter:\r\n", FALLBACK, FALLBACK),
    ("interp_empty_last_keeps_earlier", "Interpreter: " + PY1 + "\r\nInterpreter: \r\n", FALLBACK, PY1),
    ("interp_lf_only", "Interpreter: " + PY1 + "\nmore\n", FALLBACK, PY1),
    ("interp_both_empty", "", "", ""),
]

# (name, a pip freeze, whether the package is frozen)
FROZEN_TABLE = [
    ("frozen_plain", "plotly==6.0.0", True),
    ("frozen_uppercase", "Plotly==6.0.0", True),
    ("frozen_dash", "plotly-express==0.4.1", False),
    ("frozen_at", "plotly @ file:///tmp/plotly", True),
    ("frozen_xplotly", "xplotly==1.0", False),
    ("frozen_empty", "", False),
    ("frozen_bare", "plotly", False),
    ("frozen_second_line", "numpy==2.0.0\r\nplotly==6.0.0", True),
    ("frozen_space", "plotly ==6.0.0", True),
]

HEADER_CASE = "Options in 'Plotly_Tool' (PKG/CArchive):\n pyi-contents-directory _internal\nContents of 'Plotly_Tool' (PKG/CArchive):\n json\n"
SAMPLE_LINES = "".join(" plotly.m%d\n" % i for i in range(8))

# (name, listing, package, the facts expected)
FACTS_TABLE = [
    ("facts_default", DEFAULT_LISTING, PACKAGE, dict(Entries=124, HasJson=True, PackageLines=0, Sample=[])),
    ("facts_default_crlf", lf(DEFAULT_LISTING).replace("\n", "\r\n"), PACKAGE, dict(Entries=124, HasJson=True, PackageLines=0, Sample=[])),
    (
        "facts_control",
        CONTROL_LISTING,
        PACKAGE,
        dict(Entries=291, HasJson=True, PackageLines=166, Sample=[" " + d for d in DIST_INFO[:5]]),
    ),
    (
        "facts_header_case",
        HEADER_CASE,
        PACKAGE,
        dict(
            Entries=2,
            HasJson=True,
            PackageLines=2,
            Sample=["Options in 'Plotly_Tool' (PKG/CArchive):", "Contents of 'Plotly_Tool' (PKG/CArchive):"],
        ),
    ),
    ("facts_jsonschema", " jsonschema\n json.decoder\n", PACKAGE, dict(Entries=2, HasJson=False, PackageLines=0, Sample=[])),
    ("facts_two_spaces", "  json\n   plotly\n", PACKAGE, dict(Entries=0, HasJson=False, PackageLines=1, Sample=["   plotly"])),
    ("facts_empty", "", PACKAGE, dict(Entries=0, HasJson=False, PackageLines=0, Sample=[])),
    ("facts_empty_package", DEFAULT_LISTING, "", dict(Entries=124, HasJson=True, PackageLines=0, Sample=[])),
    (
        "facts_non_ascii",
        " plotly caf\u00e9 \u201cq\u201d\n json\n",
        PACKAGE,
        dict(Entries=2, HasJson=True, PackageLines=1, Sample=[" plotly caf? ?q?"]),
    ),
    (
        "facts_sample_cut",
        SAMPLE_LINES,
        PACKAGE,
        dict(Entries=8, HasJson=False, PackageLines=8, Sample=[" plotly.m%d" % i for i in range(5)]),
    ),
]

FIFTY = "".join("line%02d\r\n" % i for i in range(50))

# (name, text, number of lines asked for or None, the lines expected)
EXCERPT_TABLE = [
    ("excerpt_default_last_40", FIFTY, None, ["line%02d" % i for i in range(10, 50)]),
    ("excerpt_three", FIFTY, 3, ["line47", "line48", "line49"]),
    ("excerpt_empty", "", None, [""]),
    ("excerpt_trailing_newlines", "a\r\nb\r\n\r\n\r\n", None, ["a", "b"]),
    ("excerpt_ascii", "caf\u00e9 \u201cq\u201d", None, ["caf? ?q?"]),
    ("excerpt_single", "only", None, ["only"]),
]


# ---------------------------------------------------------------------------------------------------------------------------
# The program of the row, run by a real Python (the script's here-string is the one copy of it).
# ---------------------------------------------------------------------------------------------------------------------------
PROGRAM_DRIVER = "\n".join(
    [
        "import importlib.machinery",
        "import runpy",
        "import sys",
        "import types",
        "",
        "mode, path = sys.argv[1], sys.argv[2]",
        'if mode != "notfrozen":',
        "    sys.frozen = True",
        'if mode == "present":',
        '    mod = types.ModuleType("plotly")',
        '    mod.__spec__ = importlib.machinery.ModuleSpec("plotly", None)',
        '    sys.modules["plotly"] = mod',
        "else:",
        '    sys.modules["plotly"] = None',
        'runpy.run_path(path, run_name="__main__")',
        "",
    ]
)
_PROGRAM = {}


def program_source():
    t = norm(SCRIPT.read_text(encoding="utf-8"))
    m = re.search(r"\$appCode = @'\n(.*?)\n'@", t, re.S)
    assert m, "the here-string $appCode was not found in " + str(SCRIPT)
    return m.group(1) + "\n"


def program_output(mode):
    """What the program prints with the package absent, present, or absent in a program that is not frozen (LF line ends)."""
    if mode not in _PROGRAM:
        with tempfile.TemporaryDirectory() as d:
            app = Path(d) / "app.py"
            driver = Path(d) / "driver.py"
            app.write_bytes(program_source().encode("ascii"))
            driver.write_bytes(PROGRAM_DRIVER.encode("ascii"))
            r = subprocess.run([sys.executable, "-I", str(driver), mode, str(app)], capture_output=True, text=True, timeout=60)
        assert r.returncode == 0, "the program of the row failed in mode %s: %s" % (mode, r.stderr)
        _PROGRAM[mode] = lf(r.stdout)
    return _PROGRAM[mode]


def unused(name, **over):
    return case(name, "Get-UnusedProblems", **dict(UNUSED_GOOD, **over))


def control(name, **over):
    return case(name, "Get-ControlProblems", **dict(CONTROL_GOOD, **over))


def program_cases():
    absent = crlf(program_output("absent"))
    present = crlf(program_output("present"))
    notfrozen = crlf(program_output("notfrozen"))
    return [
        unused("real_absent_is_clean", ExeOut=absent),
        control("real_present_is_clean_as_control", ExeOut=present),
        unused("real_present_flagged_as_unused", ExeOut=present),
        control("real_absent_flagged_as_control", ExeOut=absent),
        unused("real_notfrozen_flagged", ExeOut=notfrozen),
    ]


def all_cases():
    cases = [unused(n, **o) for n, o, _c, _w in UNUSED_TABLE]
    cases += [control(n, **o) for n, o, _c, _w in CONTROL_TABLE]
    cases += [case(n, "Get-InterpreterPath", Console=c, Fallback=f) for n, c, f, _e in INTERP_TABLE]
    cases += [case(n, "Test-PackageFrozen", Freeze=f, Package=PACKAGE) for n, f, _e in FROZEN_TABLE]
    cases += [case(n, "Get-ListingFacts", Listing=li, Package=p) for n, li, p, _e in FACTS_TABLE]
    for n, text, lines, _e in EXCERPT_TABLE:
        cases.append(case(n, "Get-Excerpt", Text=text) if lines is None else case(n, "Get-Excerpt", Text=text, Lines=lines))
    cases += program_cases()
    return cases


_BASE = {}


def base_results():
    """One pwsh run of every case against the real script; shared by the two classes that need it."""
    if not _BASE:
        with tempfile.TemporaryDirectory() as d:
            _BASE.update(run_cases(SCRIPT, JUDGES, all_cases(), d))
    return _BASE


# ---------------------------------------------------------------------------------------------------------------------------
# The script read as text.
# ---------------------------------------------------------------------------------------------------------------------------
def function_text(t, name):
    m = re.search(r"(?m)^function %s \{\n(.*?)\n^\}" % re.escape(name), t, re.S)
    return m.group(1) if m else ""


def param_names(t, fn):
    m = re.search(r"(?m)^function %s \{\n    param\((.*)\)\n" % re.escape(fn), t)
    return re.findall(r"\$([A-Za-z]+)", m.group(1)) if m else []


def call_arguments(t, prefix):
    found = [ln.strip() for ln in t.split("\n") if ln.strip().startswith(prefix)]
    if len(found) != 1:
        return None
    return sorted(re.findall(r"(?<=\s)-([A-Za-z]+)(?=\s)", found[0]))


def launch_table(t):
    m = re.search(r"\$vars = \[ordered\]@\{\n(.*?)\n\s*\}", function_text(t, "Invoke-Run"), re.S)
    if not m:
        return None
    return re.findall(r"([A-Z][A-Z0-9_]*) = '([^']*)'", m.group(1))


def script_problems(text):
    """What is wrong with the script as text, as a list of sentences (empty when it holds what the row needs)."""
    t = norm(text)
    out = []

    sites = re.findall(r"\bid\s*=\s*'" + re.escape(ROW) + r"'\s*[;\n]\s*req\s*=\s*'([^']*)'", t)
    if len(sites) != 3 or any(s != TAG for s in sites) or t.count("'" + ROW + "'") != 3:
        out.append(
            "the row id %s must be written at three sites (the skip, the missing bootstrapper and the verdict), each with the tag %s "
            "(tags found: %s)" % (ROW, TAG, ", ".join(sites) or "none")
        )

    m = re.search(r"(?m)^\$package = '([^']*)'", t)
    if not m or m.group(1) != PACKAGE:
        out.append("the package literal of the scenario must be %s, the curated package the row is about" % PACKAGE)

    pm = re.search(r"\$appCode = @'\n(.*?)\n'@", t, re.S)
    if not pm:
        out.append("the program here-string ($appCode) was not found")
    else:
        program = pm.group(1)
        if PACKAGE in program.lower():
            out.append("the program names the package in one piece, so a scan could see an import of it")
        for frag in PROGRAM_PARTS:
            if frag not in program:
                out.append("the program lacks %s" % frag)

    m = re.search(r"(?m)^\$dir = Join-Path \$here '([^']*)'", t)
    if not m or m.group(1) != FOLDER:
        out.append("the program folder must be %s" % FOLDER)
    m = re.search(r"(?m)^\$envName = '([^']*)'", t)
    if not m or m.group(1) != derive_env_name(FOLDER):
        out.append("the environment name must be %s, the name run_setup.bat derives from the folder %s" % (derive_env_name(FOLDER), FOLDER))

    if "--name " + CONTROL_NAME + " " not in t or t.count("-ExeFile '" + CONTROL_NAME + ".exe'") != 1:
        out.append("the control EXE name must be %s, in the build line and in the call that starts it" % CONTROL_NAME)

    control_text = function_text(t, "Invoke-Control")
    build = [ln for ln in control_text.split("\n") if "-m PyInstaller" in ln]
    if len(build) != 1 or "-y --onefile --clean --log-level WARN" not in build[0] or "--collect-submodules=' + $Package" not in build[0]:
        out.append("the control must be built by one line of Invoke-Control that passes -y --onefile --clean --log-level WARN and --collect-submodules for the package")

    if "-m PyInstaller.utils.cliutils.archive_viewer -l -r -b" not in function_text(t, "Get-ArchiveListing"):
        out.append("the listing must be PyInstaller's archive viewer read recursively with names only (-l -r -b)")

    table = launch_table(t)
    if table is None:
        out.append("the launch table ($vars) of Invoke-Run was not found")
    else:
        ones = {k for k, v in table if v == "1"}
        cleared = {k for k, v in table if v == ""}
        others = [k for k, v in table if v not in ("1", "")]
        if ones != LAUNCH_ONES or not LAUNCH_CLEARED <= cleared or others:
            out.append(
                "the launch table must set %s to 1 and clear %s (found set: %s, cleared: %s, other: %s)"
                % (sorted(LAUNCH_ONES), sorted(LAUNCH_CLEARED), sorted(ones), sorted(cleared), others)
            )

    if t.count('[void]$lines.Add("call run_setup.bat app.py > $logName 2>&1 < nul")') != 1:
        out.append("the bootstrap must be started with its standard input closed (2>&1 < nul), exactly once")

    calls = [ln for ln in t.split("\n") if "Invoke-Bounded -FilePath" in ln]
    if len(calls) != 4 or any("-TimeoutMs" not in ln for ln in calls):
        out.append("every start of a program (the listing twice, the control build, the control EXE and the EXE: four calls) must carry a time limit (-TimeoutMs)")
    if not re.search(r"(?m)^\$runTimeoutMs = 15 \* 60 \* 1000$", t):
        out.append("the bootstrap limit must be 15 minutes (the $runTimeoutMs line)")

    got = call_arguments(t, "$problems = @(Get-UnusedProblems")
    if got is None or got != sorted(param_names(t, "Get-UnusedProblems")):
        out.append("the arguments of Get-UnusedProblems at its one call must be exactly its parameters (call: %s, parameters: %s)" % (got, sorted(param_names(t, "Get-UnusedProblems"))))
    got = call_arguments(t, "$ctlProblems = @(Get-ControlProblems")
    if got is None or got != sorted(param_names(t, "Get-ControlProblems")):
        out.append("the arguments of Get-ControlProblems at its one call must be exactly its parameters (call: %s, parameters: %s)" % (got, sorted(param_names(t, "Get-ControlProblems"))))

    once = [
        "$ctl = Invoke-Control -Python $python -Dir $dir -AppText $appCode -Package $package -ExeFile '" + CONTROL_NAME + ".exe'",
        "$python = Get-InterpreterPath -Console $run.Console -Fallback (Join-Path $dir '.uv_env\\Scripts\\python.exe')",
    ]
    for line in once:
        if t.count(line) != 1:
            out.append("the script must hold exactly one of this line: " + line)
    if t.count("$allProblems = @($problems) + @($ctlProblems)") != 1 or t.count("$pass = ($allProblems.Count -eq 0)") != 1:
        out.append("the verdict must be $pass = ($allProblems.Count -eq 0) over the problems of both EXEs")
    if t.count("Set-Content -LiteralPath (Join-Path $dir 'requirements.txt') -Value $package -Encoding ASCII") != 1:
        out.append("requirements.txt of the program folder must name the package and nothing else, written once")

    last = t[t.rindex("Write-NdjsonRow ([ordered]@{") :]
    for key in ROW_KEYS:
        if not re.search(r"\b%s\s*=" % key, last):
            out.append("the details of the row must hold %s" % key)

    if not t.rstrip("\n").endswith("if (-not $pass) { exit 1 }\nexit 0"):
        out.append("the script must end with its own exit codes (exit 1 for a red row, exit 0)")
    return out


def bytes_problems(raw):
    out = []
    if any(b > 126 for b in raw):
        out.append("a byte above 126 (the file must be ASCII)")
    if any(b < 32 and b not in (9, 10, 13) for b in raw):
        out.append("a control character other than tab, line feed and carriage return")
    if re.search(rb"(?<!\r)\n", raw) or re.search(rb"\r(?!\n)", raw):
        out.append("a line end that is not CR LF")
    return out


def shall_list_problems(text):
    if re.search(r'(?m)^\s*"REQ-007\.12":', text):
        return ["UNTRACED_SHALLS still lists REQ-007.12, which the row %s now names" % ROW]
    return []


def upload_paths(text):
    """The lines of the `path: |` list of the one step named "Upload test logs", stripped, or None when the step or its list is missing.

    The list is read from that step only: a line of the same text anywhere else in the workflow (another step's list, a comment)
    uploads nothing from this lane's `test-logs` artifact, so it must not count (review of PR 556, finding 8).
    """
    lines = norm(text).split("\n")
    starts = [i for i, ln in enumerate(lines) if ln.rstrip() == UPLOAD_STEP]
    if len(starts) != 1:
        return None
    paths, inside = [], False
    for ln in lines[starts[0] + 1:]:
        if re.match(r"^      - name:", ln):
            break
        if not inside:
            inside = ln.strip() == "path: |"
            continue
        if not ln.strip():
            continue
        if not ln.startswith(" " * 12):
            break
        paths.append(ln.strip())
    return paths if inside else None


def workflow_problems(text):
    """What is wrong with the one step that runs the script and with the upload of the files it writes (empty: nothing)."""
    block = step_block(text, RUN_LINE)
    if block is None:
        return ["no step of batch-check.yml runs tests\\selfapps_unused_pkg.ps1"]
    found = []
    # step_block() ends a step at the next `- name:` line, so the comment above the next step is at the end of this one; it is the
    # next step's, and a word in it (continue-on-error is in many) must not be taken for a key of this step.
    lines = norm(block).split("\n")
    while lines and (not lines[-1].strip() or lines[-1].startswith("      #")):
        lines.pop()
    own = "\n".join(lines)
    # The step's own `if:` sits eight spaces in; a line inside the run block is further in and does not count. The whole line is
    # compared, because a substring test took `matrix.mode == 'contract-uv' && false` for a step that runs (review of PR 556,
    # finding 7), and a step with no `if:` at all runs on every lane.
    own_ifs = [ln.strip() for ln in lines if re.match(r"^ {8}if:", ln)]
    if own_ifs != [STEP_IF]:
        found.append("the step's own if: line is %r and not exactly %r" % (own_ifs, STEP_IF))
    if not re.search(r"(?m)^ {8}shell: pwsh\s*$", own):
        found.append("the step does not use shell: pwsh")
    if "continue-on-error" in own:
        found.append("the step has continue-on-error, so a red row could not hold a pull request")
    paths = upload_paths(text)
    if paths is None:
        found.append('batch-check.yml has no single step "Upload test logs" with a path list')
    else:
        for name in UPLOADED:
            line = "tests/%s/%s" % (FOLDER, name)
            if line not in paths:
                found.append("the path list of the Upload test logs step has no line %s" % line)
    return found


# One mutation per comparison of the judges: (label, the case built for it, the text to find exactly once, what replaces it).
MUTATIONS = [
    # Get-UnusedProblems
    ("finished_gate_dropped", "not_finished", "if (-not $Finished) { return @('the bootstrap did not finish within the time limit') }", "if ($false) { return @('the bootstrap did not finish within the time limit') }"),
    ("finished_gate_does_not_stop", "not_finished_everything_else_bad", "return @('the bootstrap did not finish within the time limit')", "[void]$out.Add('the bootstrap did not finish within the time limit')"),
    ("exit_code_ignored", "exit_nonzero", "if ($BootstrapExit -ne 0) {", "if ($false) {"),
    ("status_ignored", "status_error", "if ($StatusState -ne 'ok') {", "if ($false) {"),
    ("exe_missing_ignored", "no_exe", "if (-not $ExeExists) {", "if ($false) {"),
    ("exe_missing_does_not_stop", "no_exe_everything_else_bad", "there is nothing to look into')\n        return $out.ToArray()", "there is nothing to look into')"),
    ("freeze_ignored", "not_installed", "if (-not $Installed) {", "if ($false) {"),
    ("listing_ran_ignored", "listing_not_run", "if (-not $ListingRan) { [void]$out.Add('the listing of the contents of the EXE did not run", "if ($false) { [void]$out.Add('the listing of the contents of the EXE did not run"),
    ("entry_floor_ignored", "entries_39", "if ($ListingRan -and ($Entries -lt 40)) {", "if ($false) {"),
    ("json_marker_ignored", "no_json", "if ($ListingRan -and (-not $HasJson)) {", "if ($false) {"),
    ("package_lines_ignored", "package_in_exe_one", "if ($ListingRan -and ($PackageLines -gt 0)) {", "if ($false) {"),
    ("setup_log_ignored", "log_real_flag", "if ([regex]::IsMatch([string]$SetupLog,", "if ($false -and [regex]::IsMatch([string]$SetupLog,"),
    ("exe_finish_ignored", "exe_unfinished_isolated", "if (-not $ExeFinished) { [void]$out.Add('the EXE, started by the row, did not finish", "if ($false) { [void]$out.Add('the EXE, started by the row, did not finish"),
    ("app_line_ignored", "app_line_missing", r"if (-not [regex]::IsMatch([string]$ExeOut, '(?m)^UNUSED_APP_RAN frozen=True items=\[1, 2\]\s*$')) {", "if ($false) {"),
    ("probe_line_ignored", "probe_unused_true", r"if (-not [regex]::IsMatch([string]$ExeOut, '(?m)^UNUSED_PROBE stdlib=True unused=False\s*$')) {", "if ($false) {"),
    ("frozen_not_required", "not_frozen", r"'(?m)^UNUSED_APP_RAN frozen=True items=\[1, 2\]\s*$'", r"'(?m)^UNUSED_APP_RAN frozen=\w+ items=\[1, 2\]\s*$'"),
    ("json_dumps_not_required", "app_line_json_missing", r"frozen=True items=\[1, 2\]\s*$'", r"frozen=True items=.*$'"),
    ("stdlib_probe_not_required", "probe_stdlib_false", r"'(?m)^UNUSED_PROBE stdlib=True unused=False\s*$'", r"'(?m)^UNUSED_PROBE stdlib=\w+ unused=False\s*$'"),
    ("unused_probe_not_required", "probe_unused_true", r"'(?m)^UNUSED_PROBE stdlib=True unused=False\s*$'", r"'(?m)^UNUSED_PROBE stdlib=True unused=\w+\s*$'"),
    ("flag_prefix_unguarded", "log_other_package_prefix", " + '(?![A-Za-z0-9_])'", " + ''"),
    ("flag_on_next_line", "log_flag_on_next_line", r"'Pre-build collect-submodules:[^\r\n]*--collect-submodules='", r"'Pre-build collect-submodules:[\s\S]*--collect-submodules='"),
    ("flag_on_other_line", "log_flag_on_other_line", r"'Pre-build collect-submodules:[^\r\n]*--collect-submodules='", "'--collect-submodules='"),
    # Get-ControlProblems
    ("control_built_ignored", "control_not_built", "if (-not $Built) { return @((", "if ($false) { return @(("),
    ("control_built_does_not_stop", "control_not_built_everything_else_bad", "if (-not $Built) { return @((", "if (-not $Built) { [void]$out.Add(("),
    ("control_listing_ignored", "control_listing_not_run", "if (-not $ListingRan) { [void]$out.Add('the listing of the control EXE", "if ($false) { [void]$out.Add('the listing of the control EXE"),
    ("control_floor_ignored", "control_few_99", "if ($ListingRan -and ($PackageLines -lt 100)) {", "if ($false) {"),
    ("control_finish_ignored", "control_unfinished_isolated", "if (-not $ExeFinished) { [void]$out.Add('the control EXE did not finish", "if ($false) { [void]$out.Add('the control EXE did not finish"),
    ("control_probe_ignored", "control_cannot_load", r"if (-not [regex]::IsMatch([string]$ExeOut, '(?m)^UNUSED_PROBE stdlib=True unused=True\s*$')) {", "if ($false) {"),
    ("control_stdlib_not_required", "control_stdlib_false", r"'(?m)^UNUSED_PROBE stdlib=True unused=True\s*$'", r"'(?m)^UNUSED_PROBE stdlib=\w+ unused=True\s*$'"),
    ("control_unused_not_required", "control_cannot_load", r"'(?m)^UNUSED_PROBE stdlib=True unused=True\s*$'", r"'(?m)^UNUSED_PROBE stdlib=True unused=\w+\s*$'"),
    # Test-PackageFrozen
    ("frozen_suffix_dropped", "frozen_dash", r"[regex]::Escape($Package) + '(?:\s*==|\s*@)')", "[regex]::Escape($Package))"),
    ("frozen_start_unanchored", "frozen_xplotly", "'(?im)^'", "'(?im)'"),
    ("frozen_case_sensitive", "frozen_uppercase", "'(?im)^'", "'(?m)^'"),
    ("frozen_first_line_only", "frozen_second_line", "'(?im)^'", "'(?i)^'"),
    # Get-ListingFacts
    ("json_not_anchored", "facts_jsonschema", r"'^ json\s*$'", "'^ json'"),
    ("package_case_sensitive", "facts_header_case", "[System.StringComparison]::OrdinalIgnoreCase", "[System.StringComparison]::Ordinal"),
    ("empty_package_matches_everything", "facts_empty_package", "if ($Package -and ($l.IndexOf(", "if (($l.IndexOf("),
    ("sample_not_cut", "facts_sample_cut", "Select-Object -First 5 |", "Select-Object -First 50 |"),
    ("entries_any_indent", "facts_two_spaces", r"if ($l -match '^ \S') {", r"if ($l -match '^\s+\S') {"),
    # Get-InterpreterPath
    ("interpreter_first_wins", "interp_last_wins", "{ $found = [string]$m.Groups[1].Value }", "{ if (-not $found) { $found = [string]$m.Groups[1].Value } }"),
    ("interpreter_not_line_start", "interp_timestamped", r"'(?m)^Interpreter: (\S.*?)\s*$'", r"'(?m)Interpreter: (\S.*?)\s*$'"),
    ("interpreter_empty_accepted", "interp_empty_line", r"'(?m)^Interpreter: (\S.*?)\s*$'", r"'(?m)^Interpreter: (.+?)\s*$'"),
    ("interpreter_no_fallback", "interp_fallback", "return $Fallback", "return ''"),
    # Get-Excerpt
    ("excerpt_takes_first_lines", "excerpt_default_last_40", "Select-Object -Last $Lines", "Select-Object -First $Lines"),
    ("excerpt_keeps_trailing_blank_lines", "excerpt_trailing_newlines", r" -replace '[\r\n]+$', ''", ""),
]

# One mutation per rule of script_problems: (label, the text to find exactly once, what replaces it, a word of the finding).
SCRIPT_MUTATIONS = [
    ("tag_changed", "req     = 'REQ-007.12'", "req     = 'REQ-007.99'", "each with the tag"),
    ("package_changed", "$package = 'plotly'", "$package = 'plotlyx'", "package literal"),
    ("program_names_package", '"".join(("plot", "ly"))', '"plotly"', "names the package in one piece"),
    ("program_lacks_json_dumps", "json.dumps([1, 2])", "json.dumps([1])", "program lacks"),
    ("env_name_changed", "$envName = '_selftest_unused'", "$envName = '_selftest_other'", "environment name"),
    ("folder_changed", "$dir = Join-Path $here '~selftest_unused'", "$dir = Join-Path $here '~selftest_other'", "program folder"),
    ("control_name_disagrees", "-ExeFile 'unusedctl.exe'", "-ExeFile 'other.exe'", "control EXE name"),
    ("control_flag_dropped", "--log-level WARN --collect-submodules=' + $Package + ' --distpath \"'", "--log-level WARN --distpath \"'", "--collect-submodules"),
    ("viewer_flags_changed", "archive_viewer -l -r -b", "archive_viewer -l -b", "archive viewer"),
    ("nivisa_not_skipped", "HP_SKIP_NIVISA = '1'", "HP_SKIP_NIVISA = ''", "launch table"),
    ("builder_not_cleared", "PVW_BUILDER = ''; ", "", "launch table"),
    ("entry_smoke_skipped", "HP_SKIP_ENTRY_SMOKE = ''", "HP_SKIP_ENTRY_SMOKE = '1'", "launch table"),
    ("stdin_not_closed", '2>&1 < nul")', '2>&1")', "standard input"),
    ("no_time_limit", "-ErrFile $errFile -TimeoutMs (5 * 60 * 1000)", "-ErrFile $errFile", "time limit"),
    ("bootstrap_limit_changed", "$runTimeoutMs = 15 * 60 * 1000", "$runTimeoutMs = 150 * 60 * 1000", "bootstrap limit"),
    ("unused_judge_argument_renamed", "-HasJson ([bool]$facts.HasJson)", "-HasJsn ([bool]$facts.HasJson)", "arguments of Get-UnusedProblems"),
    ("control_judge_argument_renamed", "-PackageLines ([int]$ctl.PackageLines)", "-PackageLine ([int]$ctl.PackageLines)", "arguments of Get-ControlProblems"),
    ("pass_ignores_control", "$pass = ($allProblems.Count -eq 0)", "$pass = ($problems.Count -eq 0)", "verdict"),
    ("no_exit_code", "if (-not $pass) { exit 1 }", "", "end with its own exit codes"),
    ("requirements_not_the_package", "-Value $package -Encoding ASCII", "-Value 'numpy' -Encoding ASCII", "requirements.txt"),
    ("row_key_renamed", "controlPackageLines = $(if", "controlPackageLine = $(if", "must hold controlPackageLines"),
]


class FixtureShape(unittest.TestCase):
    """The synthetic listings are what the facts judge counts, by a count that shares no code with it."""

    def test_the_standard_library_listing_is_the_real_one(self):
        self.assertEqual(len(PYZ), 112)
        self.assertEqual(len(set(PYZ)), 112)
        self.assertTrue("json" in PYZ, "the standard library listing has no json")
        self.assertFalse([n for n in PYZ if PACKAGE in n.lower()], "a module of the standard library names the package")

    def test_the_default_listing_has_no_line_that_names_the_package(self):
        rows = DEFAULT_LISTING.split("\n")
        self.assertEqual(len([r for r in rows if re.match(r"^ \S", r)]), 124)
        self.assertEqual(len([r for r in rows if PACKAGE in r.lower()]), 0)
        self.assertTrue(" json" in rows, "the default listing has no json line")

    def test_the_control_listing_names_the_package_where_the_real_one_does(self):
        rows = CONTROL_LISTING.split("\n")
        self.assertEqual(len([r for r in rows if re.match(r"^ \S", r)]), 291)
        self.assertEqual(len([r for r in rows if PACKAGE in r.lower()]), 166)
        self.assertGreater(166, 100)
        self.assertTrue(" json" in rows, "the control listing has no json line")
        self.assertEqual([r for r in rows if PACKAGE in r.lower()][:5], [" " + d for d in DIST_INFO[:5]])

    def test_a_listing_ends_with_a_line_end_and_both_ends_are_shaped_alike(self):
        self.assertTrue(DEFAULT_LISTING.endswith("\n"))
        self.assertTrue(listing("x", ["a"], ["b"], eol="\r\n").endswith("\r\n"))
        self.assertEqual(lf(listing("x", ["a"], ["b"], eol="\r\n")), listing("x", ["a"], ["b"]))

    def test_the_environment_name_derivation_follows_the_batch_order(self):
        self.assertEqual(derive_env_name("~selftest_unused"), "_selftest_unused")
        self.assertEqual(derive_env_name("a b&c"), "a_bandc")
        self.assertEqual(derive_env_name("-x"), "_x")
        self.assertEqual(derive_env_name("x" * 63 + "_y"), "x" * 63)

    def test_the_case_names_are_unique_and_the_tables_cover_every_judge(self):
        names = [n for n, _o, _c, _w in UNUSED_TABLE] + [n for n, _o, _c, _w in CONTROL_TABLE]
        names += [n for n, _c, _f, _e in INTERP_TABLE] + [n for n, _f, _e in FROZEN_TABLE]
        names += [n for n, _l, _p, _e in FACTS_TABLE] + [n for n, _t, _l, _e in EXCERPT_TABLE]
        names += ["real_absent_is_clean", "real_present_is_clean_as_control", "real_present_flagged_as_unused"]
        names += ["real_absent_flagged_as_control", "real_notfrozen_flagged"]
        self.assertEqual(len(names), len(set(names)), "a case name is used twice")
        self.assertEqual(
            sorted(set(c["fn"] for c in [case("x", fn) for fn in JUDGES])), sorted(JUDGES), "the case helper changed what it returns"
        )

    def test_the_constants_of_the_row_do_not_name_the_package(self):
        for value in (FOLDER, CONTROL_NAME, derive_env_name(FOLDER)):
            self.assertNotIn(PACKAGE, value.lower(), "the listing is searched for the package name, so no name of the row may hold it")


class ProgramProbe(unittest.TestCase):
    """The program of the row, run by a real Python with the package present and absent."""

    def test_it_prints_the_two_lines_a_frozen_program_with_no_package_prints(self):
        self.assertEqual(program_output("absent"), "UNUSED_APP_RAN frozen=True items=[1, 2]\nUNUSED_PROBE stdlib=True unused=False\n")

    def test_it_finds_the_package_when_it_is_there(self):
        self.assertEqual(program_output("present"), "UNUSED_APP_RAN frozen=True items=[1, 2]\nUNUSED_PROBE stdlib=True unused=True\n")

    def test_it_says_when_it_is_not_frozen(self):
        self.assertEqual(program_output("notfrozen"), "UNUSED_APP_RAN frozen=False items=[1, 2]\nUNUSED_PROBE stdlib=True unused=False\n")

    def test_it_imports_the_standard_library_only_and_never_the_package(self):
        tree = ast.parse(program_source())
        imports = sorted(alias.name for node in ast.walk(tree) if isinstance(node, ast.Import) for alias in node.names)
        self.assertEqual(imports, ["importlib.util", "json", "sys"])
        self.assertFalse([n for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)], "a from-import would be a second way to import")
        strings = [n.value for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, str)]
        self.assertFalse([s for s in strings if PACKAGE in s.lower()], "a string of the program names the package in one piece")
        self.assertNotIn(PACKAGE, program_source().lower())

    def test_it_builds_the_name_at_run_time_and_looks_json_up_the_same_way(self):
        src = program_source()
        self.assertIn('"".join(("plot", "ly"))', src)
        self.assertIn('present("json")', src)


class ScriptAsText(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = SCRIPT.read_text(encoding="utf-8")

    def test_the_script_holds_what_the_row_needs(self):
        self.assertEqual(script_problems(self.text), [])

    def test_the_script_is_ascii_with_crlf_line_ends(self):
        self.assertEqual(bytes_problems(SCRIPT.read_bytes()), [])

    def test_the_byte_check_can_fail(self):
        self.assertEqual(bytes_problems(b"a\r\nb\r\n"), [])
        for raw in (b"a\nb\r\n", b"caf\xc3\xa9\r\n", b"a\x01\r\n", b"a\rb\r\n"):
            with self.subTest(raw=raw):
                self.assertTrue(bytes_problems(raw), "no finding for %r" % raw)

    def test_the_row_is_written_at_three_sites_with_its_tag(self):
        self.assertEqual(self.text.count("'" + ROW + "'"), 3)

    def test_every_uploaded_file_is_one_the_script_or_the_product_writes(self):
        t = norm(self.text)
        listing_pieces = {
            "~unused_default_listing.txt": ("'~unused_' + $Prefix + '_listing.txt'", "-Prefix 'default'"),
            "~unused_default_listing.err.txt": ("'~unused_' + $Prefix + '_listing.err.txt'", "-Prefix 'default'"),
            "~unused_control_listing.txt": ("'~unused_' + $Prefix + '_listing.txt'", "-Prefix 'control'"),
            "~unused_control_listing.err.txt": ("'~unused_' + $Prefix + '_listing.err.txt'", "-Prefix 'control'"),
        }
        for name in UPLOADED:
            with self.subTest(name=name):
                for piece in listing_pieces.get(name, ("'" + name + "'",)):
                    self.assertTrue(piece in t, "%s is uploaded but the script never writes or reads it (%s)" % (name, piece))


class ScriptRulesCanFail(unittest.TestCase):
    """Each rule of script_problems has a mutated copy of the real script that must be reported with its own words."""

    @classmethod
    def setUpClass(cls):
        cls.text = norm(SCRIPT.read_text(encoding="utf-8"))

    def test_the_labels_are_unique(self):
        labels = [m[0] for m in SCRIPT_MUTATIONS]
        self.assertEqual(len(labels), len(set(labels)))

    def run_rule(self, label, old, new, word):
        mutated = mutate(self.text, old, new)
        found = script_problems(mutated)
        self.assertTrue(found, "%s: the mutated script was not reported" % label)
        self.assertTrue(any(word in f for f in found), "%s: no finding holds %r in %r" % (label, word, found))


class MutationTable(unittest.TestCase):
    """Runs on every host: each anchor of the mutation table occurs exactly once in the script and its case exists."""

    def test_every_anchor_occurs_exactly_once_and_every_case_exists(self):
        text = norm(SCRIPT.read_text(encoding="utf-8"))
        names = set(c["name"] for c in all_cases_static())
        for label, case_name, old, new in MUTATIONS:
            with self.subTest(label=label):
                self.assertIn(case_name, names, "%s names a case that does not exist" % label)
                self.assertNotEqual(old, new)
                mutate(text, old, new)

    def test_the_labels_are_unique(self):
        labels = [m[0] for m in MUTATIONS]
        self.assertEqual(len(labels), len(set(labels)))

    def test_each_judge_has_at_least_one_mutation(self):
        text = norm(SCRIPT.read_text(encoding="utf-8"))
        for judge in JUDGES:
            body = function_text(text, judge)
            self.assertTrue(body, "%s was not found as a function of the script" % judge)
        by_judge = {j: 0 for j in JUDGES}
        for _label, _case, old, _new in MUTATIONS:
            for judge in JUDGES:
                if old in function_text(text, judge):
                    by_judge[judge] += 1
        self.assertFalse([j for j, n in by_judge.items() if n == 0], "a judge has no mutation: %s" % by_judge)


def all_cases_static():
    """The names of the cases, without running the program of the row."""
    cases = [unused(n, **o) for n, o, _c, _w in UNUSED_TABLE]
    cases += [control(n, **o) for n, o, _c, _w in CONTROL_TABLE]
    cases += [case(n, "Get-InterpreterPath", Console=c, Fallback=f) for n, c, f, _e in INTERP_TABLE]
    cases += [case(n, "Test-PackageFrozen", Freeze=f, Package=PACKAGE) for n, f, _e in FROZEN_TABLE]
    cases += [case(n, "Get-ListingFacts", Listing=li, Package=p) for n, li, p, _e in FACTS_TABLE]
    cases += [case(n, "Get-Excerpt", Text=t) for n, t, _l, _e in EXCERPT_TABLE]
    cases += [case(n, "Get-UnusedProblems") for n in ("real_absent_is_clean", "real_present_flagged_as_unused", "real_notfrozen_flagged")]
    cases += [case(n, "Get-ControlProblems") for n in ("real_present_is_clean_as_control", "real_absent_flagged_as_control")]
    return cases


class BatchSide(unittest.TestCase):
    """The lines of run_setup.bat the row reads or assumes."""

    @classmethod
    def setUpClass(cls):
        cls.live = [ln.strip() for ln in live_bat(lines_of(BATCH.read_text(encoding="utf-8", errors="replace")))]

    def test_the_interpreter_line_the_row_reads_is_printed_once(self):
        self.assertEqual(self.live.count('for /f "delims=" %%L in ("%HP_PY%") do echo Interpreter: %%L'), 1)

    def test_the_pre_build_log_line_the_row_judges_is_one_live_line(self):
        found = [ln for ln in self.live if "Pre-build collect-submodules:" in ln]
        self.assertEqual(len(found), 1, found)
        self.assertTrue(
            found[0].startswith('if defined HP_PYI_COLLECT call :log "[INFO] Pre-build collect-submodules:%HP_PYI_COLLECT%'), found[0]
        )
        self.assertIsNotNone(REAL_LINE, "the log line of the batch file could not be read back")
        self.assertIn("Pre-build collect-submodules:--collect-submodules=plotly", REAL_LINE)

    def test_the_environment_name_is_derived_the_way_the_row_expects(self):
        found = [ln for ln in self.live if "-replace '[^A-Za-z0-9_-]', '_'" in ln and "-replace '^-+', '_'" in ln]
        self.assertEqual(len(found), 1, found)
        self.assertLess(found[0].index("-replace '[^A-Za-z0-9_-]', '_'"), found[0].index("-replace '^-+', '_'"))
        self.assertIn("-replace '&', 'and'", found[0])

    def test_the_skip_hooks_of_the_launch_table_are_read_by_the_batch_file(self):
        for line in (
            "if defined HP_SKIP_PIPREQS (",
            'if /I "%HP_ENV_MODE%"=="uv" if defined HP_ENTRY if exist "%HP_UVX_EXE%" if not defined HP_SKIP_AUTOPEP_DISCOVERY (',
            'if "%HP_SKIP_NIVISA%"=="1" (',
        ):
            with self.subTest(line=line):
                self.assertEqual(self.live.count(line), 1)

    def test_the_package_is_on_the_curated_list(self):
        m = re.search(r"(?m)^DYNAMIC_PKGS\s*=\s*\(([^)]*)\)", COLLECT.read_text(encoding="utf-8"))
        self.assertIsNotNone(m, "DYNAMIC_PKGS was not found in tools/collect_submodules.py")
        self.assertIn(PACKAGE, re.findall(r'"([^"]+)"', m.group(1)))


class WorkflowAndRegistry(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.wf = norm(WORKFLOW.read_text(encoding="utf-8"))

    def test_one_gating_step_runs_the_script_on_the_contract_uv_lane_and_its_files_are_uploaded(self):
        self.assertEqual(workflow_problems(self.wf), [])
        self.assertEqual(self.wf.count("selfapps_unused_pkg.ps1"), 1)

    def test_the_upload_list_is_read_from_the_upload_step_only(self):
        paths = upload_paths(self.wf)
        self.assertIsNotNone(paths, 'no single step "Upload test logs" with a path list')
        self.assertTrue(len(paths) > 200, "the list of the Upload test logs step is far shorter than the file's: %d lines" % len(paths))
        self.assertTrue("tests/extracted/**" in paths, "the last line of the list is not read, so the list stops early")
        self.assertFalse("if-no-files-found: ignore" in paths, "the list runs on into the next key of the step")

    def test_the_row_is_registered(self):
        ids = registry_ids(REGISTRY.read_text(encoding="utf-8"))
        self.assertTrue(ROW in ids, "docs/agent-ndjson.md has no fenced line for " + ROW)

    def test_the_shall_is_no_longer_a_unit_only_entry(self):
        self.assertEqual(shall_list_problems(SHALL_TRACE.read_text(encoding="utf-8")), [])

    def test_the_shall_list_check_can_fail(self):
        self.assertTrue(shall_list_problems('    "REQ-007.12": "unit: x",\n'))
        self.assertEqual(shall_list_problems('    "REQ-007.120": "unit: x",\n'), [])


class WorkflowPinCanFail(unittest.TestCase):
    """Each rule of workflow_problems, broken in its own copy of the workflow, is reported by name.

    The first version of the pin searched the step for the substring `matrix.mode == 'contract-uv'` and every line of the whole file
    for each upload path (CodeRabbit, review of PR 556, findings 7 and 8). The cases below say what that version let through: the
    old checks are written out as old_step_check and old_upload_check, and each case that was a hole in them asserts that it was one.
    """

    @classmethod
    def setUpClass(cls):
        cls.wf = norm(WORKFLOW.read_text(encoding="utf-8"))
        cls.block = step_block(cls.wf, RUN_LINE)
        assert cls.block is not None and cls.wf.count(cls.block) == 1

    @staticmethod
    def old_step_check(text):
        step = step_block(text, RUN_LINE)
        return step is not None and "matrix.mode == 'contract-uv'" in step and "continue-on-error" not in step

    @staticmethod
    def old_upload_check(text):
        stripped = set(ln.strip() for ln in norm(text).split("\n"))
        return all("tests/%s/%s" % (FOLDER, name) in stripped for name in UPLOADED)

    def with_block(self, new_block):
        self.assertNotEqual(new_block, self.block, "the case changed nothing")
        return self.wf.replace(self.block, new_block)

    def named(self, problems, word):
        self.assertTrue(any(word in p for p in problems), "no problem holds %r: %r" % (word, problems))

    def test_a_step_for_another_lane_is_caught(self):
        bad = self.with_block(self.block.replace("matrix.mode == 'contract-uv'", "matrix.mode == 'real'"))
        self.named(workflow_problems(bad), "own if: line")

    def test_a_condition_that_is_never_true_is_caught(self):
        bad = self.with_block(self.block.replace("matrix.mode == 'contract-uv' }}", "matrix.mode == 'contract-uv' && false }}"))
        self.assertTrue(self.old_step_check(bad), "this case is meant to be one the substring check of the first version let through, and it is not")
        self.named(workflow_problems(bad), "own if: line")

    def test_a_step_that_runs_on_every_lane_is_caught(self):
        bad = self.with_block(self.block.replace("        " + STEP_IF + "\n", ""))
        self.named(workflow_problems(bad), "own if: line")

    def test_an_if_inside_the_run_block_does_not_stand_in_for_the_steps_own(self):
        bad = self.with_block(self.block.replace("        " + STEP_IF + "\n", "").replace(
            "          & tests\\selfapps_unused_pkg.ps1\n", "          & tests\\selfapps_unused_pkg.ps1\n          " + STEP_IF + "\n"))
        self.named(workflow_problems(bad), "own if: line")

    def test_a_step_that_cannot_fail_is_caught(self):
        bad = self.with_block(self.block.replace("        shell: pwsh\n", "        shell: pwsh\n        continue-on-error: true\n", 1))
        self.named(workflow_problems(bad), "continue-on-error")

    def test_a_word_in_the_comment_of_the_next_step_is_not_a_key_of_this_one(self):
        ok = self.with_block(self.block.rstrip("\n") + "\n      # a note about continue-on-error and if: and shell: bash for the step below\n")
        self.assertEqual(workflow_problems(ok), [])

    def test_a_step_with_another_shell_is_caught(self):
        bad = self.with_block(self.block.replace("        shell: pwsh\n", "        shell: bash\n", 1))
        self.named(workflow_problems(bad), "shell: pwsh")

    def test_an_upload_line_that_is_gone_is_caught(self):
        line = "            tests/%s/~unused_exe.out.txt\n" % FOLDER
        bad = mutate(self.wf, line, "")
        self.named(workflow_problems(bad), "tests/%s/~unused_exe.out.txt" % FOLDER)

    def test_an_upload_line_that_stands_in_another_steps_list_is_caught(self):
        wanted = "tests/%s/~unused_exe.out.txt" % FOLDER
        bad = mutate(self.wf, "            %s\n" % wanted, "")
        other = ("          name: post_harness_rows-${{ github.job }}-${{ matrix.mode }}-${{ github.run_id }}-${{ github.run_attempt }}\n"
                 "          path: tests/~test-results.ndjson\n")
        bad = mutate(bad, other, other.replace("path: tests/~test-results.ndjson\n", "path: |\n            tests/~test-results.ndjson\n            %s\n" % wanted))
        self.assertTrue(self.old_upload_check(bad), "this case is meant to be one the whole-file search of the first version let through, and it is not")
        self.named(workflow_problems(bad), wanted)

    def test_an_upload_line_that_stands_in_a_comment_of_the_list_is_caught(self):
        wanted = "tests/%s/~unused_exe.out.txt" % FOLDER
        bad = mutate(self.wf, "            %s\n" % wanted, "            # %s\n" % wanted)
        self.named(workflow_problems(bad), wanted)

    def test_a_renamed_or_missing_upload_step_is_caught(self):
        bad = mutate(self.wf, UPLOAD_STEP + "\n", UPLOAD_STEP + " (renamed)\n")
        self.named(workflow_problems(bad), "no single step")
        twice = mutate(self.wf, UPLOAD_STEP + "\n", UPLOAD_STEP + "\n        if: ${{ !cancelled() }}\n        uses: actions/upload-artifact@v7\n"
                       "        with:\n          name: x\n          path: x\n\n" + UPLOAD_STEP + "\n")
        self.named(workflow_problems(twice), "no single step")

    def test_a_list_that_ends_early_is_caught(self):
        bad = mutate(self.wf, "            tests/%s/~unused_exe.out.txt\n" % FOLDER, "          if-no-files-found: ignore\n")
        self.named(workflow_problems(bad), "~unused_control_exe.err.txt")

    def test_a_missing_step_is_caught(self):
        self.assertEqual(workflow_problems("name: x\n"), ["no step of batch-check.yml runs tests\\selfapps_unused_pkg.ps1"])
        self.assertEqual(upload_paths("name: x\n"), None)
        self.assertEqual(upload_paths(UPLOAD_STEP + "\n        if: x\n"), None)


@unittest.skipUnless(PWSH, "pwsh not available")
class JudgesOnSyntheticRuns(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = base_results()

    def check(self, name, count, needles):
        found = self.r[name]
        self.assertEqual(len(found), count, "%s: %r" % (name, found))
        for needle in needles:
            self.assertTrue(any(needle in f for f in found), "%s: no problem holds %r in %r" % (name, needle, found))

    def test_the_judge_of_the_default_run_on_each_synthetic_run(self):
        for name, _over, count, needles in UNUSED_TABLE:
            with self.subTest(name=name):
                self.check(name, count, needles)

    def test_the_judge_of_the_control_on_each_synthetic_run(self):
        for name, _over, count, needles in CONTROL_TABLE:
            with self.subTest(name=name):
                self.check(name, count, needles)

    def test_all_wrong_reports_ten_distinct_problems(self):
        found = self.r["all_wrong"]
        self.assertEqual(len(found), len(set(found)))

    def test_the_interpreter_is_the_last_line_that_starts_the_console_line(self):
        for name, _console, _fallback, expected in INTERP_TABLE:
            with self.subTest(name=name):
                self.assertEqual(self.r[name], [expected])

    def test_the_freeze_test_wants_the_package_at_the_start_of_a_line_followed_by_a_pin(self):
        for name, _freeze, expected in FROZEN_TABLE:
            with self.subTest(name=name):
                self.assertEqual(self.r[name], [expected])

    def test_the_listing_facts_are_counted_as_the_fixtures_say(self):
        for name, _listing, _package, expected in FACTS_TABLE:
            with self.subTest(name=name):
                self.assertEqual(self.r[name], [expected])

    def test_the_excerpt_keeps_the_last_lines_in_ascii(self):
        for name, _text, _lines, expected in EXCERPT_TABLE:
            with self.subTest(name=name):
                self.assertEqual(self.r[name], expected)

    def test_what_the_real_program_prints_is_what_the_judges_read(self):
        self.assertEqual(self.r["real_absent_is_clean"], [])
        self.assertEqual(self.r["real_present_is_clean_as_control"], [])
        self.check("real_present_flagged_as_unused", 1, ("got: UNUSED_PROBE stdlib=True unused=True",))
        self.check("real_absent_flagged_as_control", 1, ("did not load plotly",))
        self.check("real_notfrozen_flagged", 1, ("frozen program",))


@unittest.skipUnless(PWSH, "pwsh not available")
class JudgesCanFail(unittest.TestCase):
    """Each comparison removed or loosened in its own copy of the script changes the verdict of the case built for it."""

    @classmethod
    def setUpClass(cls):
        cls.base = base_results()
        cls.cases = {c["name"]: c for c in all_cases()}

    def run_mutation(self, label, case_name, old, new):
        text = norm(SCRIPT.read_text(encoding="utf-8"))
        mutated = mutate(text, old, new)
        with tempfile.TemporaryDirectory() as d:
            copy = Path(d) / "mutated.ps1"
            copy.write_bytes(mutated.encode("ascii"))
            got = run_cases(copy, JUDGES, [self.cases[case_name]], d)[case_name]
        self.assertNotEqual(got, self.base[case_name], "%s: the mutated script gives the same verdict as the real one for %s" % (label, case_name))


def _mutation_test(label, case_name, old, new):
    def test(self):
        self.run_mutation(label, case_name, old, new)

    return test


def _script_rule_test(label, old, new, word):
    def test(self):
        self.run_rule(label, old, new, word)

    return test


for _i, (_label, _case, _old, _new) in enumerate(MUTATIONS, 1):
    setattr(JudgesCanFail, "test_mutation_%02d_%s" % (_i, _label), _mutation_test(_label, _case, _old, _new))

for _i, (_label, _old, _new, _word) in enumerate(SCRIPT_MUTATIONS, 1):
    setattr(ScriptRulesCanFail, "test_rule_%02d_%s" % (_i, _label), _script_rule_test(_label, _old, _new, _word))


if __name__ == "__main__":
    unittest.main()
