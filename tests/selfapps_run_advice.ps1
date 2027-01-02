# ASCII only
# selfapps_run_advice.ps1 - README REQ-018.70 to REQ-018.76, REQ-018.85, REQ-007.30, REQ-007.31 and REQ-002.40: what a person is told when the reason a program did not
# run is known, and that the advice works when it is followed to the letter.
#
#   path       opens a file by a full path of another computer, with an accent in it. The advice names the line and the change; the file is then put in the
#              program's folder, the line is changed as the advice says and a second bootstrap has to end as a full success
#              (rows self.advice.path and self.advice.path.followed)
#   encoding   reads a CSV that Excel saved in the Windows code page. The advice shows the line now and new; the new line is put
#              in and a second bootstrap has to read the names right (rows self.advice.encoding and .encoding.followed)
#   streamlit  a Streamlit app. The window has to end with the command that starts it and must not send the person to the EXE; the
#              command is run as printed, with a free port, and has to serve the page (rows self.advice.streamlit and .streamlit.command)
#   pgzero     a Pygame Zero game with a picture, written for the command pgzrun, on Python 3.13 (pygame has no newer build). The two
#              lines are put where the advice says and a second bootstrap has to end as a full success: requirements.txt lists pgzero,
#              not pgzrun, it is installed before the build, and the EXE loads the picture. The same is done with a copy saved in the
#              Windows code page with a first line that says so (rows self.advice.pgzero and self.advice.pgzero.followed)
#   notebook   a folder that holds a notebook and no .py file: how to save it as one (row self.advice.notebook)
#   quiet      a plain missing file name: the older advice about the file, none of the new one (row self.advice.quiet)
#
# tests/test_run_advice.py runs the two helpers on many more shapes of program.
#
# derived requirement: ids and req tags stay literal at each Write-NdjsonRow call site (tools/check_ndjson_registry.py and the
# requirement-trace tests scan text, not PowerShell).
#
# Lane: contract-uv only (the lane with the most wall-clock headroom).
# Emits: self.advice.path, self.advice.path.followed, self.advice.encoding, self.advice.encoding.followed,
#        self.advice.streamlit, self.advice.streamlit.command, self.advice.pgzero, self.advice.pgzero.followed,
#        self.advice.notebook, self.advice.quiet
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
    Write-NdjsonRow ([ordered]@{ id = 'self.advice.path'; req = 'REQ-018.70, REQ-018.73, REQ-018.74'; pass = $true; desc = 'Advice for a path of another computer (skipped on non-Windows)'; details = $skip })
    Write-NdjsonRow ([ordered]@{ id = 'self.advice.path.followed'; req = 'REQ-018.71'; pass = $true; desc = 'That advice works (skipped on non-Windows)'; details = $skip })
    Write-NdjsonRow ([ordered]@{ id = 'self.advice.encoding'; req = 'REQ-018.72, REQ-018.73, REQ-018.74'; pass = $true; desc = 'Advice for a CSV that Excel saved (skipped on non-Windows)'; details = $skip })
    Write-NdjsonRow ([ordered]@{ id = 'self.advice.encoding.followed'; req = 'REQ-018.72'; pass = $true; desc = 'That advice works (skipped on non-Windows)'; details = $skip })
    Write-NdjsonRow ([ordered]@{ id = 'self.advice.streamlit'; req = 'REQ-018.74, REQ-018.75, REQ-018.76'; pass = $true; desc = 'How to start a Streamlit app (skipped on non-Windows)'; details = $skip })
    Write-NdjsonRow ([ordered]@{ id = 'self.advice.streamlit.command'; req = 'REQ-018.75'; pass = $true; desc = 'The command serves the page (skipped on non-Windows)'; details = $skip })
    Write-NdjsonRow ([ordered]@{ id = 'self.advice.pgzero'; req = 'REQ-018.85, REQ-018.73, REQ-018.74'; pass = $true; desc = 'The lines a Pygame Zero game needs (skipped on non-Windows)'; details = $skip })
    Write-NdjsonRow ([ordered]@{ id = 'self.advice.pgzero.followed'; req = 'REQ-018.85, REQ-007.30, REQ-007.31, REQ-005.15'; pass = $true; desc = 'That advice works (skipped on non-Windows)'; details = $skip })
    Write-NdjsonRow ([ordered]@{ id = 'self.advice.notebook'; req = 'REQ-002.40'; pass = $true; desc = 'How to save a notebook as a .py file (skipped on non-Windows)'; details = $skip })
    Write-NdjsonRow ([ordered]@{ id = 'self.advice.quiet'; req = 'REQ-018.73'; pass = $true; desc = 'No new advice for another error (skipped on non-Windows)'; details = $skip })
    exit 0
}
$batchPath = Join-Path $repo 'run_setup.bat'
$utf8 = New-Object System.Text.UTF8Encoding($false)
$ansi = [System.Text.Encoding]::GetEncoding(1252)
$runTimeoutMs = 900000
$hintHead = '*** HINT: '

$pathApp = @'
# monthly budget
total = 0
with open(r"q:\PROJECT\JosE\2023\budget.csv") as f:
    for line in f:
        total += int(line.split(",")[1])
print("TOTAL", total)
'@ -replace "`r", '' -replace 'JosE', "Jos$([char]0xE9)"
# ascii() keeps the answer readable whatever code page the console has.
$ansiApp = @'
import csv

names = []
with open("guests.csv", newline="") as f:
    for row in csv.DictReader(f):
        names.append(row["First name"])
print("NAMES", ascii(names))
'@ -replace "`r", ''
$streamlitApp = @'
import streamlit as st

st.title("Monthly Budget")
st.write("Total:", 1200 + 430)
'@ -replace "`r", ''
# It ends by itself after some frames, so that the verification run of the EXE has an exit code. The spaces before the brackets
# are for the first look with findstr, which has to find a game written like that too.
$game = @'
import sys

WIDTH = 200
HEIGHT = 100
apple = Actor("apple")
frames = 0


def draw ():
    screen.fill((180, 220, 250))
    apple.draw()


def update ():
    global frames
    frames += 1
    if frames == 30:
        print("GAME", apple.width, apple.height)
        sys.exit()
'@ -replace "`r", ''
# An editor on Windows may save the game in the Windows code page and say so in its first line: a line put above that one would
# stop the file from being read.
$gameCp1252 = "# coding: cp1252`nPLAYER = `"Jos$([char]0xE9)`"`n" + $game
$apple = 'iVBORw0KGgoAAAANSUhEUgAAACAAAAAgCAYAAABzenr0AAAAkElEQVR42u2Xuw3AIAxE8U1Dlf3nSMU2SR8RwI5/UnCLuHcYBEcpu/5exJ1w1nqNxo/WyMTADCw1QtpgrhFYwlc0YAlf0YI1fKYJD/hIG9H3ALxW/8bI0wGP1fdYuc7ANrANhBrgBgmtJzrXFnh04cnIdwgtu9DThkay/ZINoRWvpcEUmhlfopH/X2D9MwqvGy+ARDJoi/xeAAAAAElFTkSuQmCC'
$notebook = '{"cells": [{"cell_type": "code", "execution_count": null, "metadata": {}, "outputs": [], "source": ["print(1)"]}], "metadata": {}, "nbformat": 4, "nbformat_minor": 5}'

function Read-Text {
    param([string]$Path)
    if (-not (Test-Path -LiteralPath $Path)) { return '' }
    try { return [System.IO.File]::ReadAllText($Path) } catch { return '' }
}

# One default bootstrap of the folder with closed standard input; the console text goes to $LogName. Returns the text, or
# throws when the run does not end in time. The settings that could skip or answer for the run are cleared in the wrapper.
function Invoke-Bootstrap {
    param([string]$Dir, [string]$LogName)
    $lines = @('@echo off', 'set "HP_SKIP_NIVISA=1"')
    foreach ($k in @('HP_SKIP_ENTRY_SMOKE', 'HP_SKIP_EXE_SMOKERUN', 'HP_TEST_FORCE_EMIT_FAIL', 'HP_TEST_CHECKPOINT_ANSWER', 'HINT_JSON',
                     'HP_TEST_LASTCHANCE_ANSWER', 'HP_PVW_KNOWN_IDEMPOTENT', 'PVW_BUILDER', 'PVW_PROVIDER')) { $lines += ('set "' + $k + '="') }
    if (-not [Environment]::GetEnvironmentVariable('HP_CI_LANE')) { $lines += 'set "HP_CI_LANE=test"' }
    $lines += @("call run_setup.bat > $LogName 2>&1 < nul", 'exit /b %ERRORLEVEL%')
    Set-Content -LiteralPath (Join-Path $Dir '~adv_launch.cmd') -Value $lines -Encoding ASCII
    $p = Start-Process -FilePath 'cmd.exe' -ArgumentList @('/c', 'call ~adv_launch.cmd') -WorkingDirectory $Dir -NoNewWindow -PassThru
    if (-not $p.WaitForExit($runTimeoutMs)) {
        & taskkill.exe /F /T /PID $p.Id 2>&1 | Out-Null
        throw 'the bootstrap did not finish within the time limit'
    }
    return (Read-Text (Join-Path $Dir $LogName))
}

function New-Case {
    param([string]$Name, [hashtable]$Files)
    $dir = Join-Path $root $Name
    New-Item -ItemType Directory -Force -Path $dir | Out-Null
    Copy-Item -LiteralPath $batchPath -Destination $dir -Force
    foreach ($f in $Files.Keys) { [System.IO.File]::WriteAllText((Join-Path $dir $f), $Files[$f], $utf8) }
    return $dir
}

# The advice is shown twice: right after the run, before any question about it, and as the last thing after the briefing.
# Returns the lines of the last one and adds what is wrong to $Problems.
function Get-Advice {
    param([string]$Console, [string]$Head, [System.Collections.ArrayList]$Problems)
    $first = $Console.IndexOf($hintHead + $Head)
    $last = $Console.LastIndexOf($hintHead + $Head)
    if ($first -lt 0) { [void]$Problems.Add('the advice is not shown: ' + $Head); return @() }
    $question = $Console.IndexOf('*** Verification finished')
    $brief = $Console.IndexOf('SETUP COMPLETE')
    if ($question -lt 0 -or $first -gt $question) { [void]$Problems.Add('the advice does not come before the first question about the run') }
    if ($brief -lt 0 -or $last -lt $brief) { [void]$Problems.Add('the advice is not repeated after the briefing') }
    if ($Console -match '\[HINT\]\[RUNTIME_MISMATCH\]' -or $Console -match '--add-data') { [void]$Problems.Add('the general advice is still shown next to it') }
    $out = @()
    foreach ($l in ($Console.Substring($last) -split "`r?`n")) {
        if ($l -notmatch '^(\*\*\* |      )') { break }
        $out += $l
    }
    $rest = $Console.Substring($last)
    if ($rest -match 'SAFE TO DELETE') { [void]$Problems.Add('the briefing follows the repeated advice') }
    return $out
}

# What a visitor of the page is sent. Streamlit runs app.py only once a page has opened its connection and asked for a run, so an
# answer over HTTP says nothing about app.py. 5A 00 is that question: an empty rerun_script, field 11 of Streamlit's BackMsg.
function Read-StreamlitPage {
    param([int]$Port)
    $stop = New-Object System.Threading.CancellationTokenSource(60000)
    $ws = New-Object System.Net.WebSockets.ClientWebSocket
    $sent = ''
    try {
        $ws.ConnectAsync([Uri]"ws://127.0.0.1:$Port/_stcore/stream", $stop.Token).Wait()
        $ask = New-Object 'System.ArraySegment[byte]' -ArgumentList @(,[byte[]]@(0x5A, 0))
        $ws.SendAsync($ask, 'Binary', $true, $stop.Token).Wait()
        $buffer = New-Object 'System.ArraySegment[byte]' -ArgumentList @(,(New-Object byte[] 65536))
        while (-not $sent.Contains('Monthly Budget')) {
            $got = $ws.ReceiveAsync($buffer, $stop.Token).Result
            if (-not $got -or $got.CloseStatus) { break }
            $sent += [System.Text.Encoding]::ASCII.GetString($buffer.Array, 0, $got.Count)
        }
    } catch { $sent += ' ' + $_.Exception.Message } finally { $ws.Dispose() }
    return $sent
}

$root = Join-Path $here '~selftest_run_advice'
if (Test-Path -LiteralPath $root) { Remove-Item -LiteralPath $root -Recurse -Force }
$all = @{}
foreach ($k in @('path', 'pathFollowed', 'encoding', 'encodingFollowed', 'streamlit', 'command', 'pgzero', 'pgzeroFollowed', 'notebook', 'quiet')) { $all[$k] = New-Object System.Collections.ArrayList }
$seen = @{ path = @(); encoding = @(); streamlit = @(); pgzero = @(); notebook = @(); commandOut = '' }

# --- path
$dir = New-Case 'path' @{ 'budget.py' = $pathApp }
try {
    $console = Invoke-Bootstrap $dir '~adv_console.log'
    $seen.path = @(Get-Advice $console 'your program uses a folder that is not on this computer' $all.path)
    $text = $seen.path -join "`n"
    if ($text -notmatch 'In (line \d+ of budget\.py), put just "([^"]+)" in place of the whole path') {
        [void]$all.path.Add('the advice does not name the line and what to write there')
        [void]$all.pathFollowed.Add('not reached')
    } else {
        $where = $Matches[1]; $name = $Matches[2]
        # The console text is read as UTF-8 here and is in the code page of the console, so the letter itself can read as another one.
        if ($text -notmatch '(?m)^      q:\\PROJECT\\Jos.{1,2}\\2023$' -or $text.Contains('\xe9')) { [void]$all.path.Add('the letter with the accent is not shown as it is') }
        if ($name -ne 'budget.csv') { [void]$all.path.Add('the advice names another file: ' + $name) }
        # Followed to the letter: the file goes into the folder, and on the line that is named the path between the quotes changes.
        [System.IO.File]::WriteAllText((Join-Path $dir $name), "rent,1200`nfood,430`n", $utf8)
        $file = Join-Path $dir 'budget.py'
        $code = [System.IO.File]::ReadAllText($file) -split "`n"
        $at = [int]($where -replace '\D', '') - 1
        if ($code[$at] -notmatch 'q:\\PROJECT') { [void]$all.path.Add('the path is not in ' + $where) }
        $code[$at] = $code[$at] -replace '"[^"]*"', ('"' + $name + '"')
        [System.IO.File]::WriteAllText($file, ($code -join "`n"), $utf8)
        $console = Invoke-Bootstrap $dir '~adv_console2.log'
        if ($console -notmatch 'SETUP COMPLETE *\r?\n') { [void]$all.pathFollowed.Add('the second run did not end as a full success') }
        if ((Read-Text (Join-Path $dir '~run.out.txt')) -notmatch 'TOTAL 1630') { [void]$all.pathFollowed.Add('the program did not read the file') }
        if ($console.Contains($hintHead)) { [void]$all.pathFollowed.Add('the second run still shows advice') }
    }
} catch { [void]$all.path.Add([string]$_.Exception.Message); [void]$all.pathFollowed.Add('not reached') }

# --- encoding
$dir = New-Case 'encoding' @{ 'tags.py' = $ansiApp }
try {
    [System.IO.File]::WriteAllText((Join-Path $dir 'guests.csv'), "First name,Table`r`nJos$([char]0xE9),1`r`nZo$([char]0xEB),2`r`nTom,3`r`n", $ansi)
    $console = Invoke-Bootstrap $dir '~adv_console.log'
    if ((Read-Text (Join-Path $dir '~run.err.txt')) -notmatch "UnicodeDecodeError: 'utf-8' codec") { [void]$all.encoding.Add('premise: the program did not stop on the file') }
    $seen.encoding = @(Get-Advice $console 'guests.csv is not saved as UTF-8' $all.encoding)
    $text = $seen.encoding -join "`n"
    if ($text -notmatch '(?m)^ +now:  (.+)\n +new:  (.+)$') {
        [void]$all.encoding.Add('the advice does not show the line now and new')
        [void]$all.encodingFollowed.Add('not reached')
    } else {
        $now = $Matches[1]; $new = $Matches[2]
        if ($new -ne 'open("guests.csv", newline="", encoding="cp1252")') { [void]$all.encoding.Add('the new line is another one: ' + $new) }
        $file = Join-Path $dir 'tags.py'
        $code = [System.IO.File]::ReadAllText($file)
        if (-not $code.Contains($now)) { [void]$all.encoding.Add('the program has no such line: ' + $now) }
        [System.IO.File]::WriteAllText($file, $code.Replace($now, $new), $utf8)
        $console = Invoke-Bootstrap $dir '~adv_console2.log'
        if ($console -notmatch 'SETUP COMPLETE *\r?\n') { [void]$all.encodingFollowed.Add('the second run did not end as a full success') }
        $names = (Read-Text (Join-Path $dir '~run.out.txt')).Trim()
        if (-not $names.Contains("NAMES ['Jos\xe9', 'Zo\xeb', 'Tom']")) { [void]$all.encodingFollowed.Add('the names are not read right: ' + $names) }
        if ($console.Contains($hintHead)) { [void]$all.encodingFollowed.Add('the second run still shows advice') }
    }
} catch { [void]$all.encoding.Add([string]$_.Exception.Message); [void]$all.encodingFollowed.Add('not reached') }

# --- streamlit
$dir = New-Case 'streamlit' @{ 'app.py' = $streamlitApp; 'requirements.txt' = "streamlit`n" }
try {
    $console = Invoke-Bootstrap $dir '~adv_console.log'
    $seen.streamlit = @(Get-Advice $console 'this is a Streamlit app' $all.streamlit)
    if ($console -match 'Double-click dist\\') { [void]$all.streamlit.Add('the briefing still says to double-click the EXE') }
    if ($console -match '(?m)^ *"[^"]+python\.exe" "app\.py"') { [void]$all.streamlit.Add('the briefing still shows a plain start with Python') }
    if ($console -notmatch 'KEEP these files with your project') { [void]$all.streamlit.Add('the rest of the briefing is missing') }
    $cmd = @($seen.streamlit | Where-Object { $_ -match '^ +"[^"]+python\.exe" -m streamlit run "app\.py"$' })
    if ($cmd.Count -ne 1) { [void]$all.streamlit.Add('the advice does not show the one command'); [void]$all.command.Add('not reached') }
    else {
        $listener = New-Object System.Net.Sockets.TcpListener([System.Net.IPAddress]::Loopback, 0)
        $listener.Start(); $port = $listener.LocalEndpoint.Port; $listener.Stop()
        # headless: no browser and no question about an email address on the runner
        Set-Content -LiteralPath (Join-Path $dir '~adv_line.cmd') -Encoding ASCII -Value @('@echo off', ($cmd[0].Trim() + " --server.headless true --server.port $port"))
        $p = Start-Process -FilePath 'cmd.exe' -ArgumentList @('/c', 'call ~adv_line.cmd > ~adv_line.txt 2>&1 < nul') -WorkingDirectory $dir -NoNewWindow -PassThru
        $health = ''; $page = ''
        foreach ($i in 1..60) {
            Start-Sleep -Seconds 1
            try { $health = [string](Invoke-WebRequest -UseBasicParsing -TimeoutSec 5 -Uri "http://127.0.0.1:$port/_stcore/health").Content } catch { $health = '' }
            if ($health) { break }
            if ($p.HasExited) { break }
        }
        if ($health) { try { $page = Read-StreamlitPage $port } catch { $page = [string]$_.Exception.Message } }
        & taskkill.exe /F /T /PID $p.Id 2>&1 | Out-Null
        $seen.commandOut = (Read-Text (Join-Path $dir '~adv_line.txt')).Trim()
        if ($health.Trim() -ne 'ok') { [void]$all.command.Add('the app did not start: ' + $health) }
        if (-not $page.Contains('Monthly Budget')) { [void]$all.command.Add('a visitor does not get the title that app.py sets: ' + ($page -replace '[^ -~]+', ' ')) }
    }
} catch { [void]$all.streamlit.Add([string]$_.Exception.Message); [void]$all.command.Add('not reached') }

# --- pgzero, saved as UTF-8 and saved in the Windows code page. autopep723, which adds a package that a later change imports to
# requirements.txt, reads UTF-8 only, so that file is checked for the UTF-8 game alone.
foreach ($v in @(
        @{ name = 'pgzero'; text = $game; enc = $utf8; after = 0; listed = $true },
        @{ name = 'pgzero_cp1252'; text = $gameCp1252; enc = $ansi; after = 1; listed = $false })) {
    $bad = New-Object System.Collections.ArrayList
    $badFollowed = New-Object System.Collections.ArrayList
    $dir = New-Case $v.name @{ 'game.py' = $v.text; 'runtime.txt' = "python-3.13`n" }
    try {
        $file = Join-Path $dir 'game.py'
        [System.IO.File]::WriteAllText($file, $v.text, $v.enc)
        New-Item -ItemType Directory -Force -Path (Join-Path $dir 'images') | Out-Null
        [System.IO.File]::WriteAllBytes((Join-Path $dir 'images\apple.png'), [Convert]::FromBase64String($apple))
        $console = Invoke-Bootstrap $dir '~adv_console.log'
        if ((Read-Text (Join-Path $dir '~run.err.txt')) -notmatch "name 'Actor' is not defined") { [void]$bad.Add('premise: the program did not stop on Actor') }
        $shown = @(Get-Advice $console 'this is a Pygame Zero game' $bad)
        $seen.pgzero += $shown
        $text = $shown -join "`n"
        if ($text -notmatch '(at the very top|right below line (?<after>\d+)[^*]*): \*\*\*\n +(?<top>.+)\n\*\*\* .*at the very end: \*\*\*\n +(?<end>.+)\n') {
            [void]$bad.Add('the advice does not show the two lines')
            [void]$badFollowed.Add('not reached')
        } else {
            # The lines go where the advice says, and the file stays in its code page, as it does when an editor saves it.
            $lines = [System.Collections.ArrayList]@([System.IO.File]::ReadAllText($file, $v.enc) -split "`n")
            $after = 0
            if ($Matches['after']) { $after = [int]$Matches['after'] }
            if ($after -ne $v.after) { [void]$bad.Add('the import is placed after line ' + $after + ', not after line ' + $v.after) }
            $lines.Insert($after, $Matches['top'])
            [void]$lines.Add($Matches['end'])
            [System.IO.File]::WriteAllText($file, (($lines -join "`n") + "`n"), $v.enc)
            $console = Invoke-Bootstrap $dir '~adv_console2.log'
            if ($console -notmatch 'SETUP COMPLETE *\r?\n') { [void]$badFollowed.Add('the second run did not end as a full success') }
            if ((Read-Text (Join-Path $dir '~run.out.txt')) -notmatch 'GAME [1-9]\d* [1-9]') { [void]$badFollowed.Add('the EXE did not run the game with its picture') }
            $reqs = Read-Text (Join-Path $dir 'requirements.txt')
            if ($v.listed -and ($reqs -notmatch '(?m)^pgzero' -or $reqs -match 'pgzrun')) { [void]$badFollowed.Add('requirements.txt does not list pgzero alone: ' + $reqs) }
            if ($console -notmatch 'delete the folder dist and run this batch again') { [void]$badFollowed.Add('nothing says that the EXE holds a copy of the pictures') }
            if ($console.Contains($hintHead)) { [void]$badFollowed.Add('the second run still shows advice') }
        }
    } catch { [void]$bad.Add([string]$_.Exception.Message); [void]$badFollowed.Add('not reached') }
    foreach ($m in $bad) { [void]$all.pgzero.Add($v.name + ': ' + $m) }
    foreach ($m in $badFollowed) { [void]$all.pgzeroFollowed.Add($v.name + ': ' + $m) }
}

# --- notebook: the name holds a character that cmd would act on, so it must not be printed
$dir = New-Case 'notebook' @{ 'R&D report.ipynb' = $notebook }
try {
    $console = Invoke-Bootstrap $dir '~adv_console.log'
    $seen.notebook = @($console -split "`r?`n" | Where-Object { $_ -match '^(Hint: found a Jupyter|  In |  With neither|Put the \.py|this script installs)' })
    if ($seen.notebook.Count -ne 6) { [void]$all.notebook.Add('the six lines about the notebook are not all there') }
    if ($console -notmatch 'start with ! or get_ipython') { [void]$all.notebook.Add('the lines that work only in a notebook are not named right') }
    if ($console.Contains('R&D') -or $console -match "'D' is not recognized") { [void]$all.notebook.Add('the file name was printed or run') }
    $status = (Read-Text (Join-Path $dir '~bootstrap.status.json')) | ConvertFrom-Json
    if ($status.state -ne 'no_python_files' -or $status.exitCode -ne 0) { [void]$all.notebook.Add('the run no longer ends as no_python_files with 0') }
} catch { [void]$all.notebook.Add([string]$_.Exception.Message) }

# --- quiet
$dir = New-Case 'quiet' @{ 'app.py' = "print(open(`"settings.csv`").read())`n" }
try {
    $console = Invoke-Bootstrap $dir '~adv_console.log'
    if ($console -notmatch '\[HINT\]\[DATA_FILE\] Missing data file detected: settings\.csv') { [void]$all.quiet.Add('premise: the program did not stop on the missing file') }
    if ($console -notmatch '\[HINT\]\[RUNTIME_MISMATCH\]') { [void]$all.quiet.Add('the general advice is gone') }
    if ($console.Contains($hintHead)) { [void]$all.quiet.Add('new advice is shown for a file name without a path') }
} catch { [void]$all.quiet.Add([string]$_.Exception.Message) }

# The console logs go up one folder under one name pattern, so the upload step needs one line for all of them.
foreach ($case in @('path', 'encoding', 'streamlit', 'pgzero', 'pgzero_cp1252', 'notebook', 'quiet')) {
    foreach ($f in @('~adv_console.log', '~adv_console2.log', '~adv_line.txt', '~setup.log', '~run.err.txt')) {
        $src = Join-Path (Join-Path $root $case) $f
        if (Test-Path -LiteralPath $src) { Copy-Item -LiteralPath $src -Destination (Join-Path $root ('~adv_' + $case + '_' + $f.TrimStart('~'))) -Force }
    }
}
$bad = 0
foreach ($k in @('path', 'pathFollowed', 'encoding', 'encodingFollowed', 'streamlit', 'command', 'pgzero', 'pgzeroFollowed', 'notebook', 'quiet')) {
    $bad += $all[$k].Count
    Write-Host ('=== advice, {0}: {1} problem(s) ===' -f $k, $all[$k].Count)
    foreach ($p in $all[$k]) { Write-Host ('problem: ' + $p) }
}
foreach ($k in @('path', 'encoding', 'streamlit', 'pgzero', 'notebook')) { Write-Host "--- $k"; $seen[$k] | ForEach-Object { Write-Host $_ } }

Write-NdjsonRow ([ordered]@{
    id = 'self.advice.path'; req = 'REQ-018.70, REQ-018.73, REQ-018.74'; pass = ($all.path.Count -eq 0)
    desc = 'A program that opens a file by a path of another computer: the advice names the line and the change, before the questions and at the very end'
    details = [ordered]@{ problems = @($all.path); advice = @($seen.path) }
})
Write-NdjsonRow ([ordered]@{
    id = 'self.advice.path.followed'; req = 'REQ-018.71'; pass = ($all.pathFollowed.Count -eq 0)
    desc = 'After the change the advice names, the second bootstrap is a full success and the program reads its file'
    details = [ordered]@{ problems = @($all.pathFollowed) }
})
Write-NdjsonRow ([ordered]@{
    id = 'self.advice.encoding'; req = 'REQ-018.72, REQ-018.73, REQ-018.74'; pass = ($all.encoding.Count -eq 0)
    desc = 'A program that reads a CSV saved by Excel with accented names: the advice shows the line now and new, before the questions and at the very end'
    details = [ordered]@{ problems = @($all.encoding); advice = @($seen.encoding) }
})
Write-NdjsonRow ([ordered]@{
    id = 'self.advice.encoding.followed'; req = 'REQ-018.72'; pass = ($all.encodingFollowed.Count -eq 0)
    desc = 'With the new line the second bootstrap is a full success and the accented names are read right'
    details = [ordered]@{ problems = @($all.encodingFollowed) }
})
Write-NdjsonRow ([ordered]@{
    id = 'self.advice.streamlit'; req = 'REQ-018.74, REQ-018.75, REQ-018.76'; pass = ($all.streamlit.Count -eq 0)
    desc = 'A Streamlit app: the window ends with the steps that start it and does not send the person to the EXE'
    details = [ordered]@{ problems = @($all.streamlit); advice = @($seen.streamlit) }
})
Write-NdjsonRow ([ordered]@{
    id = 'self.advice.streamlit.command'; req = 'REQ-018.75'; pass = ($all.command.Count -eq 0)
    desc = 'The command from those steps, run as printed, runs app.py for a visitor and shows its title'
    details = [ordered]@{ problems = @($all.command); output = [string]$seen.commandOut }
})
Write-NdjsonRow ([ordered]@{
    id = 'self.advice.pgzero'; req = 'REQ-018.85, REQ-018.73, REQ-018.74'; pass = ($all.pgzero.Count -eq 0)
    desc = 'A Pygame Zero game written for the command pgzrun: the window shows the two lines to add, before the questions and at the very end'
    details = [ordered]@{ problems = @($all.pgzero); advice = @($seen.pgzero) }
})
Write-NdjsonRow ([ordered]@{
    id = 'self.advice.pgzero.followed'; req = 'REQ-018.85, REQ-007.30, REQ-007.31, REQ-005.15, REQ-005.23'; pass = ($all.pgzeroFollowed.Count -eq 0)
    desc = 'With the two lines the second bootstrap is a full success and the EXE runs the game with its picture'
    details = [ordered]@{ problems = @($all.pgzeroFollowed) }
})
Write-NdjsonRow ([ordered]@{
    id = 'self.advice.notebook'; req = 'REQ-002.40'; pass = ($all.notebook.Count -eq 0)
    desc = 'A folder with a notebook and no .py file: the window says how to save the notebook as a .py file, the state stays no_python_files'
    details = [ordered]@{ problems = @($all.notebook); advice = @($seen.notebook) }
})
Write-NdjsonRow ([ordered]@{
    id = 'self.advice.quiet'; req = 'REQ-018.73'; pass = ($all.quiet.Count -eq 0)
    desc = 'A program that misses a file it names without a path keeps the older advice and gets none of the new'
    details = [ordered]@{ problems = @($all.quiet) }
})
if ($bad -gt 0) { exit 1 }
exit 0
