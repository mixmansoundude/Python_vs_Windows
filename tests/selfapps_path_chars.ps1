# ASCII only
# selfapps_path_chars.ps1 - program folders and file names that cmd.exe reads as part of its own syntax.
#
# run_setup.bat is a batch file, so a ")" in a path can close one of its ( ) blocks early (cmd stops with "... was unexpected at this
# time.") and a "&" in a path can end a command in the middle of a line. A person cannot be expected to know either: "New folder (2)",
# "app (1).py" (what a second download is called) and "Sales & Marketing" are ordinary names. Each case has its own folder and its own
# row, so that one failure cannot hide another. Nothing is skipped that a user would get.
#
#   self.pathchars.folder     REQ-001.1  a program in "New folder (2)" is set up and run, and the next run (the cached EXE) runs it too
#   self.pathchars.drag       REQ-002.3  "app (1).py" dragged onto the bootstrapper (the full path as the first argument) runs that file
#                                        and not the app.py beside it
#   self.pathchars.ampersand  REQ-001.1  a program in "Sales & Marketing" is set up and run, also with a second file dragged in and the
#                                        extra diagnostic run accepted; no line of the console or the setup log is cut at the "&" and
#                                        cmd reports no command it cannot find
#   self.pathchars.semicolon  REQ-002.3  ";name.py", given by its bare name, is the program that runs and is named, also in the extra
#                                        diagnostic run. A for /f loop reads a line that starts with ";" as a comment unless it sets
#                                        eol, so a loop added for ")" and "&" can drop this name
#   self.pathchars.summary    REQ-005    ~pipreqs.summary.txt holds one Phase line with its whole note (the note has parentheses). The
#                                        folder has an ordinary name; the dependency scan is switched off (HP_SKIP_PIPREQS) because an
#                                        ordinary scan writes a Phase line with no note. The control the "&" row compares with is a
#                                        separate ordinary run
#   self.pathchars.caret      REQ-001.1  the real :log and :die blocks, cut out of run_setup.bat, print a message that holds "^" and
#                                        "&" as it is, on the console and in the log file. No bootstrap: CALL doubles every caret on the
#                                        way in and the echo halves it, so these routines must not escape a caret a second time
#
# A run passes only if it ended with exit code 0 and state ok and the program's own output is there, so a bootstrap that stopped early
# cannot pass. The judging lives in functions that take plain values and return a list of problems.
#
# derived requirement: ids and req tags stay literal at each Write-NdjsonRow call site (tools/check_ndjson_registry.py and the
# requirement-trace tests scan text, not PowerShell).
#
# Lane: contract-uv only, gating from its first run (AGENTS.md "New tests gate immediately").
# Emits: self.pathchars.folder, self.pathchars.drag, self.pathchars.ampersand, self.pathchars.semicolon, self.pathchars.summary,
#        self.pathchars.caret
param()
$ErrorActionPreference = 'Continue'
$here = $PSScriptRoot
$repo = Split-Path -Path $here -Parent
$nd   = Join-Path $here '~test-results.ndjson'
$ciNd = Join-Path $repo 'ci_test_results.ndjson'
if (-not (Test-Path $nd))   { New-Item -ItemType File -Path $nd   -Force | Out-Null }
if (-not (Test-Path $ciNd)) { New-Item -ItemType File -Path $ciNd -Force | Out-Null }
$utf8 = New-Object System.Text.UTF8Encoding($false)
$runTimeoutMs = 15 * 60 * 1000

function Write-NdjsonRow {
    param([hashtable]$Row)
    $lane = [Environment]::GetEnvironmentVariable('HP_CI_LANE')
    if ($lane -and -not $Row.ContainsKey('lane')) { $Row['lane'] = $lane }
    $json = $Row | ConvertTo-Json -Compress -Depth 8
    Add-Content -LiteralPath $nd   -Value $json -Encoding Ascii
    Add-Content -LiteralPath $ciNd -Value $json -Encoding Ascii
}

if ([System.Environment]::OSVersion.Platform -ne [System.PlatformID]::Win32NT) {
    Write-NdjsonRow ([ordered]@{ id = 'self.pathchars.folder'; req = 'REQ-001.1'; pass = $true; desc = 'A program in "New folder (2)" is set up and run (skipped on non-Windows)'; details = [ordered]@{ skip = $true; reason = 'non-windows-host' } })
    Write-NdjsonRow ([ordered]@{ id = 'self.pathchars.drag'; req = 'REQ-002.3'; pass = $true; desc = 'A dragged "app (1).py" runs (skipped on non-Windows)'; details = [ordered]@{ skip = $true; reason = 'non-windows-host' } })
    Write-NdjsonRow ([ordered]@{ id = 'self.pathchars.ampersand'; req = 'REQ-001.1'; pass = $true; desc = 'A program in "Sales & Marketing" is set up and run with whole console lines (skipped on non-Windows)'; details = [ordered]@{ skip = $true; reason = 'non-windows-host' } })
    Write-NdjsonRow ([ordered]@{ id = 'self.pathchars.semicolon'; req = 'REQ-002.3'; pass = $true; desc = 'A ";name.py" given by its bare name runs (skipped on non-Windows)'; details = [ordered]@{ skip = $true; reason = 'non-windows-host' } })
    Write-NdjsonRow ([ordered]@{ id = 'self.pathchars.summary'; req = 'REQ-005'; pass = $true; desc = 'The dependency scan summary holds one whole Phase line (skipped on non-Windows)'; details = [ordered]@{ skip = $true; reason = 'non-windows-host' } })
    Write-NdjsonRow ([ordered]@{ id = 'self.pathchars.caret'; req = 'REQ-001.1'; pass = $true; desc = 'A message with a caret and an ampersand is printed as it is (skipped on non-Windows)'; details = [ordered]@{ skip = $true; reason = 'non-windows-host' } })
    exit 0
}
$batchPath = Join-Path $repo 'run_setup.bat'
if (-not (Test-Path $batchPath)) {
    Write-NdjsonRow ([ordered]@{ id = 'self.pathchars.folder'; req = 'REQ-001.1'; pass = $false; desc = 'A program in "New folder (2)" is set up and run: run_setup.bat not found'; details = [ordered]@{ error = 'run_setup.bat not found' } })
    Write-NdjsonRow ([ordered]@{ id = 'self.pathchars.drag'; req = 'REQ-002.3'; pass = $false; desc = 'A dragged "app (1).py" runs: run_setup.bat not found'; details = [ordered]@{ error = 'run_setup.bat not found' } })
    Write-NdjsonRow ([ordered]@{ id = 'self.pathchars.ampersand'; req = 'REQ-001.1'; pass = $false; desc = 'A program in "Sales & Marketing" is set up and run: run_setup.bat not found'; details = [ordered]@{ error = 'run_setup.bat not found' } })
    Write-NdjsonRow ([ordered]@{ id = 'self.pathchars.semicolon'; req = 'REQ-002.3'; pass = $false; desc = 'A ";name.py" given by its bare name runs: run_setup.bat not found'; details = [ordered]@{ error = 'run_setup.bat not found' } })
    Write-NdjsonRow ([ordered]@{ id = 'self.pathchars.summary'; req = 'REQ-005'; pass = $false; desc = 'The dependency scan summary holds one whole Phase line: run_setup.bat not found'; details = [ordered]@{ error = 'run_setup.bat not found' } })
    Write-NdjsonRow ([ordered]@{ id = 'self.pathchars.caret'; req = 'REQ-001.1'; pass = $false; desc = 'A message with a caret and an ampersand is printed as it is: run_setup.bat not found'; details = [ordered]@{ error = 'run_setup.bat not found' } })
    exit 1
}

function Read-Text {
    param([string]$Path)
    if (Test-Path -LiteralPath $Path) {
        $t = Get-Content -LiteralPath $Path -Raw -ErrorAction SilentlyContinue
        if ($t) { return [string]$t }
    }
    return ''
}

function Get-Lines {
    param([string]$Text)
    return @(([string]$Text) -split "`r?`n")
}

# The last lines of a text, printable ASCII only, so a row can carry what a failed run said.
function Get-Excerpt {
    param([string]$Text, [int]$Count)
    $lines = @(Get-Lines $Text | Where-Object { $_.Trim() -ne '' } | Select-Object -Last $Count)
    return @($lines | ForEach-Object { $c = ($_ -replace '[^\x20-\x7e]', '?'); if ($c.Length -gt 300) { $c.Substring(0, 300) } else { $c } })
}

function Get-MatchCount {
    param([string]$Text, [string]$Needle)
    return @(Get-Lines $Text | Where-Object { $_.IndexOf($Needle, [System.StringComparison]::OrdinalIgnoreCase) -ge 0 }).Count
}

# What is wrong with one bootstrap that should have ended well. Token is what the program prints.
function Get-RunProblems {
    param($Run, [string]$Label, [string]$Token)
    $problems = New-Object System.Collections.ArrayList
    if (-not $Run.Finished) { [void]$problems.Add("$Label did not finish in time") }
    if ($Run.Exit -ne 0) { [void]$problems.Add("$Label ended with exit code $($Run.Exit)") }
    if ($Run.State -ne 'ok') { [void]$problems.Add("$Label ended with state '$($Run.State)'") }
    $bad = @(Get-Lines ($Run.Console + "`n" + $Run.Setup) | Where-Object { $_ -match 'was unexpected at this time' })
    if ($bad.Count -gt 0) { [void]$problems.Add("$Label stopped on a cmd syntax error: $($bad[0].Trim())") }
    if (([string]$Run.Out).IndexOf($Token) -lt 0) { [void]$problems.Add("$Label never ran the program (no $Token in its output)") }
    return @($problems.ToArray())
}

function Get-DragProblems {
    param($Run, [string]$Dragged, [string]$Token, [string]$OtherToken)
    $problems = New-Object System.Collections.ArrayList
    foreach ($p in @(Get-RunProblems -Run $Run -Label 'the dragged run' -Token $Token)) { [void]$problems.Add($p) }
    if (([string]$Run.Out).IndexOf($OtherToken) -ge 0) { [void]$problems.Add('the file beside the dragged one ran instead') }
    if ((Get-MatchCount $Run.Console ('Using drag-and-drop file: ' + $Dragged)) -lt 1) { [void]$problems.Add('the console never names the whole dragged file') }
    return @($problems.ToArray())
}

# Every wanted text must be on some line of Text, whole. A line cut at the "&" lacks the end of it.
function Get-CutLineProblems {
    param([string]$Text, [string]$Where, [string[]]$Wanted)
    $problems = New-Object System.Collections.ArrayList
    foreach ($w in @($Wanted)) {
        if ((Get-MatchCount $Text $w) -lt 1) { [void]$problems.Add("$Where has no whole line with: $w") }
    }
    return @($problems.ToArray())
}

# cmd's own two complaints about a command that was cut out of a line. The second can be printed on an ordinary run too, so only
# more of it than the control run printed counts.
function Get-StrayCommandProblems {
    param($Run, [string]$Label, [int]$ControlPathCount)
    $problems = New-Object System.Collections.ArrayList
    $text = [string]$Run.Console + "`n" + [string]$Run.Setup
    $bad = @(Get-Lines $text | Where-Object { $_ -match 'is not recognized as an internal or external command' })
    if ($bad.Count -gt 0) { [void]$problems.Add("$Label printed $($bad.Count) 'not recognized' line(s), first: $($bad[0].Trim())") }
    $n = Get-MatchCount $text 'cannot find the path'
    if ($n -gt $ControlPathCount) { [void]$problems.Add("$Label printed 'cannot find the path' $n time(s), the control run $ControlPathCount") }
    return @($problems.ToArray())
}

function Get-SummaryProblems {
    param([string]$Summary)
    $problems = New-Object System.Collections.ArrayList
    if (([string]$Summary).Trim() -eq '') { [void]$problems.Add('~pipreqs.summary.txt is missing or empty'); return @($problems.ToArray()) }
    $phase = @(Get-Lines $Summary | Where-Object { $_.StartsWith('Phase:') })
    if ($phase.Count -ne 1) { [void]$problems.Add("the summary has $($phase.Count) Phase lines, not one") }
    if ($phase.Count -ge 1) {
        $first = $phase[0].TrimEnd()
        if ($first.IndexOf('(') -lt 0) { [void]$problems.Add("the Phase line carries no note in parentheses, so this run shows nothing: $first") }
        elseif (-not $first.EndsWith(')')) { [void]$problems.Add("the Phase line is cut short: $first") }
    }
    return @($problems.ToArray())
}

# What is wrong with a run of a file whose name starts with ";", given by its bare name.
function Get-SemicolonProblems {
    param($Run, [string]$Name, [string]$Token, [string]$OtherToken)
    $problems = New-Object System.Collections.ArrayList
    foreach ($p in @(Get-DragProblems -Run $Run -Dragged $Name -Token $Token -OtherToken $OtherToken)) { [void]$problems.Add($p) }
    $chosen = @(Get-Lines $Run.Console | Where-Object { $_.StartsWith('Chosen entry: ') -and $_.TrimEnd().EndsWith($Name) })
    if ($chosen.Count -lt 1) { [void]$problems.Add('the console has no "Chosen entry:" line with the file name') }
    if (([string]$Run.CheckpointOut).IndexOf($Token) -lt 0) { [void]$problems.Add('the extra diagnostic run did not run the file') }
    return @($problems.ToArray())
}

# One bootstrap of the folder. FileArg is a file of that folder handed over as its full path (what a drag gives), or as its bare
# name with -Bare (what a person types), or empty.
function Invoke-Run {
    param([string]$Dir, [string]$FileArg, [string]$LogName, [string]$CheckpointAnswer, [string]$SkipPipreqs = '', [switch]$Bare)
    $res = [ordered]@{ Finished = $false; Exit = -1; State = ''; Console = ''; Setup = ''; Out = ''; CheckpointOut = ''; Summary = ''; Error = '' }
    try {
        foreach ($old in @('~run.out.txt', '~checkpoint_run.out.txt', '~bootstrap.status.json')) {
            $oldPath = Join-Path $Dir $old
            if (Test-Path -LiteralPath $oldPath) { Remove-Item -LiteralPath $oldPath -Force }
        }
        $vars = [ordered]@{
            HP_SKIP_PIPREQS = $SkipPipreqs; HP_SKIP_NIVISA = ''; HP_SKIP_ENTRY_SMOKE = ''; HP_SKIP_EXE_SMOKERUN = ''; HP_TEST_FORCE_EMIT_FAIL = ''
            HP_TEST_REPAIR_ANSWER = ''; HP_TEST_LASTCHANCE_ANSWER = ''; HP_TEST_CHECKPOINT_ANSWER = $CheckpointAnswer; HP_TEST_RTM_ANSWER = ''
            HP_PVW_KNOWN_IDEMPOTENT = ''; PVW_BUILDER = ''; PVW_PROVIDER = ''
        }
        if (-not [Environment]::GetEnvironmentVariable('HP_CI_LANE')) { $vars['HP_CI_LANE'] = 'test' }
        $lines = New-Object System.Collections.ArrayList
        [void]$lines.Add('@echo off')
        foreach ($k in @($vars.Keys)) {
            if ($k -notmatch '^[A-Za-z0-9_]+$' -or ([string]$vars[$k]) -notmatch '^[A-Za-z0-9_.=-]*$') { throw "unsafe variable $k" }
            [void]$lines.Add(('set "{0}={1}"' -f $k, $vars[$k]))
        }
        $target = ''
        if ($FileArg) {
            if ($FileArg -notmatch '^[A-Za-z0-9_ ().;-]+$') { throw "unsafe file name $FileArg" }
            if ($Bare) { $target = ' "' + $FileArg + '"' } else { $target = ' "%~dp0' + $FileArg + '"' }
        }
        [void]$lines.Add("call run_setup.bat$target > $LogName 2>&1 < nul")
        [void]$lines.Add('exit /b %ERRORLEVEL%')
        Set-Content -LiteralPath (Join-Path $Dir '~pc_launch.cmd') -Value $lines.ToArray() -Encoding ASCII
        $saved = @{}
        foreach ($k in @($vars.Keys)) {
            $saved[$k] = [Environment]::GetEnvironmentVariable($k)
            if ([string]$vars[$k] -eq '') { Remove-Item -LiteralPath ('Env:' + $k) -ErrorAction SilentlyContinue } else { [Environment]::SetEnvironmentVariable($k, [string]$vars[$k]) }
        }
        try {
            $p = Start-Process -FilePath 'cmd.exe' -ArgumentList @('/c', 'call ~pc_launch.cmd') -WorkingDirectory $Dir -NoNewWindow -PassThru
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
        $res.Console = Read-Text (Join-Path $Dir $LogName)
        $res.Setup = Read-Text (Join-Path $Dir '~setup.log')
        $res.Out = Read-Text (Join-Path $Dir '~run.out.txt')
        $res.CheckpointOut = Read-Text (Join-Path $Dir '~checkpoint_run.out.txt')
        $res.Summary = Read-Text (Join-Path $Dir '~pipreqs.summary.txt')
        $status = Read-Text (Join-Path $Dir '~bootstrap.status.json')
        if ($status) { $res.State = [string](($status | ConvertFrom-Json).state) }
    } catch {
        $res.Error = [string]$_.Exception.Message
    }
    Write-Host ("=== {0} in {1}: finished={2} exit={3} state={4}" -f $LogName, (Split-Path -Leaf $Dir), $res.Finished, $res.Exit, $res.State)
    foreach ($l in @(Get-Excerpt $res.Console 30)) { Write-Host ('  ' + $l) }
    if ($res.Error) { Write-Host ('  error: ' + $res.Error) }
    return [pscustomobject]$res
}

# A new folder under the work root with the bootstrapper and one program per name; each program prints its own token.
function New-ProgramFolder {
    param([string]$Name, [System.Collections.IDictionary]$Programs)
    $dir = Join-Path $root $Name
    New-Item -ItemType Directory -Force -Path $dir | Out-Null
    Copy-Item -LiteralPath $batchPath -Destination $dir -Force
    foreach ($file in @($Programs.Keys)) {
        [System.IO.File]::WriteAllText((Join-Path $dir $file), ('print("' + $Programs[$file] + '")' + "`r`n"), $utf8)
    }
    return $dir
}

$root = Join-Path $here '~selftest_pathchars'
if (Test-Path -LiteralPath $root) { Remove-Item -LiteralPath $root -Recurse -Force }
New-Item -ItemType Directory -Force -Path $root | Out-Null
$anyRed = $false
$runs = New-Object System.Collections.ArrayList

# --- the control: an ordinary folder name, run the ordinary way. ---
$plain = New-ProgramFolder -Name 'plain' -Programs ([ordered]@{ 'app.py' = 'PATHCHARS_CONTROL_RAN' })
$control = Invoke-Run -Dir $plain -FileArg '' -LogName '~pc_console1.log' -CheckpointAnswer ''
[void]$runs.Add([pscustomobject]@{ Name = 'plain'; Run = $control })
$controlText = [string]$control.Console + "`n" + [string]$control.Setup
$controlPathCount = Get-MatchCount $controlText 'cannot find the path'

# --- the summary: the scan switched off gives the Phase line a note in parentheses. ---
$summaryDir = New-ProgramFolder -Name 'summary' -Programs ([ordered]@{ 'app.py' = 'PATHCHARS_SUMMARY_RAN' })
$summaryRun = Invoke-Run -Dir $summaryDir -FileArg '' -LogName '~pc_console1.log' -CheckpointAnswer '' -SkipPipreqs '1'
[void]$runs.Add([pscustomobject]@{ Name = 'summary'; Run = $summaryRun })
$summaryProblems = @(@(Get-RunProblems -Run $summaryRun -Label 'the summary run' -Token 'PATHCHARS_SUMMARY_RAN') + @(Get-SummaryProblems $summaryRun.Summary))
$summaryPass = ($summaryProblems.Count -eq 0)
if (-not $summaryPass) { $anyRed = $true }
Write-NdjsonRow ([ordered]@{
    id      = 'self.pathchars.summary'
    req     = 'REQ-005'
    pass    = $summaryPass
    desc    = 'The dependency scan summary holds one Phase line with its whole note'
    details = [ordered]@{
        problems = @($summaryProblems); state = $summaryRun.State; summary = @(Get-Excerpt $summaryRun.Summary 8)
        excerpt = $(if ($summaryPass) { @() } else { @(Get-Excerpt $summaryRun.Console 40) })
    }
})

# --- a folder name with parentheses, a first run and a run from the cached EXE ---
$folderName = 'New folder (2)'
$folderDir = New-ProgramFolder -Name $folderName -Programs ([ordered]@{ 'app.py' = 'PATHCHARS_FOLDER_RAN' })
$folder1 = Invoke-Run -Dir $folderDir -FileArg '' -LogName '~pc_console1.log' -CheckpointAnswer ''
[void]$runs.Add([pscustomobject]@{ Name = 'folder first'; Run = $folder1 })
$folderProblems = New-Object System.Collections.ArrayList
foreach ($p in @(Get-RunProblems -Run $folder1 -Label 'the first run' -Token 'PATHCHARS_FOLDER_RAN')) { [void]$folderProblems.Add($p) }
$folderExe = Test-Path -LiteralPath (Join-Path $folderDir 'dist\New_folder__2_.exe')
if (-not $folderExe) { [void]$folderProblems.Add('dist\New_folder__2_.exe was not built') }
$folder2 = Invoke-Run -Dir $folderDir -FileArg '' -LogName '~pc_console2.log' -CheckpointAnswer ''
[void]$runs.Add([pscustomobject]@{ Name = 'folder second'; Run = $folder2 })
foreach ($p in @(Get-RunProblems -Run $folder2 -Label 'the second run' -Token 'PATHCHARS_FOLDER_RAN')) { [void]$folderProblems.Add($p) }
$folderPass = ($folderProblems.Count -eq 0)
if (-not $folderPass) { $anyRed = $true }
Write-NdjsonRow ([ordered]@{
    id      = 'self.pathchars.folder'
    req     = 'REQ-001.1'
    pass    = $folderPass
    desc    = 'A program in a folder named "New folder (2)" is set up and run, and the next run runs it again'
    details = [ordered]@{
        problems = @($folderProblems.ToArray()); folder = $folderName; exe = [bool]$folderExe
        firstState = $folder1.State; firstExit = $folder1.Exit; secondState = $folder2.State; secondExit = $folder2.Exit
        excerpt = $(if ($folderPass) { @() } else { @(Get-Excerpt $folder1.Console 30) })
    }
})

# --- a dragged file whose name has parentheses ---
$dragName = 'app (1).py'
$dragDir = New-ProgramFolder -Name 'drag' -Programs ([ordered]@{ 'app.py' = 'PATHCHARS_OTHER_RAN'; 'app (1).py' = 'PATHCHARS_DRAG_RAN' })
$drag = Invoke-Run -Dir $dragDir -FileArg $dragName -LogName '~pc_console1.log' -CheckpointAnswer ''
[void]$runs.Add([pscustomobject]@{ Name = 'drag'; Run = $drag })
$dragProblems = @(Get-DragProblems -Run $drag -Dragged (Join-Path $dragDir $dragName) -Token 'PATHCHARS_DRAG_RAN' -OtherToken 'PATHCHARS_OTHER_RAN')
$dragPass = ($dragProblems.Count -eq 0)
if (-not $dragPass) { $anyRed = $true }
Write-NdjsonRow ([ordered]@{
    id      = 'self.pathchars.drag'
    req     = 'REQ-002.3'
    pass    = $dragPass
    desc    = 'A dragged file named "app (1).py" is the one that runs'
    details = [ordered]@{
        problems = @($dragProblems); file = $dragName; state = $drag.State; exit = $drag.Exit
        excerpt = $(if ($dragPass) { @() } else { @(Get-Excerpt $drag.Console 30) })
    }
})

# --- a folder name with an ampersand: a first run, then a dragged second file with the extra diagnostic run accepted ---
$ampName = 'Sales & Marketing'
$ampDir = New-ProgramFolder -Name $ampName -Programs ([ordered]@{ 'app.py' = 'PATHCHARS_AMP_APP_RAN'; 'other.py' = 'PATHCHARS_AMP_OTHER_RAN' })
$amp1 = Invoke-Run -Dir $ampDir -FileArg '' -LogName '~pc_console1.log' -CheckpointAnswer ''
[void]$runs.Add([pscustomobject]@{ Name = 'ampersand first'; Run = $amp1 })
$amp2 = Invoke-Run -Dir $ampDir -FileArg 'other.py' -LogName '~pc_console2.log' -CheckpointAnswer 'Y'
[void]$runs.Add([pscustomobject]@{ Name = 'ampersand dragged'; Run = $amp2 })
$ampProblems = New-Object System.Collections.ArrayList
foreach ($p in @(Get-RunProblems -Run $amp1 -Label 'the first run' -Token 'PATHCHARS_AMP_APP_RAN')) { [void]$ampProblems.Add($p) }
foreach ($p in @(Get-StrayCommandProblems -Run $amp1 -Label 'the first run' -ControlPathCount $controlPathCount)) { [void]$ampProblems.Add($p) }
$python = Join-Path $ampDir '.uv_env\Scripts\python.exe'
$firstConsole = @(
    ('[INFO] Workspace: ' + $ampDir), ('Interpreter: ' + $python),
    'pipreqs (direct) command: pipreqs . --force --mode compat --savepath ',
    'Pipreqs command (direct): pipreqs . --force --mode compat --savepath '
)
foreach ($p in @(Get-CutLineProblems -Text $amp1.Console -Where 'the first console' -Wanted $firstConsole)) { [void]$ampProblems.Add($p) }
foreach ($p in @(Get-CutLineProblems -Text $amp1.Setup -Where 'the first setup log' -Wanted @(('[INFO] Workspace: ' + $ampDir), ('Interpreter: ' + $python)))) { [void]$ampProblems.Add($p) }
foreach ($line in @(Get-Lines $amp1.Console | Where-Object { $_ -match 'pipreqs \(direct\) command|Pipreqs command \(direct\)' })) {
    if ($line.IndexOf($ampDir + '\requirements.auto.txt', [System.StringComparison]::OrdinalIgnoreCase) -lt 0) { [void]$ampProblems.Add('a dependency scan command line is cut: ' + $line.Trim()) }
}
foreach ($p in @(Get-RunProblems -Run $amp2 -Label 'the dragged run' -Token 'PATHCHARS_AMP_OTHER_RAN')) { [void]$ampProblems.Add($p) }
foreach ($p in @(Get-StrayCommandProblems -Run $amp2 -Label 'the dragged run' -ControlPathCount $controlPathCount)) { [void]$ampProblems.Add($p) }
$other = Join-Path $ampDir 'other.py'
foreach ($p in @(Get-CutLineProblems -Text $amp2.Console -Where 'the dragged console' -Wanted @(('Using drag-and-drop file: ' + $other), ('Chosen entry: ' + $other)))) { [void]$ampProblems.Add($p) }
if (([string]$amp2.CheckpointOut).IndexOf('PATHCHARS_AMP_OTHER_RAN') -lt 0) { [void]$ampProblems.Add('the extra diagnostic run did not run the dragged file') }
$ampExe = Test-Path -LiteralPath (Join-Path $ampDir 'dist\Sales_and_Marketing.exe')
if (-not $ampExe) { [void]$ampProblems.Add('dist\Sales_and_Marketing.exe was not built') }
$ampPass = ($ampProblems.Count -eq 0)
if (-not $ampPass) { $anyRed = $true }
Write-NdjsonRow ([ordered]@{
    id      = 'self.pathchars.ampersand'
    req     = 'REQ-001.1'
    pass    = $ampPass
    desc    = 'A program in a folder named "Sales & Marketing" is set up and run, and no line is cut at the ampersand'
    details = [ordered]@{
        problems = @($ampProblems.ToArray()); folder = $ampName; exe = [bool]$ampExe; controlPathCount = $controlPathCount
        firstState = $amp1.State; firstExit = $amp1.Exit; secondState = $amp2.State; secondExit = $amp2.Exit
        excerpt = $(if ($ampPass) { @() } else { @(Get-Excerpt $amp1.Console 30) })
    }
})

# --- a file whose name starts with ";", given by its bare name, with the extra diagnostic run accepted ---
$semiName = ';name.py'
$semiDir = New-ProgramFolder -Name 'semicolon' -Programs ([ordered]@{ 'app.py' = 'PATHCHARS_OTHER_RAN'; ';name.py' = 'PATHCHARS_SEMI_RAN' })
$semi = Invoke-Run -Dir $semiDir -FileArg $semiName -Bare -LogName '~pc_console1.log' -CheckpointAnswer 'Y'
[void]$runs.Add([pscustomobject]@{ Name = 'semicolon'; Run = $semi })
$semiProblems = @(Get-SemicolonProblems -Run $semi -Name $semiName -Token 'PATHCHARS_SEMI_RAN' -OtherToken 'PATHCHARS_OTHER_RAN')
$semiPass = ($semiProblems.Count -eq 0)
if (-not $semiPass) { $anyRed = $true }
Write-NdjsonRow ([ordered]@{
    id      = 'self.pathchars.semicolon'
    req     = 'REQ-002.3'
    pass    = $semiPass
    desc    = 'A file named ";name.py", given by its bare name, is the one that runs'
    details = [ordered]@{
        problems = @($semiProblems); file = $semiName; state = $semi.State; exit = $semi.Exit
        excerpt = $(if ($semiPass) { @() } else { @(Get-Excerpt $semi.Console 40) })
    }
})

# --- the two routines that print messages, alone, with values that hold "^" and "&" ---
# The lines from the label Start up to and including the first line after it that begins with Stop.
function Get-BatchBlock {
    param([string[]]$Lines, [string]$Start, [string]$Stop)
    $first = [array]::IndexOf($Lines, $Start)
    if ($first -lt 0) { return @() }
    for ($i = $first + 1; $i -lt $Lines.Count; $i++) {
        if ($Lines[$i].StartsWith($Stop, [System.StringComparison]::Ordinal)) { return @($Lines[$first..$i]) }
    }
    return @()
}

$caretDir = Join-Path $root 'caret'
New-Item -ItemType Directory -Force -Path $caretDir | Out-Null
$caretProblems = New-Object System.Collections.ArrayList
$caretConsole = ''
$caretLog = ''
$batchLines = [string[]](Get-Lines (Read-Text $batchPath))
$logBlock = @(Get-BatchBlock -Lines $batchLines -Start ':log' -Stop 'exit /b 0')
$dieBlock = @(Get-BatchBlock -Lines $batchLines -Start ':die' -Stop '>> "%LOG%" echo')
if ($logBlock.Count -eq 0) { [void]$caretProblems.Add('the :log block was not found in run_setup.bat') }
if ($dieBlock.Count -eq 0) { [void]$caretProblems.Add('the :die block was not found in run_setup.bat') }
$values = [ordered]@{ both = 'C:\w\Sales ^& Marketing'; caret = 'C:\w\a ^ b'; amp = 'C:\w\R&D' }
if ($caretProblems.Count -eq 0) {
    $driver = New-Object System.Collections.ArrayList
    foreach ($l in @('@echo off', 'set "LOG=%~dp0~caret_setup.log"', 'set "HP_VERBOSE_CONSOLE="')) { [void]$driver.Add($l) }
    foreach ($k in @($values.Keys)) {
        [void]$driver.Add(('set "VALUE={0}"' -f $values[$k]))
        [void]$driver.Add(('call :log "[INFO] log {0}: %VALUE%"' -f $k))
        [void]$driver.Add(('call :die "[ERROR] die {0}: %VALUE%"' -f $k))
    }
    [void]$driver.Add('exit /b 0')
    foreach ($l in $logBlock) { [void]$driver.Add($l) }
    foreach ($l in $dieBlock) { [void]$driver.Add($l) }
    [void]$driver.Add('exit /b 0')
    Set-Content -LiteralPath (Join-Path $caretDir '~caret_driver.cmd') -Value $driver.ToArray() -Encoding ASCII
    $p = Start-Process -FilePath 'cmd.exe' -ArgumentList @('/c', 'call ~caret_driver.cmd > ~caret_console.log 2>&1 < nul') -WorkingDirectory $caretDir -NoNewWindow -PassThru
    $null = $p.Handle
    if (-not $p.WaitForExit(60000)) {
        & taskkill.exe /F /T /PID $p.Id 2>&1 | Out-Null
        [void]$caretProblems.Add('the driver did not finish in time')
    }
    $caretConsole = Read-Text (Join-Path $caretDir '~caret_console.log')
    $caretLog = Read-Text (Join-Path $caretDir '~caret_setup.log')
    foreach ($place in @(@{ Name = 'console'; Text = $caretConsole }, @{ Name = 'log file'; Text = $caretLog })) {
        foreach ($k in @($values.Keys)) {
            foreach ($want in @(('[INFO] log {0}: {1}' -f $k, $values[$k]), ('[ERROR] die {0}: {1}' -f $k, $values[$k]))) {
                $hit = @(Get-Lines $place.Text | Where-Object { $_.TrimEnd().EndsWith($want, [System.StringComparison]::Ordinal) })
                if ($hit.Count -ne 1) { [void]$caretProblems.Add("the $($place.Name) has $($hit.Count) line(s) ending in: $want") }
            }
        }
    }
    if ((Get-MatchCount $caretConsole 'is not recognized as an internal or external command') -gt 0) { [void]$caretProblems.Add('a part of a message was run as a command') }
}
$caretPass = ($caretProblems.Count -eq 0)
if (-not $caretPass) { $anyRed = $true }
Write-NdjsonRow ([ordered]@{
    id      = 'self.pathchars.caret'
    req     = 'REQ-001.1'
    pass    = $caretPass
    desc    = 'A message with a caret and an ampersand is printed as it is by :log and :die'
    details = [ordered]@{
        problems = @($caretProblems.ToArray())
        excerpt = $(if ($caretPass) { @() } else { @(Get-Excerpt $caretConsole 20) })
    }
})

# What each run said, outside the program folders, for the artifact. ASCII, last lines only.
$evidence = New-Object System.Collections.ArrayList
foreach ($r in @($runs.ToArray())) {
    [void]$evidence.Add(('=== {0}: finished={1} exit={2} state={3} error={4}' -f $r.Name, $r.Run.Finished, $r.Run.Exit, $r.Run.State, $r.Run.Error))
    foreach ($l in @(Get-Excerpt $r.Run.Console 400)) { [void]$evidence.Add([string]$l) }
}
try {
    [System.IO.File]::WriteAllLines((Join-Path $here '~path_chars_evidence.txt'), [string[]]$evidence.ToArray(), $utf8)
} catch {
    Write-Host ('could not write the evidence file: ' + $_.Exception.Message)
}

if ($anyRed) { exit 1 }
exit 0
