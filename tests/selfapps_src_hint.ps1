# ASCII only
# selfapps_src_hint.ps1 - README REQ-002.41 and REQ-002.42: run_setup.bat next to a folder src that holds the program as a package, the layout
# of the Python Packaging User Guide. Setup finds no .py file of its own there, so the window has to name the folder src and the files
# to copy, and no folder where the program cannot start.
#
#   scripts   src\greeter without __main__.py, its command in pyproject.toml, a requirements.txt, and a tests folder with a .py file. The steps of the
#             window are then done as written and the second run has to build an EXE that greets (self.srchint.scripts and .followed)
#   main      src\tool with __main__.py and a requirements.txt that points to another file, no pyproject.toml (self.srchint.main)
#   quiet     src\greeter with two commands in pyproject.toml, which setup could not start from src either: the older hint about the
#             tests folder stays, and nothing is said about src (self.srchint.quiet)
#
# derived requirement: ids and req tags stay literal at each Write-NdjsonRow call site (tools/check_ndjson_registry.py and the
# requirement-trace tests scan text, not PowerShell).
#
# Lane: contract-uv only (the lane with the most wall-clock headroom).
# Emits: self.srchint.scripts, self.srchint.followed, self.srchint.main, self.srchint.quiet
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
    Write-NdjsonRow ([ordered]@{ id = 'self.srchint.scripts'; req = 'REQ-002.41, REQ-002.42'; pass = $true; desc = 'A package in src with a pyproject.toml command (skipped on non-Windows)'; details = $skip })
    Write-NdjsonRow ([ordered]@{ id = 'self.srchint.followed'; req = 'REQ-002.41'; pass = $true; desc = 'The steps for it work (skipped on non-Windows)'; details = $skip })
    Write-NdjsonRow ([ordered]@{ id = 'self.srchint.main'; req = 'REQ-002.41, REQ-002.42'; pass = $true; desc = 'A package in src with __main__.py (skipped on non-Windows)'; details = $skip })
    Write-NdjsonRow ([ordered]@{ id = 'self.srchint.quiet'; req = 'REQ-002.41'; pass = $true; desc = 'A package in src that setup could not start (skipped on non-Windows)'; details = $skip })
    exit 0
}
$batchPath = Join-Path $repo 'run_setup.bat'
$utf8 = New-Object System.Text.UTF8Encoding($false)
$runTimeoutMs = 900000

$project = @'
[project]
name = "greeter"
version = "0.1.0"
requires-python = ">=3.9"
dependencies = ["typer"]

[project.scripts]
greet = "greeter.cli:main"
'@ -replace "`r", ''
$cli = @'
import typer

app = typer.Typer()


@app.command()
def greet(name: str = "friend"):
    print(f"Good morning, {name}!")


def main():
    app()
'@ -replace "`r", ''

function Read-Text {
    param([string]$Path)
    if (-not (Test-Path -LiteralPath $Path)) { return '' }
    try { return [System.IO.File]::ReadAllText($Path) } catch { return '' }
}

# One default bootstrap of the folder with closed standard input. Returns the console text, or throws when it does not end in time.
function Invoke-Bootstrap {
    param([string]$Dir)
    $lines = @('@echo off', 'set "HP_SKIP_NIVISA=1"')
    foreach ($k in @('HP_SKIP_ENTRY_SMOKE', 'HP_SKIP_EXE_SMOKERUN', 'HP_CI_SKIP_ENV', 'HP_TEST_CHECKPOINT_ANSWER', 'HP_TEST_LASTCHANCE_ANSWER',
                     'HP_PVW_KNOWN_IDEMPOTENT', 'PVW_BUILDER', 'PVW_PROVIDER')) { $lines += ('set "' + $k + '="') }
    if (-not [Environment]::GetEnvironmentVariable('HP_CI_LANE')) { $lines += 'set "HP_CI_LANE=test"' }
    $lines += @('call run_setup.bat > ~src_console.log 2>&1 < nul', 'exit /b %ERRORLEVEL%')
    Set-Content -LiteralPath (Join-Path $Dir '~src_launch.cmd') -Value $lines -Encoding ASCII
    $p = Start-Process -FilePath 'cmd.exe' -ArgumentList @('/c', 'call ~src_launch.cmd') -WorkingDirectory $Dir -NoNewWindow -PassThru
    if (-not $p.WaitForExit($runTimeoutMs)) {
        & taskkill.exe /F /T /PID $p.Id 2>&1 | Out-Null
        throw 'the bootstrap did not finish within the time limit'
    }
    return (Read-Text (Join-Path $Dir '~src_console.log'))
}

function New-Case {
    param([string]$Name, [hashtable]$Files)
    $dir = Join-Path $root $Name
    New-Item -ItemType Directory -Force -Path $dir | Out-Null
    Copy-Item -LiteralPath $batchPath -Destination $dir -Force
    foreach ($f in $Files.Keys) {
        $full = Join-Path $dir $f
        New-Item -ItemType Directory -Force -Path (Split-Path -Parent $full) | Out-Null
        [System.IO.File]::WriteAllText($full, $Files[$f], $utf8)
    }
    return $dir
}

function Get-Hint {
    param([string]$Console)
    return @($Console -split "`r?`n" | Where-Object { $_ -match '^(Hint: |  \d\. |     Copy |     It points |Move run_setup|A __main__)' })
}

$root = Join-Path $here '~selftest_src_hint'
if (Test-Path -LiteralPath $root) { Remove-Item -LiteralPath $root -Recurse -Force }
$all = @{}
$seen = @{}
$names = @('scripts', 'followed', 'main', 'quiet')
foreach ($k in $names) { $all[$k] = New-Object System.Collections.ArrayList; $seen[$k] = @() }

$files = @{ 'pyproject.toml' = $project; 'requirements.txt' = "typer`n"; 'src\greeter\__init__.py' = ''; 'src\greeter\cli.py' = $cli; 'tests\test_cli.py' = "import greeter`n" }

# --- scripts
$dir = New-Case 'scripts' $files
try {
    $console = Invoke-Bootstrap $dir
    $seen.scripts = Get-Hint $console
    $want = @('Hint: your program is in the folder src, and this script only starts a program in its own folder.',
              '  1. Copy run_setup.bat into the folder src.',
              '     Copy pyproject.toml there too. It lists what the program needs.',
              '     Copy requirements.txt there too. It lists what the program needs.',
              '  2. Open the folder src and start run_setup.bat there.')
    if (($seen.scripts -join "`n") -ne ($want -join "`n")) { [void]$all.scripts.Add('the hint is not the five lines about src') }
    $status = (Read-Text (Join-Path $dir '~bootstrap.status.json')) | ConvertFrom-Json
    if ($status.state -ne 'no_python_files' -or $status.exitCode -ne 0) { [void]$all.scripts.Add('the run no longer ends as no_python_files with 0') }
    if (Test-Path -Path (Join-Path $dir 'run_*.py')) { [void]$all.scripts.Add('a start file was made for a program that cannot start here') }

    # Followed to the letter: each file the steps name goes into the folder they name.
    $copied = 0
    foreach ($l in $seen.scripts) {
        if ($l -match 'Copy (\S+) (into the folder src|there too)\.') {
            Copy-Item -LiteralPath (Join-Path $dir $Matches[1]) -Destination (Join-Path $dir 'src') -Force
            $copied++
        }
    }
    if ($copied -eq 0) { [void]$all.followed.Add('not reached') }
    else {
        $src = Join-Path $dir 'src'
        $console = Invoke-Bootstrap $src
        $seen.followed = Get-Hint $console
        if (-not (Test-Path -LiteralPath (Join-Path $src 'run_greet.py'))) { [void]$all.followed.Add('no start file was made in src') }
        if ($console -notmatch 'SETUP COMPLETE *\r?\n') { [void]$all.followed.Add('the second run did not end as a full success') }
        if ((Read-Text (Join-Path $src '~run.out.txt')) -notmatch 'Good morning, friend!') { [void]$all.followed.Add('the EXE did not greet') }
    }
} catch { [void]$all.scripts.Add([string]$_.Exception.Message); [void]$all.followed.Add([string]$_.Exception.Message) }

# --- main
$dir = New-Case 'main' @{ 'requirements.txt' = "-r deps/base.txt`n"; 'deps\base.txt' = "rich`n"; 'src\tool\__init__.py' = ''; 'src\tool\__main__.py' = "print('hi')`n"; 'docs\conf.py' = "x = 1`n" }
try {
    $seen.main = Get-Hint (Invoke-Bootstrap $dir)
    $want = @('Hint: your program is in the folder src, and this script only starts a program in its own folder.',
              '  1. Copy run_setup.bat into the folder src.',
              '     Copy requirements.txt there too. It lists what the program needs.',
              '     It points to other files, in lines with -r or -c. Copy those too, into the same subfolders of src.',
              '  2. Open the folder src and start run_setup.bat there.')
    if (($seen.main -join "`n") -ne ($want -join "`n")) { [void]$all.main.Add('the hint is not the five lines about src') }
} catch { [void]$all.main.Add([string]$_.Exception.Message) }

# --- quiet
$files['pyproject.toml'] = $project + "`nother = `"greeter.cli:greet`"`n"
$dir = New-Case 'quiet' $files
try {
    $seen.quiet = Get-Hint (Invoke-Bootstrap $dir)
    $text = $seen.quiet -join "`n"
    if ($text -match 'folder src') { [void]$all.quiet.Add('the window sends the person to src, where setup could not start the program either') }
    if ($text -notmatch 'found \.py file\(s\) in a subfolder') { [void]$all.quiet.Add('the older hint is gone') }
} catch { [void]$all.quiet.Add([string]$_.Exception.Message) }

# The logs go up one folder under one name pattern, so the upload step needs one line for all of them.
foreach ($case in @('scripts', 'scripts\src', 'main', 'quiet')) {
    foreach ($f in @('~src_console.log', '~setup.log', '~run.err.txt')) {
        $from = Join-Path (Join-Path $root $case) $f
        if (Test-Path -LiteralPath $from) { Copy-Item -LiteralPath $from -Destination (Join-Path $root ('~src_' + $case.Replace('\', '_') + '_' + $f.TrimStart('~'))) -Force }
    }
}
$bad = 0
foreach ($k in $names) {
    $bad += $all[$k].Count
    Write-Host ('=== src hint, {0}: {1} problem(s) ===' -f $k, $all[$k].Count)
    foreach ($p in $all[$k]) { Write-Host ('problem: ' + $p) }
    $seen[$k] | ForEach-Object { Write-Host $_ }
}

Write-NdjsonRow ([ordered]@{
    id = 'self.srchint.scripts'; req = 'REQ-002.41, REQ-002.42'; pass = ($all.scripts.Count -eq 0)
    desc = 'A package in the folder src whose command is in pyproject.toml: the window names src and the files to copy, and no other folder'
    details = [ordered]@{ problems = @($all.scripts); hint = @($seen.scripts) }
})
Write-NdjsonRow ([ordered]@{
    id = 'self.srchint.followed'; req = 'REQ-002.41'; pass = ($all.followed.Count -eq 0)
    desc = 'After those steps, done as written, the run in src builds an EXE that starts the program'
    details = [ordered]@{ problems = @($all.followed) }
})
Write-NdjsonRow ([ordered]@{
    id = 'self.srchint.main'; req = 'REQ-002.41, REQ-002.42'; pass = ($all.main.Count -eq 0)
    desc = 'A package in the folder src with a __main__.py: the window names src, not the folder of that file'
    details = [ordered]@{ problems = @($all.main); hint = @($seen.main) }
})
Write-NdjsonRow ([ordered]@{
    id = 'self.srchint.quiet'; req = 'REQ-002.41'; pass = ($all.quiet.Count -eq 0)
    desc = 'A package in the folder src that setup could not start from there either: nothing is said about src'
    details = [ordered]@{ problems = @($all.quiet); hint = @($seen.quiet) }
})
if ($bad -gt 0) { exit 1 }
exit 0
