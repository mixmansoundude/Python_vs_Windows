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
# A run that does not finish inside 15 minutes is stopped and reported (timedOut) instead of holding the job.
#
# Known issues (agreed 2026-12-18, CLAUDE.md Item 136): a program the bootstrapper cannot handle yet is called with
# -KnownIssue @{ fix; state; match }. Its row passes only while the run fails the recorded way: the ordinary verdict
# above is false (fullPass), ~bootstrap.status.json says `state`, and `match` (a regex) is found in the boot log, the
# setup log or the program's own stderr (~run.err.txt). A run that succeeds is red with knownIssueFixed true, and a run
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
# Lane: contract-uv (the lane with the most wall-clock headroom; the default path is the same on every uv lane). Gating
# from its first run (AGENTS.md "New tests gate immediately"). Eight full builds.
# Emits: self.realworld.pyjokes_repo, self.realworld.xml_to_json, self.realworld.ascii_art_opencv,
#        self.realworld.cli_todo_click, self.realworld.guessing_game_input, self.realworld.random_digit_spaces,
#        self.realworld.progress_bar_unicode, self.realworld.notepad_ansi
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
$runTimeoutMs = 15 * 60 * 1000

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

# Runs one program folder through the bootstrapper. Returns @{ pass; details }; never throws.
#   Entry       expected chosen entry (bare file name or a path ending in it); '' = not asserted
#   Expect      regex that must match ~run.out.txt; '' = not asserted
#   ExpectFile  file the program writes (looked for next to the program and in dist); '' = not asserted
#   Remove      files deleted from the scratch copy before the run (an output the download already ships)
#   Rename      @{ stored = runs-as }: a file kept under another name in the repository (see SOURCES.md)
#   Answers     text written to ~answers.txt and fed to standard input; '' = closed standard input
#   KnownIssue  @{ fix = the change that will fix it; state = recorded status state; match = regex of the recorded
#               failure }; empty = the row asserts full success (see "Known issues" above)
function Invoke-RealworldRun {
    param(
        [string]$Name, [string]$Entry = '', [string]$Expect = '', [string]$ExpectFile = '',
        [string[]]$Remove = @(), [hashtable]$Rename = @{}, [string]$Answers = '', [hashtable]$KnownIssue = @{}
    )
    $d = [ordered]@{
        fixtureFound = $false; timedOut = $false; exitCode = -1; statusState = ''; durationSec = 0
        exeFiles = @(); entrySmokeExit0 = $false; chosenEntry = ''; entryOk = $true; pythonFileCountLine = ''
        outputOk = $true; fileOk = $true; fileWhere = ''; runOutExists = $false; runOutTail = ''; runErrTail = ''
        bootTail = ''; uvUsed = $false; answersFed = ($Answers -ne ''); errorLines = @(); error = $null
    }
    $isKnown = ($KnownIssue.Count -gt 0)
    if ($isKnown) {
        $d.knownIssue = [string]$KnownIssue['fix']; $d.knownIssueState = [string]$KnownIssue['state']
        $d.knownIssueMatch = [string]$KnownIssue['match']; $d.knownIssueStateOk = $false; $d.knownIssueSeen = $false
        $d.knownIssueFixed = $false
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

        $stdin = 'nul'
        if ($Answers -ne '') {
            [System.IO.File]::WriteAllText((Join-Path $work '~answers.txt'), $Answers, [System.Text.Encoding]::ASCII)
            $stdin = '~answers.txt'
        }
        $lines = @('@echo off')
        foreach ($k in $clearVars) { $lines += ('set "' + $k + '="') }
        $lines += ('call run_setup.bat > ~realworld_boot.log 2>&1 < ' + $stdin)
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
            if (-not $p.WaitForExit($runTimeoutMs)) {
                $d.timedOut = $true
                & taskkill.exe /F /T /PID $p.Id 2>&1 | Out-Null
                $null = $p.WaitForExit(30000)
            } else {
                $d.exitCode = $p.ExitCode
            }
        } finally {
            $sw.Stop()
            $d.durationSec = [int]$sw.Elapsed.TotalSeconds
            foreach ($k in $clearVars) {
                if ($null -ne $saved[$k]) { [Environment]::SetEnvironmentVariable($k, $saved[$k]) }
            }
            if (-not $hadLane) { [Environment]::SetEnvironmentVariable('HP_CI_LANE', $null) }
        }

        $boot = Read-Text (Join-Path $work '~realworld_boot.log')
        $setup = Read-Text (Join-Path $work '~setup.log')
        $combined = $boot + "`n" + $setup
        $statusPath = Join-Path $work '~bootstrap.status.json'
        if (Test-Path -LiteralPath $statusPath) {
            try { $d.statusState = [string]((Get-Content -LiteralPath $statusPath -Raw -Encoding ASCII | ConvertFrom-Json).state) } catch { $d.statusState = 'unparseable' }
        }
        $distDir = Join-Path $work 'dist'
        if (Test-Path -LiteralPath $distDir) { $d.exeFiles = @(Get-ChildItem -LiteralPath $distDir -Filter '*.exe' -File | ForEach-Object { $_.Name }) }
        # The EXE's own success line: "Entry smoke exit=0" is also logged after the interpreter fallback ran in its place.
        $d.entrySmokeExit0 = [bool]($combined -match 'EXE smokerun: exited 0 \(ok\)')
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
    $fullPass = $d.fixtureFound -and (-not $d.timedOut) -and ($d.exitCode -eq 0) -and ($d.statusState -eq 'ok') -and ($d.exeFiles.Count -ge 1) -and $d.entrySmokeExit0 -and $d.entryOk -and $d.outputOk -and $d.fileOk -and (-not $d.error)
    $pass = $fullPass
    if ($isKnown) {
        $d.knownIssueFixed = $fullPass
        $d.knownIssueStateOk = ($d.statusState -eq $d.knownIssueState)
        $d.knownIssueSeen = [bool](($combined + "`n" + $runErr) -match $d.knownIssueMatch)
        $pass = $d.fixtureFound -and (-not $d.timedOut) -and (-not $d.error) -and (-not $fullPass) -and $d.knownIssueStateOk -and $d.knownIssueSeen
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
        [ordered]@{ id = 'self.realworld.notepad_ansi'; req = 'REQ-001.1'; pass = $true; desc = 'Real-world program run (skipped)'; details = [ordered]@{ skip = $true; reason = $Reason } }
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
$r = Invoke-RealworldRun -Name 'pyjokes_repo' -Expect '\S' -KnownIssue @{
    fix   = 'fix PR "pyjokes subfolder": build the one entry point found one level down (after the PR 562 hint)'
    state = 'no_python_files'
    match = 'REQ-002: found \.py file\(s\) in an immediate subfolder'
}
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
$r = Invoke-RealworldRun -Name 'ascii_art_opencv' -Entry 'make_art.py' -Expect 'Image Path not specified' -KnownIssue @{
    fix   = 'fix PR "opencv": map cv2 to opencv-python in the repair, retry without the old pins, and end in error when the EXE dies on a missing import (today state ok, the false success)'
    state = 'ok'
    match = 'No module named ''cv2'''
}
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
$r = Invoke-RealworldRun -Name 'guessing_game_input' -Entry 'Guessing_Game.py' -Expect 'Choose a level' -Answers "Tester`n1`n1`n2`n3`n4`n5`n6`nno`n" -KnownIssue @{
    fix   = 'fix PR "stdin": the dependency-scan helpers run with input cut off, so the typed answers reach the EXE (today EOFError at the first question)'
    state = 'ok'
    match = 'EOFError: EOF when reading a line'
}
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
    fix   = 'fix PR "ANSI encoding": a file saved in the Windows ANSI code page runs, or is named as such, instead of "has a syntax error"'
    state = 'error'
    match = 'SyntaxError: Non-UTF-8 code starting with'
}
if (-not $r.pass) { $allPass = $false }
Write-NdjsonRow ([ordered]@{
    id = 'self.realworld.notepad_ansi'; req = 'REQ-001.1'; pass = [bool]$r.pass
    desc = 'README REQ-001.1: a beginner script saved in the Windows ANSI code page (cp1252, accented letters, no coding line) builds an EXE that prints its average'
    details = $r.details
})

if (-not $allPass) { exit 1 }
exit 0
