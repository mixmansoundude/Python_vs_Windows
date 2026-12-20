# ASCII only
# selfapps_warnfix_pypi_name.ps1 - README REQ-005.9: the warnfix repair installs a missing module under the name of the
# index the provider installs from.
#
# Found by the real-world program ascii_art_opencv (Item 136, PR #566, run 50218579852): its requirements.txt pins
# opencv-python 4.3.0.36, which has no wheel for a current Python, so the uv install of requirements.txt fails and the
# warnfix repair is what has to install cv2. tools/parse_warn.py translated cv2 to "opencv", the conda-forge name, and the uv
# branch asked PyPI for "opencv", which does not exist there (PyPI's name is opencv-python). The repair failed, the EXE was
# rebuilt without cv2 and its verification run stopped on "No module named 'cv2'".
#
# Row: self.warnfix.pypi_name. One default bootstrap of a two-line program (import cv2, print its version) whose
# requirements.txt carries that same old pin. It first proves its precondition (the pinned install failed, so the repair
# and not the requirements install is what had to supply cv2; without it the row could pass on a run that never reached
# the repair), then requires the repair to ask for opencv-python and install it, never to ask for opencv, the EXE's own
# verification run to exit 0 with the program's line in ~run.out.txt, and the bootstrap to end with state ok and exit 0.
# Get-WarnfixPypiProblems is a pure function over plain values, so tests/test_warnfix_pypi_row.py runs it through a real
# pwsh on synthetic runs, one red case for each rule.
#
# Lane: contract-uv only (uv provider, the lane with the most wall-clock headroom). Gating from its first run (AGENTS.md
# "New tests gate immediately"). One full build, limited to 15 minutes.
# Emits: self.warnfix.pypi_name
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
function Get-WarnfixPypiProblems {
    param([string]$SetupText, [string]$RunOut, [string]$StatusState, [int]$ExitCode, [bool]$TimedOut)
    $out = New-Object System.Collections.ArrayList
    if ($TimedOut) { [void]$out.Add('the bootstrap did not finish within 15 minutes'); return $out }
    if ($SetupText -notmatch [regex]::Escape('[WARN] uv pip install -r requirements.txt failed')) {
        [void]$out.Add('precondition: the pinned install of requirements.txt did not fail, so the run never needed the repair')
    }
    if ($SetupText -notmatch '\[INFO\] Attempting to install: opencv-python\r?\n') {
        [void]$out.Add('the repair did not ask for opencv-python')
    }
    if ($SetupText -notmatch '\[INFO\] Installed: opencv-python\r?\n') {
        [void]$out.Add('the repair did not install opencv-python')
    }
    if ($SetupText -match '\[INFO\] Attempting to install: opencv\r?\n') {
        [void]$out.Add('the repair asked a PyPI provider for opencv, the conda-forge name')
    }
    if ($SetupText -notmatch [regex]::Escape('EXE smokerun: exited 0 (ok)')) {
        [void]$out.Add('the verification run of the EXE did not exit 0')
    }
    if ($RunOut -notmatch 'WARNFIX_PYPI_OK') {
        [void]$out.Add('the program line WARNFIX_PYPI_OK is not in ~run.out.txt')
    }
    if ($StatusState -ne 'ok') { [void]$out.Add("~bootstrap.status.json says state '$StatusState', expected ok") }
    if ($ExitCode -ne 0) { [void]$out.Add("the bootstrap exited $ExitCode, expected 0") }
    return $out
}

if ([System.Environment]::OSVersion.Platform -ne [System.PlatformID]::Win32NT) {
    Write-NdjsonRow ([ordered]@{
        id = 'self.warnfix.pypi_name'; req = 'REQ-005.9'; pass = $true
        desc = 'the warnfix repair installs cv2 as opencv-python under uv (skipped on non-Windows)'
        details = [ordered]@{ skip = $true; reason = 'non-windows-host' }
    })
    exit 0
}

$batchPath = Join-Path $repo 'run_setup.bat'
if (-not (Test-Path $batchPath)) {
    Write-NdjsonRow ([ordered]@{
        id = 'self.warnfix.pypi_name'; req = 'REQ-005.9'; pass = $false
        desc = 'warnfix PyPI name: run_setup.bat not found'
        details = [ordered]@{ error = 'run_setup.bat not found at ' + $batchPath }
    })
    exit 1
}

$workDir = Join-Path $here '~selftest_warnfix_pypi'
if (Test-Path $workDir) { Remove-Item -Recurse -Force $workDir }
New-Item -ItemType Directory -Force -Path $workDir | Out-Null
Copy-Item -Path $batchPath -Destination $workDir -Force
Set-Content -LiteralPath (Join-Path $workDir 'app.py') -Value @('import cv2', '', 'print("WARNFIX_PYPI_OK", cv2.__version__)') -Encoding Ascii
# The pin of the real-world program: no wheel for any Python after 3.8, so the requirements install fails on every lane.
Set-Content -LiteralPath (Join-Path $workDir 'requirements.txt') -Value 'opencv-python==4.3.0.36' -Encoding Ascii

# Every skip hook and test override a leaked environment could carry is cleared, in this process and again in the launched
# shell, as tests/selfapps_realworld_programs.ps1 does. HP_CI_LANE stays: it resolves the optional prompts without a keyboard.
$clearVars = @(
    'HP_SKIP_ENTRY_SMOKE', 'HP_SKIP_EXE_SMOKERUN', 'HP_SKIP_PEP723_WRITEBACK', 'HP_SKIP_AUTOPEP_DISCOVERY',
    'HP_SKIP_PIPREQS', 'HP_FORCE_CONDA_ONLY', 'PVW_PROVIDER', 'HP_DISABLE_HEURISTICS', 'HP_CI_SKIP_ENV'
)
$lines = @('@echo off')
foreach ($k in $clearVars) { $lines += ('set "' + $k + '="') }
$lines += 'call run_setup.bat > ~warnfix_pypi_console.log 2>&1 < nul'
$lines += 'exit /b %ERRORLEVEL%'
Set-Content -LiteralPath (Join-Path $workDir '~warnfix_pypi_launch.cmd') -Value $lines -Encoding Ascii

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
    $p = Start-Process -FilePath 'cmd.exe' -ArgumentList @('/c', 'call ~warnfix_pypi_launch.cmd') -WorkingDirectory $workDir -NoNewWindow -PassThru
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

function Read-Text {
    param([string]$Path)
    if (Test-Path -LiteralPath $Path) { return (Get-Content -LiteralPath $Path -Raw -Encoding ASCII) }
    return ''
}
$setupText = Read-Text (Join-Path $workDir '~setup.log')
$runOut = Read-Text (Join-Path $workDir '~run.out.txt')
$statusState = ''
$statusPath = Join-Path $workDir '~bootstrap.status.json'
if (Test-Path -LiteralPath $statusPath) {
    try { $statusState = [string]((Get-Content -LiteralPath $statusPath -Raw -Encoding ASCII | ConvertFrom-Json).state) } catch { $statusState = 'unparseable' }
}
$problems = @(Get-WarnfixPypiProblems -SetupText $setupText -RunOut $runOut -StatusState $statusState -ExitCode $exitCode -TimedOut $timedOut)
$asked = @([regex]::Matches($setupText, '\[INFO\] Attempting to install: (\S+)') | ForEach-Object { $_.Groups[1].Value })
$runErrTail = ((Read-Text (Join-Path $workDir '~run.err.txt')).Trim() -split "`r?`n" | Select-Object -Last 3) -join ' | '

Write-NdjsonRow ([ordered]@{
    id = 'self.warnfix.pypi_name'; req = 'REQ-005.9'; pass = ($problems.Count -eq 0)
    desc = 'README REQ-005.9: under uv the warnfix repair installs cv2 as opencv-python (PyPI), not opencv (conda-forge), and the rebuilt EXE runs'
    details = [ordered]@{
        problems = @($problems); asked = $asked; statusState = $statusState; exitCode = $exitCode; timedOut = $timedOut
        durationSec = [int]$sw.Elapsed.TotalSeconds; runErrTail = ($runErrTail -replace '[^\x20-\x7E]', '?')
    }
})
if ($problems.Count -ne 0) { exit 1 }
exit 0
