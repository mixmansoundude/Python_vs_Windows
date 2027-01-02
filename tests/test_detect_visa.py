"""Tests for tools/detect_visa.py -- REQ-008 NI-VISA import scanner. Decides
whether the frozen EXE needs the NI-VISA driver install branch by scanning
the project directory for pyvisa-style imports.

The script is a flat, top-level script that reads sys.argv/os.getcwd() and
prints "0"/"1"/"2" to stdout ("2" = matches only below a subfolder, Item 78
slice 2), so it is exercised via subprocess with cwd set to a crafted temp
project (mirrors tests/test_find_entry.py's pattern).

Covers positive/negative detection, the "~"/"."-prefixed dir and file
skip rules, recursive nesting, and the base64 HP_DETECT_VISA payload sync
(byte-equality of the embedded payload vs this source -- mirrors
CollectSubmodules/HiddenImportScan/DetectPython/PyprojDeps PayloadSync).
"""
import base64
import importlib.util
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SOURCE = REPO / "tools" / "detect_visa.py"


def _run_full(files):
    """Write files into a temp project dir, run detect_visa.py there,
    return (stdout, stderr, ~visa.where text or None)."""
    with tempfile.TemporaryDirectory() as d:
        for rel, content in files.items():
            p = Path(d) / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(content, encoding="utf-8")
        proc = subprocess.run(
            [sys.executable, str(SOURCE)],
            cwd=d,
            capture_output=True,
            text=True,
        )
        where = Path(d) / "~visa.where"
        where_text = where.read_text(encoding="ascii") if where.exists() else None
        return proc.stdout, proc.stderr, where_text


def _run(files):
    """Return stdout only ("0", "1" or "2")."""
    return _run_full(files)[0]


class VisaDetection(unittest.TestCase):
    def test_no_visa_import_returns_0(self):
        self.assertEqual(_run({"app.py": "import requests\nprint('hi')\n"}), "0")

    def test_plain_import_pyvisa_returns_1(self):
        self.assertEqual(_run({"app.py": "import pyvisa\n"}), "1")

    def test_from_pyvisa_import_returns_1(self):
        self.assertEqual(_run({"app.py": "from pyvisa import ResourceManager\n"}), "1")

    def test_import_visa_returns_1(self):
        self.assertEqual(_run({"app.py": "import visa\n"}), "1")

    def test_from_visa_import_returns_1(self):
        # Item 102: older code written against the visa package name says `from visa import ...`
        # (the same module as pyvisa); it needs the driver exactly like `import visa` does.
        self.assertEqual(_run({"app.py": "from visa import ResourceManager\n"}), "1")

    def test_from_visa_import_below_a_subfolder_returns_2(self):
        self.assertEqual(_run({"pkg/mod.py": "from visa import ResourceManager\n"}), "2")

    def test_from_visa_submodule_import_returns_1(self):
        self.assertEqual(_run({"app.py": "from visa.constants import StatusCode\n"}), "1")

    def test_from_lookalike_packages_are_not_matches(self):
        # The same word-boundary rule as the plain imports: a package that merely starts with
        # the letters is a different package.
        for line in ("from pyvista import Plotter", "from vision import camera", "from visas import x",
                     "from pyviscoelastic import y"):
            with self.subTest(line=line):
                self.assertEqual(_run({"app.py": line + "\n"}), "0")

    def test_nested_directory_is_scanned(self):
        # Still scanned (the README documents it); a match only below a subfolder is
        # reported as "2", not "1", so the batch can ask before installing the driver.
        self.assertEqual(_run({"pkg/sub/mod.py": "import pyvisa\n"}), "2")

    def test_tilde_prefixed_directory_skipped(self):
        self.assertEqual(_run({"~scratch/mod.py": "import pyvisa\n"}), "0")

    def test_dot_prefixed_directory_skipped(self):
        self.assertEqual(_run({".venv/mod.py": "import pyvisa\n"}), "0")

    def test_environment_under_any_name_skipped(self):
        # pyvisa installed in the user's own environment is not the program asking for an instrument.
        self.assertEqual(_run({"main.py": "print(1)\n", "tutorial-env/pyvenv.cfg": "home = x\n",
                               "tutorial-env/Lib/site-packages/pyvisa/shell.py": "import pyvisa\n"}), "0")

    def test_program_in_the_environment_folder_itself_is_still_scanned(self):
        # python -m venv . : pyvenv.cfg lies next to the program.
        self.assertEqual(_run({"main.py": "import pyvisa\n", "pyvenv.cfg": "home = x\n"}), "1")
        self.assertEqual(_run({"main.py": "print(1)\n", "pyvenv.cfg": "home = x\n",
                               "Lib/site-packages/pyvisa/shell.py": "import pyvisa\n"}), "0")

    def test_tilde_prefixed_file_skipped(self):
        self.assertEqual(_run({"~backup.py": "import pyvisa\n"}), "0")

    def test_non_py_file_skipped(self):
        self.assertEqual(_run({"notes.txt": "import pyvisa\n"}), "0")

    def test_indented_import_inside_function_still_matches(self):
        # PATTERNS anchor on ^\s* per-line (re.MULTILINE), so an indented
        # import inside a function body is still detected.
        self.assertEqual(_run({"app.py": "def load():\n    import pyvisa\n"}), "1")

    def test_import_pyvista_false_positive_fixed(self):
        # PATTERNS now anchors on the full module name ("pyvisa") with a
        # trailing \b instead of a truncated "pyvis" prefix, so an unrelated
        # import merely starting with those letters -- e.g. "import
        # pyvista", a real, popular, unrelated 3D-visualization package --
        # no longer matches. This assertion previously documented the
        # opposite (over-broad) behavior; see CLAUDE.md's Closed Backlog for
        # the fix.
        self.assertEqual(_run({"app.py": "import pyvista\n"}), "0")

    def test_import_vision_false_positive_fixed(self):
        self.assertEqual(_run({"app.py": "import vision\n"}), "0")

    def test_import_pyviscoelastic_false_positive_fixed(self):
        self.assertEqual(_run({"app.py": "import pyviscoelastic\n"}), "0")

    def test_dotted_submodule_import_still_matches(self):
        # \b after the full word ("pyvisa") still allows a dotted submodule
        # import to match, since "." is a non-word character.
        self.assertEqual(_run({"app.py": "import pyvisa.constants\n"}), "1")
        self.assertEqual(
            _run({"app.py": "from pyvisa.constants import StatusCode\n"}), "1")


class CommaImportList(unittest.TestCase):
    """REQ-008.1 / REQ-008.5: a plain import statement can name several modules separated by commas
    ("import sys, os, pyvisa, csv"). A field run (maintainer, 2026-12-16) had exactly that line: the scan
    printed 0, so the NI-VISA step was skipped as not required and the built program then failed with
    pyvisa's "Could not locate a VISA implementation". pyvisa (or visa) anywhere in the list is an import."""

    def test_pyvisa_inside_a_comma_list_returns_1(self):
        self.assertEqual(_run({"temp_daq_psu.py": "import sys, os, pyvisa, csv\n"}), "1")

    def test_pyvisa_last_in_a_comma_list_returns_1(self):
        self.assertEqual(_run({"app.py": "import os,pyvisa\n"}), "1")

    def test_visa_with_alias_inside_a_comma_list_returns_1(self):
        self.assertEqual(_run({"app.py": "import time, visa as v, csv\n"}), "1")

    def test_comma_list_below_a_subfolder_returns_2(self):
        self.assertEqual(_run({"main.py": "print(1)\n", "tools/bench.py": "    import os, pyvisa\n"}), "2")

    def test_lookalikes_inside_a_comma_list_are_not_matches(self):
        for line in ("import os, pyvista", "import os, vision, csv", "import os, visas", "import os, pyvisa_extra",
                     "import os, my.pyvisa"):
            with self.subTest(line=line):
                self.assertEqual(_run({"app.py": line + "\n"}), "0")

    def test_from_import_of_a_name_called_visa_is_not_a_match(self):
        # "from somepkg import a, visa" imports a NAME from another package, not the visa module.
        self.assertEqual(_run({"app.py": "from somepkg import a, visa\n"}), "0")

    def test_comment_after_the_import_is_not_read_as_a_module(self):
        self.assertEqual(_run({"app.py": "import os  # , pyvisa later\n"}), "0")


class SubfolderOnly(unittest.TestCase):
    """Item 78 slice 2: 0 nothing, 1 a match next to run_setup.bat, 2 matches only below a subfolder.
    The scanner logs up to three matching paths on stderr (the batch appends it to the setup log) and
    writes the first path to ~visa.where in a character set that is safe to echo from cmd.exe."""

    def test_subfolder_only_returns_2(self):
        self.assertEqual(_run({"main.py": "print(1)\n", "archive/old_tool.py": "import visa\n"}), "2")

    def test_top_folder_match_returns_1_even_when_a_subfolder_also_matches(self):
        files = {"main.py": "import pyvisa\n", "archive/old_tool.py": "import visa\n"}
        self.assertEqual(_run(files), "1")

    def test_no_match_returns_0_and_writes_nothing(self):
        out, err, where = _run_full({"main.py": "print(1)\n", "archive/old.py": "import os\n"})
        self.assertEqual((out, err, where), ("0", "", None))

    def test_top_folder_match_is_logged_as_top_folder(self):
        out, err, where = _run_full({"main.py": "import pyvisa\n"})
        self.assertEqual(out, "1")
        self.assertEqual(err.strip(), "[VISA] pyvisa/visa import found in: main.py (top folder)")
        self.assertEqual(where.strip(), "main.py")

    def test_subfolder_match_is_logged_with_a_backslash_path(self):
        out, err, where = _run_full({"main.py": "print(1)\n", "archive/old_tool.py": "import visa\n"})
        self.assertEqual(out, "2")
        self.assertEqual(err.strip(), "[VISA] pyvisa/visa import found in: archive\\old_tool.py (subfolder)")
        self.assertEqual(where.strip(), "archive\\old_tool.py")

    def test_at_most_three_paths_are_logged(self):
        files = {"main.py": "print(1)\n"}
        for i in range(5):
            files["old%d/tool.py" % i] = "import visa\n"
        out, err, where = _run_full(files)
        self.assertEqual(out, "2")
        self.assertEqual(len([l for l in err.splitlines() if l.startswith("[VISA] pyvisa/visa import found in:")]), 3)

    def test_unsafe_characters_never_reach_the_log_or_the_where_file(self):
        out, err, where = _run_full({"main.py": "print(1)\n", "a&b%c^d/x(1).py": "import visa\n"})
        self.assertEqual(out, "2")
        logged_path = err.split("found in: ", 1)[1].rsplit(" (", 1)[0]
        for text in (logged_path, where):
            for bad in "&%^()<>|!\"":
                self.assertNotIn(bad, text)
        self.assertIn("a_b_c_d", where)

    def test_non_ascii_names_are_replaced_not_crashed_on(self):
        out, err, where = _run_full({"main.py": "print(1)\n", "caf\u00e9/tool.py": "import visa\n"})
        self.assertEqual(out, "2")
        self.assertTrue(where.strip().isascii())

    def test_tilde_where_file_is_not_scanned_as_source(self):
        # ~visa.where is written into the project folder; a second run must not trip over it.
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "main.py").write_text("print(1)\n", encoding="utf-8")
            (Path(d) / "~visa.where").write_text("import visa\n", encoding="ascii")
            proc = subprocess.run([sys.executable, str(SOURCE)], cwd=d, capture_output=True, text=True)
            self.assertEqual(proc.stdout, "0")


class GateStateIsPerRun(unittest.TestCase):
    """Item 78 slice 2: the remembered answer lives only as long as one bootstrapper run."""

    def setUp(self):
        self.bat = (REPO / "run_setup.bat").read_text(encoding="utf-8", errors="replace")

    def test_decision_is_cleared_once_before_the_first_scan(self):
        # An HP_VISA_DECISION inherited from the calling terminal (or an earlier run in the same window) would be
        # read by :visa_subfolder_gate as a remembered answer and the question would never be asked. The clear must
        # be a top-of-run statement, not part of the VISA block, which a cascade re-entry runs again on purpose.
        clear = 'set "HP_VISA_DECISION="'
        self.assertEqual(self.bat.count(clear), 1, "exactly one clear of HP_VISA_DECISION")
        scan = self.bat.index('set "NEED_VISA=0"')
        gate = self.bat.index(":visa_subfolder_gate\n")
        self.assertLess(self.bat.index(clear), scan, "the clear must come before the scanner runs")
        self.assertLess(self.bat.index(clear), gate)


ASKS = 'import pyvisa\nrm = pyvisa.ResourceManager("@sim")\n'


def _sim(args, files, path=None):
    """Write files into a temp project dir, run detect_visa.py with args there, return (stdout, bytes of requirements.txt)."""
    with tempfile.TemporaryDirectory() as d:
        for rel, content in files.items():
            p = Path(d) / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(content if isinstance(content, bytes) else content.encode("utf-8"))
        proc = subprocess.run([sys.executable, str(SOURCE)] + args, cwd=d, capture_output=True, text=True,
                              env=dict(os.environ, PYTHONPATH=path or ""))
        assert proc.returncode == 0, proc.stderr
        req = Path(d) / "requirements.txt"
        return proc.stdout.strip(), req.read_bytes() if req.exists() else None


class SimulatorAdded(unittest.TestCase):
    """README REQ-008.24 and REQ-008.27: `--sim-add requirements.txt` adds pyvisa-sim when the code asks for the simulator."""

    def _add(self, code, reqs="pyvisa==1.16.2\n", name="app.py"):
        return _sim(["--sim-add", "requirements.txt"], {name: code, "requirements.txt": reqs})

    def test_a_program_that_asks_gets_the_package(self):
        self.assertEqual(self._add(ASKS), ("pyvisa-sim", b"pyvisa==1.16.2\npyvisa-sim\n"))

    def test_the_ways_to_ask(self):
        for expr in ('"@sim"', '"bench.yaml@sim"', "r'C:\\lab\\my bench.yaml@sim'", 'str(path) + "@sim"', 'f"{path}@sim"',
                     '"%s@sim" % path', '"@sim" if SIMULATE else ""'):
            with self.subTest(expr=expr):
                self.assertEqual(self._add("import pyvisa\nrm = pyvisa.ResourceManager(%s)\n" % expr)[0], "pyvisa-sim")

    def test_what_does_not_ask(self):
        for code in ('rm = pyvisa.ResourceManager()\n', '# rm = pyvisa.ResourceManager("@sim")\n', '"""To try it, use @sim"""\n',
                     '"""To try it:\n@sim\n"""\n', 'x = "@simple"\n', 'x = "@sim1"\n', 'x = "@py"\n', 'x = "(@101)"\n'):
            with self.subTest(code=code):
                self.assertEqual(self._add("import pyvisa\n" + code), ("", b"pyvisa==1.16.2\n"))

    def test_without_pyvisa_in_the_list_nothing_is_added(self):
        self.assertEqual(self._add('x = "me@sim"\n', "requests\n# pyvisa\n"), ("", b"requests\n# pyvisa\n"))
        self.assertEqual(_sim(["--sim-add", "requirements.txt"], {"app.py": ASKS}), ("", None))

    def test_a_list_that_has_the_package_is_left_alone(self):
        for line in ("pyvisa-sim", "PyVISA_sim==0.7.1", "pyvisa-sim[all]>=0.5  # simulator"):
            reqs = "pyvisa\n" + line + "\n"
            with self.subTest(line=line):
                self.assertEqual(self._add(ASKS, reqs), ("", reqs.encode()))

    def test_spelling_line_ends_and_a_missing_last_line_end(self):
        self.assertEqual(self._add(ASKS, "numpy\r\nPyVISA>=1.13")[1], b"numpy\r\nPyVISA>=1.13\r\npyvisa-sim\r\n")

    def test_a_last_line_that_ends_in_a_backslash_keeps_the_package_apart(self):
        # pip joins such a line with the one below it, even after a comment, so the added name was part of that comment
        # and the simulator was never installed (CodeRabbit, PR 628).
        for reqs in ("pyvisa # instrument API\\", "pyvisa # x\\\n", "pyvisa # x\\\r\n"):
            with self.subTest(reqs=reqs):
                out, data = self._add(ASKS, reqs)
                self.assertEqual(out, "pyvisa-sim")
                lines = data.decode("utf-8").splitlines()
                self.assertFalse(lines[lines.index("pyvisa-sim") - 1].endswith("\\"), lines)

    def test_folders_that_hold_no_program_code_are_skipped(self):
        for name in ("venv/Lib/site-packages/pyvisa/x.py", "lab_env/Lib/site-packages/pyvisa/x.py", "tests/test_app.py",
                     "build/x.py", ".uv_env/x.py", "~embed_python/x.py", "~old.py", "notes.txt"):
            with self.subTest(name=name):
                self.assertEqual(self._add(ASKS, name=name)[0], "")

    def test_a_module_in_a_subfolder_counts(self):
        self.assertEqual(self._add(ASKS, name="lab/instruments.py")[0], "pyvisa-sim")

    def test_a_file_python_cannot_read_is_skipped(self):
        out = _sim(["--sim-add", "requirements.txt"], {"a.py": 'print "@sim"\n', "b.py": b"\xff\xfe'@sim'\n", "c.py": b"\x00 '@sim'\n",
                                                       "d.py": "\ufeff" + ASKS, "requirements.txt": "pyvisa\n"})
        self.assertEqual(out[0], "pyvisa-sim")

    def test_the_scan_for_the_driver_is_the_same(self):
        self.assertEqual(_run({"app.py": ASKS}), "1")

    def test_a_program_file_named_like_a_standard_module_is_not_imported(self):
        # The helper runs in the program's folder, where Python looks for modules first.
        own = {"ast.py": "def broken(:\n", "importlib.py": "raise SystemExit(5)\n", "app.py": ASKS, "requirements.txt": "pyvisa\n"}
        with tempfile.TemporaryDirectory() as d:
            for name, text in own.items():
                (Path(d) / name).write_text(text, encoding="ascii")
            helper = Path(d) / "~visa_sim.py"
            helper.write_bytes(SOURCE.read_bytes())
            for args, want in (([], "1"), (["--sim-add", "requirements.txt"], "pyvisa-sim")):
                proc = subprocess.run([sys.executable, helper.name] + args, cwd=d, capture_output=True, text=True)
                self.assertEqual((proc.returncode, proc.stdout.strip()), (0, want), proc.stderr)


class SimulatorBundled(unittest.TestCase):
    """README REQ-008.25: `--sim-flags` prints the PyInstaller options, only when the package is there and the code asks for it."""

    FLAGS = "--hidden-import=pyvisa_sim --collect-data=pyvisa_sim"

    def _flags(self, code, installed=True):
        with tempfile.TemporaryDirectory() as lib:
            if installed:
                (Path(lib) / "pyvisa_sim.py").write_text("", encoding="ascii")
            return _sim(["--sim-flags"], {"app.py": code}, path=lib)[0]

    def test_asked_and_installed(self):
        self.assertEqual(self._flags(ASKS), self.FLAGS)

    def test_installed_but_not_asked(self):
        self.assertEqual(self._flags("import pyvisa\npyvisa.ResourceManager()\n"), "")

    @unittest.skipIf(importlib.util.find_spec("pyvisa_sim"), "this machine has pyvisa_sim")
    def test_the_users_own_packages_count_when_asked_for(self):
        # Setup runs the helper with -I, which hides what `pip install --user` put there. A build with the system Python
        # runs without -I and takes that package along, so the helper has to see it too (CodeRabbit, PR 628).
        with tempfile.TemporaryDirectory() as home, tempfile.TemporaryDirectory() as app:
            env = dict(os.environ, PYTHONUSERBASE=home, PYTHONPATH="")
            ask = [sys.executable, "-I", "-c", "import site; print(site.getusersitepackages())"]
            user_site = Path(subprocess.run(ask, env=env, capture_output=True, text=True, check=True).stdout.strip())
            self.assertTrue(str(user_site).startswith(home), user_site)
            user_site.mkdir(parents=True)
            (user_site / "pyvisa_sim.py").write_text("", encoding="ascii")
            (Path(app) / "app.py").write_text(ASKS, encoding="ascii")
            (Path(app) / "~visa_sim.py").write_bytes(SOURCE.read_bytes())
            for extra, want in ((["--user-site"], self.FLAGS), ([], "")):
                with self.subTest(extra=extra):
                    proc = subprocess.run([sys.executable, "-I", "~visa_sim.py", "--sim-flags"] + extra, cwd=app, env=env,
                                          capture_output=True, text=True)
                    self.assertEqual((proc.returncode, proc.stdout.strip()), (0, want), proc.stderr)

    @unittest.skipIf(importlib.util.find_spec("pyvisa_sim"), "this machine has pyvisa_sim")
    def test_only_the_flags_come_out_of_the_users_packages(self):
        # CodeRabbit, PR 631: setup hands the last line this prints to PyInstaller, so what a .pth file of the user's own
        # packages prints must not get there; and with PYTHONNOUSERSITE set, that Python does not use those packages.
        with tempfile.TemporaryDirectory() as home, tempfile.TemporaryDirectory() as app:
            env = dict(os.environ, PYTHONUSERBASE=home, PYTHONPATH="")
            env.pop("PYTHONNOUSERSITE", None)
            ask = [sys.executable, "-I", "-c", "import site; print(site.getusersitepackages())"]
            user_site = Path(subprocess.run(ask, env=env, capture_output=True, text=True, check=True).stdout.strip())
            user_site.mkdir(parents=True)
            (user_site / "noisy.pth").write_text("import sys; sys.stdout.write('from a pth file\\n')\n", encoding="ascii")
            (user_site / "pyvisa_sim.py").write_text("", encoding="ascii")
            (Path(app) / "~visa_sim.py").write_bytes(SOURCE.read_bytes())
            cases = {"asked": (ASKS, {}, self.FLAGS),
                     "not asked": ("import pyvisa\npyvisa.ResourceManager()\n", {}, ""),
                     "user packages off": (ASKS, {"PYTHONNOUSERSITE": "1"}, "")}
            for name, (code, extra, want) in cases.items():
                with self.subTest(name):
                    (Path(app) / "app.py").write_text(code, encoding="ascii")
                    proc = subprocess.run([sys.executable, "-I", "~visa_sim.py", "--sim-flags", "--user-site"], cwd=app,
                                          env=dict(env, **extra), capture_output=True, text=True)
                    self.assertEqual((proc.returncode, proc.stdout.strip()), (0, want), proc.stderr)

    @unittest.skipIf(importlib.util.find_spec("pyvisa_sim"), "this machine has pyvisa_sim")
    def test_asked_but_not_installed(self):
        self.assertEqual(self._flags(ASKS, installed=False), "")


class SimulatorWiring(unittest.TestCase):
    """The two places of run_setup.bat that use the simulator scan."""

    def setUp(self):
        self.bat = (REPO / "run_setup.bat").read_text(encoding="utf-8", errors="replace")

    def _sub(self, label):
        return self.bat.split("\n:%s\n" % label, 1)[1].split("\nexit /b 0\n:", 1)[0]

    def test_the_package_is_added_before_the_list_is_recorded_and_installed(self):
        call = self.bat.index("\ncall :visa_sim_add\n")
        self.assertLess(self.bat.index("\n:dep_check_done\n"), call)
        self.assertLess(call, self.bat.index('copy /y "requirements.txt" "~dependency_resolved.txt"'))

    def test_an_added_package_is_installed_into_an_environment_that_has_all_the_others(self):
        self.assertIn('set "HP_DEP_SKIP="', self._sub("visa_sim_add"))

    def test_a_system_python_build_gets_the_options_too(self):
        # REQ-008.25 has no exception for the system Python: nothing is installed there, but its pyvisa-sim is bundled.
        self.assertIn('\nif "%HP_ENV_MODE%"=="system" goto :visa_sim_flags\n', self._sub("compute_collect_flags"))
        scan = self._sub("visa_sim_scan")
        self.assertIn('if "%NEED_VISA%"=="0" exit /b 0', scan, "that run may have no requirements.txt, so the import counts too")

    def test_a_system_python_build_looks_at_the_users_own_packages_too(self):
        flags = self._sub("visa_sim_flags")
        clear = flags.index('set "HP_VISA_SIM_USER="\n')
        user = flags.index('if /I "%HP_ENV_MODE%"=="system" set "HP_VISA_SIM_USER=--user-site"\n')
        scan = flags.index('call :visa_sim_scan --sim-flags %HP_VISA_SIM_USER%\n')
        self.assertTrue(clear < user < scan, (clear, user, scan))

    def test_the_options_join_the_ones_every_pyinstaller_build_gets(self):
        self.assertIn('set "HP_PYI_COLLECT=%HP_PYI_COLLECT% %HP_VISA_SIM%"', self._sub("visa_sim_flags"))
        self.assertTrue(self._sub("compute_collect_flags").endswith("\ncall :visa_sim_flags"))


class PayloadSync(unittest.TestCase):
    def test_embedded_base64_matches_source(self):
        bat = (REPO / "run_setup.bat").read_text(encoding="utf-8", errors="replace")
        m = re.search(r'set "HP_DETECT_VISA=([A-Za-z0-9+/=]+)"', bat)
        self.assertIsNotNone(m, "HP_DETECT_VISA payload not found in run_setup.bat")
        decoded = base64.b64decode(m.group(1)).decode("utf-8")
        source = SOURCE.read_text(encoding="utf-8")
        self.assertEqual(
            decoded, source,
            "HP_DETECT_VISA base64 is out of sync with tools/detect_visa.py; re-encode it.",
        )


if __name__ == "__main__":
    unittest.main()
