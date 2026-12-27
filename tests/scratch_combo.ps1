# scratch only: folders in which two or more of the waiting PRs meet
$here = Split-Path -Parent $MyInvocation.MyCommand.Path; $root = Split-Path -Parent $here; $fx = Join-Path $here 'fixtures\realworld'
$bad = 0
function Run([string]$Name, [scriptblock]$Fill, [string[]]$Env2 = @(), [scriptblock]$Judge) {
    $w = Join-Path $here ('~combo_' + $Name); Remove-Item $w -Recurse -Force -ErrorAction SilentlyContinue; New-Item -ItemType Directory $w | Out-Null
    Push-Location $w
    try {
        & $Fill; Copy-Item (Join-Path $root 'run_setup.bat') $w
        $l = @('@echo off') + ($Env2 | ForEach-Object { 'set "' + $_ + '"' }) + 'call run_setup.bat > ~boot.log 2>&1 < nul'
        Set-Content '~go.cmd' $l -Encoding ASCII
        $sw = [Diagnostics.Stopwatch]::StartNew()
        $p = Start-Process cmd.exe '/c ~go.cmd' -PassThru -NoNewWindow; $null = $p.Handle
        if (-not $p.WaitForExit(900000)) { taskkill /F /T /PID $p.Id | Out-Null; Write-Host "TIMEOUT $Name" }
        $boot = [IO.File]::ReadAllText("$w\~boot.log"); $reqs = if (Test-Path requirements.txt) { [IO.File]::ReadAllText("$w\requirements.txt") } else { '' }
        $out = if (Test-Path '~run.out.txt') { [IO.File]::ReadAllText("$w\~run.out.txt") } else { '' }
        $probs = @(& $Judge $boot $reqs $out)
        Write-Host ("COMBO {0} exit={1} sec={2} {3}" -f $Name, $p.ExitCode, [int]$sw.Elapsed.TotalSeconds, $(if ($probs.Count) { 'FAIL: ' + ($probs -join '; ') } else { 'PASS' }))
        if ($probs.Count) { $script:bad++ }
        Write-Host "@@@@ $Name boot"; Write-Host $boot; Write-Host "@@@@ $Name requirements"; Write-Host $reqs; Write-Host "@@@@ $Name out"; Write-Host $out
    } finally { Pop-Location }
}
$ok = { param($b) if ($b -notmatch 'EXE smokerun: exited 0 \(ok\)') { 'the EXE did not end with 0' } }
Run 'webdata' {
    Set-Content app.py @('import sqlite3', 'from pathlib import Path', 'from fastapi import FastAPI', 'app = FastAPI()', 'DB = Path(__file__).parent / "guests.db"', 'def db():', '    return sqlite3.connect(DB)', '@app.get("/")', 'def home():', '    return {"ok": True}') -Encoding ASCII
    Set-Content requirements.txt @('fastapi', 'uvicorn') -Encoding ASCII
} @() { param($b, $r, $o)
    & $ok $b
    if ($b -notmatch '-m uvicorn "app:app"') { 'no uvicorn command' }
    if ($b -match 'does not keep what your program saves') { 'the saved-data note is there too' }
    if ($b -notmatch 'BUT YOUR PROGRAM IS NOT STARTED YET') { 'reads as a success' } }
Run 'venvdocx' {
    Set-Content app.py @('from docx import Document', 'd = Document()', 'd.add_paragraph("hi")', 'd.save("hi.docx")', 'print("SAVED")') -Encoding ASCII
    python -m venv tutorial-env; & .\tutorial-env\Scripts\python.exe -m pip install -q python-docx pyvisa 2>&1 | Out-Null
} @() { param($b, $r, $o)
    & $ok $b
    if ($o -notmatch 'SAVED') { 'no output' }
    if ($r -notmatch '(?m)^python-docx') { 'python-docx is not in requirements.txt' }
    if ($r -match '(?m)^docx') { 'docx is in requirements.txt' }
    if ($b -match 'NI-VISA|\[VISA\] attempting') { 'NI-VISA was looked at' } }
Run 'srcnotebook' { Copy-Item (Join-Path $fx 'src_layout_greeter\*') . -Recurse; Copy-Item (Join-Path $fx 'notebook_only\*.ipynb') . } @() { param($b, $r, $o)
    if ($b -notmatch 'your program is in the folder src') { 'no src hint' }
    if ($b -match 'found a Jupyter notebook') { 'the notebook hint is there too' } }
Run 'helperclash' {
    Set-Content app.py @('from docx import Document', 'Document().save("hi.docx")', 'print("SAVED")') -Encoding ASCII
    Set-Content re.py @('print("MY OLD EXERCISE")', 'raise SystemExit(5)') -Encoding ASCII
} @() { param($b, $r, $o)
    & $ok $b
    if ($r -notmatch '(?m)^python-docx') { 'python-docx is not in requirements.txt' }
    if ($b -match 'MY OLD EXERCISE') { 'the exercise ran' }
    if ($b -notmatch 'rename re\.py') { 'no rename note' } }
Run 'utf16sim' {
    $t = [IO.File]::ReadAllText((Join-Path $fx 'relay_34980a_sim\relay_test.py')); Set-Content relay_test.py $t -Encoding ASCII
    Copy-Item (Join-Path $fx 'relay_34980a_sim\*.yaml') .
    [IO.File]::WriteAllText("$PWD\requirements.txt", "pyvisa`r`nos`r`n", [Text.Encoding]::Unicode)
} @() { param($b, $r, $o)
    & $ok $b
    if ($r -notmatch '(?m)^pyvisa-sim') { 'pyvisa-sim is not in requirements.txt' }
    if ($r -notmatch '(?m)^#\s*os') { 'os was not switched off' }
    if ($o -notmatch 'All 4 relays passed') { 'no output' } }
Run 'pgzeroswitch' {
    Copy-Item (Join-Path $fx 'pgzero_catch\*') . -Recurse
    $t = [IO.File]::ReadAllText("$PWD\catch.py"); [IO.File]::WriteAllText("$PWD\catch.py", "import pgzrun`r`n" + $t + "`r`npgzrun.go()`r`n")
} @('HP_TEST_PYSWITCH_ANSWER=A') { param($b, $r, $o)
    if ($b -notmatch 'python-3\.13') { 'no Python 3.13' }
    if ($b -notmatch 'Run Status: TIMED OUT') { 'the window did not stay open' }
    if ($b -notmatch 'folders with your game') { 'the picture folders were not named' }
    if ($r -match 'pgzrun') { 'pgzrun is in requirements.txt' } }
Write-Host "COMBO failed: $bad"
if ($bad) { exit 1 }
exit 0
