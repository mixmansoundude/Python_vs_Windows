# ASCII only
# selfapps_old_python.ps1 - a program that needs another Python is told which one, and following the advice works;
# a standard library module that newer Pythons dropped is installed from the package that has it.
#
# Every row is one or two real bootstraps of a small program in its own folder, judged on the console text, on
# ~run.out.txt of the verification run and on requirements.txt.
#   self.oldpy.python2        README REQ-021.16: print without parentheses. The syntax error panel is followed by the
#                             Python 2 lines, and no EXE is built.
#   self.oldpy.too_old        REQ-021.15: runtime.txt asks for Python 3.9 and the program has a match statement. The report
#                             names Python 3.10 and does not say that the program has a syntax error.
#   self.oldpy.hint           REQ-018.53: from collections import Mapping. The hint names Python 3.9 and the new name, right
#                             after the run and again at the end, and the advice about missing modules stays away.
#   self.oldpy.followed       REQ-004.13: the same folder, second bootstrap, runtime.txt changed as the hint says. The
#                             environment is set up again with 3.9, the program runs on it and no hint is shown.
#   self.oldpy.newer          REQ-018.55: runtime.txt asks for Python 3.9 and the program imports tomllib.
#   self.oldpy.python2_name   REQ-018.58: raw_input. The hint says Python 2 and names input, after the run and at the end.
#   self.removed.module       REQ-018.57: imghdr and chunk (PyPI's "chunk" is something else) are installed from
#                             standard-imghdr and standard-chunk, and telnetlib, loaded by a name joined at run time so that no
#                             scan sees it, is named with its package.
#   self.oldpy.followed.conda REQ-004.13 under Miniconda.
#
# Lane: OLDPY_SCENARIO=uv in the real lane, OLDPY_SCENARIO=conda in the justme-test lane, the shortest lane with Miniconda.
# Gating from the first run (AGENTS.md "New tests gate immediately"). Each bootstrap is limited to 15 minutes.
param()
$ErrorActionPreference = 'Continue'
$here = $PSScriptRoot
$repo = Split-Path -Path $here -Parent
$nd   = Join-Path $here '~test-results.ndjson'
$ciNd = Join-Path $repo 'ci_test_results.ndjson'
if (-not (Test-Path $nd))   { New-Item -ItemType File -Path $nd   -Force | Out-Null }
if (-not (Test-Path $ciNd)) { New-Item -ItemType File -Path $ciNd -Force | Out-Null }
$scenario = if ($env:OLDPY_SCENARIO) { $env:OLDPY_SCENARIO } else { 'uv' }
$isWin = [System.Environment]::OSVersion.Platform -eq [System.PlatformID]::Win32NT

function Write-NdjsonRow {
    param([hashtable]$Row)
    $lane = [Environment]::GetEnvironmentVariable('HP_CI_LANE')
    if ($lane -and -not $Row.ContainsKey('lane')) { $Row['lane'] = $lane }
    $json = $Row | ConvertTo-Json -Compress -Depth 8
    Add-Content -LiteralPath $nd   -Value $json -Encoding Ascii
    Add-Content -LiteralPath $ciNd -Value $json -Encoding Ascii
}

function Read-Text {
    param([string]$Path)
    if (Test-Path -LiteralPath $Path) { return [string](Get-Content -LiteralPath $Path -Raw -Encoding ASCII) }
    return ''
}

function New-AppFolder {
    param([string]$Name, [string[]]$Code, [string]$Runtime = '')
    $dir = Join-Path $here $Name
    if (Test-Path $dir) { Remove-Item -Recurse -Force $dir }
    New-Item -ItemType Directory -Force -Path $dir | Out-Null
    Copy-Item -Path (Join-Path $repo 'run_setup.bat') -Destination $dir -Force
    Set-Content -LiteralPath (Join-Path $dir 'app.py') -Value $Code -Encoding Ascii
    if ($Runtime) { Set-Content -LiteralPath (Join-Path $dir 'runtime.txt') -Value $Runtime -Encoding Ascii }
    return $dir
}

# One bootstrap. Skip hooks and overrides a leaked environment could carry are cleared in the launched shell;
# HP_CI_LANE stays, it answers the optional questions without a keyboard.
function Invoke-Bootstrap {
    param([string]$Dir, [string]$Console, [bool]$CondaOnly = $false)
    $lines = @('@echo off')
    foreach ($k in @('HP_SKIP_ENTRY_SMOKE', 'HP_SKIP_EXE_SMOKERUN', 'HP_SKIP_PIPREQS', 'HP_SKIP_AUTOPEP_DISCOVERY',
                     'HP_FORCE_CONDA_ONLY', 'PVW_PROVIDER', 'PVW_TARGET_PY', 'HP_CI_SKIP_ENV', 'HP_NDJSON')) {
        $lines += ('set "' + $k + '="')
    }
    if ($CondaOnly) { $lines += 'set "HP_FORCE_CONDA_ONLY=1"' }
    $lines += 'if not defined HP_CI_LANE set "HP_CI_LANE=test"'
    $lines += "call run_setup.bat > $Console 2>&1 < nul"
    Set-Content -LiteralPath (Join-Path $Dir '~oldpy_launch.cmd') -Value $lines -Encoding Ascii
    foreach ($f in @('~run.out.txt', '~run.err.txt')) {
        $old = Join-Path $Dir $f
        if (Test-Path -LiteralPath $old) { Remove-Item -Force -LiteralPath $old }
    }
    $p = Start-Process -FilePath 'cmd.exe' -ArgumentList @('/c', 'call ~oldpy_launch.cmd') -WorkingDirectory $Dir -NoNewWindow -PassThru
    $null = $p.Handle
    $timedOut = -not $p.WaitForExit(15 * 60 * 1000)
    if ($timedOut) {
        & taskkill.exe /F /T /PID $p.Id 2>&1 | Out-Null
        $null = $p.WaitForExit(30000)
    }
    return @{
        console  = Read-Text (Join-Path $Dir $Console)
        out      = Read-Text (Join-Path $Dir '~run.out.txt')
        err      = Read-Text (Join-Path $Dir '~run.err.txt')
        reqs     = Read-Text (Join-Path $Dir 'requirements.txt')
        runtime  = Read-Text (Join-Path $Dir 'runtime.txt')
        exe      = [bool](Test-Path -Path (Join-Path $Dir 'dist\*.exe'))
        timedOut = $timedOut
    }
}

function Get-TextCount {
    param([string]$Text, [string]$Part)
    return ([regex]::Matches($Text, [regex]::Escape($Part))).Count
}

# The judge of every row: each text of $Has must be on the console, none of $HasNot may be.
function Get-ConsoleProblems {
    param([hashtable]$Run, [string[]]$Has = @(), [string[]]$HasNot = @())
    $out = @()
    if ($Run.timedOut) { $out += 'the bootstrap did not finish within 15 minutes' }
    foreach ($t in $Has) { if (-not $Run.console.Contains($t)) { $out += "not on the console: $t" } }
    foreach ($t in $HasNot) { if ($Run.console.Contains($t)) { $out += "on the console: $t" } }
    return $out
}

function Get-Details {
    param([string[]]$Problems, [hashtable]$Run)
    $tail = @($Run.console -split "`r?`n" | Where-Object { $_ -match 'HINT|REQ-021|runtime\.txt|\.uv_env|smoke|Run Status|requirements' } | Select-Object -Last 40)
    return [ordered]@{ problems = @($Problems); runOut = $Run.out; runtimeTxt = $Run.runtime; requirements = $Run.reqs; consoleLines = $tail }
}

$mappingApp = @'
import sys
from collections import Mapping

print("OLDPY_RAN", "%d.%d" % sys.version_info[:2], issubclass(dict, Mapping))
'@
$olderHint = 'HINT: your program was made for an older Python.'
$put39     = 'Put python-3.9 in the file runtime.txt in the folder of your program, as its only line, and run this batch again.'

# The second bootstrap of a folder, after runtime.txt was changed as the hint says.
function Invoke-Followed {
    param([string]$Dir, [bool]$CondaOnly)
    Set-Content -LiteralPath (Join-Path $Dir 'runtime.txt') -Value 'python-3.9' -Encoding Ascii
    $run = Invoke-Bootstrap -Dir $Dir -Console '~oldpy_second.log' -CondaOnly $CondaOnly
    $problems = @(Get-ConsoleProblems -Run $run -HasNot @('HINT: your program'))
    if ($run.out -notmatch 'OLDPY_RAN 3\.9 True') { $problems += 'the program did not run on Python 3.9' }
    return @{ run = $run; problems = $problems }
}

if (-not $isWin) {
    $skip = [ordered]@{ skip = $true; reason = 'non-windows-host' }
    Write-NdjsonRow ([ordered]@{ id = 'self.oldpy.python2'; req = 'REQ-021.16'; pass = $true; desc = 'skipped on non-Windows'; details = $skip })
    Write-NdjsonRow ([ordered]@{ id = 'self.oldpy.too_old'; req = 'REQ-021.15'; pass = $true; desc = 'skipped on non-Windows'; details = $skip })
    Write-NdjsonRow ([ordered]@{ id = 'self.oldpy.hint'; req = 'REQ-018.53'; pass = $true; desc = 'skipped on non-Windows'; details = $skip })
    Write-NdjsonRow ([ordered]@{ id = 'self.oldpy.followed'; req = 'REQ-004.13'; pass = $true; desc = 'skipped on non-Windows'; details = $skip })
    Write-NdjsonRow ([ordered]@{ id = 'self.oldpy.newer'; req = 'REQ-018.55'; pass = $true; desc = 'skipped on non-Windows'; details = $skip })
    Write-NdjsonRow ([ordered]@{ id = 'self.oldpy.python2_name'; req = 'REQ-018.58'; pass = $true; desc = 'skipped on non-Windows'; details = $skip })
    Write-NdjsonRow ([ordered]@{ id = 'self.removed.module'; req = 'REQ-018.57'; pass = $true; desc = 'skipped on non-Windows'; details = $skip })
    Write-NdjsonRow ([ordered]@{ id = 'self.oldpy.followed.conda'; req = 'REQ-004.13'; pass = $true; desc = 'skipped on non-Windows'; details = $skip })
    exit 0
}

$failed = $false
if ($scenario -eq 'conda') {
    $dir = New-AppFolder -Name '~selftest_oldpy_conda' -Code $mappingApp
    $first = Invoke-Bootstrap -Dir $dir -Console '~oldpy_first.log' -CondaOnly $true
    $f = Invoke-Followed -Dir $dir -CondaOnly $true
    $bad = @($f.problems)
    if (-not $first.console.Contains($olderHint)) { $bad += 'the first bootstrap showed no hint' }
    Write-NdjsonRow ([ordered]@{
        id = 'self.oldpy.followed.conda'; req = 'REQ-004.13'; pass = ($bad.Count -eq 0)
        desc = 'runtime.txt changed as the hint says: the conda environment is set up again with that Python and the program runs'
        details = (Get-Details -Problems $bad -Run $f.run)
    })
    if ($bad.Count) { exit 1 }
    exit 0
}

# ---- Python 2 ----
$dir = New-AppFolder -Name '~selftest_oldpy_python2' -Code @('import os', 'print "hello"')
$r = Invoke-Bootstrap -Dir $dir -Console '~oldpy.log'
$bad = @(Get-ConsoleProblems -Run $r -Has @(
    'Your Python program has a syntax error and cannot run.',
    'HINT: this looks like Python 2 code, and run_setup.bat runs programs with Python 3.',
    'print "hello" is print("hello") in Python 3.'))
if ($r.exe) { $bad += 'an EXE was built' }
if ($bad.Count) { $failed = $true }
Write-NdjsonRow ([ordered]@{
    id = 'self.oldpy.python2'; req = 'REQ-021.16'; pass = ($bad.Count -eq 0)
    desc = 'Python 2 code: the report says so and how to change it'
    details = (Get-Details -Problems $bad -Run $r)
})

# ---- the pinned Python is too old for the syntax ----
$dir = New-AppFolder -Name '~selftest_oldpy_too_old' -Runtime 'python-3.9' -Code @('x = 1', 'match x:', '    case 1:', '        print("one")')
$r = Invoke-Bootstrap -Dir $dir -Console '~oldpy.log'
$bad = @(Get-ConsoleProblems -Run $r -Has @(
    'Your program needs Python 3.10 or newer, and this run uses Python 3.9.',
    'File: "app.py", line 2 has a match statement, which came with Python 3.10.',
    'Put python-3.10 in the file runtime.txt') -HasNot @('has a syntax error', 'Fix the syntax error'))
if ($r.exe) { $bad += 'an EXE was built' }
if ($bad.Count) { $failed = $true }
Write-NdjsonRow ([ordered]@{
    id = 'self.oldpy.too_old'; req = 'REQ-021.15'; pass = ($bad.Count -eq 0)
    desc = 'code for a newer Python is not called a syntax error, and the Python it needs is named'
    details = (Get-Details -Problems $bad -Run $r)
})

# ---- the newest Python is too new, then the advice is followed ----
$dir = New-AppFolder -Name '~selftest_oldpy_hint' -Code $mappingApp
$r = Invoke-Bootstrap -Dir $dir -Console '~oldpy_first.log'
$bad = @(Get-ConsoleProblems -Run $r -Has @(
    'It uses collections.Mapping, which works only up to Python 3.9', $put39,
    'Or change your program: use collections.abc.Mapping instead of collections.Mapping.') -HasNot @('[HINT][RUNTIME_MISMATCH]'))
if ($r.err -notmatch "cannot import name 'Mapping'") { $bad += 'precondition: the program did not stop on collections.Mapping' }
$shown = Get-TextCount -Text $r.console -Part $olderHint
if ($shown -ne 2) { $bad += "the hint is on the console $shown times, expected after the run and at the end" }
if ($bad.Count) { $failed = $true }
Write-NdjsonRow ([ordered]@{
    id = 'self.oldpy.hint'; req = 'REQ-018.53, REQ-018.54'; pass = ($bad.Count -eq 0)
    desc = 'a name that newer Pythons dropped: the hint names the last Python that has it'
    details = (Get-Details -Problems $bad -Run $r)
})
$f = Invoke-Followed -Dir $dir -CondaOnly $false
if ($f.problems.Count) { $failed = $true }
Write-NdjsonRow ([ordered]@{
    id = 'self.oldpy.followed'; req = 'REQ-004.13'; pass = ($f.problems.Count -eq 0)
    desc = 'runtime.txt changed as the hint says: .uv_env is set up again with that Python and the program runs'
    details = (Get-Details -Problems $f.problems -Run $f.run)
})

# ---- the pinned Python is too old for the library ----
$dir = New-AppFolder -Name '~selftest_oldpy_newer' -Runtime 'python-3.9' -Code @('import tomllib', 'print(tomllib.loads("a = 1"))')
$r = Invoke-Bootstrap -Dir $dir -Console '~oldpy.log'
$bad = @(Get-ConsoleProblems -Run $r -Has @(
    'HINT: your program needs a newer Python.', 'It uses tomllib, which needs Python 3.11 or newer, and this run used Python 3.9.',
    'Put python-3.11 in the file runtime.txt') -HasNot @('Your program needed the module tomllib'))
if ($bad.Count) { $failed = $true }
Write-NdjsonRow ([ordered]@{
    id = 'self.oldpy.newer'; req = 'REQ-018.55'; pass = ($bad.Count -eq 0)
    desc = 'a module that came with a later Python: the hint names that Python'
    details = (Get-Details -Problems $bad -Run $r)
})

# ---- a name of Python 2, found while the program runs ----
$dir = New-AppFolder -Name '~selftest_oldpy_python2_name' -Code @('print("start")', 'name = raw_input("Name: ")')
$r = Invoke-Bootstrap -Dir $dir -Console '~oldpy.log'
$bad = @(Get-ConsoleProblems -Run $r -Has @(
    'It uses raw_input, which Python 3 does not have. run_setup.bat runs programs with Python 3.',
    'Look for a version of it for Python 3, or change it: use input instead of raw_input.') -HasNot @('Put python-'))
$shown = Get-TextCount -Text $r.console -Part 'HINT: your program looks like it was written for Python 2.'
if ($shown -ne 2) { $bad += "the hint is on the console $shown times, expected after the run and at the end" }
if ($bad.Count) { $failed = $true }
Write-NdjsonRow ([ordered]@{
    id = 'self.oldpy.python2_name'; req = 'REQ-018.58'; pass = ($bad.Count -eq 0)
    desc = 'a name that only Python 2 has: the hint says so and gives the name of today'
    details = (Get-Details -Problems $bad -Run $r)
})

# ---- modules Python dropped, from the packages that have them ----
$dir = New-AppFolder -Name '~selftest_removed_module' -Code @'
import importlib
import traceback

import chunk
import imghdr

try:
    importlib.import_module("".join(("telnet", "lib")))
except ImportError:
    traceback.print_exc()
print("REMOVED_OK", chunk.Chunk.__name__, imghdr.what("app.py"))
'@
$r = Invoke-Bootstrap -Dir $dir -Console '~oldpy.log'
$bad = @(Get-ConsoleProblems -Run $r -Has @(
    'add the package standard-telnetlib, which provides telnetlib,', 'telnetlib, from the package standard-telnetlib'))
if ($r.out -notmatch 'REMOVED_OK Chunk None') { $bad += 'the program did not run with chunk and imghdr' }
foreach ($m in @('chunk', 'imghdr', 'telnetlib')) {
    if ($r.reqs -match ('(?m)^' + $m + '\b')) { $bad += "requirements.txt names $m, which is no package for it" }
}
if ($bad.Count) { $failed = $true }
Write-NdjsonRow ([ordered]@{
    id = 'self.removed.module'; req = 'REQ-018.57'; pass = ($bad.Count -eq 0)
    desc = 'modules that newer Pythons dropped come from the packages that have them'
    details = (Get-Details -Problems $bad -Run $r)
})
if ($failed) { exit 1 }
exit 0
