import subprocess
import sys
from pathlib import Path

from tools import audit_console_messages as acm

TOOL = Path(__file__).resolve().parents[1] / 'tools' / 'audit_console_messages.py'


def read_batch(tmp_path, *lines):
    """The records the tool reads from a batch file made of these lines."""
    bat = tmp_path / 'run_setup.bat'
    bat.write_text('\n'.join(lines) + '\n', encoding='ascii')
    return acm.extract_records(bat)


def with_kinds(records):
    """(line, text, kind) of each record: kind is 'log', 'tagged', 'echo' or 'prompt'."""
    return [(record[0], record[1], record.kind) for record in records]


def test_normalize_env_var():
    assert acm.normalize('[INFO] Log: %LOG%') == '[INFO] Log: <V>'


def test_normalize_positional_param():
    assert acm.normalize('[ERROR] Workspace path invalid: %~dp0') == '[ERROR] Workspace path invalid: <V>'
    assert acm.normalize('*** Using drag-and-drop file: %~1') == '*** Using drag-and-drop file: <V>'


def test_normalize_for_loop_var():
    assert acm.normalize('[WARN] Repair failed: %%M') == '[WARN] Repair failed: <V>'
    assert acm.normalize('[WARN] zip too small (%%~zS bytes)') == '[WARN] zip too small (<V> bytes)'


def test_normalize_literal_percent_not_consumed_by_later_var():
    # A literal, isolated '%' earlier in the line must not be greedily paired with a
    # real %VAR% later in the same line.
    assert acm.normalize('10% free on %DRIVE%') == '10% free on <V>'


def test_normalize_adjacent_expansions():
    # Realistic adjacent expansions (a separator between them, as always occurs in actual
    # run_setup.bat message text) each normalize independently.
    assert acm.normalize('rc=%RC% size=%SIZE%') == 'rc=<V> size=<V>'


def test_normalize_all_args_param():
    assert acm.normalize('[INFO] Forwarding arguments: %*') == '[INFO] Forwarding arguments: <V>'


def test_normalize_drops_the_caret_of_an_escaped_character():
    # `echo ... ^(CRLF^)` prints (CRLF): the doc quotes what the user sees, so the message text is compared without the escape.
    assert acm.normalize('Windows-style ^(CRLF^); at') == 'Windows-style (CRLF); at'
    assert acm.normalize('a ^& b ^| c ^< d ^> e ^^ f') == 'a & b | c < d > e ^ f'
    assert acm.normalize('^(\\\\server\\share^)') == '(\\\\server\\share)'


def test_normalize_caret_escape_does_not_hide_a_variable_reference():
    assert acm.normalize('Folder ^(%CD%^)') == 'Folder (<V>)'


def test_a_message_the_doc_quotes_as_the_user_sees_it_is_covered_whatever_the_escape(tmp_path):
    bat = tmp_path / 'run_setup.bat'
    bat.write_text('echo *** Please move this script ^(and your .py files^) to a normal folder\n', encoding='ascii')
    records = acm.extract_records(bat)
    assert records == [(1, '*** Please move this script (and your .py files) to a normal folder')]
    assert acm.is_covered(records[0][1], 'doc: *** Please move this script (and your .py files) to a normal folder') is True
    assert acm.is_covered(records[0][1], 'doc: *** Please move this script ^(and your .py files^) to a normal folder') is False


def test_extract_records_skips_echo_control_tokens(tmp_path):
    bat = tmp_path / 'run_setup.bat'
    bat.write_text('@echo off\necho.\necho on\necho [INFO] real message\n', encoding='ascii')
    records = acm.extract_records(bat)
    assert records == [(4, '[INFO] real message')]


def test_extract_records_case_insensitive_call_log(tmp_path):
    bat = tmp_path / 'run_setup.bat'
    bat.write_text('CALL :LOG "[INFO] upper case call"\n', encoding='ascii')
    records = acm.extract_records(bat)
    assert records == [(1, '[INFO] upper case call')]


def test_extract_records_skips_redirected_lines(tmp_path):
    bat = tmp_path / 'run_setup.bat'
    bat.write_text(
        'echo not visible >> log.txt\n'
        'call :log "not visible either" >> log.txt\n'
        'echo [INFO] visible line\n',
        encoding='ascii',
    )
    records = acm.extract_records(bat)
    assert records == [(3, '[INFO] visible line')]


def test_extract_records_skips_single_arrow_redirected_lines(tmp_path):
    bat = tmp_path / 'run_setup.bat'
    bat.write_text(
        'echo not visible > log.txt\n'
        'call :log "not visible either" > log.txt\n'
        'echo [INFO] visible line\n',
        encoding='ascii',
    )
    records = acm.extract_records(bat)
    assert records == [(3, '[INFO] visible line')]


def test_extract_records_keeps_ge_symbol_in_message_content(tmp_path):
    # A message containing a literal '>=' comparison (not a shell redirect) must not be
    # mistaken for a redirected line.
    bat = tmp_path / 'run_setup.bat'
    bat.write_text('call :log "[INFO] running (>=30 days since last update)."\n', encoding='ascii')
    records = acm.extract_records(bat)
    assert records == [(1, '[INFO] running (>=30 days since last update).')]


def test_extract_records_keeps_caret_escaped_redirect_of_nested_command(tmp_path):
    # A caret-escaped redirect belongs to a NESTED command (e.g. a powershell subprocess's own
    # stderr), not to this call :log line itself -- it must not cause a skip.
    bat = tmp_path / 'run_setup.bat'
    bat.write_text(
        'for /f "delims=" %%P in (`powershell -Command "1" 2^>nul`) do call :log "[INFO] Value: %%P"\n',
        encoding='ascii',
    )
    records = acm.extract_records(bat)
    assert records == [(1, '[INFO] Value: <V>')]


def test_extract_records_keeps_call_log_with_redirect_on_later_chained_command(tmp_path):
    # A redirect on a LATER command chained via '&' belongs to that command, not to the
    # call :log that already reached the console before the separator -- it must not cause
    # the call :log record to be dropped.
    bat = tmp_path / 'run_setup.bat'
    bat.write_text('call :log "[INFO] visible" & echo hidden > log.txt\n', encoding='ascii')
    records = acm.extract_records(bat)
    assert records == [(1, '[INFO] visible')]


# derived requirement: cmd.exe caret-escape parity is odd-count-escapes / even-count-active,
# not "any preceding caret escapes" -- see tools/audit_console_messages.py's
# _is_caret_escaped() docstring for the full rule this group regression-tests.
def test_extract_records_keeps_call_log_with_doubled_caret_separator(tmp_path):
    # cmd.exe caret parity: '^^&' is a literal '^' followed by an ACTIVE '&' (the first caret
    # escapes the second, leaving the '&' unescaped) -- so this is a real command separator, and
    # the later command's redirect must not cause the call :log record to be dropped.
    bat = tmp_path / 'run_setup.bat'
    bat.write_text('call :log "[INFO] visible" ^^& echo hidden > log.txt\n', encoding='ascii')
    records = acm.extract_records(bat)
    assert records == [(1, '[INFO] visible')]


def test_extract_records_keeps_call_log_with_doubled_caret_pipe_separator(tmp_path):
    # Same parity rule for '|': '^^|' is a literal '^' followed by an ACTIVE '|'.
    bat = tmp_path / 'run_setup.bat'
    bat.write_text('call :log "[INFO] visible" ^^| echo hidden > log.txt\n', encoding='ascii')
    records = acm.extract_records(bat)
    assert records == [(1, '[INFO] visible')]


def test_extract_records_skips_call_log_with_single_caret_escaped_ampersand(tmp_path):
    # Contrast case: a SINGLE caret ('^&') genuinely escapes the '&' into literal text -- there
    # is no real separator here, so the whole line (including its trailing redirect) is one
    # command and the call :log record is correctly dropped.
    bat = tmp_path / 'run_setup.bat'
    bat.write_text('call :log "[INFO] hidden" ^& echo also_hidden > log.txt\n', encoding='ascii')
    records = acm.extract_records(bat)
    assert records == []


def test_extract_records_skips_call_log_with_redirect_in_same_segment(tmp_path):
    # A redirect immediately after the closing quote, with no intervening command
    # separator, DOES belong to this call :log -- it must still be skipped.
    bat = tmp_path / 'run_setup.bat'
    bat.write_text('call :log "[INFO] hidden" > log.txt\n', encoding='ascii')
    records = acm.extract_records(bat)
    assert records == []


def test_is_covered_true_when_all_segments_present():
    assert acm.is_covered('[INFO] Log: <V>', '... [INFO] Log: C:\\work\\ ...') is True


def test_is_covered_false_when_missing():
    assert acm.is_covered('[WARN] never documented anywhere', 'totally unrelated corpus text') is False


def test_is_covered_reads_the_doc_with_every_run_of_whitespace_as_one_space():
    # The message text is whitespace-flattened (normalize), so the doc is too: a quote may keep the console's own
    # indentation ("***   Easiest fix:" prints three spaces) and may wrap over a line break or a tab.
    message = acm.normalize('***   Easiest fix: delete this copy and download it again --')
    assert message == '*** Easiest fix: delete this copy and download it again --'
    assert acm.is_covered(message, '***   Easiest fix: delete this copy and download it again --') is True
    assert acm.is_covered(message, '*** Easiest fix: delete this copy\n    and download it again --') is True
    assert acm.is_covered(message, '*** Easiest\tfix:  delete this copy and download it again --') is True


def test_is_covered_flattening_keeps_the_words_and_their_order():
    message = '*** Easiest fix: delete this copy and download it again --'
    assert acm.is_covered(message, '*** Easiest fix: download it again and delete this copy --') is False
    assert acm.is_covered(message, '*** Easiestfix: delete this copy and download it again --') is False


def test_is_covered_flattening_works_for_a_message_with_a_placeholder():
    message = acm.normalize('[ERROR] This folder does not appear to be writable: "%CD%"')
    assert acm.is_covered(message, '[ERROR]  This folder does not appear\nto be writable: "C:\\work"') is True


def test_is_covered_needs_a_short_message_to_be_in_the_doc():
    # A message whose literal text is shorter than 6 characters has no segment long enough to match, and the first
    # version of is_covered called it covered whatever the doc said: `echo ERROR` was a new console message that
    # needed neither a quote nor a baseline line (CodeRabbit, fourth review of PR 559).
    assert acm.is_covered('ERROR', '') is False
    assert acm.is_covered('[OK]', 'some other text') is False
    assert acm.is_covered('ERROR', 'an ERROR happens here') is True
    assert acm.is_covered('[OK]', 'the console shows [OK] now') is True


def test_is_covered_lets_a_message_of_decoration_only_go_unquoted():
    # With the placeholders taken out, a message of asterisks, equal signs and brackets holds no letter or digit, so it
    # says nothing a person could review and needs no quote.
    for message in ('***', '<V>', '[<V>] <V>', '<V> <V> <V>', '"<V>" "<V>"', '=== <V> ==='):
        assert acm.is_covered(message, '') is True, message


def test_is_covered_reads_a_short_message_with_a_placeholder_piece_by_piece():
    # With no piece of 6 characters, each piece that holds a letter or a digit has to be in the doc on its own. The
    # first version joined the pieces (`ok  done`, with the two spaces the placeholder leaves), which a doc read with
    # every run of whitespace as one space can never hold, so such a message could not be quoted at all.
    assert acm.is_covered('ok <V> done', 'the console shows ok 5 done') is True
    assert acm.is_covered('ok <V> done', '') is False
    assert acm.is_covered('ok <V> done', 'only ok here') is False


def test_classify_reports_a_short_message_the_doc_does_not_quote():
    records = [acm.Record(1, 'ERROR', 'echo'), acm.Record(2, '***', 'echo')]
    assert acm.classify(records, '') == ([(1, 'ERROR')], [], [])
    assert acm.classify(records, 'the doc shows ERROR once') == ([], [], [])


def test_main_reports_error_on_missing_file(tmp_path, capsys):
    missing = tmp_path / 'nope.bat'
    doc = tmp_path / 'demo.md'
    doc.write_text('placeholder', encoding='utf-8')
    result = acm.main(['--file', str(missing), '--demo-doc', str(doc)])
    captured = capsys.readouterr()
    assert result == 2
    assert 'not found' in captured.err


def test_main_reports_error_on_directory_path(tmp_path, capsys):
    doc = tmp_path / 'demo.md'
    doc.write_text('placeholder', encoding='utf-8')
    result = acm.main(['--file', str(tmp_path), '--demo-doc', str(doc)])
    captured = capsys.readouterr()
    assert result == 2
    assert 'not found' in captured.err


def test_classify_splits_the_messages_the_doc_does_not_quote_into_three_buckets():
    records = [
        (1, '[INFO] Chosen entry: <V>'),
        (2, '[WARN] Something new happened.'),
        (3, '[TEST] HP_TEST_FORCE_FAIL is simulating a failure'),
        (4, '[DEBUG] a detail for the log'),
        (5, '[TRACE] a trace line for the log'),
        (6, '[INSTALL] pip output goes to the log'),
    ]
    missing, test_only, log_only = acm.classify(records, '[INFO] Chosen entry: app.py')
    assert missing == [(2, '[WARN] Something new happened.')]
    assert test_only == [(3, '[TEST] HP_TEST_FORCE_FAIL is simulating a failure')]
    assert log_only == [
        (4, '[DEBUG] a detail for the log'),
        (5, '[TRACE] a trace line for the log'),
        (6, '[INSTALL] pip output goes to the log'),
    ]


def test_classify_returns_nothing_for_a_message_the_doc_quotes():
    # A quoted [DEBUG] line is covered like any other, so it is in no bucket.
    records = [(1, '[DEBUG] a detail for the log')]
    assert acm.classify(records, 'the doc quotes [DEBUG] a detail for the log here') == ([], [], [])


def test_classify_puts_a_message_that_is_test_only_and_log_only_in_the_test_only_bucket():
    records = [(1, '[DEBUG] HP_TEST_FORCE_FAIL is set')]
    missing, test_only, log_only = acm.classify(records, '')
    assert (missing, log_only) == ([], [])
    assert test_only == records


def test_classify_hides_only_a_message_that_starts_with_the_log_tag():
    # :log keeps a message off the console only when its first characters are the tag, so a tag
    # in the middle of an ordinary message does not hide it.
    records = [(1, '[INFO] Details are in the [DEBUG] section of the log.')]
    missing, test_only, log_only = acm.classify(records, '')
    assert (test_only, log_only) == ([], [])
    assert missing == records


def test_main_prints_the_count_of_each_bucket(tmp_path, capsys):
    bat = tmp_path / 'run_setup.bat'
    bat.write_text(
        'echo [INFO] A line the doc quotes\n'
        'echo [WARN] A line the doc does not quote\n'
        'call :log "[DEBUG] a detail for the log"\n'
        'echo [TEST] HP_TEST_FORCE_FAIL is simulating a failure\n',
        encoding='ascii',
    )
    doc = tmp_path / 'demo.md'
    doc.write_text('[INFO] A line the doc quotes', encoding='utf-8')
    result = acm.main(['--file', str(bat), '--demo-doc', str(doc)])
    out = capsys.readouterr().out
    assert result == 0
    assert 'Total console-visible records scanned: 4' in out
    assert 'real users never see these): 1' in out and out.count('real users never see these): 1') == 2
    assert 'Real-user-facing, not found (worth a manual look): 1' in out
    assert 'line 2: [WARN] A line the doc does not quote' in out
    assert 'line 3:' not in out and 'line 4:' not in out


# ---------------------------------------------------------------------------------------------
# What the reader sees (CodeRabbit review of PR 559): a message with an apostrophe, an echo that
# is not at the start of its line, a tagged call, a prompt and a second call on one line.
# ---------------------------------------------------------------------------------------------

def test_extract_records_keeps_an_apostrophe_inside_a_double_quoted_call_log(tmp_path):
    # The first pattern ended the text at the apostrophe of "it's", so the baseline listed a message cut in half.
    records = read_batch(tmp_path, 'call :log "[WARN] The program it\'s still running after 30 seconds"')
    assert records == [(1, "[WARN] The program it's still running after 30 seconds")]


def test_extract_records_reads_an_echo_that_is_not_at_the_start_of_its_line(tmp_path):
    records = read_batch(
        tmp_path,
        'if exist "x.txt" echo [INFO] found the file again',
        'if errorlevel 1 (echo [WARN] first branch text) else (echo [INFO] second branch text)',
        'call :thing || echo [WARN] thing failed to run',
    )
    assert with_kinds(records) == [
        (1, '[INFO] found the file again', 'echo'),
        (2, '[WARN] first branch text', 'echo'),
        (2, '[INFO] second branch text', 'echo'),
        (3, '[WARN] thing failed to run', 'echo'),
    ]


def test_extract_records_skips_an_inline_echo_that_goes_to_a_file(tmp_path):
    assert read_batch(tmp_path, 'if exist x (echo hidden > log.txt)') == []


def test_extract_records_reads_the_text_of_a_tagged_call(tmp_path):
    # `call :die "[ERROR] ..." 3` and the other calls that take a tagged text print it on the console.
    records = read_batch(
        tmp_path,
        'call :die "[ERROR] Something fatal happened here" 3',
        'call :handle_conda_failure "[ERROR] conda bulk install failed"',
        'call :warn_build_incomplete "[WARN] build did not finish"',
    )
    # Their kind is `tagged`, not `log`: they do not pass through :log, so :log's tag hiding does not apply.
    assert with_kinds(records) == [
        (1, '[ERROR] Something fatal happened here', 'tagged'),
        (2, '[ERROR] conda bulk install failed', 'tagged'),
        (3, '[WARN] build did not finish', 'tagged'),
    ]


def test_extract_records_reads_a_prompt(tmp_path):
    records = read_batch(
        tmp_path,
        'set /p "ANSWER=Build the standalone EXE now? [Y/N] "',
        'choice /C YN /M "Install it now?"',
    )
    assert with_kinds(records) == [
        (1, 'Build the standalone EXE now? [Y/N]', 'prompt'),
        (2, 'Install it now?', 'prompt'),
    ]


def test_extract_records_reads_a_second_call_log_on_one_line(tmp_path):
    records = read_batch(tmp_path, 'call :log "[INFO] first one" & call :log "[INFO] second one"')
    assert with_kinds(records) == [(1, '[INFO] first one', 'log'), (1, '[INFO] second one', 'log')]


def test_extract_records_keeps_a_call_log_whose_standard_error_is_redirected(tmp_path):
    # `2>>` sends the error stream to the file and leaves the text on the console.
    records = read_batch(tmp_path, 'call :log "[INFO] stderr only" 2>> log.txt')
    assert with_kinds(records) == [(1, '[INFO] stderr only', 'log')]


def test_a_line_that_two_readers_see_is_one_record(tmp_path):
    records = read_batch(
        tmp_path,
        'echo [INFO] a plain echo line',
        'call :log "[INFO] a plain log line"',
        'for /f %%P in (x) do call :log "[INFO] Value: %%P"',
    )
    assert [tuple(record) for record in records] == [
        (1, '[INFO] a plain echo line'),
        (2, '[INFO] a plain log line'),
        (3, '[INFO] Value: <V>'),
    ]


def test_each_record_says_whether_it_is_an_echo_a_log_call_or_a_prompt(tmp_path):
    records = read_batch(
        tmp_path,
        'echo [INFO] a plain echo line',
        'call :log "[INFO] a plain log line"',
        'for /f %%P in (x) do call :log "[INFO] Value: %%P"',
        'set /p "ANSWER=Build the standalone EXE now? [Y/N] "',
    )
    assert with_kinds(records) == [
        (1, '[INFO] a plain echo line', 'echo'),
        (2, '[INFO] a plain log line', 'log'),
        (3, '[INFO] Value: <V>', 'log'),
        (4, 'Build the standalone EXE now? [Y/N]', 'prompt'),
    ]


def test_a_record_is_a_pair_with_a_kind():
    record = acm.Record(3, 'text', 'echo')
    assert record == (3, 'text') and hash(record) == hash((3, 'text'))
    line_no, text = record
    assert (line_no, text, record.kind) == (3, 'text', 'echo')
    assert acm.Record(1, 'x').kind == 'log'


def test_classify_hides_a_log_tag_only_for_a_message_that_goes_through_call_log():
    # :log keeps a [DEBUG], [TRACE] or [INSTALL] text off the console; a direct echo or a prompt prints it.
    records = [
        acm.Record(1, '[DEBUG] a detail for the log', 'log'),
        acm.Record(2, '[DEBUG] a detail that a direct echo prints', 'echo'),
        acm.Record(3, '[TRACE] a prompt that shows a tag', 'prompt'),
        acm.Record(4, '[TEST] HP_TEST_FORCE_FAIL is simulating a failure', 'echo'),
    ]
    missing, test_only, log_only = acm.classify(records, '')
    assert log_only == [(1, '[DEBUG] a detail for the log')]
    assert missing == [(2, '[DEBUG] a detail that a direct echo prints'), (3, '[TRACE] a prompt that shows a tag')]
    assert test_only == [(4, '[TEST] HP_TEST_FORCE_FAIL is simulating a failure')]


def test_the_command_line_runs_under_isolated_mode_and_counts_every_kind(tmp_path):
    # `python -I` puts neither the script's folder nor the current folder on the path: the tool finds the
    # reader of tools/exe_wording.py by its file name, and a plain import of it would fail here.
    bat = tmp_path / 'run_setup.bat'
    bat.write_text(
        'call :log "[WARN] The program it\'s still running"\n'
        'if exist x.txt echo [INFO] found it again\n'
        'set /p "ANSWER=Build the standalone EXE now? [Y/N] "\n',
        encoding='ascii',
    )
    doc = tmp_path / 'demo.md'
    doc.write_text('nothing is quoted here', encoding='utf-8')
    done = subprocess.run(
        [sys.executable, '-I', str(TOOL), '--file', str(bat), '--demo-doc', str(doc)],
        cwd=str(tmp_path), capture_output=True, text=True, timeout=120,
    )
    assert done.returncode == 0, done.stderr
    assert 'Total console-visible records scanned: 3' in done.stdout, done.stdout
    assert "line 1: [WARN] The program it's still running" in done.stdout, done.stdout


# ---------------------------------------------------------------------------------------------
# What the second CodeRabbit review of PR 559 found: a caret decoded twice, a message dropped
# because another kind of message on the same line had the same text, a tagged call that the
# log-tag rule hid, and a line-start echo that prints although it redirects only the error stream.
# ---------------------------------------------------------------------------------------------

def test_a_caret_in_an_inline_echo_is_decoded_once(tmp_path):
    # tools/exe_wording.py already turns `^^` into `^` in the text of an echo it reads, and normalize() then
    # removed the one caret that was left: the message came out as `23`. cmd.exe prints `2^3`.
    records = read_batch(tmp_path, 'if exist x echo [WARN] Use 2^^3 as the value')
    assert with_kinds(records) == [(1, '[WARN] Use 2^3 as the value', 'echo')]


def test_a_caret_in_a_prompt_is_decoded_once(tmp_path):
    # An unquoted prompt is decoded once by tools/exe_wording.py (`^^` is one caret). A quoted prompt is not
    # decoded at all, because cmd.exe takes a caret between double quotes literally.
    records = read_batch(
        tmp_path,
        'set /p A=Use 2^^3 now?',
        'set /p "A=Use 2^3 now? "',
        'choice /C YN /M "Use 2^3 now?"',
    )
    assert with_kinds(records) == [
        (1, 'Use 2^3 now?', 'prompt'),
        (2, 'Use 2^3 now?', 'prompt'),
        (3, 'Use 2^3 now?', 'prompt'),
    ]


def test_a_caret_in_a_log_call_or_a_tagged_call_is_still_decoded_once(tmp_path):
    # tools/exe_wording.py leaves the text between the double quotes as written. `:log` and `:die` echo it
    # unquoted, where cmd.exe reads `^&` as `&`, so normalize() is the one place that decodes it.
    records = read_batch(
        tmp_path,
        'call :log "[INFO] first" & call :log "[INFO] a ^& b"',
        'call :die "[ERROR] a ^& b" 3',
    )
    assert [tuple(record) for record in records] == [
        (1, '[INFO] first'),
        (1, '[INFO] a & b'),
        (2, '[ERROR] a & b'),
    ]


def test_a_log_call_and_an_echo_with_the_same_text_on_one_line_are_two_records(tmp_path):
    # The echo was dropped as "already seen" because only the text of each record was remembered: the visible
    # echo vanished behind a log call whose [DEBUG] text :log keeps off the console.
    records = read_batch(tmp_path, 'call :log "[DEBUG] shared detail" & echo [DEBUG] shared detail')
    assert with_kinds(records) == [
        (1, '[DEBUG] shared detail', 'log'),
        (1, '[DEBUG] shared detail', 'echo'),
    ]
    missing, test_only, log_only = acm.classify(records, '')
    assert missing == [(1, '[DEBUG] shared detail')]
    assert log_only == [(1, '[DEBUG] shared detail')]
    assert test_only == []


def test_a_log_call_and_a_tagged_call_with_the_same_text_on_one_line_are_two_records(tmp_path):
    records = read_batch(tmp_path, 'call :log "[INFO] same words" & call :die "[INFO] same words" 3')
    assert with_kinds(records) == [
        (1, '[INFO] same words', 'log'),
        (1, '[INFO] same words', 'tagged'),
    ]


def test_a_tagged_call_is_not_hidden_by_the_log_tag_rule(tmp_path):
    # :die echoes its text itself (`echo %date% %time% %MSG%`), so a [DEBUG] text in `call :die` is printed,
    # unlike the same text in `call :log`.
    records = read_batch(tmp_path, 'call :die "[DEBUG] probe" 3', 'call :log "[DEBUG] probe too"')
    assert with_kinds(records) == [
        (1, '[DEBUG] probe', 'tagged'),
        (2, '[DEBUG] probe too', 'log'),
    ]
    missing, test_only, log_only = acm.classify(records, '')
    assert missing == [(1, '[DEBUG] probe')]
    assert log_only == [(2, '[DEBUG] probe too')]
    assert test_only == []


def test_classify_keeps_a_tagged_record_with_a_log_tag_as_a_message():
    record = acm.Record(5, '[TRACE] a tagged call prints it', 'tagged')
    assert acm.classify([record], '') == ([(5, '[TRACE] a tagged call prints it')], [], [])


def test_a_line_start_echo_that_redirects_only_the_error_stream_is_a_message(tmp_path):
    # `2>nul`, `2>> file` and `>&2` leave the text on the console, so the echo prints. The line reader dropped
    # every line-start echo that has an unescaped `>` anywhere in it.
    records = read_batch(
        tmp_path,
        'echo [WARN] this still prints 2>nul',
        'echo [INFO] this one too 2>> log.txt',
        'echo [WARN] to the error stream >&2',
    )
    assert with_kinds(records) == [
        (1, '[WARN] this still prints', 'echo'),
        (2, '[INFO] this one too', 'echo'),
        (3, '[WARN] to the error stream', 'echo'),
    ]


def test_a_line_start_echo_chained_before_a_redirected_one_is_a_message(tmp_path):
    records = read_batch(tmp_path, 'echo [INFO] visible & echo hidden > log.txt')
    assert with_kinds(records) == [(1, '[INFO] visible', 'echo')]


def test_a_line_start_echo_keeps_an_arrow_between_double_quotes(tmp_path):
    # A `>` between double quotes is text and not a redirect: cmd.exe prints the quotes and the arrow.
    records = read_batch(tmp_path, 'echo "[INFO] a > b is quoted"')
    assert with_kinds(records) == [(1, '"[INFO] a > b is quoted"', 'echo')]


def test_a_line_start_echo_that_writes_to_a_file_or_a_pipe_is_still_not_a_message(tmp_path):
    # The redirected line-start echoes of the real file (12 write to a file, 4 are piped into findstr) stay out.
    records = read_batch(
        tmp_path,
        'echo {"state":"ok"}> "status.json"',
        'echo "%~1"| findstr /l /c:"x" >nul',
        'echo text 1>> log.txt',
        'echo more text >log.txt 2>&1',
    )
    assert records == []


def test_chained_line_start_echoes_are_one_message_each(tmp_path):
    # `&`, `&&` and `||` end the text of an echo in cmd.exe, so each echo of a chained line is its own message.
    # The line reader took the rest of the line (`... & echo ...`) as one text (CodeRabbit, third review of PR 559):
    # two ordinary chained echoes then failed the ratchet with the chain in their text, and a test-only echo
    # chained with a new warning exempted the warning too (next test).
    records = read_batch(
        tmp_path,
        'echo [INFO] Step one done & echo [INFO] Step two done',
        'echo [INFO] first && echo [INFO] second',
        'echo [INFO] primary || echo [WARN] fallback',
        '@echo [INFO] with an at sign & echo [INFO] and another',
    )
    assert with_kinds(records) == [
        (1, '[INFO] Step one done', 'echo'),
        (1, '[INFO] Step two done', 'echo'),
        (2, '[INFO] first', 'echo'),
        (2, '[INFO] second', 'echo'),
        (3, '[INFO] primary', 'echo'),
        (3, '[WARN] fallback', 'echo'),
        (4, '[INFO] with an at sign', 'echo'),
        (4, '[INFO] and another', 'echo'),
    ]


def test_a_test_only_echo_chained_with_a_new_message_does_not_hide_it(tmp_path):
    # classify() looks for `[TEST]` in the text of a record, so one record for the whole chain exempted the
    # undocumented warning that follows the test-only text: a silent miss, the worst way for the ratchet to fail.
    records = read_batch(tmp_path, 'echo [TEST] fixture detail & echo [WARN] newly visible message')
    missing, test_only, log_only = acm.classify(records, '')
    assert missing == [(1, '[WARN] newly visible message')]
    assert test_only == [(1, '[TEST] fixture detail')]
    assert log_only == []


def test_the_command_chained_after_a_line_start_echo_is_not_part_of_its_text(tmp_path):
    records = read_batch(
        tmp_path,
        'echo [INFO] saved & set "X=1"',
        'echo [INFO] opening & goto :next',
        'echo [INFO] listing & dir /b',
    )
    assert with_kinds(records) == [
        (1, '[INFO] saved', 'echo'),
        (2, '[INFO] opening', 'echo'),
        (3, '[INFO] listing', 'echo'),
    ]


def test_a_log_call_chained_after_a_line_start_echo_is_still_read_once(tmp_path):
    records = read_batch(tmp_path, 'echo [WARN] first & call :log "[WARN] second"')
    assert with_kinds(records) == [(1, '[WARN] first', 'echo'), (1, '[WARN] second', 'log')]


def test_a_line_start_echo_piped_into_a_command_is_not_a_message(tmp_path):
    # A pipe sends the text to the next command and nothing reaches the console. With no `>` on the line the
    # reader used to take `echo x | findstr y` for the message `x | findstr y` (the one limit that was stated).
    records = read_batch(
        tmp_path,
        'echo [WARN] piped | findstr /l /c:"WARN"',
        'echo "%~1"| findstr /l /c:"x"',
    )
    assert records == []


def test_a_separator_behind_a_caret_or_between_double_quotes_does_not_split_a_line_start_echo(tmp_path):
    # Controls for the split above: an escaped `&`, a literal caret before an escaped `&` and a separator
    # between double quotes are text, so each of these stays one message.
    records = read_batch(
        tmp_path,
        'echo [INFO] Step one ^& more',
        'echo Use 2^^3 and 2^&3 here',
        'echo "[INFO] R&D report | draft"',
    )
    assert with_kinds(records) == [
        (1, '[INFO] Step one & more', 'echo'),
        (2, 'Use 2^3 and 2&3 here', 'echo'),
        (3, '"[INFO] R&D report | draft"', 'echo'),
    ]


def test_a_doubled_caret_does_not_escape_the_separator_after_it(tmp_path):
    # `^^` is a literal caret, so the `&` that follows it is a real separator.
    records = read_batch(tmp_path, 'echo [INFO] a ^^& echo [INFO] b')
    assert with_kinds(records) == [(1, '[INFO] a ^', 'echo'), (1, '[INFO] b', 'echo')]


def test_a_dotted_echo_after_a_plain_one_is_its_own_message(tmp_path):
    # `echo.text` is an echo too: `echo.` is the usual blank line and text may follow the dot. The line reader owned
    # only `echo text`, while tools/exe_wording.py joins consecutive echo lines into one block that starts at the
    # block's first line, and a block that starts with a line the line reader owns is dropped as already read. So the
    # dotted line after a plain one was in no record at all (CodeRabbit, fourth review of PR 559).
    records = read_batch(tmp_path, 'echo [INFO] documented message', 'echo.[WARN] newly visible message')
    assert with_kinds(records) == [
        (1, '[INFO] documented message', 'echo'),
        (2, '[WARN] newly visible message', 'echo'),
    ]


def test_a_dotted_echo_before_a_plain_one_is_not_joined_with_it(tmp_path):
    # The same hole the other way round: the block starts at the dotted line, which the line reader did not own, so
    # the two lines came out as one message `[INFO] first line [WARN] second line` that no doc quotes.
    records = read_batch(tmp_path, 'echo.[INFO] first line', 'echo [WARN] second line')
    assert with_kinds(records) == [
        (1, '[INFO] first line', 'echo'),
        (2, '[WARN] second line', 'echo'),
    ]


def test_a_block_of_dotted_and_plain_echoes_gives_one_message_per_line(tmp_path):
    records = read_batch(tmp_path, 'echo.[INFO] one', 'echo [INFO] two', 'echo.[INFO] three')
    assert with_kinds(records) == [
        (1, '[INFO] one', 'echo'),
        (2, '[INFO] two', 'echo'),
        (3, '[INFO] three', 'echo'),
    ]


def test_every_spelling_of_a_dotted_echo_is_read_beside_a_plain_one(tmp_path):
    plain = 'echo [INFO] plain form'
    for shape in ('echo.[INFO] dotted form', '@echo.[INFO] dotted form', 'ECHO.[INFO] dotted form', 'echo. [INFO] dotted form'):
        for lines in ([plain, shape], [shape, plain], [shape, plain, shape], [plain, shape, plain]):
            expected = [
                (number, '[INFO] plain form' if line == plain else '[INFO] dotted form', 'echo')
                for number, line in enumerate(lines, 1)
            ]
            assert with_kinds(read_batch(tmp_path, *lines)) == expected, lines


def test_a_blank_dotted_echo_and_a_hidden_one_are_no_message_and_split_nothing(tmp_path):
    # Controls: `echo.` prints an empty line and `echo.>>file` writes one, so neither is a message, and the message
    # on each side of them stays its own record.
    records = read_batch(
        tmp_path,
        'echo [INFO] before the blank',
        'echo.',
        'echo [INFO] between the blanks',
        'echo.>>"~file.txt"',
        'echo [INFO] after the blanks',
    )
    assert with_kinds(records) == [
        (1, '[INFO] before the blank', 'echo'),
        (3, '[INFO] between the blanks', 'echo'),
        (5, '[INFO] after the blanks', 'echo'),
    ]


def test_chained_and_redirected_dotted_echoes_are_read_like_plain_ones(tmp_path):
    records = read_batch(
        tmp_path,
        'echo.[INFO] Step one done & echo.[INFO] Step two done',
        'echo.[INFO] goes to a file > log.txt',
        'echo.[WARN] still prints 2>nul',
    )
    assert with_kinds(records) == [
        (1, '[INFO] Step one done', 'echo'),
        (1, '[INFO] Step two done', 'echo'),
        (3, '[WARN] still prints', 'echo'),
    ]


def test_the_line_reader_and_exe_wording_own_the_same_echo_lines():
    # A line-start echo is read by the line reader, or by tools/exe_wording.py when it is chained, redirected or part
    # of a block, and the second reader drops a block whose first line the first one owns. If the two disagree about
    # which lines are echoes, a line is read twice or by nobody, which is how the dotted form fell out (CodeRabbit,
    # fourth review of PR 559). `echo(text)` and `echo:text` are read by neither, and the real file has none.
    wording = acm._wording()
    shapes = (
        'echo text', 'echo\ttext', 'ECHO text', '@echo text', '  echo text',
        'echo.text', 'echo. text', 'ECHO.text', '@echo.text', 'echo.',
        'echo', 'echoes text', 'echo(text)', 'echo:text', 'rem echo text',
    )
    for shape in shapes:
        mine = acm._ECHO_LINE_RE.match(shape.strip().lstrip('@')) is not None
        theirs = wording._ECHO.match(shape.strip()) is not None
        assert mine == theirs, shape
    bat = Path(__file__).resolve().parents[1] / 'run_setup.bat'
    lines = bat.read_bytes().decode('ascii', errors='replace').splitlines()
    assert len(lines) > 1000
    disagree = [
        (number, line)
        for number, line in enumerate(lines, 1)
        if (acm._ECHO_LINE_RE.match(line.strip().lstrip('@')) is not None) != (wording._ECHO.match(line.strip()) is not None)
    ]
    assert not disagree, disagree[:5]
