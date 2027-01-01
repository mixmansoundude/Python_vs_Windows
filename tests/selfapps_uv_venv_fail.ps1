# ASCII only
# selfapps_uv_venv_fail.ps1 -- Item 141 (README REQ-009, "Provider fallback trigger": a failed `uv venv` cascades to the next provider
# tier, which is Miniconda). The program's runtime.txt names python-3.7: uv has no Python 3.7 for Windows (it offers 3.8.2 and newer) and
# only looks at interpreters it manages, so `uv venv` fails, and so does the second try through `uv run --no-project`. The bootstrapper then
# says it falls back to conda. Until Item 141 it ran conda with no Miniconda installed, because the uv-first start skips the Miniconda
# download: conda create failed at once and the run went on to the embedded Python, which has no 3.7 either.
#
# One row (contract-uv lane, gating): one real bootstrap on the full default path, with a private PUBLIC folder so a Miniconda the runner
# may already hold is not found.
#   self.uv.venvfail.conda   Miniconda is installed into that PUBLIC, the environment is made there with Python 3.7, the built EXE runs the
#                            program under 3.7 and the run ends state ok; runtime.txt is left as it was.
# The row also requires its premise: uv ran first (the Miniconda download was skipped) and uv could not create the environment.
# Needs the network (uv, the Miniconda installer, conda-forge, PyPI). Skipped on non-Windows and under HP_FORCE_CONDA_ONLY.
param()
$ErrorActionPreference = 'Continue'
$here = $PSScriptRoot
$repo = Split-Path -Path $here -Parent
$nd     = Join-Path $here '~test-results.ndjson'
$ciNd   = Join-Path $repo 'ci_test_results.ndjson'
if (-not (Test-Path -LiteralPath $nd))   { New-Item -ItemType File -Path $nd   -Force | Out-Null }
if (-not (Test-Path -LiteralPath $ciNd)) { New-Item -ItemType File -Path $ciNd -Force | Out-Null }

$rowDesc = 'REQ-009: when uv cannot create the environment, Miniconda is installed, builds it with the requested Python and the program runs'
$runTimeoutMs = 30 * 60 * 1000

function Write-NdjsonRow {
    param([hashtable]$Row)
    $lane = [Environment]::GetEnvironmentVariable('HP_CI_LANE')
    if ($lane) { $Row['lane'] = $lane }
    $json = $Row | ConvertTo-Json -Compress -Depth 8
    Add-Content -LiteralPath $nd -Value $json -Encoding Ascii
    Add-Content -LiteralPath $ciNd -Value $json -Encoding Ascii
}

# What a run must show. Takes plain values, so tests/test_uv_venv_fail.py can run it on made-up runs.
function Get-VenvFailProblems {
    param([string]$Console, [string]$PublicWant, [string]$PublicSeen, [bool]$CondaBatExists, [string]$EnvName,
          [string]$RunOut, [string]$State, [int]$ExitCode, [string]$RuntimeTxt)
    $found = New-Object System.Collections.Generic.List[string]
    if (-not $Console.Contains('[INFO] uv-first: Miniconda download skipped.')) {
        $found.Add('premise: uv did not run first (no "Miniconda download skipped" line)')
    }
    if (-not $Console.Contains('[WARN] UV_FALLBACK reason=venv_create_failed')) {
        $found.Add('premise: uv did not fail to create the environment (no "UV_FALLBACK reason=venv_create_failed" line)')
    }
    if ($PublicSeen.TrimEnd('\') -ne $PublicWant.TrimEnd('\')) {
        $found.Add('the bootstrapper saw PUBLIC=' + $PublicSeen + ' and not the folder of this run ' + $PublicWant)
    }
    $base = $PublicWant.TrimEnd('\') + '\Documents\Miniconda3'
    if (-not $Console.ToLowerInvariant().Contains(('Installing Miniconda into "' + $base + '"').ToLowerInvariant())) {
        $found.Add('Miniconda was not installed into ' + $base + ' (no "Installing Miniconda into" line)')
    }
    if (-not $CondaBatExists) { $found.Add('no conda.bat under ' + $base) }
    if (-not $Console.Contains('[BOOT] REQ-009: Selected Python provider: Conda (Portable).')) {
        $found.Add('conda was not the selected provider')
    }
    $interp = ''
    foreach ($m in [regex]::Matches($Console, '(?m)^Interpreter: (.+?)[ \t\r]*$')) { $interp = $m.Groups[1].Value }
    $envPrefix = ($base + '\envs\' + $EnvName + '\').ToLowerInvariant()
    if (-not $interp) {
        $found.Add('no Interpreter line')
    } elseif (-not $interp.ToLowerInvariant().StartsWith($envPrefix)) {
        $found.Add('the interpreter ' + $interp + ' is not in ' + $base + '\envs\' + $EnvName)
    }
    if ($RunOut -notmatch '(?m)^VENVFAIL_APP_RAN 3\.7[ \t\r]*$') { $found.Add('the program did not run under Python 3.7') }
    if ($State -ne 'ok') { $found.Add('the status file says state ' + $State + ' and not ok') }
    if ($ExitCode -ne 0) { $found.Add('the bootstrapper ended with exit code ' + $ExitCode) }
    if ($RuntimeTxt.Trim() -ne 'python-3.7') { $found.Add('runtime.txt was changed to ' + $RuntimeTxt.Trim()) }
    return $found.ToArray()
}

function Read-Text {
    param([string]$Path)
    if (Test-Path -LiteralPath $Path) { return [string](Get-Content -LiteralPath $Path -Raw -Encoding Ascii) }
    return ''
}

function Get-EvidenceLines {
    param([string]$Text)
    $lines = @($Text -split "`r?`n" | Where-Object { $_ -match 'uv[ :]|UV_FALLBACK|Miniconda|conda |Selected Python provider|Interpreter:|[Ee]mbed|\[ERROR\]' })
    return @($lines | Select-Object -First 60 | ForEach-Object { if ($_.Length -gt 220) { $_.Substring(0, 220) } else { $_ } })
}

if ([System.Environment]::OSVersion.Platform -ne [System.PlatformID]::Win32NT) {
    Write-NdjsonRow ([ordered]@{ id='self.uv.venvfail.conda'; req='REQ-009, REQ-004.1'; pass=$true; desc=$rowDesc; details=@{ skip=$true; reason='non-windows' } })
    exit 0
}
if ($env:HP_FORCE_CONDA_ONLY -eq '1') {
    Write-NdjsonRow ([ordered]@{ id='self.uv.venvfail.conda'; req='REQ-009, REQ-004.1'; pass=$true; desc=$rowDesc; details=@{ skip=$true; reason='conda-only-mode-uv-not-used' } })
    exit 0
}

$batchPath = Join-Path $repo 'run_setup.bat'
if (-not (Test-Path -LiteralPath $batchPath)) {
    Write-NdjsonRow ([ordered]@{ id='self.uv.venvfail.conda'; req='REQ-009, REQ-004.1'; pass=$false; desc=$rowDesc; details=@{ error='run_setup.bat not found' } })
    exit 1
}

$work = Join-Path $here '~selftest_uv_venv_fail'
$pub = Join-Path ([System.IO.Path]::GetTempPath()) ('pvw_public_uvvf_' + ([guid]::NewGuid().ToString('N').Substring(0, 8)))
$problems = @()
$details = [ordered]@{ public = $pub }

# The runner's HP_ and PVW_ variables are removed, so only what this run sets can decide it; they are put back afterwards.
$saved = @{}
foreach ($item in @(Get-ChildItem Env: | Where-Object { $_.Name -match '^(HP_|PVW_)' })) {
    $saved[$item.Name] = $item.Value
    Remove-Item -LiteralPath ('Env:' + $item.Name)
}

try {
    if (Test-Path -LiteralPath $work) { Remove-Item -LiteralPath $work -Recurse -Force -ErrorAction Stop }
    New-Item -ItemType Directory -Path $work -Force | Out-Null
    New-Item -ItemType Directory -Path $pub -Force | Out-Null
    Copy-Item -LiteralPath $batchPath -Destination $work -Force
    Set-Content -LiteralPath (Join-Path $work 'runtime.txt') -Value 'python-3.7' -Encoding Ascii
    Set-Content -LiteralPath (Join-Path $work 'app.py') -Encoding Ascii -Value @(
        'import sys',
        'print("VENVFAIL_APP_RAN %d.%d" % sys.version_info[:2])'
    )

    $launch = New-Object System.Collections.Generic.List[string]
    $launch.Add('@echo off')
    foreach ($name in @($saved.Keys)) {
        if ($name -match '^[A-Za-z0-9_]+$') { $launch.Add('set "' + $name + '="') }
    }
    $lane = if ($saved['HP_CI_LANE']) { $saved['HP_CI_LANE'] } else { 'test' }
    $launch.Add('set "HP_CI_LANE=' + $lane + '"')
    $launch.Add('set "PUBLIC=' + $pub + '"')
    $launch.Add('set PUBLIC> ~uvvf_public.txt')
    $launch.Add('call run_setup.bat > ~uvvf_bootstrap.log 2>&1 < nul')
    $launch.Add('exit /b %ERRORLEVEL%')
    Set-Content -LiteralPath (Join-Path $work '~uvvf_launch.cmd') -Value $launch -Encoding Ascii

    $p = Start-Process -FilePath 'cmd.exe' -ArgumentList @('/c', 'call ~uvvf_launch.cmd') -WorkingDirectory $work -NoNewWindow -PassThru
    $null = $p.Handle
    $timedOut = -not $p.WaitForExit($runTimeoutMs)
    $exitCode = -999
    if ($timedOut) {
        & taskkill.exe /F /T /PID $p.Id | Out-Null
    } else {
        $exitCode = $p.ExitCode
    }

    $console = Read-Text (Join-Path $work '~uvvf_bootstrap.log')
    $publicSeen = ''
    $m = [regex]::Match((Read-Text (Join-Path $work '~uvvf_public.txt')), '(?mi)^PUBLIC=(.*?)[ \t\r]*$')
    if ($m.Success) { $publicSeen = $m.Groups[1].Value }
    $envName = ('~selftest_uv_venv_fail' -replace '&', 'and' -replace '[^A-Za-z0-9_-]', '_')
    $condaRoot = Join-Path $pub 'Documents\Miniconda3'
    $condaBat = (Test-Path -LiteralPath (Join-Path $condaRoot 'condabin\conda.bat')) -or (Test-Path -LiteralPath (Join-Path $condaRoot 'Scripts\conda.bat'))
    $runOut = Read-Text (Join-Path $work '~run.out.txt')
    $state = ''
    try { $state = [string](Get-Content -LiteralPath (Join-Path $work '~bootstrap.status.json') -Raw -ErrorAction Stop | ConvertFrom-Json).state } catch { $state = 'no status file' }
    $runtimeTxt = Read-Text (Join-Path $work 'runtime.txt')

    $problems = @(Get-VenvFailProblems -Console $console -PublicWant $pub -PublicSeen $publicSeen -CondaBatExists $condaBat -EnvName $envName `
        -RunOut $runOut -State $state -ExitCode $exitCode -RuntimeTxt $runtimeTxt)
    if ($timedOut) { $problems += 'the bootstrapper did not end within 30 minutes' }
    $details['publicSeen'] = $publicSeen
    $details['condaBat'] = $condaBat
    $details['state'] = $state
    $details['exitCode'] = $exitCode
    $details['runOut'] = @($runOut -split "`r?`n" | Where-Object { $_ } | Select-Object -First 5)
    $details['consoleLines'] = @(Get-EvidenceLines $console)
    $setupText = Read-Text (Join-Path $work '~setup.log')
    $details['uvError'] = @($setupText -split "`r?`n" | Where-Object { $_ -match 'No (interpreter|download) found|^error:' } | Select-Object -First 5)
} catch {
    $problems += 'the test itself failed: ' + $_.Exception.Message
} finally {
    foreach ($name in $saved.Keys) { Set-Item -LiteralPath ('Env:' + $name) -Value $saved[$name] }
}

$details['problems'] = $problems
Write-NdjsonRow ([ordered]@{ id='self.uv.venvfail.conda'; req='REQ-009, REQ-004.1'; pass=($problems.Count -eq 0); desc=$rowDesc; details=$details })
if (Test-Path -LiteralPath $pub) { & cmd.exe /c rd /s /q $pub 2>&1 | Out-Null }

if ($problems.Count -gt 0) {
    Write-Host ('uv venv failure fallback: ' + ($problems -join '; '))
    exit 1
}
exit 0
