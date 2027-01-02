# ASCII only
# selfapps_exe_saved_data.ps1 - README REQ-016.25 to REQ-016.29: the note about files the one-file EXE does not keep.
#
# A program that saves a file next to its own .py through __file__ (an expense tracker, a to-do list) reads as a full success:
# the check run exits 0 and the briefing says the EXE is ready. In a one-file EXE, though, __file__ is in a temporary folder that
# is deleted when the program ends, so everything the person saved is gone the next time the EXE is opened, without an error.
# Bootstraps of small standard library programs, each program in its own folder:
#
#   loses   counts its own starts in visits.json next to __file__. The premise is shown first: the EXE says VISIT 1 at every
#           start and visits.json is nowhere. The briefing must say so, name the line that saves, show the command that runs the
#           program with Python (run here as printed, twice: VISIT 1, then VISIT 2) and name the change to the program
#           (row self.saveddata.note). Then a typing error goes into app.py, a bootstrap stops at it, and the error is undone.
#           The next bootstrap reuses the cached EXE and must show the note before it starts the program
#           (row self.saveddata.fastpath). Last, the code is changed so that it saves from another line, and a bootstrap that
#           builds no EXE (the system Python, the build declined) must show the note of the first EXE and not read the new
#           code (row self.saveddata.nobuild)
#   fixed   the same program after the change the note names. The EXE says VISIT 1 in the check run and VISIT 2 when it is
#           started again, visits.json is in dist, and there is no note (row self.saveddata.fixed)
#   quiet   reads a file next to __file__ if there is one and saves to the folder it is started in: no note
#           (row self.saveddata.quiet)
#
# tests/test_exe_saved_data.py runs the finder on many more shapes of program, those that know about sys.frozen included.
#
# derived requirement: ids and req tags stay literal at each Write-NdjsonRow call site (tools/check_ndjson_registry.py and the
# requirement-trace tests scan text, not PowerShell).
#
# Lane: contract-uv only (the lane with the most wall-clock headroom).
# Emits: self.saveddata.note, self.saveddata.fastpath, self.saveddata.nobuild, self.saveddata.fixed, self.saveddata.quiet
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

if ([System.Environment]::OSVersion.Platform -ne [System.PlatformID]::Win32NT) {
    $skip = [ordered]@{ skip = $true; reason = 'non-windows-host' }
    Write-NdjsonRow ([ordered]@{ id = 'self.saveddata.note'; req = 'REQ-016.25, REQ-016.26, REQ-016.27'; pass = $true; desc = 'Note about saved files the EXE does not keep (skipped on non-Windows)'; details = $skip })
    Write-NdjsonRow ([ordered]@{ id = 'self.saveddata.fastpath'; req = 'REQ-016.29'; pass = $true; desc = 'The note before a cached EXE is started (skipped on non-Windows)'; details = $skip })
    Write-NdjsonRow ([ordered]@{ id = 'self.saveddata.nobuild'; req = 'REQ-016.25'; pass = $true; desc = 'A run that builds no EXE keeps the note of the last one (skipped on non-Windows)'; details = $skip })
    Write-NdjsonRow ([ordered]@{ id = 'self.saveddata.fixed'; req = 'REQ-016.27'; pass = $true; desc = 'The change the note names keeps the file (skipped on non-Windows)'; details = $skip })
    Write-NdjsonRow ([ordered]@{ id = 'self.saveddata.quiet'; req = 'REQ-016.28'; pass = $true; desc = 'No note for a program that only reads there (skipped on non-Windows)'; details = $skip })
    exit 0
}
$batchPath = Join-Path $repo 'run_setup.bat'
$utf8 = New-Object System.Text.UTF8Encoding($false)
$noteHead = 'NOTE: the .exe does not keep what your program saves.'
$runTimeoutMs = 900000

$loses = @'
import json
from pathlib import Path

DATA_FILE = Path(__file__).parent / "visits.json"
visits = json.loads(DATA_FILE.read_text()) if DATA_FILE.exists() else 0
visits += 1
with open(DATA_FILE, "w") as f:
    json.dump(visits, f)
print("VISIT", visits)
'@ -replace "`r", ''
# What the note says to do, done by hand.
$fixed = "import os, sys`n" + $loses.Replace('__file__', 'os.path.abspath(sys.argv[0])')
$quiet = @'
from pathlib import Path

names = Path(__file__).parent / "names.txt"
name = names.read_text() if names.exists() else "nobody"
with open("out.txt", "w") as f:
    f.write(name)
print("QUIET_RAN")
'@ -replace "`r", ''

function Read-Text {
    param([string]$Path)
    if (-not (Test-Path -LiteralPath $Path)) { return '' }
    try { return [System.IO.File]::ReadAllText($Path) } catch { return '' }
}

# One default bootstrap of app.py in $Dir with closed standard input; the console text goes to $LogName. Returns the text, or
# throws when the run does not end in time. The settings that could skip or answer for the run are cleared in the wrapper;
# $Extra holds the lines of a scenario that sets some.
function Invoke-Bootstrap {
    param([string]$Dir, [string]$LogName, [string[]]$Extra = @())
    $lines = @('@echo off', 'set "HP_SKIP_PIPREQS=1"', 'set "HP_SKIP_AUTOPEP_DISCOVERY=1"', 'set "HP_SKIP_NIVISA=1"')
    foreach ($k in @('HP_SKIP_ENTRY_SMOKE', 'HP_SKIP_EXE_SMOKERUN', 'HP_TEST_FORCE_EMIT_FAIL', 'HP_TEST_CHECKPOINT_ANSWER',
                     'HP_TEST_LASTCHANCE_ANSWER', 'HP_PVW_KNOWN_IDEMPOTENT', 'PVW_BUILDER', 'PVW_PROVIDER')) { $lines += ('set "' + $k + '="') }
    if (-not [Environment]::GetEnvironmentVariable('HP_CI_LANE')) { $lines += 'set "HP_CI_LANE=test"' }
    $lines += $Extra
    $lines += @("call run_setup.bat app.py > $LogName 2>&1 < nul", 'exit /b %ERRORLEVEL%')
    Set-Content -LiteralPath (Join-Path $Dir '~sd_launch.cmd') -Value $lines -Encoding ASCII
    $p = Start-Process -FilePath 'cmd.exe' -ArgumentList @('/c', 'call ~sd_launch.cmd') -WorkingDirectory $Dir -NoNewWindow -PassThru
    if (-not $p.WaitForExit($runTimeoutMs)) {
        & taskkill.exe /F /T /PID $p.Id 2>&1 | Out-Null
        throw 'the bootstrap did not finish within the time limit'
    }
    return (Read-Text (Join-Path $Dir $LogName))
}

# Runs one command line in $Dir the way a person would in a Command Prompt and returns what it printed.
function Invoke-Line {
    param([string]$Dir, [string]$Line)
    Set-Content -LiteralPath (Join-Path $Dir '~sd_line.cmd') -Value @('@echo off', $Line) -Encoding ASCII
    $p = Start-Process -FilePath 'cmd.exe' -ArgumentList @('/c', 'call ~sd_line.cmd > ~sd_line.txt 2>&1 < nul') -WorkingDirectory $Dir -NoNewWindow -PassThru
    if (-not $p.WaitForExit(120000)) {
        & taskkill.exe /F /T /PID $p.Id 2>&1 | Out-Null
        return 'timed out'
    }
    return (Read-Text (Join-Path $Dir '~sd_line.txt')).Trim()
}

function New-Case {
    param([string]$Name, [string]$Program)
    $dir = Join-Path $root $Name
    New-Item -ItemType Directory -Force -Path $dir | Out-Null
    Copy-Item -LiteralPath $batchPath -Destination $dir -Force
    [System.IO.File]::WriteAllText((Join-Path $dir 'app.py'), $Program, $utf8)
    return $dir
}

$root = Join-Path $here '~selftest_saveddata'
if (Test-Path -LiteralPath $root) { Remove-Item -LiteralPath $root -Recurse -Force }
$all = @{ note = @(); fastpath = @(); nobuild = @(); fixed = @(); quiet = @() }
$seen = [ordered]@{}

# --- loses: the note, both ways out of it, and the second bootstrap
$dir = New-Case 'loses' $loses
try {
    $console = Invoke-Bootstrap $dir '~sd_console.log'
    $out = Read-Text (Join-Path $dir '~run.out.txt')
    if ($out -notmatch 'VISIT 1' -or $console -notmatch 'SETUP COMPLETE *\r?\n') { $all.note += 'premise: the check run did not end as a full success' }
    $again = Invoke-Line $dir 'dist\loses.exe'
    if ($again -ne 'VISIT 1') { $all.note += 'premise: the EXE kept its file, it printed: ' + $again }
    if (@(Get-ChildItem -LiteralPath $dir -Filter 'visits.json' -Recurse -File).Count -ne 0) { $all.note += 'premise: visits.json is in the program folder' }
    $brief = $console.IndexOf('SETUP COMPLETE')
    $at = $console.IndexOf($noteHead)
    if ($at -lt 0 -or $at -lt $brief) { $all.note += 'the briefing does not say that the EXE does not keep what the program saves' }
    else {
        $note = $console.Substring($at)
        $note = $note.Substring(0, [Math]::Max(0, $note.IndexOf('RUNNING YOUR APP')))
        $seen.note = @($note -split "`r?`n" | Where-Object { $_.Trim() })
        if ($note -notmatch 'Line 7 of app\.py saves a file' -or $note -notmatch 'line 4 of app\.py') { $all.note += 'the note does not name line 7, which saves, and line 4, which has __file__' }
        if ($note -notmatch [regex]::Escape('os.path.abspath(sys.argv[0]) in place of __file__')) { $all.note += 'the note does not name the change to the program' }
        $cmd = @($seen.note | Where-Object { $_ -match '^\s*"[^"]+python\.exe" "[^"]*app\.py"\s*$' })
        if ($cmd.Count -ne 1) { $all.note += 'the note does not show the one command that runs the program with Python' }
        else {
            $first = Invoke-Line $dir $cmd[0].Trim(); $second = Invoke-Line $dir $cmd[0].Trim()
            $seen.withPython = @($first, $second)
            if ($first -ne 'VISIT 1' -or $second -ne 'VISIT 2') { $all.note += 'the command of the note does not keep the file' }
        }
    }
    # An edit with a typing error builds no EXE. Undone, the first EXE is the cached one again, and its note must still be there.
    [System.IO.File]::WriteAllText((Join-Path $dir 'app.py'), $loses + "`nprint(`n", $utf8)
    $console = Invoke-Bootstrap $dir '~sd_console_typo.log'
    if ($console -match 'Fast path: reusing' -or $console -notmatch 'has a syntax error and cannot run') { $all.fastpath += 'premise: the run with the typing error did not stop at it' }
    [System.IO.File]::WriteAllText((Join-Path $dir 'app.py'), $loses, $utf8)
    $console = Invoke-Bootstrap $dir '~sd_console2.log'
    $start = $console.IndexOf('Fast path: reusing')
    $at = $console.IndexOf($noteHead)
    if ($start -lt 0) { $all.fastpath += 'premise: the second bootstrap did not reuse the EXE' }
    elseif ($at -lt 0 -or $at -gt $start) { $all.fastpath += 'the note is not shown before the cached EXE is started' }
} catch { $all.note += [string]$_.Exception.Message; $all.fastpath += 'not reached' }

# --- loses again: a changed program whose build the person declines leaves the first EXE in dist, and its note
try {
    # One line more at the top: the line that saves is now 8, and the EXE in dist still saves from its line 7.
    [System.IO.File]::WriteAllText((Join-Path $dir 'app.py'), "# changed`n" + $loses, $utf8)
    $console = Invoke-Bootstrap $dir '~sd_console_nobuild.log' -Extra @(
        'set "HP_OFFLINE_MODE=1"', 'set "HP_TEST_FORCE_UV_FAIL=1"', 'set "HP_TEST_FORCE_CONDA_FAIL=1"',
        'set "HP_TEST_FORCE_VENV_FAIL=1"', 'set "HP_TEST_SYSCON_ANSWER=Y"', 'set "HP_TEST_SYSBUILD_ANSWER=N"')
    if ($console -notmatch [regex]::Escape('system-Python EXE build consent: declined.')) { $all.nobuild += 'premise: the run did not decline the system-Python build' }
    $at = $console.IndexOf($noteHead)
    if ($console.IndexOf('RUNNING YOUR APP') -lt 0) { $all.nobuild += 'premise: the run showed no briefing' }
    elseif ($at -lt 0) { $all.nobuild += 'the note of the EXE in dist is not shown' }
    elseif ($console -notmatch 'Line 7 of app\.py saves a file' -or $console -match 'Line 8 of app\.py') { $all.nobuild += 'the note was written again from the code that was not built' }
} catch { $all.nobuild += [string]$_.Exception.Message }

# --- fixed: the change the note names
$dir = New-Case 'fixed' $fixed
try {
    $console = Invoke-Bootstrap $dir '~sd_console.log'
    if ((Read-Text (Join-Path $dir '~run.out.txt')) -notmatch 'VISIT 1') { $all.fixed += 'premise: the check run did not print VISIT 1' }
    $seen.fixedAgain = Invoke-Line $dir 'dist\fixed.exe'
    if ($seen.fixedAgain -ne 'VISIT 2') { $all.fixed += 'the EXE did not keep its file' }
    if (-not (Test-Path -LiteralPath (Join-Path $dir 'dist\visits.json'))) { $all.fixed += 'visits.json is not next to the EXE' }
    if ($console -match [regex]::Escape($noteHead)) { $all.fixed += 'the note is still shown' }
} catch { $all.fixed += [string]$_.Exception.Message }

# --- quiet: no note
$dir = New-Case 'quiet' $quiet
try {
    $console = Invoke-Bootstrap $dir '~sd_console.log'
    if ((Read-Text (Join-Path $dir '~run.out.txt')) -notmatch 'QUIET_RAN' -or $console -notmatch 'SETUP COMPLETE *\r?\n') { $all.quiet += 'premise: the check run did not end as a full success' }
    if ($console -match [regex]::Escape($noteHead)) { $all.quiet += 'the note is shown for a program that only reads there' }
} catch { $all.quiet += [string]$_.Exception.Message }

# The console logs go up one folder under one name pattern, so the upload step needs one line for all of them.
foreach ($case in @('loses', 'fixed', 'quiet')) {
    foreach ($f in @('~sd_console.log', '~sd_console_typo.log', '~sd_console2.log', '~sd_console_nobuild.log', '~setup.log')) {
        $src = Join-Path (Join-Path $root $case) $f
        if (Test-Path -LiteralPath $src) { Copy-Item -LiteralPath $src -Destination (Join-Path $root ('~sd_' + $case + '_' + $f.TrimStart('~'))) -Force }
    }
}
foreach ($k in @('note', 'fastpath', 'nobuild', 'fixed', 'quiet')) {
    Write-Host ('=== saved data, {0}: {1} problem(s) ===' -f $k, $all[$k].Count)
    foreach ($p in $all[$k]) { Write-Host ('problem: ' + $p) }
}
if ($seen.note) { $seen.note | ForEach-Object { Write-Host $_ } }

Write-NdjsonRow ([ordered]@{
    id = 'self.saveddata.note'; req = 'REQ-016.25, REQ-016.26, REQ-016.27'; pass = ($all.note.Count -eq 0)
    desc = 'A program whose EXE loses the file it saves next to __file__ is told so in the briefing, with the command and the change that keep it'
    details = [ordered]@{ problems = @($all.note); note = @($seen.note); withPython = @($seen.withPython) }
})
Write-NdjsonRow ([ordered]@{
    id = 'self.saveddata.fastpath'; req = 'REQ-016.29'; pass = ($all.fastpath.Count -eq 0)
    desc = 'A second bootstrap shows the note about the lost file before it starts the cached EXE'
    details = [ordered]@{ problems = @($all.fastpath) }
})
Write-NdjsonRow ([ordered]@{
    id = 'self.saveddata.nobuild'; req = 'REQ-016.25'; pass = ($all.nobuild.Count -eq 0)
    desc = 'A run that builds no EXE shows the note of the last one and does not write it from the changed code'
    details = [ordered]@{ problems = @($all.nobuild) }
})
Write-NdjsonRow ([ordered]@{
    id = 'self.saveddata.fixed'; req = 'REQ-016.27'; pass = ($all.fixed.Count -eq 0)
    desc = 'After the change the note names, the EXE keeps the file next to itself and there is no note'
    details = [ordered]@{ problems = @($all.fixed); again = [string]$seen.fixedAgain }
})
Write-NdjsonRow ([ordered]@{
    id = 'self.saveddata.quiet'; req = 'REQ-016.28'; pass = ($all.quiet.Count -eq 0)
    desc = 'A program that only reads next to __file__ and saves to the working folder gets no note'
    details = [ordered]@{ problems = @($all.quiet) }
})
if (($all.note.Count + $all.fastpath.Count + $all.nobuild.Count + $all.fixed.Count + $all.quiet.Count) -gt 0) { exit 1 }
exit 0
