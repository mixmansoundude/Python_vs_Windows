"""Tests for tools/pep723_writeback.py -- REQ-005.11 PEP 723 header write-back.

Covers read_packages/strip_pep723_block logic, main()'s skip-condition branches
that do not require a real uv binary, the strip-and-retry / restore-on-double-
failure sequence (via a mocked subprocess.run), and the base64
HP_PEP723_WRITEBACK payload sync (byte-equality of the embedded payload vs this
source -- mirrors PayloadSync in test_collect_submodules.py /
test_hidden_import_scan.py).
"""
import base64
import contextlib
import io
import os
import re
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from tools.pep723_writeback import (
    main,
    read_packages,
    run_uv_add,
    strip_pep723_block,
)

REPO = Path(__file__).resolve().parent.parent
SOURCE = REPO / "tools" / "pep723_writeback.py"


class ReadPackages(unittest.TestCase):
    def _write(self, tmp, text):
        p = Path(tmp) / "pkgs.txt"
        p.write_text(text, encoding="utf-8")
        return str(p)

    def test_blank_and_comment_lines_ignored(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = self._write(tmp, "requests\n\n# a comment\ncertifi\n   \n#another\n")
            self.assertEqual(read_packages(path), ["requests", "certifi"])

    def test_missing_file_returns_empty(self):
        self.assertEqual(read_packages("/nonexistent/path/pkgs.txt"), [])

    def test_whitespace_stripped(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = self._write(tmp, "  requests  \n\tclick\t\n")
            self.assertEqual(read_packages(path), ["requests", "click"])

    def test_pip_directives_filtered(self):
        # -e, -r, --hash, --index-url etc. are not PEP 508 specs and make uv's
        # clap parser exit 2 (the same code used to detect a malformed existing
        # header) -- confirmed directly against a real uv binary. Must be
        # filtered so a user's own requirements.txt containing one of these
        # doesn't cause main() to wrongly strip a valid header.
        with tempfile.TemporaryDirectory() as tmp:
            path = self._write(
                tmp,
                "requests\n-e .\n--hash=sha256:deadbeef\n-r other.txt\ncertifi\n",
            )
            self.assertEqual(read_packages(path), ["requests", "certifi"])


class ReadPackagesOneSpecPerPackage(unittest.TestCase):
    """Item 138, README REQ-005.1.19: `uv add --script` keeps only the last of two lines for one package, so the
    header lost the other bound. The lines of one package go to uv as one spec."""

    def _read(self, *items):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "pkgs.txt"
            p.write_text("\n".join(items) + "\n", encoding="utf-8")
            return read_packages(str(p))

    def test_two_bounds_become_one_spec(self):
        self.assertEqual(self._read("six>=1.16.0", "certifi", "six<1.17.0"), ["six>=1.16.0,<1.17.0", "certifi"])

    def test_the_name_matches_in_any_case_and_punctuation(self):
        self.assertEqual(self._read("Typing_Extensions>=4", "typing-extensions<5"), ["Typing_Extensions>=4,<5"])

    def test_a_bare_line_adds_nothing(self):
        self.assertEqual(self._read("six", "six==1.16.0"), ["six==1.16.0"])

    def test_extras_are_kept(self):
        self.assertEqual(self._read("pandas[excel]", "pandas==2.2.0"), ["pandas[excel]==2.2.0"])

    def test_marker_lines_and_single_lines_stay_as_written(self):
        items = ['numpy<2; python_version<"3.9"', 'numpy>=2; python_version>="3.9"', "requests >= 2.0"]
        self.assertEqual(self._read(*items), items)


class StripPep723Block(unittest.TestCase):
    def test_removes_simple_block(self):
        text = (
            "# /// script\n"
            "# requires-python = \">=3.11\"\n"
            "# dependencies = [\"requests\"]\n"
            "# ///\n"
            "\n"
            "print('hello')\n"
        )
        self.assertEqual(strip_pep723_block(text), "\nprint('hello')\n")

    def test_no_block_returns_unchanged(self):
        text = "print('hello')\n"
        self.assertEqual(strip_pep723_block(text), text)

    def test_tolerates_trailing_whitespace_on_closing_fence(self):
        # astral-sh/uv#10918: a closing fence with trailing whitespace is
        # invalid to uv's strict parser but must still be recognized here.
        text = (
            "# /// script\n"
            "# dependencies = [\"requests\"]\n"
            "# ///   \n"
            "print('hello')\n"
        )
        self.assertEqual(strip_pep723_block(text), "print('hello')\n")

    def test_preserves_code_after_block(self):
        text = (
            "# /// script\n"
            "# dependencies = []\n"
            "# ///\n"
            "import requests\n"
            "requests.get('https://example.com')\n"
        )
        result = strip_pep723_block(text)
        self.assertNotIn("# /// script", result)
        self.assertIn("import requests", result)
        self.assertIn("requests.get", result)

    def test_stray_leftover_fence_not_left_behind(self):
        # A lazy strip could leave a stray closing fence, which newer uv
        # treats as a hard error (astral-sh/uv#19544 duplicate-block rejection).
        text = "# /// script\n# dependencies = []\n# ///\nprint(1)\n"
        result = strip_pep723_block(text)
        self.assertEqual(result.count("# ///"), 0)


class MainSkipConditions(unittest.TestCase):
    def test_bad_args(self):
        self.assertEqual(main([]), 1)
        self.assertEqual(main(["only_one_arg"]), 1)

    def test_empty_packages_file_skips_without_touching_entry(self):
        with tempfile.TemporaryDirectory() as tmp:
            entry = Path(tmp) / "app.py"
            entry.write_text("print('hi')\n", encoding="utf-8")
            pkgs = Path(tmp) / "pkgs.txt"
            pkgs.write_text("# nothing here\n\n", encoding="utf-8")
            before = entry.read_bytes()
            with patch("tools.pep723_writeback.subprocess.run") as mock_run:
                rc = main([str(entry), "uv", "python3", str(pkgs)])
            mock_run.assert_not_called()
            self.assertEqual(rc, 0)
            self.assertEqual(entry.read_bytes(), before)

    def test_non_utf8_entry_skips_without_invoking_uv(self):
        with tempfile.TemporaryDirectory() as tmp:
            entry = Path(tmp) / "app.py"
            # A byte sequence that is not valid UTF-8 (lone continuation byte).
            entry.write_bytes(b"print('hi')\n\x93\x94\n")
            pkgs = Path(tmp) / "pkgs.txt"
            pkgs.write_text("requests\n", encoding="utf-8")
            before = entry.read_bytes()
            with patch("tools.pep723_writeback.subprocess.run") as mock_run:
                rc = main([str(entry), "uv", "python3", str(pkgs)])
            mock_run.assert_not_called()
            self.assertEqual(rc, 0)
            self.assertEqual(entry.read_bytes(), before)

    def test_lockfile_sidecar_skips_without_invoking_uv(self):
        with tempfile.TemporaryDirectory() as tmp:
            entry = Path(tmp) / "app.py"
            entry.write_text("print('hi')\n", encoding="utf-8")
            (Path(tmp) / "app.py.lock").write_text("", encoding="utf-8")
            pkgs = Path(tmp) / "pkgs.txt"
            pkgs.write_text("requests\n", encoding="utf-8")
            before = entry.read_bytes()
            with patch("tools.pep723_writeback.subprocess.run") as mock_run:
                rc = main([str(entry), "uv", "python3", str(pkgs)])
            mock_run.assert_not_called()
            self.assertEqual(rc, 0)
            self.assertEqual(entry.read_bytes(), before)


class MainUvDispatch(unittest.TestCase):
    """Exercise main()'s uv-invocation branches via a mocked subprocess.run,
    so these do not depend on a real uv binary being present."""

    def _entry_and_pkgs(self, tmp, entry_text="print('hi')\n"):
        entry = Path(tmp) / "app.py"
        entry.write_text(entry_text, encoding="utf-8")
        pkgs = Path(tmp) / "pkgs.txt"
        pkgs.write_text("requests\n", encoding="utf-8")
        return entry, pkgs

    def test_success_prints_ok_with_count(self):
        with tempfile.TemporaryDirectory() as tmp:
            entry, pkgs = self._entry_and_pkgs(tmp)
            with patch("tools.pep723_writeback.subprocess.run") as mock_run:
                mock_run.return_value.returncode = 0
                mock_run.return_value.stderr = ""
                with patch("builtins.print") as mock_print:
                    rc = main([str(entry), "uv", "python3", str(pkgs)])
            self.assertEqual(rc, 0)
            mock_print.assert_called_once_with("OK:1")

    def test_malformed_header_strip_and_retry_succeeds(self):
        with tempfile.TemporaryDirectory() as tmp:
            entry, pkgs = self._entry_and_pkgs(
                tmp,
                entry_text="# /// script\nbroken toml (((\n# ///\nprint('hi')\n",
            )
            calls = {"n": 0}

            def fake_run(cmd, capture_output, text, timeout=None):
                calls["n"] += 1
                result = unittest.mock.Mock()
                result.returncode = 2 if calls["n"] == 1 else 0
                result.stderr = ""
                return result

            with patch("tools.pep723_writeback.subprocess.run", side_effect=fake_run):
                with patch("builtins.print") as mock_print:
                    rc = main([str(entry), "uv", "python3", str(pkgs)])
            self.assertEqual(rc, 0)
            self.assertEqual(calls["n"], 2)
            mock_print.assert_called_once_with("OK:1")
            # The block was stripped before the retry.
            self.assertNotIn("# /// script", entry.read_text(encoding="utf-8"))

    def test_double_failure_restores_original_content(self):
        with tempfile.TemporaryDirectory() as tmp:
            original = "# /// script\nbroken toml (((\n# ///\nprint('hi')\n"
            entry, pkgs = self._entry_and_pkgs(tmp, entry_text=original)

            def fake_run(cmd, capture_output, text, timeout=None):
                result = unittest.mock.Mock()
                result.returncode = 2
                result.stderr = ""
                return result

            with patch("tools.pep723_writeback.subprocess.run", side_effect=fake_run):
                with patch("builtins.print") as mock_print:
                    rc = main([str(entry), "uv", "python3", str(pkgs)])
            self.assertEqual(rc, 1)
            mock_print.assert_called_once_with("ERROR:strip_retry_failed:2")
            # Original (still-malformed) content must be restored byte-for-byte.
            self.assertEqual(entry.read_text(encoding="utf-8"), original)

    def test_malformed_header_strip_and_retry_preserves_crlf(self):
        # Regression test: a text-mode read without newline="" would collapse
        # all CRLF in the file to LF before the stripped write, silently
        # violating the "no line-ending normalization, anywhere, ever" rule.
        with tempfile.TemporaryDirectory() as tmp:
            entry, pkgs = self._entry_and_pkgs(tmp)
            entry.write_bytes(
                b"# /// script\r\nbroken toml (((\r\n# ///\r\nprint('hi')\r\n"
            )
            calls = {"n": 0}

            def fake_run(cmd, capture_output, text, timeout=None):
                calls["n"] += 1
                result = unittest.mock.Mock()
                result.returncode = 2 if calls["n"] == 1 else 0
                result.stderr = ""
                return result

            with patch("tools.pep723_writeback.subprocess.run", side_effect=fake_run):
                with patch("builtins.print"):
                    rc = main([str(entry), "uv", "python3", str(pkgs)])
            self.assertEqual(rc, 0)
            after = entry.read_bytes()
            self.assertIn(b"\r\n", after)
            self.assertNotIn(b"# /// script", after)

    def test_double_failure_restore_preserves_crlf(self):
        with tempfile.TemporaryDirectory() as tmp:
            entry, pkgs = self._entry_and_pkgs(tmp)
            original = b"# /// script\r\nbroken toml (((\r\n# ///\r\nprint('hi')\r\n"
            entry.write_bytes(original)

            def fake_run(cmd, capture_output, text, timeout=None):
                result = unittest.mock.Mock()
                result.returncode = 2
                result.stderr = ""
                return result

            with patch("tools.pep723_writeback.subprocess.run", side_effect=fake_run):
                with patch("builtins.print"):
                    rc = main([str(entry), "uv", "python3", str(pkgs)])
            self.assertEqual(rc, 1)
            self.assertEqual(entry.read_bytes(), original)

    def test_timeout_treated_as_generic_error_no_hang(self):
        with tempfile.TemporaryDirectory() as tmp:
            entry, pkgs = self._entry_and_pkgs(tmp)
            before = entry.read_bytes()
            with patch(
                "tools.pep723_writeback.subprocess.run",
                side_effect=subprocess.TimeoutExpired(cmd="uv", timeout=120),
            ):
                with patch("builtins.print") as mock_print:
                    rc = main([str(entry), "uv", "python3", str(pkgs)])
            self.assertEqual(rc, 1)
            mock_print.assert_called_once_with("ERROR:uv_rc_1")
            self.assertEqual(entry.read_bytes(), before)

    def test_other_nonzero_exit_is_generic_error_no_mutation(self):
        with tempfile.TemporaryDirectory() as tmp:
            entry, pkgs = self._entry_and_pkgs(tmp)
            before = entry.read_bytes()
            with patch("tools.pep723_writeback.subprocess.run") as mock_run:
                mock_run.return_value.returncode = 1
                mock_run.return_value.stderr = "some error"
                with patch("builtins.print") as mock_print:
                    rc = main([str(entry), "uv", "python3", str(pkgs)])
            self.assertEqual(rc, 1)
            mock_print.assert_called_once_with("ERROR:uv_rc_1")
            self.assertEqual(entry.read_bytes(), before)

    def test_run_uv_add_command_shape(self):
        with tempfile.TemporaryDirectory() as tmp:
            entry, _ = self._entry_and_pkgs(tmp)
            with patch("tools.pep723_writeback.subprocess.run") as mock_run:
                mock_run.return_value.returncode = 0
                mock_run.return_value.stderr = ""
                run_uv_add(str(entry), "uv", "python3", ["requests", "click"])
            args, kwargs = mock_run.call_args
            cmd = args[0]
            self.assertEqual(
                cmd,
                ["uv", "add", "--script", str(entry), "-p", "python3", "requests", "click"],
            )
            self.assertTrue(kwargs.get("capture_output"))
            self.assertTrue(kwargs.get("text"))


class UvStderrLogged(unittest.TestCase):
    """Item 73: when `uv add --script` fails, uv's own reason reaches stderr, which the batch
    appends to the setup log (`2>> "%LOG%"`). Before this, the log only said ERROR:uv_rc_1."""

    def _run(self, tmp, results, env=None):
        """results: list of (returncode, stderr) handed out per uv call. Returns (rc, stdout_calls, stderr)."""
        entry = Path(tmp) / "app.py"
        entry.write_text("# /// script\nbroken (((\n# ///\nprint('hi')\n", encoding="utf-8")
        pkgs = Path(tmp) / "pkgs.txt"
        pkgs.write_text("requests\n", encoding="utf-8")
        queue = list(results)

        def fake_run(cmd, capture_output, text, timeout=None):
            code, err = queue.pop(0)
            result = unittest.mock.Mock()
            result.returncode = code
            result.stderr = err
            return result

        captured = io.StringIO()
        keep = {k: v for k, v in os.environ.items() if k != "HP_TEST_PEP723_UV_ERR"}
        keep.update(env or {})
        with patch.dict(os.environ, keep, clear=True):
            with patch("tools.pep723_writeback.subprocess.run", side_effect=fake_run) as mock_run:
                with patch("builtins.print") as mock_print:
                    with contextlib.redirect_stderr(captured):
                        rc = main([str(entry), "uv", "python3", str(pkgs)])
        return rc, mock_print.call_args_list, captured.getvalue(), mock_run

    def test_generic_failure_logs_uv_reason(self):
        with tempfile.TemporaryDirectory() as tmp:
            rc, prints, err, _ = self._run(
                tmp, [(1, "error: No solution found when resolving script dependencies:\n  not-a-real-pkg was not found\n")]
            )
        self.assertEqual(rc, 1)
        self.assertEqual([c.args for c in prints], [("ERROR:uv_rc_1",)])
        self.assertIn("No solution found when resolving script dependencies", err)
        self.assertIn("not-a-real-pkg was not found", err)

    def test_only_the_last_five_nonblank_lines(self):
        text = "".join("line%d\n\n" % n for n in range(1, 9))
        with tempfile.TemporaryDirectory() as tmp:
            _, _, err, _ = self._run(tmp, [(1, text)])
        for n in (4, 5, 6, 7, 8):
            self.assertIn("line%d" % n, err)
        for n in (1, 2, 3):
            self.assertNotIn("line%d" % n, err)

    def test_long_line_is_cut_and_stays_ascii(self):
        with tempfile.TemporaryDirectory() as tmp:
            _, _, err, _ = self._run(tmp, [(1, "caf\u00e9 " + "x" * 500 + "\n")])
        self.assertTrue(err.isascii())
        self.assertLess(max(len(line) for line in err.splitlines()), 260)

    def test_success_with_a_warning_logs_nothing(self):
        # astral-sh/uv#15956: a VIRTUAL_ENV mismatch warning with exit 0 is not a failure.
        with tempfile.TemporaryDirectory() as tmp:
            rc, prints, err, _ = self._run(tmp, [(0, "warning: VIRTUAL_ENV does not match\n")])
        self.assertEqual(rc, 0)
        self.assertEqual([c.args for c in prints], [("OK:1",)])
        self.assertEqual(err, "")

    def test_strip_retry_failure_logs_both_attempts(self):
        with tempfile.TemporaryDirectory() as tmp:
            rc, prints, err, _ = self._run(tmp, [(2, "first attempt: header unparseable\n"), (2, "second attempt: still bad\n")])
        self.assertEqual(rc, 1)
        self.assertEqual([c.args for c in prints], [("ERROR:strip_retry_failed:2",)])
        self.assertIn("first attempt: header unparseable", err)
        self.assertIn("second attempt: still bad", err)

    def test_timeout_reason_is_logged(self):
        with tempfile.TemporaryDirectory() as tmp:
            entry = Path(tmp) / "app.py"
            entry.write_text("print('hi')\n", encoding="utf-8")
            pkgs = Path(tmp) / "pkgs.txt"
            pkgs.write_text("requests\n", encoding="utf-8")
            captured = io.StringIO()
            with patch("tools.pep723_writeback.subprocess.run", side_effect=subprocess.TimeoutExpired(cmd="uv", timeout=120)):
                with patch("builtins.print"):
                    with contextlib.redirect_stderr(captured):
                        main([str(entry), "uv", "python3", str(pkgs)])
        self.assertIn("timeout", captured.getvalue())

    def test_test_hook_fakes_a_uv_failure_without_calling_uv(self):
        # HP_TEST_PEP723_UV_ERR is the CI scenario's way to force a failure: real uv would need a
        # package that installs but cannot be added, which no public package offers.
        with tempfile.TemporaryDirectory() as tmp:
            rc, prints, err, mock_run = self._run(
                tmp, [], env={"HP_TEST_PEP723_UV_ERR": "injected one\ninjected two"}
            )
        self.assertEqual(rc, 1)
        self.assertEqual([c.args for c in prints], [("ERROR:uv_rc_1",)])
        self.assertIn("injected one", err)
        self.assertIn("injected two", err)
        mock_run.assert_not_called()


class PayloadSync(unittest.TestCase):
    def test_embedded_base64_matches_source(self):
        bat = (REPO / "run_setup.bat").read_text(encoding="utf-8", errors="replace")
        m = re.search(r'set "HP_PEP723_WRITEBACK=([A-Za-z0-9+/=]+)"', bat)
        self.assertIsNotNone(m, "HP_PEP723_WRITEBACK payload not found in run_setup.bat")
        decoded = base64.b64decode(m.group(1)).decode("utf-8")
        source = SOURCE.read_text(encoding="utf-8")
        self.assertEqual(
            decoded, source,
            "HP_PEP723_WRITEBACK base64 is out of sync with tools/pep723_writeback.py; re-encode it.",
        )


if __name__ == "__main__":
    unittest.main()
