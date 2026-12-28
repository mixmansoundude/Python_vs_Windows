# ASCII only
# selfapps_std_names.ps1 - README REQ-007.22 to REQ-007.24 and REQ-016.30 to REQ-016.32: a file named like a module of Python.
#
# A practice folder often holds a file called random.py. python -m looks in the program's folder first, so pipreqs, PyInstaller and
# Nuitka each imported that file in place of Python's own random, ran it and stopped, and no EXE was built. Five default bootstraps
# of small standard library programs, each in its own folder, with the dependency scan on:
#
#   practice  app.py takes randint from random; random.py is an older exercise that prints PRACTICE_RAN. The EXE has to work,
#             PRACTICE_RAN may be nowhere in the console or the setup log, and the briefing has to name the file to rename. The
#             command of the briefing fails before that rename (the premise) and works after it (row self.stdnames.practice)
#   old       the same folder with python-3.10 in runtime.txt, where the option -P does not exist (row self.stdnames.old)
#   own       app.py calls next_day, which its own calendar.py defines. The EXE has to use that file, as it did before, and
#             there is no note (row self.stdnames.own)
#   blame     app.py calls roll of its own random.py. No EXE can be built, since the build tool needs Python's random. The
#             briefing has to name random.py as the possible reason (row self.stdnames.blame)
#   helpers   a practice file called re.py, which setup's own helpers imported: what it prints was taken for the Python version,
#             and the run went on to other ways to get Python (row self.stdnames.helpers)
#
# tests/test_std_names.py runs the finder on many more shapes of program.
#
# derived requirement: ids and req tags stay literal at each Write-NdjsonRow call site (tools/check_ndjson_registry.py and the
# requirement-trace tests scan text, not PowerShell).
#
# Lane: contract-uv only (the lane with the most wall-clock headroom).
# Emits: self.stdnames.practice, self.stdnames.old, self.stdnames.own, self.stdnames.blame, self.stdnames.helpers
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
    Write-NdjsonRow ([ordered]@{ id = 'self.stdnames.practice'; req = 'REQ-007.22, REQ-007.24, REQ-016.30'; pass = $true; desc = 'A practice file called random.py (skipped on non-Windows)'; details = $skip })
    Write-NdjsonRow ([ordered]@{ id = 'self.stdnames.old'; req = 'REQ-007.22'; pass = $true; desc = 'The same with Python 3.10 (skipped on non-Windows)'; details = $skip })
    Write-NdjsonRow ([ordered]@{ id = 'self.stdnames.own'; req = 'REQ-007.23, REQ-016.31'; pass = $true; desc = 'A calendar.py the program uses as its own (skipped on non-Windows)'; details = $skip })
    Write-NdjsonRow ([ordered]@{ id = 'self.stdnames.blame'; req = 'REQ-016.32'; pass = $true; desc = 'A random.py of the program that stops the build (skipped on non-Windows)'; details = $skip })
    Write-NdjsonRow ([ordered]@{ id = 'self.stdnames.helpers'; req = 'REQ-007.22'; pass = $true; desc = 'A practice file called re.py (skipped on non-Windows)'; details = $skip })
    exit 0
}
$batchPath = Join-Path $repo 'run_setup.bat'
$utf8 = New-Object System.Text.UTF8Encoding($false)
$renameHead = 'NOTE: rename random.py, for example to my_random.py.'
$runTimeoutMs = 900000

$dice = @'
import random
import scoring

print("DICE", scoring.total([random.randint(1, 6), random.randint(1, 6)]) > 1)
'@
$practice = @'
import random

print("PRACTICE_RAN")
number = random.randint(1, 10)
print("My lucky number is", number)
'@
$cases = [ordered]@{
    practice = @{ 'app.py' = $dice; 'random.py' = $practice; 'scoring.py' = "def total(points):`n    return sum(points)" }
    old      = @{ 'app.py' = $dice; 'random.py' = $practice; 'scoring.py' = "def total(points):`n    return sum(points)"; 'runtime.txt' = 'python-3.10' }
    own      = @{ 'app.py' = "import calendar`n`nprint(`"OWN`", calendar.next_day(3))"; 'calendar.py' = "def next_day(day):`n    return day + 1" }
    blame    = @{ 'app.py' = "import random`n`nprint(`"BLAME`", random.roll())"; 'random.py' = "def roll():`n    return 4" }
    helpers  = @{ 'app.py' = "import re`n`nprint(`"PATTERN`", re.findall(`"a`", `"banana`"))"; 're.py' = "import re`n`nprint(`"PRACTICE_RAN`")`nprint(re.findall(`"n`", `"banana`"))" }
}

function Read-Text {
    param([string]$Path)
    if (-not (Test-Path -LiteralPath $Path)) { return '' }
    try { return [System.IO.File]::ReadAllText($Path) } catch { return '' }
}

# One default bootstrap of app.py in $Dir with closed standard input. Returns the console text, or throws when the run does not
# end in time. The settings that could skip or answer for the run are cleared in the wrapper.
function Invoke-Bootstrap {
    param([string]$Dir)
    $lines = @('@echo off', 'set "HP_SKIP_NIVISA=1"')
    foreach ($k in @('HP_SKIP_PIPREQS', 'HP_SKIP_AUTOPEP_DISCOVERY', 'HP_SKIP_ENTRY_SMOKE', 'HP_SKIP_EXE_SMOKERUN', 'HP_TEST_FORCE_EMIT_FAIL',
                     'HP_TEST_CHECKPOINT_ANSWER', 'HP_TEST_LASTCHANCE_ANSWER', 'HP_PVW_KNOWN_IDEMPOTENT', 'PVW_BUILDER', 'PVW_PROVIDER',
                     'PYTHONSAFEPATH')) { $lines += ('set "' + $k + '="') }
    if (-not [Environment]::GetEnvironmentVariable('HP_CI_LANE')) { $lines += 'set "HP_CI_LANE=test"' }
    $lines += @('call run_setup.bat app.py > ~sn_console.log 2>&1 < nul', 'exit /b %ERRORLEVEL%')
    Set-Content -LiteralPath (Join-Path $Dir '~sn_launch.cmd') -Value $lines -Encoding ASCII
    $p = Start-Process -FilePath 'cmd.exe' -ArgumentList @('/c', 'call ~sn_launch.cmd') -WorkingDirectory $Dir -NoNewWindow -PassThru
    if (-not $p.WaitForExit($runTimeoutMs)) {
        & taskkill.exe /F /T /PID $p.Id 2>&1 | Out-Null
        throw 'the bootstrap did not finish within the time limit'
    }
    return (Read-Text (Join-Path $Dir '~sn_console.log'))
}

# Runs one command line in $Dir the way a person would in a Command Prompt and returns what it printed.
function Invoke-Line {
    param([string]$Dir, [string]$Line)
    Set-Content -LiteralPath (Join-Path $Dir '~sn_line.cmd') -Value @('@echo off', $Line) -Encoding ASCII
    $p = Start-Process -FilePath 'cmd.exe' -ArgumentList @('/c', 'call ~sn_line.cmd > ~sn_line.txt 2>&1 < nul') -WorkingDirectory $Dir -NoNewWindow -PassThru
    if (-not $p.WaitForExit(120000)) {
        & taskkill.exe /F /T /PID $p.Id 2>&1 | Out-Null
        return 'timed out'
    }
    return (Read-Text (Join-Path $Dir '~sn_line.txt')).Trim()
}

# The part of the console from $Start to the next empty line, as lines.
function Get-Note {
    param([string]$Console, [string]$Start)
    $at = $Console.IndexOf($Start)
    if ($at -lt 0) { return @() }
    $out = @()
    foreach ($l in ($Console.Substring($at) -split "`r?`n")) { if (-not $l.Trim()) { break }; $out += $l }
    return $out
}

$root = Join-Path $here '~selftest_stdnames'
if (Test-Path -LiteralPath $root) { Remove-Item -LiteralPath $root -Recurse -Force }
$all = @{ practice = @(); old = @(); own = @(); blame = @(); helpers = @() }
$console = @{}; $exe = @{}; $note = @{}; $dirs = @{}
foreach ($name in $cases.Keys) {
    $dir = Join-Path $root $name
    New-Item -ItemType Directory -Force -Path $dir | Out-Null
    Copy-Item -LiteralPath $batchPath -Destination $dir -Force
    foreach ($f in $cases[$name].Keys) { [System.IO.File]::WriteAllText((Join-Path $dir $f), (($cases[$name][$f] -replace "`r", '') + "`n"), $utf8) }
    $dirs[$name] = $dir; $console[$name] = ''; $exe[$name] = 'no EXE'; $note[$name] = @()
    try { $console[$name] = Invoke-Bootstrap $dir } catch { $all[$name] += [string]$_.Exception.Message }
    if (Test-Path -LiteralPath (Join-Path $dir ('dist\' + $name + '.exe'))) { $exe[$name] = Invoke-Line $dir ('dist\' + $name + '.exe') }
    foreach ($f in @('~sn_console.log', '~setup.log')) {
        $src = Join-Path $dir $f
        if (Test-Path -LiteralPath $src) { Copy-Item -LiteralPath $src -Destination (Join-Path $root ('~sn_' + $name + '_' + $f.Replace('~sn_', '').TrimStart('~'))) -Force }
    }
}

# --- practice and old: the EXE works, the practice file never ran, the briefing names it
foreach ($name in @('practice', 'old')) {
    if ($exe[$name] -ne 'DICE True') { $all[$name] += 'the EXE does not work: ' + $exe[$name] }
    if ($console[$name] -notmatch 'SETUP COMPLETE *\r?\n') { $all[$name] += 'the run did not end as a full success' }
    if (($console[$name] + (Read-Text (Join-Path $dirs[$name] '~setup.log'))) -match 'PRACTICE_RAN') { $all[$name] += 'setup ran random.py' }
    $note[$name] = @(Get-Note $console[$name] $renameHead)
    if ($note[$name].Count -eq 0) { $all[$name] += 'the briefing does not name the file to rename' }
    if (($note[$name] -join ' ') -notmatch 'the program stops with an error when you run it with Python') { $all[$name] += 'the briefing does not say what happens without the rename' }
    foreach ($text in @($console[$name], (Read-Text (Join-Path $dirs[$name] '~setup.log')))) {
        if ($text -notmatch 'random\.py has the same name as a module that comes with Python\. Setup starts its own tools with the option -[PI],') { $all[$name] += 'the console or the setup log does not say what setup does about the file' }
    }
}
if ($console.old -notmatch 'Python: 3\.10\.') { $all.old += 'premise: the run did not use Python 3.10' }
$cmd = @($console.practice -split "`r?`n" | Where-Object { $_ -match '^\s*"[^"]+python\.exe" "[^"]*app\.py"\s*$' })
$before = ''; $after = ''
if ($cmd.Count -lt 1) { $all.practice += 'premise: the briefing shows no command that runs the program with Python' }
else {
    $before = Invoke-Line $dirs.practice $cmd[0].Trim()
    if ($before -notmatch 'AttributeError') { $all.practice += 'premise: the program runs with Python although random.py is there' }
    Rename-Item -LiteralPath (Join-Path $dirs.practice 'random.py') -NewName 'my_random.py'
    $after = Invoke-Line $dirs.practice $cmd[0].Trim()
    if ($after -ne 'DICE True') { $all.practice += 'the program does not run with Python after the rename: ' + $after }
}

# --- own: the EXE holds the program's calendar.py, and nobody is told to rename it
if ($exe.own -ne 'OWN 4') { $all.own += 'the EXE does not use the calendar.py of the program: ' + $exe.own }
if ($console.own -notmatch 'SETUP COMPLETE *\r?\n') { $all.own += 'the run did not end as a full success' }
if ($console.own -match 'NOTE: (rename )?calendar\.py') { $all.own += 'the briefing asks for a rename that is not needed' }

# --- blame: no EXE, the program ran with Python, and the briefing names the file
if ($exe.blame -ne 'no EXE' -or (Read-Text (Join-Path $dirs.blame '~run.out.txt')) -notmatch 'BLAME 4') { $all.blame += 'premise: this is not a run without an EXE whose program works' }
$note.blame = @(Get-Note $console.blame 'NOTE: random.py may be the reason there is no .exe.')
if ($note.blame.Count -eq 0) { $all.blame += 'the briefing does not name random.py as the possible reason' }

# --- helpers: uv makes the environment as in any other folder, and re.py never ran
if ($exe.helpers -notmatch "^PATTERN \['a', 'a', 'a'\]$") { $all.helpers += 'the EXE does not work: ' + $exe.helpers }
if ($console.helpers -notmatch 'SETUP COMPLETE *\r?\n') { $all.helpers += 'the run did not end as a full success' }
if (($console.helpers + (Read-Text (Join-Path $dirs.helpers '~setup.log'))) -match 'PRACTICE_RAN') { $all.helpers += 'setup ran re.py' }
if ($console.helpers -match 'UV_FALLBACK') { $all.helpers += 'uv could not make the environment' }

foreach ($k in @('practice', 'old', 'own', 'blame', 'helpers')) {
    Write-Host ('=== names of modules, {0}: {1} problem(s), EXE: {2} ===' -f $k, $all[$k].Count, $exe[$k])
    foreach ($p in $all[$k]) { Write-Host ('problem: ' + $p) }
    foreach ($l in $note[$k]) { Write-Host $l }
}

Write-NdjsonRow ([ordered]@{
    id = 'self.stdnames.practice'; req = 'REQ-007.22, REQ-007.24, REQ-016.30'; pass = ($all.practice.Count -eq 0)
    desc = 'A program that needs random gets a working EXE although an old exercise called random.py is next to it, setup never runs that file, and the briefing says to rename it'
    details = [ordered]@{ problems = @($all.practice); exe = $exe.practice; note = @($note.practice); withPython = $before; afterRename = $after }
})
Write-NdjsonRow ([ordered]@{
    id = 'self.stdnames.old'; req = 'REQ-007.22'; pass = ($all.old.Count -eq 0)
    desc = 'The same with Python 3.10, which has no option -P'
    details = [ordered]@{ problems = @($all.old); exe = $exe.old; note = @($note.old) }
})
Write-NdjsonRow ([ordered]@{
    id = 'self.stdnames.own'; req = 'REQ-007.23, REQ-016.31'; pass = ($all.own.Count -eq 0)
    desc = 'A program that uses functions of its own calendar.py gets an EXE that holds that file, and no note'
    details = [ordered]@{ problems = @($all.own); exe = $exe.own }
})
Write-NdjsonRow ([ordered]@{
    id = 'self.stdnames.blame'; req = 'REQ-016.32'; pass = ($all.blame.Count -eq 0)
    desc = 'When a random.py that the program uses as its own stops the build, the briefing names it'
    details = [ordered]@{ problems = @($all.blame); exe = $exe.blame; note = @($note.blame) }
})
Write-NdjsonRow ([ordered]@{
    id = 'self.stdnames.helpers'; req = 'REQ-007.22'; pass = ($all.helpers.Count -eq 0)
    desc = 'A practice file called re.py is not run by the helpers of setup, so what it prints is not taken for a Python version'
    details = [ordered]@{ problems = @($all.helpers); exe = $exe.helpers }
})
if (($all.practice.Count + $all.old.Count + $all.own.Count + $all.blame.Count + $all.helpers.Count) -gt 0) { exit 1 }
exit 0
