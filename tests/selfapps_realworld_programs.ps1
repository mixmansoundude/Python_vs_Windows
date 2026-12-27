# ASCII only
# selfapps_realworld_programs.ps1 - CLAUDE.md Item 136: programs from outside this repository, run the way a beginner
# runs them.
#
# The curated example apps (selfapps_example_apps.ps1, Item 74) were written for this repository and are tidy. This script
# runs code nobody wrote for the bootstrapper: a small package downloaded from GitHub as a whole repository, mini projects
# and beginner scripts from public collections, and two programs written in the style of forum and classroom code. The
# files are vendored under tests/fixtures/realworld (nothing is fetched at CI time); tests/fixtures/realworld/SOURCES.md
# names each source, its commit, its license and whether the code is copied or written in that style.
#
# Each folder's files are copied into a scratch folder with a copy of the bootstrapper, and the bootstrapper starts with
# no argument and no skip hook, so the whole default path runs: entry selection, dependency discovery, the install, the
# PyInstaller build and the verification run of the EXE. A program that asks questions gets its answers from a file on
# standard input (the way tests/selfapps_interactive_stdin.ps1 types for the user); every other run gets a closed one.
#
# What a pass asserts for each program (every sub-check is a named detail):
#   fixtureFound  the folder exists under tests/fixtures/realworld
#   exit 0        the bootstrapper exited 0 and ~bootstrap.status.json says state ok
#   exe built     dist\<env>.exe exists and the log says "EXE smokerun: exited 0 (ok)" (the EXE's own verification run;
#                 "Entry smoke exit=0" alone is not enough, the interpreter fallback logs it too)
#   entry         when the program names one, the log chose that file ("Chosen entry: <file>")
#   output        when the program prints something fixed, that pattern is in ~run.out.txt (stdout of the verification run)
#   file          when the program writes a file instead of printing, the file appears (next to the program or in dist)
#   batKept       run_setup.bat is still in the folder after the run (a program may move or delete files around it)
#   reqsOk        requirements.txt, when there is one after the run, is still readable text: decoded the way its first bytes
#                 say (UTF-8, or UTF-16 with a byte order mark), it holds only ASCII characters
#   reqsOnly      for -ReqsOnly, the packages in requirements.txt after the run are the ones that pattern names and no others
#   page          for -PageUrl (a web server), that address answers during the check run with a page that matches
#                 -PageExpect. A server never ends by itself, so the scenario ends it once the page was read, and "the EXE
#                 answered" replaces "exe built"'s "EXE smokerun: exited 0 (ok)"
#   console       when a row names one (-ExpectConsole), that pattern is in the console log of the bootstrapper
#   drop          for -DropFile, the EXE started with that file exits 0 and writes -DropExpectFile next to it
#   quiet GUI     for a program with a window and no console output (-QuietGui), the verification run is force-stopped
#                 after about 30 seconds (README REQ-018.6): the log says "Run Status: TIMED OUT (hit the ~30s
#                 verification cap" and the program wrote nothing to stderr; this replaces "exe built"'s
#                 "EXE smokerun: exited 0 (ok)", every other part of the verdict stays
# A run that does not finish inside 15 minutes is stopped and reported (timedOut) instead of holding the job.
#
# Known issues (agreed 2026-12-18, CLAUDE.md Item 136): a program the bootstrapper cannot handle yet is called with
# -KnownIssue @{ fix; state; fails; match }. Its row passes only while the run fails the recorded way: the ordinary
# verdict above is false (fullPass), ~bootstrap.status.json says `state`, and `match` (a regex) is found in the boot log, the
# setup log or the program's own stderr (~run.err.txt). `fails` names the checks that failed in the recorded run (see
# $checks below): failedChecks must be exactly those, so a second failure is red.
# `state = 'timeout'` records a run that never ends: the row then
# needs timedOut (the run reached its -TimeoutSec) and ~smokerun_killed.txt left in the scratch folder (the silent stop
# fired and the check never returned) in place of a status state, so a hang costs minutes, not the 15. A run that succeeds is red with knownIssueFixed true, and a run
# that fails another way is red too (AGENTS.md "No false green"). The fix PR for a program flips its row in one commit:
# delete the -KnownIssue argument at that program's call below, and the program's name from KNOWN_ISSUES and
# KNOWN_FAILURE_SAMPLES in tests/test_realworld_fixtures.py; the row then asserts full success again.
# chosenEntry, pythonFileCountLine, errorLines, runOutTail, runErrTail and bootTail are information for a red row.
#
# A red row here is a finding about the bootstrapper on real code, not a reason to change the program: record it as a
# known issue (below) with the change that will fix it, and fix the bootstrapper in that change (red test first).
#
# derived requirement: ids stay literal at each Write-NdjsonRow call site (tools/check_ndjson_registry.py scans text,
# not PowerShell).
#
# Second batch (2026-12-20): eight more programs (a requests + bs4 scraper, a package run with python -m that needs its
# options, a pandas gradebook with a data subfolder, a Pillow + tkinter converter with an old pin, a turtle drawing, a
# script named like the package it imports, a Python 2 fallback import, local modules named like PyPI packages).
#
# Third batch (2026-12-21): eight Excel, data-processing and file-in, file-out programs (an openpyxl + pandas tutorial
# reading an .xlsx, pandas' to_excel/read_excel tutorial with a helper module, a forum-style CSV-to-Excel snippet whose
# Excel engine is never imported, a pandas CSV merger with an old pin, a PyPDF2 merger, an image-to-PDF converter that
# wants its file as an argument, an xlrd script reading an .xlsx, an xlwt + openpyxl writer).
#
# Fourth batch (2026-12-26): ten more, picked for how common they are: three copied programs (a JSON-to-Excel converter
# that wants its file dropped on it and then asks a menu question, a PDF-to-text script that asks for its file names, a
# file sorter that moves every file of its folder), five in the style chat assistants write (HEIC photos to JPG and PDF
# tables to Excel by drag and drop, Word letters from an Excel list, an expense tracker that saves next to its script, code
# pasted from a chat with its ``` lines) and two instrument scripts run against PyVISA-sim (a DAQ970A scan with
# requirements.txt, a 34980A relay test without). -DropFile adds the second half of a drag-and-drop program: the finished
# EXE is started once more with the full path of a data file, the way Explorer starts it when a file is dropped on it.
#
# Fifth batch (2026-12-27): thirteen more around classic beginner mistakes, seven of them copied (CSV to JSON, JSON to YAML,
# an Excel merger, an image compressor that opens a file dialog, a watermark window, a pandas script with its author's own
# path, a notebook with no .py file) and six written in style (a sales report, name tags from a CSV that Excel saved, a
# practice folder that holds a random.py, a Colab cell with its !pip line, a pasted Windows path, a Streamlit app). Four of
# them have a requirements.txt as people really write it: standard library names, a conda package list, UTF-16 from a
# Windows PowerShell redirect. -RunArgs starts run_setup.bat with the script and its arguments.
#
# Sixth batch (2026-12-27): fourteen small programs written for this repository that each follow the steps of a widely used
# getting-started tutorial (SOURCES.md links each one): launch arguments, a chart window, a PyQt window in a package next to a
# script of the same name, a bot with its token in .env, pygame, Pygame Zero, Flask, FastAPI, Django, an API key in an environment
# variable, a tool with a second install command, a pytest file, a venv in the program's folder, a src folder. -MakeVenv makes
# that venv with the machine's own Python, as the tutorial does. No row needs an account, a key or a server elsewhere.
#
# Lane: contract-uv (the lane with the most wall-clock headroom; the default path is the same on every uv lane). Gating
# from its first run (AGENTS.md "New tests gate immediately"). Sixty-two programs.
# Emits: self.realworld.pyjokes_repo, self.realworld.xml_to_json, self.realworld.ascii_art_opencv,
#        self.realworld.cli_todo_click, self.realworld.guessing_game_input, self.realworld.random_digit_spaces,
#        self.realworld.progress_bar_unicode, self.realworld.notepad_ansi, self.realworld.web_scraper_bs4,
#        self.realworld.site_checker_pkg, self.realworld.gradebook_pandas, self.realworld.png_to_ico_pillow,
#        self.realworld.turtle_star, self.realworld.qrcode_shadow, self.realworld.qrcode_shadow_from,
#        self.realworld.internet_check_compat,
#        self.realworld.local_module_names, self.realworld.excel_reviews_openpyxl,
#        self.realworld.pandas_excel_tutorial, self.realworld.csv_to_excel_snippet, self.realworld.merge_csv_pandas,
#        self.realworld.merge_pdfs_pypdf2, self.realworld.image_to_pdf_argv, self.realworld.excel_read_xlrd,
#        self.realworld.excel_write_xlwt, self.realworld.json_to_csv_drop, self.realworld.pdf_to_text_prompt,
#        self.realworld.sort_files_alphabetically, self.realworld.heic_to_jpg_drop,
#        self.realworld.pdf_tables_to_excel_drop, self.realworld.mail_merge_letters,
#        self.realworld.expense_tracker_json, self.realworld.chat_paste_fences, self.realworld.daq970a_scan_sim,
#        self.realworld.relay_34980a_sim,
#        self.realworld.csv_to_json_prompt, self.realworld.json_to_yaml_args, self.realworld.merge_excel_prompt,
#        self.realworld.image_compressor_dialog, self.realworld.watermark_utf16_reqs,
#        self.realworld.csv_author_path, self.realworld.notebook_only, self.realworld.sales_report_stdlib_reqs,
#        self.realworld.csv_from_excel_ansi, self.realworld.practice_folder_random, self.realworld.colab_pip_line,
#        self.realworld.windows_path_escape, self.realworld.streamlit_dashboard,
#        self.realworld.argparse_square, self.realworld.plot_rainfall_window, self.realworld.contacts_pyqt,
#        self.realworld.discord_bot_dotenv, self.realworld.pygame_ball, self.realworld.pgzero_catch,
#        self.realworld.flask_guestbook, self.realworld.fastapi_first_api, self.realworld.django_first_site,
#        self.realworld.openai_first_request, self.realworld.playwright_first_page, self.realworld.pytest_first_test,
#        self.realworld.venv_tutorial_env, self.realworld.src_layout_greeter
param()
$ErrorActionPreference = 'Continue'
$here = $PSScriptRoot
$repo = Split-Path -Path $here -Parent
$nd   = Join-Path $here '~test-results.ndjson'
$ciNd = Join-Path $repo 'ci_test_results.ndjson'
if (-not (Test-Path $nd))   { New-Item -ItemType File -Path $nd   -Force | Out-Null }
if (-not (Test-Path $ciNd)) { New-Item -ItemType File -Path $ciNd -Force | Out-Null }

function Write-NdjsonRow {
    param([hashtable]$Row)
    $lane = [Environment]::GetEnvironmentVariable('HP_CI_LANE')
    if ($lane -and -not $Row.ContainsKey('lane')) { $Row['lane'] = $lane }
    $json = $Row | ConvertTo-Json -Compress -Depth 8
    Add-Content -LiteralPath $nd   -Value $json -Encoding Ascii
    Add-Content -LiteralPath $ciNd -Value $json -Encoding Ascii
}

$fixtureRoot = Join-Path (Join-Path $here 'fixtures') 'realworld'
$batchPath = Join-Path $repo 'run_setup.bat'
$onWindows = ([System.Environment]::OSVersion.Platform -eq [System.PlatformID]::Win32NT)

# Every skip hook and test override a leaked environment could carry is cleared, in this process and again in the
# launched shell (clearing through SetEnvironmentVariable(name, $null) alone is not trusted, see
# docs/agent-lessons-learned.md). HP_CI_LANE stays: it is what makes the optional prompts resolve without a keyboard.
$clearVars = @(
    'HP_SKIP_ENTRY_SMOKE', 'HP_SKIP_EXE_SMOKERUN', 'HP_SKIP_PEP723_WRITEBACK', 'HP_SKIP_AUTOPEP_DISCOVERY',
    'HP_SKIP_PIPREQS', 'HP_FORCE_CONDA_ONLY', 'PVW_PROVIDER', 'HP_DISABLE_HEURISTICS', 'HP_CI_SKIP_ENV'
)
# and every HP_TEST_* override the caller's shell holds (CodeRabbit on PR 566; the CI step sets none)
$clearVars += @([Environment]::GetEnvironmentVariables().Keys | ForEach-Object { [string]$_ } | Where-Object { $_ -like 'HP_TEST_*' })

function Read-Text {
    param([string]$Path)
    if (Test-Path -LiteralPath $Path) { return (Get-Content -LiteralPath $Path -Raw -Encoding ASCII) }
    return ''
}

function Get-Tail {
    param([string]$Text, [int]$Lines)
    $t = (($Text.Trim() -split "`r?`n") | Select-Object -Last $Lines) -join ' | '
    if ($t.Length -gt 400) { $t = $t.Substring($t.Length - 400) }
    return ($t -replace '[^\x20-\x7E]', '?')
}

# Starts the finished EXE the way Explorer does when a file is dropped on it: the file's full path is the only argument.
# The file sits in a folder of its own ("my files", a name with a space), which is also the working folder of the start;
# the answers are what the person types into the window that opens. Fills the drop* details; the run's own clean-up stops
# whatever is still running from the scratch folder afterwards.
function Invoke-DropStart {
    param([string]$Work, [string]$Source, [string]$Answers, [string]$ExpectFile, [System.Collections.Specialized.OrderedDictionary]$Details)
    $exe = @(Get-ChildItem -LiteralPath (Join-Path $Work 'dist') -Filter '*.exe' -File -ErrorAction SilentlyContinue) | Select-Object -First 1
    if (-not $exe) { return }
    $dropDir = Join-Path $Work 'my files'
    New-Item -ItemType Directory -Force -Path $dropDir | Out-Null
    Copy-Item -LiteralPath $Source -Destination $dropDir -Force
    $dropped = Join-Path $dropDir (Split-Path -Path $Source -Leaf)
    $in = Join-Path $Work '~drop_in.txt'; $out = Join-Path $Work '~drop_out.txt'; $err = Join-Path $Work '~drop_err.txt'
    [System.IO.File]::WriteAllText($in, $Answers, [System.Text.Encoding]::ASCII)
    $dp = Start-Process -FilePath $exe.FullName -ArgumentList ('"' + $dropped + '"') -WorkingDirectory $dropDir -NoNewWindow -PassThru -RedirectStandardInput $in -RedirectStandardOutput $out -RedirectStandardError $err
    $null = $dp.Handle   # keeps ExitCode readable after WaitForExit(ms)
    $Details.dropStarted = $true
    if ($dp.WaitForExit(120000)) { $Details.dropExitCode = $dp.ExitCode } else {
        $Details.dropTimedOut = $true
        & taskkill.exe /F /T /PID $dp.Id 2>&1 | Out-Null
        $null = $dp.WaitForExit(30000)
    }
    $Details.dropOutTail = Get-Tail (Read-Text $out) 4
    $Details.dropErrTail = Get-Tail (Read-Text $err) 4
    $Details.dropFileOk = Test-Path -LiteralPath (Join-Path $dropDir $ExpectFile) -PathType Leaf
    $Details.dropOk = (-not $Details.dropTimedOut) -and ($Details.dropExitCode -eq 0) -and $Details.dropFileOk
}

# Opens the page of a web server while the check run of its EXE is going on, the way the person does with a browser, and then
# ends the server, as the console line "If it seems stuck: ... End Task" says, so the bootstrapper can go on: a server that
# prints never reaches the 30 second cap. Fills the page* details; pageFromExe says that the answer came from the EXE.
function Invoke-PageVisit {
    param([string]$Work, [System.Diagnostics.Process]$Run, [string]$Url, [string]$PageExpect, [int]$Seconds, [System.Collections.Specialized.OrderedDictionary]$Details)
    $port = ([uri]$Url).Port
    $dist = (Join-Path $Work 'dist') + '\*'
    $sw = [System.Diagnostics.Stopwatch]::StartNew()
    while ((-not $Run.HasExited) -and ($Details.pageStatus -eq 0) -and ($sw.Elapsed.TotalSeconds -lt $Seconds)) {
        Start-Sleep -Milliseconds 500
        try {
            $resp = Invoke-WebRequest -Uri $Url -UseBasicParsing -TimeoutSec 5 -SkipHttpErrorCheck
            $Details.pageOk = ($resp.StatusCode -eq 200) -and ([string]$resp.Content -match $PageExpect)
            $Details.pageStatus = [int]$resp.StatusCode
        } catch {}
    }
    if ($Details.pageStatus -eq 0) { return }
    try {
        $ids = @(Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction Stop | ForEach-Object { $_.OwningProcess })
        $servers = @(Get-CimInstance Win32_Process -ErrorAction Stop | Where-Object { ($_.ProcessId -in $ids) -and ($_.ExecutablePath -like $dist) })
        $Details.pageFromExe = ($servers.Count -gt 0)
    } catch {}
    # the reloader of Flask starts the server as a second copy of the EXE, so stop every copy
    for ($i = 0; $i -lt 5; $i++) {
        $left = @(Get-CimInstance Win32_Process -ErrorAction SilentlyContinue | Where-Object { $_.ExecutablePath -and ($_.ExecutablePath -like $dist) })
        if ($left.Count -eq 0) { break }
        foreach ($lp in $left) { Stop-Process -Id $lp.ProcessId -Force -ErrorAction SilentlyContinue }
        Start-Sleep -Seconds 1
    }
}

# Runs one program folder through the bootstrapper. Returns @{ pass; details }; never throws.
#   Entry       expected chosen entry (bare file name or a path ending in it); '' = not asserted
#   Expect      regex that must match ~run.out.txt; '' = not asserted
#   ExpectFile  file the program writes (looked for next to the program and in dist); '' = not asserted
#   Remove      files deleted from the scratch copy before the run (an output the download already ships)
#   Rename      @{ stored = runs-as }: a file kept under another name in the repository (see SOURCES.md)
#   Answers     text written to ~answers.txt and fed to standard input; '' = closed standard input
#   KnownIssue  @{ fix = the change that will fix it; state = recorded status state; fails = the checks that failed,
#               in the order of $checks; match = regex of the recorded failure }; empty = the row asserts full success
#               (see "Known issues" above)
#   TimeoutSec  how long the whole run may take before it is stopped (timedOut); 900 = the 15 minutes above
#   ExpectConsole  regex that must match the bootstrapper's console log; '' = not asserted
#   DropFile    data file dropped on the finished EXE after the bootstrap: a copy of it in the folder "my files" is the
#               EXE's only argument, as a full path; '' = no such start
#   DropAnswers text the person types into that start; DropExpectFile = the file it must write next to the dropped one
#   NeedsFile   started with no file the program prints how to use it and stops with an error code, so the check run
#               cannot exit 0 and the drop start alone shows that the EXE works
#   SayYes      the person answers Y to the two questions a failed check run can lead to: try to repair the EXE, and
#               install the packages the program asked for (HP_TEST_REPAIR_ANSWER, HP_TEST_RTM_ANSWER). Without it an
#               automated run takes the No that also stands when nobody answers for 30 seconds. The repair checks its
#               rebuilt EXE itself, so its "EXE verified after hidden-import recovery" line counts as the EXE's success
#   QuietGui    the program opens a window and prints nothing: its verification run ends at the 30 second cap, so the
#               row asks for the TIMED OUT line and an empty stderr in place of the EXE's exit 0 line
#   RunArgs     what follows run_setup.bat on the command line: the script and its arguments, the way the usage note says
#               (run_setup.bat your_script.py [arguments for your program]); '' = started with nothing, like a double-click
#   ReqsOnly    regex; every package that requirements.txt lists after the run must match it ("only what the program
#               imports"); '' = not asserted
#   MakeVenv    name of a virtual environment made in the program's folder before the run, with the python on PATH
#               (python -m venv <name>); '' = none
#   PageUrl     the program is a web server: this address is opened while its EXE is checked, the page must match
#               PageExpect, and the server is then ended
function Invoke-RealworldRun {
    param(
        [string]$Name, [string]$Entry = '', [string]$Expect = '', [string]$ExpectFile = '',
        [string[]]$Remove = @(), [hashtable]$Rename = @{}, [string]$Answers = '', [hashtable]$KnownIssue = @{},
        [switch]$QuietGui, [int]$TimeoutSec = 900,
        [string]$ExpectConsole = '', [string]$DropFile = '', [string]$DropAnswers = '', [string]$DropExpectFile = '',
        [switch]$NeedsFile, [switch]$SayYes, [string]$RunArgs = '',
        [string]$ReqsOnly = '', [string]$MakeVenv = '', [string]$PageUrl = '', [string]$PageExpect = ''
    )
    $d = [ordered]@{
        fixtureFound = $false; timedOut = $false; exitCode = -1; statusState = ''; durationSec = 0
        exeFiles = @(); entrySmokeExit0 = $false; chosenEntry = ''; entryOk = $true; pythonFileCountLine = ''
        outputOk = $true; fileOk = $true; fileWhere = ''; runOutExists = $false; runOutTail = ''; runErrTail = ''
        bootTail = ''; uvUsed = $false; answersFed = ($Answers -ne ''); errorLines = @(); error = $null
        batKept = $false; consoleOk = $true; reqsOk = $true
    }
    if ($DropFile -ne '') {
        $d.dropFile = $DropFile; $d.dropStarted = $false; $d.dropTimedOut = $false; $d.dropExitCode = -1
        $d.dropFileOk = $false; $d.dropOutTail = ''; $d.dropErrTail = ''; $d.dropOk = $false
    }
    if ($PageUrl -ne '') {
        $d.pageUrl = $PageUrl; $d.pageStatus = 0; $d.pageOk = $false; $d.pageFromExe = $false
    }
    if ($Name -notin @('argparse_square','plot_rainfall_window','contacts_pyqt','discord_bot_dotenv','pygame_ball','pgzero_catch','flask_guestbook','fastapi_first_api','django_first_site','openai_first_request','playwright_first_page','pytest_first_test','venv_tutorial_env','src_layout_greeter','probe_pgzero_go','probe_django_noreload')) { return @{ pass = $true; details = @{ scratch = 'left out' } } }
    if ($QuietGui) { $d.quietGui = $true; $d.quietStopSeen = $false; $d.quietStopOk = $false }
    $isKnown = ($KnownIssue.Count -gt 0)
    if ($isKnown) {
        $d.knownIssue = [string]$KnownIssue['fix']; $d.knownIssueState = [string]$KnownIssue['state']
        $d.knownIssueMatch = [string]$KnownIssue['match']; $d.knownIssueStateOk = $false; $d.knownIssueSeen = $false
        $d.knownIssueFixed = $false; $d.knownIssueFails = [string]$KnownIssue['fails']; $d.knownIssueFailsOk = $false
    }
    $combined = ''; $runErr = ''
    $src = Join-Path $fixtureRoot $Name
    $work = Join-Path $here ('~selftest_realworld_' + $Name)
    try {
        if (-not (Test-Path -LiteralPath $src -PathType Container)) {
            $d.error = 'fixture folder missing: tests/fixtures/realworld/' + $Name
            return @{ pass = $false; details = $d }
        }
        $d.fixtureFound = $true
        # A scratch folder left from an earlier run must go: its logs could otherwise satisfy a known-issue row.
        if (Test-Path -LiteralPath $work) { Remove-Item -LiteralPath $work -Recurse -Force -ErrorAction Stop }
        if (Test-Path -LiteralPath $work) { throw ('scratch folder could not be deleted: ' + $work) }
        New-Item -ItemType Directory -Force -Path $work | Out-Null
        Copy-Item -Path (Join-Path $src '*') -Destination $work -Recurse -Force
        foreach ($k in $Rename.Keys) {
            Move-Item -LiteralPath (Join-Path $work $k) -Destination (Join-Path $work $Rename[$k]) -Force
        }
        foreach ($r in $Remove) {
            $rp = Join-Path $work $r
            if (Test-Path -LiteralPath $rp) { Remove-Item -LiteralPath $rp -Force }
        }
        Copy-Item -LiteralPath $batchPath -Destination $work -Force
        if ($MakeVenv -ne '') {
            & python -m venv (Join-Path $work $MakeVenv) 2>&1 | Out-Null
            if (-not (Test-Path -LiteralPath (Join-Path (Join-Path $work $MakeVenv) 'pyvenv.cfg'))) { throw ('python -m venv made no ' + $MakeVenv) }
        }

        $stdin = 'nul'
        if ($Answers -ne '') {
            [System.IO.File]::WriteAllText((Join-Path $work '~answers.txt'), $Answers, [System.Text.Encoding]::ASCII)
            $stdin = '~answers.txt'
        }
        $lines = @('@echo off')
        foreach ($k in $clearVars) { $lines += ('set "' + $k + '="') }
        if ($SayYes) { $lines += @('set "HP_TEST_REPAIR_ANSWER=Y"', 'set "HP_TEST_RTM_ANSWER=Y"') }
        $lines += (('call run_setup.bat ' + $RunArgs).TrimEnd() + ' > ~realworld_boot.log 2>&1 < ' + $stdin)
        $lines += 'exit /b %ERRORLEVEL%'
        Set-Content -LiteralPath (Join-Path $work '~realworld_launch.cmd') -Value $lines -Encoding ASCII

        $saved = @{}
        foreach ($k in $clearVars) {
            $saved[$k] = [Environment]::GetEnvironmentVariable($k)
            if (Test-Path -LiteralPath ('Env:' + $k)) { Remove-Item -LiteralPath ('Env:' + $k) }
        }
        $hadLane = [Environment]::GetEnvironmentVariable('HP_CI_LANE')
        if (-not $hadLane) { [Environment]::SetEnvironmentVariable('HP_CI_LANE', 'test') }
        $sw = [System.Diagnostics.Stopwatch]::StartNew()
        try {
            $p = Start-Process -FilePath 'cmd.exe' -ArgumentList @('/c', 'call ~realworld_launch.cmd') -WorkingDirectory $work -NoNewWindow -PassThru
            $null = $p.Handle   # keeps ExitCode readable after WaitForExit(ms)
            if ($PageUrl -ne '') { Invoke-PageVisit -Work $work -Run $p -Url $PageUrl -PageExpect $PageExpect -Seconds ($TimeoutSec - 60) -Details $d }
            if (-not $p.WaitForExit($TimeoutSec * 1000)) {
                $d.timedOut = $true
                & taskkill.exe /F /T /PID $p.Id 2>&1 | Out-Null
                $null = $p.WaitForExit(30000)
            } else {
                $d.exitCode = $p.ExitCode
                if ($DropFile -ne '') { Invoke-DropStart -Work $work -Source (Join-Path $src $DropFile) -Answers $DropAnswers -ExpectFile $DropExpectFile -Details $d }
            }
        } finally {
            $sw.Stop()
            $d.durationSec = [int]$sw.Elapsed.TotalSeconds
            # The one-file EXE's child outlives a stopped bootloader, so taskkill /T on the launch shell cannot reach
            # it (CodeRabbit on PR 576): stop anything still running from the scratch folder.
            $d.leftoverStopped = 0; $d.leftoverRunning = 0
            try {
                $left = @(Get-CimInstance Win32_Process -ErrorAction Stop | Where-Object { $_.ExecutablePath -and ($_.ExecutablePath -like ($work + '\*')) })
                foreach ($lp in $left) { Stop-Process -Id $lp.ProcessId -Force -ErrorAction SilentlyContinue; $d.leftoverStopped++ }
                if ($left.Count -gt 0) {
                    Start-Sleep -Seconds 2
                    # what is still running after the stop (0 = the stop worked), not only what was asked to stop
                    $d.leftoverRunning = @(Get-CimInstance Win32_Process -ErrorAction Stop | Where-Object { $_.ExecutablePath -and ($_.ExecutablePath -like ($work + '\*')) }).Count
                }
            } catch {}
            foreach ($k in $clearVars) {
                if ($null -ne $saved[$k]) { [Environment]::SetEnvironmentVariable($k, $saved[$k]) }
            }
            if (-not $hadLane) { [Environment]::SetEnvironmentVariable('HP_CI_LANE', $null) }
        }

        $boot = Read-Text (Join-Path $work '~realworld_boot.log')
        $d.batKept = Test-Path -LiteralPath (Join-Path $work 'run_setup.bat')
        $reqs = Join-Path $work 'requirements.txt'
        if (Test-Path -LiteralPath $reqs) { $d.reqsOk = ([System.IO.File]::ReadAllText($reqs) -notmatch '[^\t\r\n\x20-\x7E]') }
        if ($ReqsOnly -ne '') {
            $listed = @((Read-Text $reqs) -split "`r?`n" | ForEach-Object { ($_ -split '[<>=~!;\[ #]')[0].Trim() } | Where-Object { $_ -ne '' })
            $d.reqsExtra = @($listed | Where-Object { $_ -notmatch $ReqsOnly }) -join ' '
            $d.reqsOk = $d.reqsOk -and ($listed.Count -gt 0) -and ($d.reqsExtra -eq '')
        }
        if ($ExpectConsole -ne '') { $d.consoleOk = [bool]($boot -match $ExpectConsole) }
        if ($DropFile -ne '' -and $d.dropStarted) {
            # the drop start's whole output joins the console log, which the workflow uploads and prints; added after $boot
            # was read, so it can never satisfy a check of what the bootstrapper itself said
            Add-Content -LiteralPath (Join-Path $work '~realworld_boot.log') -Encoding Ascii -Value @(
                '', ('=== EXE started with a dropped file, exit code ' + $d.dropExitCode + ' ==='),
                (Read-Text (Join-Path $work '~drop_out.txt')), '--- its error output ---', (Read-Text (Join-Path $work '~drop_err.txt')))
            # their text is in the log now; what was typed is the -DropAnswers of the call
            foreach ($f in @('~drop_in.txt', '~drop_out.txt', '~drop_err.txt')) { Remove-Item -LiteralPath (Join-Path $work $f) -Force -ErrorAction SilentlyContinue }
        }
        $setup = Read-Text (Join-Path $work '~setup.log')
        $combined = $boot + "`n" + $setup
        # run_setup.bat deletes this marker once ~exe_smokerun.ps1 returns; left over, the silent stop fired and the
        # check never came back (the recorded failure of a timeout known issue)
        $d.smokerunKilledLeft = Test-Path -LiteralPath (Join-Path $work '~smokerun_killed.txt')
        $statusPath = Join-Path $work '~bootstrap.status.json'
        if (Test-Path -LiteralPath $statusPath) {
            try { $d.statusState = [string]((Get-Content -LiteralPath $statusPath -Raw -Encoding ASCII | ConvertFrom-Json).state) } catch { $d.statusState = 'unparseable' }
        } else { $d.statusState = 'missing' }   # the run ended before it could write its status, or the file was moved away
        $distDir = Join-Path $work 'dist'
        if (Test-Path -LiteralPath $distDir) { $d.exeFiles = @(Get-ChildItem -LiteralPath $distDir -Filter '*.exe' -File | ForEach-Object { $_.Name }) }
        # The EXE's own success line: "Entry smoke exit=0" is also logged after the interpreter fallback ran in its place.
        $d.entrySmokeExit0 = [bool]($combined -match 'EXE smokerun: exited 0 \(ok\)')
        if ($SayYes) {
            $d.saidYes = $true; $d.repairVerified = [bool]($combined -match 'EXE verified after hidden-import recovery')
            $d.installVerified = [bool]($combined -match 'Runtime install: verified\.')
        }
        $m = [regex]::Match($boot, '(?m)^Chosen entry: (.+?)\s*$')
        if ($m.Success) { $d.chosenEntry = ($m.Groups[1].Value -replace '[^\x20-\x7E]', '?') }
        if ($Entry -ne '') { $d.entryOk = [bool]($d.chosenEntry -match ('(?i)(^|[\\/])' + [regex]::Escape($Entry) + '$')) }
        $mc = [regex]::Match($setup, '(?m)\[INFO\] (Python file count: \d+)')
        if ($mc.Success) { $d.pythonFileCountLine = $mc.Groups[1].Value }
        $runOutPath = Join-Path $work '~run.out.txt'
        $d.runOutExists = Test-Path -LiteralPath $runOutPath
        $runOut = Read-Text $runOutPath
        if ($Expect -ne '') { $d.outputOk = [bool]($runOut -match $Expect) }
        $d.runOutTail = Get-Tail $runOut 4
        $runErr = Read-Text (Join-Path $work '~run.err.txt')
        $d.runErrTail = Get-Tail $runErr 4
        if ($QuietGui) {
            $d.quietStopSeen = [bool]($combined -match 'Run Status: TIMED OUT \(hit the ~30s verification cap')
            $d.quietStopOk = $d.quietStopSeen -and ($runErr.Trim() -eq '')
        }
        $d.bootTail = Get-Tail $boot 8
        if ($ExpectFile -ne '') {
            $d.fileOk = $false
            foreach ($cand in @((Join-Path $work $ExpectFile), (Join-Path $distDir $ExpectFile))) {
                if (Test-Path -LiteralPath $cand) { $d.fileOk = $true; $d.fileWhere = $cand.Substring($work.Length).TrimStart('\', '/'); break }
            }
        }
        $d.uvUsed = [bool]($setup -match '\[INFO\] uv: (acquired at|cached binary found)')
        $d.errorLines = @(($combined -split "`r?`n") | Where-Object { $_ -match '\[ERROR\]' } | Select-Object -First 6 | ForEach-Object { ($_ -replace '[^\x20-\x7E]', '?') })
    } catch {
        $d.error = $_.Exception.Message
    }
    $exeOk = if ($QuietGui) { $d.quietStopOk } else { $d.entrySmokeExit0 }
    if ($SayYes) { $exeOk = $d.entrySmokeExit0 -or $d.repairVerified }
    if ($PageUrl -ne '') { $exeOk = $d.pageFromExe }
    if ($DropFile -ne '') { $exeOk = $d.dropOk -and ($NeedsFile -or $d.entrySmokeExit0) }
    $fullPass = $d.fixtureFound -and (-not $d.timedOut) -and ($d.exitCode -eq 0) -and ($d.statusState -eq 'ok') -and ($d.exeFiles.Count -ge 1) -and $exeOk -and $d.entryOk -and $d.outputOk -and $d.fileOk -and $d.batKept -and $d.consoleOk -and $d.reqsOk -and ($PageUrl -eq '' -or $d.pageOk) -and (-not $d.error)
    $checks = [ordered]@{
        exitCode  = ($d.exitCode -eq 0)
        exeFiles  = ($d.exeFiles.Count -ge 1)
        exeOk     = $exeOk
        entryOk   = $d.entryOk
        outputOk  = $d.outputOk
        fileOk    = $d.fileOk
        batKept   = $d.batKept
        consoleOk = $d.consoleOk
        dropOk    = ($DropFile -eq '' -or $d.dropOk)
        reqsOk    = $d.reqsOk
        pageOk    = ($PageUrl -eq '' -or $d.pageOk)
    }
    $d.failedChecks = @($checks.Keys | Where-Object { -not $checks[$_] }) -join ' '
    $pass = $fullPass
    if ($isKnown) {
        $d.knownIssueFixed = $fullPass
        $d.knownIssueStateOk = if ($d.knownIssueState -eq 'timeout') { $d.timedOut -and $d.smokerunKilledLeft } else { ($d.statusState -eq $d.knownIssueState) }
        $d.knownIssueSeen = [bool](($combined + "`n" + $runErr) -match $d.knownIssueMatch)
        $timedOutOk = (-not $d.timedOut) -or ($d.knownIssueState -eq 'timeout')
        $pass = $d.fixtureFound -and $timedOutOk -and (-not $d.error) -and (-not $fullPass) -and $d.knownIssueStateOk -and $d.knownIssueSeen
        # what still worked in the recorded run has to go on working: exactly the recorded checks may fail
        $d.knownIssueFailsOk = ($d.failedChecks -eq $d.knownIssueFails)
        $pass = $pass -and $d.knownIssueFailsOk
    }
    return @{ pass = [bool]$pass; details = $d }
}

function Write-Skip {
    param([string]$Reason)
    $rows = @(
        [ordered]@{ id = 'self.realworld.pyjokes_repo'; req = 'REQ-001.1'; pass = $true; desc = 'Real-world program run (skipped)'; details = [ordered]@{ skip = $true; reason = $Reason } },
        [ordered]@{ id = 'self.realworld.xml_to_json'; req = 'REQ-001.1'; pass = $true; desc = 'Real-world program run (skipped)'; details = [ordered]@{ skip = $true; reason = $Reason } },
        [ordered]@{ id = 'self.realworld.ascii_art_opencv'; req = 'REQ-001.1'; pass = $true; desc = 'Real-world program run (skipped)'; details = [ordered]@{ skip = $true; reason = $Reason } },
        [ordered]@{ id = 'self.realworld.cli_todo_click'; req = 'REQ-001.1'; pass = $true; desc = 'Real-world program run (skipped)'; details = [ordered]@{ skip = $true; reason = $Reason } },
        [ordered]@{ id = 'self.realworld.guessing_game_input'; req = 'REQ-001.1'; pass = $true; desc = 'Real-world program run (skipped)'; details = [ordered]@{ skip = $true; reason = $Reason } },
        [ordered]@{ id = 'self.realworld.random_digit_spaces'; req = 'REQ-001.1'; pass = $true; desc = 'Real-world program run (skipped)'; details = [ordered]@{ skip = $true; reason = $Reason } },
        [ordered]@{ id = 'self.realworld.progress_bar_unicode'; req = 'REQ-001.1'; pass = $true; desc = 'Real-world program run (skipped)'; details = [ordered]@{ skip = $true; reason = $Reason } },
        [ordered]@{ id = 'self.realworld.notepad_ansi'; req = 'REQ-001.1'; pass = $true; desc = 'Real-world program run (skipped)'; details = [ordered]@{ skip = $true; reason = $Reason } },
        [ordered]@{ id = 'self.realworld.web_scraper_bs4'; req = 'REQ-001.1'; pass = $true; desc = 'Real-world program run (skipped)'; details = [ordered]@{ skip = $true; reason = $Reason } },
        [ordered]@{ id = 'self.realworld.site_checker_pkg'; req = 'REQ-001.1'; pass = $true; desc = 'Real-world program run (skipped)'; details = [ordered]@{ skip = $true; reason = $Reason } },
        [ordered]@{ id = 'self.realworld.gradebook_pandas'; req = 'REQ-001.1'; pass = $true; desc = 'Real-world program run (skipped)'; details = [ordered]@{ skip = $true; reason = $Reason } },
        [ordered]@{ id = 'self.realworld.png_to_ico_pillow'; req = 'REQ-001.1'; pass = $true; desc = 'Real-world program run (skipped)'; details = [ordered]@{ skip = $true; reason = $Reason } },
        [ordered]@{ id = 'self.realworld.turtle_star'; req = 'REQ-001.1'; pass = $true; desc = 'Real-world program run (skipped)'; details = [ordered]@{ skip = $true; reason = $Reason } },
        [ordered]@{ id = 'self.realworld.qrcode_shadow'; req = 'REQ-001.1'; pass = $true; desc = 'Real-world program run (skipped)'; details = [ordered]@{ skip = $true; reason = $Reason } },
        [ordered]@{ id = 'self.realworld.qrcode_shadow_from'; req = 'REQ-001.1'; pass = $true; desc = 'Real-world program run (skipped)'; details = [ordered]@{ skip = $true; reason = $Reason } },
        [ordered]@{ id = 'self.realworld.internet_check_compat'; req = 'REQ-001.1'; pass = $true; desc = 'Real-world program run (skipped)'; details = [ordered]@{ skip = $true; reason = $Reason } },
        [ordered]@{ id = 'self.realworld.local_module_names'; req = 'REQ-001.1'; pass = $true; desc = 'Real-world program run (skipped)'; details = [ordered]@{ skip = $true; reason = $Reason } },
        [ordered]@{ id = 'self.realworld.excel_reviews_openpyxl'; req = 'REQ-001.1'; pass = $true; desc = 'Real-world program run (skipped)'; details = [ordered]@{ skip = $true; reason = $Reason } },
        [ordered]@{ id = 'self.realworld.pandas_excel_tutorial'; req = 'REQ-001.1'; pass = $true; desc = 'Real-world program run (skipped)'; details = [ordered]@{ skip = $true; reason = $Reason } },
        [ordered]@{ id = 'self.realworld.csv_to_excel_snippet'; req = 'REQ-001.1'; pass = $true; desc = 'Real-world program run (skipped)'; details = [ordered]@{ skip = $true; reason = $Reason } },
        [ordered]@{ id = 'self.realworld.merge_csv_pandas'; req = 'REQ-001.1'; pass = $true; desc = 'Real-world program run (skipped)'; details = [ordered]@{ skip = $true; reason = $Reason } },
        [ordered]@{ id = 'self.realworld.merge_pdfs_pypdf2'; req = 'REQ-001.1'; pass = $true; desc = 'Real-world program run (skipped)'; details = [ordered]@{ skip = $true; reason = $Reason } },
        [ordered]@{ id = 'self.realworld.image_to_pdf_argv'; req = 'REQ-001.1'; pass = $true; desc = 'Real-world program run (skipped)'; details = [ordered]@{ skip = $true; reason = $Reason } },
        [ordered]@{ id = 'self.realworld.excel_read_xlrd'; req = 'REQ-001.1'; pass = $true; desc = 'Real-world program run (skipped)'; details = [ordered]@{ skip = $true; reason = $Reason } },
        [ordered]@{ id = 'self.realworld.excel_write_xlwt'; req = 'REQ-001.1'; pass = $true; desc = 'Real-world program run (skipped)'; details = [ordered]@{ skip = $true; reason = $Reason } },
        [ordered]@{ id = 'self.realworld.json_to_csv_drop'; req = 'REQ-001.1'; pass = $true; desc = 'Real-world program run (skipped)'; details = [ordered]@{ skip = $true; reason = $Reason } },
        [ordered]@{ id = 'self.realworld.pdf_to_text_prompt'; req = 'REQ-001.1'; pass = $true; desc = 'Real-world program run (skipped)'; details = [ordered]@{ skip = $true; reason = $Reason } },
        [ordered]@{ id = 'self.realworld.sort_files_alphabetically'; req = 'REQ-001.1'; pass = $true; desc = 'Real-world program run (skipped)'; details = [ordered]@{ skip = $true; reason = $Reason } },
        [ordered]@{ id = 'self.realworld.heic_to_jpg_drop'; req = 'REQ-001.1'; pass = $true; desc = 'Real-world program run (skipped)'; details = [ordered]@{ skip = $true; reason = $Reason } },
        [ordered]@{ id = 'self.realworld.pdf_tables_to_excel_drop'; req = 'REQ-001.1'; pass = $true; desc = 'Real-world program run (skipped)'; details = [ordered]@{ skip = $true; reason = $Reason } },
        [ordered]@{ id = 'self.realworld.mail_merge_letters'; req = 'REQ-001.1'; pass = $true; desc = 'Real-world program run (skipped)'; details = [ordered]@{ skip = $true; reason = $Reason } },
        [ordered]@{ id = 'self.realworld.expense_tracker_json'; req = 'REQ-001.1'; pass = $true; desc = 'Real-world program run (skipped)'; details = [ordered]@{ skip = $true; reason = $Reason } },
        [ordered]@{ id = 'self.realworld.chat_paste_fences'; req = 'REQ-001.1'; pass = $true; desc = 'Real-world program run (skipped)'; details = [ordered]@{ skip = $true; reason = $Reason } },
        [ordered]@{ id = 'self.realworld.daq970a_scan_sim'; req = 'REQ-001.1'; pass = $true; desc = 'Real-world program run (skipped)'; details = [ordered]@{ skip = $true; reason = $Reason } },
        [ordered]@{ id = 'self.realworld.relay_34980a_sim'; req = 'REQ-001.1'; pass = $true; desc = 'Real-world program run (skipped)'; details = [ordered]@{ skip = $true; reason = $Reason } },
        [ordered]@{ id = 'self.realworld.csv_to_json_prompt'; req = 'REQ-001.1'; pass = $true; desc = 'Real-world program run (skipped)'; details = [ordered]@{ skip = $true; reason = $Reason } },
        [ordered]@{ id = 'self.realworld.json_to_yaml_args'; req = 'REQ-001.1'; pass = $true; desc = 'Real-world program run (skipped)'; details = [ordered]@{ skip = $true; reason = $Reason } },
        [ordered]@{ id = 'self.realworld.merge_excel_prompt'; req = 'REQ-001.1'; pass = $true; desc = 'Real-world program run (skipped)'; details = [ordered]@{ skip = $true; reason = $Reason } },
        [ordered]@{ id = 'self.realworld.image_compressor_dialog'; req = 'REQ-001.1'; pass = $true; desc = 'Real-world program run (skipped)'; details = [ordered]@{ skip = $true; reason = $Reason } },
        [ordered]@{ id = 'self.realworld.watermark_utf16_reqs'; req = 'REQ-001.1'; pass = $true; desc = 'Real-world program run (skipped)'; details = [ordered]@{ skip = $true; reason = $Reason } },
        [ordered]@{ id = 'self.realworld.csv_author_path'; req = 'REQ-001.1'; pass = $true; desc = 'Real-world program run (skipped)'; details = [ordered]@{ skip = $true; reason = $Reason } },
        [ordered]@{ id = 'self.realworld.notebook_only'; req = 'REQ-001.1'; pass = $true; desc = 'Real-world program run (skipped)'; details = [ordered]@{ skip = $true; reason = $Reason } },
        [ordered]@{ id = 'self.realworld.sales_report_stdlib_reqs'; req = 'REQ-001.1'; pass = $true; desc = 'Real-world program run (skipped)'; details = [ordered]@{ skip = $true; reason = $Reason } },
        [ordered]@{ id = 'self.realworld.csv_from_excel_ansi'; req = 'REQ-001.1'; pass = $true; desc = 'Real-world program run (skipped)'; details = [ordered]@{ skip = $true; reason = $Reason } },
        [ordered]@{ id = 'self.realworld.practice_folder_random'; req = 'REQ-001.1'; pass = $true; desc = 'Real-world program run (skipped)'; details = [ordered]@{ skip = $true; reason = $Reason } },
        [ordered]@{ id = 'self.realworld.colab_pip_line'; req = 'REQ-001.1'; pass = $true; desc = 'Real-world program run (skipped)'; details = [ordered]@{ skip = $true; reason = $Reason } },
        [ordered]@{ id = 'self.realworld.windows_path_escape'; req = 'REQ-001.1'; pass = $true; desc = 'Real-world program run (skipped)'; details = [ordered]@{ skip = $true; reason = $Reason } },
        [ordered]@{ id = 'self.realworld.streamlit_dashboard'; req = 'REQ-001.1'; pass = $true; desc = 'Real-world program run (skipped)'; details = [ordered]@{ skip = $true; reason = $Reason } },
        [ordered]@{ id = 'self.realworld.argparse_square'; req = 'REQ-001.1'; pass = $true; desc = 'Real-world program run (skipped)'; details = [ordered]@{ skip = $true; reason = $Reason } },
        [ordered]@{ id = 'self.realworld.plot_rainfall_window'; req = 'REQ-001.1'; pass = $true; desc = 'Real-world program run (skipped)'; details = [ordered]@{ skip = $true; reason = $Reason } },
        [ordered]@{ id = 'self.realworld.contacts_pyqt'; req = 'REQ-001.1'; pass = $true; desc = 'Real-world program run (skipped)'; details = [ordered]@{ skip = $true; reason = $Reason } },
        [ordered]@{ id = 'self.realworld.discord_bot_dotenv'; req = 'REQ-001.1'; pass = $true; desc = 'Real-world program run (skipped)'; details = [ordered]@{ skip = $true; reason = $Reason } },
        [ordered]@{ id = 'self.realworld.pygame_ball'; req = 'REQ-001.1'; pass = $true; desc = 'Real-world program run (skipped)'; details = [ordered]@{ skip = $true; reason = $Reason } },
        [ordered]@{ id = 'self.realworld.pgzero_catch'; req = 'REQ-001.1'; pass = $true; desc = 'Real-world program run (skipped)'; details = [ordered]@{ skip = $true; reason = $Reason } },
        [ordered]@{ id = 'self.realworld.flask_guestbook'; req = 'REQ-001.1'; pass = $true; desc = 'Real-world program run (skipped)'; details = [ordered]@{ skip = $true; reason = $Reason } },
        [ordered]@{ id = 'self.realworld.fastapi_first_api'; req = 'REQ-001.1'; pass = $true; desc = 'Real-world program run (skipped)'; details = [ordered]@{ skip = $true; reason = $Reason } },
        [ordered]@{ id = 'self.realworld.django_first_site'; req = 'REQ-001.1'; pass = $true; desc = 'Real-world program run (skipped)'; details = [ordered]@{ skip = $true; reason = $Reason } },
        [ordered]@{ id = 'self.realworld.openai_first_request'; req = 'REQ-001.1'; pass = $true; desc = 'Real-world program run (skipped)'; details = [ordered]@{ skip = $true; reason = $Reason } },
        [ordered]@{ id = 'self.realworld.playwright_first_page'; req = 'REQ-001.1'; pass = $true; desc = 'Real-world program run (skipped)'; details = [ordered]@{ skip = $true; reason = $Reason } },
        [ordered]@{ id = 'self.realworld.pytest_first_test'; req = 'REQ-001.1'; pass = $true; desc = 'Real-world program run (skipped)'; details = [ordered]@{ skip = $true; reason = $Reason } },
        [ordered]@{ id = 'self.realworld.venv_tutorial_env'; req = 'REQ-001.1'; pass = $true; desc = 'Real-world program run (skipped)'; details = [ordered]@{ skip = $true; reason = $Reason } },
        [ordered]@{ id = 'self.realworld.src_layout_greeter'; req = 'REQ-001.1'; pass = $true; desc = 'Real-world program run (skipped)'; details = [ordered]@{ skip = $true; reason = $Reason } }
    )
    foreach ($r in $rows) { Write-NdjsonRow $r }
}

if (-not $onWindows) { Write-Skip 'non-windows-host'; exit 0 }
if (-not (Test-Path $batchPath)) {
    Write-NdjsonRow ([ordered]@{ id = 'self.realworld.pyjokes_repo'; req = 'REQ-001.1'; pass = $false; desc = 'Real-world program run: run_setup.bat not found'; details = [ordered]@{ error = 'run_setup.bat not found at ' + $batchPath } })
    exit 1
}

$allPass = $true

# ---------------------------------------------------------------- a whole GitHub repository as downloaded (pyproject,
# a package with relative imports, no top-level script, UTF-8 sources with accented letters, a tests folder using pytest)
$r = Invoke-RealworldRun -Name 'pyjokes_repo' -Expect '\S'
if (-not $r.pass) { $allPass = $false }
Write-NdjsonRow ([ordered]@{
    id = 'self.realworld.pyjokes_repo'; req = 'REQ-001.1'; pass = [bool]$r.pass
    desc = 'README REQ-001.1: the pyjokes repository, dropped as downloaded (pyproject, package with relative imports, no main script), builds an EXE whose verification run prints something'
    details = $r.details
})

# ---------------------------------------------------------------- requirements.txt with an old pin; reads a data file
# next to the script by a relative path and writes output.json instead of printing
$r = Invoke-RealworldRun -Name 'xml_to_json' -Entry 'converter.py' -ExpectFile 'output.json' -Remove @('output.json')
if (-not $r.pass) { $allPass = $false }
Write-NdjsonRow ([ordered]@{
    id = 'self.realworld.xml_to_json'; req = 'REQ-001.1'; pass = [bool]$r.pass
    desc = 'README REQ-001.1: a mini project with requirements.txt (xmltodict==0.12.0) reads input.xml next to it and its EXE writes output.json'
    details = $r.details
})

# ---------------------------------------------------------------- requirements.txt pinning versions that predate any
# current Python (opencv-python==4.3.0.36, numpy==1.19.1); reads an image next to the script
$r = Invoke-RealworldRun -Name 'ascii_art_opencv' -Entry 'make_art.py' -Expect 'Image Path not specified'
if (-not $r.pass) { $allPass = $false }
Write-NdjsonRow ([ordered]@{
    id = 'self.realworld.ascii_art_opencv'; req = 'REQ-001.1'; pass = [bool]$r.pass
    desc = 'README REQ-001.1: a mini project pinning opencv-python 4.3 and numpy 1.19 builds an EXE that turns the sample image into text'
    details = $r.details
})

# ---------------------------------------------------------------- a click command-line tool with a data file and a
# UTF-8 bullet in its source; started with no arguments it prints its help
$r = Invoke-RealworldRun -Name 'cli_todo_click' -Entry 'todo.py' -Expect 'Simple CLI Todo App'
if (-not $r.pass) { $allPass = $false }
Write-NdjsonRow ([ordered]@{
    id = 'self.realworld.cli_todo_click'; req = 'REQ-001.1'; pass = [bool]$r.pass
    desc = 'README REQ-001.1: a click CLI (click==7.1.2) builds an EXE that prints its help when started with no arguments'
    details = $r.details
})

# ---------------------------------------------------------------- a beginner game that asks questions with input();
# the answers come from a file, the way a person would type them
$r = Invoke-RealworldRun -Name 'guessing_game_input' -Entry 'Guessing_Game.py' -Expect 'Choose a level' -Answers "Tester`n1`n1`n2`n3`n4`n5`n6`nno`n"
if (-not $r.pass) { $allPass = $false }
Write-NdjsonRow ([ordered]@{
    id = 'self.realworld.guessing_game_input'; req = 'REQ-001.1'; pass = [bool]$r.pass
    desc = 'README REQ-001.1: a beginner guessing game that reads its answers with input() builds an EXE and plays one round from typed answers'
    details = $r.details
})

# ---------------------------------------------------------------- one file whose name has spaces in it
$r = Invoke-RealworldRun -Name 'random_digit_spaces' -Entry 'Generate a random number between 0 to 9.py' -Expect '(?m)^\s*[0-9]\s*$'
if (-not $r.pass) { $allPass = $false }
Write-NdjsonRow ([ordered]@{
    id = 'self.realworld.random_digit_spaces'; req = 'REQ-001.1'; pass = [bool]$r.pass
    desc = 'README REQ-001.1: a one-line beginner script whose file name has spaces builds an EXE that prints a digit'
    details = $r.details
})

# ---------------------------------------------------------------- forum-style code that prints block characters and
# a check mark (written in that style for this repository, see SOURCES.md)
$r = Invoke-RealworldRun -Name 'progress_bar_unicode' -Entry 'progress.py' -Expect 'all done'
if (-not $r.pass) { $allPass = $false }
Write-NdjsonRow ([ordered]@{
    id = 'self.realworld.progress_bar_unicode'; req = 'REQ-001.1'; pass = [bool]$r.pass
    desc = 'README REQ-001.1: a forum-style progress bar that prints block characters builds an EXE whose verification run reaches its last line'
    details = $r.details
})

# ---------------------------------------------------------------- classroom code saved by Notepad in the ANSI code page
# (cp1252, no coding line); kept in the repository as moyenne.py.cp1252 so tools that compile every .py skip it
$r = Invoke-RealworldRun -Name 'notepad_ansi' -Entry 'moyenne.py' -Expect 'Moyenne' -Rename @{ 'moyenne.py.cp1252' = 'moyenne.py' } -KnownIssue @{
    fix   = 'stopped on purpose (README REQ-021.7): the run says the file is not saved as UTF-8 instead of "has a syntax error"; a change that re-encodes the file would flip this row'
    state = 'error'
    fails = 'exeFiles exeOk outputOk'
    match = 'Your Python program file is not saved as UTF-8'
}
if (-not $r.pass) { $allPass = $false }
Write-NdjsonRow ([ordered]@{
    id = 'self.realworld.notepad_ansi'; req = 'REQ-001.1'; pass = [bool]$r.pass
    desc = 'README REQ-001.1: a beginner script saved in the Windows ANSI code page (cp1252, accented letters, no coding line) does not build yet, and the run says the file is not saved as UTF-8 (REQ-021.7), not that it has a syntax error'
    details = $r.details
})

# ================================================================ second batch (2026-12-20)

# ---------------------------------------------------------------- a tutorial web scraper: requests + bs4 (import name
# differs from the package), exact pins in requirements.txt, downloads the tutorial's practice page
$r = Invoke-RealworldRun -Name 'web_scraper_bs4' -Entry 'scraper.py' -Expect 'Apply here: https?://'
if (-not $r.pass) { $allPass = $false }
Write-NdjsonRow ([ordered]@{
    id = 'self.realworld.web_scraper_bs4'; req = 'REQ-001.1'; pass = [bool]$r.pass
    desc = 'README REQ-001.1: a tutorial scraper (requests, bs4 imported as bs4, exact pins) builds an EXE that prints the jobs it scraped'
    details = $r.details
})

# ---------------------------------------------------------------- no top-level script: a package run as python -m
# rpchecker, argparse options, aiohttp pinned to a version with no wheels for current Python
$r = Invoke-RealworldRun -Name 'site_checker_pkg' -Expect 'Online' -KnownIssue @{
    fix   = 'an old pin that installs but cannot run on current Python: aiohttp 3.7.4 imports cgi, which Python 3.13 removed; the package launcher builds and runs rpchecker up to that import'
    state = 'ok'
    fails = 'exeOk outputOk'
    match = 'No module named ''cgi'''
}
if (-not $r.pass) { $allPass = $false }
Write-NdjsonRow ([ordered]@{
    id = 'self.realworld.site_checker_pkg'; req = 'REQ-001.1'; pass = [bool]$r.pass
    desc = 'README REQ-001.1: a package with __main__.py and no top-level script (aiohttp 3.7 pinned) is built through a launcher and stops at the pinned aiohttp, which imports a module current Python removed'
    details = $r.details
})

# ---------------------------------------------------------------- six numbered scripts, data in a subfolder found
# through __file__, pandas + numpy + scipy + matplotlib, plt.show() after printing. With no keyboard the picker takes the
# first of the six scripts, 01-loading-the-data.py, which prints nothing, so no entry or output is asserted.
$r = Invoke-RealworldRun -Name 'gradebook_pandas' -KnownIssue @{
    fix   = 'documented limitation (README Known Limitations, "A data folder found through __file__"): in the one-file EXE __file__ points into the temporary _MEI folder, so data\roster.csv is not found; the DATA_FILE hint names the path, and the person runs the program with Python or changes it to look next to the EXE'
    state = 'ok'
    fails = 'exeOk'
    match = '\[HINT\]\[DATA_FILE\] Missing data file detected: .*_MEI.*roster\.csv'
}
if (-not $r.pass) { $allPass = $false }
Write-NdjsonRow ([ordered]@{
    id = 'self.realworld.gradebook_pandas'; req = 'REQ-001.1'; pass = [bool]$r.pass
    desc = 'README REQ-001.1: a pandas gradebook (numbered scripts, data subfolder) builds an EXE of the final script that reads its data and prints each section'
    details = $r.details
})

# ---------------------------------------------------------------- two scripts (one a tkinter window), Pillow==7.2.0
# pinned, import name PIL; convert.py writes output.ico
$r = Invoke-RealworldRun -Name 'png_to_ico_pillow' -ExpectFile 'output.ico' -Remove @('output.ico')
if (-not $r.pass) { $allPass = $false }
Write-NdjsonRow ([ordered]@{
    id = 'self.realworld.png_to_ico_pillow'; req = 'REQ-001.1'; pass = [bool]$r.pass
    desc = 'README REQ-001.1: a Pillow mini project (Pillow 7.2.0 pinned, two scripts) builds an EXE that writes output.ico'
    details = $r.details
})

# ---------------------------------------------------------------- a turtle drawing: a window and no console output
$r = Invoke-RealworldRun -Name 'turtle_star' -Entry 'Turtle_Star.py' -QuietGui -TimeoutSec 300
if (-not $r.pass) { $allPass = $false }
Write-NdjsonRow ([ordered]@{
    id = 'self.realworld.turtle_star'; req = 'REQ-001.1'; pass = [bool]$r.pass
    desc = 'README REQ-001.1: a beginner turtle drawing builds an EXE whose window stays open until the 30 second check stops it, with nothing on stderr'
    details = $r.details
})

# ---------------------------------------------------------------- a script named qrcode.py that imports qrcode
$r = Invoke-RealworldRun -Name 'qrcode_shadow' -Entry 'qrcode.py' -Answers "hello`n" -KnownIssue @{
    fix   = 'limitation with a message: a script named like a module it imports (qrcode.py imports qrcode) imports itself, and only the person can rename it; the [HINT][NAME_CLASH] line names the file and asks for the rename (before it, the EXE failed with a circular-import AttributeError and no hint said why)'
    state = 'ok'
    fails = 'exeOk'
    match = '\[HINT\]\[NAME_CLASH\] Your file qrcode\.py has the same name as the module qrcode that it imports, so Python loads your file instead of the module\. Rename qrcode\.py'
}
if (-not $r.pass) { $allPass = $false }
Write-NdjsonRow ([ordered]@{
    id = 'self.realworld.qrcode_shadow'; req = 'REQ-001.1'; pass = [bool]$r.pass
    desc = 'README REQ-001.1: a beginner script saved as qrcode.py (the name of the package it imports) builds an EXE that makes its QR code'
    details = $r.details
})

# ---------------------------------------------------------------- the same mistake written as from qrcode import
$r = Invoke-RealworldRun -Name 'qrcode_shadow_from' -Entry 'qrcode.py' -Answers "hello`n" -KnownIssue @{
    fix   = 'limitation with a message: qrcode.py does from qrcode import QRCode, so it imports itself and only the person can rename it; the EXE words this failure differently from import qrcode, and the [HINT][NAME_CLASH] line must name the file for it too'
    state = 'ok'
    fails = 'exeOk'
    match = '\[HINT\]\[NAME_CLASH\] Your file qrcode\.py has the same name as the module qrcode that it imports, so Python loads your file instead of the module\. Rename qrcode\.py'
}
if (-not $r.pass) { $allPass = $false }
Write-NdjsonRow ([ordered]@{
    id = 'self.realworld.qrcode_shadow_from'; req = 'REQ-001.1'; pass = [bool]$r.pass
    desc = 'README REQ-001.1: a beginner script saved as qrcode.py that does from qrcode import QRCode is told to rename the file'
    details = $r.details
})

# ---------------------------------------------------------------- standard library with a Python 2 fallback import
# of urllib2 inside except ImportError
$r = Invoke-RealworldRun -Name 'internet_check_compat' -Entry 'check_internet_con.py' -Expect 'Connection to "https://google\.com" is working'
if (-not $r.pass) { $allPass = $false }
Write-NdjsonRow ([ordered]@{
    id = 'self.realworld.internet_check_compat'; req = 'REQ-001.1'; pass = [bool]$r.pass
    desc = 'README REQ-001.1: a standard-library script with a Python 2 fallback import of urllib2 builds an EXE that reports the connection works'
    details = $r.details
})

# ---------------------------------------------------------------- local modules named config and utils (also PyPI
# package names), written in that style for this repository (see SOURCES.md)
$r = Invoke-RealworldRun -Name 'local_module_names' -Entry 'main.py' -Expect 'Total: \$6\.45'
if (-not $r.pass) { $allPass = $false }
Write-NdjsonRow ([ordered]@{
    id = 'self.realworld.local_module_names'; req = 'REQ-001.1'; pass = [bool]$r.pass
    desc = 'README REQ-001.1: beginner code split into its own config.py and utils.py builds an EXE that prints the total'
    details = $r.details
})

# ================================================================ third batch (2026-12-21): Excel, data processing and
# file-in, file-out conversions

# ---------------------------------------------------------------- openpyxl reads an .xlsx next to the script into a
# pandas DataFrame; a local module (mapping.py) holds the column numbers; exact pins in requirements.txt
$r = Invoke-RealworldRun -Name 'excel_reviews_openpyxl' -Entry 'excel_to_pandas.py' -Expect 'star_rating'
if (-not $r.pass) { $allPass = $false }
Write-NdjsonRow ([ordered]@{
    id = 'self.realworld.excel_reviews_openpyxl'; req = 'REQ-001.1'; pass = [bool]$r.pass
    desc = 'README REQ-001.1: an openpyxl + pandas tutorial script reads the workbook next to it and its EXE prints the star ratings'
    details = $r.details
})

# ---------------------------------------------------------------- to_excel/read_excel (engines never imported), a
# helper module countries.py whose name sorts before the program, no __main__ guard in either file
$r = Invoke-RealworldRun -Name 'pandas_excel_tutorial' -Entry 'excel_files.py' -Expect 'Indonesia'
if (-not $r.pass) { $allPass = $false }
Write-NdjsonRow ([ordered]@{
    id = 'self.realworld.pandas_excel_tutorial'; req = 'REQ-001.1,REQ-002.33'; pass = [bool]$r.pass
    desc = 'README REQ-001.1: a pandas tutorial that writes and reads Excel files through a helper module builds an EXE of excel_files.py that prints the countries it read back'
    details = $r.details
})

# ---------------------------------------------------------------- forum-style CSV to Excel: pandas is imported,
# openpyxl (the engine to_excel needs) is not; no requirements.txt
$r = Invoke-RealworldRun -Name 'csv_to_excel_snippet' -Entry 'csv_to_excel.py' -ExpectFile 'sales.xlsx' -Expect 'Saved sales\.xlsx with 5 rows'
if (-not $r.pass) { $allPass = $false }
Write-NdjsonRow ([ordered]@{
    id = 'self.realworld.csv_to_excel_snippet'; req = 'REQ-001.1'; pass = [bool]$r.pass
    desc = 'README REQ-001.1: a forum-style CSV-to-Excel snippet (pandas imported, openpyxl not) builds an EXE that writes sales.xlsx'
    details = $r.details
})

# ---------------------------------------------------------------- merges every CSV in the folder with glob + pandas;
# pandas==1.1.0 pinned (no wheels for any current Python)
$r = Invoke-RealworldRun -Name 'merge_csv_pandas' -Entry 'merge_csv_files.py' -ExpectFile 'combined_csv.csv'
if (-not $r.pass) { $allPass = $false }
Write-NdjsonRow ([ordered]@{
    id = 'self.realworld.merge_csv_pandas'; req = 'REQ-001.1'; pass = [bool]$r.pass
    desc = 'README REQ-001.1: a mini project pinning pandas 1.1.0 builds an EXE that merges the CSV files next to it into combined_csv.csv'
    details = $r.details
})

# ---------------------------------------------------------------- PyPDF2==1.26.0 and PdfFileMerger (removed in later
# PyPDF2); merges the two sample PDFs next to it
$r = Invoke-RealworldRun -Name 'merge_pdfs_pypdf2' -Entry 'merge_pdfs.py' -ExpectFile 'mergedPdf.pdf' -Remove @('mergedPdf.pdf', 'mergedPdf1.pdf')
if (-not $r.pass) { $allPass = $false }
Write-NdjsonRow ([ordered]@{
    id = 'self.realworld.merge_pdfs_pypdf2'; req = 'REQ-001.1,REQ-005.7.1,REQ-005.7.2'; pass = [bool]$r.pass
    desc = 'README REQ-001.1: a mini project pinning PyPDF2 1.26.0 builds an EXE that merges the two sample PDFs into mergedPdf.pdf'
    details = $r.details
})

# ---------------------------------------------------------------- wants the picture to convert as sys.argv[1]; started
# the way a double-click starts it, with no argument (img2pdf==0.4.0 pinned)
$r = Invoke-RealworldRun -Name 'image_to_pdf_argv' -Entry 'convert_image_to_pdf.py' -ExpectFile 'output.pdf' -KnownIssue @{
    fix   = 'message, not a fix: a program that wants its file as an argument cannot convert anything from a double-click; the argument hint after a failed check run (PR 574) should show run_setup.bat convert_image_to_pdf.py photo.jpg (today IndexError on sys.argv[1], state ok with the EXE unverified)'
    state = 'ok'
    fails = 'exeOk fileOk'
    match = 'IndexError: list index out of range'
}
if (-not $r.pass) { $allPass = $false }
Write-NdjsonRow ([ordered]@{
    id = 'self.realworld.image_to_pdf_argv'; req = 'REQ-001.1'; pass = [bool]$r.pass
    desc = 'README REQ-001.1: an image-to-PDF converter that takes its file as an argument, started with none, builds an EXE that writes output.pdf'
    details = $r.details
})

# ---------------------------------------------------------------- xlrd reading an .xlsx (xlrd 2.0 and later read only
# .xls); no requirements.txt
$r = Invoke-RealworldRun -Name 'excel_read_xlrd' -Entry 'read_excel_file.py' -Expect 'Region' -KnownIssue @{
    fix   = 'message or small fix: xlrd 2.0 and later read only .xls, so the newest xlrd refuses sample.xlsx; say so after the failed check run (use openpyxl or pandas for .xlsx, or pin xlrd<2) or install xlrd<2 when the program opens an .xlsx with xlrd (today state ok with the EXE unverified)'
    state = 'ok'
    fails = 'exeOk outputOk'
    match = 'XLRDError: Excel xlsx file; not supported'
}
if (-not $r.pass) { $allPass = $false }
Write-NdjsonRow ([ordered]@{
    id = 'self.realworld.excel_read_xlrd'; req = 'REQ-001.1'; pass = [bool]$r.pass
    desc = 'README REQ-001.1: a beginner xlrd script builds an EXE that reads sample.xlsx next to it and prints its column names'
    details = $r.details
})

# ---------------------------------------------------------------- xlwt + openpyxl write two workbooks whose names have
# spaces; no requirements.txt
$r = Invoke-RealworldRun -Name 'excel_write_xlwt' -Entry 'write_excel_file.py' -ExpectFile 'openpyxl example.xlsx'
if (-not $r.pass) { $allPass = $false }
Write-NdjsonRow ([ordered]@{
    id = 'self.realworld.excel_write_xlwt'; req = 'REQ-001.1'; pass = [bool]$r.pass
    desc = 'README REQ-001.1: a beginner script using xlwt and openpyxl builds an EXE that writes openpyxl example.xlsx'
    details = $r.details
})

# ---------------------------------------------------------------- a downloaded JSON-to-Excel converter: it wants its file as an argument, prints Usage: to standard output and stops when
# there is none, then asks a menu question; the person drops orders.json on the EXE and types 1
$r = Invoke-RealworldRun -Name 'json_to_csv_drop' -Entry 'convert.py' -NeedsFile -DropFile 'orders.json' -DropAnswers "1`n" -DropExpectFile 'orders.xlsx' -ExpectConsole 'NOTE: your program printed a usage message' -KnownIssue @{
    fix   = 'message: the argument hint after a failed check run (PR 574) reads only standard error, and this program prints its usage line to standard output, so the console never says that it needs a file; read ~run.out.txt too, and say that a file can be dropped on the finished EXE (the EXE itself works: dropOk is true)'
    state = 'ok'
    fails = 'consoleOk'
    match = '(?m)^Usage: convert <input_file\.json>'
}
if (-not $r.pass) { $allPass = $false }
Write-NdjsonRow ([ordered]@{
    id = 'self.realworld.json_to_csv_drop'; req = 'REQ-001.1'; pass = [bool]$r.pass
    desc = 'README REQ-001.1: a copied JSON converter that needs a file builds an EXE that writes orders.xlsx when orders.json is dropped on it, and the console says why the check run with no file stopped'
    details = $r.details
})

# ---------------------------------------------------------------- asks for its file names with input(); PyPDF2 is imported with no version named anywhere, and the program uses the names
# that PyPDF2 3.0 removed
$r = Invoke-RealworldRun -Name 'pdf_to_text_prompt' -Entry 'converter1.py' -ExpectFile 'temp\samplePdf1.txt' -Answers "samplePdf1.pdf`n`n" -KnownIssue @{
    fix   = 'message or small table: PyPDF2 3.0 removed PdfFileReader and no file names a version, so the newest is installed; say that the program was written for an older PyPDF2 and that PyPDF2<3 in requirements.txt runs it'
    state = 'ok'
    fails = 'exeOk fileOk'
    match = 'DeprecationError: PdfFileReader is deprecated and was removed in PyPDF2 3\.0\.0'
}
if (-not $r.pass) { $allPass = $false }
Write-NdjsonRow ([ordered]@{
    id = 'self.realworld.pdf_to_text_prompt'; req = 'REQ-001.1'; pass = [bool]$r.pass
    desc = 'README REQ-001.1: a copied PDF-to-text script that asks for its file names builds an EXE that writes temp\samplePdf1.txt'
    details = $r.details
})

# ---------------------------------------------------------------- a beginner file sorter: it moves every file of the folder it runs in, except main.py, into a folder per letter; the
# folder it runs in is the one that holds run_setup.bat
$r = Invoke-RealworldRun -Name 'sort_files_alphabetically' -Entry 'main.py' -ExpectFile 'a\apple.txt' -KnownIssue @{
    fix   = 'warning before the first run, not a full fix: the program moves every file of its folder, so it takes run_setup.bat away while cmd is still reading it and the run ends without a summary; ask before starting a program that moves or deletes the files of its own folder'
    state = 'missing'
    fails = 'exitCode exeOk batKept'
    match = 'The batch file cannot be found'
}
if (-not $r.pass) { $allPass = $false }
Write-NdjsonRow ([ordered]@{
    id = 'self.realworld.sort_files_alphabetically'; req = 'REQ-001.1'; pass = [bool]$r.pass
    desc = 'README REQ-001.1: a copied file sorter builds an EXE that moves apple.txt into the folder a, and run_setup.bat is still there afterwards'
    details = $r.details
})

# ---------------------------------------------------------------- iPhone photos to JPG by drag and drop (pillow-heif, a package with its own DLLs); with no file it says how to use it
# and waits for Enter
$r = Invoke-RealworldRun -Name 'heic_to_jpg_drop' -Entry 'heic_to_jpg.py' -Expect 'drag one or more HEIC photos' -Answers "`n" -DropFile 'IMG_0412.HEIC' -DropAnswers "`n" -DropExpectFile 'IMG_0412.jpg'
if (-not $r.pass) { $allPass = $false }
Write-NdjsonRow ([ordered]@{
    id = 'self.realworld.heic_to_jpg_drop'; req = 'REQ-001.1'; pass = [bool]$r.pass
    desc = 'README REQ-001.1: a chat-style HEIC converter builds an EXE that writes IMG_0412.jpg when a photo is dropped on it'
    details = $r.details
})

# ---------------------------------------------------------------- PDF tables to an Excel workbook (pdfplumber, pandas); takes a dropped file, or asks for a name
$r = Invoke-RealworldRun -Name 'pdf_tables_to_excel_drop' -Entry 'pdf_tables_to_excel.py' -ExpectFile 'price_list_tables.xlsx' -Answers "price_list.pdf`n`n" -DropFile 'price_list.pdf' -DropAnswers "`n" -DropExpectFile 'price_list_tables.xlsx'
if (-not $r.pass) { $allPass = $false }
Write-NdjsonRow ([ordered]@{
    id = 'self.realworld.pdf_tables_to_excel_drop'; req = 'REQ-001.1'; pass = [bool]$r.pass
    desc = 'README REQ-001.1: a chat-style PDF table extractor builds an EXE that writes price_list_tables.xlsx, from a typed name and from a dropped file'
    details = $r.details
})

# ---------------------------------------------------------------- Word letters from an Excel list (python-docx is imported as docx and needs its own template file inside the EXE)
$r = Invoke-RealworldRun -Name 'mail_merge_letters' -Entry 'mail_merge.py' -Expect 'Done! 3 letters created' -ExpectFile 'letters\letter_Ana_Lopez.docx' -KnownIssue @{
    fix   = 'fix: the import name docx is installed as the PyPI package docx, an old Python 2 package, instead of python-docx; apply the import-name table the repair already has (tools/runtime_module_scan.py, docx to python-docx, fitz to pymupdf) to the discovered list before the first install'
    state = 'ok'
    fails = 'exeOk outputOk fileOk'
    match = 'No module named ''exceptions'''
}
if (-not $r.pass) { $allPass = $false }
Write-NdjsonRow ([ordered]@{
    id = 'self.realworld.mail_merge_letters'; req = 'REQ-001.1'; pass = [bool]$r.pass
    desc = 'README REQ-001.1: a chat-style mail merge builds an EXE that writes one Word letter per row of customers.xlsx'
    details = $r.details
})

# ---------------------------------------------------------------- a menu program that saves its data next to its script (Path(__file__).parent), the way chat assistants write it
$r = Invoke-RealworldRun -Name 'expense_tracker_json' -Entry 'expense_tracker.py' -Expect 'Coffee' -ExpectFile 'expenses.json' -Answers "1`nCoffee`n3.50`n2`n3`n" -KnownIssue @{
    fix   = 'message: Path(__file__).parent is a temporary folder inside a one-file EXE, so the saved file is deleted when the program ends and the run still reads as a success; warn when a file is written there, with the sys.argv[0] line the data-file hint already gives'
    state = 'ok'
    fails = 'fileOk'
    match = 'Saved to .*\\_MEI[^\\]+\\expenses\.json'
}
if (-not $r.pass) { $allPass = $false }
Write-NdjsonRow ([ordered]@{
    id = 'self.realworld.expense_tracker_json'; req = 'REQ-001.1'; pass = [bool]$r.pass
    desc = 'README REQ-001.1: a chat-style expense tracker builds an EXE that keeps expenses.json for the next run'
    details = $r.details
})

# ---------------------------------------------------------------- code pasted from a chat together with its ```python and ``` lines; kept in the repository as bill_splitter.py.pasted so
# tools that compile every .py skip it
$r = Invoke-RealworldRun -Name 'chat_paste_fences' -Entry 'bill_splitter.py' -Expect 'Each person pays' -Rename @{ 'bill_splitter.py.pasted' = 'bill_splitter.py' } -KnownIssue @{
    fix   = 'stopped on purpose (README REQ-021), but the message could help more: say that the lines made of three backticks came from the chat window and that deleting them fixes the file'
    state = 'error'
    fails = 'exeFiles exeOk outputOk'
    match = 'entry failed the syntax check: bill_splitter\.py'
}
if (-not $r.pass) { $allPass = $false }
Write-NdjsonRow ([ordered]@{
    id = 'self.realworld.chat_paste_fences'; req = 'REQ-001.1'; pass = [bool]$r.pass
    desc = 'README REQ-001.1: a script pasted from a chat with its code-fence lines'
    details = $r.details
})

# ---------------------------------------------------------------- a Keysight DAQ970A scan logged to CSV, run against PyVISA-sim (requirements.txt names pyvisa and pyvisa-sim; pyvisa
# loads the simulator by name at run time, so the first EXE lacks it; the person says yes to the repair)
$r = Invoke-RealworldRun -Name 'daq970a_scan_sim' -Entry 'daq970a_scan.py' -ExpectFile 'scan_log.csv' -SayYes
if (-not $r.pass) { $allPass = $false }
Write-NdjsonRow ([ordered]@{
    id = 'self.realworld.daq970a_scan_sim'; req = 'REQ-001.1'; pass = [bool]$r.pass
    desc = 'README REQ-001.1: a DAQ970A logging script with a simulated instrument builds an EXE that writes scan_log.csv once the person says yes to the repair'
    details = $r.details
})

# ---------------------------------------------------------------- a Keysight 34980A relay test against PyVISA-sim, with no requirements.txt: only the text "@sim" and the docstring name
# the second package; the person says yes to installing it
$r = Invoke-RealworldRun -Name 'relay_34980a_sim' -Entry 'relay_test.py' -Expect 'All 4 relays passed' -SayYes
if (-not $r.pass) { $allPass = $false }
Write-NdjsonRow ([ordered]@{
    id = 'self.realworld.relay_34980a_sim'; req = 'REQ-001.1'; pass = [bool]$r.pass
    desc = 'README REQ-001.1: a 34980A relay script with a simulated instrument and no requirements.txt builds an EXE that cycles four relays once the person says yes to installing pyvisa-sim'
    details = $r.details
})

# ================================================================ fifth batch (2026-12-27): classic beginner mistakes and file-in, file-out scripts

# ---------------------------------------------------------------- asks for a file name with input(); requirements.txt lists csv and json, two standard library modules that no package index has
$r = Invoke-RealworldRun -Name 'csv_to_json_prompt' -Entry 'convert.py' -Expect 'File converted successfully' -ExpectFile 'contacts.json' -Answers "contacts`n"
if (-not $r.pass) { $allPass = $false }
Write-NdjsonRow ([ordered]@{
    id = 'self.realworld.csv_to_json_prompt'; req = 'REQ-001.1'; pass = [bool]$r.pass
    desc = 'README REQ-001.1: a copied CSV-to-JSON script whose requirements.txt lists standard library modules builds an EXE that writes contacts.json'
    details = $r.details
})

# ---------------------------------------------------------------- a converter that takes its two file names as arguments, started the way the usage note says; its requirements.txt is a whole Anaconda
# package list (conda list --export: name=version=build, 314 packages) of which the program needs one
$r = Invoke-RealworldRun -Name 'json_to_yaml_args' -Entry 'json2yaml.py' -RunArgs 'json2yaml.py example.json example.yaml' -ExpectFile 'example.yaml'
if (-not $r.pass) { $allPass = $false }
Write-NdjsonRow ([ordered]@{
    id = 'self.realworld.json_to_yaml_args'; req = 'REQ-001.1'; pass = [bool]$r.pass
    desc = 'README REQ-001.1: a copied JSON-to-YAML converter with a conda package list as requirements.txt builds an EXE that writes example.yaml from its launch arguments'
    details = $r.details
})

# ---------------------------------------------------------------- merges the workbooks of a folder it asks for (openpyxl); the script's file name has spaces; no requirements.txt
$r = Invoke-RealworldRun -Name 'merge_excel_prompt' -Entry 'Combine excel files into 1.py' -ExpectFile 'all_books.xlsx' -Answers "all_books.xlsx`nbranches`n"
if (-not $r.pass) { $allPass = $false }
Write-NdjsonRow ([ordered]@{
    id = 'self.realworld.merge_excel_prompt'; req = 'REQ-001.1'; pass = [bool]$r.pass
    desc = 'README REQ-001.1: a copied Excel merger that asks for its folder builds an EXE that writes all_books.xlsx'
    details = $r.details
})

# ---------------------------------------------------------------- opens a file dialog as its first act (from tkinter.filedialog import *) and waits for the person to choose; prints nothing until then
$r = Invoke-RealworldRun -Name 'image_compressor_dialog' -Entry 'Image_Compressor.py' -QuietGui -TimeoutSec 300
if (-not $r.pass) { $allPass = $false }
Write-NdjsonRow ([ordered]@{
    id = 'self.realworld.image_compressor_dialog'; req = 'REQ-001.1'; pass = [bool]$r.pass
    desc = 'README REQ-001.1: a copied image compressor whose first act is a file dialog builds an EXE that waits in that dialog, with nothing on stderr'
    details = $r.details
})

# ---------------------------------------------------------------- a customtkinter window in two files; its requirements.txt is UTF-16, what pip freeze > requirements.txt writes in Windows PowerShell,
# and pins versions from 2024
$r = Invoke-RealworldRun -Name 'watermark_utf16_reqs' -Entry 'app.py' -QuietGui -TimeoutSec 600 -KnownIssue @{
    fix   = 'fix, small: setup adds the packages its own scan found to requirements.txt as plain ASCII, also when the file is UTF-16, so uv can no longer read the file it could read before (the pins are lost and the person''s file is damaged); read and write the file in the encoding its first bytes name, or turn it into UTF-8 first'
    state = 'ok'
    fails = 'reqsOk'
    match = 'expected ''-c'', ''-e'', ''-r'' or the start of a requirement'
}
if (-not $r.pass) { $allPass = $false }
Write-NdjsonRow ([ordered]@{
    id = 'self.realworld.watermark_utf16_reqs'; req = 'REQ-001.1'; pass = [bool]$r.pass
    desc = 'README REQ-001.1: a copied customtkinter app with a UTF-16 requirements.txt builds an EXE whose window stays open, with nothing on stderr'
    details = $r.details
})

# ---------------------------------------------------------------- reads a CSV by the full path it had on the author's computer; the comment in the code says to replace it
$r = Invoke-RealworldRun -Name 'csv_author_path' -Entry 'reading_csv.py' -Expect 'RangeIndex' -KnownIssue @{
    fix   = 'message: the path is one of the author''s computer, so no setup can find the file, but the DATA_FILE hint says to put a copy next to the EXE, which cannot work for a full path; for a path that starts with a drive letter, say that it belongs to another computer and name the line to change'
    state = 'ok'
    fails = 'exeOk outputOk'
    match = '\[HINT\]\[DATA_FILE\] Missing data file detected: c:.*Drugs_Review_Datasets\.csv'
}
if (-not $r.pass) { $allPass = $false }
Write-NdjsonRow ([ordered]@{
    id = 'self.realworld.csv_author_path'; req = 'REQ-001.1'; pass = [bool]$r.pass
    desc = 'README REQ-001.1: a copied pandas script that names a file on its author''s drive builds an EXE that prints the table'
    details = $r.details
})

# ---------------------------------------------------------------- a Jupyter notebook and no .py file: the code somebody was handed is all in the .ipynb
$r = Invoke-RealworldRun -Name 'notebook_only' -Expect 'Bank Application' -Answers "3`n3`n" -KnownIssue @{
    fix   = 'message first: setup says only that there are no Python files; say that a .ipynb file is a notebook and how to save it as a .py file (File, Save and export as, Executable script), as the .py.txt hint does for its case; writing the code cells to a .py file after a yes would be the bigger fix'
    state = 'no_python_files'
    fails = 'exeFiles exeOk outputOk'
    match = 'No Python files detected; skipping environment bootstrap'
}
if (-not $r.pass) { $allPass = $false }
Write-NdjsonRow ([ordered]@{
    id = 'self.realworld.notebook_only'; req = 'REQ-001.1'; pass = [bool]$r.pass
    desc = 'README REQ-001.1: a folder that holds only a copied Jupyter notebook gets its code run'
    details = $r.details
})

# ---------------------------------------------------------------- a chat-style pandas report to a formatted workbook with a chart; requirements.txt mixes real packages with os, datetime, pathlib
# and tkinter
$r = Invoke-RealworldRun -Name 'sales_report_stdlib_reqs' -Entry 'sales_report.py' -Expect 'North' -ExpectFile 'sales_report.xlsx' -KnownIssue @{
    fix   = 'fix, small: os, datetime, pathlib and tkinter are part of Python and on no package index, so uv refuses the whole list and none of the real packages are installed; leave standard library names out of the list handed to uv and say so (today the last line asks for xlsxwriter in requirements.txt, where it already is)'
    state = 'ok'
    fails = 'exeOk outputOk fileOk'
    match = 'No module named ''xlsxwriter'''
}
if (-not $r.pass) { $allPass = $false }
Write-NdjsonRow ([ordered]@{
    id = 'self.realworld.sales_report_stdlib_reqs'; req = 'REQ-001.1'; pass = [bool]$r.pass
    desc = 'README REQ-001.1: a chat-style sales report whose requirements.txt also lists standard library modules builds an EXE that writes sales_report.xlsx'
    details = $r.details
})

# ---------------------------------------------------------------- reads a CSV the way Excel saves it (CSV, comma delimited: the Windows ANSI code page) with a plain open(); that worked on Windows up to
# Python 3.14, and Python 3.15 reads UTF-8 there
$r = Invoke-RealworldRun -Name 'csv_from_excel_ansi' -Entry 'make_name_tags.py' -Expect 'Wrote 4 name tags' -ExpectFile 'name_tags.txt' -KnownIssue @{
    fix   = 'message: Excel saves CSV in the Windows code page and Python 3.15 reads UTF-8 when no encoding is named, where Python 3.14 and older used the Windows code page; name the two ways out, encoding="cp1252" in the open() line or python-3.14 in runtime.txt'
    state = 'ok'
    fails = 'exeOk outputOk fileOk'
    match = 'UnicodeDecodeError: ''utf-8'' codec can''t decode byte 0xe9'
}
if (-not $r.pass) { $allPass = $false }
Write-NdjsonRow ([ordered]@{
    id = 'self.realworld.csv_from_excel_ansi'; req = 'REQ-001.1'; pass = [bool]$r.pass
    desc = 'README REQ-001.1: a beginner script that reads a CSV saved by Excel, with accented names, builds an EXE that writes name_tags.txt'
    details = $r.details
})

# ---------------------------------------------------------------- a homework folder: the dice game imports random, and last week's exercise next to it is called random.py
$r = Invoke-RealworldRun -Name 'practice_folder_random' -Entry 'dice_game.py' -Expect 'Final score' -Answers "3`n" -KnownIssue @{
    fix   = 'fix, small: python -m looks in the program''s folder first, so pipreqs, PyInstaller and Nuitka all import (and so run) the person''s random.py and stop; start those tools with PYTHONSAFEPATH=1, which builds a working EXE, and name the file to rename when the program is run with Python'
    state = 'error'
    fails = 'exeFiles exeOk outputOk'
    match = 'module ''random'' has no attribute ''randint'''
}
if (-not $r.pass) { $allPass = $false }
Write-NdjsonRow ([ordered]@{
    id = 'self.realworld.practice_folder_random'; req = 'REQ-001.1'; pass = [bool]$r.pass
    desc = 'README REQ-001.1: a practice folder that holds a script called random.py builds an EXE of dice_game.py that plays three rounds'
    details = $r.details
})

# ---------------------------------------------------------------- a Google Colab cell pasted into a file with its !pip install line; kept in the repository as student_scores.py.pasted so tools that
# compile every .py skip it
$r = Invoke-RealworldRun -Name 'colab_pip_line' -Entry 'student_scores.py' -Expect 'Saved scores_ranked' -ExpectFile 'scores_ranked.xlsx' -Rename @{ 'student_scores.py.pasted' = 'student_scores.py' } -KnownIssue @{
    fix   = 'stopped on purpose (README REQ-021), but the message could help more: a line that starts with ! or % works only in a notebook, and setup installs the packages itself, so the person can delete it'
    state = 'error'
    fails = 'exeFiles exeOk outputOk fileOk'
    match = 'entry failed the syntax check: student_scores\.py'
}
if (-not $r.pass) { $allPass = $false }
Write-NdjsonRow ([ordered]@{
    id = 'self.realworld.colab_pip_line'; req = 'REQ-001.1'; pass = [bool]$r.pass
    desc = 'README REQ-001.1: a script pasted from a Colab notebook with its !pip install line'
    details = $r.details
})

# ---------------------------------------------------------------- a Windows path pasted between plain quotes, so \U starts an escape; kept in the repository as clean_contacts.py.pasted for the same reason
$r = Invoke-RealworldRun -Name 'windows_path_escape' -Entry 'clean_contacts.py' -Expect 'Done, kept' -Rename @{ 'clean_contacts.py.pasted' = 'clean_contacts.py' } -KnownIssue @{
    fix   = 'stopped on purpose (README REQ-021), but the message could help more: for unicodeescape, say to put an r before the opening quote of the path (r"C:\Users\...")'
    state = 'error'
    fails = 'exeFiles exeOk outputOk'
    match = 'unicodeescape'
}
if (-not $r.pass) { $allPass = $false }
Write-NdjsonRow ([ordered]@{
    id = 'self.realworld.windows_path_escape'; req = 'REQ-001.1'; pass = [bool]$r.pass
    desc = 'README REQ-001.1: a beginner script with a Windows path pasted between plain quotes'
    details = $r.details
})

# ---------------------------------------------------------------- a Streamlit app: started like a script it draws nothing, and Streamlit itself says to use streamlit run
$r = Invoke-RealworldRun -Name 'streamlit_dashboard' -Entry 'app.py' -ExpectConsole 'streamlit run' -KnownIssue @{
    fix   = 'message: a Streamlit app is not started like a script; say so before the build and show the command that works here, python -m streamlit run app.py with the environment''s Python (the EXE also lacks Streamlit''s package metadata, and with it the EXE would only print Streamlit''s own warning)'
    state = 'ok'
    fails = 'exeOk consoleOk'
    match = 'No package metadata was found for streamlit'
}
if (-not $r.pass) { $allPass = $false }
Write-NdjsonRow ([ordered]@{
    id = 'self.realworld.streamlit_dashboard'; req = 'REQ-001.1'; pass = [bool]$r.pass
    desc = 'README REQ-001.1: a chat-style Streamlit dashboard builds an EXE that starts, and the console says how such an app is run'
    details = $r.details
})

# ================================================================ sixth batch (2026-12-27): the steps of widely used getting-started tutorials

# ---------------------------------------------------------------- launch arguments with dashes, the argparse tutorial's own way of starting a script
$r = Invoke-RealworldRun -Name 'argparse_square' -Entry 'power.py' -RunArgs 'power.py 4 --power 3 -v' -Expect '4 to the power of 3 is 64'
if (-not $r.pass) { $allPass = $false }
Write-NdjsonRow ([ordered]@{
    id = 'self.realworld.argparse_square'; req = 'REQ-001.1'; pass = [bool]$r.pass
    desc = 'README REQ-001.1: a script whose number and options come from the command line builds an EXE that gets them all'
    details = $r.details
})

# ---------------------------------------------------------------- a matplotlib chart of a CSV: plt.show() opens a window and waits; no requirements.txt
$r = Invoke-RealworldRun -Name 'plot_rainfall_window' -Entry 'plot_rainfall.py' -QuietGui -TimeoutSec 600
if (-not $r.pass) { $allPass = $false }
Write-NdjsonRow ([ordered]@{
    id = 'self.realworld.plot_rainfall_window'; req = 'REQ-001.1'; pass = [bool]$r.pass
    desc = 'README REQ-001.1: a chart script with no requirements.txt builds an EXE whose chart window stays open, with nothing on stderr'
    details = $r.details
})

# ---------------------------------------------------------------- a PyQt5 window: contacts.py starts the package contacts next to it, and requirements.txt pins the PyQt5 of the tutorial (2020)
$r = Invoke-RealworldRun -Name 'contacts_pyqt' -Entry 'contacts.py' -QuietGui -TimeoutSec 600 -ExpectFile 'contacts.sqlite'
if (-not $r.pass) { $allPass = $false }
Write-NdjsonRow ([ordered]@{
    id = 'self.realworld.contacts_pyqt'; req = 'REQ-001.1'; pass = [bool]$r.pass
    desc = 'README REQ-001.1: a PyQt5 app in a package named like its start script builds an EXE that opens its window and makes its database'
    details = $r.details
})

# ---------------------------------------------------------------- a Discord bot that reads its token from .env (kept in the repository as dotenv.txt); with the tutorial's placeholder as token it does not go online
$r = Invoke-RealworldRun -Name 'discord_bot_dotenv' -Entry 'bot.py' -Expect 'The \.env file was read' -Rename @{ 'dotenv.txt' = '.env' }
if (-not $r.pass) { $allPass = $false }
Write-NdjsonRow ([ordered]@{
    id = 'self.realworld.discord_bot_dotenv'; req = 'REQ-001.1'; pass = [bool]$r.pass
    desc = 'README REQ-001.1: a bot script builds an EXE that finds discord.py and python-dotenv and reads the .env file next to it'
    details = $r.details
})

# ---------------------------------------------------------------- a pygame window with a picture next to the script
$r = Invoke-RealworldRun -Name 'pygame_ball' -Entry 'bouncing_ball.py' -QuietGui -ExpectConsole 'python-3\.13' -TimeoutSec 600 -KnownIssue @{
    fix   = 'message, and a question like the one of PR 609: pygame has no ready-made build for a Python newer than 3.13, so uv tries to build it and stops, and the advice to add pygame to requirements.txt cannot help; name the last Python that has a build (python-3.13 in runtime.txt, which a trial run showed to work) and offer the switch'
    state = 'ok'
    fails = 'exeOk consoleOk'
    match = 'No module named ''pygame'''
}
if (-not $r.pass) { $allPass = $false }
Write-NdjsonRow ([ordered]@{
    id = 'self.realworld.pygame_ball'; req = 'REQ-001.1'; pass = [bool]$r.pass
    desc = 'README REQ-001.1: a first pygame game builds an EXE whose window stays open, with nothing on stderr'
    details = $r.details
})

# ---------------------------------------------------------------- a Pygame Zero game: no import at all, started with pgzrun catch.py
$r = Invoke-RealworldRun -Name 'pgzero_catch' -Entry 'catch.py' -ExpectConsole '(?i)pgzrun' -TimeoutSec 600 -KnownIssue @{
    fix   = 'message: a file that uses Actor, screen or keyboard without importing them is a Pygame Zero game; say to put import pgzrun at the top and pgzrun.go() at the end, and that it needs the package pgzero and Python 3.13 (pgzero needs pygame)'
    state = 'ok'
    fails = 'exeOk consoleOk'
    match = 'name ''Actor'' is not defined'
}
if (-not $r.pass) { $allPass = $false }
Write-NdjsonRow ([ordered]@{
    id = 'self.realworld.pgzero_catch'; req = 'REQ-001.1'; pass = [bool]$r.pass
    desc = 'README REQ-001.1: a Pygame Zero game, which only pgzrun can start: the console says so'
    details = $r.details
})

# ---------------------------------------------------------------- a Flask app with a templates folder and app.run(debug=True)
$r = Invoke-RealworldRun -Name 'flask_guestbook' -Entry 'app.py' -PageUrl 'http://127.0.0.1:5000/' -PageExpect 'Guestbook' -TimeoutSec 300 -KnownIssue @{
    fix   = 'fix, small: the one-file EXE holds only code, so a Flask app loses its templates and static folders and every page is an error 500; add the two folders with --add-data when the program imports flask and they are there, and say so'
    state = 'ok'
    fails = 'pageOk'
    match = 'TemplateNotFound: guestbook\.html'
}
if (-not $r.pass) { $allPass = $false }
Write-NdjsonRow ([ordered]@{
    id = 'self.realworld.flask_guestbook'; req = 'REQ-001.1'; pass = [bool]$r.pass
    desc = 'README REQ-001.1: a Flask app with a templates folder builds an EXE that serves its page'
    details = $r.details
})

# ---------------------------------------------------------------- a FastAPI app as its tutorial writes it: started like a script it ends at once and serves nothing; fastapi dev main.py starts it
$r = Invoke-RealworldRun -Name 'fastapi_first_api' -Entry 'main.py' -ExpectConsole '(?i)-m (fastapi (dev|run)|uvicorn)' -KnownIssue @{
    fix   = 'message: a FastAPI app started like a script defines its pages and ends, so setup reports a success that serves nothing; say that this is a web app and show the command, python -m fastapi dev main.py with the environment''s Python, as PR 614 does for Streamlit'
    state = 'ok'
    fails = 'consoleOk'
    match = 'EXE smokerun: exited 0 \(ok\)'
}
if (-not $r.pass) { $allPass = $false }
Write-NdjsonRow ([ordered]@{
    id = 'self.realworld.fastapi_first_api'; req = 'REQ-001.1'; pass = [bool]$r.pass
    desc = 'README REQ-001.1: a FastAPI app builds, and the console says how such an app is started'
    details = $r.details
})

# ---------------------------------------------------------------- a Django project started the tutorial's way, manage.py runserver; no requirements.txt
$r = Invoke-RealworldRun -Name 'django_first_site' -Entry 'manage.py' -RunArgs 'manage.py runserver' -PageUrl 'http://127.0.0.1:8000/' -PageExpect 'My first page' -TimeoutSec 300 -KnownIssue @{
    fix   = 'message: inside an EXE Django cannot restart itself, so runserver needs --noreload there (a trial run with it served the page); for a manage.py say so and show python manage.py runserver with the environment''s Python'
    state = 'ok'
    fails = 'exeOk pageOk'
    match = 'RuntimeError: Script runserver does not exist'
}
if (-not $r.pass) { $allPass = $false }
Write-NdjsonRow ([ordered]@{
    id = 'self.realworld.django_first_site'; req = 'REQ-001.1'; pass = [bool]$r.pass
    desc = 'README REQ-001.1: a Django project with its runserver argument builds an EXE that serves its first page'
    details = $r.details
})

# ---------------------------------------------------------------- a first request to an AI service: the library wants the key in an environment variable and stops before it uses the network
$r = Invoke-RealworldRun -Name 'openai_first_request' -Entry 'story.py' -ExpectConsole '(?i)setx OPENAI_API_KEY' -KnownIssue @{
    fix   = 'message: the program needs a key that only the person has; when a run ends on an error that names an environment variable, say what that is and show the two commands, setx NAME "value" and a new window'
    state = 'ok'
    fails = 'exeOk consoleOk'
    match = 'OpenAIError: Missing credentials'
}
if (-not $r.pass) { $allPass = $false }
Write-NdjsonRow ([ordered]@{
    id = 'self.realworld.openai_first_request'; req = 'REQ-001.1'; pass = [bool]$r.pass
    desc = 'README REQ-001.1: a script that needs an API key: the console names the environment variable it asks for'
    details = $r.details
})

# ---------------------------------------------------------------- a Playwright script: pip install is not enough, the tutorial's second command (playwright install) downloads the browser
$r = Invoke-RealworldRun -Name 'playwright_first_page' -Entry 'page_title.py' -ExpectConsole '(?i)-m playwright install' -TimeoutSec 600 -KnownIssue @{
    fix   = 'message: Playwright says to run playwright install, which is not a command in this window; show it with the environment''s Python, python -m playwright install, and say to start the program with Python, because the EXE looks for the browser inside itself'
    state = 'ok'
    fails = 'exeOk consoleOk'
    match = 'playwright install'
}
if (-not $r.pass) { $allPass = $false }
Write-NdjsonRow ([ordered]@{
    id = 'self.realworld.playwright_first_page'; req = 'REQ-001.1'; pass = [bool]$r.pass
    desc = 'README REQ-001.1: a script whose package needs a second install command: the console shows a command that works here'
    details = $r.details
})

# ---------------------------------------------------------------- pytest's first test file: started like a script it defines two tests, runs none and ends well
$r = Invoke-RealworldRun -Name 'pytest_first_test' -Entry 'test_prices.py' -ExpectConsole '(?i)-m pytest' -KnownIssue @{
    fix   = 'message: a folder that holds only pytest files ends as a success with nothing on the screen; say that these are tests and show python -m pytest with the environment''s Python'
    state = 'ok'
    fails = 'consoleOk'
    match = 'EXE smokerun: exited 0 \(ok\)'
}
if (-not $r.pass) { $allPass = $false }
Write-NdjsonRow ([ordered]@{
    id = 'self.realworld.pytest_first_test'; req = 'REQ-001.1'; pass = [bool]$r.pass
    desc = 'README REQ-001.1: a folder with only a pytest file: the console says how the tests are run'
    details = $r.details
})

# ---------------------------------------------------------------- the virtual environment of the Python tutorial, tutorial-env, sits in the program's folder
$r = Invoke-RealworldRun -Name 'venv_tutorial_env' -Entry 'web_check.py' -Expect 'Ready to open https://example\.com/search\?q=python' -MakeVenv 'tutorial-env' -ReqsOnly '^(requests|certifi)$' -TimeoutSec 900 -KnownIssue @{
    fix   = 'fix, small: pipreqs skips a virtual environment only when it is called venv, env or .venv, so it reads the packages inside tutorial-env, writes about twenty unrelated ones to requirements.txt and leaves out the one the program imports; add every folder that holds a pyvenv.cfg to the folders the scans skip'
    state = 'ok'
    fails = 'reqsOk'
    match = 'jnius|HTMLParser'
}
if (-not $r.pass) { $allPass = $false }
Write-NdjsonRow ([ordered]@{
    id = 'self.realworld.venv_tutorial_env'; req = 'REQ-001.1'; pass = [bool]$r.pass
    desc = 'README REQ-001.1: a script next to a virtual environment named as in the Python tutorial gets only its own package'
    details = $r.details
})

# ---------------------------------------------------------------- the src layout of the Python packaging guide: pyproject.toml, src/greeter and no .py file at the top
$r = Invoke-RealworldRun -Name 'src_layout_greeter' -Expect 'Good morning, friend!' -KnownIssue @{
    fix   = 'message in PR 603, a fix here would be the next step: the hint names the package folder, where the program cannot start; started from the folder src it works (a trial run built a working EXE), so look one level into src for the package REQ-002.31 looks for'
    state = 'no_python_files'
    fails = 'exeFiles exeOk outputOk'
    match = 'No Python files detected; skipping environment bootstrap'
}
if (-not $r.pass) { $allPass = $false }
Write-NdjsonRow ([ordered]@{
    id = 'self.realworld.src_layout_greeter'; req = 'REQ-001.1'; pass = [bool]$r.pass
    desc = 'README REQ-001.1: a command-line tool laid out as the packaging guide says builds an EXE that greets'
    details = $r.details
})

foreach ($c in @(@('pgzero_catch', 'probe_pgzero_go'), @('django_first_site', 'probe_django_noreload'))) {
    Copy-Item -LiteralPath (Join-Path $fixtureRoot $c[0]) -Destination (Join-Path $fixtureRoot $c[1]) -Recurse
}
Set-Content -LiteralPath (Join-Path $fixtureRoot 'probe_pgzero_go/runtime.txt') -Value 'python-3.13' -Encoding ASCII
Set-Content -LiteralPath (Join-Path $fixtureRoot 'probe_pgzero_go/requirements.txt') -Value 'pgzero' -Encoding ASCII
$g = Join-Path $fixtureRoot 'probe_pgzero_go/catch.py'
Set-Content -LiteralPath $g -Encoding ASCII -Value (@('import pgzrun', '') + (Get-Content -LiteralPath $g) + @('', 'pgzrun.go()'))
$r = Invoke-RealworldRun -Name 'probe_pgzero_go' -Entry 'catch.py' -QuietGui -TimeoutSec 600
Write-NdjsonRow ([ordered]@{ id = 'self.realworld.probe_pgzero_go'; pass = [bool]$r.pass; details = $r.details })
$r = Invoke-RealworldRun -Name 'probe_django_noreload' -Entry 'manage.py' -RunArgs 'manage.py runserver --noreload' -PageUrl 'http://127.0.0.1:8000/' -PageExpect 'My first page' -TimeoutSec 300
Write-NdjsonRow ([ordered]@{ id = 'self.realworld.probe_django_noreload'; pass = [bool]$r.pass; details = $r.details })
# do the commands the messages would show work here, with the environment the bootstrapper made?
function Try-It { param([string]$Folder, [string[]]$CmdArgs, [string]$Url = '')
    $w = Join-Path $here ('~selftest_realworld_' + $Folder); $py = Join-Path $w '.uv_env/Scripts/python.exe'
    Write-Host ('%%%% ' + $Folder + ' python ' + ($CmdArgs -join ' '))
    Push-Location $w
    if ($Url -eq '') { & $py @CmdArgs 2>&1 | Select-Object -Last 12 | ForEach-Object { Write-Host "$_" }; Write-Host "%%%% exit $LASTEXITCODE" } else {
        $sp = Start-Process -FilePath $py -ArgumentList $CmdArgs -PassThru -NoNewWindow -RedirectStandardOutput '~try_out.txt' -RedirectStandardError '~try_err.txt'
        for ($i = 0; $i -lt 40; $i++) { Start-Sleep 1; try { $q = Invoke-WebRequest -Uri $Url -TimeoutSec 5 -SkipHttpErrorCheck; Write-Host ('%%%% page ' + $q.StatusCode + ' ' + ([string]$q.Content).Trim().Substring(0, 12)); break } catch {} }
        & taskkill.exe /F /T /PID $sp.Id 2>&1 | Out-Null
    }
    Pop-Location
}
Try-It 'fastapi_first_api' @('-m', 'fastapi', 'dev', 'main.py') 'http://127.0.0.1:8000/'
Start-Sleep 2
Try-It 'django_first_site' @('manage.py', 'runserver') 'http://127.0.0.1:8000/'
Try-It 'flask_guestbook' @('app.py') 'http://127.0.0.1:5000/'
Try-It 'pytest_first_test' @('-m', 'pytest')
Try-It 'playwright_first_page' @('-m', 'playwright', 'install', 'chromium')
Try-It 'playwright_first_page' @('page_title.py')
$px = Join-Path $here '~selftest_realworld_playwright_first_page/dist/_selftest_realworld_playwright_first_page.exe'
Write-Host '%%%% playwright EXE after the install'; & $px 2>&1 | Select-Object -First 14 | ForEach-Object { Write-Host "$_" }; Write-Host "%%%% exit $LASTEXITCODE"

if (-not $allPass) { exit 1 }
exit 0
