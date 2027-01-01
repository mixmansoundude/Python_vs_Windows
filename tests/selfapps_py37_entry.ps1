# ASCII only
# selfapps_py37_entry.ps1 -- Item 142 (README REQ-002.11 and REQ-002.12): the entry file is chosen by the same rules when the
# program asks for Python 3.7 (runtime.txt python-3.7; conda only, because uv has no Python 3.7 for Windows). find_entry.py runs
# under the environment's own interpreter, and until Item 142 two things broke there: a `__name__ == "__main__"` guard was never
# recognized (3.7 parses strings as other nodes), so the alphabetical default ran instead of the guarded program, and a file the
# interpreter cannot parse (a Python 2 leftover) made the helper crash, so no program was run at all.
#
# Two rows, two real default bootstraps (conda-full lane, gating):
#   self.entry.py37.guard        aaa_notes.py (no guard) and zz_start.py (guarded): zz_start.py is the one that runs.
#   self.entry.py37.unparseable  a_report.py and old_py2_tool.py (Python 2 syntax), no guard: a_report.py runs and the setup log
#                                names it as the alphabetical fallback.
# Each row also requires its premise: the environment the bootstrapper made really is Python 3.7.
# Needs the network (conda-forge, PyPI). Skipped on non-Windows.
param()
$ErrorActionPreference = 'Continue'
$here = $PSScriptRoot
$repo = Split-Path -Path $here -Parent
$nd     = Join-Path $here '~test-results.ndjson'
$ciNd   = Join-Path $repo 'ci_test_results.ndjson'
if (-not (Test-Path -LiteralPath $nd))   { New-Item -ItemType File -Path $nd   -Force | Out-Null }
if (-not (Test-Path -LiteralPath $ciNd)) { New-Item -ItemType File -Path $ciNd -Force | Out-Null }

$guardDesc = 'REQ-002.11: with Python 3.7 the one file with a __main__ guard is still the one that runs'
$unparseDesc = 'REQ-002.12: with Python 3.7 a file that cannot be parsed does not stop the alphabetical default from running'
$runTimeoutMs = 30 * 60 * 1000

function Write-NdjsonRow {
    param([hashtable]$Row)
    $lane = [Environment]::GetEnvironmentVariable('HP_CI_LANE')
    if ($lane) { $Row['lane'] = $lane }
    $json = $Row | ConvertTo-Json -Compress -Depth 8
    Add-Content -LiteralPath $nd -Value $json -Encoding Ascii
    Add-Content -LiteralPath $ciNd -Value $json -Encoding Ascii
}

# What a run must show. Takes plain values, so tests/test_py37_entry.py can run it on made-up runs.
function Get-Py37Problems {
    param([string]$Console, [string]$SetupLog, [string]$RunOut, [string]$State, [int]$ExitCode, [string]$RuntimeTxt,
          [string]$PyVersion, [string]$Entry, [string]$Marker, [string]$FallbackLine)
    $found = New-Object System.Collections.Generic.List[string]
    if ($PyVersion -ne '3.7') { $found.Add('premise: the environment is Python "' + $PyVersion + '" and not 3.7') }
    if ($Console.Contains('[INFO] No entry script detected')) { $found.Add('no entry script was detected, so no program was run') }
    $chosen = ''
    foreach ($m in [regex]::Matches($Console, '(?m)^Chosen entry: (.+?)[ \t\r]*$')) { $chosen = $m.Groups[1].Value }
    if ($chosen -ne $Entry) { $found.Add('the chosen entry was "' + $chosen + '" and not ' + $Entry) }
    if ($RunOut -notmatch ('(?m)^' + [regex]::Escape($Marker) + ' 3\.7[ \t\r]*$')) { $found.Add($Entry + ' did not run under Python 3.7') }
    if ($SetupLog -match 'find_entry\.py", line') { $found.Add('the entry helper failed with a traceback (see the setup log)') }
    if ($FallbackLine -and -not $SetupLog.Contains($FallbackLine)) { $found.Add('the setup log lacks the line ' + $FallbackLine) }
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
    $lines = @($Text -split "`r?`n" | Where-Object { $_ -match 'Chosen entry|REQ-002|No entry script|Selected Python provider|Interpreter:|find_entry|Traceback|Error:|\[ERROR\]' })
    return @($lines | Select-Object -First 40 | ForEach-Object { if ($_.Length -gt 220) { $_.Substring(0, 220) } else { $_ } })
}

if ([System.Environment]::OSVersion.Platform -ne [System.PlatformID]::Win32NT) {
    Write-NdjsonRow ([ordered]@{ id='self.entry.py37.guard'; req='REQ-002.11, REQ-004.1'; pass=$true; desc=$guardDesc; details=@{ skip=$true; reason='non-windows' } })
    Write-NdjsonRow ([ordered]@{ id='self.entry.py37.unparseable'; req='REQ-002.12, REQ-004.1'; pass=$true; desc=$unparseDesc; details=@{ skip=$true; reason='non-windows' } })
    exit 0
}

$batchPath = Join-Path $repo 'run_setup.bat'
if (-not (Test-Path -LiteralPath $batchPath)) {
    Write-NdjsonRow ([ordered]@{ id='self.entry.py37.guard'; req='REQ-002.11, REQ-004.1'; pass=$false; desc=$guardDesc; details=@{ error='run_setup.bat not found' } })
    Write-NdjsonRow ([ordered]@{ id='self.entry.py37.unparseable'; req='REQ-002.12, REQ-004.1'; pass=$false; desc=$unparseDesc; details=@{ error='run_setup.bat not found' } })
    exit 1
}

# The runner's HP_ and PVW_ variables are removed, so only what these runs set can decide them; they are put back afterwards.
$saved = @{}
foreach ($item in @(Get-ChildItem Env: | Where-Object { $_.Name -match '^(HP_|PVW_)' })) {
    $saved[$item.Name] = $item.Value
    Remove-Item -LiteralPath ('Env:' + $item.Name)
}
$lane = if ($saved['HP_CI_LANE']) { $saved['HP_CI_LANE'] } else { 'test' }

# One real bootstrap of its own folder. Returns the problems and the evidence.
function Invoke-Py37Scenario {
    param([string]$Name, [hashtable]$Files, [string]$Entry, [string]$Marker, [string]$FallbackLine)
    $details = [ordered]@{}
    $problems = @()
    try {
        $work = Join-Path $here ('~selftest_py37_' + $Name)
        if (Test-Path -LiteralPath $work) { Remove-Item -LiteralPath $work -Recurse -Force -ErrorAction Stop }
        New-Item -ItemType Directory -Path $work -Force | Out-Null
        Copy-Item -LiteralPath $batchPath -Destination $work -Force
        Set-Content -LiteralPath (Join-Path $work 'runtime.txt') -Value 'python-3.7' -Encoding Ascii
        foreach ($file in @($Files.Keys)) { Set-Content -LiteralPath (Join-Path $work $file) -Value $Files[$file] -Encoding Ascii }

        $launch = New-Object System.Collections.Generic.List[string]
        $launch.Add('@echo off')
        foreach ($varName in @($saved.Keys)) {
            if ($varName -match '^[A-Za-z0-9_]+$') { $launch.Add('set "' + $varName + '="') }
        }
        $launch.Add('set "HP_CI_LANE=' + $lane + '"')
        $launch.Add('set "HP_FORCE_CONDA_ONLY=1"')
        $launch.Add('call run_setup.bat > ~py37_bootstrap.log 2>&1 < nul')
        $launch.Add('exit /b %ERRORLEVEL%')
        Set-Content -LiteralPath (Join-Path $work '~py37_launch.cmd') -Value $launch -Encoding Ascii

        $p = Start-Process -FilePath 'cmd.exe' -ArgumentList @('/c', 'call ~py37_launch.cmd') -WorkingDirectory $work -NoNewWindow -PassThru
        $null = $p.Handle
        $timedOut = -not $p.WaitForExit($runTimeoutMs)
        $exitCode = -999
        if ($timedOut) {
            & taskkill.exe /F /T /PID $p.Id | Out-Null
        } else {
            $exitCode = $p.ExitCode
        }

        $console = Read-Text (Join-Path $work '~py37_bootstrap.log')
        $setupLog = Read-Text (Join-Path $work '~setup.log')
        $runOut = Read-Text (Join-Path $work '~run.out.txt')
        $state = ''
        try { $state = [string](Get-Content -LiteralPath (Join-Path $work '~bootstrap.status.json') -Raw -ErrorAction Stop | ConvertFrom-Json).state } catch { $state = 'no status file' }
        $interp = ''
        foreach ($m in [regex]::Matches($console, '(?m)^Interpreter: (.+?)[ \t\r]*$')) { $interp = $m.Groups[1].Value }
        $version = ''
        if ($interp -and (Test-Path -LiteralPath $interp)) {
            $version = [string](& $interp -c "import sys; print('%d.%d' % sys.version_info[:2])" 2>$null)
        }
        $problems = @(Get-Py37Problems -Console $console -SetupLog $setupLog -RunOut $runOut -State $state -ExitCode $exitCode `
            -RuntimeTxt (Read-Text (Join-Path $work 'runtime.txt')) -PyVersion $version.Trim() -Entry $Entry -Marker $Marker -FallbackLine $FallbackLine)
        if ($timedOut) { $problems += 'the bootstrapper did not end within 30 minutes' }
        $details['state'] = $state
        $details['exitCode'] = $exitCode
        $details['interpreter'] = $interp
        $details['python'] = $version.Trim()
        $details['runOut'] = @($runOut -split "`r?`n" | Where-Object { $_ } | Select-Object -First 5)
        $details['consoleLines'] = @(Get-EvidenceLines $console)
        $details['setupLines'] = @(Get-EvidenceLines $setupLog)
    } catch {
        $problems += 'the test itself failed: ' + $_.Exception.Message
    }
    $details['problems'] = $problems
    return @{ problems = $problems; details = $details }
}

try {
    $guard = Invoke-Py37Scenario -Name 'guard' -Entry 'zz_start.py' -Marker 'PY37_START_RAN' -FallbackLine '' -Files @{
        'aaa_notes.py' = @('import sys', '', 'print("PY37_NOTES_RAN %d.%d" % sys.version_info[:2])')
        'zz_start.py'  = @('import sys', '', '', 'def main():', '    print("PY37_START_RAN %d.%d" % sys.version_info[:2])', '', '',
                           'if __name__ == "__main__":', '    main()')
    }
    Write-NdjsonRow ([ordered]@{ id='self.entry.py37.guard'; req='REQ-002.11, REQ-004.1'; pass=($guard.problems.Count -eq 0); desc=$guardDesc; details=$guard.details })

    $unparse = Invoke-Py37Scenario -Name 'unparseable' -Entry 'a_report.py' -Marker 'PY37_REPORT_RAN' `
        -FallbackLine "[BOOT] REQ-002: No clear entry found; selecting 'a_report.py' (alphabetical fallback)." -Files @{
        'a_report.py'     = @('import sys', '', 'print("PY37_REPORT_RAN %d.%d" % sys.version_info[:2])')
        'old_py2_tool.py' = @('print "leftover from Python 2"')
    }
    Write-NdjsonRow ([ordered]@{ id='self.entry.py37.unparseable'; req='REQ-002.12, REQ-004.1'; pass=($unparse.problems.Count -eq 0); desc=$unparseDesc; details=$unparse.details })
} finally {
    foreach ($name in $saved.Keys) { Set-Item -LiteralPath ('Env:' + $name) -Value $saved[$name] }
}

$all = @($guard.problems) + @($unparse.problems)
if ($all.Count -gt 0) {
    Write-Host ('python 3.7 entry selection: ' + ($all -join '; '))
    exit 1
}
exit 0
