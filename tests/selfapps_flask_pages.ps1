# ASCII only
# selfapps_flask_pages.ps1 - README REQ-007.25 to REQ-007.29 and REQ-007.32: the EXE of a Flask app shows its pages.
#
# Found by PR 617 (the Flask tutorial of Visual Studio Code): the one-file EXE held only code. Its server started, and every
# page was "Internal Server Error" (jinja2.exceptions.TemplateNotFound). A server that starts proves little, so each row here
# fetches pages from the running EXE and reads them.
#
# One folder, three default bootstraps. The program is written below: app.py with a templates and a static folder and
# app.run(debug=True), a package shop with a Blueprint whose template_folder has a name of its own, and a folder "private"
# that no page uses. Its address /stop ends it with exit code 0, so a run ends by itself, as Ctrl+C would end it.
# derived requirement: both import Flask with "from flask import *", as many programs do; that form once recorded no page
# folder, so the EXE answered every page with error 500 (CodeRabbit, PR 628).
#   self.flask.pages        first run: the home page, the style sheet and the shop page come from the EXE with status 200, the
#                           console names the folders and says what to do after a change and how to build by hand, and the
#                           EXE's own listing holds nothing of "private"
#   self.flask.pages.edit   home.html was changed while the server of the first run was still running (the likely moment);
#                           the second run builds again and its EXE shows the new text; it is started with the full path of
#                           app.py, as a file dragged onto run_setup.bat is
#   self.flask.pages.reuse  nothing changed: the third run starts the cached EXE, which shows the new text
# Get-FlaskPagesProblems is a pure function over plain values; tests/test_web_folders.py runs it on synthetic runs.
#
# Lane: contract-uv only. Gating from its first run (AGENTS.md "New tests gate immediately"). 15-minute limit per run.
# Emits: self.flask.pages, self.flask.pages.edit, self.flask.pages.reuse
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

# The judge. Plain values in, a list of problems out (empty means pass). Kind is first, edit or reuse.
function Get-FlaskPagesProblems {
    param([string]$Kind, [string]$HomePage, [string]$CssPage, [string]$ShopPage, [bool]$FromExe, [string]$Console,
          [string]$Listing, [int]$ExitCode, [bool]$TimedOut)
    $out = New-Object System.Collections.ArrayList
    if ($TimedOut) { [void]$out.Add('the bootstrap did not finish within 15 minutes') }
    $text = if ($Kind -eq 'first') { 'HOME_ONE' } else { 'HOME_TWO' }
    if ($HomePage -notmatch ('^200 [\s\S]*' + $text)) { [void]$out.Add("the home page is not status 200 with $text") }
    if ($CssPage -notmatch '^200 [\s\S]*rebeccapurple') { [void]$out.Add('the style sheet in static was not served') }
    if ($ShopPage -notmatch '^200 [\s\S]*SHOP_PAGE') { [void]$out.Add('the page of the shop package was not served') }
    if (-not $FromExe) { [void]$out.Add('the server that answered was not the EXE in dist') }
    if ($ExitCode -ne 0) { [void]$out.Add("the bootstrap exited $ExitCode, expected 0") }
    $built = $Console -match [regex]::Escape('[INFO] Building standalone executable')
    if ($Kind -eq 'reuse') {
        if ($built) { [void]$out.Add('nothing changed, but the EXE was built again') }
        if ($Console -notmatch [regex]::Escape('[INFO] Fast path: reusing dist\')) { [void]$out.Add('the cached EXE was not reused') }
        return $out
    }
    if (-not $built) { [void]$out.Add('no EXE was built') }
    foreach ($line in @(
        '[INFO] Your Flask app shows pages from these folders, so setup puts a copy of them in the EXE: shop\pages static templates',
        '[INFO] After you change a file in them, run run_setup.bat again. It builds a new EXE with the change.',
        '[INFO] To build the EXE yourself, add this to the PyInstaller command: --add-data shop\pages;shop\pages --add-data static;static --add-data templates;templates')) {
        if (-not $Console.Contains($line)) { [void]$out.Add('the console lacks: ' + $line) }
    }
    if (($Kind -eq 'edit') -and -not $Console.Contains('[INFO] Fast path: a changed file in the page folders of your Flask app counts as such a change too.')) { [void]$out.Add('the console does not say that a changed page makes it build again') }
    if ($Kind -eq 'first') {
        if ($Listing -notmatch 'home\.html') { [void]$out.Add('the listing of the EXE does not name home.html') }
        if ($Listing -match 'price_list') { [void]$out.Add('the EXE holds a file from the folder private') }
    }
    return $out
}

$desc = [ordered]@{
    first = 'README REQ-007.25: the EXE of a Flask app shows its pages, its style sheet and the page of a package'
    edit  = 'README REQ-007.28: a page changed since the build makes the next run build again, and the EXE shows the change'
    reuse = 'README REQ-007.28: with no change the next run starts the cached EXE, which still shows its pages'
}
function Write-Verdict {
    param([string]$Kind, [bool]$Pass, $Details)
    $row = switch ($Kind) {
        'first' { [ordered]@{ id = 'self.flask.pages'; req = 'REQ-007.25, REQ-007.26, REQ-007.27, REQ-007.29, REQ-007.32' } }
        'edit'  { [ordered]@{ id = 'self.flask.pages.edit'; req = 'REQ-007.28' } }
        'reuse' { [ordered]@{ id = 'self.flask.pages.reuse'; req = 'REQ-007.28' } }
    }
    $row.pass = $Pass; $row.desc = $desc[$Kind]; $row.details = $Details
    Write-NdjsonRow $row
}

$batchPath = Join-Path $repo 'run_setup.bat'
if ([System.Environment]::OSVersion.Platform -ne [System.PlatformID]::Win32NT) {
    foreach ($k in $desc.Keys) { Write-Verdict -Kind $k -Pass $true -Details ([ordered]@{ skip = $true; reason = 'non-windows-host' }) }
    exit 0
}

$work = Join-Path $here '~selftest_flaskpages'
if (Test-Path -LiteralPath $work) { Remove-Item -LiteralPath $work -Recurse -Force }
foreach ($d in 'templates', 'static', 'shop\pages', 'private') { New-Item -ItemType Directory -Force -Path (Join-Path $work $d) | Out-Null }
Copy-Item -LiteralPath $batchPath -Destination $work -Force
$files = [ordered]@{
    'requirements.txt' = @('flask')
    'app.py' = @(
        'import os', '', 'from flask import *', '', 'from shop import shop_pages', '',
        'app = Flask(__name__)', 'app.register_blueprint(shop_pages, url_prefix="/shop")', '', '',
        '@app.route("/")', 'def home():', '    return render_template("home.html")', '', '',
        '@app.route("/stop")', 'def stop():', '    os._exit(0)', '', '',
        'if __name__ == "__main__":', '    app.run(debug=True, port=5061)')
    'shop\__init__.py' = @(
        'from flask import *', '',
        'shop_pages = Blueprint("shop", __name__, template_folder="pages")', '', '',
        '@shop_pages.route("/")', 'def shop():', '    return render_template("shop.html")')
    'templates\home.html' = @('<link rel="stylesheet" href="{{ url_for(''static'', filename=''style.css'') }}">', '<h1>HOME_ONE</h1>')
    'static\style.css' = @('h1 { color: rebeccapurple; }')
    'shop\pages\shop.html' = @('<h1>SHOP_PAGE</h1>')
    'private\price_list.txt' = @('no page of the app uses this file')
}
foreach ($f in $files.Keys) { Set-Content -LiteralPath (Join-Path $work $f) -Value $files[$f] -Encoding Ascii }

# Skip hooks and test overrides of a leaked environment are cleared in the launched shell. HP_CI_LANE stays: it resolves the
# optional prompts without a keyboard.
$clearVars = @(
    'HP_SKIP_ENTRY_SMOKE', 'HP_SKIP_EXE_SMOKERUN', 'HP_SKIP_PEP723_WRITEBACK', 'HP_SKIP_AUTOPEP_DISCOVERY',
    'HP_SKIP_PIPREQS', 'HP_FORCE_CONDA_ONLY', 'PVW_PROVIDER', 'PVW_BUILDER', 'HP_DISABLE_HEURISTICS', 'HP_CI_SKIP_ENV')
$clearVars += @([Environment]::GetEnvironmentVariables().Keys | ForEach-Object { [string]$_ } | Where-Object { $_ -like 'HP_TEST_*' })

function Read-Text {
    param([string]$Path)
    if (Test-Path -LiteralPath $Path) { return [string](Get-Content -LiteralPath $Path -Raw -Encoding ASCII) }
    return ''
}
function Get-Page {
    param([string]$Path)
    try {
        $r = Invoke-WebRequest -Uri ('http://127.0.0.1:5061' + $Path) -UseBasicParsing -TimeoutSec 10 -SkipHttpErrorCheck
        $body = if ($r.Content -is [byte[]]) { [System.Text.Encoding]::ASCII.GetString($r.Content) } else { [string]$r.Content }
        return ([string][int]$r.StatusCode + ' ' + ($body -replace '[^\x20-\x7E]', ' '))
    } catch { return '' }
}
function Get-Copies {   # every process that runs from the scratch folder
    return @(Get-CimInstance Win32_Process -ErrorAction SilentlyContinue | Where-Object { $_.ExecutablePath -and ($_.ExecutablePath -like ($work + '\*')) })
}

$interpreter = ''
$allPass = $true
foreach ($kind in 'first', 'edit', 'reuse') {
    $console = '~fp_' + $kind + '_console.log'
    $launch = '~fp_' + $kind + '_launch.cmd'
    $lines = @('@echo off')
    foreach ($k in $clearVars) { $lines += ('set "' + $k + '="') }
    if (-not $env:HP_CI_LANE) { $lines += 'set "HP_CI_LANE=test"' }
    $start = if ($kind -eq 'edit') { 'call run_setup.bat "%~dp0app.py" > ' } else { 'call run_setup.bat > ' }   # dragged: the full path
    $lines += @(($start + $console + ' 2>&1 < nul'), 'exit /b %ERRORLEVEL%')
    Set-Content -LiteralPath (Join-Path $work $launch) -Value $lines -Encoding Ascii

    $homePage = ''; $css = ''; $shop = ''; $fromExe = $false; $timedOut = $false; $exitCode = -1
    $sw = [System.Diagnostics.Stopwatch]::StartNew()
    $p = Start-Process -FilePath 'cmd.exe' -ArgumentList @('/c', ('call ' + $launch)) -WorkingDirectory $work -NoNewWindow -PassThru
    $null = $p.Handle   # keeps ExitCode readable after WaitForExit(ms)
    while ((-not $p.HasExited) -and ($homePage -eq '') -and ($sw.Elapsed.TotalSeconds -lt 780)) {
        Start-Sleep -Milliseconds 500
        $homePage = Get-Page '/'
    }
    if ($homePage -ne '') {
        $css = Get-Page '/static/style.css'
        $shop = Get-Page '/shop/'
        $ids = @(Get-NetTCPConnection -LocalPort 5061 -State Listen -ErrorAction SilentlyContinue | ForEach-Object { $_.OwningProcess })
        $fromExe = @(Get-Copies | Where-Object { ($_.ProcessId -in $ids) -and ($_.ExecutablePath -like ($work + '\dist\*')) }).Count -gt 0
        if ($kind -eq 'first') { Set-Content -LiteralPath (Join-Path $work 'templates\home.html') -Value '<h1>HOME_TWO</h1>' -Encoding Ascii }
        $null = Get-Page '/stop'
    }
    $leftMs = [Math]::Max(1000, 900000 - [int]$sw.ElapsedMilliseconds)
    if ($p.WaitForExit($leftMs)) { $exitCode = $p.ExitCode } else {
        $timedOut = $true
        & taskkill.exe /F /T /PID $p.Id 2>&1 | Out-Null
    }
    $left = @(Get-Copies)
    foreach ($lp in $left) { Stop-Process -Id $lp.ProcessId -Force -ErrorAction SilentlyContinue }

    $consoleText = Read-Text (Join-Path $work $console)
    $listing = ''
    if ($kind -eq 'first') {
        foreach ($m in [regex]::Matches($consoleText, '(?m)^Interpreter: (\S.*?)\s*$')) { $interpreter = [string]$m.Groups[1].Value }
        $exe = @(Get-ChildItem -LiteralPath (Join-Path $work 'dist') -Filter '*.exe' -File -ErrorAction SilentlyContinue) | Select-Object -First 1
        if ($exe -and $interpreter) {
            $listing = [string]((& $interpreter -m PyInstaller.utils.cliutils.archive_viewer -l -r -b $exe.FullName 2>&1 | Out-String))
            Set-Content -LiteralPath (Join-Path $work '~fp_listing.txt') -Value ($listing -replace '[^\x20-\x7E\r\n]', '?') -Encoding Ascii
        }
    }
    foreach ($f in '~run.out.txt', '~run.err.txt', '~web_folders.txt') {
        if (Test-Path -LiteralPath (Join-Path $work $f)) { Copy-Item -LiteralPath (Join-Path $work $f) -Destination (Join-Path $work ('~fp_' + $kind + '_' + $f.TrimStart('~'))) -Force }
    }
    $problems = @(Get-FlaskPagesProblems -Kind $kind -HomePage $homePage -CssPage $css -ShopPage $shop -FromExe $fromExe -Console $consoleText -Listing $listing -ExitCode $exitCode -TimedOut $timedOut)
    $pass = ($problems.Count -eq 0)
    if (-not $pass) { $allPass = $false }
    $cut = { param($t) if ($t.Length -gt 160) { $t.Substring(0, 160) } else { $t } }
    Write-Verdict -Kind $kind -Pass $pass -Details ([ordered]@{
        problems = $problems; homePage = (& $cut $homePage); cssPage = (& $cut $css); shopPage = (& $cut $shop); fromExe = $fromExe
        exitCode = $exitCode; timedOut = $timedOut; leftRunning = $left.Count; seconds = [int]$sw.Elapsed.TotalSeconds })
}
if ($allPass) { exit 0 } else { exit 1 }
