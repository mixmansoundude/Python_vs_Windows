"""The note before the EXE build about the stray drive message says what the user really sees.

Right after "[INFO] Building standalone executable", Windows often prints "The system cannot find the drive specified."
on the console, and real CI captures show it twice (run 30328748330, quoted in docs/demo-bootstrapper-output.md). The note
the batch prints just before it used to promise "a stray one-line Windows message about a missing drive", so a user who
saw two lines that say the drive cannot be found did not recognise them as the message the note meant. The note now says
"one or more lines" and uses the words Windows prints, "cannot find the drive specified".

It must not contain the phrase tests/selfapps_envsmoke.ps1 searches the bootstrap log for ("The system cannot find ..."):
that search returns the first matching line, so a note holding the phrase would be found before the real Windows line,
fail the exact-match allowlist and turn a harmless message into a test failure. This file reads that pattern from the
script itself, so the two cannot drift apart. ASCII only.
"""
import re
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
BAT = REPO / "run_setup.bat"
ENVSMOKE = REPO / "tests" / "selfapps_envsmoke.ps1"
DEMO = REPO / "docs" / "demo-bootstrapper-output.md"

NOTE = ("Windows may print one or more lines next saying it cannot find the drive specified. Your program is not "
        "running yet, so they do not come from it, and the EXE build carries on. They are safe to ignore.")
OLD_WORDS = ("one-line", "missing drive", "stray")


def _live_lines(path):
    text = path.read_text(encoding="ascii").replace("\r\n", "\n")
    return [ln for ln in text.split("\n") if ln.strip() and not re.match(r"\s*(rem\b|::)", ln, re.IGNORECASE)]


def _note_lines():
    # the whole word: the NI-VISA lines of REQ-008 say "driver", which is not this note
    return [ln for ln in _live_lines(BAT)
            if re.search(r"\bdrive\b", ln, re.IGNORECASE) and ":log" in ln and "Windows" in ln]


def _fenced_blocks(text):
    """Yield (prose since the previous fenced block, block body) for each ``` block."""
    lead_in, block, inside = [], [], False
    for line in text.splitlines():
        if line.startswith("```"):
            if inside:
                yield "\n".join(lead_in), "\n".join(block)
                lead_in, block = [], []
            inside = not inside
        elif inside:
            block.append(line)
        else:
            lead_in.append(line)


class NoteWording(unittest.TestCase):
    def test_exactly_one_note_and_it_is_the_new_wording(self):
        found = _note_lines()
        self.assertEqual(len(found), 1, found)
        self.assertIn('call :log "[INFO] %s"' % NOTE, found[0])

    def test_the_note_says_more_than_one_line_and_uses_the_windows_words(self):
        self.assertIn("one or more lines", NOTE)
        self.assertIn("cannot find the drive specified", NOTE)
        for old in OLD_WORDS:
            self.assertNotIn(old, NOTE.lower())

    def test_the_note_stands_right_after_the_build_announcement(self):
        lines = _live_lines(BAT)
        idx = [i for i, ln in enumerate(lines) if NOTE in ln]
        self.assertEqual(len(idx), 1)
        earlier_logs = [ln for ln in lines[:idx[0]] if "call :log" in ln]
        self.assertIn("[INFO] Building standalone executable", earlier_logs[-1])


class NoteStaysOutOfTheSmokeSearch(unittest.TestCase):
    def test_the_envsmoke_system_error_search_does_not_match_the_note(self):
        text = ENVSMOKE.read_text(encoding="ascii")
        m = re.search(r"\$unexpectedSystemErrorLine = Get-LineSnippet -Text \$bootstrapText -Pattern '([^']+)'", text)
        self.assertIsNotNone(m, "the system error search of selfapps_envsmoke.ps1 moved; update this test")
        self.assertIsNone(re.search(m.group(1), NOTE))
        self.assertIsNone(re.search(m.group(1), "[INFO] " + NOTE))

    def test_the_real_windows_line_is_still_matched(self):
        text = ENVSMOKE.read_text(encoding="ascii")
        m = re.search(r"-Pattern '(The system cannot find[^']*)'", text)
        self.assertIsNotNone(m)
        self.assertIsNotNone(re.search(m.group(1), "The system cannot find the drive specified."))


class DemoDocShowsTheNote(unittest.TestCase):
    def test_the_demo_doc_shows_the_new_note(self):
        text = re.sub(r"\s+", " ", DEMO.read_text(encoding="utf-8"))
        self.assertIn("[INFO] " + NOTE, text)

    def test_the_old_note_stays_only_in_blocks_captured_before_the_change(self):
        # The doc never edits later wording into a captured block, so the older note may stay
        # there; anywhere else (a source excerpt or an extrapolated walkthrough) it must be gone.
        # Each fenced block is judged by the prose since the previous block, so a source excerpt
        # that follows a capture does not borrow the capture's label (CodeRabbit, PR #560).
        for lead_in, block in _fenced_blocks(DEMO.read_text(encoding="utf-8")):
            if "one-line Windows message about a missing drive" in block:
                self.assertRegex(lead_in, r"REAL CI CAPTURE|Real CI capture \(run",
                                 "old drive note in a block not labeled as a capture:\n" + block[:200])


if __name__ == "__main__":
    unittest.main()
