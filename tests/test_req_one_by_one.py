"""tools/req_one_by_one.py and its wiring (README REQ-005.26 to .29).

The installer here is a stand-in: a Python file that reads the -r file it is given and fails as uv or pip would.
What really happens with uv and pip is checked on Windows (rows self.reqfallback.*). ASCII only.
"""
import base64
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
HELPER = REPO / "tools" / "req_one_by_one.py"
BATCH = (REPO / "run_setup.bat").read_text(encoding="ascii", errors="replace")
DEMO = (REPO / "docs" / "demo-bootstrapper-output.md").read_text(encoding="utf-8")

# Fails a file that holds a line with "nosuch" (not found) or "deadserver" (network), records each try, installs nothing.
STAND_IN = r'''
import sys
text = open(sys.argv[sys.argv.index("-r") + 1], "rb").read().decode("latin-1")
with open("tries.txt", "a", encoding="latin-1") as handle:
    handle.write(text.replace("\n", "|") + "\n")
if "deadserver" in text:
    print("Caused by: error sending request for url")
    sys.exit(2)
sys.exit(1 if "nosuch" in text else 0)
'''


def run(content, encoding="ascii"):
    with tempfile.TemporaryDirectory() as folder:
        Path(folder, "stand_in.py").write_text(STAND_IN, encoding="ascii")
        Path(folder, "requirements.txt").write_bytes(content.encode(encoding))
        done = subprocess.run([sys.executable, "-I", str(HELPER), sys.executable, "stand_in.py"], cwd=folder,
                              capture_output=True, text=True)
        tries = Path(folder, "tries.txt")
        return (done.returncode, done.stdout.splitlines(),
                tries.read_text(encoding="latin-1").splitlines() if tries.exists() else [],
                os.path.exists(os.path.join(folder, "~req_try.txt")), done.stderr)


class OneLineAtATime(unittest.TestCase):
    def test_a_bad_line_is_named_and_the_others_are_tried_together(self):
        code, said, tries, left_over, log = run("-c limits.txt\n# a note\nsix  # why\nnosuch==1.0\ncolorama\n")
        self.assertEqual(code, 2)
        self.assertEqual(tries, ["-c limits.txt|six|", "-c limits.txt|six|nosuch==1.0|", "-c limits.txt|six|colorama|"])
        self.assertIn("[WARN] Not installed: line 4 of requirements.txt: nosuch==1.0", said)
        self.assertIn("were installed", said[-1])
        self.assertFalse(left_over)
        for line in said:
            self.assertIn(line, log)

    def test_every_line_can_install(self):
        code, said, _, _, _ = run("\xef\xbb\xbfsix\r\ncolorama\r\n", "latin-1")
        self.assertEqual((code, said[-1]), (0, "[INFO] Every line of requirements.txt installed one at a time."))

    def test_no_line_can_install(self):
        code, said, _, _, _ = run("nosuch\n")
        self.assertEqual(code, 2)
        self.assertIn("None of the lines", said[-1])

    def test_continued_lines_and_their_number(self):
        _, said, tries, _, _ = run("six\nnosuch \\\n  ==1.0\n")
        self.assertIn("[WARN] Not installed: line 2 of requirements.txt: nosuch   ==1.0", said)
        self.assertEqual(len(tries), 2)

    def test_index_lines_go_into_every_try(self):
        options = ["--index-url https://example.invalid/simple", "-f wheels", "--pre", "--trusted-host=example.invalid"]
        _, _, tries, _, _ = run("\n".join(options + ["six", "colorama"]) + "\n")
        self.assertEqual(tries[1], "|".join(options + ["six", "colorama"]) + "|")
        self.assertEqual(len(tries), 2)

    def test_an_include_or_editable_line_is_tried_like_a_package(self):
        _, _, tries, _, _ = run("-r other.txt\n-e ./pkg\n")
        self.assertEqual(tries, ["-r other.txt|", "-r other.txt|-e ./pkg|"])

    def test_a_password_in_an_address_is_not_shown(self):
        _, said, _, _, _ = run("nosuch @ https://me:secret@example.invalid/p.tar.gz\n")
        self.assertNotIn("secret", "".join(said))
        self.assertIn("https://***@example.invalid/p.tar.gz", "".join(said))

    def test_a_file_with_hashes_is_not_tried(self):
        code, said, tries, _, _ = run("six==1.16.0 --hash=sha256:00\n")
        self.assertEqual((code, tries), (1, []))
        self.assertIn("--hash", said[0])

    def test_an_unreachable_server_stops_the_tries(self):
        code, said, tries, _, _ = run("deadserver\nsix\ncolorama\n")
        self.assertEqual((code, len(tries)), (2, 1))
        self.assertIn("could not be reached", said[-1])

    def test_a_line_with_its_own_dead_address_does_not_stop_the_tries(self):
        _, said, tries, _, _ = run("deadserver @ https://example.invalid/p.tar.gz\nsix\n")
        self.assertEqual(len(tries), 2)
        self.assertIn("Not installed: line 1", said[1])

    def test_a_file_with_nothing_to_install_says_nothing(self):
        for content in ("", "# only a note\n--pre\n", "s\x00i\x00x\x00"):
            code, said, tries, _, _ = run(content)
            self.assertEqual((code, said, tries), (1, [], []))


class Wiring(unittest.TestCase):
    def test_pip_is_the_pip_of_the_python_that_runs_the_helper(self):
        # The batch passes only this Python's options, and PYTHONPATH makes a stand-in "pip" that records its arguments.
        with tempfile.TemporaryDirectory() as folder:
            Path(folder, "pip").mkdir()
            Path(folder, "pip", "__init__.py").write_text("", encoding="ascii")  # or an installed pip would win
            Path(folder, "pip", "__main__.py").write_text(
                "import sys\nopen('argv.txt', 'w').write(' '.join(sys.argv[1:]))\n", encoding="ascii")
            Path(folder, "requirements.txt").write_text("six\n", encoding="ascii")
            done = subprocess.run([sys.executable, str(HELPER), "--pip"], cwd=folder, capture_output=True, text=True,
                                  env=dict(os.environ, PYTHONPATH=folder))
            self.assertEqual(done.returncode, 0, done.stderr)
            self.assertEqual(Path(folder, "argv.txt").read_text(encoding="ascii"), "install -r ~req_try.txt")
        self.assertIn('"~req_one_by_one.py" --pip %HP_STD_SAFE% 2>>', BATCH)

    def test_payload_matches_the_source(self):
        b64 = re.search(r'^set "HP_REQ_ONE_BY_ONE=([^"]*)"', BATCH, re.M).group(1)
        self.assertEqual(base64.b64decode(b64).replace(b"\r\n", b"\n"), HELPER.read_bytes().replace(b"\r\n", b"\n"))

    def test_every_pip_and_uv_install_of_the_list_falls_back(self):
        # conda's pip step, venv, embed and uv: each failure warning is followed by the call.
        self.assertEqual(len(re.findall(r"^\s+call :req_one_by_one$", BATCH, re.M)), 4)

    def test_every_line_the_helper_prints_is_quoted_in_the_demo_doc(self):
        texts = re.findall(r'say\("((?:\[INFO\]|\[WARN\])[^"%]*)', HELPER.read_text(encoding="ascii"))
        self.assertEqual(len(texts), 7)
        for text in texts:
            self.assertIn(text, DEMO)


if __name__ == "__main__":
    unittest.main()
