"""Demo-doc ratchet (Item 132): every console message of run_setup.bat is quoted in
docs/demo-bootstrapper-output.md or is listed on a frozen baseline.

Why: the demo doc is where a person reads what the console shows, and the maintainer cannot
test on Windows by hand, so it is the one place where the wording of a message gets reviewed.
tools/audit_console_messages.py found hundreds of messages the doc does not quote, and nothing
kept that number from growing with every new message. Three rules, all read from the real files:

  1. A console message that the doc does not quote and tests/demo_doc_baseline.txt does not list
     fails. That is a new message or a reworded one: quote it in the scenario that shows it.
  2. A baseline entry that the doc quotes now, or that no console message reads any more, fails,
     so the list only shrinks (delete the line).
  3. BASELINE_ENTRIES equals the number of entries, so a line cannot be added or removed without
     the number changing too, which a reviewer sees in the diff.

What counts as a message and as quoted is tools/audit_console_messages.py (extract_records,
is_covered, classify): an `echo`, a `call :log` or tagged call, or a prompt (`set /p`, `choice /M`)
that reaches the console, matched by the literal parts of its text against the whole doc. That is a
heuristic substring match, not a semantic one. A [DEBUG], [TRACE] or [INSTALL] message that goes
through `:log` (which keeps it off the live console) and test-only scaffolding are not messages
here; the same tag in a direct `echo` or a prompt is. The synthetic cases below build a small
batch file, doc and baseline in a temporary folder and show that each rule can fail.

The baseline was widened once, in the pull request that merged this test: the first reader found
only an `echo` that starts a line and the first `call :log` of a line, and cut a `call :log` text at
an apostrophe, so it missed inline echoes, tagged calls and prompts (CodeRabbit, PR #559). The
widened list (345 entries, 23 more than the 322 of the first reader) is the first list merged, so
"the list only shrinks" holds from the day it exists. CodeRabbit's fourth review of that pull request
added two more rules of the reader, each with its own case below: an `echo.[WARN] text` line (the
dotted spelling, which a plain `echo [INFO] text` before it must not swallow) is a message of its
own, and a message with no piece of 6 characters (`ERROR`, `[OK]`) is quoted only when each of its
pieces that holds a letter or a digit is in the doc, so it cannot pass against an empty doc.
"""
import collections
import functools
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools import audit_console_messages as acm  # noqa: E402

BATCH = ROOT / "run_setup.bat"
DEMO_DOC = ROOT / "docs" / "demo-bootstrapper-output.md"
BASELINE = ROOT / "tests" / "demo_doc_baseline.txt"

# The number of entries of tests/demo_doc_baseline.txt. Lower it by one for each line you
# delete (a message the demo doc quotes now). Raise it only on purpose, with the reason in the
# pull request: the list is meant to shrink, never to take in new text.
BASELINE_ENTRIES = 159

# run_setup.bat has about 900 console-visible records (558 `call :log` or tagged calls, 327 `echo`
# and 13 prompts). A floor well below that still catches an extraction that silently reads nothing,
# or the half of it that reads only the line-start `echo`, which would leave both sides of the
# comparison empty or short.
MIN_RECORDS = 800

# run_setup.bat asks about a dozen questions with `set /p` or `choice /M`. The first reader read none of
# them, because it looked only at an `echo` that starts a line and at `call :log`; a count of prompts far
# below the real one shows the part of the reader that finds them stopped working, which the total alone
# would not (the other kinds still add up to more than MIN_RECORDS).
MIN_PROMPTS = 8

HOW_TO_FIX = (
    "How to fix: docs/demo-bootstrapper-output.md is where the console text is reviewed. A message that is\n"
    "new or reworded is quoted in the scenario that shows it (replace an old quote in place); the quote must\n"
    "hold the literal parts of the message, and each %VAR% in it may be any value. A baseline line whose\n"
    "message the doc quotes now is deleted from tests/demo_doc_baseline.txt, and BASELINE_ENTRIES in\n"
    "tests/test_demo_doc_ratchet.py goes down by one for each line. A message you reworded is a new message:\n"
    "quote the new wording and delete the old wording's baseline line. `python tools/audit_console_messages.py`\n"
    "prints what the doc does not quote, with the line of run_setup.bat. The baseline only shrinks."
)


def scan(batch_path, doc_path):
    """(number of console records, {text: [batch line numbers]} of the user-facing messages
    the doc does not quote, the doc text)."""
    records = acm.extract_records(batch_path)
    corpus = doc_path.read_text(encoding="utf-8", errors="replace")
    missing, _test_only, _log_only = acm.classify(records, corpus)
    found = {}
    for lineno, text in missing:
        found.setdefault(text, []).append(lineno)
    return len(records), found, corpus


@functools.lru_cache(maxsize=None)
def real_scan():
    return scan(BATCH, DEMO_DOC)


def parse_baseline(text):
    """The entry lines of a baseline: everything after the leading `#` header lines, without
    the empty piece after the final newline. A `#` line after the first entry is an entry."""
    lines = text.replace("\r\n", "\n").split("\n")
    start = 0
    while start < len(lines) and lines[start].startswith("#"):
        start += 1
    entries = lines[start:]
    if entries and entries[-1] == "":
        entries.pop()
    return entries


def read_entries(path):
    return parse_baseline(path.read_bytes().decode("ascii", errors="replace"))


def baseline_hygiene_problems(data):
    """What is wrong with the bytes of a baseline file as a file (not as a list of messages)."""
    problems = []
    if not data.isascii():
        problems.append("the file holds a byte that is not ASCII")
    text = data.decode("ascii", errors="replace")
    if "\r" in text:
        problems.append("the file holds a CR character (it is LF only)")
    if not text.startswith("#"):
        problems.append("the file does not start with a # header that says what it is")
    if not text.endswith("\n"):
        problems.append("the file does not end with a newline")
    entries = parse_baseline(text)
    for number, entry in enumerate(entries, 1):
        if entry == "":
            problems.append("entry {} is a blank line".format(number))
        elif entry != entry.strip():
            problems.append("entry {} has whitespace at its start or end: {!r}".format(number, entry))
    seen = set()
    for entry in entries:
        if entry in seen:
            problems.append("entry listed twice: {}".format(entry))
        seen.add(entry)
    if entries != sorted(entries):
        problems.append("the entries are not sorted (sorted() of the lines keeps a diff small)")
    return problems


def ratchet_problems(found, entries, corpus, entry_cap):
    """Every way the real or synthetic inputs break the three rules, one sentence each."""
    problems = []
    listed = set(entries)
    for text, lines in sorted(found.items(), key=lambda item: item[1][0]):
        if text not in listed:
            problems.append(
                "run_setup.bat {} {} prints a console message that the demo doc does not quote and the "
                "baseline does not list: {}".format(
                    "line" if len(lines) == 1 else "lines", ", ".join(str(n) for n in lines), text)
            )
    for text in entries:
        if text in found:
            continue
        if acm.is_covered(text, corpus):
            problems.append(
                "the demo doc quotes this baseline entry now, so its line goes: {}".format(text)
            )
        else:
            problems.append(
                "no console message of run_setup.bat reads this baseline entry any more (it was reworded or "
                "removed, or is test-only or log-only now), so its line goes: {}".format(text)
            )
    if len(entries) != entry_cap:
        problems.append(
            "tests/demo_doc_baseline.txt lists {} messages and BASELINE_ENTRIES says {}: the number changes "
            "together with the file".format(len(entries), entry_cap)
        )
    return problems


def failure_text(problems, limit=30):
    shown = list(problems[:limit])
    if len(problems) > limit:
        shown.append("... and {} more".format(len(problems) - limit))
    return "\n".join(shown) + "\n\n" + HOW_TO_FIX


# ---------------------------------------------------------------------------------------------
# The real files.
# ---------------------------------------------------------------------------------------------

def test_every_console_message_is_quoted_in_the_demo_doc_or_listed_on_the_baseline():
    count, found, corpus = real_scan()
    assert count >= MIN_RECORDS, "only {} console records were read from run_setup.bat".format(count)
    problems = ratchet_problems(found, read_entries(BASELINE), corpus, BASELINE_ENTRIES)
    if problems:
        raise AssertionError(failure_text(problems))


def test_the_real_scan_reads_the_prompts_and_not_only_the_echo_and_log_lines():
    kinds = collections.Counter(getattr(record, "kind", "log") for record in acm.extract_records(BATCH))
    assert kinds["prompt"] >= MIN_PROMPTS, "only {} prompts were read from run_setup.bat: {}".format(kinds["prompt"], dict(kinds))


def test_the_baseline_file_is_clean():
    problems = baseline_hygiene_problems(BASELINE.read_bytes())
    if problems:
        raise AssertionError("tests/demo_doc_baseline.txt:\n" + "\n".join(problems[:30]))


def test_the_demo_doc_header_names_the_rule():
    text = DEMO_DOC.read_text(encoding="utf-8")
    for name in ("tests/demo_doc_baseline.txt", "tests/test_demo_doc_ratchet.py", "tools/audit_console_messages.py"):
        assert name in text, "the house rules at the top of the demo doc must name {}".format(name)


# The two cases below start from a perfect baseline, the one the real scan asks for, and change
# it by one line. They do not read the baseline file, so they stay meaningful while the file is
# being written or burned down, and each one is red for its own single reason.

def test_dropping_a_listed_entry_from_a_perfect_baseline_of_the_real_scan_is_red():
    count, found, corpus = real_scan()
    entries = sorted(found)
    if not entries:
        return  # every message is quoted: nothing is left to drop
    problems = ratchet_problems(found, entries[1:], corpus, len(entries) - 1)
    assert len(problems) == 1, problems
    assert "does not quote and the baseline does not list" in problems[0]
    assert entries[0] in problems[0]


def test_a_listed_message_that_nothing_prints_is_red_on_the_real_scan():
    count, found, corpus = real_scan()
    entries = sorted(found) + ["[INFO] A message that no line of run_setup.bat prints."]
    problems = ratchet_problems(found, entries, corpus, len(entries))
    assert len(problems) == 1, problems
    assert "no console message of run_setup.bat reads" in problems[0]


# ---------------------------------------------------------------------------------------------
# Synthetic cases: each rule can fail.
# ---------------------------------------------------------------------------------------------

def synthetic(tmp_path, batch_lines, doc_text):
    bat = tmp_path / "run_setup.bat"
    bat.write_text("\n".join(batch_lines) + "\n", encoding="ascii")
    doc = tmp_path / "demo.md"
    doc.write_text(doc_text, encoding="utf-8")
    return scan(bat, doc)


QUOTED = "[INFO] Chosen entry: <V>"
QUOTED_BATCH = 'call :log "[INFO] Chosen entry: %HP_ENTRY%"'
QUOTED_DOC = "```\n[INFO] Chosen entry: app.py\n```\n"
NEW = "[WARN] Something new happened."
NEW_BATCH = "echo [WARN] Something new happened."


def test_a_quoted_message_needs_no_baseline_line(tmp_path):
    count, found, corpus = synthetic(tmp_path, [QUOTED_BATCH], QUOTED_DOC)
    assert count == 1 and found == {}
    assert ratchet_problems(found, [], corpus, 0) == []


def test_a_new_message_the_doc_does_not_quote_is_reported_with_its_line(tmp_path):
    count, found, corpus = synthetic(tmp_path, [QUOTED_BATCH, "rem a comment", NEW_BATCH], QUOTED_DOC)
    problems = ratchet_problems(found, [], corpus, 0)
    assert len(problems) == 1, problems
    assert "line 3 " in problems[0] and NEW in problems[0]


def test_a_listed_message_is_not_reported(tmp_path):
    count, found, corpus = synthetic(tmp_path, [QUOTED_BATCH, NEW_BATCH], QUOTED_DOC)
    assert ratchet_problems(found, [NEW], corpus, 1) == []


def test_a_listed_message_the_doc_quotes_now_is_stale(tmp_path):
    doc = QUOTED_DOC + "[WARN] Something new happened.\n"
    count, found, corpus = synthetic(tmp_path, [QUOTED_BATCH, NEW_BATCH], doc)
    problems = ratchet_problems(found, [NEW], corpus, 1)
    assert len(problems) == 1, problems
    assert "the demo doc quotes this baseline entry now" in problems[0]


def test_a_listed_message_that_nothing_prints_is_stale(tmp_path):
    count, found, corpus = synthetic(tmp_path, [QUOTED_BATCH], QUOTED_DOC)
    problems = ratchet_problems(found, [NEW], corpus, 1)
    assert len(problems) == 1, problems
    assert "no console message of run_setup.bat reads" in problems[0]


def test_rewording_a_listed_message_is_one_new_message_and_one_stale_line(tmp_path):
    count, found, corpus = synthetic(tmp_path, [QUOTED_BATCH, "echo [WARN] Something new happened, said better."], QUOTED_DOC)
    problems = ratchet_problems(found, [NEW], corpus, 1)
    assert len(problems) == 2, problems
    assert "does not quote and the baseline does not list" in problems[0]
    assert "no console message of run_setup.bat reads" in problems[1]


def test_the_same_new_message_on_two_lines_is_one_problem_naming_both(tmp_path):
    count, found, corpus = synthetic(tmp_path, [NEW_BATCH, QUOTED_BATCH, NEW_BATCH], QUOTED_DOC)
    problems = ratchet_problems(found, [], corpus, 0)
    assert len(problems) == 1, problems
    assert "lines 1, 3 " in problems[0]


def test_hidden_and_test_only_lines_need_no_quote(tmp_path):
    batch = [
        'call :log "[DEBUG] a detail for the log"',
        'call :log "[TRACE] a trace line for the log"',
        'call :log "[INSTALL] pip output goes to the log"',
        "echo [TEST] HP_TEST_FORCE_FAIL is simulating a failure",
    ]
    count, found, corpus = synthetic(tmp_path, batch, QUOTED_DOC)
    assert count == 4 and found == {}
    assert ratchet_problems(found, [], corpus, 0) == []


def test_a_log_tag_hides_a_message_only_when_it_goes_through_call_log(tmp_path):
    # `:log` keeps [DEBUG], [TRACE] and [INSTALL] texts off the live console. A direct echo prints them, so the
    # same text in an echo is a message the doc has to quote (CodeRabbit, PR 559).
    count, found, corpus = synthetic(tmp_path, ["echo [DEBUG] a detail that a direct echo prints"], QUOTED_DOC)
    assert found == {"[DEBUG] a detail that a direct echo prints": [1]}


def test_a_tagged_call_with_a_log_tag_is_a_message_the_doc_has_to_quote(tmp_path):
    # `:die` echoes its text itself, so a [DEBUG] text in `call :die` reaches the console like a direct echo;
    # only `call :log` keeps the tag off it (CodeRabbit, second review of PR 559).
    count, found, corpus = synthetic(tmp_path, ['call :die "[DEBUG] a tagged call prints it" 3'], QUOTED_DOC)
    assert found == {"[DEBUG] a tagged call prints it": [1]}


def test_a_visible_echo_is_not_hidden_by_a_log_call_with_the_same_text_on_its_line(tmp_path):
    batch = ['call :log "[DEBUG] shared detail" & echo [DEBUG] shared detail']
    count, found, corpus = synthetic(tmp_path, batch, QUOTED_DOC)
    assert count == 2 and found == {"[DEBUG] shared detail": [1]}


def test_a_diagnostic_tag_inside_a_message_does_not_hide_it(tmp_path):
    # Only a message that STARTS with the tag is kept off the console by :log.
    count, found, corpus = synthetic(tmp_path, ["echo [INFO] Details are in the [DEBUG] section of the log."], QUOTED_DOC)
    assert len(found) == 1


def test_a_dotted_echo_after_a_plain_one_is_a_message_the_doc_has_to_quote(tmp_path):
    # `echo.[WARN] ...` is an echo with a dot for its delimiter. The line reader did not own it and the sibling reader
    # dropped it with the plain echo above it, so a new warning in that spelling needed no quote and no baseline line
    # (CodeRabbit, fourth review of PR 559).
    batch = ["echo [INFO] documented message", "echo.[WARN] newly visible message"]
    count, found, corpus = synthetic(tmp_path, batch, QUOTED_DOC + "[INFO] documented message\n")
    assert count == 2
    assert found == {"[WARN] newly visible message": [2]}


def test_a_short_message_the_doc_does_not_quote_is_a_message_too(tmp_path):
    # A message shorter than 6 characters has no literal segment long enough to match, and it used to count as quoted
    # whatever the doc said (CodeRabbit, fourth review of PR 559). It is covered only when the doc holds its text.
    count, found, corpus = synthetic(tmp_path, ["echo ERROR"], QUOTED_DOC)
    assert found == {"ERROR": [1]}
    count, found, corpus = synthetic(tmp_path, ["echo ERROR"], QUOTED_DOC + "ERROR\n")
    assert found == {}


def test_a_message_of_decoration_only_needs_no_quote(tmp_path):
    # Control: a rule of asterisks, or two placeholders in quotes, holds no letter or digit and says nothing to review.
    count, found, corpus = synthetic(tmp_path, ["echo ***", 'echo "%CD%" "%CD%"'], QUOTED_DOC)
    assert count == 2 and found == {}


def test_an_entry_count_that_differs_from_the_number_is_red(tmp_path):
    count, found, corpus = synthetic(tmp_path, [QUOTED_BATCH, NEW_BATCH], QUOTED_DOC)
    problems = ratchet_problems(found, [NEW], corpus, 2)
    assert len(problems) == 1, problems
    assert "lists 1 messages and BASELINE_ENTRIES says 2" in problems[0]


def test_the_failure_text_is_short_and_says_how_to_fix():
    problems = ["problem {}".format(n) for n in range(100)]
    text = failure_text(problems)
    assert "problem 29" in text and "problem 30" not in text
    assert "... and 70 more" in text
    assert HOW_TO_FIX in text


# ---------------------------------------------------------------------------------------------
# The baseline file as a file.
# ---------------------------------------------------------------------------------------------

GOOD = b"# header\n# more header\nalpha message here\nbeta message here\n"


def test_a_good_baseline_has_no_problem():
    assert baseline_hygiene_problems(GOOD) == []
    assert parse_baseline(GOOD.decode("ascii")) == ["alpha message here", "beta message here"]


def test_only_the_leading_hash_lines_are_the_header():
    text = "# a\n# b\nfirst\n# not a header any more\n"
    assert parse_baseline(text) == ["first", "# not a header any more"]


def test_each_flaw_of_the_file_is_reported():
    flawed = {
        "not ASCII": b"# h\ncaf\xc3\xa9 message here\n",
        "a CR character": b"# h\r\nalpha message here\r\n",
        "does not start with a # header": b"alpha message here\n",
        "does not end with a newline": b"# h\nalpha message here",
        "is a blank line": b"# h\nalpha message here\n\nbeta message here\n",
        "has whitespace at its start or end": b"# h\n alpha message here\n",
        "listed twice": b"# h\nalpha message here\nalpha message here\n",
        "are not sorted": b"# h\nbeta message here\nalpha message here\n",
    }
    for flaw, data in flawed.items():
        problems = baseline_hygiene_problems(data)
        assert any(flaw in problem for problem in problems), (flaw, problems)
