# ASCII only
# selfapps_conda_update.ps1 - the periodic conda base update (:conda_base_update), run against a stub conda.
#
# The older version of this script read the log of a real bootstrap and was wired into no lane, because a real
# "conda update -n base --all" changes conda itself and breaks the steps that follow. So the update was never checked.
# The real :conda_base_update block is cut out of run_setup.bat, wrapped in a tiny driver and run by cmd.exe against a
# stub conda.bat that records its arguments and ends with a chosen exit code. No Miniconda and no network. The real
# :log subroutine is cut out too, so each message is judged as cmd.exe prints it.
#   self.conda.base.update          - no record, or a record 31 days old: conda is updated once and the record written
#   self.conda.base.update.skip     - a first install and a fresh record: conda is not called
#   self.conda.base.update.failed   - conda ends with exit code 1: warned, no record, so the next run tries again
#   self.conda.base.update.crashed  - conda crashes (negative exit code): the same as a failure
#
# Lane: contract-uv (gating through the aggregate check). Nothing here depends on a provider.
param()
$ErrorActionPreference = 'Continue'
$here = $PSScriptRoot
$repo = Split-Path -Path $here -Parent
$nd   = Join-Path $here '~test-results.ndjson'
$ciNd = Join-Path $repo 'ci_test_results.ndjson'
if (-not (Test-Path -LiteralPath $nd))   { New-Item -ItemType File -Path $nd   -Force | Out-Null }
if (-not (Test-Path -LiteralPath $ciNd)) { New-Item -ItemType File -Path $ciNd -Force | Out-Null }

$script:AnyRowFailed = $false
function Write-NdjsonRow {
    param([hashtable]$Row)
    if ($Row.ContainsKey('pass') -and -not $Row['pass']) { $script:AnyRowFailed = $true }
    $lane = [Environment]::GetEnvironmentVariable('HP_CI_LANE')
    if ($lane -and -not $Row.ContainsKey('lane')) { $Row['lane'] = $lane }
    $json = $Row | ConvertTo-Json -Compress -Depth 8
    Add-Content -LiteralPath $nd   -Value $json -Encoding Ascii
    Add-Content -LiteralPath $ciNd -Value $json -Encoding Ascii
}

# derived requirement: tools/check_ndjson_registry.py finds a row id only as a quoted string right after the id key,
# and tests/test_req_trace.py reads the req tag the same way, so each call below spells both out in quotes.
function Write-AllRows {
    param([bool]$Pass, $Details)
    Write-NdjsonRow ([ordered]@{ id = 'self.conda.base.update'; req = 'REQ-003'; pass = $Pass; desc = 'no record or an old one: conda base is updated once and the date recorded'; details = $Details })
    Write-NdjsonRow ([ordered]@{ id = 'self.conda.base.update.skip'; req = 'REQ-003'; pass = $Pass; desc = 'a first install or a fresh record: conda base is not updated'; details = $Details })
    Write-NdjsonRow ([ordered]@{ id = 'self.conda.base.update.failed'; req = 'REQ-003'; pass = $Pass; desc = 'a failed conda base update is warned about and not recorded as done'; details = $Details })
    Write-NdjsonRow ([ordered]@{ id = 'self.conda.base.update.crashed'; req = 'REQ-003'; pass = $Pass; desc = 'a conda crash during the base update is warned about and not recorded as done'; details = $Details })
}

if ([System.Environment]::OSVersion.Platform -ne [System.PlatformID]::Win32NT) {
    Write-AllRows -Pass $true -Details ([ordered]@{ skip = $true; reason = 'non-windows-host' })
    exit 0
}

$batchPath = Join-Path $repo 'run_setup.bat'
$batLines = [System.IO.File]::ReadAllLines($batchPath)

# Lines from the line that is exactly StartLabel up to, not including, the line that is exactly EndLabel.
function Get-BatBlock {
    param([string]$StartLabel, [string]$EndLabel)
    $start = -1
    for ($i = 0; $i -lt $batLines.Length; $i++) {
        if ($batLines[$i].Trim() -eq $StartLabel) { $start = $i; break }
    }
    if ($start -lt 0) { return $null }
    $end = -1
    for ($j = $start + 1; $j -lt $batLines.Length; $j++) {
        if ($batLines[$j].Trim() -eq $EndLabel) { $end = $j; break }
    }
    if ($end -lt 0) { return $null }
    return $batLines[$start..($end - 1)]
}

$block = Get-BatBlock -StartLabel ':conda_base_update' -EndLabel ':merge_git_config'
$logBlock = Get-BatBlock -StartLabel ':log' -EndLabel ':write_runtime_txt'
if (-not $block -or -not $logBlock) {
    Write-AllRows -Pass $false -Details ([ordered]@{
        error = 'could not cut the code blocks out of run_setup.bat; the labels the harness needs moved'
        updateFound = [bool]$block
        logFound = [bool]$logBlock
    })
    exit 1
}

$work = Join-Path $here '~selftest_condaupdate'
if (Test-Path -LiteralPath $work) { Remove-Item -LiteralPath $work -Recurse -Force -ErrorAction SilentlyContinue }
New-Item -ItemType Directory -Force -Path $work | Out-Null

function Write-CrLf {
    param([string]$Path, [string[]]$Lines)
    [System.IO.File]::WriteAllText($Path, (($Lines -join "`r`n") + "`r`n"), [System.Text.Encoding]::ASCII)
}

function Read-Text {
    param([string]$Path)
    if (Test-Path -LiteralPath $Path) { return [System.IO.File]::ReadAllText($Path) }
    return ''
}

# One scenario: RecordAge is the age in days of the ~conda.lastupdate record (-1 = no record), JustInstalled is the
# first-install flag, StubExit is what the stub conda ends with.
function Invoke-Scenario {
    param([string]$Name, [int]$RecordAge, [bool]$JustInstalled, [int]$StubExit)
    $dir = Join-Path $work $Name
    New-Item -ItemType Directory -Force -Path $dir | Out-Null
    $record = Join-Path $dir '~conda.lastupdate'
    $before = ''
    if ($RecordAge -ge 0) {
        $before = [datetime]::Now.AddDays(-$RecordAge).ToString('yyyy-MM-ddTHH:mm:ss')
        [System.IO.File]::WriteAllText($record, $before, [System.Text.Encoding]::ASCII)
    }
    Write-CrLf -Path (Join-Path $dir '~conda_stub.bat') -Lines @(
        '@echo off',
        'echo %*>>"%~dp0~stub_calls.txt"',
        ('exit /b ' + $StubExit)
    )
    $first = ''
    if ($JustInstalled) { $first = '1' }
    Write-CrLf -Path (Join-Path $dir '~driver.bat') -Lines (@(
        '@echo off',
        'setlocal',
        ('set "LOG=' + (Join-Path $dir '~driver.log') + '"'),
        ('set "CONDA_BAT=' + (Join-Path $dir '~conda_stub.bat') + '"'),
        ('set "MINICONDA_ROOT=' + $dir + '"'),
        ('set "TEMP=' + $dir + '"'),
        'set "HP_ENV_MODE=conda"',
        'set "HP_TEST_CONDA_UPDATE="',
        ('set "HP_CONDA_JUST_INSTALLED=' + $first + '"'),
        'call :conda_base_update',
        'echo returned>"%~dp0~driver_done.txt"',
        'exit /b 0'
    ) + $block + $logBlock)
    Push-Location -LiteralPath $dir
    try { $console = ($null | & cmd.exe /d /c '~driver.bat' 2>&1 | Out-String) } finally { Pop-Location }
    $calls = @((Read-Text (Join-Path $dir '~stub_calls.txt')) -split "`r?`n" | Where-Object { $_.Trim() })
    $log = Read-Text (Join-Path $dir '~driver.log')
    $after = (Read-Text $record).Trim()
    # Every file the run may leave in its folder. Anything else is a stray one, as a redirect inside a message writes.
    $expected = @('~conda.lastupdate', '~conda_stub.bat', '~stub_calls.txt', '~driver.bat', '~driver.log', '~driver_done.txt', '~conda.update.done')
    $stray = @(Get-ChildItem -LiteralPath $dir -Force | Where-Object { $expected -notcontains $_.Name } | ForEach-Object { $_.Name })
    $runningLine = 'Conda base update: running \([^\r\n]*30 days[^\r\n]*no record\)\.'
    $recentLine = 'Conda base update: skipped \(last update [^\r\n]*30 days ago\)\.'
    return [ordered]@{
        returned = (Test-Path -LiteralPath (Join-Path $dir '~driver_done.txt'))
        calls = $calls.Count
        args = ($calls -join ' | ').Trim()
        recordWritten = ($after -ne '' -and $after -ne $before)
        complete = [bool]($log -match 'Conda base update complete\.')
        warned = [bool]($log -match '\[WARN\] Conda base update failed; continuing\.')
        skippedFirst = [bool]($log -match 'Conda base update: skipped \(first install\)')
        runningShown = [bool]($console -match $runningLine -and $log -match $runningLine)
        skippedRecent = [bool]($console -match $recentLine -and $log -match $recentLine)
        stray = ($stray -join ', ')
        console = $console.Trim()
    }
}

$norecord = Invoke-Scenario -Name 'norecord' -RecordAge -1 -JustInstalled $false -StubExit 0
$stale = Invoke-Scenario -Name 'stale' -RecordAge 31 -JustInstalled $false -StubExit 0
$first = Invoke-Scenario -Name 'first' -RecordAge -1 -JustInstalled $true -StubExit 0
$recent = Invoke-Scenario -Name 'recent' -RecordAge 1 -JustInstalled $false -StubExit 0
$failed = Invoke-Scenario -Name 'failed' -RecordAge 31 -JustInstalled $false -StubExit 1
$crashed = Invoke-Scenario -Name 'crashed' -RecordAge 31 -JustInstalled $false -StubExit -1073741819

function Test-Updated {
    param($S)
    return ($S.returned -and $S.calls -eq 1 -and $S.args -eq 'update -n base --all --override-channels -c conda-forge -y' -and
        $S.recordWritten -and $S.complete -and -not $S.warned -and $S.runningShown -and $S.stray -eq '')
}

function Test-NotRecorded {
    param($S)
    return ($S.returned -and $S.calls -eq 1 -and -not $S.recordWritten -and $S.warned -and -not $S.complete)
}

Write-NdjsonRow ([ordered]@{ id = 'self.conda.base.update'; req = 'REQ-003'; pass = ((Test-Updated $norecord) -and (Test-Updated $stale)); desc = 'no record or an old one: conda base is updated once and the date recorded'; details = [ordered]@{ norecord = $norecord; stale = $stale } })
$skipPass = $first.returned -and $first.calls -eq 0 -and $first.skippedFirst -and $first.recordWritten -and $recent.returned -and $recent.calls -eq 0 -and $recent.skippedRecent -and -not $recent.recordWritten -and $first.stray -eq '' -and $recent.stray -eq ''
Write-NdjsonRow ([ordered]@{ id = 'self.conda.base.update.skip'; req = 'REQ-003'; pass = [bool]$skipPass; desc = 'a first install or a fresh record: conda base is not updated'; details = [ordered]@{ first = $first; recent = $recent } })
Write-NdjsonRow ([ordered]@{ id = 'self.conda.base.update.failed'; req = 'REQ-003'; pass = [bool](Test-NotRecorded $failed); desc = 'a failed conda base update is warned about and not recorded as done'; details = $failed })
Write-NdjsonRow ([ordered]@{ id = 'self.conda.base.update.crashed'; req = 'REQ-003'; pass = [bool](Test-NotRecorded $crashed); desc = 'a conda crash during the base update is warned about and not recorded as done'; details = $crashed })

if ($script:AnyRowFailed) { exit 1 }
exit 0
