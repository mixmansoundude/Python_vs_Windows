# ASCII only
# selfapps_req_file.ps1 - README REQ-005.17 to REQ-005.25: beginner mistakes in requirements.txt that setup puts right.
#
# Found by the real-world programs watermark_utf16_reqs and sales_report_stdlib_reqs (PR #612, run 52106223009):
#   utf16  "pip freeze > requirements.txt" in Windows PowerShell saves the file as UTF-16. The dependency scan added its own
#          finds to it as plain bytes, uv could not read the file any more, and its pins were ignored.
#   names  os, tkinter and datetime in requirements.txt are modules of Python itself. PyPI has no os and no tkinter, so uv
#          installed nothing at all, and the window did not say which line was the cause.
#   ansi   Notepad "ANSI" (cp1252) with an accented letter in a comment: uv refuses the whole file (Item 149).
# A run that changes the file keeps it as it was in requirements.original.txt.
#
# Rows: self.reqfile.utf16, self.reqfile.ansi, self.reqfile.names and self.reqfile.nohelper (the check cannot be written, forced with
# HP_TEST_FORCE_EMIT_FAIL, and the run goes on) and self.reqfile.helperfails (the check stops with exit code 3, because a
# folder has the name of its temporary file, and the run goes on). One default bootstrap each. The programs print the version of six, which
# requirements.txt pins to 1.16.0, so a run that lost the pin and let the repair install the newest six is red although the
# program works. The utf16 program also imports colorama, which only the scan finds, so the scan has something to add.
# Get-ReqFileProblems is a pure function over plain values, so tests/test_req_file_row.py runs it through a real pwsh on
# synthetic runs, one red case for each rule.
#
# Lane: contract-uv only (uv provider, where the scan adds to requirements.txt). Gating from its first run (AGENTS.md "New
# tests gate immediately"). Five full builds, each limited to 15 minutes.
# Emits: self.reqfile.utf16, self.reqfile.ansi, self.reqfile.names, self.reqfile.nohelper, self.reqfile.helperfails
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

# The judge. Plain values in, a list of problems out (empty means pass), so the unit test can feed it synthetic runs.
# Lines: what requirements.txt must hold, one line each. Told: what the window must say. Both are joined with a vertical bar.
# Requirements is the file read as UTF-8, so a byte that is not UTF-8 shows as U+FFFD. Backup and WantBackup say what
# requirements.original.txt is and what it must be: as-was, changed or missing.
function Get-ReqFileProblems {
    param([string]$Requirements, [string]$Lines, [string]$Console, [string]$Told, [string]$SetupText, [string]$RunOut, [string]$StatusState, [int]$ExitCode, [bool]$TimedOut, [string]$Backup, [string]$WantBackup)
    $out = New-Object System.Collections.ArrayList
    if ($TimedOut) { [void]$out.Add('the bootstrap did not finish within 15 minutes'); return $out }
    if ($Requirements -match '[\x00\uFFFD]') { [void]$out.Add('requirements.txt is not UTF-8 text after the run') }
    if ($Backup -cne $WantBackup) { [void]$out.Add("requirements.original.txt is $Backup, expected $WantBackup") }
    $have = @($Requirements -split "`r?`n")
    foreach ($line in ($Lines -split '\|')) {
        if ($have -cnotcontains $line) { [void]$out.Add('requirements.txt does not hold the line: ' + $line) }
    }
    foreach ($words in ($Told -split '\|')) {
        if ($Console -notmatch [regex]::Escape($words)) { [void]$out.Add('the window does not say: ' + $words) }
    }
    if ($SetupText -match [regex]::Escape('[WARN] uv pip install -r requirements.txt failed')) {
        [void]$out.Add('the install of requirements.txt failed')
    }
    if ($SetupText -match '\[INFO\] Attempting to install: (\S+)') {
        [void]$out.Add('the warnfix repair still had to install ' + $Matches[1])
    }
    if ($SetupText -notmatch [regex]::Escape('EXE smokerun: exited 0 (ok)')) {
        [void]$out.Add('the verification run of the EXE did not exit 0')
    }
    if ($RunOut -notmatch 'REQ_FILE_OK six 1\.16\.0') {
        [void]$out.Add('the program did not run with the six 1.16.0 that requirements.txt pins')
    }
    if ($StatusState -ne 'ok') { [void]$out.Add("~bootstrap.status.json says state '$StatusState', expected ok") }
    if ($ExitCode -ne 0) { [void]$out.Add("the bootstrap exited $ExitCode, expected 0") }
    return $out
}

if ([System.Environment]::OSVersion.Platform -ne [System.PlatformID]::Win32NT) {
    Write-NdjsonRow ([ordered]@{
        id = 'self.reqfile.utf16'; req = 'REQ-005.17, REQ-005.18'; pass = $true
        desc = 'a UTF-16 requirements.txt (skipped on non-Windows)'
        details = [ordered]@{ skip = $true; reason = 'non-windows-host' }
    })
    Write-NdjsonRow ([ordered]@{
        id = 'self.reqfile.ansi'; req = 'REQ-005.23, REQ-005.24, REQ-005.25'; pass = $true
        desc = 'a requirements.txt in the Windows ANSI encoding (skipped on non-Windows)'
        details = [ordered]@{ skip = $true; reason = 'non-windows-host' }
    })
    Write-NdjsonRow ([ordered]@{
        id = 'self.reqfile.names'; req = 'REQ-005.19, REQ-005.20'; pass = $true
        desc = 'modules of Python itself in requirements.txt (skipped on non-Windows)'
        details = [ordered]@{ skip = $true; reason = 'non-windows-host' }
    })
    Write-NdjsonRow ([ordered]@{
        id = 'self.reqfile.nohelper'; req = 'REQ-005.22'; pass = $true
        desc = 'the requirements.txt check cannot run (skipped on non-Windows)'
        details = [ordered]@{ skip = $true; reason = 'non-windows-host' }
    })
    Write-NdjsonRow ([ordered]@{
        id = 'self.reqfile.helperfails'; req = 'REQ-005.22'; pass = $true
        desc = 'the requirements.txt check stops with an error (skipped on non-Windows)'
        details = [ordered]@{ skip = $true; reason = 'non-windows-host' }
    })
    exit 0
}

$batchPath = Join-Path $repo 'run_setup.bat'

# Every skip hook and test override a leaked environment could carry is cleared, in this process and again in the launched
# shell, as tests/selfapps_realworld_programs.ps1 does. HP_CI_LANE stays: it resolves the optional prompts without a keyboard.
$clearVars = @(
    'HP_SKIP_ENTRY_SMOKE', 'HP_SKIP_EXE_SMOKERUN', 'HP_SKIP_PEP723_WRITEBACK', 'HP_SKIP_AUTOPEP_DISCOVERY',
    'HP_SKIP_PIPREQS', 'HP_FORCE_CONDA_ONLY', 'PVW_PROVIDER', 'HP_DISABLE_HEURISTICS', 'HP_CI_SKIP_ENV'
)

function Read-Text {
    param([string]$Path)
    if (Test-Path -LiteralPath $Path) { return (Get-Content -LiteralPath $Path -Raw -Encoding ASCII) }
    return ''
}

# One default bootstrap of a new folder with this program and this requirements.txt. Returns what the judge and the row need.
function Invoke-ReqFileRun {
    param([string]$Folder, [string[]]$Program, [byte[]]$RequirementsBytes, [string]$Lines, [string]$Told, [string]$SetLine = '', [string]$BlockedName = '', [string]$WantBackup = 'as-was')
    $workDir = Join-Path $here $Folder
    if (Test-Path $workDir) { Remove-Item -Recurse -Force $workDir }
    New-Item -ItemType Directory -Force -Path $workDir | Out-Null
    Copy-Item -Path $batchPath -Destination $workDir -Force
    Set-Content -LiteralPath (Join-Path $workDir 'app.py') -Encoding Ascii -Value $Program
    [System.IO.File]::WriteAllBytes((Join-Path $workDir 'requirements.txt'), $RequirementsBytes)
    if ($BlockedName) { New-Item -ItemType Directory -Force -Path (Join-Path $workDir $BlockedName) | Out-Null }
    $launch = @('@echo off')
    foreach ($k in $clearVars) { $launch += ('set "' + $k + '="') }
    if ($SetLine) { $launch += $SetLine }
    $launch += 'call run_setup.bat > ~req_file_console.log 2>&1 < nul'
    $launch += 'exit /b %ERRORLEVEL%'
    Set-Content -LiteralPath (Join-Path $workDir '~req_file_launch.cmd') -Value $launch -Encoding Ascii

    $saved = @{}
    foreach ($k in $clearVars) {
        $saved[$k] = [Environment]::GetEnvironmentVariable($k)
        if (Test-Path -LiteralPath ('Env:' + $k)) { Remove-Item -LiteralPath ('Env:' + $k) }
    }
    $hadLane = [Environment]::GetEnvironmentVariable('HP_CI_LANE')
    if (-not $hadLane) { [Environment]::SetEnvironmentVariable('HP_CI_LANE', 'test') }
    $timedOut = $false
    $exitCode = -1
    $sw = [System.Diagnostics.Stopwatch]::StartNew()
    try {
        $p = Start-Process -FilePath 'cmd.exe' -ArgumentList @('/c', 'call ~req_file_launch.cmd') -WorkingDirectory $workDir -NoNewWindow -PassThru
        $null = $p.Handle   # keeps ExitCode readable after WaitForExit(ms)
        if (-not $p.WaitForExit(15 * 60 * 1000)) {
            $timedOut = $true
            & taskkill.exe /F /T /PID $p.Id 2>&1 | Out-Null
            $null = $p.WaitForExit(30000)
        } else {
            $exitCode = $p.ExitCode
        }
    } finally {
        $sw.Stop()
        foreach ($k in $clearVars) {
            if ($null -ne $saved[$k]) { [Environment]::SetEnvironmentVariable($k, $saved[$k]) }
        }
        if (-not $hadLane) { [Environment]::SetEnvironmentVariable('HP_CI_LANE', $null) }
    }

    # Read as UTF-8: a UTF-16 file or an ANSI letter shows as U+FFFD.
    $reqPath = Join-Path $workDir 'requirements.txt'
    $requirements = ''
    if (Test-Path -LiteralPath $reqPath) { $requirements = [System.Text.Encoding]::UTF8.GetString([System.IO.File]::ReadAllBytes($reqPath)) }
    $backup = 'missing'
    $backupPath = Join-Path $workDir 'requirements.original.txt'
    if (Test-Path -LiteralPath $backupPath -PathType Leaf) {
        $backup = 'changed'
        if ([Convert]::ToBase64String([System.IO.File]::ReadAllBytes($backupPath)) -ceq [Convert]::ToBase64String($RequirementsBytes)) { $backup = 'as-was' }
    }
    $statusState = ''
    $statusPath = Join-Path $workDir '~bootstrap.status.json'
    if (Test-Path -LiteralPath $statusPath) {
        try { $statusState = [string]((Get-Content -LiteralPath $statusPath -Raw -Encoding ASCII | ConvertFrom-Json).state) } catch { $statusState = 'unparseable' }
    }
    $runOut = Read-Text (Join-Path $workDir '~run.out.txt')
    $problems = @(Get-ReqFileProblems -Requirements $requirements -Lines $Lines -Console (Read-Text (Join-Path $workDir '~req_file_console.log')) -Told $Told -SetupText (Read-Text (Join-Path $workDir '~setup.log')) -RunOut $runOut -StatusState $statusState -ExitCode $exitCode -TimedOut $timedOut -Backup $backup -WantBackup $WantBackup)
    return @{
        pass = ($problems.Count -eq 0)
        details = [ordered]@{
            problems = @($problems); requirements = (($requirements -replace '\r?\n', ' / ') -replace '[^\x20-\x7E]', '?')
            runOut = (($runOut.Trim() -replace '\r?\n', ' / ') -replace '[^\x20-\x7E]', '?')
            original = $backup; statusState = $statusState; exitCode = $exitCode; timedOut = $timedOut; durationSec = [int]$sw.Elapsed.TotalSeconds
        }
    }
}

if (-not (Test-Path $batchPath)) {
    Write-NdjsonRow ([ordered]@{
        id = 'self.reqfile.utf16'; req = 'REQ-005.17, REQ-005.18'; pass = $false
        desc = 'requirements.txt mistakes: run_setup.bat not found'
        details = [ordered]@{ error = 'run_setup.bat not found at ' + $batchPath }
    })
    Write-NdjsonRow ([ordered]@{
        id = 'self.reqfile.ansi'; req = 'REQ-005.23, REQ-005.24, REQ-005.25'; pass = $false
        desc = 'requirements.txt mistakes: run_setup.bat not found'
        details = [ordered]@{ error = 'run_setup.bat not found at ' + $batchPath }
    })
    Write-NdjsonRow ([ordered]@{
        id = 'self.reqfile.names'; req = 'REQ-005.19, REQ-005.20'; pass = $false
        desc = 'requirements.txt mistakes: run_setup.bat not found'
        details = [ordered]@{ error = 'run_setup.bat not found at ' + $batchPath }
    })
    Write-NdjsonRow ([ordered]@{
        id = 'self.reqfile.nohelper'; req = 'REQ-005.22'; pass = $false
        desc = 'requirements.txt mistakes: run_setup.bat not found'
        details = [ordered]@{ error = 'run_setup.bat not found at ' + $batchPath }
    })
    Write-NdjsonRow ([ordered]@{
        id = 'self.reqfile.helperfails'; req = 'REQ-005.22'; pass = $false
        desc = 'requirements.txt mistakes: run_setup.bat not found'
        details = [ordered]@{ error = 'run_setup.bat not found at ' + $batchPath }
    })
    exit 1
}

# The bytes Windows PowerShell writes for "pip freeze > requirements.txt": the mark FF FE, two bytes a character, CRLF.
$utf16 = [System.Text.Encoding]::Unicode.GetPreamble() + [System.Text.Encoding]::Unicode.GetBytes("six==1.16.0`r`n")
$a = Invoke-ReqFileRun -Folder '~selftest_reqfile_utf16' -RequirementsBytes $utf16 -Program @(
    'import colorama', 'import six', '', 'print("REQ_FILE_OK six", six.__version__, bool(colorama.__version__))'
) -Lines 'six==1.16.0|colorama' -Told 'requirements.txt was saved as UTF-16|Setup saved it again as UTF-8, with the same lines|Out-File -Encoding ascii requirements.txt'
Write-NdjsonRow ([ordered]@{
    id = 'self.reqfile.utf16'; req = 'REQ-005.17, REQ-005.18'; pass = [bool]$a.pass
    desc = 'README REQ-005.17 and .18: a requirements.txt saved as UTF-16 is saved again as UTF-8 with its lines, the window says so, and the version it pins is the one the EXE runs with'
    details = $a.details
})

# The bytes Notepad wrote as "ANSI" on a Western Windows (cp1252): one byte a letter, 0x96 for a long dash.
$e9 = [char]0x00E9
$e8 = [char]0x00E8
$ansi = [System.Text.Encoding]::GetEncoding(28591).GetBytes("# d${e9}pendances $([char]0x0096) mon programme`r`nsix==1.16.0  # derni${e8}re version test${e9}e`r`n")
$f = Invoke-ReqFileRun -Folder '~selftest_reqfile_ansi' -RequirementsBytes $ansi -Program @(
    'import colorama', 'import six', '', 'print("REQ_FILE_OK six", six.__version__, bool(colorama.__version__))'
) -Lines "# d${e9}pendances $([char]0x2013) mon programme|six==1.16.0  # derni${e8}re version test${e9}e|colorama" -Told 'requirements.txt was saved in the Windows (ANSI) encoding|Setup saved it again as UTF-8, with the same lines|kept as requirements.original.txt'
Write-NdjsonRow ([ordered]@{
    id = 'self.reqfile.ansi'; req = 'REQ-005.23, REQ-005.24, REQ-005.25'; pass = [bool]$f.pass
    desc = 'README REQ-005.23 to .25: a requirements.txt with an accented comment in the Windows ANSI encoding is saved again as UTF-8, its pin is the one the EXE runs with, and the file as it was is kept'
    details = $f.details
})

$names = [System.Text.Encoding]::ASCII.GetBytes("six==1.16.0`r`nos`r`ntkinter`r`ndatetime`r`n")
$b = Invoke-ReqFileRun -Folder '~selftest_reqfile_names' -RequirementsBytes $names -Program @(
    'import datetime', 'import os', 'import six', '', 'print("REQ_FILE_OK six", six.__version__, os.sep, datetime.date(2026, 1, 1))'
) -Lines 'six==1.16.0|# os|# tkinter|# datetime' -Told 'name parts of Python itself, not packages: os (line 2), tkinter (line 3), datetime (line 4)|There is nothing to install for them|Setup put a # in front of them'
Write-NdjsonRow ([ordered]@{
    id = 'self.reqfile.names'; req = 'REQ-005.19, REQ-005.20'; pass = [bool]$b.pass
    desc = 'README REQ-005.19 and .20: os, tkinter and datetime in requirements.txt no longer stop the install of the package beside them, and the window names those lines and says why'
    details = $b.details
})

$plain = [System.Text.Encoding]::ASCII.GetBytes("six==1.16.0`r`n")
$c = Invoke-ReqFileRun -Folder '~selftest_reqfile_nohelper' -RequirementsBytes $plain -SetLine 'set "HP_TEST_FORCE_EMIT_FAIL=HP_REQ_FILE_CHECK"' -Program @(
    'import six', '', 'print("REQ_FILE_OK six", six.__version__)'
) -Lines 'six==1.16.0' -Told 'Could not check requirements.txt for a UTF-16 encoding' -WantBackup 'missing'
Write-NdjsonRow ([ordered]@{
    id = 'self.reqfile.nohelper'; req = 'REQ-005.22'; pass = [bool]$c.pass
    desc = 'README REQ-005.22: when the check of requirements.txt cannot be written, the window says so and the run goes on with the file as it is'
    details = $c.details
})

# datetime is a line the check wants to change, and one that still installs (as Zope's DateTime) when the check cannot.
$kept = [System.Text.Encoding]::ASCII.GetBytes("six==1.16.0`r`ndatetime`r`n")
$e = Invoke-ReqFileRun -Folder '~selftest_reqfile_helperfails' -RequirementsBytes $kept -BlockedName '~req_file_check.tmp' -Program @(
    'import six', '', 'print("REQ_FILE_OK six", six.__version__)'
) -Lines 'six==1.16.0|datetime' -Told 'Could not check requirements.txt for a UTF-16 encoding' -WantBackup 'missing'
Write-NdjsonRow ([ordered]@{
    id = 'self.reqfile.helperfails'; req = 'REQ-005.22'; pass = [bool]$e.pass
    desc = 'README REQ-005.22: when the check of requirements.txt stops with an error, the window says so and the run goes on with every line of the file as it was'
    details = $e.details
})
if (-not ($a.pass -and $f.pass -and $b.pass -and $c.pass -and $e.pass)) { exit 1 }
exit 0
