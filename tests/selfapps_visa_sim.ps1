# ASCII only
# selfapps_visa_sim.ps1 - a program that asks PyVISA for its simulator ("@sim") runs with no question about a missing package.
#
# pyvisa loads its backend by a name it builds from that text (pyvisa_sim), so no scan for imports and no PyInstaller analysis
# sees it. Before this, the check run of the EXE failed and the program worked only after a yes to a question that an automated
# run, and a person who does not answer in time, gets a no for. Real bootstraps of small programs in their own folders, judged
# on the console text, on ~run.out.txt of the check run, on requirements.txt and on ~dependency_installed.txt.
#   self.visasim.undeclared  REQ-008.24 to REQ-008.26: only `import pyvisa` and "@sim", no requirements.txt. "@sim" with nothing in
#                            front of it reads default.yaml out of the package, so the row also needs the package's data in the EXE.
#   self.visasim.declared    REQ-008.25: requirements.txt names pyvisa-sim, so only the EXE missed it. The program brings its own
#                            instrument file (bench.yaml).
#   self.visasim.not_asked   REQ-008.27: the program for the real instrument, with "@sim" in a comment only, gets no simulator.
#   self.visasim.switched    REQ-008.24: the same folder, second bootstrap, after the program was changed to ask for the simulator:
#                            the environment that is already there gets the package too.
#
# HP_SKIP_NIVISA=1 in every run: the driver step has its own rows and the simulator does not touch it.
# Lane: uv. Gating from the first run (AGENTS.md "New tests gate immediately"). Each bootstrap is limited to 15 minutes.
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
    Write-NdjsonRow ([ordered]@{ id = 'self.visasim.undeclared'; req = 'REQ-008.24, REQ-008.25, REQ-008.26'; pass = $true; desc = 'skipped on non-Windows'; details = $skip })
    Write-NdjsonRow ([ordered]@{ id = 'self.visasim.declared'; req = 'REQ-008.25'; pass = $true; desc = 'skipped on non-Windows'; details = $skip })
    Write-NdjsonRow ([ordered]@{ id = 'self.visasim.not_asked'; req = 'REQ-008.27'; pass = $true; desc = 'skipped on non-Windows'; details = $skip })
    Write-NdjsonRow ([ordered]@{ id = 'self.visasim.switched'; req = 'REQ-008.24'; pass = $true; desc = 'skipped on non-Windows'; details = $skip })
    exit 0
}

function Read-Text {
    param([string]$Path)
    if (Test-Path -LiteralPath $Path) { return [string](Get-Content -LiteralPath $Path -Raw -Encoding ASCII) }
    return ''
}

function New-AppFolder {
    param([string]$Name, [hashtable]$Files)
    $dir = Join-Path $here $Name
    if (Test-Path $dir) { Remove-Item -Recurse -Force $dir }
    New-Item -ItemType Directory -Force -Path $dir | Out-Null
    Copy-Item -Path (Join-Path $repo 'run_setup.bat') -Destination $dir -Force
    foreach ($f in $Files.Keys) { Set-Content -LiteralPath (Join-Path $dir $f) -Value $Files[$f] -Encoding Ascii }
    return $dir
}

# One bootstrap with nobody at the keyboard. Skip hooks and overrides a leaked environment could carry are cleared in the
# launched shell; HP_CI_LANE stays, it answers every optional question with its default, no.
function Invoke-Bootstrap {
    param([string]$Dir, [string]$Console)
    $lines = @('@echo off')
    foreach ($k in @('HP_SKIP_ENTRY_SMOKE', 'HP_SKIP_EXE_SMOKERUN', 'HP_SKIP_PIPREQS', 'HP_SKIP_AUTOPEP_DISCOVERY', 'HP_DISABLE_HEURISTICS',
                     'HP_FORCE_CONDA_ONLY', 'PVW_PROVIDER', 'PVW_TARGET_PY', 'HP_CI_SKIP_ENV', 'HP_NDJSON', 'PYVISA_LIBRARY',
                     'HP_TEST_REPAIR_ANSWER', 'HP_TEST_RTM_ANSWER')) {
        $lines += ('set "' + $k + '="')
    }
    $lines += 'set "HP_SKIP_NIVISA=1"'
    $lines += 'if not defined HP_CI_LANE set "HP_CI_LANE=test"'
    $lines += "call run_setup.bat > $Console 2>&1 < nul"
    Set-Content -LiteralPath (Join-Path $Dir '~visasim_launch.cmd') -Value $lines -Encoding Ascii
    foreach ($f in @('~run.out.txt', '~run.err.txt')) {
        $old = Join-Path $Dir $f
        if (Test-Path -LiteralPath $old) { Remove-Item -Force -LiteralPath $old }
    }
    $p = Start-Process -FilePath 'cmd.exe' -ArgumentList @('/c', 'call ~visasim_launch.cmd') -WorkingDirectory $Dir -NoNewWindow -PassThru
    $null = $p.Handle
    $timedOut = -not $p.WaitForExit(15 * 60 * 1000)
    if ($timedOut) {
        & taskkill.exe /F /T /PID $p.Id 2>&1 | Out-Null
        $null = $p.WaitForExit(30000)
    }
    return @{
        console   = Read-Text (Join-Path $Dir $Console)
        out       = Read-Text (Join-Path $Dir '~run.out.txt')
        err       = Read-Text (Join-Path $Dir '~run.err.txt')
        reqs      = Read-Text (Join-Path $Dir 'requirements.txt')
        installed = Read-Text (Join-Path $Dir '~dependency_installed.txt')
        exe       = [bool](Test-Path -Path (Join-Path $Dir 'dist\*.exe'))
        timedOut  = $timedOut
    }
}

# What every row needs: an EXE, the program's own line from its first check run, no repair and no question on the way.
function Get-RunProblems {
    param([hashtable]$Run, [string]$OutLine, [string[]]$Has = @(), [string[]]$HasNot = @())
    $bad = @()
    if ($Run.timedOut) { $bad += 'the bootstrap did not finish within 15 minutes' }
    if (-not $Run.exe) { $bad += 'no EXE in dist' }
    if (-not $Run.out.Contains($OutLine)) { $bad += "the program did not print: $OutLine" }
    foreach ($t in $Has) { if (-not $Run.console.Contains($t)) { $bad += "not on the console: $t" } }
    foreach ($t in (@('[REPAIR]', 'The check run of your program failed', 'Your program needed the module') + $HasNot)) {
        if ($Run.console.Contains($t)) { $bad += "on the console: $t" }
    }
    return $bad
}

function Get-Details {
    param([string[]]$Problems, [hashtable]$Run)
    $tail = @($Run.console -split "`r?`n" | Where-Object { $_ -match 'sim|VISA|HIDDEN_IMPORT|smoke|Dep-check|Run Status|requirements\.txt' } | Select-Object -Last 40)
    return [ordered]@{ problems = @($Problems); runOut = $Run.out; runErr = $Run.err; requirements = $Run.reqs; consoleLines = $tail }
}

$added = 'so setup adds pyvisa-sim to requirements.txt and installs it.'
$byHand = 'python -m pip install pyvisa pyvisa-sim'
$inExe = '--hidden-import=pyvisa_sim --collect-data=pyvisa_sim'
$simApp = @'
import pyvisa

SIMULATE = True

rm = pyvisa.ResourceManager("@sim" if SIMULATE else "")
inst = rm.open_resource("ASRL1::INSTR", read_termination="\n", write_termination="\r\n")
print("VISASIM_RAN", inst.query("?IDN"))
'@
$simLine = 'VISASIM_RAN LSG Serial #1234'
$failed = $false

# ---- only "@sim" names the simulator ----
$dir = New-AppFolder -Name '~selftest_visasim_undeclared' -Files @{ 'read_idn.py' = $simApp }
$r = Invoke-Bootstrap -Dir $dir -Console '~visasim.log'
$bad = @(Get-RunProblems -Run $r -OutLine $simLine -Has @($added, $byHand, $inExe))
if ($r.reqs -notmatch '(?m)^pyvisa-sim\s*$') { $bad += 'requirements.txt does not name pyvisa-sim' }
if ($bad.Count) { $failed = $true }
Write-NdjsonRow ([ordered]@{
    id = 'self.visasim.undeclared'; req = 'REQ-008.24, REQ-008.25, REQ-008.26'; pass = ($bad.Count -eq 0)
    desc = 'a program that asks for the PyVISA simulator only by the text "@sim" runs from its first build, and the console says what was added'
    details = (Get-Details -Problems $bad -Run $r)
})

# ---- requirements.txt names the simulator, the program brings its own instrument file ----
$benchYaml = @'
spec: "1.0"
devices:
  daq:
    eom:
      TCPIP INSTR:
        q: "\n"
        r: "\n"
    error: ERROR
    dialogues:
      - q: "*IDN?"
        r: "Example,DAQ,0,1.0"
resources:
  TCPIP0::192.168.1.50::inst0::INSTR:
    device: daq
'@
$benchApp = @'
import pyvisa

rm = pyvisa.ResourceManager("bench.yaml@sim")
daq = rm.open_resource("TCPIP0::192.168.1.50::inst0::INSTR", read_termination="\n", write_termination="\n")
print("VISASIM_BENCH", daq.query("*IDN?"))
'@
$dir = New-AppFolder -Name '~selftest_visasim_declared' -Files @{ 'bench.py' = $benchApp; 'bench.yaml' = $benchYaml; 'requirements.txt' = @('pyvisa', 'pyvisa-sim') }
$r = Invoke-Bootstrap -Dir $dir -Console '~visasim.log'
$bad = @(Get-RunProblems -Run $r -OutLine 'VISASIM_BENCH Example,DAQ,0,1.0' -Has @($inExe) -HasNot @($added))
if ($bad.Count) { $failed = $true }
Write-NdjsonRow ([ordered]@{
    id = 'self.visasim.declared'; req = 'REQ-008.25'; pass = ($bad.Count -eq 0)
    desc = 'the PyVISA simulator that requirements.txt names is in the first EXE'
    details = (Get-Details -Problems $bad -Run $r)
})

# ---- the program for the real instrument ----
$realApp = @'
"""Read the instrument. To try it without one, ask for the simulator with @sim."""
import importlib.util

import pyvisa

# rm = pyvisa.ResourceManager("@sim")
try:
    rm = pyvisa.ResourceManager()
    found = "ASRL1::INSTR" in rm.list_resources()
except (OSError, ValueError):
    found = None
print("VISASIM_REAL simulator:", importlib.util.find_spec("pyvisa_" + "sim") is not None, "found:", found)
'@
$dir = New-AppFolder -Name '~selftest_visasim_switched' -Files @{ 'read_idn.py' = $realApp }
$r = Invoke-Bootstrap -Dir $dir -Console '~visasim_first.log'
$bad = @(Get-RunProblems -Run $r -OutLine 'VISASIM_REAL simulator: False' -HasNot @($added, 'pyvisa_sim', 'pyvisa-sim'))
if ($r.installed -notmatch '(?im)^pyvisa==') { $bad += 'precondition: ~dependency_installed.txt does not list pyvisa' }
if ($r.installed -match '(?im)^pyvisa[-_]sim') { $bad += 'pyvisa-sim was installed' }
if ($r.reqs -match '(?im)^pyvisa[-_]sim') { $bad += 'requirements.txt names pyvisa-sim' }
if ($bad.Count) { $failed = $true }
Write-NdjsonRow ([ordered]@{
    id = 'self.visasim.not_asked'; req = 'REQ-008.27'; pass = ($bad.Count -eq 0)
    desc = 'a program for the real instrument, with "@sim" in a comment and in its docstring only, gets no simulator'
    details = (Get-Details -Problems $bad -Run $r)
})

# ---- the same folder, now with the simulator ----
# Changed in place, as a person does: the first bootstrap may have written a PEP 723 header into the file.
$code = (Read-Text (Join-Path $dir 'read_idn.py')).Replace('rm = pyvisa.ResourceManager()', 'rm = pyvisa.ResourceManager("@sim")')
Set-Content -LiteralPath (Join-Path $dir 'read_idn.py') -Value $code -Encoding Ascii
$r = Invoke-Bootstrap -Dir $dir -Console '~visasim_second.log'
$bad = @(Get-RunProblems -Run $r -OutLine 'VISASIM_REAL simulator: True found: True' -Has @($added, $inExe))
if ($bad.Count) { $failed = $true }
Write-NdjsonRow ([ordered]@{
    id = 'self.visasim.switched'; req = 'REQ-008.24'; pass = ($bad.Count -eq 0)
    desc = 'a program that is changed to ask for the simulator gets it on the next bootstrap, in the environment that is already there'
    details = (Get-Details -Problems $bad -Run $r)
})
if ($failed) { exit 1 }
exit 0
