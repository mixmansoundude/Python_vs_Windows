# ASCII only
# selfapps_args_hint.ps1 - README REQ-016.10 to REQ-016.13: the argument hint after a failed check run.
#
# The check run of a fresh build sends the program's output to ~run.out.txt and ~run.err.txt, not to the window, so a person
# who double-clicked run_setup.bat never sees the program's own "usage:" line or the EOFError of an input() that got no
# keyboard. :pfb_args_hint reads the saved ~run.err.txt (the pattern of CLAUDE.md Item 97 follow-up (a)) and, in the caveat
# briefing, says first how to pass launch arguments through the bootstrapper and then quotes at most two of the program's own
# lines. Seven default bootstraps, each in its own folder, of a program that fails its check run:
#
#   args     argparse with one required argument, started with none: the hint opens with the usage message NOTE, shows the
#            reminder 'Usage: run_setup.bat "app.py" [arguments for your program]' before the program's lines, and quotes
#            the program's "usage:" line and its "error: the following arguments are required: infile" line
#   input    input() with closed standard input: the hint says the program waited for keyboard input, shows the same
#            reminder, and quotes "EOFError: EOF when reading a line"
#   nomatch  a program that prints a line and exits with 3: no hint at all (the precondition is the same caveat briefing,
#            REQ-016.13)
#   noexe    the args program with both builds forced to fail (HP_TEST_FORCE_PYINSTALLER_FAIL, HP_TEST_FORCE_NUITKA_FAIL), so
#            the interpreter run is the check run and the hint must stand in the no-EXE briefing (REQ-016.11)
#   argv     reads sys.argv[1] and is started with no argument (REQ-016.14, the image_to_pdf_argv program of Item 136): the
#            hint names sys.argv, shows the same reminder, and quotes the sys.argv[1] source line and the IndexError line
#   xlrd     writes a minimal .xlsx with zipfile and opens it with xlrd (requirements.txt names xlrd; REQ-016.15 to .18, the
#            excel_read_xlrd program of Item 136): the hint says xlrd 2.0 and later read only .xls, quotes the
#            XLRDError line, names xlrd==1.2.0, openpyxl and the defusedxml caveat, and shows no launch-argument reminder
#   printed  checks sys.argv itself and prints "Usage: convert <input_file.json>" to standard output (REQ-016.21, the
#            json_to_csv_drop program of PR #604): the usage message NOTE, the reminder, its usage line, and ~run.out.txt for the rest
#
# args, argv and printed must also say that a file can be dropped onto dist\<name>.exe (REQ-016.22), and the other cases must
# not: noexe has no EXE, input and xlrd are about something else. For printed the advice is tried: the EXE is started once more
# with the full path of orders.json as its only argument, the way Explorer starts it, and must write orders.txt next to it.
#
# Each case also needs its briefing on the console (SETUP COMPLETE -- WITH A CAVEAT, or for noexe NO STANDALONE .EXE -- AND
# WE CAN'T CONFIRM YOUR CODE RAN CLEANLY), so a run that never reached the briefing cannot pass, and the hint cases need the
# setup log line that names the kind. Each program writes a line to ~ah_starts.txt at an absolute path before anything else,
# and every case needs exactly one start: the hint reads the saved file and starts nothing (REQ-016.12). One row,
# self.postflight.argshint, passes only when all seven cases have no problem. tests/test_args_hint.py replays the real lines
# of :pfb_args_hint on the stderr of the same programs.
#
# derived requirement: ids and req tags stay literal at each Write-NdjsonRow call site (tools/check_ndjson_registry.py and the
# requirement-trace tests scan text, not PowerShell).
#
# Lane: contract-uv only (the lane with the most wall-clock headroom). The programs use the standard library only, except
# the xlrd case, which installs xlrd from its requirements.txt.
# Emits: self.postflight.argshint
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
    Write-NdjsonRow ([ordered]@{ id = 'self.postflight.argshint'; req = 'REQ-016.10, REQ-016.11, REQ-016.12, REQ-016.13, REQ-016.14, REQ-016.15, REQ-016.16, REQ-016.17, REQ-016.18, REQ-016.19, REQ-016.21, REQ-016.22'; pass = $true; desc = 'Argument hint after a failed check run (skipped on non-Windows)'; details = [ordered]@{ skip = $true; reason = 'non-windows-host' } })
    exit 0
}
$batchPath = Join-Path $repo 'run_setup.bat'
if (-not (Test-Path $batchPath)) {
    Write-NdjsonRow ([ordered]@{ id = 'self.postflight.argshint'; req = 'REQ-016.10, REQ-016.11, REQ-016.12, REQ-016.13, REQ-016.14, REQ-016.15, REQ-016.16, REQ-016.17, REQ-016.18, REQ-016.19, REQ-016.21, REQ-016.22'; pass = $false; desc = 'Argument hint after a failed check run: run_setup.bat not found'; details = [ordered]@{ error = 'run_setup.bat not found at ' + $batchPath } })
    exit 1
}

$utf8 = New-Object System.Text.UTF8Encoding($false)
# A hang must be a red row; a bootstrap of a tiny program with the build needs a few minutes at most.
$runTimeoutMs = 900000
# Each program gets a first line that appends to its ledger (written in front of it per case, see the loop below).
$argsProgram = "import argparse`np = argparse.ArgumentParser()`np.add_argument('infile')`nargs = p.parse_args()`nprint('ARGSHINT_RAN', args.infile)`n"
$programs = [ordered]@{
    args    = $argsProgram
    input   = "name = input('Your name: ')`nprint('hello', name)`n"
    nomatch = "import sys`nprint('ARGSHINT_NOMATCH', flush=True)`nsys.exit(3)`n"
    noexe   = $argsProgram
    argv    = "import sys`nfilepath = sys.argv[1]`nprint('ARGSHINT_ARGV', filepath)`n"
    xlrd    = "import zipfile`nimport xlrd`nzipfile.ZipFile('book.xlsx', 'w').writestr('xl/workbook.xml', '<x/>')`nwb = xlrd.open_workbook('book.xlsx')`nprint('ARGSHINT_XLRD', wb.nsheets)`n"
    printed = "import sys`nif len(sys.argv) < 2:`n    print('Usage: convert <input_file.json>')`n    sys.exit(1)`nopen(sys.argv[1][:-5] + '.txt', 'w').write(open(sys.argv[1]).read())`n"
}
# Files a case needs beside app.py.
$caseFiles = @{
    xlrd = [ordered]@{ 'requirements.txt' = "xlrd`n" }
}
# The settings that make a case: noexe fails both builds so that no EXE exists; every other case clears them.
$caseVars = @{
    noexe = [ordered]@{ HP_TEST_FORCE_PYINSTALLER_FAIL = '1'; HP_TEST_FORCE_NUITKA_FAIL = '1' }
}
$noExeHeading = "NO STANDALONE .EXE -- AND WE CAN'T CONFIRM YOUR CODE RAN CLEANLY"
$reminderRx = '^\s+Usage: run_setup\.bat "[^"]*app\.py" \[arguments for your program\]\s*$'

function Read-Text {
    param([string]$Path)
    if (-not (Test-Path -LiteralPath $Path)) { return '' }
    try { return [System.IO.File]::ReadAllText($Path) } catch { return '' }
}

function Get-Excerpt {
    param([string]$Text, [int]$Count)
    $all = @(([string]$Text) -split "`r?`n" | Where-Object { $_ -ne '' })
    if ($all.Count -le $Count) { return $all }
    return $all[($all.Count - $Count)..($all.Count - 1)]
}

# One default bootstrap of app.py in $Dir with closed standard input. Every setting that could start, skip or answer for the
# program is named, so the runner's own settings cannot decide the result. Never throws.
function Invoke-Run {
    param([string]$Dir, $Extra)
    $res = [ordered]@{ Finished = $false; Exit = -1; Console = ''; Setup = ''; Error = '' }
    try {
        $logName = '~ah_console.log'
        $wrapper = Join-Path $Dir '~ah_launch.cmd'
        $vars = [ordered]@{
            HP_SKIP_PIPREQS = '1'; HP_SKIP_AUTOPEP_DISCOVERY = '1'; HP_SKIP_NIVISA = '1'
            HP_SKIP_ENTRY_SMOKE = ''; HP_SKIP_EXE_SMOKERUN = ''; HP_TEST_FORCE_EMIT_FAIL = ''; HP_TEST_REPAIR_ANSWER = ''
            HP_TEST_LASTCHANCE_ANSWER = ''; HP_TEST_CHECKPOINT_ANSWER = ''; HP_TEST_RTM_ANSWER = ''; HP_PVW_KNOWN_IDEMPOTENT = ''
            PVW_BUILDER = ''; PVW_PROVIDER = ''
            HP_TEST_FORCE_PYINSTALLER_FAIL = ''; HP_TEST_FORCE_NUITKA_FAIL = ''
        }
        if ($Extra) { foreach ($k in @($Extra.Keys)) { $vars[$k] = [string]$Extra[$k] } }
        if (-not [Environment]::GetEnvironmentVariable('HP_CI_LANE')) { $vars['HP_CI_LANE'] = 'test' }
        $lines = New-Object System.Collections.ArrayList
        [void]$lines.Add('@echo off')
        foreach ($k in @($vars.Keys)) {
            if ($k -notmatch '^[A-Za-z0-9_]+$' -or ([string]$vars[$k]) -notmatch '^[A-Za-z0-9_.=-]*$') { throw "unsafe variable $k" }
            [void]$lines.Add(('set "{0}={1}"' -f $k, $vars[$k]))
        }
        [void]$lines.Add("call run_setup.bat app.py > $logName 2>&1 < nul")
        [void]$lines.Add('exit /b %ERRORLEVEL%')
        Set-Content -LiteralPath $wrapper -Value $lines.ToArray() -Encoding ASCII
        $saved = @{}
        foreach ($k in @($vars.Keys)) {
            $saved[$k] = [Environment]::GetEnvironmentVariable($k)
            if ([string]$vars[$k] -eq '') { Remove-Item -LiteralPath ('Env:' + $k) -ErrorAction SilentlyContinue } else { [Environment]::SetEnvironmentVariable($k, [string]$vars[$k]) }
        }
        try {
            $p = Start-Process -FilePath 'cmd.exe' -ArgumentList @('/c', 'call ~ah_launch.cmd') -WorkingDirectory $Dir -NoNewWindow -PassThru
            $null = $p.Handle   # keeps ExitCode readable after WaitForExit(ms)
            if ($p.WaitForExit($runTimeoutMs)) {
                $res.Finished = $true
                $res.Exit = $p.ExitCode
            } else {
                & taskkill.exe /F /T /PID $p.Id 2>&1 | Out-Null
                $null = $p.WaitForExit(30000)
            }
        } finally {
            foreach ($k in @($saved.Keys)) {
                if ($null -eq $saved[$k]) { Remove-Item -LiteralPath ('Env:' + $k) -ErrorAction SilentlyContinue } else { [Environment]::SetEnvironmentVariable($k, [string]$saved[$k]) }
            }
        }
        $res.Console = Read-Text (Join-Path $Dir $logName)
        $res.Setup = Read-Text (Join-Path $Dir '~setup.log')
    } catch {
        $res.Error = [string]$_.Exception.Message
    }
    return [pscustomobject]$res
}

# What is wrong with the hint of one case. $Case is args, input, nomatch, noexe, argv, xlrd or printed; $Starts is the number of lines in the
# program's ledger. Returns a list of problems (empty when right).
function Get-ArgsHintProblems {
    param([string]$Case, $Run, [int]$Starts)
    $out = New-Object System.Collections.ArrayList
    if (-not $Run.Finished) { return @('the bootstrap did not finish within the time limit') }
    $console = [string]$Run.Console
    $heading = if ($Case -eq 'noexe') { $noExeHeading } else { 'SETUP COMPLETE -- WITH A CAVEAT' }
    if ($console -notmatch [regex]::Escape($heading)) {
        return @('the briefing heading (' + $heading + ') is not on the console, so the run never reached the state under test')
    }
    if ($Starts -ne 1) { [void]$out.Add(('the program was started {0} times; the hint must start nothing, so a failed check run is one start' -f $Starts)) }
    $kind = if ($Case -eq 'noexe' -or $Case -eq 'printed') { 'args' } else { $Case }
    $restName = if ($Case -eq 'printed') { 'rest of its output is in ~run.out.txt' } else { 'rest of its error output is in ~run.err.txt' }
    $wantReminder = ($kind -ne 'xlrd')
    $all = @($console -split "`r?`n")
    $note = -1
    for ($i = 0; $i -lt $all.Count; $i++) { if ($all[$i] -match '^\s*NOTE: your program ') { $note = $i; break } }
    $intro = -1
    for ($i = 0; $i -lt $all.Count; $i++) { if ($all[$i].Trim() -eq 'Your program printed:') { $intro = $i; break } }
    if ($Case -eq 'nomatch') {
        if ($note -ge 0) { [void]$out.Add('a hint was printed for a program with neither pattern: ' + $all[$note]) }
        if ($intro -ge 0) { [void]$out.Add('program lines were quoted for a program with neither pattern') }
        if ($Run.Setup -match 'argument hint printed') { [void]$out.Add('the setup log names an argument hint for a program with neither pattern') }
        return $out.ToArray()
    }
    $noteRx = switch ($kind) { 'args' { 'printed a usage message' } 'input' { 'waited for keyboard input' } 'argv' { 'sys\.argv' } default { 'xlrd 2\.0 and later read only \.xls' } }
    if ($note -lt 0) { return @('no NOTE line of the hint was printed') }
    if ($all[$note] -notmatch $noteRx) { [void]$out.Add('the NOTE line does not say ' + $noteRx + ': ' + $all[$note]) }
    $rem = -1
    for ($i = $note + 1; $i -lt [Math]::Min($all.Count, $note + 4); $i++) { if ($all[$i] -match $reminderRx) { $rem = $i; break } }
    if ($wantReminder -and $rem -lt 0) { [void]$out.Add('the reminder of how to pass arguments does not follow the NOTE line within two lines') }
    if (-not $wantReminder -and $console -match 'Usage: run_setup\.bat "[^"]*app\.py"') { [void]$out.Add('the ' + $kind + ' hint shows the launch-argument reminder, which does not apply to it') }
    if ($kind -eq 'xlrd' -and ($console -notmatch 'or have the program read \.xlsx with openpyxl or pandas' -or $console -notmatch 'make xlrd==1\.2\.0 the only xlrd line in requirements\.txt' -or $console -notmatch 'xlrd 1\.2\.0 fails on Python 3\.9 and later when the defusedxml package is installed')) { [void]$out.Add('the xlrd hint does not name xlrd==1.2.0 in requirements.txt, openpyxl and pandas for .xlsx files, or the defusedxml caveat') }
    # The work folder is named like the case, so the EXE is dist\<case>.exe.
    $dropSeen = $console.Contains('the EXE may already work: drop the file onto dist\' + $Case + '.exe.')
    $wantDrop = @('args', 'argv', 'printed') -contains $Case
    if ($wantDrop -and -not $dropSeen) { [void]$out.Add('the hint does not say that a file can be dropped onto dist\' + $Case + '.exe') }
    if (-not $wantDrop -and $console -match 'drop the file onto') { [void]$out.Add('the hint speaks of dropping a file onto the EXE, which does not apply to ' + $Case) }
    if ($intro -lt 0) {
        [void]$out.Add('the hint does not introduce the program''s lines with "Your program printed:"')
        return $out.ToArray()
    }
    if ($rem -ge 0 -and $rem -gt $intro) { [void]$out.Add('the reminder comes after the program''s lines') }
    $quoted = New-Object System.Collections.ArrayList
    for ($i = $intro + 1; $i -lt $all.Count; $i++) {
        if ($all[$i].Contains($restName)) { break }
        [void]$quoted.Add([string]$all[$i])
        if ($quoted.Count -gt 3) { break }
    }
    if ($quoted.Count -gt 2) { [void]$out.Add(('the hint quotes {0} or more program lines; at most 2' -f $quoted.Count)) }
    $joined = (@($quoted.ToArray()) -join "`n")
    if ($kind -eq 'args') {
        if ($joined -notmatch '(?m)^\s+usage: ') { [void]$out.Add('the program''s usage: line was not quoted') }
        if ($Case -eq 'printed') {
            if (-not $joined.Contains('Usage: convert <input_file.json>')) { [void]$out.Add('the usage line of standard output was not quoted as it is') }
        } elseif ($joined -notmatch 'error: the following arguments are required: infile') { [void]$out.Add('the program''s error line was not quoted') }
    } elseif ($kind -eq 'input') {
        if ($joined -notmatch '(?m)^\s+EOFError: EOF when reading a line') { [void]$out.Add('the EOFError line was not quoted') }
    } elseif ($kind -eq 'argv') {
        if ($joined -notmatch 'filepath = sys\.argv\[1\]') { [void]$out.Add('the program''s sys.argv[1] line was not quoted') }
        if ($joined -notmatch '(?m)^\s+IndexError: list index out of range') { [void]$out.Add('the IndexError line was not quoted') }
    } else {
        if ($joined -notmatch 'XLRDError: Excel xlsx file; not supported') { [void]$out.Add('the XLRDError line was not quoted') }
    }
    if (-not $console.Contains($restName)) { [void]$out.Add('the hint does not end with: ' + $restName) }
    if ($Run.Setup -notmatch [regex]::Escape('[INFO] REQ-016: argument hint printed after the failed check run (' + $kind + ')')) {
        [void]$out.Add('the setup log does not have the argument hint line for ' + $kind)
    }
    return $out.ToArray()
}

# Starts the finished EXE the way Explorer does when a file is dropped on it: the full path is the only argument. The file sits
# in a folder with a space in its name. Returns a list of problems.
function Get-DropProblems {
    param([string]$Dir)
    try {
        $exe = Join-Path $Dir 'dist\printed.exe'
        if (-not (Test-Path -LiteralPath $exe)) { return @('dist\printed.exe does not exist, so no file could be dropped on it') }
        $files = Join-Path $Dir 'my files'
        New-Item -ItemType Directory -Force -Path $files | Out-Null
        $data = Join-Path $files 'orders.json'
        [System.IO.File]::WriteAllText($data, '[1, 2]', $utf8)
        $p = Start-Process -FilePath $exe -ArgumentList ('"' + $data + '"') -WorkingDirectory $files -NoNewWindow -PassThru
        $null = $p.Handle
        if (-not $p.WaitForExit(120000)) {
            & taskkill.exe /F /T /PID $p.Id 2>&1 | Out-Null
            return @('the EXE did not end after a file was dropped on it')
        }
        if ($p.ExitCode -ne 0) { return @('the EXE exited with ' + $p.ExitCode + ' when a file was dropped on it') }
        if ((Read-Text (Join-Path $files 'orders.txt')) -ne '[1, 2]') { return @('the EXE did not write orders.txt from the dropped orders.json') }
    } catch {
        return @('dropping a file on the EXE failed: ' + $_.Exception.Message)
    }
    return @()
}

$root = Join-Path $here '~selftest_argshint'
if (Test-Path -LiteralPath $root) { Remove-Item -LiteralPath $root -Recurse -Force }
New-Item -ItemType Directory -Force -Path $root | Out-Null

$details = [ordered]@{}
$allProblems = New-Object System.Collections.ArrayList
foreach ($case in @($programs.Keys)) {
    $dir = Join-Path $root $case
    New-Item -ItemType Directory -Force -Path $dir | Out-Null
    Copy-Item -LiteralPath $batchPath -Destination $dir -Force
    $ledger = Join-Path $dir '~ah_starts.txt'
    if ($ledger.Contains("'")) { throw 'the work folder path holds an apostrophe' }
    $first = "open(r'" + $ledger + "', 'a').write('start\n')`n"
    [System.IO.File]::WriteAllText((Join-Path $dir 'app.py'), $first + [string]$programs[$case], $utf8)
    if ($caseFiles.ContainsKey($case)) {
        foreach ($f in @($caseFiles[$case].Keys)) { [System.IO.File]::WriteAllText((Join-Path $dir $f), [string]$caseFiles[$case][$f], $utf8) }
    }
    $run = Invoke-Run -Dir $dir -Extra $caseVars[$case]
    $starts = @((Read-Text $ledger) -split "`r?`n" | Where-Object { $_ -eq 'start' }).Count
    # The work files go up one folder under one name pattern, so the upload step needs one line for all cases.
    foreach ($pair in @(@('~ah_console.log', 'console.log'), @('~setup.log', 'setup.log'), @('~run.err.txt', 'run.err.txt'), @('~run.out.txt', 'run.out.txt'), @('~ah_starts.txt', 'starts.txt'))) {
        $src = Join-Path $dir $pair[0]
        if (Test-Path -LiteralPath $src) { Copy-Item -LiteralPath $src -Destination (Join-Path $root ('~ah_' + $case + '_' + $pair[1])) -Force }
    }
    $problems = @(Get-ArgsHintProblems -Case $case -Run $run -Starts $starts)
    # after the count above, because this start is the test's own
    if ($case -eq 'printed') { $problems = @($problems) + @(Get-DropProblems -Dir $dir) }
    Write-Host ("=== argument hint, case {0}: finished={1} exit={2} starts={3} problems={4} ===" -f $case, $run.Finished, $run.Exit, $starts, $problems.Count)
    foreach ($p in $problems) { Write-Host ('problem: ' + $p); [void]$allProblems.Add($case + ': ' + $p) }
    if ($run.Error) { Write-Host ('error: ' + $run.Error) }
    $details[$case] = [ordered]@{
        finished = [bool]$run.Finished; exitCode = $run.Exit; starts = $starts; problems = @($problems)
        excerpt = $(if ($problems.Count -eq 0) { @() } else { @(Get-Excerpt $run.Console 45) })
    }
}

$pass = ($allProblems.Count -eq 0)
Write-NdjsonRow ([ordered]@{
    id      = 'self.postflight.argshint'
    req     = 'REQ-016.10, REQ-016.11, REQ-016.12, REQ-016.13, REQ-016.14, REQ-016.15, REQ-016.16, REQ-016.17, REQ-016.18, REQ-016.19, REQ-016.21, REQ-016.22'
    pass    = $pass
    desc    = 'After a failed check run, the caveat and no-EXE briefings remind how to pass launch arguments and quote the program''s own usage or EOFError line, start nothing, and print nothing extra otherwise'
    details = [ordered]@{ problems = @($allProblems.ToArray()); cases = $details }
})

if (-not $pass) { exit 1 }
exit 0
