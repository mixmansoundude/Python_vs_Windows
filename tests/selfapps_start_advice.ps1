# ASCII only
# selfapps_start_advice.ps1 - README REQ-018.73, .74, .76 and .90 to .97: a program that a plain start does not start (a web app, a Django
# site, a file of tests) or that needs something this computer lacks (a key, Playwright's browser). Setup must not claim a success for
# it, and has to say what to do. Every case then does what the window said, word for word, and checks that it works.
#
#   fastapi     requirements.txt lacks the web server. 1: the window names the package (self.start.missing). 2: with it added, the window
#               ends with the start command (self.start.fastapi), which is run (.command). 3: the folder is copied to another place, which
#               reuses the EXE; the steps are the same and work there (self.start.again)
#   flask       a Flask app without app.run, in a folder with an accent in its name (self.start.flask)
#   tests       a file of pytest tests (self.start.tests), and the same when no EXE could be built (self.start.noexe)
#   django      manage.py with no command (self.start.django) and with runserver (self.start.django.exe)
#   key         the openai package without OPENAI_API_KEY. The value set here is made up, and nothing is sent: the program only makes
#               the client (self.need.key and .followed). In between a run in a window that was open before is told to close it
#   browser     a Playwright page before "playwright install", with a LOCALAPPDATA of its own, so that a browser of this computer is
#               neither used nor added to (self.need.browser and .followed)
#
# tests/test_start_advice.py runs the two helpers on many more shapes of program.
#
# derived requirement: ids and req tags stay literal at each Write-NdjsonRow call site (tools/check_ndjson_registry.py and the
# requirement-trace tests scan text, not PowerShell).
#
# Lane: contract-uv only (the lane with the most wall-clock headroom).
# Emits: self.start.missing, self.start.fastapi, self.start.fastapi.command, self.start.again
#        self.start.flask, self.start.tests, self.start.noexe, self.start.django
#        self.start.django.exe, self.need.key, self.need.key.followed, self.need.browser
#        self.need.browser.followed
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
    Write-NdjsonRow ([ordered]@{ id = 'self.start.missing'; req = 'REQ-018.90, REQ-018.91'; pass = $true; desc = 'A FastAPI app without a web server in requirements.txt (skipped on non-Windows)'; details = $skip })
    Write-NdjsonRow ([ordered]@{ id = 'self.start.fastapi'; req = 'REQ-018.74, REQ-018.76, REQ-018.90, REQ-018.93'; pass = $true; desc = 'With that package added, the window claims no success, asks no more questions and ends with the command that starts the app (skipped on non-Windows)'; details = $skip })
    Write-NdjsonRow ([ordered]@{ id = 'self.start.fastapi.command'; req = 'REQ-018.90'; pass = $true; desc = 'That command, run as printed, serves the page it names (skipped on non-Windows)'; details = $skip })
    Write-NdjsonRow ([ordered]@{ id = 'self.start.again'; req = 'REQ-018.94'; pass = $true; desc = 'A second start after the folder was copied to another place reuses the EXE and ends with the same steps, which work there (skipped on non-Windows)'; details = $skip })
    Write-NdjsonRow ([ordered]@{ id = 'self.start.flask'; req = 'REQ-018.90, REQ-018.93'; pass = $true; desc = 'A Flask app that only makes its pages (skipped on non-Windows)'; details = $skip })
    Write-NdjsonRow ([ordered]@{ id = 'self.start.tests'; req = 'REQ-018.91, REQ-018.93'; pass = $true; desc = 'A file of pytest tests (skipped on non-Windows)'; details = $skip })
    Write-NdjsonRow ([ordered]@{ id = 'self.start.noexe'; req = 'REQ-018.76, REQ-018.93'; pass = $true; desc = 'The same when no EXE could be built (skipped on non-Windows)'; details = $skip })
    Write-NdjsonRow ([ordered]@{ id = 'self.start.django'; req = 'REQ-018.92, REQ-018.93'; pass = $true; desc = 'A Django site started without a command (skipped on non-Windows)'; details = $skip })
    Write-NdjsonRow ([ordered]@{ id = 'self.start.django.exe'; req = 'REQ-018.92'; pass = $true; desc = 'A Django site started with runserver, which stops in the EXE (skipped on non-Windows)'; details = $skip })
    Write-NdjsonRow ([ordered]@{ id = 'self.need.key'; req = 'REQ-018.73, REQ-018.74, REQ-018.95, REQ-018.96'; pass = $true; desc = 'A program without its OpenAI key (skipped on non-Windows)'; details = $skip })
    Write-NdjsonRow ([ordered]@{ id = 'self.need.key.followed'; req = 'REQ-018.95'; pass = $true; desc = 'After the setx line the second bootstrap is a full success, and the value is in no file or window of setup (skipped on non-Windows)'; details = $skip })
    Write-NdjsonRow ([ordered]@{ id = 'self.need.browser'; req = 'REQ-018.76, REQ-018.97'; pass = $true; desc = 'A Playwright program without its browser (skipped on non-Windows)'; details = $skip })
    Write-NdjsonRow ([ordered]@{ id = 'self.need.browser.followed'; req = 'REQ-018.97'; pass = $true; desc = 'After the two commands, run as printed, the program prints the title of its page (skipped on non-Windows)'; details = $skip })
    exit 0
}
$batchPath = Join-Path $repo 'run_setup.bat'
$utf8 = New-Object System.Text.UTF8Encoding($false)
$runTimeoutMs = 900000
$hintHead = '*** HINT: '

$fastapiApp = @'
from fastapi import FastAPI

app = FastAPI()


@app.get("/")
def home():
    return {"pets": 2}
'@ -replace "`r", ''
$flaskApp = @'
from flask import Flask

app = Flask(__name__)


@app.route("/")
def home():
    return "MY FLASK PAGE"
'@ -replace "`r", ''
$testsApp = @'
import pytest


def with_tax(price):
    return round(price * 1.2, 2)


def test_tax():
    assert with_tax(10) == 12.0


def test_text_is_refused():
    with pytest.raises(TypeError):
        with_tax("ten")
'@ -replace "`r", ''
$manage = @'
import os
import sys


def main():
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "mysite.settings")
    from django.core.management import execute_from_command_line

    execute_from_command_line(sys.argv)


if __name__ == "__main__":
    main()
'@ -replace "`r", ''
$settings = @'
SECRET_KEY = "only-for-practice"
DEBUG = True
ALLOWED_HOSTS = []
INSTALLED_APPS = []
MIDDLEWARE = []
ROOT_URLCONF = "mysite.urls"
DATABASES = {}
'@ -replace "`r", ''
$urls = @'
from django.http import HttpResponse
from django.urls import path


def index(request):
    return HttpResponse("MY DJANGO PAGE")


urlpatterns = [path("", index)]
'@ -replace "`r", ''
$keyApp = @'
from openai import OpenAI

client = OpenAI()
print("CLIENT READY")
'@ -replace "`r", ''
$browserApp = @'
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page()
    page.set_content("<title>My first page</title>")
    print("TITLE", page.title())
    browser.close()
'@ -replace "`r", ''

function Read-Text {
    param([string]$Path)
    if (-not (Test-Path -LiteralPath $Path)) { return '' }
    try { return [System.IO.File]::ReadAllText($Path) } catch { return '' }
}

# One default bootstrap of the folder with closed standard input; the console text goes to $LogName. Returns the text, or
# throws when the run does not end in time. The settings that could skip or answer for the run are cleared in the wrapper.
function Invoke-Bootstrap {
    param([string]$Dir, [string]$LogName, [string]$Arguments = '', [string[]]$Also = @())
    $lines = @('@echo off', 'set "HP_SKIP_NIVISA=1"')
    foreach ($k in @('HP_SKIP_ENTRY_SMOKE', 'HP_SKIP_EXE_SMOKERUN', 'HP_TEST_FORCE_EMIT_FAIL', 'HP_TEST_CHECKPOINT_ANSWER', 'HINT_JSON',
                     'HP_TEST_LASTCHANCE_ANSWER', 'HP_PVW_KNOWN_IDEMPOTENT', 'PVW_BUILDER', 'PVW_PROVIDER', 'OPENAI_API_KEY',
                     'OPENAI_ADMIN_KEY')) { $lines += ('set "' + $k + '="') }
    if (-not [Environment]::GetEnvironmentVariable('HP_CI_LANE')) { $lines += 'set "HP_CI_LANE=test"' }
    $lines += $Also
    $lines += @("call run_setup.bat $Arguments > $LogName 2>&1 < nul", 'exit /b %ERRORLEVEL%')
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
    foreach ($f in $Files.Keys) {
        $full = Join-Path $dir $f
        New-Item -ItemType Directory -Force -Path (Split-Path -Parent $full) | Out-Null
        [System.IO.File]::WriteAllText($full, $Files[$f], $utf8)
    }
    return $dir
}

# The lines of the last advice in the window, which has to come after the briefing. What is wrong goes to $Problems.
function Get-LastAdvice {
    param([string]$Console, [string]$Head, [System.Collections.ArrayList]$Problems)
    $last = $Console.LastIndexOf($hintHead + $Head)
    if ($last -lt 0) { [void]$Problems.Add('the advice is not shown: ' + $Head); return @() }
    $rest = $Console.Substring($last)
    if ($rest -match 'SAFE TO DELETE') { [void]$Problems.Add('the briefing follows the advice') }
    if ($Console -match '\[HINT\]\[RUNTIME_MISMATCH\]') { [void]$Problems.Add('the general advice is still shown next to it') }
    $out = @()
    foreach ($l in ($rest -split "`r?`n")) {
        if ($l -notmatch '^(\*\*\* |      )') { break }
        $out += $l
    }
    return $out
}

# README REQ-018.76 and .93: nothing in the window may read as if the program were running or as if the EXE were the way to run it.
function Test-NoSuccess {
    param([string]$Console, [System.Collections.ArrayList]$Problems, [string]$Heading = 'SETUP COMPLETE -- BUT YOUR PROGRAM IS NOT STARTED YET')
    if (-not $Console.Contains($Heading)) { [void]$Problems.Add('the briefing does not open with: ' + $Heading) }
    foreach ($t in @('Your standalone application is ready', 'Your app is ready', 'YOUR CODE RAN', 'your code ran', 'Double-click dist\')) {
        if ($Console.Contains($t)) { [void]$Problems.Add('the window says: ' + $t) }
    }
}

# The one line of the advice that matches, without its indent.
function Get-Line {
    param([string[]]$Lines, [string]$Pattern, [System.Collections.ArrayList]$Problems)
    $hit = @($Lines | Where-Object { $_ -match $Pattern })
    if ($hit.Count -ne 1) { [void]$Problems.Add('the advice does not show the one line ' + $Pattern); return '' }
    return $hit[0].Trim()
}

# Runs one printed line in the program's folder, as a person would paste it, and returns what it prints.
function Invoke-Line {
    param([string]$Dir, [string]$Line, [string]$LogName, [int]$TimeoutMs = 600000)
    Set-Content -LiteralPath (Join-Path $Dir '~adv_line.cmd') -Encoding ASCII -Value @('@echo off', $Line)
    $p = Start-Process -FilePath 'cmd.exe' -ArgumentList @('/c', "call ~adv_line.cmd > $LogName 2>&1 < nul") -WorkingDirectory $Dir -NoNewWindow -PassThru
    if (-not $p.WaitForExit($TimeoutMs)) { & taskkill.exe /F /T /PID $p.Id 2>&1 | Out-Null }
    return (Read-Text (Join-Path $Dir $LogName))
}

# The same for a line that starts a server: opens the address the advice names and ends the server. Returns the page.
function Get-Page {
    param([string]$Dir, [string]$Line, [string]$LogName, [string[]]$Advice, [string]$Expect, [System.Collections.ArrayList]$Problems)
    if (-not $Line) { return '' }
    if (($Advice -join "`n") -notmatch 'open this address in your browser: (http://\S+)') { [void]$Problems.Add('the advice names no address'); return '' }
    $url = $Matches[1]
    $busy = $true
    try { [void](Invoke-WebRequest -UseBasicParsing -TimeoutSec 2 -Uri $url) } catch { $busy = $false }
    if ($busy) { [void]$Problems.Add('premise: something else already answers at ' + $url) }
    Set-Content -LiteralPath (Join-Path $Dir '~adv_line.cmd') -Encoding ASCII -Value @('@echo off', $Line)
    $p = Start-Process -FilePath 'cmd.exe' -ArgumentList @('/c', "call ~adv_line.cmd > $LogName 2>&1 < nul") -WorkingDirectory $Dir -NoNewWindow -PassThru
    $page = ''
    foreach ($i in 1..60) {
        Start-Sleep -Seconds 1
        try { $page = [string](Invoke-WebRequest -UseBasicParsing -TimeoutSec 5 -Uri $url).Content } catch { $page = '' }
        if ($page -or $p.HasExited) { break }
    }
    & taskkill.exe /F /T /PID $p.Id 2>&1 | Out-Null
    Start-Sleep -Seconds 1
    if ($page -notmatch $Expect) { [void]$Problems.Add('the page is not served at ' + $url + ': ' + (Read-Text (Join-Path $Dir $LogName))) }
    return $page
}

$root = Join-Path $here '~selftest_start_advice'
if (Test-Path -LiteralPath $root) { Remove-Item -LiteralPath $root -Recurse -Force }
$all = @{}
$seen = @{}
$names = @('missing', 'fastapi', 'fastapiCommand', 'again', 'flask', 'tests', 'noexe', 'django', 'djangoExe', 'key', 'keyFollowed', 'browser', 'browserFollowed')
foreach ($k in $names) { $all[$k] = New-Object System.Collections.ArrayList; $seen[$k] = @() }

# --- fastapi: the package is missing, then added, then the same folder once more
$dir = New-Case 'fastapi' @{ 'main.py' = $fastapiApp; 'requirements.txt' = "fastapi`n" }
try {
    $console = Invoke-Bootstrap $dir '~adv_console.log'
    $seen.missing = @(Get-LastAdvice $console 'this is a FastAPI app' $all.missing)
    Test-NoSuccess $console $all.missing
    $word = ''
    if (($seen.missing -join "`n") -match 'add a line with just this word: (\S+) \*\*\*') { $word = $Matches[1] }
    if ($word -ne 'uvicorn') { [void]$all.missing.Add('the advice does not name the package: ' + $word) }
    Add-Content -LiteralPath (Join-Path $dir 'requirements.txt') -Value $word -Encoding ASCII
    $console = Invoke-Bootstrap $dir '~adv_console2.log'
    $seen.fastapi = @(Get-LastAdvice $console 'this is a FastAPI app' $all.fastapi)
    Test-NoSuccess $console $all.fastapi
    foreach ($t in @('Want to build an optimized version', 'As an extra diagnostic check')) {
        if ($console.Contains($t)) { [void]$all.fastapi.Add('a question about a program that is not started: ' + $t) }
    }
    if ($console.IndexOf($hintHead) -gt $console.IndexOf('SETUP COMPLETE')) { [void]$all.fastapi.Add('the advice does not follow the run status') }
    if ($console -match '(?m)^ *"[^"]+python\.exe" "main\.py"') { [void]$all.fastapi.Add('the briefing still shows a plain start with Python') }
    if (-not $console.Contains('KEEP these files with your project')) { [void]$all.fastapi.Add('the rest of the briefing is missing') }
    $status = (Read-Text (Join-Path $dir '~bootstrap.status.json')) | ConvertFrom-Json
    if ($status.state -ne 'ok' -or $status.exitCode -ne 0) { [void]$all.fastapi.Add('the run no longer ends as ok with 0') }
    $line = Get-Line $seen.fastapi '^ +"[^"]+python\.exe" -m uvicorn "main:app"$' $all.fastapi
    if (-not $line) { [void]$all.fastapiCommand.Add('not reached') }
    [void](Get-Page $dir $line '~adv_line.txt' $seen.fastapi 'swagger' $all.fastapiCommand)
    $dir = Join-Path $root 'fastapi_moved\fastapi'
    New-Item -ItemType Directory -Force -Path (Split-Path -Parent $dir) | Out-Null
    Copy-Item -LiteralPath (Join-Path $root 'fastapi') -Destination $dir -Recurse -Force
    Rename-Item -LiteralPath (Join-Path $root 'fastapi\.uv_env') -NewName '.uv_env_old'
    $console = Invoke-Bootstrap $dir '~adv_console3.log'
    if ($console -notmatch 'Fast path: skipping PyInstaller rebuild') { [void]$all.again.Add('premise: the EXE was not reused') }
    $seen.again = @(Get-LastAdvice $console 'this is a FastAPI app' $all.again)
    if (($seen.again -join "`n") -ne ($seen.fastapi -join "`n")) { [void]$all.again.Add('the steps are not the same') }
    $line = Get-Line $seen.again '^ +"[^"]+python\.exe" -m uvicorn "main:app"$' $all.again
    [void](Get-Page $dir $line '~adv_line3.txt' $seen.again 'swagger' $all.again)
} catch { foreach ($k in @('missing', 'fastapi', 'fastapiCommand', 'again')) { [void]$all[$k].Add([string]$_.Exception.Message) } }

# --- flask
$accented = 'Jos' + [char]0xE9
$dir = New-Case "flask\$accented" @{ 'app.py' = $flaskApp; 'requirements.txt' = "flask`n" }
try {
    $console = Invoke-Bootstrap $dir '~adv_console.log'
    $seen.flask = @(Get-LastAdvice $console 'this is a Flask app' $all.flask)
    Test-NoSuccess $console $all.flask
    # The environment is in the folder of the program, so the line needs neither that folder nor its accent.
    $line = Get-Line $seen.flask '^ +"\.uv_env\\[^"]+python\.exe" -m flask --app "app\.py:app" run$' $all.flask
    [void](Get-Page $dir $line '~adv_line.txt' $seen.flask 'MY FLASK PAGE' $all.flask)
} catch { [void]$all.flask.Add([string]$_.Exception.Message) }

# --- tests, and once more in a folder of its own with both EXE builds forced to fail
$dir = New-Case 'tests' @{ 'test_prices.py' = $testsApp }
try {
    $console = Invoke-Bootstrap $dir '~adv_console.log'
    $seen.tests = @(Get-LastAdvice $console 'test_prices.py holds tests' $all.tests)
    Test-NoSuccess $console $all.tests
    $line = Get-Line $seen.tests '^ +"[^"]+python\.exe" -m pytest "test_prices\.py"$' $all.tests
    if ($line) {
        $text = Invoke-Line $dir $line '~adv_line.txt'
        if ($text -notmatch '2 passed') { [void]$all.tests.Add('the command does not run the two tests: ' + $text) }
    }
} catch { [void]$all.tests.Add([string]$_.Exception.Message) }
$dir = New-Case 'noexe' @{ 'test_prices.py' = $testsApp }
try {
    $console = Invoke-Bootstrap $dir '~adv_console.log' '' @('set "HP_TEST_FORCE_PYINSTALLER_FAIL=1"', 'set "HP_TEST_FORCE_NUITKA_FAIL=1"')
    if (Test-Path -LiteralPath (Join-Path $dir 'dist\noexe.exe')) { [void]$all.noexe.Add('premise: an EXE was built') }
    $seen.noexe = @(Get-LastAdvice $console 'test_prices.py holds tests' $all.noexe)
    Test-NoSuccess $console $all.noexe 'NO STANDALONE .EXE -- AND YOUR PROGRAM IS NOT STARTED YET'
    if ($console -match '(?m)^ *"[^"]+python\.exe" "test_prices\.py"') { [void]$all.noexe.Add('the briefing still shows a plain start with Python') }
} catch { [void]$all.noexe.Add([string]$_.Exception.Message) }

# --- django
$dir = New-Case 'django' @{ 'manage.py' = $manage; 'mysite\__init__.py' = ''; 'mysite\settings.py' = $settings; 'mysite\urls.py' = $urls }
try {
    $console = Invoke-Bootstrap $dir '~adv_console.log'
    $seen.django = @(Get-LastAdvice $console 'this is a Django site' $all.django)
    Test-NoSuccess $console $all.django
    if (($seen.django -join "`n") -notmatch 'Started without a command, manage\.py only lists what it can do') { [void]$all.django.Add('the reason is another one') }
    $line = Get-Line $seen.django '^ +"[^"]+python\.exe" "manage\.py" runserver$' $all.django
    [void](Get-Page $dir $line '~adv_line.txt' $seen.django 'MY DJANGO PAGE' $all.django)
    $console = Invoke-Bootstrap $dir '~adv_console2.log' 'manage.py runserver'
    if ((Read-Text (Join-Path $dir '~run.err.txt')) -notmatch 'RuntimeError: Script runserver does not exist') { [void]$all.djangoExe.Add('premise: Django did not stop in the EXE') }
    $seen.djangoExe = @(Get-LastAdvice $console 'this is a Django site' $all.djangoExe)
    if (($seen.djangoExe -join "`n") -notmatch 'It starts itself a second time, which an \.exe cannot do') { [void]$all.djangoExe.Add('the reason is not said') }
    $line = Get-Line $seen.djangoExe '^ +dist\\django\.exe runserver --noreload$' $all.djangoExe
    [void](Get-Page $dir $line '~adv_line2.txt' $seen.djangoExe 'MY DJANGO PAGE' $all.djangoExe)
} catch { [void]$all.django.Add([string]$_.Exception.Message); [void]$all.djangoExe.Add([string]$_.Exception.Message) }

# --- key: setx writes to the user's part of the registry, and only a new window reads it, so the wrapper reads it from there
$dir = New-Case 'key' @{ 'story.py' = $keyApp; 'requirements.txt' = "openai`n" }
$before = [Environment]::GetEnvironmentVariable('OPENAI_API_KEY', 'User')
$made = 'made-up-' + [Guid]::NewGuid().ToString('N')
try {
    $console = Invoke-Bootstrap $dir '~adv_console.log'
    $seen.key = @(Get-LastAdvice $console 'your program needs a key that is not on this computer yet: OPENAI_API_KEY' $all.key)
    $question = $console.IndexOf('*** Verification finished')
    if ($question -lt 0 -or $console.IndexOf($hintHead) -gt $question) { [void]$all.key.Add('the advice does not come before the first question about the run') }
    $line = Get-Line $seen.key '^ +setx OPENAI_API_KEY "YOUR-KEY"$' $all.key
    if (-not $line) { [void]$all.keyFollowed.Add('not reached') }
    else {
        [void](Invoke-Line $dir $line.Replace('YOUR-KEY', $made) '~adv_line.txt')
        $value = [Environment]::GetEnvironmentVariable('OPENAI_API_KEY', 'User')
        if ($value -ne $made) { [void]$all.keyFollowed.Add('the line did not set the value') }
        # Invoke-Bootstrap clears the value for its run, which is how it looks in a window that was open before.
        $console = Invoke-Bootstrap $dir '~adv_console2.log'
        $again = @(Get-LastAdvice $console 'Windows already keeps a value for OPENAI_API_KEY' $all.keyFollowed)
        if (($again -join "`n") -match 'setx') { [void]$all.keyFollowed.Add('a value that is there would be replaced') }
        $console = Invoke-Bootstrap $dir '~adv_console3.log' '' @('set "OPENAI_API_KEY=' + $value + '"')
        if ($console -notmatch 'SETUP COMPLETE *\r?\n' -and $console -notmatch 'Fast path: skipping PyInstaller rebuild') { [void]$all.keyFollowed.Add('the second run did not end as a full success') }
        if (($console + (Read-Text (Join-Path $dir '~run.out.txt'))) -notmatch 'CLIENT READY') { [void]$all.keyFollowed.Add('the program did not get past the key') }
        if ($console.Contains($hintHead)) { [void]$all.keyFollowed.Add('the second run still shows advice') }
        Remove-Item -LiteralPath (Join-Path $dir '~adv_launch.cmd'), (Join-Path $dir '~adv_line.cmd') -Force -ErrorAction SilentlyContinue
        foreach ($f in Get-ChildItem -LiteralPath $dir -File) {
            if ((Read-Text $f.FullName).Contains($made)) { [void]$all.keyFollowed.Add('the value is in ' + $f.Name) }
        }
    }
} catch { [void]$all.key.Add([string]$_.Exception.Message); [void]$all.keyFollowed.Add([string]$_.Exception.Message) }
finally {
    # $null reaches .NET as an empty text here, and .NET 9 and later then keep an empty value in place of removing it.
    if ($null -eq $before) { Remove-ItemProperty -LiteralPath 'HKCU:\Environment' -Name 'OPENAI_API_KEY' -ErrorAction SilentlyContinue }
    else { [Environment]::SetEnvironmentVariable('OPENAI_API_KEY', $before, 'User') }
}
if ($null -eq $before -and (Get-Item -LiteralPath 'HKCU:\Environment').GetValueNames() -contains 'OPENAI_API_KEY') { [void]$all.keyFollowed.Add('this test left a value behind in the registry') }

# --- browser: the install command downloads from Playwright's own server, so it is tried up to three times
$dir = New-Case 'browser' @{ 'page_title.py' = $browserApp; 'requirements.txt' = "playwright`n" }
$localBefore = $env:LOCALAPPDATA
$browsersBefore = $env:PLAYWRIGHT_BROWSERS_PATH
$local = Join-Path $root 'local'
New-Item -ItemType Directory -Force -Path $local | Out-Null
$cache = Join-Path $local 'ms-playwright'
try {
    $env:LOCALAPPDATA = $local
    $env:PLAYWRIGHT_BROWSERS_PATH = $null
    $console = Invoke-Bootstrap $dir '~adv_console.log'
    $seen.browser = @(Get-LastAdvice $console 'Playwright needs a browser of its own' $all.browser)
    if ($console.Contains('Double-click dist\')) { [void]$all.browser.Add('the briefing still says to double-click the EXE') }
    $install = Get-Line $seen.browser '^ +"[^"]+python\.exe" -m playwright install chromium$' $all.browser
    $start = Get-Line $seen.browser '^ +"[^"]+python\.exe" "page_title\.py"$' $all.browser
    if (-not $install -or -not $start) { [void]$all.browserFollowed.Add('not reached') }
    else {
        foreach ($i in 1..3) {
            $text = Invoke-Line $dir $install '~adv_line.txt'
            if (Test-Path -LiteralPath $cache) { break }
            Start-Sleep -Seconds 20
        }
        if (-not (Test-Path -LiteralPath $cache)) { [void]$all.browserFollowed.Add('the install command brought no browser: ' + $text) }
        $text = Invoke-Line $dir $start '~adv_line2.txt' 120000
        if ($text -notmatch 'TITLE My first page') { [void]$all.browserFollowed.Add('the program did not print the title: ' + $text) }
    }
} catch { [void]$all.browser.Add([string]$_.Exception.Message); [void]$all.browserFollowed.Add([string]$_.Exception.Message) }
finally { $env:LOCALAPPDATA = $localBefore; $env:PLAYWRIGHT_BROWSERS_PATH = $browsersBefore }

# The console logs go up one folder under one name pattern, so the upload step needs one line for all of them.
foreach ($case in @('fastapi', 'fastapi_moved', 'flask', 'tests', 'noexe', 'django', 'key', 'browser')) {
    foreach ($f in @('~adv_console.log', '~adv_console2.log', '~adv_console3.log', '~adv_line.txt', '~adv_line2.txt', '~adv_line3.txt', '~setup.log', '~run.err.txt')) {
        $src = Join-Path (Join-Path $root $case.Replace('flask', "flask\$accented").Replace('fastapi_moved', 'fastapi_moved\fastapi')) $f
        if (Test-Path -LiteralPath $src) { Copy-Item -LiteralPath $src -Destination (Join-Path $root ('~adv_' + $case + '_' + $f.TrimStart('~'))) -Force }
    }
}
$bad = 0
foreach ($k in $names) {
    $bad += $all[$k].Count
    Write-Host ('=== {0}: {1} problem(s) ===' -f $k, $all[$k].Count)
    foreach ($p in $all[$k]) { Write-Host ('problem: ' + $p) }
    $seen[$k] | ForEach-Object { Write-Host $_ }
}

Write-NdjsonRow ([ordered]@{
    id = 'self.start.missing'; req = 'REQ-018.90, REQ-018.91'; pass = ($all.missing.Count -eq 0)
    desc = 'A FastAPI app without a web server in requirements.txt: the window names the package and says how to add it'
    details = [ordered]@{ problems = @($all.missing); seen = @($seen.missing) }
})
Write-NdjsonRow ([ordered]@{
    id = 'self.start.fastapi'; req = 'REQ-018.74, REQ-018.76, REQ-018.90, REQ-018.93'; pass = ($all.fastapi.Count -eq 0)
    desc = 'With that package added, the window claims no success, asks no more questions and ends with the command that starts the app'
    details = [ordered]@{ problems = @($all.fastapi); seen = @($seen.fastapi) }
})
Write-NdjsonRow ([ordered]@{
    id = 'self.start.fastapi.command'; req = 'REQ-018.90'; pass = ($all.fastapiCommand.Count -eq 0)
    desc = 'That command, run as printed, serves the page it names'
    details = [ordered]@{ problems = @($all.fastapiCommand); seen = @($seen.fastapiCommand) }
})
Write-NdjsonRow ([ordered]@{
    id = 'self.start.again'; req = 'REQ-018.94'; pass = ($all.again.Count -eq 0)
    desc = 'A second start after the folder was copied to another place reuses the EXE and ends with the same steps, which work there'
    details = [ordered]@{ problems = @($all.again); seen = @($seen.again) }
})
Write-NdjsonRow ([ordered]@{
    id = 'self.start.flask'; req = 'REQ-018.90, REQ-018.93'; pass = ($all.flask.Count -eq 0)
    desc = 'A Flask app that only makes its pages: the command from the window serves the page'
    details = [ordered]@{ problems = @($all.flask); seen = @($seen.flask) }
})
Write-NdjsonRow ([ordered]@{
    id = 'self.start.tests'; req = 'REQ-018.91, REQ-018.93'; pass = ($all.tests.Count -eq 0)
    desc = 'A file of pytest tests: the command from the window runs them'
    details = [ordered]@{ problems = @($all.tests); seen = @($seen.tests) }
})
Write-NdjsonRow ([ordered]@{
    id = 'self.start.noexe'; req = 'REQ-018.76, REQ-018.93'; pass = ($all.noexe.Count -eq 0)
    desc = 'The same when no EXE could be built: the window does not say that the code ran'
    details = [ordered]@{ problems = @($all.noexe); seen = @($seen.noexe) }
})
Write-NdjsonRow ([ordered]@{
    id = 'self.start.django'; req = 'REQ-018.92, REQ-018.93'; pass = ($all.django.Count -eq 0)
    desc = 'A Django site started without a command: the command from the window serves the page'
    details = [ordered]@{ problems = @($all.django); seen = @($seen.django) }
})
Write-NdjsonRow ([ordered]@{
    id = 'self.start.django.exe'; req = 'REQ-018.92'; pass = ($all.djangoExe.Count -eq 0)
    desc = 'A Django site started with runserver, which stops in the EXE: the window says why, and its --noreload command makes the EXE serve the page'
    details = [ordered]@{ problems = @($all.djangoExe); seen = @($seen.djangoExe) }
})
Write-NdjsonRow ([ordered]@{
    id = 'self.need.key'; req = 'REQ-018.73, REQ-018.74, REQ-018.95, REQ-018.96'; pass = ($all.key.Count -eq 0)
    desc = 'A program without its OpenAI key: the window names the variable and the setx line, before the questions and at the very end'
    details = [ordered]@{ problems = @($all.key); seen = @($seen.key) }
})
Write-NdjsonRow ([ordered]@{
    id = 'self.need.key.followed'; req = 'REQ-018.95'; pass = ($all.keyFollowed.Count -eq 0)
    desc = 'After the setx line the second bootstrap is a full success, and the value is in no file or window of setup'
    details = [ordered]@{ problems = @($all.keyFollowed); seen = @($seen.keyFollowed) }
})
Write-NdjsonRow ([ordered]@{
    id = 'self.need.browser'; req = 'REQ-018.76, REQ-018.97'; pass = ($all.browser.Count -eq 0)
    desc = 'A Playwright program without its browser: the window shows the install command and a start with Python, not the EXE'
    details = [ordered]@{ problems = @($all.browser); seen = @($seen.browser) }
})
Write-NdjsonRow ([ordered]@{
    id = 'self.need.browser.followed'; req = 'REQ-018.97'; pass = ($all.browserFollowed.Count -eq 0)
    desc = 'After the two commands, run as printed, the program prints the title of its page'
    details = [ordered]@{ problems = @($all.browserFollowed); seen = @($seen.browserFollowed) }
})
if ($bad -gt 0) { exit 1 }
exit 0
