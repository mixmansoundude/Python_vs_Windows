from tools import audit_console_messages as acm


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
