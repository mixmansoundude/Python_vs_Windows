"""Items 139 and 140: a folder or file name with ")" or "&" must not change how run_setup.bat is parsed.

cmd.exe expands %VAR% and %~1 into a line before it parses it. Inside a parenthesized block the whole block is read
first, so a ")" in the value closes the block early ("\\ was unexpected at this time."). An "&" in an unquoted value
splits the line at any depth. A value inside double quotes, or a for-loop variable (%%F), is safe: the quotes hold it,
and the loop variable is filled in after the line is parsed. The behavior is shown on Windows by
tests/selfapps_path_chars.ps1 (self.pathchars.*); this is the static guard for the same shapes in the batch file.

derived requirement: the rule is read line by line, because cmd.exe quotes never span lines.
"""
from __future__ import annotations

import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent

EXPANSION = re.compile(r"%(~[a-zA-Z]*[0-9*]|[0-9*]|[A-Za-z_][A-Za-z0-9_()]*(?::[^%\n]*)?%)")

# Unquoted expansions that may stand inside a block: a count, a version, a fixed word, or a value that the batch file
# itself built so that it cannot hold a bare ")" (the name of each says which).
SAFE_IN_BLOCK = {
    "DEP_SOURCE",  # a fixed word: requirements.txt, pyproject, pep723, pipreqs, ...
    "ENVNAME",  # sanitized to [A-Za-z0-9_-]
    "HP_AH_KIND",  # a fixed word
    "HP_DLL_DETECTED_SAFE",  # sanitized by ~dll_pct_sanitize.ps1
    "HP_EMBED_DL_ATTEMPT",  # a count
    "HP_ENTRY_ARGS",  # the py launcher switch
    "HP_FREE_GB",  # a number
    "HP_HELPER_ARGS",  # the py launcher switch
    "HP_PATH_LEN",  # a number
    "HP_PIPREQS_SUMMARY_PHASE",  # ok or failed
    "HP_PIPREQS_VERSION",  # a version
    "HP_PYFILES",  # a count
    "HP_PYI_COLLECT",  # --collect-submodules=NAME for a curated list
    "HP_PYI_EXPAT",  # holds its own quotes around the path
    "HP_STD_ALL",  # names of modules of Python
    "HP_STD_BUILD",  # -P, -I or empty
    "HP_STD_HIDE",  # names of modules of Python
    "HP_STD_LOOK",  # empty, or an option and code in quotes
    "HP_STD_PYI",  # empty, or an option and code in quotes
    "HP_STD_SAFE",  # -P, -I or empty
    "HP_SYS_ARGS",  # the py launcher switch
    "HP_SYS_PY_ARGS",  # the py launcher switch
    "HP_UV_MIN_BYTES",  # a number
    "HP_VISA_PINGN",  # a number
    "MINICONDA_ROOT",  # %PUBLIC%\Documents\Miniconda3
    "PYCOUNT",  # a count
    "PYVER",  # a version
}

# Values that hold a folder or file path, so an unquoted expansion splits the line at an "&".
PATH_NAMES = {
    "CD",
    "~dp0",
    "~1",
    "~f0",
    "HP_CHOOSER_ROOT",
    "HP_CRUMB",
    "HP_ENTRY",
    "HP_EXPAT_DLL",
    "HP_PIPREQS_CMD_LOG",
    "HP_PIPREQS_STAGE_ROOT",
    "HP_PIPREQS_TARGET",
    "HP_PY",
    "MSG",
}

# Lines that print a bare file or module name, not a path. A file named "a&b.py" would still break the two picker
# lines; that is not part of Items 139 and 140, which are about the program folder and a dragged file.
NAME_ONLY_LINES = {
    "echo   If you do nothing, the default file is used: %HP_ENTRY%",
    "echo   [%HP_PICK_I%] %~1",
    "echo ***   %~1",
    'if /I "%HP_RTM_HP%"=="%~1" echo ***   %~1',
    'if /I not "%HP_RTM_HP%"=="%~1" echo ***   %~1, from the package %HP_RTM_HP%',
}


def scan(text: str) -> tuple[list[tuple[int, int, str, str]], int]:
    """Return (line number, block depth, name, line) for every unquoted expansion, and the depth at the end."""
    found = []
    depth = 0
    for number, raw in enumerate(text.split("\n"), 1):
        line = raw.strip()
        if re.match(r"^@?rem(\s|$)", line.lower()) or line.startswith(":"):
            continue
        quoted = False
        i = 0
        while i < len(line):
            char = line[i]
            if char == "^" and not quoted:
                i += 2
                continue
            if char == '"':
                quoted = not quoted
                i += 1
                continue
            if char == "%":
                if line[i : i + 2] == "%%":
                    i += 2
                    continue
                match = EXPANSION.match(line, i)
                if match:
                    if not quoted:
                        name = match.group(1).rstrip("%").split(":")[0]
                        found.append((number, depth, name, line))
                    i = match.end()
                    continue
            if not quoted:
                if char == "(":
                    depth += 1
                elif char == ")" and depth > 0:
                    depth -= 1
            i += 1
    return found, depth


def block_problems(text: str) -> list[str]:
    return [
        "line %d: %%%s is unquoted inside a block: %s" % (number, name, line)
        for number, depth, name, line in scan(text)[0]
        if depth > 0 and name not in SAFE_IN_BLOCK
    ]


# :log and :die echo the message unquoted. This line, earlier in the same routine, makes every "&" in it literal.
MSG_ESCAPE = 'if defined MSG set "MSG=%MSG:&=^&%"'


def escaped_message_lines(text: str) -> set[int]:
    """Numbers of the lines that follow MSG_ESCAPE before the next label."""
    covered = set()
    escaped = False
    for number, raw in enumerate(text.split("\n"), 1):
        line = raw.strip()
        if line.startswith(":") and not line.startswith("::"):
            escaped = False
        elif line == MSG_ESCAPE:
            escaped = True
        elif escaped:
            covered.add(number)
    return covered


def ampersand_problems(text: str) -> list[str]:
    covered = escaped_message_lines(text)
    return [
        "line %d: %%%s is a path and is unquoted: %s" % (number, name, line)
        for number, _depth, name, line in scan(text)[0]
        if name in PATH_NAMES and line not in NAME_ONLY_LINES and not (name == "MSG" and number in covered)
    ]


# cmd.exe refuses a redirect written in front of "for" ("for %L in was unexpected at this time.") and the whole batch
# file stops there. It happened in the pipreqs summary writer of the first version of this fix.
REDIRECT_BEFORE_COMMAND = re.compile(r'>{1,2}\s*(?:"[^"]*"|[^\s"&|()<>]+)\s+(?:for|if)\s', re.IGNORECASE)


def redirect_problems(text: str) -> list[str]:
    return [
        "line %d: a redirect stands in front of for or if: %s" % (number, raw.strip())
        for number, raw in enumerate(text.split("\n"), 1)
        if not re.match(r"^\s*@?(rem(\s|$)|:)", raw.lower()) and REDIRECT_BEFORE_COMMAND.search(raw.strip())
    ]


def _batch_text() -> str:
    return (REPO_ROOT / "run_setup.bat").read_text(encoding="latin-1")


def test_the_scan_reads_the_whole_file_and_ends_outside_every_block():
    found, depth = scan(_batch_text())
    assert depth == 0, "the block depth did not return to 0, so the block rule cannot be trusted"
    assert len(found) > 100, "the scan found too few expansions to be reading the file"
    assert any(d > 0 for _n, d, _name, _line in found)


def test_no_path_is_unquoted_inside_a_block():
    problems = block_problems(_batch_text())
    assert not problems, "\n".join(problems)


def test_no_path_is_unquoted_where_an_ampersand_would_split_the_line():
    problems = ampersand_problems(_batch_text())
    assert not problems, "\n".join(problems)


def test_the_block_rule_can_fail_and_accepts_the_safe_forms():
    bad = 'if not exist "%~dp0" (\n  echo [ERROR] Workspace path invalid: %~dp0\n)\n'
    assert len(block_problems(bad)) == 1
    good = (
        'if not exist "%~dp0" (\n'
        '  for %%D in ("%~dp0.") do echo [ERROR] Workspace path invalid: %%~fD\n'
        '  for /f "delims=" %%L in ("%MSG%") do echo %%L\n'
        ")\n"
    )
    assert block_problems(good) == []
    assert block_problems("echo top level: %~dp0\n") == []


def test_the_ampersand_rule_can_fail_and_accepts_the_safe_forms():
    assert len(ampersand_problems("echo Interpreter: %HP_PY%\n")) == 1
    assert len(ampersand_problems('set "A=--savepath \\"%HP_PIPREQS_TARGET%\\""\n')) == 1
    assert len(ampersand_problems('set "HP_PROBE_ARGS="%HP_ENTRY%"%HP_APP_ARGS%"\n')) == 1
    assert ampersand_problems('for /f "delims=" %%E in ("%HP_ENTRY%") do set "HP_PROBE_ARGS="%%E"%HP_APP_ARGS%"\n') == []
    assert ampersand_problems('for /f "delims=" %%L in ("%MSG%") do echo %date% %%L\n') == []
    assert ampersand_problems('echo Interpreter: "%HP_PY%"\n') == []


def test_a_message_echo_passes_only_after_the_escape_line_of_its_own_routine():
    routine = ':log\nset "MSG=%~1"\n' + MSG_ESCAPE + "\necho %date% %MSG%\n"
    assert ampersand_problems(routine) == []
    assert len(ampersand_problems(routine.replace(MSG_ESCAPE + "\n", ""))) == 1
    assert len(ampersand_problems(routine + ":die\necho %MSG%\n")) == 1
    assert len(ampersand_problems(":log\necho %MSG%\n" + MSG_ESCAPE + "\n")) == 1


def test_no_redirect_stands_in_front_of_for_or_if():
    problems = redirect_problems(_batch_text())
    assert not problems, "\n".join(problems)


def test_the_redirect_rule_can_fail_and_accepts_the_safe_forms():
    assert len(redirect_problems('> "%S%" for /f "delims=" %%L in ("%X%") do echo %%L\n')) == 1
    assert len(redirect_problems('if defined A >> "%LOG%" if defined B echo x\n')) == 1
    assert len(redirect_problems('for %%A in (1) do >nul for %%B in (2) do echo x\n')) == 1
    assert redirect_problems('(for /f "delims=" %%L in ("%X%") do echo %%L) > "%S%"\n') == []
    assert redirect_problems('for /f "delims=" %%L in ("%X%") do >> "%LOG%" echo %%L\n') == []


# for /f skips a line that starts with ";" unless its options set eol. A Windows file name may start with ";", and these
# values can be a bare file name, so a loop over one of them sets eol to "|", which no Windows file name can hold.
NAME_LOOP = re.compile(r'\bfor\s+/f\s+"([^"]*)"\s+%%\w\s+in\s+\("%(?:HP_ENTRY%|HP_CRUMB%|~1)"\)', re.IGNORECASE)


def name_loop_problems(text: str) -> list[str]:
    return [
        "line %d: a for /f over a file name does not set eol=|: %s" % (number, raw.strip())
        for number, raw in enumerate(text.split("\n"), 1)
        if not re.match(r"^\s*@?(rem(\s|$)|:)", raw.lower())
        for match in NAME_LOOP.finditer(raw)
        if "eol=|" not in match.group(1).split()
    ]


def test_a_loop_over_a_file_name_without_eol_is_found():
    line = 'for /f "delims=" %%E in ("%HP_ENTRY%") do set "HP_PROBE_ARGS="%%E"%HP_APP_ARGS%"'
    assert len(name_loop_problems(line)) == 1
    assert len(name_loop_problems('  for /f "delims=" %%L in ("%~1") do echo %%L')) == 1
    assert len(name_loop_problems('for /f "delims=" %%L in ("%HP_CRUMB%") do >> "%LOG%" echo Chosen entry: %%L')) == 1
    assert name_loop_problems(line.replace('"delims="', '"eol=| delims="')) == []


def test_every_loop_over_a_file_name_keeps_a_leading_semicolon():
    text = (REPO_ROOT / "run_setup.bat").read_text(encoding="utf-8", errors="replace")
    assert NAME_LOOP.search(text), "no loop over a file name was read, so this rule shows nothing"
    assert name_loop_problems(text) == []
