# ASCII only
# selfapps_embed_sdist.ps1 -- Item 146 (README REQ-009, the embedded Python tier installs the program's packages with pip): a package that
# ships no wheel has to build there. From Python 3.12 on, get-pip.py installs pip only, and the embedded interpreter's ._pth file keeps
# pip's separate build environment off the path, so docopt, which pipreqs needs, could not be built: pipreqs was not installed, a
# requirements.txt that names such a package failed, and the console blamed the Python version.
#
# One row (real lane, gating): one real bootstrap that reaches the embedded Python (conda forced to fail, uv skipped offline, the embedded
# download allowed by its test hook), with a private PUBLIC folder so a Miniconda the runner may already hold is not found.
#   self.embed.sdist.build   the newest embedded Python is the provider, pipreqs installs, docopt==0.6.2 (no wheel) installs, the built EXE
#                            imports it and the run does not end in error.
# Needs the network (python.org, bootstrap.pypa.io, PyPI). Skipped on non-Windows and under HP_FORCE_CONDA_ONLY.
param()
$ErrorActionPreference = 'Continue'
$here = $PSScriptRoot
$repo = Split-Path -Path $here -Parent
$nd     = Join-Path $here '~test-results.ndjson'
$ciNd   = Join-Path $repo 'ci_test_results.ndjson'
if (-not (Test-Path -LiteralPath $nd))   { New-Item -ItemType File -Path $nd   -Force | Out-Null }
if (-not (Test-Path -LiteralPath $ciNd)) { New-Item -ItemType File -Path $ciNd -Force | Out-Null }

$rowDesc = 'REQ-009: on the embedded Python a package that ships no wheel builds, pipreqs included, and the program runs with it'
$runTimeoutMs = 20 * 60 * 1000

function Write-NdjsonRow {
    param([hashtable]$Row)
    $lane = [Environment]::GetEnvironmentVariable('HP_CI_LANE')
    if ($lane) { $Row['lane'] = $lane }
    $json = $Row | ConvertTo-Json -Compress -Depth 8
    Add-Content -LiteralPath $nd -Value $json -Encoding Ascii
    Add-Content -LiteralPath $ciNd -Value $json -Encoding Ascii
}

# What a run must show. Takes plain values, so tests/test_embed_sdist.py can run it on made-up runs.
function Get-EmbedSdistProblems {
    param([string]$Console, [string]$SetupLog, [string]$Installed, [string]$RunOut, [string]$State, [int]$ExitCode,
          [string]$PublicWant, [string]$PublicSeen, [int]$BuiltWheels)
    $found = New-Object System.Collections.Generic.List[string]
    if (-not $Console.Contains('[BOOT] REQ-009: Selected Python provider: Embedded Python (python.org).')) {
        $found.Add('premise: the embedded Python was not the provider')
    }
    $minor = -1
    $m = [regex]::Match($Console, '\[INFO\] Host Python: 3\.(\d+)')
    if ($m.Success) { $minor = [int]$m.Groups[1].Value }
    if ($minor -lt 12) {
        $found.Add('premise: the embedded Python is not 3.12 or newer (3.' + $minor + '), where get-pip.py installs pip only')
    }
    if ($PublicSeen.TrimEnd('\') -ne $PublicWant.TrimEnd('\')) {
        $found.Add('the bootstrapper saw PUBLIC=' + $PublicSeen + ' and not the folder of this run ' + $PublicWant)
    }
    if (-not $SetupLog.Contains('installed successfully; using it for dependency discovery')) {
        $found.Add('pipreqs could not be installed')
    }
    if ($Installed -notmatch '(?m)^docopt==0\.6\.2[ \t\r]*$') { $found.Add('docopt==0.6.2 is not installed') }
    if ($BuiltWheels -lt 1) { $found.Add('docopt==0.6.2 was not built from its source archive in this run') }
    if ($RunOut -notmatch '(?m)^EMBED_SDIST_OK 0\.6\.2[ \t\r]*$') { $found.Add('the program did not run with docopt') }
    if ($State -eq 'error') { $found.Add('the status file says state error') }
    if ($ExitCode -ne 0) { $found.Add('the bootstrapper ended with exit code ' + $ExitCode) }
    return $found.ToArray()
}

function Read-Text {
    param([string]$Path)
    if (Test-Path -LiteralPath $Path) { return [string](Get-Content -LiteralPath $Path -Raw -Encoding Ascii) }
    return ''
}

function Get-EvidenceLines {
    param([string]$Text)
    $lines = @($Text -split "`r?`n" | Where-Object { $_ -match 'embed|pipreqs|docopt|setuptools|backend|Selected Python provider|Host Python|\[ERROR\]|\[WARN\]' })
    return @($lines | Select-Object -First 60 | ForEach-Object { if ($_.Length -gt 220) { $_.Substring(0, 220) } else { $_ } })
}

if ([System.Environment]::OSVersion.Platform -ne [System.PlatformID]::Win32NT) {
    Write-NdjsonRow ([ordered]@{ id='self.embed.sdist.build'; req='REQ-009'; pass=$true; desc=$rowDesc; details=@{ skip=$true; reason='non-windows' } })
    exit 0
}
if ($env:HP_FORCE_CONDA_ONLY -eq '1') {
    Write-NdjsonRow ([ordered]@{ id='self.embed.sdist.build'; req='REQ-009'; pass=$true; desc=$rowDesc; details=@{ skip=$true; reason='HP_FORCE_CONDA_ONLY-prohibits-non-conda-fallbacks' } })
    exit 0
}

$batchPath = Join-Path $repo 'run_setup.bat'
if (-not (Test-Path -LiteralPath $batchPath)) {
    Write-NdjsonRow ([ordered]@{ id='self.embed.sdist.build'; req='REQ-009'; pass=$false; desc=$rowDesc; details=@{ error='run_setup.bat not found' } })
    exit 1
}

$work = Join-Path $here '~selftest_embed_sdist'
$pub = Join-Path ([System.IO.Path]::GetTempPath()) ('pvw_public_embsd_' + ([guid]::NewGuid().ToString('N').Substring(0, 8)))
# derived requirement: pip keeps the wheel it builds from a source archive and installs it from its cache the next time, and another
# scenario of this job builds docopt too, so this run gets a cache of its own and the row needs the built wheel in it.
$pipCache = Join-Path ([System.IO.Path]::GetTempPath()) ('pvw_pipcache_embsd_' + ([guid]::NewGuid().ToString('N').Substring(0, 8)))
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
    Set-Content -LiteralPath (Join-Path $work 'requirements.txt') -Value 'docopt==0.6.2' -Encoding Ascii
    Set-Content -LiteralPath (Join-Path $work 'app.py') -Encoding Ascii -Value @(
        'import docopt',
        'print("EMBED_SDIST_OK %s" % docopt.__version__)'
    )

    $launch = New-Object System.Collections.Generic.List[string]
    $launch.Add('@echo off')
    foreach ($name in @($saved.Keys)) {
        if ($name -match '^[A-Za-z0-9_]+$') { $launch.Add('set "' + $name + '="') }
    }
    $lane = if ($saved['HP_CI_LANE']) { $saved['HP_CI_LANE'] } else { 'test' }
    $launch.Add('set "HP_CI_LANE=' + $lane + '"')
    $launch.Add('set "HP_TEST_FORCE_CONDA_FAIL=1"')
    $launch.Add('set "HP_OFFLINE_MODE=1"')
    $launch.Add('set "HP_TEST_FORCE_EMBED_REAL=1"')
    $launch.Add('set "PUBLIC=' + $pub + '"')
    $launch.Add('set PUBLIC> ~embsd_public.txt')
    $launch.Add('set "PIP_CACHE_DIR=' + $pipCache + '"')
    $launch.Add('set "PIP_NO_CACHE_DIR="')
    $launch.Add('call run_setup.bat > ~embsd_bootstrap.log 2>&1 < nul')
    $launch.Add('exit /b %ERRORLEVEL%')
    Set-Content -LiteralPath (Join-Path $work '~embsd_launch.cmd') -Value $launch -Encoding Ascii

    $p = Start-Process -FilePath 'cmd.exe' -ArgumentList @('/c', 'call ~embsd_launch.cmd') -WorkingDirectory $work -NoNewWindow -PassThru
    $null = $p.Handle
    $timedOut = -not $p.WaitForExit($runTimeoutMs)
    $exitCode = -999
    if ($timedOut) {
        & taskkill.exe /F /T /PID $p.Id | Out-Null
    } else {
        $exitCode = $p.ExitCode
    }

    $console = Read-Text (Join-Path $work '~embsd_bootstrap.log')
    $setupText = Read-Text (Join-Path $work '~setup.log')
    $publicSeen = ''
    $m = [regex]::Match((Read-Text (Join-Path $work '~embsd_public.txt')), '(?mi)^PUBLIC=(.*?)[ \t\r]*$')
    if ($m.Success) { $publicSeen = $m.Groups[1].Value }
    $installed = Read-Text (Join-Path $work '~dependency_installed.txt')
    $runOut = Read-Text (Join-Path $work '~run.out.txt')
    $builtWheels = @(Get-ChildItem -LiteralPath (Join-Path $pipCache 'wheels') -Recurse -Filter 'docopt-0.6.2-*.whl' -ErrorAction SilentlyContinue).Count
    $state = ''
    try { $state = [string](Get-Content -LiteralPath (Join-Path $work '~bootstrap.status.json') -Raw -ErrorAction Stop | ConvertFrom-Json).state } catch { $state = 'no status file' }

    $problems = @(Get-EmbedSdistProblems -Console $console -SetupLog $setupText -Installed $installed -RunOut $runOut `
        -State $state -ExitCode $exitCode -PublicWant $pub -PublicSeen $publicSeen -BuiltWheels $builtWheels)
    if ($timedOut) { $problems += 'the bootstrapper did not end within 20 minutes' }
    $details['publicSeen'] = $publicSeen
    $details['builtWheels'] = $builtWheels
    $details['state'] = $state
    $details['exitCode'] = $exitCode
    $details['installed'] = @($installed -split "`r?`n" | Where-Object { $_ } | Select-Object -First 10)
    $details['runOut'] = @($runOut -split "`r?`n" | Where-Object { $_ } | Select-Object -First 5)
    $details['setupLines'] = @(Get-EvidenceLines $setupText)
} catch {
    $problems += 'the test itself failed: ' + $_.Exception.Message
} finally {
    foreach ($name in $saved.Keys) { Set-Item -LiteralPath ('Env:' + $name) -Value $saved[$name] }
}

$details['problems'] = $problems
Write-NdjsonRow ([ordered]@{ id='self.embed.sdist.build'; req='REQ-009'; pass=($problems.Count -eq 0); desc=$rowDesc; details=$details })
if (Test-Path -LiteralPath $pub) { & cmd.exe /c rd /s /q $pub 2>&1 | Out-Null }
if (Test-Path -LiteralPath $pipCache) { & cmd.exe /c rd /s /q $pipCache 2>&1 | Out-Null }

if ($problems.Count -gt 0) {
    Write-Host ('embedded Python package build: ' + ($problems -join '; '))
    exit 1
}
exit 0
