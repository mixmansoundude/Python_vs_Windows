"""Tests for tools/dep_join.py -- joins the lines one dependency list holds for one package (CLAUDE.md Item 138,
README REQ-005.1.19 and .20). The merge that runs after it is covered by tests/test_dep_merge.py."""
import base64
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from tools.dep_join import join

REPO = Path(__file__).resolve().parent.parent
SOURCE = REPO / "tools" / "dep_join.py"
BAT = REPO / "run_setup.bat"


def joined(*items):
    out, report = join([item + "\n" for item in items], "requirements.txt")
    return [ln.rstrip("\n") for ln in out if ln], report


class Join(unittest.TestCase):
    def test_two_bounds_become_one_line(self):
        out, report = joined("six>=1.16.0", "certifi", "six<1.17.0")
        self.assertEqual(out, ["six>=1.16.0,<1.17.0", "certifi"])
        self.assertEqual(report, ["[INFO] six has more than one line in requirements.txt; the file now holds one line: six>=1.16.0,<1.17.0"])

    def test_the_name_matches_in_any_case_and_punctuation(self):
        self.assertEqual(joined("Typing_Extensions>=4", "typing-extensions<5")[0], ["Typing_Extensions>=4,<5"])

    def test_the_last_exact_pin_replaces_the_other_constraints_and_says_so(self):
        out, report = joined("six>=1.17.0", "six==1.15.0", "six==1.16.0")
        self.assertEqual(out, ["six==1.16.0"])
        self.assertTrue(report[0].startswith("[WARN] six has more than one line"), report)
        self.assertIn(">=1.17.0,==1.15.0 is not used", report[0])

    def test_extras_are_kept(self):
        self.assertEqual(joined("pandas[excel]", "pandas==2.2.0")[0], ["pandas[excel]==2.2.0"])
        self.assertEqual(joined("requests[socks]", "requests[security] >= 2.0")[0], ["requests[security,socks]>=2.0"])

    def test_spaces_and_comments_do_not_hide_a_line(self):
        # Item 145, README REQ-005.1.22: the comments of the joined lines move to the one line that is left
        self.assertEqual(joined("six  # the old one", "six == 1.16.0  # pinned")[0], ["six==1.16.0  # the old one  # pinned"])

    def test_the_comment_of_a_joined_line_is_kept(self):
        out = joined("six>=1.16.0  # floor", "certifi  # certs", "six<1.17.0")[0]
        self.assertEqual(out, ["six>=1.16.0,<1.17.0  # floor", "certifi  # certs"])

    def test_lines_it_does_not_understand_stay_as_written(self):
        items = ['numpy<2; python_version<"3.9"', 'numpy>=2; python_version>="3.9"', "six @ https://example.invalid/six.whl",
                 "six==1.16.0 --hash=sha256:0123", "-r more.txt", "-e .", "git+https://example.invalid/a.git",
                 "git+https://example.invalid/b.git", "./wheels/a.whl", "C:\\wheels\\b.whl", "# six", "# six", ""]
        out, report = join([item + "\n" for item in items], "requirements.txt")
        self.assertEqual(out, [item + "\n" for item in items])
        self.assertEqual(report, [])

    def test_a_line_full_of_spaced_clauses_is_read_quickly(self):
        # CodeQL on PR #587: the space between two clauses could belong to either one, so a line that does not match
        # was tried 2^n ways. A child process with a time limit turns a hang into a failure.
        code = ("from tools.dep_join import join\n"
                "assert join(['six' + '>=1 ' * 40 + '; python_version\\n'], 'x')[1] == []\n")
        try:
            done = subprocess.run([sys.executable, "-c", code], cwd=str(REPO), timeout=20, capture_output=True, text=True)
        except subprocess.TimeoutExpired:
            self.fail("join() did not finish a 40-clause line in 20 seconds")
        self.assertEqual(done.returncode, 0, done.stderr)

    def test_a_bare_name_next_to_a_marker_line_is_not_joined(self):
        items = ["six", 'six==1.16.0; sys_platform == "win32"']
        self.assertEqual(joined(*items), (items, []))

    def test_a_continued_line_is_read_as_one_line(self):
        # CodeRabbit on PR #596: read as separate lines, the backslash ended up in the middle of the joined line
        # and the rewritten requirements.txt no longer installed.
        out = joined("six>=1.16.0\\", ",<1.17.0", "six!=1.16.5")[0]
        self.assertEqual(out, ["six>=1.16.0,<1.17.0,!=1.16.5"])

    def test_a_continued_line_with_a_hash_stays_as_written(self):
        items = ["six==1.16.0 \\", "    --hash=sha256:0123", "six>=1.0"]
        self.assertEqual(joined(*items), (items, []))

    def test_a_comment_line_after_a_backslash_stays_its_own_line(self):
        # CodeRabbit on PR #600, README REQ-005.1.21: it was moved to the end of the joined line
        self.assertEqual(joined("six>=1", "six<2 \\", "# reason")[0], ["six>=1,<2", "# reason"])

    def test_that_comment_line_does_not_take_in_the_line_after_the_joined_one(self):
        # moved there with its backslash, it made pip read the certifi line as part of the comment
        self.assertEqual(joined("six>=1", "certifi", "six<2 \\", "# note \\")[0],
                         ["six>=1,<2", "certifi", "# note \\"])

    def test_a_moved_comment_that_ends_in_a_backslash_does_not_take_in_the_next_line(self):
        # two backslashes on the last line: one is read as a continuation, one is left in the comment, which is
        # harmless there but not once the comment stands above another requirement
        out = joined("six>=1", "certifi", "six<2  # in C:\\\\")[0]
        self.assertEqual(out, ["six>=1,<2  # in C:\\ ", "certifi"])

    def test_the_last_pin_counts_even_when_it_repeats_an_earlier_one(self):
        out, report = joined("six==1.16.0", "six==1.17.0", "six==1.16.0")
        self.assertEqual(out, ["six==1.16.0"])
        self.assertIn("==1.17.0 is not used", report[0])

    def test_a_wildcard_is_not_an_exact_pin(self):
        self.assertEqual(joined("six>=1.16.0", "six==1.*")[0], ["six>=1.16.0,==1.*"])


class Files(unittest.TestCase):
    def run_in(self, files):
        with tempfile.TemporaryDirectory() as tmp:
            for name, data in files.items():
                (Path(tmp) / name).write_bytes(data)
            done = subprocess.run([sys.executable, str(SOURCE)], cwd=tmp, capture_output=True, text=True)
            return done, {p.name: p.read_bytes() for p in Path(tmp).iterdir()}

    def test_bom_line_endings_comments_and_other_bytes_survive_the_rewrite(self):
        before = b"\xef\xbb\xbfsix\r\n# caf\xe9 \xc3\x85\r\ncertifi\r\nsix==1.16.0"
        done, after = self.run_in({"requirements.txt": before})
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(after, {"requirements.txt": b"\xef\xbb\xbfsix==1.16.0\r\n# caf\xe9 \xc3\x85\r\ncertifi\r\n"})

    def test_a_comment_keeps_its_last_byte_when_lines_are_joined(self):
        # CodeRabbit on PR #600: str.strip() also removes U+00A0, the second byte of a UTF-8 "a" with a grave accent
        before = "six>=1.16.0  # voil\u00e0\nsix<1.17.0\n".encode("utf-8")
        done, after = self.run_in({"requirements.txt": before})
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(after["requirements.txt"], "six>=1.16.0,<1.17.0  # voil\u00e0\n".encode("utf-8"))

    def test_a_backslash_in_a_comment_does_not_take_in_the_next_line(self):
        # without the space after it, pip would read the joined line and the certifi line as one
        done, after = self.run_in({"requirements.txt": b"six>=1.16.0  # in C:\\ \nsix<1.17.0\ncertifi\n"})
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(after["requirements.txt"], b"six>=1.16.0,<1.17.0  # in C:\\ \ncertifi\n")

    def test_a_list_with_nothing_to_join_is_not_written(self):
        before = b"six\ncertifi\n"
        done, after = self.run_in({"requirements.txt": before})
        self.assertEqual((done.returncode, done.stdout, after), (0, "", {"requirements.txt": before}))

    def test_a_utf16_file_is_left_alone(self):
        before = "six\r\nsix==1.16.0\r\n".encode("utf-16")
        done, after = self.run_in({"requirements.txt": before})
        self.assertEqual((done.returncode, done.stdout, after), (0, "", {"requirements.txt": before}))

    def test_each_list_is_joined_on_its_own_and_named(self):
        two = b"six>=1.16.0\nsix<1.17.0\n"
        done, after = self.run_in({"~requirements.pyproject.txt": two, "~requirements.pep723.txt": two})
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(set(after.values()), {b"six>=1.16.0,<1.17.0\n"})
        self.assertIn("in pyproject.toml;", done.stdout)
        self.assertIn("in the PEP 723 header;", done.stdout)

    def test_the_records_of_the_last_run_are_joined_without_a_message(self):
        two = b"six>=1.16.0\nsix<1.17.0\n"
        records = ("~dep_base.requirements.txt", "~dep_base.pyproject.txt", "~dep_base.pep723.txt")
        done, after = self.run_in({name: two for name in records})
        self.assertEqual((done.returncode, done.stdout), (0, ""), done.stderr)
        self.assertEqual(after, {name: b"six>=1.16.0,<1.17.0\n" for name in records})

    def test_a_record_from_before_the_join_does_not_read_as_an_edit(self):
        # The first run after the change: the records still hold two lines, the lists are joined now. Nothing was
        # edited, so the exact version in the header must still win.
        two, pin = b"six>=1.16.0\nsix<1.17.0\n", b"six==1.16.0\n"
        files = {"requirements.txt": pin, "~dep_base.requirements.txt": pin,
                 "~requirements.pyproject.txt": two, "~dep_base.pyproject.txt": two,
                 "~requirements.pep723.txt": pin, "~dep_base.pep723.txt": pin}
        with tempfile.TemporaryDirectory() as tmp:
            for name, data in files.items():
                (Path(tmp) / name).write_bytes(data)
            for tool in (SOURCE, REPO / "tools" / "dep_merge.py"):
                done = subprocess.run([sys.executable, str(tool)], cwd=tmp, capture_output=True, text=True)
                self.assertEqual(done.returncode, 0, done.stderr)
            self.assertEqual((Path(tmp) / "requirements.txt").read_bytes().replace(b"\r\n", b"\n"), pin)

    def test_a_list_that_cannot_be_replaced_exits_3(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "requirements.txt").write_bytes(b"six\nsix==1.16.0\n")
            (Path(tmp) / "~dep_join.tmp").mkdir()
            done = subprocess.run([sys.executable, str(SOURCE)], cwd=tmp, capture_output=True, text=True)
        self.assertEqual(done.returncode, 3)
        self.assertIn("dep_join:", done.stderr)


class Wiring(unittest.TestCase):
    def setUp(self):
        self.bat = BAT.read_text(encoding="ascii", errors="replace")

    def test_the_lists_are_joined_before_the_merge_reads_them(self):
        start = self.bat.index("\n:dep_merge_inputs")
        call = self.bat.index("call :dm_join_lines", start)
        self.assertLess(call, self.bat.index("\n:dm_merge", start))
        self.assertIn('call :emit_from_base64 "~dep_join.py" HP_DEP_JOIN', self.bat)

    def test_what_was_joined_is_reported_even_when_a_later_list_fails(self):
        start = self.bat.index("\n:dm_join_lines")
        block = self.bat[start:self.bat.index("\n:dm_join_done", start)]
        self.assertLess(block.index('type "~dep_join.txt"'), block.index('if not "%HP_DM_RC%"=="0"'))

    def test_the_helper_reads_the_file_names_the_batch_file_uses(self):
        self.assertIn('set "PEP723_REQ=~requirements.pep723.txt"', self.bat)
        for name in ("requirements", "pyproject", "pep723"):
            self.assertIn('"~dep_base.%s.txt"' % name, self.bat)
        self.assertIn('"~requirements.pyproject.txt"', self.bat)

    def test_payload_matches_the_source(self):
        found = re.search(r'set "HP_DEP_JOIN=([A-Za-z0-9+/=]+)"', self.bat)
        self.assertIsNotNone(found)
        self.assertEqual(base64.b64decode(found.group(1)).replace(b"\r\n", b"\n"),
                         SOURCE.read_bytes().replace(b"\r\n", b"\n"))


if __name__ == "__main__":
    unittest.main()
