#!/usr/bin/env python3
"""On-demand audit of run_setup.bat's console-visible messages vs. the demo doc.

The command line is not wired into CI -- run it by hand when re-reviewing
docs/demo-bootstrapper-output.md for completeness (see that file's own "living demo
report" header) or after a batch of new console messages have landed in
run_setup.bat. Its extraction and classify() functions ARE used in CI, by the demo-doc
ratchet (tests/test_demo_doc_ratchet.py): the messages this tool reports as not found
are frozen in tests/demo_doc_baseline.txt, and a new one fails the unit test.

What it does:
  1. Extracts every console message of run_setup.bat. A message is one of four kinds
     and each record carries its kind (`Record.kind`):
       - `echo`: an `echo <text>` or `echo.<text>` line (case-insensitively, tolerating
         a leading `@`; skipping blank/`echo off`/`echo on` control lines and lines whose
         standard output goes to a file or a pipe, which never reach the live console;
         caret-escaped redirects and `>=` inside message text are not treated as
         redirects);
       - `log`: a `call :log "<text>"` line, which prints the text and writes it to the
         setup log (`:log` keeps a [DEBUG], [TRACE] or [INSTALL] text off the console);
       - `tagged`: a call of another subroutine that takes a tagged message
         (`call :die "[ERROR] ..." 3`), which echoes the text itself. tools/exe_wording.py
         reports these as `log` too; the audit tells them apart because only :log hides a
         tag, so a [DEBUG] text in a tagged call reaches the console (no `:die` call
         carries one today);
       - `prompt`: `set /p "NAME=<text>"` or `choice ... /M "<text>"`.
     An `echo` at the start of a line and the first `call :log "..."` of a line are
     read line by line (the log text runs to the closing double quote, so an
     apostrophe inside it is part of the message). Everything that reader cannot see
     is read by tools/exe_wording.py's messages(), which follows cmd.exe's own rules
     for what reaches the console: an inline `if ... echo` or `|| echo`, either branch
     of a one-line if/else, a second log call or a prompt on the same line, a tagged
     call, and a log call whose standard error alone is redirected
     (`call :log "..." 2>> "%LOG%"` still prints). A message both readers see is one
     record: the same text of the same kind on one line is counted once, and the same
     text of two kinds (`call :log "[DEBUG] x" & echo [DEBUG] x`) is two records,
     because the echo prints it whatever :log does with the other.
     An `echo` that starts a line and has a `>` or an unescaped command separator (`&`,
     `&&`, `||`, `|`) anywhere in it goes to the same reader, one line at a time, to
     learn what prints: standard output to a file or a pipe keeps the text off the
     console, a redirect of standard error alone (`echo text 2>nul`) or `>&2` does not,
     a chained line (`echo a & echo b`) is one record per echo, and the command after
     a separator (`echo done & set X=1`) is no part of the text. A separator behind a
     caret or between double quotes is text for cmd.exe, and that reader applies the
     rule, so such a line stays one record. In the real file 16 lines have a redirect,
     read one by one when the reader was widened: 12 write to a file
     (for example `echo {...}> "%HP_PREFLIGHT_STATUS%"`) and 4 are piped into `findstr`
     (`echo "%~1"| findstr ... >nul`), so none of them prints and none is a record;
     no line-start echo has a separator and no redirect, so reading separators did not
     change the record set.
     The text is normalized: `%VAR%`, `%~dp0`/`%~1`/`%*`-style positional parameters
     and `%%M`-style for-loop variables become a single placeholder so lines differing
     only by runtime substitution match; a caret escape (`^(`, `^)`, `^&`) is dropped
     once, because the console shows the plain character and the demo doc quotes what
     the user sees (tools/exe_wording.py has already dropped it from the text of an echo
     and of an unquoted prompt; the texts it leaves as written, the quoted text of a
     log or a tagged call, are decoded here, and a quoted prompt keeps its caret, as
     cmd.exe does inside double quotes).
  2. Splits each normalized message on its placeholder tokens and checks whether
     every resulting literal segment (length >= 6, to skip noise) appears anywhere
     in the demo doc's text -- a heuristic substring match, not a semantic one. The
     doc is read with every run of whitespace as one space, as the messages are, so
     a quote may keep the console's own indentation and may wrap over a line break.
     A message with no segment of 6 characters (`ERROR`, `[OK]`, `ok <V> done`) is read
     piece by piece: each piece that holds a letter or a digit has to be in the doc, and
     a piece of decoration only (`***`, `===`, brackets around a placeholder) is free,
     because it says nothing a person could review.
  3. Separately buckets messages that are test-only scaffolding (matched by
     `HP_TEST`, `[TEST]`, `simulating`, `injected`/`injecting`, or `corrupt_conda`/
     `corrupt_uv` in the text) -- these never reach a real user (see CLAUDE.md's
     "Env-var flags are scaffolding" rule, REQ-019) and are out of the demo doc's
     stated scope by design, not a documentation gap.
  4. Separately buckets messages of kind `log` that start with `[DEBUG]`, `[TRACE]` or
     `[INSTALL]`: `:log` keeps those off the live console unless HP_VERBOSE_CONSOLE=1
     (they go to ~setup.log only), so a real user never sees them either. The same
     text in a direct `echo`, a prompt or a tagged call (`call :die "[DEBUG] ..." 3`)
     does not pass through `:log`, so it reaches the console and stays a message the
     doc has to quote.

What it deliberately does NOT do (and why): it does not attempt semantic or
paraphrase matching, and it does not distinguish a genuinely undocumented feature
from a scenario that narrates the same event with different exact wording (the
demo doc's own stated scope is "representative captures," not an exhaustive
line-by-line transcript). Treat "not found" as "worth a 30-second manual look,"
not as proof of a real gap -- when this tool was built, roughly half its
"not found" hits turned out to already be covered by nearby prose in an existing
scenario. Only act on a hit after confirming the surrounding scenario doesn't
already narrate it.
"""
import argparse
import functools
import importlib.util
import re
import sys
from pathlib import Path
from typing import Optional

TEST_ONLY_RE = re.compile(
    r'HP_TEST|\[TEST\]|simulating|inject(ed|ing)|corrupt_conda|corrupt_uv',
    re.IGNORECASE,
)

# derived requirement: `:log` (run_setup.bat) suppresses a message whose first characters are
# [DEBUG], [TRACE] or [INSTALL] from the live console unless HP_VERBOSE_CONSOLE=1, and only
# writes it to ~setup.log; the demo doc shows the console, so such a message is not a gap
# (tools/exe_wording.py HIDDEN_TAG treats the same three tags the same way). Only a message that
# goes through :log is hidden: a direct `echo [DEBUG] ...` or a prompt with the tag reaches the
# console, so classify() applies this only to a record of kind `log` (CodeRabbit, PR #559).
LOG_ONLY_RE = re.compile(r'^\[(DEBUG|TRACE|INSTALL)\]')

# A candidate redirect token: one or two literal '>' not immediately followed by '=' (so a
# genuine console message containing '>=' -- e.g. "running (>=30 days since last update)" --
# is never mistaken for a redirect). Caret-escape state is NOT checked by the regex itself --
# see _is_caret_escaped() below -- a single trailing (?<!\^) lookbehind cannot express cmd.exe's
# parity rule (^X is escaped, ^^X is a literal caret followed by an UNESCAPED X).
_REDIRECT_TOKEN_RE = re.compile(r'>{1,2}(?!=)')

# A candidate command separator (& / | / && / ||). Same caret-escape caveat as above.
_SEGMENT_TOKEN_RE = re.compile(r'[&|]')

# An `echo` that starts a line (after the whitespace and `@` the line reader strips), and the
# `call :log` form with a double-quoted text. The quote is cmd.exe's own argument delimiter, so
# the text runs to the closing double quote and an apostrophe inside it ("it's still running")
# is part of the message; a single-quoted text is not a form cmd passes as one argument, and no
# line of run_setup.bat or the tests uses it (tools/exe_wording.py reads the same form).
# `echo` is followed by whitespace or by a dot: `echo.[WARN] text` prints its text, and `echo.` alone is
# the usual blank line. tools/exe_wording.py's `_ECHO` reads the same two spellings, and the two readers
# have to own the same lines: _wider_records() drops a block that starts on a line this reader owns, and
# a dotted line that only exe_wording read was joined into the block of the plain echo above it and
# dropped with it, so the message was in no record (CodeRabbit, fourth review of PR 559). Neither reader
# reads `echo(` or `echo:`, the other delimiters cmd.exe accepts; run_setup.bat has none, and
# tests/test_audit_console_messages.py compares the two patterns on every line of it.
_ECHO_LINE_RE = re.compile(r'^echo(?:\.|\s+)(.*)$', re.IGNORECASE)
_LOG_CALL_RE = re.compile(r'call :log\s+"([^"]*)"', re.IGNORECASE)


class Record(tuple):
    """One console message: the pair (line_no, normalized_text) that callers compare, hash
    and unpack, plus `.kind`, how the message reaches the console: `log` (`call :log`, which
    keeps a [DEBUG], [TRACE] or [INSTALL] text off it), `tagged` (a call of another
    subroutine that echoes its tagged text itself, `call :die "[ERROR] ..." 3`), `echo` or
    `prompt`. A plain pair in place of a Record counts as kind `log` (classify() below),
    which is what the first version of this tool produced for every record it read."""

    def __new__(cls, line_no, text, kind='log'):
        record = super().__new__(cls, (line_no, text))
        record.kind = kind
        return record


# derived requirement: cmd.exe caret-escape parity is not a one-char lookaround -- ^X escapes
# X, but ^^X is a literal caret followed by an UNESCAPED X (the first caret escapes the
# second). A naive `(?<!\^)` regex lookbehind mistook every ^^-prefixed separator/redirect for
# an escaped one, silently dropping call :log records whose real command boundary sat right
# after a doubled caret (found via CodeRabbit review on PR #406/#407; see
# docs/agent-lessons-learned.md's caret-escaping entries for the general hazard class).
def _is_caret_escaped(text: str, pos: int) -> bool:
    """True if the character at `pos` is caret-escaped, per cmd.exe's parity rule: a caret
    escapes the NEXT character, and a caret itself is escaped by a preceding caret. So an ODD
    number of consecutive carets immediately before `pos` means `text[pos]` is escaped (^X);
    an EVEN number (including zero) means it is not -- e.g. ^^& is a literal caret followed by
    an ACTIVE '&', not an escaped one. A single-character regex lookbehind cannot express this
    for an arbitrary run of carets, so it is checked by explicit backward scan instead."""
    carets = 0
    i = pos - 1
    while i >= 0 and text[i] == '^':
        carets += 1
        i -= 1
    return carets % 2 == 1


def _first_unescaped(pattern: re.Pattern, text: str) -> Optional[re.Match]:
    """Return the first match of `pattern` in `text` whose start position is not
    caret-escaped, or None."""
    for m in pattern.finditer(text):
        if not _is_caret_escaped(text, m.start()):
            return m
    return None


def _has_unescaped_redirect(text: str) -> bool:
    return _first_unescaped(_REDIRECT_TOKEN_RE, text) is not None


def _own_command_segment(tail: str) -> str:
    """Truncate `tail` at the first real (unescaped) command separator, so a redirect
    belonging to a later chained command is never mistaken for one that applies to the
    command being checked."""
    m = _first_unescaped(_SEGMENT_TOKEN_RE, tail)
    return tail[:m.start()] if m else tail


def normalize(text: str, decode_carets: bool = True) -> str:
    """The comparison form of a message: variable references as `<V>`, a caret escape dropped, whitespace squashed.
    `decode_carets=False` is for a text that tools/exe_wording.py has already decoded (the text of an echo and of an
    unquoted prompt) or that cmd.exe leaves as written (a quoted prompt: a caret between double quotes is a plain
    caret); decoding such a text a second time would turn `2^^3` (printed as `2^3`) into `23`."""
    # %%VAR / %%~zS -style for-loop variable references -- must run before the single-percent
    # patterns below, since %% would otherwise look like an empty %...% pair to them.
    text = re.sub(r'%%~?[A-Za-z][A-Za-z0-9]*', '<V>', text)
    # %~dp0 / %~1 / %~nx1 -style positional/modified batch parameters, bare %1-%9, and %*
    # (all positional arguments).
    text = re.sub(r'%~[A-Za-z$:]*[0-9]', '<V>', text)
    text = re.sub(r'%[0-9]\b', '<V>', text)
    text = re.sub(r'%\*', '<V>', text)
    # %VAR% environment variable references. Requires no whitespace inside the delimiters (real
    # batch variable names never contain spaces) so a literal, isolated '%' earlier in the same
    # line (e.g. "10% free on %DRIVE%") can't be greedily treated as this pattern's opening
    # delimiter and swallow the literal text up to the next real '%'.
    text = re.sub(r'%[^%\s]+%', '<V>', text)
    # A caret escapes the next character, so ^( ^) ^& ^| ^< ^> ^^ reach the console as the plain character
    # (echo and :log's own unquoted echo both parse them that way); the demo doc quotes what the user sees.
    # After the %VAR% patterns, so the escape can never hide a variable reference. Once only: see the docstring.
    if decode_carets:
        text = re.sub(r'\^(.)', r'\1', text)
    return re.sub(r'\s+', ' ', text).strip()


@functools.lru_cache(maxsize=1)
def _wording():
    """tools/exe_wording.py, loaded by its path next to this file. Its messages() is the one reader of
    cmd.exe's rules for what reaches the console (a one-line group, an inline `if ... echo`, a prompt, a
    tagged call, which stream a redirect takes), and the build-wording rule is already held to it; this
    audit reuses it for the shapes the line reader below cannot see. Loaded by path so that the tool works
    as `tools.audit_console_messages`, as a script and under `python -I`, none of which has the folder on
    sys.path. A missing file raises an OSError, which main() reports as exit code 2."""
    path = Path(__file__).resolve().with_name('exe_wording.py')
    spec = importlib.util.spec_from_file_location('exe_wording_for_the_audit', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _line_records(lines):
    """The line reader: an `echo` that starts a line and the first `call :log "..."` of a line."""
    records = []
    for i, raw in enumerate(lines, 1):
        line = raw.strip().lstrip('@')
        m = _ECHO_LINE_RE.match(line)
        if m:
            body = m.group(1)
            # `echo.` prints an empty line, `echo off` and `echo on` print nothing.
            if not body.strip() or body.strip().lower() in ('.', 'off', 'on'):
                continue
            # `echo`'s body is unquoted plain text, so a trailing redirect (`> file`, `>> file`)
            # is indistinguishable from message content by position alone -- scan the whole raw
            # line. No current echo message contains a real (non-'>=', non-caret-escaped) '>':
            # the 16 line-start echo lines that have one write to a file (12) or are piped into
            # findstr (4), read one by one when the reader was widened, so none of them prints.
            # The same goes for a command separator (`&`, `&&`, `||`, `|`): the text of the echo ends
            # there, and what follows is another command, another echo or a pipe target.
            if _has_unescaped_redirect(raw) or _first_unescaped(_SEGMENT_TOKEN_RE, body) is not None:
                # Only a redirect of standard output (to a file or a pipe) keeps the text off the console;
                # `echo text 2>nul`, `echo text 2>> log.txt` and `echo text >&2` still print it, and in
                # `echo a & echo b > f.txt` the first echo does. tools/exe_wording.py knows which, so it
                # decides here; its text is already decoded (CodeRabbit, second review of PR 559). A
                # chained line (`echo a & echo b`, third review) is one record per echo, so a test-only
                # text cannot exempt the message chained after it, and a pipe (`echo x | findstr y`) is none.
                # A separator behind a caret or between double quotes is text for cmd.exe. The test above only
                # decides to ask messages(), which applies that rule, so such a line stays one record.
                for _line_no, _label, kind, message in _wording().messages(raw):
                    if kind == 'echo':
                        records.append(Record(i, normalize(message, decode_carets=False), 'echo'))
                continue
            records.append(Record(i, normalize(body), 'echo'))
            continue
        m = _LOG_CALL_RE.search(line)
        if m:
            # call :log's message is quote-delimited, so only the text AFTER the closing quote
            # can be a real redirect -- this correctly leaves a message that itself contains
            # '>=' (e.g. "running (>=30 days since last update)") untouched, since that '>=' is
            # inside the matched group, never scanned here. Truncate at the first real command
            # separator first: a redirect on a LATER, `&`-chained command (e.g. `call :log "..."
            # & echo hidden > file`) does not mean call :log itself was redirected.
            if _has_unescaped_redirect(_own_command_segment(line[m.end():])):
                continue
            records.append(Record(i, normalize(m.group(1)), 'log'))
    return records


def _log_call_texts(source):
    """The texts of the `call :log` messages that tools/exe_wording.py reads on one source line, in the form it gives
    them (whitespace squashed). Its own pattern, masking and redirect rules are used, so a log call it does not read
    (inside a group whose output goes to a file, or redirected itself) is not in the list. A tagged call is not a log
    call: it echoes its text itself, so :log's hiding of a [DEBUG], [TRACE] or [INSTALL] tag does not apply to it, and
    exe_wording reports both as kind `log`."""
    wording = _wording()
    line = wording._mask_redirected_groups(source.strip())
    return [wording._norm_quoted(m.group(1)) for m in wording._LOG.finditer(line)
            if not wording._hidden_after(line, m.end())]


def _wider_records(lines, text, records):
    """The messages tools/exe_wording.py reads that the line reader did not: it skips an `echo` that
    starts a line (the line reader owns those, and exe_wording joins consecutive ones into one block)
    and any message the line reader already recorded for the same line.

    A message is the same one only when its kind is the same too: `call :log "[DEBUG] x" & echo [DEBUG] x`
    prints the echo whatever :log does with the other, so both are records (a text of the wrong kind was
    taken for a repeat, and the echo was lost). exe_wording reports a log call and a tagged call both as `log`;
    each message is paired with a `call :log` of its source line by its text, and what finds no such call is a
    tagged call (kind `tagged`). The caret of an echo and of an unquoted prompt is already decoded by
    exe_wording, so only the quoted text of a log or a tagged call is decoded here."""
    seen = {}
    for record in records:
        seen.setdefault(record[0], set()).add((getattr(record, 'kind', 'log'), record[1]))
    pending = {}
    extra = []
    for line_no, _label, kind, message in _wording().messages(text):
        source = lines[line_no - 1]
        if kind == 'echo' and _ECHO_LINE_RE.match(source.strip().lstrip('@')):
            continue
        if kind == 'log':
            log_calls = pending.setdefault(line_no, _log_call_texts(source))
            if message in log_calls:
                log_calls.remove(message)
            else:
                kind = 'tagged'
        normalized = normalize(message, decode_carets=kind in ('log', 'tagged'))
        known = seen.setdefault(line_no, set())
        if not normalized or (kind, normalized) in known:
            continue
        known.add((kind, normalized))
        extra.append(Record(line_no, normalized, kind))
    return extra


def extract_records(bat_path: Path):
    """Return a list of Record (a (line_no, normalized_text) pair with a `.kind`) for the
    console-visible messages, ordered by line number."""
    text = bat_path.read_text(encoding='ascii', errors='replace')
    lines = text.split('\n')
    records = _line_records(lines)
    records.extend(_wider_records(lines, text, records))
    records.sort(key=lambda record: record[0])
    return records


@functools.lru_cache(maxsize=8)
def _flatten(corpus: str) -> str:
    """The doc text with every run of whitespace as one space -- the same flattening normalize() gives
    a message, so the console's own indentation (`***   Easiest fix:`) and a quote that wraps over a line
    break still match. Cached: the doc is one string that every message is looked up in."""
    return re.sub(r'\s+', ' ', corpus)


def is_covered(normalized: str, corpus: str) -> bool:
    """True when the demo doc quotes the message, by the heuristic of the module docstring (item 2).

    A piece of 6 characters or more is a match worth trusting on its own, and every such piece has to be in
    the doc. A message with no such piece (`ERROR`, `[OK]`, `done <V> of <V>`) is judged piece by piece
    instead: each piece that holds a letter or a digit has to be in the doc, and a piece of decoration only
    (`***`, `===`, brackets and quotes around a placeholder) says nothing a person could review and needs no
    quote. The first version called every such message covered, so a new `echo ERROR` needed neither a quote
    nor a baseline line (CodeRabbit, fourth review of PR 559)."""
    corpus = _flatten(corpus)
    pieces = [piece.strip() for piece in normalized.split('<V>')]
    long_pieces = [piece for piece in pieces if len(piece) >= 6]
    if long_pieces:
        return all(piece in corpus for piece in long_pieces)
    return all(piece in corpus for piece in pieces if re.search(r'[A-Za-z0-9]', piece))


def classify(records, corpus):
    """Split the records the demo doc does not quote into three lists of (line_no, text):
    (real_user_facing, test_only, log_only). A record the doc quotes is in none of them.
    Test-only wins over log-only when a message is both, so the three lists never overlap.
    A tag-hidden message is log-only only when it goes through :log (a Record of kind `log`,
    which is also what a plain pair counts as). main() prints these lists and the demo-doc
    ratchet test reads the first one."""
    missing = []
    test_only_missing = []
    log_only_missing = []
    for record in records:
        lineno, normalized = record
        kind = getattr(record, 'kind', 'log')
        if is_covered(normalized, corpus):
            continue
        if TEST_ONLY_RE.search(normalized):
            test_only_missing.append((lineno, normalized))
        elif kind == 'log' and LOG_ONLY_RE.search(normalized):
            log_only_missing.append((lineno, normalized))
        else:
            missing.append((lineno, normalized))
    return missing, test_only_missing, log_only_missing


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--file', default='run_setup.bat', help='Batch file to scan (default: run_setup.bat)')
    parser.add_argument('--demo-doc', default='docs/demo-bootstrapper-output.md',
                         help='Demo doc to check coverage against (default: docs/demo-bootstrapper-output.md)')
    parser.add_argument('--include-test-only', action='store_true',
                         help='Also report gaps in HP_TEST-gated / simulated lines (excluded by default, see module docstring)')
    args = parser.parse_args(argv)

    bat_path = Path(args.file)
    doc_path = Path(args.demo_doc)
    if not bat_path.is_file():
        print(f"error: {bat_path} not found", file=sys.stderr)
        return 2
    if not doc_path.is_file():
        print(f"error: {doc_path} not found", file=sys.stderr)
        return 2

    try:
        records = extract_records(bat_path)
        corpus = doc_path.read_text(encoding='utf-8', errors='replace')
    except OSError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    missing, test_only_missing, log_only_missing = classify(records, corpus)

    print(f"Total console-visible records scanned: {len(records)}")
    print(f"Test-only scaffolding, not found (excluded by default, real users never see these): {len(test_only_missing)}")
    print(f"Log-only [DEBUG]/[TRACE]/[INSTALL] lines, not found (kept off the live console, real users never see these): {len(log_only_missing)}")
    print(f"Real-user-facing, not found (worth a manual look): {len(missing)}")
    print()
    for lineno, normalized in missing:
        print(f"line {lineno}: {normalized}")
    if args.include_test_only:
        print()
        print("--- test-only scaffolding, not found ---")
        for lineno, normalized in test_only_missing:
            print(f"line {lineno}: {normalized}")

    return 0


if __name__ == '__main__':
    sys.exit(main())
