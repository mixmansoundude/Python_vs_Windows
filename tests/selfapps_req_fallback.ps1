# ASCII only
# selfapps_req_fallback.ps1 - README REQ-005.26 to REQ-005.29: one bad line in requirements.txt.
#
# uv and pip install a requirements.txt as one unit, so one package that does not exist or cannot be built leaves none of
# them installed. Setup then tries the lines one at a time, each with the lines that already installed.
#
# Rows: self.reqfallback.uv (uv provider), self.reqfallback.pip (the venv provider's pip, reached by test settings that fail
# uv, conda and the embedded Python) and self.reqfallback.hashes (a file with --hash is not tried line by line). The uv and
# pip folders have a line for a package that does not exist between two real ones, and a constraint file that pins six to
# 1.16.0, so a run that installed nothing and let the repair fetch the newest six is red although the program works.
# Get-ReqFallbackProblems is a pure function over plain values, so tests/test_req_fallback_row.py runs it through a real pwsh
# on synthetic runs, one red case for each rule.
#
# Lane: contract-uv only. Gating from its first run (AGENTS.md "New tests gate immediately"). Three full builds, each limited
# to 15 minutes.
# Emits: self.reqfallback.uv, self.reqfallback.pip, self.reqfallback.hashes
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
# Told: what the window must say. NotTold: what it must not say. Both are joined with a vertical bar.
function Get-ReqFallbackProblems {
    param([string]$Console, [string]$Told, [string]$NotTold, [string]$Provider, [string]$SetupText, [string]$RunOut, [string]$Six, [bool]$LockExists, [bool]$NoLock, [bool]$TryFileExists, [string]$StatusState, [string]$State, [int]$ExitCode, [bool]$TimedOut)
    $out = New-Object System.Collections.ArrayList
    if ($TimedOut) { [void]$out.Add('the bootstrap did not finish within 15 minutes'); return $out }
    if ($SetupText -notmatch [regex]::Escape('Selected Python provider: ' + $Provider)) {
        [void]$out.Add('the run did not use the provider ' + $Provider)
    }
    foreach ($words in ($Told -split '\|')) {
        if ($words -and $Console -notmatch [regex]::Escape($words)) { [void]$out.Add('the window does not say: ' + $words) }
    }
    foreach ($words in ($NotTold -split '\|')) {
        if ($words -and $Console -match [regex]::Escape($words)) { [void]$out.Add('the window says: ' + $words) }
    }
    if ($Six) {
        if ($RunOut -notmatch [regex]::Escape('REQ_FALLBACK_OK six ' + $Six)) {
            [void]$out.Add('the program did not run with six ' + $Six)
        }
        if ($SetupText -match '\[INFO\] Attempting to install: (\S+)') {
            [void]$out.Add('the warnfix repair still had to install ' + $Matches[1])
        }
    }
    if ($NoLock -and $LockExists) { [void]$out.Add('the environment was recorded as complete (~environment.lock.txt exists)') }
    if ($TryFileExists) { [void]$out.Add('the work file ~req_try.txt was left behind') }
    if ($SetupText -notmatch [regex]::Escape('EXE smokerun: exited 0 (ok)')) {
        [void]$out.Add('the verification run of the EXE did not exit 0')
    }
    if ($StatusState -ne $State) { [void]$out.Add("~bootstrap.status.json says state '$StatusState', expected $State") }
    if ($ExitCode -ne 0) { [void]$out.Add("the bootstrap exited $ExitCode, expected 0") }
    return $out
}

if ([System.Environment]::OSVersion.Platform -ne [System.PlatformID]::Win32NT) {
    Write-NdjsonRow ([ordered]@{
        id = 'self.reqfallback.uv'; req = 'REQ-005.26, REQ-005.27, REQ-005.29'; pass = $true
        desc = 'a line that cannot be installed, under uv (skipped on non-Windows)'
        details = [ordered]@{ skip = $true; reason = 'non-windows-host' }
    })
    Write-NdjsonRow ([ordered]@{
        id = 'self.reqfallback.pip'; req = 'REQ-005.26, REQ-005.27'; pass = $true
        desc = 'a line that cannot be installed, under pip (skipped on non-Windows)'
        details = [ordered]@{ skip = $true; reason = 'non-windows-host' }
    })
    Write-NdjsonRow ([ordered]@{
        id = 'self.reqfallback.hashes'; req = 'REQ-005.28'; pass = $true
        desc = 'a requirements.txt with --hash is not tried line by line (skipped on non-Windows)'
        details = [ordered]@{ skip = $true; reason = 'non-windows-host' }
    })
    exit 0
}

$batchPath = Join-Path $repo 'run_setup.bat'

# Every skip hook and test override a leaked environment could carry is cleared, in this process and again in the launched
# shell, as tests/selfapps_realworld_programs.ps1 does. HP_CI_LANE stays: it resolves the optional prompts without a keyboard.
$clearVars = @(
    'HP_SKIP_ENTRY_SMOKE', 'HP_SKIP_EXE_SMOKERUN', 'HP_SKIP_PEP723_WRITEBACK', 'HP_SKIP_AUTOPEP_DISCOVERY',
    'HP_SKIP_PIPREQS', 'HP_FORCE_CONDA_ONLY', 'PVW_PROVIDER', 'HP_DISABLE_HEURISTICS', 'HP_CI_SKIP_ENV', 'HP_OFFLINE_MODE'
)

function Read-Text {
    param([string]$Path)
    if (Test-Path -LiteralPath $Path) { return (Get-Content -LiteralPath $Path -Raw -Encoding ASCII) }
    return ''
}

# One default bootstrap of a new folder with these files. Returns what the judge and the row need.
function Invoke-ReqFallbackRun {
    param([string]$Folder, [string[]]$Program, [string[]]$Requirements, [string[]]$Limits = @(), [string[]]$SetLines = @(),
          [string]$Told, [string]$NotTold = '', [string]$Provider, [string]$Six = '', [bool]$NoLock = $false, [string]$State = 'ok', [switch]$OwnPublic)
    $workDir = Join-Path $here $Folder
    if (Test-Path $workDir) { Remove-Item -Recurse -Force $workDir }
    New-Item -ItemType Directory -Force -Path $workDir | Out-Null
    Copy-Item -Path $batchPath -Destination $workDir -Force
    Set-Content -LiteralPath (Join-Path $workDir 'app.py') -Encoding Ascii -Value $Program
    Set-Content -LiteralPath (Join-Path $workDir 'requirements.txt') -Encoding Ascii -Value $Requirements
    if ($Limits.Count) { Set-Content -LiteralPath (Join-Path $workDir 'limits.txt') -Encoding Ascii -Value $Limits }
    $launch = @('@echo off')
    foreach ($k in $clearVars) { $launch += ('set "' + $k + '="') }
    # A Miniconda that an earlier scenario left in the shared Public folder must not answer for this one.
    if ($OwnPublic) {
        $public = Join-Path $here ($Folder + '_public')
        if (Test-Path $public) { Remove-Item -Recurse -Force $public }
        New-Item -ItemType Directory -Force -Path $public | Out-Null
        $launch += ('set "PUBLIC=' + $public + '"')
    }
    foreach ($line in $SetLines) { $launch += $line }
    $launch += 'call run_setup.bat > ~req_fallback_console.log 2>&1 < nul'
    $launch += 'exit /b %ERRORLEVEL%'
    Set-Content -LiteralPath (Join-Path $workDir '~req_fallback_launch.cmd') -Value $launch -Encoding Ascii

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
        $p = Start-Process -FilePath 'cmd.exe' -ArgumentList @('/c', 'call ~req_fallback_launch.cmd') -WorkingDirectory $workDir -NoNewWindow -PassThru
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

    $statusState = ''
    $statusPath = Join-Path $workDir '~bootstrap.status.json'
    if (Test-Path -LiteralPath $statusPath) {
        try { $statusState = [string]((Get-Content -LiteralPath $statusPath -Raw -Encoding ASCII | ConvertFrom-Json).state) } catch { $statusState = 'unparseable' }
    }
    $runOut = Read-Text (Join-Path $workDir '~run.out.txt')
    $setup = Read-Text (Join-Path $workDir '~setup.log')
    $console = Read-Text (Join-Path $workDir '~req_fallback_console.log')
    $problems = @(Get-ReqFallbackProblems -Console $console -Told $Told -NotTold $NotTold -Provider $Provider -SetupText $setup -RunOut $runOut -Six $Six `
        -LockExists (Test-Path -LiteralPath (Join-Path $workDir '~environment.lock.txt')) -NoLock $NoLock `
        -TryFileExists (Test-Path -LiteralPath (Join-Path $workDir '~req_try.txt')) -StatusState $statusState -State $State -ExitCode $exitCode -TimedOut $timedOut)
    return @{
        pass = ($problems.Count -eq 0)
        details = [ordered]@{
            problems = @($problems)
            runOut = (($runOut.Trim() -replace '\r?\n', ' / ') -replace '[^\x20-\x7E]', '?')
            statusState = $statusState; exitCode = $exitCode; timedOut = $timedOut; durationSec = [int]$sw.Elapsed.TotalSeconds
        }
    }
}

if (-not (Test-Path $batchPath)) {
    Write-NdjsonRow ([ordered]@{
        id = 'self.reqfallback.uv'; req = 'REQ-005.26, REQ-005.27, REQ-005.29'; pass = $false
        desc = 'requirements.txt fallback: run_setup.bat not found'
        details = [ordered]@{ error = 'run_setup.bat not found at ' + $batchPath }
    })
    Write-NdjsonRow ([ordered]@{
        id = 'self.reqfallback.pip'; req = 'REQ-005.26, REQ-005.27'; pass = $false
        desc = 'requirements.txt fallback: run_setup.bat not found'
        details = [ordered]@{ error = 'run_setup.bat not found at ' + $batchPath }
    })
    Write-NdjsonRow ([ordered]@{
        id = 'self.reqfallback.hashes'; req = 'REQ-005.28'; pass = $false
        desc = 'requirements.txt fallback: run_setup.bat not found'
        details = [ordered]@{ error = 'run_setup.bat not found at ' + $batchPath }
    })
    exit 1
}

$program = @(
    'import colorama', 'import six', '', 'print("REQ_FALLBACK_OK six", six.__version__, bool(colorama.__version__))'
)
# The second line names no package on PyPI, so neither uv nor pip can install the list as it is.
$bad = @('-c limits.txt', 'six', 'pvw-no-such-package-xq7==1.0', 'colorama')
$limits = @('six==1.16.0')
$told = 'so setup tries its lines one at a time|Not installed: line 3 of requirements.txt: pvw-no-such-package-xq7==1.0|The other lines of requirements.txt were installed'

$a = Invoke-ReqFallbackRun -Folder '~selftest_reqfallback_uv' -Program $program -Requirements $bad -Limits $limits -Told $told -Provider 'UV' -Six '1.16.0' -NoLock $true
Write-NdjsonRow ([ordered]@{
    id = 'self.reqfallback.uv'; req = 'REQ-005.26, REQ-005.27, REQ-005.29'; pass = [bool]$a.pass
    desc = 'README REQ-005.26, .27 and .29: under uv, one package that does not exist no longer stops the install of the other lines, the window names the line, and the environment is not recorded as complete'
    details = $a.details
})

$b = Invoke-ReqFallbackRun -Folder '~selftest_reqfallback_pip' -Program $program -Requirements $bad -Limits $limits -Told $told -Provider 'Local venv' -Six '1.16.0' -State 'venv_env' -OwnPublic -SetLines @(
    'set "HP_TEST_FORCE_UV_FAIL=1"', 'set "HP_TEST_FORCE_CONDA_FAIL=1"', 'set "HP_TEST_FORCE_EMBED_FAIL=1"',
    'set "HP_MINICONDA_URL=https://miniconda-test-fail.invalid/Miniconda3.exe"'
)
Write-NdjsonRow ([ordered]@{
    id = 'self.reqfallback.pip'; req = 'REQ-005.26, REQ-005.27'; pass = [bool]$b.pass
    desc = 'README REQ-005.26 and .27: under the venv provider, pip installs the other lines of requirements.txt and the window names the line that did not install'
    details = $b.details
})

# A hash that matches nothing: the install fails, and a try without the other hashes would install what the file forbids.
$hashed = @('six==1.16.0 --hash=sha256:0000000000000000000000000000000000000000000000000000000000000000')
$c = Invoke-ReqFallbackRun -Folder '~selftest_reqfallback_hashes' -Program @(
    'import six', '', 'print("REQ_FALLBACK_OK six", six.__version__)'
) -Requirements $hashed -Told 'requirements.txt uses --hash checks, so setup does not try its lines one at a time' -NotTold 'Not installed: line' -Provider 'UV'
Write-NdjsonRow ([ordered]@{
    id = 'self.reqfallback.hashes'; req = 'REQ-005.28'; pass = [bool]$c.pass
    desc = 'README REQ-005.28: a requirements.txt that uses --hash is not tried one line at a time, and the window says so'
    details = $c.details
})
if (-not ($a.pass -and $b.pass -and $c.pass)) { exit 1 }
exit 0
