# ASCII only
# selfapps_scan_names.ps1 - README REQ-005.15 and REQ-005.16: the dependency scan lists a package under the name it is
# installed by, not under the name it is imported by.
#
# Found by the real-world program mail_merge_letters (PR #604, run 52018457605): it imports docx, which is in the package
# python-docx. pipreqs wrote docx~=0.2.4 and autopep723 wrote docx, PyPI's package docx is an old Python 2 one, and the
# program stopped on its first import. pptx is the other half: only autopep723 lists it, and PyPI has no package pptx, so
# that one line fails the whole dependency install.
#
# Row: self.scan.names. One default bootstrap, with no requirements.txt, of a program that writes a Word file and a
# PowerPoint file and reads both back. It requires requirements.txt to list python-docx and python-pptx and neither import
# name, the first install to succeed with nothing left for the warnfix repair, both window lines that name the package and
# the pip command, the EXE's own verification run to exit 0 with the program's line in ~run.out.txt, and the bootstrap to
# end with state ok and exit 0.
# Get-ScanNamesProblems is a pure function over plain values, so tests/test_scan_names_row.py runs it through a real pwsh
# on synthetic runs, one red case for each rule.
#
# Row: self.scan.names.nohelper. The same program twice more, each time with one of the two helpers that could not be written
# (HP_TEST_FORCE_EMIT_FAIL): both scans stay as pipreqs and autopep723 wrote them, the window names no package, and the
# bootstrap still ends with state ok and exit 0. Judge: Get-NoHelperProblems.
#
# Lane: contract-uv only (uv provider, where both scanners run). Gating from its first run (AGENTS.md "New tests gate
# immediately"). Three full builds, each limited to 15 minutes.
# Emits: self.scan.names, self.scan.names.nohelper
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
function Get-ScanNamesProblems {
    param([string]$Requirements, [string]$SetupText, [string]$Console, [string]$RunOut, [string]$StatusState, [int]$ExitCode, [bool]$TimedOut)
    $out = New-Object System.Collections.ArrayList
    if ($TimedOut) { [void]$out.Add('the bootstrap did not finish within 15 minutes'); return $out }
    foreach ($pair in @(@('docx', 'python-docx'), @('pptx', 'python-pptx'))) {
        if ($Requirements -notmatch ('(?m)^' + $pair[1] + '(?![A-Za-z0-9._-])')) {
            [void]$out.Add('requirements.txt does not list ' + $pair[1])
        }
        if ($Requirements -match ('(?m)^' + $pair[0] + '(?![A-Za-z0-9._-])')) {
            [void]$out.Add('requirements.txt lists the import name ' + $pair[0])
        }
        $told = 'Your program imports ' + $pair[0] + ', which is in the package ' + $pair[1] + '. To run it without this setup: pip install ' + $pair[1]
        if ($Console -notmatch [regex]::Escape($told)) { [void]$out.Add('the window does not say that ' + $pair[0] + ' is in ' + $pair[1]) }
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
    if ($RunOut -notmatch 'SCAN_NAMES_OK') {
        [void]$out.Add('the program line SCAN_NAMES_OK is not in ~run.out.txt')
    }
    if ($StatusState -ne 'ok') { [void]$out.Add("~bootstrap.status.json says state '$StatusState', expected ok") }
    if ($ExitCode -ne 0) { [void]$out.Add("the bootstrap exited $ExitCode, expected 0") }
    return $out
}

# One run with a helper that could not be written: the scans are untouched and the setup goes on.
function Get-NoHelperProblems {
    param([string]$Helper, [string]$PipreqsScan, [string]$AutopepScan, [string]$SetupText, [string]$StatusState, [int]$ExitCode, [bool]$TimedOut)
    $out = New-Object System.Collections.ArrayList
    if ($TimedOut) { [void]$out.Add($Helper + ': the bootstrap did not finish within 15 minutes'); return $out }
    if ($SetupText -notmatch [regex]::Escape('HP_TEST_FORCE_EMIT_FAIL=' + $Helper)) { [void]$out.Add($Helper + ': precondition, no helper write was made to fail') }
    if ($PipreqsScan -notmatch '(?m)^docx~=') { [void]$out.Add($Helper + ': requirements.auto.txt does not hold the docx line of pipreqs') }
    foreach ($name in @('docx', 'pptx')) {
        if ($AutopepScan -notmatch ('"' + $name + '"')) { [void]$out.Add($Helper + ': the scan of autopep723 does not hold ' + $name) }
    }
    if ($SetupText -match 'which is in the package') { [void]$out.Add($Helper + ': the window names a package although nothing was corrected') }
    if ($StatusState -ne 'ok') { [void]$out.Add($Helper + ": ~bootstrap.status.json says state '$StatusState', expected ok") }
    if ($ExitCode -ne 0) { [void]$out.Add($Helper + ": the bootstrap exited $ExitCode, expected 0") }
    return $out
}

if ([System.Environment]::OSVersion.Platform -ne [System.PlatformID]::Win32NT) {
    Write-NdjsonRow ([ordered]@{
        id = 'self.scan.names'; req = 'REQ-005.15, REQ-005.16'; pass = $true
        desc = 'the dependency scan lists docx as python-docx (skipped on non-Windows)'
        details = [ordered]@{ skip = $true; reason = 'non-windows-host' }
    })
    Write-NdjsonRow ([ordered]@{
        id = 'self.scan.names.nohelper'; req = 'REQ-005'; pass = $true
        desc = 'a scan-name helper that cannot be written changes nothing (skipped on non-Windows)'
        details = [ordered]@{ skip = $true; reason = 'non-windows-host' }
    })
    exit 0
}

$batchPath = Join-Path $repo 'run_setup.bat'
if (-not (Test-Path $batchPath)) {
    Write-NdjsonRow ([ordered]@{
        id = 'self.scan.names'; req = 'REQ-005.15, REQ-005.16'; pass = $false
        desc = 'scan names: run_setup.bat not found'
        details = [ordered]@{ error = 'run_setup.bat not found at ' + $batchPath }
    })
    exit 1
}

function Read-Text {
    param([string]$Path)
    if (Test-Path -LiteralPath $Path) { return (Get-Content -LiteralPath $Path -Raw -Encoding ASCII) }
    return ''
}
# One default bootstrap of the program in a folder of its own. FailHelper names the payload whose write is made to fail.
function Invoke-ScanNamesRun {
    param([string]$Folder, [string]$FailHelper = '')
    $workDir = Join-Path $here $Folder
    if (Test-Path $workDir) { Remove-Item -Recurse -Force $workDir }
    New-Item -ItemType Directory -Force -Path $workDir | Out-Null
    Copy-Item -Path $batchPath -Destination $workDir -Force
    Set-Content -LiteralPath (Join-Path $workDir 'app.py') -Encoding Ascii -Value @(
        'from docx import Document', 'from pptx import Presentation', '',
        'letter = Document()', 'letter.add_paragraph("Dear Ada,")', 'letter.save("letter.docx")', 'Presentation().save("slides.pptx")',
        'print("SCAN_NAMES_OK", len(Document("letter.docx").paragraphs), len(Presentation("slides.pptx").slides))'
    )

    # Every skip hook and test override a leaked environment could carry is cleared, in this process and again in the launched
    # shell, as tests/selfapps_realworld_programs.ps1 does. HP_CI_LANE stays: it resolves the optional prompts without a keyboard.
    $clearVars = @(
        'HP_SKIP_ENTRY_SMOKE', 'HP_SKIP_EXE_SMOKERUN', 'HP_SKIP_PEP723_WRITEBACK', 'HP_SKIP_AUTOPEP_DISCOVERY',
        'HP_SKIP_PIPREQS', 'HP_FORCE_CONDA_ONLY', 'PVW_PROVIDER', 'HP_DISABLE_HEURISTICS', 'HP_CI_SKIP_ENV',
        'HP_TEST_FORCE_EMIT_FAIL'
    )
    $lines = @('@echo off')
    foreach ($k in $clearVars) { $lines += ('set "' + $k + '="') }
    if ($FailHelper) { $lines += ('set "HP_TEST_FORCE_EMIT_FAIL=' + $FailHelper + '"') }
    $lines += 'call run_setup.bat > ~scan_names_console.log 2>&1 < nul'
    $lines += 'exit /b %ERRORLEVEL%'
    Set-Content -LiteralPath (Join-Path $workDir '~scan_names_launch.cmd') -Value $lines -Encoding Ascii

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
        $p = Start-Process -FilePath 'cmd.exe' -ArgumentList @('/c', 'call ~scan_names_launch.cmd') -WorkingDirectory $workDir -NoNewWindow -PassThru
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

    $setupText = Read-Text (Join-Path $workDir '~setup.log')
    $consoleText = Read-Text (Join-Path $workDir '~scan_names_console.log')
    $requirements = Read-Text (Join-Path $workDir 'requirements.txt')
    $runOut = Read-Text (Join-Path $workDir '~run.out.txt')
    $statusState = ''
    $statusPath = Join-Path $workDir '~bootstrap.status.json'
    if (Test-Path -LiteralPath $statusPath) {
        try { $statusState = [string]((Get-Content -LiteralPath $statusPath -Raw -Encoding ASCII | ConvertFrom-Json).state) } catch { $statusState = 'unparseable' }
    }
    return @{
        requirements = $requirements; setupText = $setupText; consoleText = $consoleText; runOut = $runOut; statusState = $statusState
        exitCode = $exitCode; timedOut = $timedOut; durationSec = [int]$sw.Elapsed.TotalSeconds
        pipreqsScan = Read-Text (Join-Path $workDir 'requirements.auto.txt'); autopepScan = Read-Text (Join-Path $workDir '~requirements.autopep.txt')
        runErr = Read-Text (Join-Path $workDir '~run.err.txt')
    }
}

$r = Invoke-ScanNamesRun -Folder '~selftest_scan_names'
$problems = @(Get-ScanNamesProblems -Requirements $r.requirements -SetupText $r.setupText -Console $r.consoleText -RunOut $r.runOut -StatusState $r.statusState -ExitCode $r.exitCode -TimedOut $r.timedOut)
$listed = @(($r.requirements -split "`r?`n") | Where-Object { $_.Trim() })
$runErrTail = ($r.runErr.Trim() -split "`r?`n" | Select-Object -Last 3) -join ' | '
Write-NdjsonRow ([ordered]@{
    id = 'self.scan.names'; req = 'REQ-005.15, REQ-005.16'; pass = ($problems.Count -eq 0)
    desc = 'README REQ-005.15 and .16: a program that imports docx and pptx gets python-docx and python-pptx from the first install, the window says so, and the EXE runs'
    details = [ordered]@{
        problems = @($problems); requirements = $listed; statusState = $r.statusState; exitCode = $r.exitCode; timedOut = $r.timedOut
        durationSec = $r.durationSec; runErrTail = ($runErrTail -replace '[^\x20-\x7E]', '?')
    }
})

$failed = @()
$seconds = @()
foreach ($helper in @('HP_RUNTIME_MODULE_SCAN', 'HP_SCAN_PACKAGE_NAMES')) {
    $n = Invoke-ScanNamesRun -Folder ('~selftest_scan_names_' + $helper.ToLower()) -FailHelper $helper
    $failed += @(Get-NoHelperProblems -Helper $helper -PipreqsScan $n.pipreqsScan -AutopepScan $n.autopepScan -SetupText $n.setupText -StatusState $n.statusState -ExitCode $n.exitCode -TimedOut $n.timedOut)
    $seconds += $n.durationSec
}
Write-NdjsonRow ([ordered]@{
    id = 'self.scan.names.nohelper'; req = 'REQ-005'; pass = ($failed.Count -eq 0)
    desc = 'a scan-name helper that cannot be written leaves both dependency scans as they were, and the bootstrap still ends ok'
    details = [ordered]@{ problems = @($failed); durationSec = $seconds }
})
if (($problems.Count + $failed.Count) -ne 0) { exit 1 }
exit 0
