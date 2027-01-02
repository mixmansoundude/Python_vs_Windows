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
#   self.oldpy.followed.locked REQ-004.13: a file in .uv_env is held open while runtime.txt is changed. The environment stays
#                             and the run says to close the program and run again; that next run sets it up with 3.9.
#   self.oldpy.switch         REQ-018.59 to .61: the mapping program again, answer A. One start of the batch file changes runtime.txt,
#                             sets the environment up again and runs the program on 3.9 with the same file and arguments.
#   self.oldpy.switch.file    REQ-018.62 and REQ-021.17: the match program, answer S. Nothing was installed before the report,
#                             runtime.txt is changed and nothing is started.
#   self.oldpy.switch.declined REQ-018.63: answer N, then a run with HP_NONINTERACTIVE. runtime.txt stays as it is.
#   self.oldpy.switch.once    REQ-018.64 and .65: a version this start already used, and a PVW_TARGET_PY that decides the
#                             Python, answer A both times. No question, nothing changed.
#   self.oldpy.switch.conda   REQ-018.61 under Miniconda.
#   self.oldpy.no_build       REQ-018.80 and .81: runtime.txt asks for Python 3.14 and the program imports pygame, whose last ready-made
#                             build is for 3.13. The hint names both, nothing advises to add pygame to requirements.txt or to try Miniconda, and
#                             after answer A the same start runs the program on 3.13. A program that only prints that it needs pygame gets the
#                             same question (answer S).
# HP_TEST_PYSWITCH_ANSWER stands in for the typed letter, because a CI run has no keyboard.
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
    param([string]$Dir, [string]$Console, [bool]$CondaOnly = $false, [string]$Answer = '', [string]$Arguments = '',
          [string[]]$Set = @(), [int]$Minutes = 15)
    $lines = @('@echo off')
    foreach ($k in @('HP_SKIP_ENTRY_SMOKE', 'HP_SKIP_EXE_SMOKERUN', 'HP_SKIP_PIPREQS', 'HP_SKIP_AUTOPEP_DISCOVERY',
                     'HP_FORCE_CONDA_ONLY', 'PVW_PROVIDER', 'PVW_TARGET_PY', 'HP_CI_SKIP_ENV', 'HP_NDJSON', 'HP_TEST_PYSWITCH_ANSWER')) {
        $lines += ('set "' + $k + '="')
    }
    if ($CondaOnly) { $lines += 'set "HP_FORCE_CONDA_ONLY=1"' }
    $lines += 'if not defined HP_CI_LANE set "HP_CI_LANE=test"'
    if ($Answer) { $lines += ('set "HP_TEST_PYSWITCH_ANSWER=' + $Answer + '"') }
    foreach ($v in $Set) { $lines += ('set "' + $v + '"') }
    $lines += "call run_setup.bat $Arguments > $Console 2>&1 < nul"
    $lines += 'exit /b %ERRORLEVEL%'
    Set-Content -LiteralPath (Join-Path $Dir '~oldpy_launch.cmd') -Value $lines -Encoding Ascii
    foreach ($f in @('~run.out.txt', '~run.err.txt')) {
        $old = Join-Path $Dir $f
        if (Test-Path -LiteralPath $old) { Remove-Item -Force -LiteralPath $old }
    }
    $p = Start-Process -FilePath 'cmd.exe' -ArgumentList @('/c', 'call ~oldpy_launch.cmd') -WorkingDirectory $Dir -NoNewWindow -PassThru
    $null = $p.Handle
    $timedOut = -not $p.WaitForExit($Minutes * 60 * 1000)
    if ($timedOut) {
        & taskkill.exe /F /T /PID $p.Id 2>&1 | Out-Null
        $null = $p.WaitForExit(30000)
    }
    $state = ''
    if ((Read-Text (Join-Path $Dir '~bootstrap.status.json')) -match '"state"\s*:\s*"(\w+)"') { $state = $Matches[1] }
    return @{
        exitCode = $(if ($timedOut) { -1 } else { $p.ExitCode })
        state    = $state
        minutes  = $Minutes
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
    if ($Run.timedOut) { $out += "the bootstrap did not finish within $($Run.minutes) minutes" }
    foreach ($t in $Has) { if (-not $Run.console.Contains($t)) { $out += "not on the console: $t" } }
    foreach ($t in $HasNot) { if ($Run.console.Contains($t)) { $out += "on the console: $t" } }
    return $out
}

function Get-Details {
    param([string[]]$Problems, [hashtable]$Run)
    $tail = @($Run.console -split "`r?`n" | Where-Object { $_ -match 'HINT|REQ-021|runtime\.txt|\.uv_env|smoke|Run Status|requirements|Another Python|now:|new:|\[[ASN]\]' } | Select-Object -Last 40)
    return [ordered]@{ problems = @($Problems); exitCode = $Run.exitCode; state = $Run.state; runOut = $Run.out; runtimeTxt = $Run.runtime; requirements = $Run.reqs; consoleLines = $tail }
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

# One start, answer A: the same file and arguments run on the Python the hint names.
$switchArgs = 'app.py one "two words"'
$switchApp = $mappingApp + "`nprint('ARGS', '|'.join(sys.argv[1:]))"
function Invoke-Switched {
    param([string]$Name, [bool]$CondaOnly)
    $dir = New-AppFolder -Name $Name -Code $switchApp
    Set-Content -LiteralPath (Join-Path $dir 'another.py') -Value 'print("the wrong file")' -Encoding Ascii
    $run = Invoke-Bootstrap -Dir $dir -Console '~oldpy.log' -CondaOnly $CondaOnly -Answer 'A' -Arguments $switchArgs -Minutes 30
    $problems = @(Get-ConsoleProblems -Run $run -Has @(
        'It uses collections.Mapping, which works only up to Python 3.9', 'new:  python-3.9', '[A] Do both steps for me, now.',
        '[S] Do step 1 only.', '[N] Do nothing. This is the default.', 'and setup starts again now.'))
    if ($run.console -notmatch 'now:  python-3\.\d+') { $problems += 'the old content of runtime.txt is not on the console' }
    $asked = Get-TextCount -Text $run.console -Part '[A] Do both steps for me, now.'
    if ($asked -ne 1) { $problems += "the question is on the console $asked times, expected once" }
    if ($run.out -notmatch 'OLDPY_RAN 3\.9 True') { $problems += 'the program did not run on Python 3.9' }
    if ($run.out -notmatch 'ARGS one\|two words') { $problems += 'the arguments did not reach the second run' }
    if ($run.runtime.Trim() -ne 'python-3.9') { $problems += 'runtime.txt does not hold python-3.9' }
    if (Test-Path -LiteralPath (Join-Path $dir '~python_switch.txt')) { $problems += '~python_switch.txt was left behind' }
    if ($run.state -ne 'ok' -or $run.exitCode -ne 0) { $problems += 'the run did not end in success' }
    return @{ run = $run; problems = $problems }
}

if (-not $isWin) {
    $skip = [ordered]@{ skip = $true; reason = 'non-windows-host' }
    Write-NdjsonRow ([ordered]@{ id = 'self.oldpy.python2'; req = 'REQ-021.16'; pass = $true; desc = 'skipped on non-Windows'; details = $skip })
    Write-NdjsonRow ([ordered]@{ id = 'self.oldpy.too_old'; req = 'REQ-021.15'; pass = $true; desc = 'skipped on non-Windows'; details = $skip })
    Write-NdjsonRow ([ordered]@{ id = 'self.oldpy.hint'; req = 'REQ-018.53'; pass = $true; desc = 'skipped on non-Windows'; details = $skip })
    Write-NdjsonRow ([ordered]@{ id = 'self.oldpy.followed'; req = 'REQ-004.13'; pass = $true; desc = 'skipped on non-Windows'; details = $skip })
    Write-NdjsonRow ([ordered]@{ id = 'self.oldpy.followed.locked'; req = 'REQ-004.13'; pass = $true; desc = 'skipped on non-Windows'; details = $skip })
    Write-NdjsonRow ([ordered]@{ id = 'self.oldpy.newer'; req = 'REQ-018.55'; pass = $true; desc = 'skipped on non-Windows'; details = $skip })
    Write-NdjsonRow ([ordered]@{ id = 'self.oldpy.python2_name'; req = 'REQ-018.58'; pass = $true; desc = 'skipped on non-Windows'; details = $skip })
    Write-NdjsonRow ([ordered]@{ id = 'self.removed.module'; req = 'REQ-018.57'; pass = $true; desc = 'skipped on non-Windows'; details = $skip })
    Write-NdjsonRow ([ordered]@{ id = 'self.oldpy.followed.conda'; req = 'REQ-004.13'; pass = $true; desc = 'skipped on non-Windows'; details = $skip })
    Write-NdjsonRow ([ordered]@{ id = 'self.oldpy.switch'; req = 'REQ-018.59, REQ-018.60, REQ-018.61, REQ-018.26'; pass = $true; desc = 'skipped on non-Windows'; details = $skip })
    Write-NdjsonRow ([ordered]@{ id = 'self.oldpy.switch.file'; req = 'REQ-018.62, REQ-021.17'; pass = $true; desc = 'skipped on non-Windows'; details = $skip })
    Write-NdjsonRow ([ordered]@{ id = 'self.oldpy.switch.declined'; req = 'REQ-018.63'; pass = $true; desc = 'skipped on non-Windows'; details = $skip })
    Write-NdjsonRow ([ordered]@{ id = 'self.oldpy.switch.once'; req = 'REQ-018.64, REQ-018.65'; pass = $true; desc = 'skipped on non-Windows'; details = $skip })
    Write-NdjsonRow ([ordered]@{ id = 'self.oldpy.no_build'; req = 'REQ-018.80, REQ-018.81, REQ-018.83'; pass = $true; desc = 'skipped on non-Windows'; details = $skip })
    Write-NdjsonRow ([ordered]@{ id = 'self.oldpy.switch.conda'; req = 'REQ-018.61'; pass = $true; desc = 'skipped on non-Windows'; details = $skip })
    exit 0
}

$failed = $false
if ($scenario -eq 'conda') {
    $dir = New-AppFolder -Name '~selftest_oldpy_conda' -Code $mappingApp
    $first = Invoke-Bootstrap -Dir $dir -Console '~oldpy_first.log' -CondaOnly $true
    $f = Invoke-Followed -Dir $dir -CondaOnly $true
    $bad = @($f.problems)
    $bad += @(Get-ConsoleProblems -Run $first -Has @($olderHint))
    Write-NdjsonRow ([ordered]@{
        id = 'self.oldpy.followed.conda'; req = 'REQ-004.13'; pass = ($bad.Count -eq 0)
        desc = 'runtime.txt changed as the hint says: the conda environment is set up again with that Python and the program runs'
        details = (Get-Details -Problems $bad -Run $f.run)
    })
    $s = Invoke-Switched -Name '~selftest_oldpy_switch_conda' -CondaOnly $true
    Write-NdjsonRow ([ordered]@{
        id = 'self.oldpy.switch.conda'; req = 'REQ-018.61'; pass = ($s.problems.Count -eq 0)
        desc = 'answer A under Miniconda: one start changes runtime.txt, sets the environment up again and runs the program'
        details = (Get-Details -Problems $s.problems -Run $s.run)
    })
    if ($bad.Count -or $s.problems.Count) { exit 1 }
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

# ---- the same change while a file in the environment is in use ----
$dir = New-AppFolder -Name '~selftest_oldpy_locked' -Code @('print("LOCKED_OK")')
$first = Invoke-Bootstrap -Dir $dir -Console '~oldpy_first.log'
$bad = @(Get-ConsoleProblems -Run $first)
$python = Join-Path $dir '.uv_env\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $python)) { $bad += 'precondition: the first bootstrap built no .uv_env' }
$hold = Join-Path $dir '.uv_env\~hold.txt'
Set-Content -LiteralPath $hold -Value 'held' -Encoding Ascii
Set-Content -LiteralPath (Join-Path $dir 'runtime.txt') -Value 'python-3.9' -Encoding Ascii
$lock = [System.IO.File]::Open($hold, 'Open', 'Read', 'Read')
try { $held = Invoke-Bootstrap -Dir $dir -Console '~oldpy_held.log' } finally { $lock.Close() }
$bad += @(Get-ConsoleProblems -Run $held -Has @('so .uv_env stays as it is. Close the programs that use it and run this batch again.'))
$again = Invoke-Bootstrap -Dir $dir -Console '~oldpy_again.log'
$bad += @(Get-ConsoleProblems -Run $again -Has @('so .uv_env is set up again.'))
$version = if (Test-Path -LiteralPath $python) { [string](& $python --version 2>&1) } else { 'missing' }
if ($version -notmatch '^Python 3\.9\.') { $bad += "the environment holds $version, expected Python 3.9" }
if ($bad.Count) { $failed = $true }
Write-NdjsonRow ([ordered]@{
    id = 'self.oldpy.followed.locked'; req = 'REQ-004.13'; pass = ($bad.Count -eq 0)
    desc = 'a file of .uv_env in use: the next run, with the file free, sets the environment up with the Python of runtime.txt'
    details = (Get-Details -Problems $bad -Run $again)
})

# ---- the same program, and the bootstrapper follows its own advice ----
$s = Invoke-Switched -Name '~selftest_oldpy_switch' -CondaOnly $false
$bad = @($s.problems)
if (-not $s.run.console.Contains('Last chance: not offered (other_python).')) { $bad += 'the question about Miniconda was not left out' }
if ($bad.Count) { $failed = $true }
Write-NdjsonRow ([ordered]@{
    id = 'self.oldpy.switch'; req = 'REQ-018.59, REQ-018.60, REQ-018.61, REQ-018.26'; pass = ($bad.Count -eq 0)
    desc = 'answer A: one start changes runtime.txt, sets the environment up again and runs the program with the same arguments'
    details = (Get-Details -Problems $bad -Run $s.run)
})

# ---- the answers that start nothing. The syntax is checked before any package is installed, so each run here is short. ----
$asks = '[A] Do both steps for me, now.'
$dir = New-AppFolder -Name '~selftest_oldpy_switch_no' -Runtime 'python-3.9' -Code @('x = 1', 'match x:', '    case 1:', '        print("one")')
$r = Invoke-Bootstrap -Dir $dir -Console '~oldpy_n.log' -Answer 'N'
$bad = @(Get-ConsoleProblems -Run $r -Has @('Your program needs Python 3.10 or newer', $asks, 'Another Python: nothing was changed.') -HasNot @('starts again now'))
if ($r.runtime.Trim() -ne 'python-3.9') { $bad += 'answer N changed runtime.txt' }
$q = Invoke-Bootstrap -Dir $dir -Console '~oldpy_quiet.log' -Set @('HP_CI_LANE=', 'HP_NONINTERACTIVE=1')
$bad += @(Get-ConsoleProblems -Run $q -Has @('new:  python-3.10', 'Another Python: automated run, no question asked; nothing was changed.') -HasNot @('starts again now'))
if ($q.runtime.Trim() -ne 'python-3.9') { $bad += 'the run with HP_NONINTERACTIVE changed runtime.txt' }
if ($bad.Count) { $failed = $true }
Write-NdjsonRow ([ordered]@{
    id = 'self.oldpy.switch.declined'; req = 'REQ-018.63'; pass = ($bad.Count -eq 0)
    desc = 'answer N and a run that takes no answers leave runtime.txt as it is'
    details = (Get-Details -Problems $bad -Run $q)
})

$bad = @()
Set-Content -LiteralPath (Join-Path $dir '~python_switch.txt') -Value 'python-3.10 python-3.9' -Encoding Ascii
$r = Invoke-Bootstrap -Dir $dir -Console '~oldpy_once.log' -Answer 'A'
$bad += @(Get-ConsoleProblems -Run $r -Has @('Your program needs Python 3.10 or newer', 'Another Python: setup already used that version') -HasNot @($asks, 'starts again now'))
if ($r.runtime.Trim() -ne 'python-3.9') { $bad += 'a version that was already used was written to runtime.txt' }
if (Test-Path -LiteralPath (Join-Path $dir '~python_switch.txt')) { $bad += '~python_switch.txt was not removed' }
$t = Invoke-Bootstrap -Dir $dir -Console '~oldpy_target.log' -Answer 'A' -Set @('PVW_TARGET_PY=python=3.9')
$bad += @(Get-ConsoleProblems -Run $t -Has @('Your program needs Python 3.10 or newer') -HasNot @($asks, 'starts again now'))
if ($t.runtime.Trim() -ne 'python-3.9') { $bad += 'runtime.txt was changed although PVW_TARGET_PY decides the Python' }
if ($bad.Count) { $failed = $true }
Write-NdjsonRow ([ordered]@{
    id = 'self.oldpy.switch.once'; req = 'REQ-018.64, REQ-018.65'; pass = ($bad.Count -eq 0)
    desc = 'no question about a version this start already used, or when PVW_TARGET_PY decides the Python'
    details = (Get-Details -Problems $bad -Run $r)
})

$r = Invoke-Bootstrap -Dir $dir -Console '~oldpy_s.log' -Answer 'S'
$bad = @(Get-ConsoleProblems -Run $r -Has @('Your program needs Python 3.10 or newer', $asks, 'runtime.txt now says python-3.10.') -HasNot @('starts again now', 'pipreqs (direct) command'))
if ($r.runtime.Trim() -ne 'python-3.10') { $bad += 'runtime.txt does not hold python-3.10' }
if ($r.exe -or (Test-Path -LiteralPath (Join-Path $dir 'requirements.txt'))) { $bad += 'packages or an EXE were set up before the report' }
if ($r.state -ne 'error' -or $r.exitCode -ne 1) { $bad += 'the run did not end with state error and exit code 1' }
if ($bad.Count) { $failed = $true }
Write-NdjsonRow ([ordered]@{
    id = 'self.oldpy.switch.file'; req = 'REQ-018.62, REQ-021.17'; pass = ($bad.Count -eq 0)
    desc = 'answer S changes runtime.txt and starts nothing, and nothing was installed before the report'
    details = (Get-Details -Problems $bad -Run $r)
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
    'Look for a version of it for Python 3, or change it: use input instead of raw_input.') -HasNot @('Put python-', '[A] Do both steps for me, now.'))
$shown = Get-TextCount -Text $r.console -Part 'HINT: your program looks like it was written for Python 2.'
if ($shown -ne 2) { $bad += "the hint is on the console $shown times, expected after the run and at the end" }
if ($bad.Count) { $failed = $true }
Write-NdjsonRow ([ordered]@{
    id = 'self.oldpy.python2_name'; req = 'REQ-018.58'; pass = ($bad.Count -eq 0)
    desc = 'a name that only Python 2 has: the hint says so and gives the name of today'
    details = (Get-Details -Problems $bad -Run $r)
})

# ---- a package with no ready-made build for this Python ----
# The row needs a package like that. Once pygame has a build for Python 3.14 it says so and is skipped: take another package then.
$newer = ''
try {
    $files = (Invoke-RestMethod -Uri 'https://pypi.org/pypi/pygame/json' -TimeoutSec 60).urls.filename
    $newer = [string]@($files | Where-Object { $_ -match 'cp314-win_amd64' })[0]
} catch { Write-Host "PyPI could not be asked: $_" }
if ($newer) {
    Write-NdjsonRow ([ordered]@{
        id = 'self.oldpy.no_build'; req = 'REQ-018.80, REQ-018.81, REQ-018.83'; pass = $true; desc = 'skipped, pygame has a build for Python 3.14 now'
        details = [ordered]@{ skip = $true; reason = 'package-has-a-build'; file = $newer }
    })
} else {
    $dir = New-AppFolder -Name '~selftest_oldpy_no_build' -Runtime 'python-3.14' -Code @(
        'import sys', 'import pygame', 'print("NO_BUILD_RAN", "%d.%d" % sys.version_info[:2], pygame.version.ver)')
    $r = Invoke-Bootstrap -Dir $dir -Console '~oldpy.log' -Answer 'A' -Minutes 30
    $bad = @(Get-ConsoleProblems -Run $r -Has @(
        'HINT: setup could not install pygame: there is no ready-made pygame for Python 3.14.',
        'The newest Python that has one is Python 3.13.', 'Put python-3.13 in the file runtime.txt', 'now:  python-3.14', 'new:  python-3.13',
        'Miniconda would use the same version, so it is not offered.', $asks, 'Last chance: not offered (other_python).', 'runtime.txt now says python-3.13, and setup starts again now.') -HasNot @(
        'under the current Python provider.', 'add pygame to requirements.txt', 'add it to requirements.txt', 'add pygame, or the package', 'Install them now?', 'it asked for modules that are not installed'))
    $asked = Get-TextCount -Text $r.console -Part $asks
    if ($asked -ne 1) { $bad += "the question is on the console $asked times, expected once" }
    if ($r.out -notmatch 'NO_BUILD_RAN 3\.13 2\.') { $bad += 'the program did not run with pygame on Python 3.13' }
    if ($r.runtime.Trim() -ne 'python-3.13') { $bad += 'runtime.txt does not hold python-3.13' }
    if ($r.state -ne 'ok' -or $r.exitCode -ne 0) { $bad += 'the run did not end in success' }
    # Nothing on the error output here, which is read once more on its own after a failed run.
    $dir = New-AppFolder -Name '~selftest_oldpy_no_build_said' -Runtime 'python-3.14' -Code @(
        'import sys', 'try:', '    import pygame', 'except ImportError:', '    print("Please install pygame first.")', '    sys.exit(1)')
    $said = Invoke-Bootstrap -Dir $dir -Console '~oldpy.log' -Answer 'S'
    $bad += @(Get-ConsoleProblems -Run $said -Has @('there is no ready-made pygame for Python 3.14.', $asks, 'runtime.txt now says python-3.13. Run this batch again') |
        ForEach-Object { 'a program that only prints a message: ' + $_ })
    if ($said.runtime.Trim() -ne 'python-3.13') { $bad += 'a program that only prints a message: runtime.txt does not hold python-3.13' }
    if ($bad.Count) { $failed = $true }
    Write-NdjsonRow ([ordered]@{
        id = 'self.oldpy.no_build'; req = 'REQ-018.80, REQ-018.81, REQ-018.83'; pass = ($bad.Count -eq 0)
        desc = 'a package with no ready-made build for this Python: the newest Python that has one is named, and answer A switches to it'
        details = (Get-Details -Problems $bad -Run $r)
    })
}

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
