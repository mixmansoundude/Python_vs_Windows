"""Tests for tools/parse_warn.py -- translation table coverage.

Each TRANSLATIONS entry has at least one assertion; removing any entry causes a
test failure.  Both PyInstaller 5.x (W: no module named 'foo') and 6.x
(missing module named foo - imported by bar (top-level|delayed|conditional)) formats are covered.

Also guards that the base64 HP_PARSE_WARN payload embedded in run_setup.bat
matches this source (mirrors FindEntryPayloadSync in test_find_entry.py).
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
from unittest import mock

from tools.parse_warn import parse_warn_file, TRANSLATIONS, SKIP

REPO = Path(__file__).resolve().parent.parent
PARSE_WARN = REPO / "tools" / "parse_warn.py"


def _warn5(mod):
    """Return a PyInstaller 5.x warn line for mod."""
    return "W: no module named '{}'".format(mod)


def _warn6(mod, importer="app"):
    """Return a PyInstaller 6.x warn line (top-level) for mod."""
    return "missing module named {} - imported by {} (top-level)".format(mod, importer)


class _FakeSpec(object):
    """Stand-in for an importlib ModuleSpec (only truthiness and origin are read)."""
    origin = "site-packages"


class _LocalSpec(object):
    """A module that lives next to the user's script, not in an environment's site-packages."""
    origin = "C:\\app\\helper.py"


class _SpecAt(object):
    """A module spec with a chosen origin (and optional package folders)."""
    def __init__(self, origin, locations=None):
        self.origin = origin
        self.submodule_search_locations = locations


def _parse_lines(lines, installed=(), local=(), origins=None):
    """Write lines to a temp warn file and return parse_warn_file() output.

    The result must not depend on what happens to be installed where the tests run, so by
    default importlib.util.find_spec reports every name as not installed; pass `installed`
    (an iterable of top-level names) to make some resolve, or None to use the real find_spec.
    `local` names resolve too, but to a file in the user's own folder (their helper modules).
    `origins` maps a name to the exact origin its spec reports (a _SpecAt), overriding the above.
    """
    with tempfile.TemporaryDirectory() as tmp:
        warn_path = Path(tmp) / "warn-env.txt"
        warn_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        if installed is None:
            return parse_warn_file(str(warn_path))
        have = set(installed)
        mine = set(local)
        at = dict(origins or {})
        with mock.patch.object(
            importlib.util, "find_spec",
            side_effect=lambda name, *a, **k: (
                _SpecAt(at[name]) if name in at else
                _FakeSpec() if name in have else _LocalSpec() if name in mine else None),
        ):
            return parse_warn_file(str(warn_path))


def _resolve(import_name, fmt="5"):
    """Return conda packages produced for a single import name."""
    if fmt == "5":
        line = _warn5(import_name)
    else:
        line = _warn6(import_name)
    return _parse_lines([line])


class TranslationTableTest(unittest.TestCase):
    """One test method per TRANSLATIONS key; removing any key breaks a test."""

    def _assert_maps(self, import_name, expected_pkg):
        """Assert import_name -> expected_pkg in both PyInstaller 5.x and 6.x formats."""
        for fmt in ("5", "6"):
            result = _resolve(import_name, fmt=fmt)
            self.assertEqual(
                result,
                [expected_pkg],
                "fmt={} import={!r}: expected [{!r}], got {!r}".format(
                    fmt, import_name, expected_pkg, result
                ),
            )

    def test_cv2_maps_to_opencv(self):
        self._assert_maps("cv2", "opencv")

    def test_PIL_maps_to_pillow(self):
        self._assert_maps("PIL", "pillow")

    def test_Image_maps_to_pillow(self):
        self._assert_maps("Image", "pillow")

    def test_sklearn_maps_to_scikit_learn(self):
        self._assert_maps("sklearn", "scikit-learn")

    def test_bs4_maps_to_beautifulsoup4(self):
        self._assert_maps("bs4", "beautifulsoup4")

    def test_serial_maps_to_pyserial(self):
        self._assert_maps("serial", "pyserial")

    def test_yaml_maps_to_pyyaml(self):
        self._assert_maps("yaml", "pyyaml")

    def test_git_maps_to_gitpython(self):
        self._assert_maps("git", "gitpython")

    def test_wx_maps_to_wxpython(self):
        self._assert_maps("wx", "wxpython")

    def test_dateutil_maps_to_python_dateutil(self):
        self._assert_maps("dateutil", "python-dateutil")

    def test_dotenv_maps_to_python_dotenv(self):
        self._assert_maps("dotenv", "python-dotenv")

    def test_Crypto_maps_to_pycryptodome(self):
        self._assert_maps("Crypto", "pycryptodome")

    def test_OpenSSL_maps_to_pyopenssl(self):
        self._assert_maps("OpenSSL", "pyopenssl")

    def test_jwt_maps_to_pyjwt(self):
        self._assert_maps("jwt", "pyjwt")

    def test_usb_maps_to_pyusb(self):
        self._assert_maps("usb", "pyusb")

    def test_attr_maps_to_attrs(self):
        self._assert_maps("attr", "attrs")

    def test_win32api_maps_to_pywin32(self):
        self._assert_maps("win32api", "pywin32")

    def test_win32con_maps_to_pywin32(self):
        self._assert_maps("win32con", "pywin32")

    def test_win32com_maps_to_pywin32(self):
        self._assert_maps("win32com", "pywin32")

    def test_win32gui_maps_to_pywin32(self):
        self._assert_maps("win32gui", "pywin32")

    def test_win32file_maps_to_pywin32(self):
        self._assert_maps("win32file", "pywin32")

    def test_win32process_maps_to_pywin32(self):
        self._assert_maps("win32process", "pywin32")

    def test_win32event_maps_to_pywin32(self):
        self._assert_maps("win32event", "pywin32")

    def test_pywintypes_maps_to_pywin32(self):
        self._assert_maps("pywintypes", "pywin32")

    def test_pythoncom_maps_to_pywin32(self):
        self._assert_maps("pythoncom", "pywin32")

    def test_winerror_maps_to_pywin32(self):
        self._assert_maps("winerror", "pywin32")

    def test_fitz_maps_to_pymupdf(self):
        self._assert_maps("fitz", "pymupdf")

    def test_docx_maps_to_python_docx(self):
        self._assert_maps("docx", "python-docx")

    def test_pptx_maps_to_python_pptx(self):
        self._assert_maps("pptx", "python-pptx")

    def test_pydantic_core_maps_to_pydantic_core_conda_name(self):
        self._assert_maps("pydantic_core", "pydantic-core")

    def test_skimage_maps_to_scikit_image(self):
        self._assert_maps("skimage", "scikit-image")

    def test_Cryptodome_maps_to_pycryptodome(self):
        self._assert_maps("Cryptodome", "pycryptodome")

    def test_zmq_maps_to_pyzmq(self):
        self._assert_maps("zmq", "pyzmq")


# Item 64: pywin32 ships dozens of top-level modules; the field report's win32pdh was missing from
# TRANSLATIONS, so warnfix tried to install a package literally named "win32pdh". All of these are
# modules of the one conda/PyPI package pywin32.
_PYWIN32_MODULES = (
    "win32pdh", "win32pdhutil", "win32pipe", "win32service", "win32serviceutil", "servicemanager",
    "win32clipboard", "win32print", "win32security", "win32net", "win32netcon", "win32ui",
    "win32uiole", "win32timezone", "win32crypt", "win32evtlog", "win32evtlogutil", "win32job",
    "win32profile", "win32ts", "win32wnet", "win32console", "win32cred", "win32inet",
    "win32gui_struct", "winxpgui", "ntsecuritycon",
)


class Pywin32ModulesTest(unittest.TestCase):
    """Every pywin32 module name maps to pywin32 (loop, so the list above is the one registry)."""

    def test_every_pywin32_module_maps_to_pywin32(self):
        for name in _PYWIN32_MODULES:
            for fmt in ("5", "6"):
                self.assertEqual(
                    _resolve(name, fmt=fmt), ["pywin32"],
                    "fmt={} import={!r} must map to pywin32".format(fmt, name))


# Explicit set of all TRANSLATIONS keys tested above.
# If a new key is added to TRANSLATIONS without adding a test here, the
# completeness test below fails, enforcing full table coverage.
_TESTED_KEYS = frozenset({
    "cv2", "PIL", "Image", "sklearn", "bs4", "serial", "yaml", "git",
    "wx", "dateutil", "dotenv", "Crypto", "OpenSSL", "jwt", "usb",
    "attr", "win32api", "win32con", "win32com", "win32gui", "win32file",
    "win32process", "win32event", "pywintypes", "pythoncom", "winerror",
    "fitz", "docx", "pptx", "pydantic_core", "skimage", "Cryptodome", "zmq",
}) | frozenset(_PYWIN32_MODULES)


class TranslationTableCompletenessTest(unittest.TestCase):
    """Fail when TRANSLATIONS gains a key not covered by TranslationTableTest."""

    def test_no_untested_translation_keys(self):
        untested = set(TRANSLATIONS) - _TESTED_KEYS
        self.assertEqual(
            untested,
            set(),
            "New TRANSLATIONS entries need test coverage: {}".format(sorted(untested)),
        )


class ParseWarnFileEdgeCasesTest(unittest.TestCase):

    def test_missing_file_returns_empty(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = parse_warn_file(os.path.join(tmp, "nonexistent.txt"))
        self.assertEqual(result, [])

    def test_internal_modules_skipped(self):
        result = _parse_lines(["W: no module named '_internal'"])
        self.assertEqual(result, [])

    def test_skip_set_entries_ignored(self):
        result = _parse_lines([
            "W: no module named 'pkg_resources'",
            "W: no module named 'grp'",
            "W: no module named 'distutils'",
        ])
        self.assertEqual(result, [])

    def test_pyi6_optional_only_skipped(self):
        # derived requirement: (optional)-only means a try-except guard; the module
        # is intentionally resilient to absence so we do not try to install it.
        result = _parse_lines([
            "missing module named openpyxl - imported by app (optional)"
        ])
        self.assertEqual(result, [])

    def test_pyi6_optional_with_qualifier_in_modname_skipped(self):
        # derived requirement: qualifier check must match the trailing parentheses, not
        # anywhere in the line. A module whose name contains "delayed" but is only
        # (optional) must still be skipped.
        result = _parse_lines([
            "missing module named delayed_tasks - imported by app (optional)"
        ])
        self.assertEqual(result, [])

    def test_pyi6_skip_set_filtered_even_when_delayed(self):
        # Unix-only stdlib shims land as (delayed) or (conditional) but are in SKIP.
        result = _parse_lines([
            "missing module named posix - imported by app (conditional)"
        ])
        self.assertEqual(result, [])

    def test_cstringio_skipped_real_xlrd_warn_line(self):
        # derived requirement: real, unflagged warn-file line captured verbatim from
        # self.layered_e2e.chain's own CI run -- xlrd's own Python 2/3 compatibility shim
        # (xlrd/timemachine.py) does a conditional "from cStringIO import StringIO", a dead
        # code path under Python 3 but still flagged by PyInstaller's own static analysis.
        # cStringIO can never be a real installable package (removed entirely in Python 3),
        # so warnfix must never attempt to install it -- confirmed this was previously
        # causing a genuine, unnecessary extra provider cascade in real CI.
        result = _parse_lines([
            "missing module named cStringIO - imported by xlrd.timemachine (conditional)"
        ])
        self.assertEqual(result, [])

    def test_stringio_skipped(self):
        # Bare StringIO (as opposed to cStringIO) is the same Python-2-only stdlib module
        # class -- also never a real installable package.
        result = _parse_lines([
            "missing module named StringIO - imported by app (conditional)"
        ])
        self.assertEqual(result, [])

    def test_every_skip_entry_filtered_in_realistic_warn_line(self):
        # derived requirement: prior to this test, only 2 of SKIP's ~14 non-collections/
        # importlib entries (grp, posix) had any dedicated test exercising them through
        # parse_warn_file -- the rest (pwd, fcntl, resource, readline, termios, tty, pty,
        # crypt, spwd, nis, syslog, ossaudiodev) were only asserted present in the SKIP
        # frozenset itself, never proven to actually filter when they appear in a real
        # PyInstaller 6.x warn line. This test iterates the CURRENT SKIP set (any future
        # addition is covered automatically, no separate registry to keep in sync) and
        # proves each one is filtered in both the (conditional) and (delayed) forms real
        # warn files actually use for these stdlib shims.
        for mod in sorted(SKIP):
            for qualifier in ("conditional", "delayed", "top-level"):
                line = f"missing module named {mod} - imported by app ({qualifier})"
                result = _parse_lines([line])
                self.assertEqual(
                    result, [],
                    f"SKIP entry {mod!r} was not filtered for qualifier {qualifier!r}: line={line!r}",
                )

    def test_pyi6_delayed_processed(self):
        # derived requirement: function-scoped imports appear as (delayed) in the
        # PyInstaller 6.x warn file. warnfix must install them.
        result = _parse_lines([
            "missing module named xlrd - imported by app (delayed)"
        ])
        self.assertEqual(result, ["xlrd"])

    def test_pyi6_conditional_processed(self):
        # derived requirement: platform-conditional imports (e.g. if sys.platform == ...)
        # appear as (conditional); they are required at runtime so warnfix installs them.
        result = _parse_lines([
            "missing module named cv2 - imported by app (conditional)"
        ])
        self.assertEqual(result, ["opencv"])

    def test_pyi6_toplevel_processed(self):
        result = _parse_lines([
            "missing module named cv2 - imported by app (top-level)"
        ])
        self.assertEqual(result, ["opencv"])

    def test_pyi6_combined_qualifiers_processed(self):
        # derived requirement: PyInstaller 6.x can emit combined qualifiers like
        # (delayed, conditional) for function-scoped conditional imports.
        # Any entry containing top-level, delayed, or conditional must be processed.
        result = _parse_lines([
            "missing module named xlrd - imported by app (delayed, conditional)"
        ])
        self.assertEqual(result, ["xlrd"])

    def test_pyi6_combined_qualifiers_with_optional_processed(self):
        # derived requirement: (delayed, optional) contains a required qualifier (delayed);
        # the entry must be processed, not skipped.
        result = _parse_lines([
            "missing module named xlrd - imported by app (delayed, optional)"
        ])
        self.assertEqual(result, ["xlrd"])

    def test_pyi6_quoted_module_name_strips_quotes(self):
        # PyInstaller 6.x may quote the module name; quotes must not appear in output
        result = _parse_lines([
            "missing module named 'requests' - imported by app (top-level)"
        ])
        self.assertEqual(result, ["requests"])

    def test_stdlib_collections_skipped(self):
        # collections.abc surfaces as "missing module named collections.abc"; the root
        # collections is stdlib, never a conda package, so it must be skipped (REQ-007).
        result = _parse_lines([
            "missing module named 'collections.abc' - imported by app (top-level)",
            "missing module named collections - imported by app (top-level)",
        ])
        self.assertEqual(result, [])

    def test_submodule_resolves_to_root(self):
        # PIL.Image.open -> root PIL -> pillow
        result = _parse_lines(["W: no module named 'PIL.Image'"])
        self.assertEqual(result, ["pillow"])

    def test_unknown_module_passthrough(self):
        result = _parse_lines(["W: no module named 'someunknownpkg'"])
        self.assertEqual(result, ["someunknownpkg"])

    def test_deduplication_PIL_and_Image_both_yield_pillow_once(self):
        # Both PIL and Image map to pillow; only one entry expected
        result = _parse_lines([
            "W: no module named 'PIL'",
            "W: no module named 'Image'",
        ])
        self.assertEqual(result, ["pillow"])

    def test_deduplication_win32api_and_win32con_both_yield_pywin32_once(self):
        result = _parse_lines([
            "W: no module named 'win32api'",
            "W: no module named 'win32con'",
        ])
        self.assertEqual(result, ["pywin32"])

    def test_empty_file_returns_empty(self):
        result = _parse_lines([])
        self.assertEqual(result, [])

    def test_blank_lines_ignored(self):
        result = _parse_lines(["", "   ", "W: no module named 'cv2'", ""])
        self.assertEqual(result, ["opencv"])

    def test_importlib_abc_is_skipped(self):
        # derived requirement: importlib.abc is in SKIP (was a typo 'importlia.abc' in earlier versions)
        self.assertIn("importlib.abc", SKIP)
        result = _parse_lines(["W: no module named 'importlib.abc'"])
        self.assertEqual(result, [])


# Real warn-file lines (PyInstaller 6.22.3, a ten-line app that does `import pkgutil`,
# `import platform` and `from multiprocessing import Pool, freeze_support`), importer lists
# shortened, build-machine paths replaced. Every name below is noise: stdlib, PyInstaller's own
# runtime hook, or another interpreter's module. Nothing here is a package to install.
HELLO_WORLD_WARN_6X = [
    r"missing module named pyimod02_importers - imported by C:\Python\Lib\site-packages\PyInstaller\hooks\rthooks\pyi_rth_pkgutil.py (delayed)",
    "missing module named 'collections.abc' - imported by traceback (top-level), typing (top-level), inspect (top-level)",
    "missing module named _winapi - imported by encodings (delayed, conditional, optional), shutil (conditional), subprocess (conditional)",
    "missing module named msvcrt - imported by subprocess (optional), multiprocessing.spawn (delayed, conditional), getpass (optional)",
    "missing module named _frozen_importlib_external - imported by importlib._bootstrap (delayed), importlib (optional), zipimport (top-level)",
    "excluded module named _frozen_importlib - imported by importlib (optional), importlib.abc (optional), zipimport (top-level)",
    "missing module named winreg - imported by importlib._bootstrap_external (conditional), platform (delayed, optional), mimetypes (optional)",
    "missing module named nt - imported by shutil (conditional), importlib._bootstrap_external (conditional), ntpath (optional)",
    "missing module named _scproxy - imported by urllib.request (conditional)",
    "missing module named multiprocessing.BufferTooShort - imported by multiprocessing (top-level), multiprocessing.connection (top-level)",
    "missing module named multiprocessing.AuthenticationError - imported by multiprocessing (top-level), multiprocessing.connection (top-level)",
    "missing module named multiprocessing.get_context - imported by multiprocessing (top-level), multiprocessing.pool (top-level)",
    "missing module named multiprocessing.TimeoutError - imported by multiprocessing (top-level), multiprocessing.pool (top-level)",
    "missing module named multiprocessing.set_start_method - imported by multiprocessing (top-level), multiprocessing.spawn (top-level)",
    "missing module named multiprocessing.get_start_method - imported by multiprocessing (top-level), multiprocessing.spawn (top-level)",
    r"missing module named multiprocessing.freeze_support - imported by multiprocessing (top-level), C:\app\app.py (top-level)",
    r"missing module named multiprocessing.Pool - imported by multiprocessing (top-level), C:\app\app.py (top-level)",
    "missing module named vms_lib - imported by platform (delayed, optional)",
    "missing module named 'java.lang' - imported by platform (delayed, optional)",
    "missing module named java - imported by platform (delayed)",
    "missing module named _wmi - imported by platform (optional)",
]


class NoiseIsNeverAnInstallTargetTest(unittest.TestCase):
    """Item 64 / README REQ-005.9: names that cannot be installed are filtered before any install."""

    def test_real_hello_world_warn_file_yields_no_install_target(self):
        # The whole file of a program with no third-party imports at all must produce nothing.
        self.assertEqual(_parse_lines(HELLO_WORLD_WARN_6X), [])

    def test_field_report_fixture_pyimod02_importers(self):
        # Field report 2026-10-09: uv said "pyimod02-importers was not found in the package
        # registry". The name is PyInstaller's own runtime module and exists nowhere on PyPI.
        for qualifier in ("delayed", "delayed, optional", "top-level"):
            line = ("missing module named pyimod02_importers - imported by "
                    "pkg_resources._vendor.jaraco (%s)" % qualifier)
            self.assertEqual(_parse_lines([line]), [], line)

    def test_field_report_fixture_multiprocessing(self):
        # Field report 2026-10-09: uv found a PyPI package called multiprocessing (a Python 2
        # backport that cannot build) and failed to build it. A stdlib name must never be tried.
        lines = [
            "missing module named multiprocessing.Pool - imported by app (top-level)",
            "missing module named multiprocessing - imported by app (top-level)",
        ]
        self.assertEqual(_parse_lines(lines), [])

    def test_pyinstaller_internal_modules_are_never_targets(self):
        for name in ("pyimod01_archive", "pyimod02_importers", "pyimod03_ctypes",
                     "pyimod04_pywin32", "pyi_splash"):
            for qualifier in ("top-level", "delayed", "conditional"):
                line = "missing module named %s - imported by app (%s)" % (name, qualifier)
                self.assertEqual(_parse_lines([line]), [], line)

    def test_stdlib_names_are_never_targets(self):
        # Undotted and dotted, quoted and not, every qualifier that counts as required.
        names = ("multiprocessing", "tkinter", "sqlite3", "ctypes", "asyncio", "concurrent",
                 "json", "logging", "unittest", "xml", "email", "http", "urllib", "winreg",
                 "msvcrt", "nt", "turtle", "idlelib", "dbm")
        for name in names:
            for form in (name, name + ".something", "'%s.something'" % name):
                for qualifier in ("top-level", "delayed", "conditional", "delayed, optional"):
                    line = "missing module named %s - imported by somepkg (%s)" % (form, qualifier)
                    self.assertEqual(_parse_lines([line]), [], line)

    def test_stdlib_names_in_the_5x_format_are_never_targets(self):
        lines = ["W: no module named 'multiprocessing.Pool'", "W: no module named 'tkinter'",
                 "W: no module named 'sqlite3'", "W: no module named 'pyimod02_importers'"]
        self.assertEqual(_parse_lines(lines), [])

    def test_removed_and_python2_stdlib_names_are_never_targets(self):
        # Not in sys.stdlib_module_names on a current Python, so they need their own list.
        names = ("imp", "uu", "test", "tkFileDialog", "FileDialog", "tkMessageBox", "Tkinter",
                 "gdbm", "dumbdbm", "anydbm", "cPickle", "ConfigParser", "urllib2", "urlparse",
                 "httplib", "Queue", "SocketServer", "xmlrpclib", "HTMLParser", "cookielib")
        for name in names:
            line = "missing module named %s - imported by somepkg (delayed, conditional)" % name
            self.assertEqual(_parse_lines([line]), [], line)

    def test_other_interpreter_and_other_platform_names_are_never_targets(self):
        # Jython (java, org), OpenVMS (vms_lib), macOS (Foundation, AppKit, objc): optional
        # branches of stdlib and library code that a Windows CPython never takes.
        for name in ("java", "java.lang", "org.python.core", "vms_lib", "Foundation", "AppKit",
                     "objc", "Cocoa", "Quartz", "CoreFoundation"):
            line = "missing module named '%s' - imported by platform (delayed)" % name
            self.assertEqual(_parse_lines([line]), [], line)

    def test_excluded_module_lines_are_never_targets(self):
        # PyInstaller prints "excluded module named X" for modules that were removed on purpose.
        # Both matchers only look for "no module named" / "missing module named", so a future
        # regex change must not start installing these.
        for name in ("_frozen_importlib", "xlrd", "pandas", "tkinter"):
            line = "excluded module named %s - imported by importlib (top-level)" % name
            self.assertEqual(_parse_lines([line]), [], line)

    def test_a_real_dependency_next_to_the_noise_is_still_a_target(self):
        # The filter must not swallow the real thing: xlrd is not stdlib, not internal, not installed.
        lines = HELLO_WORLD_WARN_6X + [
            r"missing module named xlrd - imported by C:\app\app.py (delayed)",
            "missing module named 'PIL.Image' - imported by app (top-level)",
        ]
        self.assertEqual(_parse_lines(lines), ["xlrd", "pillow"])

    def test_future_stays_a_target(self):
        # `future` is a real PyPI package that the field-report run needed; it must not be
        # mistaken for a Python 2 stdlib name.
        self.assertEqual(
            _parse_lines(["missing module named future - imported by app (top-level)"]),
            ["future"])


class StdlibListFallbackTest(unittest.TestCase):
    """Python before 3.10 has no sys.stdlib_module_names; the filter must still work there."""

    def _without_stdlib_list(self, lines, installed=None):
        with mock.patch.object(sys, "stdlib_module_names", None, create=True):
            return _parse_lines(lines, installed=installed)

    def test_stdlib_package_found_by_the_interpreter_is_filtered(self):
        lines = ["missing module named multiprocessing.Pool - imported by app (top-level)",
                 "missing module named sqlite3 - imported by app (top-level)",
                 "missing module named json - imported by app (top-level)"]
        self.assertEqual(self._without_stdlib_list(lines), [])

    def test_unknown_name_is_still_a_target(self):
        lines = ["missing module named definitely_not_installed_xyz - imported by app (delayed)"]
        self.assertEqual(self._without_stdlib_list(lines),
                         ["definitely_not_installed_xyz"])

    def test_package_in_site_packages_is_not_taken_for_stdlib(self):
        with tempfile.TemporaryDirectory() as tmp:
            pkg = Path(tmp) / "site-packages" / "fakethirdparty_xyz"
            pkg.mkdir(parents=True)
            (pkg / "__init__.py").write_text("", encoding="utf-8")
            with mock.patch.object(sys, "path", [str(pkg.parent)] + sys.path):
                result = self._without_stdlib_list(
                    ["missing module named fakethirdparty_xyz - imported by app (delayed)"])
        self.assertEqual(result, ["fakethirdparty_xyz"])


class InstalledTopLevelTest(unittest.TestCase):
    """`X.attr` is a missing attribute or submodule of X; installing X cannot supply it."""

    def test_dotted_name_of_an_installed_package_is_skipped(self):
        # Real line from a plotly build: plotly is installed, plotly.colors.sequential is the
        # missing "module" (really an attribute set up at import time).
        line = ("missing module named plotly.colors.sequential - imported by plotly.colors "
                "(top-level), plotly.express._core (top-level)")
        self.assertEqual(_parse_lines([line], installed=("plotly",)), [])

    def test_quoted_dotted_name_of_an_installed_package_is_skipped(self):
        line = "missing module named 'pandas.core' - imported by app (conditional)"
        self.assertEqual(_parse_lines([line], installed=("pandas",)), [])

    def test_dotted_name_of_a_missing_package_is_still_a_target(self):
        line = "missing module named 'pyarrow.compute' - imported by app (top-level)"
        self.assertEqual(_parse_lines([line], installed=()), ["pyarrow"])

    def test_dotted_name_uses_the_translated_package_only_when_not_installed(self):
        line = "missing module named PIL.Image - imported by app (top-level)"
        self.assertEqual(_parse_lines([line], installed=()), ["pillow"])
        self.assertEqual(_parse_lines([line], installed=("PIL",)), [])

    def test_undotted_name_is_a_target_even_if_it_resolves(self):
        # Unchanged on purpose: a bare name PyInstaller calls missing is still handed to warnfix,
        # so the cascade signal for a module the provider cannot supply is not weakened.
        line = "missing module named xlrd - imported by app (delayed)"
        self.assertEqual(_parse_lines([line], installed=("xlrd",)), ["xlrd"])

    def test_a_failing_lookup_counts_as_not_installed(self):
        line = "missing module named 'weird.sub' - imported by app (top-level)"
        for exc in (ValueError("x"), ImportError("x"), ModuleNotFoundError("x"), AttributeError("x")):
            with tempfile.TemporaryDirectory() as tmp:
                warn_path = Path(tmp) / "warn-env.txt"
                warn_path.write_text(line + "\n", encoding="utf-8")
                with mock.patch.object(importlib.util, "find_spec", side_effect=exc):
                    self.assertEqual(parse_warn_file(str(warn_path)), ["weird"], repr(exc))

    def test_the_lookup_never_imports_anything(self):
        # find_spec on a top-level name must not run the package's code.
        with tempfile.TemporaryDirectory() as tmp:
            marker = Path(tmp) / "imported.txt"
            pkg = Path(tmp) / "boom_pkg_xyz"
            pkg.mkdir()
            (pkg / "__init__.py").write_text(
                "open(%r, 'w').write('x')\n" % str(marker), encoding="utf-8")
            with mock.patch.object(sys, "path", [tmp] + sys.path):
                _parse_lines(["missing module named boom_pkg_xyz.sub - imported by app (delayed)"],
                             installed=None)
            self.assertFalse(marker.exists())
            sys.modules.pop("boom_pkg_xyz", None)


# Real warn-file lines from a PyInstaller 6.22.3 build of `import pandas as pd; print(df.sum())`,
# one line per name the pre-Item-64-slice-2 parser sent to warnfix, importer lists shortened to the
# first three and build-machine paths left out. Every importer is pandas or numpy: pandas lazy-imports
# its optional backends (Excel readers, SQL, HDF, plotting, clipboard) from functions, under
# `if`, or in try-except, and a few as plain top-level imports in submodules nobody uses.
# Field report 2026-08/09: warnfix installed pyarrow, numba, tables, sqlalchemy, matplotlib, qtpy...
# for a program that only uses pandas, took more than 30 minutes and tried PyQt4 and PyQt5/6 together.
PANDAS_WARN_6X = [
    "missing module named numba - imported by pandas.core.util.numba_ (delayed, conditional), pandas.core._numba.executor (delayed, conditional), pandas.core.groupby.numba_ (delayed, conditional)",
    "missing module named 'numba.extending' - imported by pandas.core._numba.kernels.sum_ (top-level)",
    "missing module named numexpr - imported by pandas.core.computation.expressions (conditional), pandas.core.computation.engines (delayed)",
    "missing module named pyarrow - imported by pandas.core.arrays._arrow_string_mixins (conditional), pandas.core.arrays.masked (delayed), pandas.core.arrays.boolean (delayed, conditional)",
    "missing module named threadpoolctl - imported by numpy.lib._utils_impl (delayed, optional)",
    "missing module named typing_extensions - imported by numpy._typing._nested_sequence (conditional), numpy.random.bit_generator (top-level)",
    "missing module named scipy - imported by pandas.core.dtypes.common (delayed, conditional, optional), pandas.core.missing (delayed)",
    "missing module named traitlets - imported by pandas.io.formats.printing (delayed, conditional)",
    "missing module named IPython - imported by pandas.io.formats.printing (delayed)",
    "missing module named botocore - imported by pandas.io.common (delayed, conditional, optional)",
    "missing module named xlsxwriter - imported by pandas.io.excel._xlsxwriter (delayed)",
    "missing module named openpyxl - imported by pandas.io.excel._openpyxl (delayed, conditional)",
    "missing module named odf - imported by pandas.io.excel._odfreader (conditional)",
    "missing module named xlrd - imported by pandas.io.excel._xlrd (delayed, conditional), pandas.io.excel._base (delayed, conditional)",
    "missing module named pyxlsb - imported by pandas.io.excel._pyxlsb (delayed, conditional)",
    "missing module named python_calamine - imported by pandas.io.excel._calamine (delayed, conditional)",
    "missing module named matplotlib - imported by pandas.plotting._core (conditional)",
    "missing module named markupsafe - imported by pandas.io.formats.style_render (top-level)",
    "missing module named PyQt4 - imported by pandas.io.clipboard (delayed, conditional, optional)",
    "missing module named qtpy - imported by pandas.io.clipboard (delayed, conditional, optional)",
    "missing module named adbc_driver_manager - imported by pandas.io.sql (delayed)",
    "missing module named sqlalchemy - imported by pandas.io.sql (delayed, conditional)",
    "missing module named tables - imported by pandas.io.pytables (delayed, conditional)",
    "missing module named lxml - imported by pandas.io.xml (conditional)",
    "missing module named fsspec - imported by pandas.io.orc (conditional)",
    "missing module named psutil - imported by numpy.testing._private.utils (delayed, optional)",
    "missing module named win32pdh - imported by numpy.testing._private.utils (delayed, conditional)",
    "missing module named yaml - imported by numpy.__config__ (delayed)",
    "missing module named bs4 - imported by pandas.io.html (delayed)",
    "missing module named pytest - imported by pandas._testing (delayed, optional)",
    "missing module named charset_normalizer - imported by numpy.f2py.crackfortran (optional)",
    "missing module named Foundation - imported by pandas.io.clipboard (delayed, conditional, optional)",
    "missing module named AppKit - imported by pandas.io.clipboard (delayed, conditional, optional)",
]

# Real lines from the CI plotly scenario (tests/selfapps_collect.ps1, `real` lane): the build runs
# with --collect-submodules=plotly, so PyInstaller analyses every plotly and narwhals submodule and
# lists their optional backends, several as (top-level) imports inside the unused submodule.
PLOTLY_WARN_6X = [
    "missing module named pyarrow - imported by narwhals.dependencies (conditional), narwhals._native (conditional), narwhals._utils (delayed, conditional)",
    "missing module named polars - imported by narwhals.dependencies (conditional), narwhals._native (conditional), narwhals._utils (conditional)",
    "missing module named numpy - imported by narwhals.typing (conditional), narwhals._arrow.dataframe (delayed), narwhals._pandas_like.dataframe (top-level)",
    "missing module named duckdb - imported by narwhals.dependencies (conditional), narwhals._native (conditional), narwhals._arrow.dataframe (delayed, conditional)",
    "missing module named sqlframe - imported by narwhals._native (conditional)",
    "missing module named cupy - imported by narwhals._pandas_like.utils (delayed, conditional)",
    "missing module named modin - imported by narwhals.dependencies (conditional)",
    "missing module named dask - imported by narwhals.dependencies (conditional), narwhals._utils (delayed, conditional)",
    "missing module named 'ibis.expr' - imported by narwhals._ibis.dataframe (top-level), narwhals._ibis.utils (top-level), narwhals._ibis.expr_dt (conditional)",
    "missing module named skimage - imported by plotly.figure_factory._ternary_contour (top-level)",
    "missing module named statsmodels - imported by plotly.express.trendline_functions (delayed)",
    "missing module named sphinx - imported by plotly.io._sg_scraper (delayed, optional)",
    "missing module named kaleido - imported by plotly.io._kaleido (delayed), plotly.io._sg_scraper (delayed, optional)",
    "missing module named choreographer - imported by plotly.io._kaleido (delayed, conditional)",
    "missing module named ipywidgets - imported by plotly.graph_objects (delayed, conditional, optional), plotly.graph_objs (delayed, conditional, optional)",
    "missing module named anywidget - imported by plotly.basewidget (top-level)",
    "missing module named traitlets - imported by plotly.basewidget (top-level)",
    "missing module named PIL - imported by _plotly_utils.data_utils (optional)",
    "missing module named xarray - imported by plotly.express._imshow (optional)",
]


class LibraryImportsAreNotTargetsTest(unittest.TestCase):
    """Item 64 slice 2 / README REQ-005.9: a name only an installed package imports is not ours to install.

    A missing module is a dependency of the user's program only when the user's own code imports
    it. Whatever else is missing is an optional backend of a library that the installer already
    resolved with that library's own metadata. The importer list on the warn-file line says who
    asked: the stdlib and installed packages (module names that resolve into site-packages, or a
    path inside it) are the library's, anything else is the user's.
    """

    def test_real_pandas_warn_lines_yield_no_install_target(self):
        self.assertEqual(
            _parse_lines(PANDAS_WARN_6X, installed=("pandas", "numpy")), [])

    def test_real_plotly_warn_lines_yield_no_install_target(self):
        self.assertEqual(
            _parse_lines(PLOTLY_WARN_6X, installed=("plotly", "narwhals", "_plotly_utils")), [])

    def test_top_level_import_inside_a_library_is_not_a_target(self):
        # plotly.basewidget imports traitlets at the top of a module nobody loads by default.
        lines = ["missing module named traitlets - imported by plotly.basewidget (top-level)"]
        self.assertEqual(_parse_lines(lines, installed=("plotly",)), [])

    def test_the_users_own_delayed_import_is_a_target(self):
        lines = [r"missing module named xlrd - imported by C:\app\app.py (delayed)"]
        self.assertEqual(_parse_lines(lines, installed=("pandas",)), ["xlrd"])

    def test_the_users_own_top_level_import_is_a_target(self):
        lines = [r"missing module named requests - imported by C:\app\app.py (top-level)"]
        self.assertEqual(_parse_lines(lines), ["requests"])

    def test_the_users_own_conditional_import_is_a_target(self):
        lines = [r"missing module named colorama - imported by C:\app\app.py (conditional)"]
        self.assertEqual(_parse_lines(lines), ["colorama"])

    def test_one_user_importer_among_library_importers_makes_it_a_target(self):
        lines = [r"missing module named xlrd - imported by pandas.io.excel._xlrd (delayed, conditional), "
                 r"pandas.io.excel._base (delayed, conditional), C:\app\app.py (delayed)"]
        self.assertEqual(_parse_lines(lines, installed=("pandas",)), ["xlrd"])

    def test_a_helper_module_next_to_the_script_counts_as_the_users(self):
        lines = ["missing module named requests - imported by helper (top-level)"]
        self.assertEqual(_parse_lines(lines, local=("helper",)), ["requests"])

    def test_a_submodule_of_the_users_own_package_counts_as_the_users(self):
        lines = ["missing module named requests - imported by mypkg.sub.tools (delayed)"]
        self.assertEqual(_parse_lines(lines, local=("mypkg",)), ["requests"])

    def test_an_importer_nothing_can_locate_counts_as_the_users(self):
        # Fail toward installing: only an importer proven to be the stdlib or an installed
        # package is trusted to be optional.
        lines = ["missing module named requests - imported by mystery_module (delayed)"]
        self.assertEqual(_parse_lines(lines), ["requests"])

    @unittest.skipUnless(hasattr(sys, "stdlib_module_names"), "needs Python 3.10+")
    def test_a_stdlib_importer_is_not_the_users(self):
        lines = ["missing module named foo_xyz - imported by shutil (delayed), tarfile (conditional)"]
        self.assertEqual(_parse_lines(lines), [])

    def test_a_runtime_hook_inside_site_packages_is_not_the_users(self):
        lines = [r"missing module named foo_xyz - imported by C:\env\Lib\site-packages\PyInstaller"
                 r"\hooks\rthooks\pyi_rth_foo.py (delayed)"]
        self.assertEqual(_parse_lines(lines), [])

    def test_a_conda_env_path_inside_site_packages_is_not_the_users(self):
        lines = [r"missing module named foo_xyz - imported by C:\Miniconda3\envs\app\Lib\site-packages"
                 r"\somepkg\mod.py (conditional)"]
        self.assertEqual(_parse_lines(lines), [])

    def test_the_users_path_with_spaces_and_parentheses_is_read_whole(self):
        lines = [r"missing module named requests - imported by C:\Program Files (x86)\My App\app.py (top-level)"]
        self.assertEqual(_parse_lines(lines), ["requests"])

    def test_the_users_optional_only_import_is_still_skipped(self):
        # Unchanged: a try-except guard in the user's own code is resilient by design.
        lines = [r"missing module named foo_xyz - imported by C:\app\app.py (optional)"]
        self.assertEqual(_parse_lines(lines), [])

    def test_a_line_without_an_importer_list_keeps_the_old_rule(self):
        # Unknown shape: stay conservative, the kind in the parentheses decides as before.
        self.assertEqual(
            _parse_lines(["missing module named foo_xyz (delayed)"]), ["foo_xyz"])
        self.assertEqual(_parse_lines(["missing module named foo_xyz (optional)"]), [])

    def test_the_5x_format_is_unaffected(self):
        self.assertEqual(_parse_lines(["W: no module named 'foo_xyz'"]), ["foo_xyz"])

    def test_translation_still_applies_to_the_users_import(self):
        lines = [r"missing module named cv2 - imported by C:\app\app.py (top-level)"]
        self.assertEqual(_parse_lines(lines), ["opencv"])


class ImporterOwnershipTest(unittest.TestCase):
    """Item 64 slice 2 review follow-up: what counts as an installed package, and what is the user's.

    Two ways the library-owned test could swallow the user's own import, found in review of the
    importer rule: a folder whose name merely ends in "-packages", and a user module that borrows
    a standard library name (a local statistics.py, test.py or types.py).
    """

    def test_a_project_folder_ending_in_packages_is_still_the_users(self):
        lines = [r"missing module named requests - imported by C:\my-packages\app\app.py (top-level)"]
        self.assertEqual(_parse_lines(lines), ["requests"])

    def test_a_project_folder_that_only_starts_with_site_packages_is_still_the_users(self):
        lines = [r"missing module named requests - imported by C:\site-packages-demo\app.py (delayed)"]
        self.assertEqual(_parse_lines(lines), ["requests"])

    def test_a_helper_module_in_a_folder_ending_in_packages_is_still_the_users(self):
        lines = ["missing module named requests - imported by helper (top-level)"]
        self.assertEqual(
            _parse_lines(lines, origins={"helper": r"C:\my-packages\helper.py"}), ["requests"])

    def test_dist_packages_is_an_installed_package_folder(self):
        lines = ["missing module named foo_xyz - imported by /usr/lib/python3/dist-packages/pkg/mod.py (delayed)"]
        self.assertEqual(_parse_lines(lines), [])

    def test_the_folder_name_is_matched_whatever_the_case_and_slash(self):
        lines = [r"missing module named foo_xyz - imported by C:\Env\Lib\Site-Packages/pkg/mod.py (delayed)"]
        self.assertEqual(_parse_lines(lines), [])

    def test_a_module_resolved_into_site_packages_is_installed(self):
        lines = ["missing module named foo_xyz - imported by pkg.mod (delayed)"]
        self.assertEqual(
            _parse_lines(lines, origins={"pkg": r"C:\env\Lib\site-packages\pkg\__init__.py"}), [])

    def test_a_local_module_named_like_a_stdlib_module_is_still_the_users(self):
        lines = ["missing module named requests - imported by statistics (top-level)"]
        self.assertEqual(
            _parse_lines(lines, origins={"statistics": r"C:\app\statistics.py"}), ["requests"])

    def test_a_local_code_module_is_still_the_users(self):
        # "code" is a standard library name and a plausible name for a user's own helper.
        lines = ["missing module named requests - imported by code (delayed)"]
        self.assertEqual(_parse_lines(lines, origins={"code": r"C:\app\code.py"}), ["requests"])

    @unittest.skipUnless(hasattr(sys, "stdlib_module_names"), "needs Python 3.10+")
    def test_the_real_stdlib_module_is_not_the_users(self):
        lines = ["missing module named foo_xyz - imported by statistics (delayed)"]
        real = os.path.join(sys.base_prefix, "Lib", "statistics.py")
        self.assertEqual(_parse_lines(lines, origins={"statistics": real}), [])

    @unittest.skipUnless(hasattr(sys, "stdlib_module_names"), "needs Python 3.10+")
    def test_frozen_and_builtin_stdlib_modules_are_not_the_users(self):
        for where in ("frozen", "built-in"):
            lines = ["missing module named foo_xyz - imported by posixpath (delayed)"]
            self.assertEqual(_parse_lines(lines, origins={"posixpath": where}), [], where)


class ProviderNameTest(unittest.TestCase):
    """README REQ-005.9: the repair installs a module under the name of the index the provider installs from.

    Real-world program ascii_art_opencv (Item 136, run 50218579852): under uv the repair asked PyPI for "opencv", the
    conda-forge name, which PyPI does not have, so cv2 was never installed. A pip-based provider (uv, venv, embed) needs
    PyPI's name, opencv-python; conda keeps conda-forge's. A call with no provider keeps the old output.
    """

    LINES = [_warn6("cv2"), _warn6("PIL")]

    def _with(self, provider):
        with tempfile.TemporaryDirectory() as tmp:
            warn_path = Path(tmp) / "warn-env.txt"
            warn_path.write_text("\n".join(self.LINES) + "\n", encoding="utf-8")
            with mock.patch.object(importlib.util, "find_spec", side_effect=lambda *a, **k: None):
                return parse_warn_file(str(warn_path), provider)

    def test_pip_based_providers_get_the_pypi_name(self):
        for provider in ("uv", "venv", "embed", "UV"):
            self.assertEqual(self._with(provider), ["opencv-python", "pillow"], provider)

    def test_conda_keeps_the_conda_forge_name(self):
        self.assertEqual(self._with("conda"), ["opencv", "pillow"])

    def test_no_provider_keeps_the_old_output(self):
        self.assertEqual(self._with(None), ["opencv", "pillow"])

    def test_the_script_reads_the_provider_from_its_second_argument(self):
        # The batch runs the helper as `~parse_warn.py <env> <provider>` from the app folder, where build\<env>\ lives.
        with tempfile.TemporaryDirectory() as tmp:
            build = Path(tmp) / "build" / "envx"
            build.mkdir(parents=True)
            (build / "warn-envx.txt").write_text(_warn6("cv2", "app") + "\n", encoding="utf-8")
            outs = {}
            for args in (["envx", "uv"], ["envx", "conda"], ["envx"]):
                proc = subprocess.run([sys.executable, "-I", str(PARSE_WARN)] + args, cwd=tmp,
                                      capture_output=True, text=True, timeout=60)
                self.assertEqual(proc.returncode, 0, proc.stderr)
                outs[" ".join(args)] = proc.stdout.split()
        self.assertEqual(outs, {"envx uv": ["opencv-python"], "envx conda": ["opencv"], "envx": ["opencv"]})

    def test_the_warnfix_call_passes_the_provider(self):
        # The repair dispatch installs with uv, pip or conda from HP_ENV_MODE, so the helper must be told the same mode.
        bat = (REPO / "run_setup.bat").read_text(encoding="utf-8", errors="replace")
        calls = re.findall(r'(?m)^\s*"%HP_PY%" ~parse_warn\.py "%ENVNAME%"(.*)> "~missing_modules\.txt"', bat)
        self.assertEqual(len(calls), 1, "expected one warnfix call of ~parse_warn.py that writes ~missing_modules.txt")
        self.assertEqual(calls[0].strip(), '"%HP_ENV_MODE%"', "the warnfix call does not pass the provider")


class ParseWarnPayloadSync(unittest.TestCase):
    def test_embedded_base64_matches_source(self):
        bat = (REPO / "run_setup.bat").read_text(encoding="utf-8", errors="replace")
        m = re.search(r'set "HP_PARSE_WARN=([A-Za-z0-9+/=]+)"', bat)
        self.assertIsNotNone(m, "HP_PARSE_WARN payload not found in run_setup.bat")
        decoded = base64.b64decode(m.group(1)).decode("utf-8")
        source = PARSE_WARN.read_text(encoding="utf-8")
        self.assertEqual(
            decoded, source,
            "HP_PARSE_WARN base64 is out of sync with tools/parse_warn.py; re-encode it.",
        )


if __name__ == "__main__":
    unittest.main()
