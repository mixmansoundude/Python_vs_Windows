# ASCII only
# selfapps_uv_recipe.ps1 - Item 134: the short Windows PowerShell recipes in docs/lessons-uv-pyinstaller-recipe.md that
# build a PyInstaller --onefile EXE with uv, without the bootstrapper, are run as written and judged by what they leave behind.
# NOT a run_setup.bat test: nothing here touches the bootstrapper.
#
# The doc marks each recipe with a line `<!-- recipe: NAME -->` followed by a powershell fence. This script reads those blocks
# from the doc (so the doc cannot drift from what CI proves), writes each one to a ~recipe.ps1 in a work folder that holds a
# fictional PEP 723 program (solve_my_probs.py), and runs it under Windows PowerShell 5.1 (powershell.exe, the shell a person
# double-clicks into), with PSModulePath reset for the child (the 5.1 that a pwsh step starts through another process inherits
# PowerShell 7's module folders, which broke Expand-Archive in the uv installer on one runner image, see Item 127) and every
# HP_/PVW_/UV_ variable of the runner removed.
#
# What a row proves (each judge takes plain values, tests/test_uv_recipe.py runs it on synthetic runs, one red case per rule):
#   - the recipe built dist\solve_my_probs.exe and did NOT run the program: the program writes RAN.sentinel as its first
#     statement, so a sentinel after the recipe means the recipe ran it, and a sentinel after the EXE ran proves the sentinel works;
#   - the recipe itself ended with exit code 0 (the harness ends the recipe file with `exit $LASTEXITCODE`, so that is the exit code of
#     its last native command), did not time out, and the EXE it built ran with exit code 0;
#   - the user's files (the program, requirements.txt, runtime.txt) are byte for byte what they were, and nothing but the
#     environment folder, build, dist and the spec was left in the folder;
#   - the EXE runs, is frozen, and holds the packages the dependencies asked for, under the Python the recipe was supposed to pick:
#     the header's requires-python, or runtime.txt, with the version read and never hard-coded.
#
# Rows (all contract-uv lane, gating; literal ids at each call site, tools/check_ndjson_registry.py reads them as text):
#   self.uvrecipe.shape    each recipe in the doc is at most 5 command lines, starts by getting uv, names no PVW/bootstrapper,
#                          never edits the header or runs the program, hard-codes no Python version
#   self.uvrecipe.header   recipe `header` (PEP 723 header only) on a header with a requires-python range and three packages
#   self.uvrecipe.pin      the SAME recipe text on two headers that pin ==3.12 and ==3.13: one EXE per pin, each under its pin
#   self.uvrecipe.reqtxt   recipe `reqtxt` (a requirements.txt next to a program with no header)
#   self.uvrecipe.runtime  recipe `runtime` (requirements.txt and runtime.txt python-3.12.4, a header that asks for >=3.13 is
#                          ignored, as README REQ-004.3 has runtime.txt win)
#   self.uvrecipe.short    recipe `short` (uv run with an ephemeral environment: no .venv folder is left)
#   self.uvrecipe.badruntime  recipe `runtime` on a runtime.txt that names no Python version: it stops at its parse line with a
#                          message `runtime.txt names no Python version`, before an environment or an EXE is made (CodeRabbit, PR 553)
param()
$ErrorActionPreference = 'Continue'
$here = $PSScriptRoot
$repo = Split-Path -Path $here -Parent
$nd   = Join-Path $here '~test-results.ndjson'
$ciNd = Join-Path $repo 'ci_test_results.ndjson'
$docPath = Join-Path (Join-Path $repo 'docs') 'lessons-uv-pyinstaller-recipe.md'
$onWindows = ([System.Environment]::OSVersion.Platform -eq [System.PlatformID]::Win32NT)
$exeSeconds = 900

function Get-RecipeCode {
    # The lines of the powershell fence that follows `<!-- recipe: NAME -->`, or an empty array.
    param([string]$DocText, [string]$RecipeName)
    $pattern = '(?s)<!-- recipe: ' + [regex]::Escape($RecipeName) + ' -->\s*```powershell\r?\n(.*?)\r?\n```'
    $m = [regex]::Match($DocText, $pattern)
    if (-not $m.Success) { return @() }
    return @($m.Groups[1].Value -split '\r?\n')
}

function Get-ShapeProblems {
    # What the doc promises about a recipe, read from its text alone. Returns a list of sentences, empty when it holds.
    param([string]$RecipeName, [string[]]$Code)
    $found = New-Object System.Collections.ArrayList
    if (@($Code).Count -eq 0) {
        [void]$found.Add("recipe $RecipeName is not in the doc: no line '<!-- recipe: $RecipeName -->' followed by a powershell fence")
        return $found
    }
    $cmdLines = @($Code | Where-Object { $_.Trim() -ne '' -and -not $_.Trim().StartsWith('#') })
    $noComment = @($cmdLines | ForEach-Object { $_ -replace '\s+#\s.*$', '' })
    $all = $noComment -join "`n"
    if ($cmdLines.Count -gt 5) { [void]$found.Add("recipe $RecipeName has $($cmdLines.Count) command lines, the limit is 5") }
    if ($cmdLines.Count -eq 0) { [void]$found.Add("recipe $RecipeName has no command line") }
    elseif ($noComment[0] -notmatch 'astral\.sh/uv/install\.ps1') { [void]$found.Add("recipe $RecipeName does not start by getting uv with the install.ps1 line") }
    if ($all -match '(?i)run_setup|PVW|\.bat\b') { [void]$found.Add("recipe $RecipeName uses the bootstrapper (run_setup, PVW or a .bat file)") }
    if ($all -match '(?i)\buv\s+add\b|autopep723') { [void]$found.Add("recipe $RecipeName edits the header or runs the program (uv add or autopep723)") }
    if ($all -match '(?i)(--python|\s-p)\s+[''"]?\d|\b3\.\d{1,2}\b') { [void]$found.Add("recipe $RecipeName hard-codes a Python version") }
    if ($all -notmatch '(?i)pyinstaller' -or $all -notmatch '--onefile') { [void]$found.Add("recipe $RecipeName does not call pyinstaller with --onefile") }
    if ($RecipeName -eq 'reqtxt' -and $all -notmatch 'requirements\.txt') { [void]$found.Add("recipe reqtxt does not read requirements.txt") }
    if ($RecipeName -eq 'runtime' -and ($all -notmatch 'requirements\.txt' -or $all -notmatch 'runtime\.txt')) { [void]$found.Add("recipe runtime does not read both requirements.txt and runtime.txt") }
    if ($RecipeName -eq 'header' -and $all -match 'requirements\.txt') { [void]$found.Add("recipe header generates or reads a requirements.txt, it must work from the header alone") }
    return $found
}

function Get-BuildProblems {
    # What a run of a recipe has to leave behind, and how it ended. Plain values only: the harness gathers them, the unit test feeds synthetic ones.
    param(
        [string]$RecipeName,
        [bool]$ExeExists,
        [bool]$SentinelAfterBuild,
        [bool]$SentinelAfterExe,
        [bool]$UserFilesUnchanged,
        [string[]]$ExtraFiles,
        [string]$ExeLine,
        [string[]]$WantMinors,
        [string[]]$WantPackages,
        [int]$RecipeRc = 0,
        [bool]$TimedOut = $false,
        [int]$ExeRc = 0
    )
    $found = New-Object System.Collections.ArrayList
    # the files a recipe left are not enough: a recipe that built the EXE and then failed or hung is not a recipe that works
    if ($TimedOut) { [void]$found.Add("recipe ${RecipeName}: the recipe did not finish in time and was stopped") }
    elseif ($RecipeRc -ne 0) { [void]$found.Add("recipe ${RecipeName}: the recipe ended with exit code $RecipeRc") }
    if (-not $ExeExists) { [void]$found.Add("recipe ${RecipeName}: dist\solve_my_probs.exe was not built") }
    if ($SentinelAfterBuild) { [void]$found.Add("recipe ${RecipeName}: the recipe ran the program (RAN.sentinel exists before the EXE was started)") }
    if ($ExeExists -and -not $SentinelAfterExe) { [void]$found.Add("recipe ${RecipeName}: the EXE did not write RAN.sentinel when it ran, so the sentinel proves nothing") }
    if (-not $UserFilesUnchanged) { [void]$found.Add("recipe ${RecipeName}: a file of the user's changed (the program, requirements.txt or runtime.txt)") }
    if (@($ExtraFiles).Count -gt 0) { [void]$found.Add("recipe ${RecipeName}: left files nobody asked for: " + (@($ExtraFiles) -join ', ')) }
    if ($ExeExists -and $ExeRc -ne 0) { [void]$found.Add("recipe ${RecipeName}: the EXE exited with code $ExeRc when it ran") }
    if ($ExeExists) {
        $info = $null
        try { $info = $ExeLine | ConvertFrom-Json } catch { $info = $null }
        if ($null -eq $info -or $null -eq $info.PSObject.Properties['minor']) {
            [void]$found.Add("recipe ${RecipeName}: the EXE printed no JSON line (got: $ExeLine)")
        } else {
            if ($info.frozen -ne $true) { [void]$found.Add("recipe ${RecipeName}: the program did not run as a frozen EXE") }
            if (@($WantMinors).Count -gt 0 -and (@($WantMinors) -notcontains [string]$info.minor)) {
                [void]$found.Add("recipe ${RecipeName}: the EXE runs under Python $($info.minor), wanted one of " + (@($WantMinors) -join ', '))
            }
            $have = @($info.pkgs)
            foreach ($want in @($WantPackages)) {
                $name = $want.Split('=')[0]
                $prefix = $want.Substring($name.Length + 1)
                $hit = @($have | Where-Object { ([string]$_).StartsWith($name + '=' + $prefix) })
                if ($hit.Count -eq 0) { [void]$found.Add("recipe ${RecipeName}: the EXE holds no $name $prefix (it holds: " + ($have -join ', ') + ')') }
            }
        }
    }
    return $found
}

function Get-BadRuntimeProblems {
    # A runtime.txt that names no Python version has to stop the runtime recipe at its parse line, with a message that names the file,
    # before an environment, a build or the program exists. Plain values only.
    param([int]$RecipeRc, [bool]$TimedOut, [bool]$VenvExists, [bool]$BuildExists, [bool]$SentinelExists, [bool]$FilesIntact, [string]$LogText)
    $found = New-Object System.Collections.ArrayList
    if ($TimedOut) { [void]$found.Add('the recipe did not finish in time and was stopped') }
    elseif ($RecipeRc -eq 0) { [void]$found.Add('the recipe ended with exit code 0 although runtime.txt names no Python version') }
    if ($VenvExists) { [void]$found.Add('an environment folder (.venv) was made although runtime.txt names no Python version') }
    if ($BuildExists) { [void]$found.Add('an EXE build (dist) was made although runtime.txt names no Python version') }
    if ($SentinelExists) { [void]$found.Add('the program ran (RAN.sentinel exists)') }
    if (-not $FilesIntact) { [void]$found.Add("a file of the user's changed (the program, requirements.txt or runtime.txt)") }
    # the recipe's own message is the contract (an old recipe's PowerShell error echoes its source line, which names runtime.txt too, so the file name alone proves nothing)
    if ($LogText -notmatch 'runtime\.txt names no Python version') { [void]$found.Add('the output of the recipe never says `runtime.txt names no Python version`, so nobody is told what is wrong') }
    return $found
}

function Get-PinProblems {
    # The same recipe text on two pins must give two different Pythons, each the pin's own.
    param([string]$MinorFirst, [string]$MinorSecond, [string]$WantFirst, [string]$WantSecond, [bool]$SameRecipeText)
    $found = New-Object System.Collections.ArrayList
    if (-not $SameRecipeText) { [void]$found.Add('the two pin runs did not use the same recipe text') }
    if ($MinorFirst -ne $WantFirst) { [void]$found.Add("the first pin wanted Python $WantFirst and the EXE runs under '$MinorFirst'") }
    if ($MinorSecond -ne $WantSecond) { [void]$found.Add("the second pin wanted Python $WantSecond and the EXE runs under '$MinorSecond'") }
    if ($MinorFirst -eq $MinorSecond) { [void]$found.Add("both pins gave the same Python ($MinorFirst), so the version is not read from the header") }
    return $found
}

function Write-NdjsonRow {
    param([hashtable]$Row)
    if (-not (Test-Path -LiteralPath $nd))   { New-Item -ItemType File -Path $nd   -Force | Out-Null }
    if (-not (Test-Path -LiteralPath $ciNd)) { New-Item -ItemType File -Path $ciNd -Force | Out-Null }
    $lane = [Environment]::GetEnvironmentVariable('HP_CI_LANE')
    if ($lane -and -not $Row.ContainsKey('lane')) { $Row['lane'] = $lane }
    $json = $Row | ConvertTo-Json -Compress -Depth 8
    Add-Content -LiteralPath $nd   -Value $json -Encoding Ascii
    Add-Content -LiteralPath $ciNd -Value $json -Encoding Ascii
}

function Write-RecipeRow {
    param(
        [Parameter(Mandatory)][string]$Id,
        [Parameter(Mandatory)]$Pass,
        [Parameter(Mandatory)][string]$Desc,
        [Parameter(Mandatory)][hashtable]$Details
    )
    Write-NdjsonRow ([ordered]@{ id = $Id; pass = [bool]$Pass; desc = $Desc; details = $Details })
}

function Get-TextHash {
    param([string]$Path)
    if (-not (Test-Path -LiteralPath $Path)) { return 'absent' }
    $sha = [System.Security.Cryptography.SHA256]::Create()
    try { return [System.BitConverter]::ToString($sha.ComputeHash([System.IO.File]::ReadAllBytes($Path))) } finally { $sha.Dispose() }
}

function Reset-Folder {
    # Makes the folder empty (made again when Create is set), or says why it could not: a leftover dist\solve_my_probs.exe that could not be
    # removed would be taken for a build of the recipe under test, so a folder that cannot be cleared ends the run red (CodeRabbit, PR 553).
    param([string]$Path, [switch]$Create)
    if (Test-Path -LiteralPath $Path) {
        try { Remove-Item -LiteralPath $Path -Recurse -Force -ErrorAction Stop }
        catch { return "the folder ${Path} could not be removed: $([string]$_.Exception.Message)" }
        if (Test-Path -LiteralPath $Path) { return "the folder ${Path} is still there after it was removed" }
    }
    if ($Create) {
        try { [void][System.IO.Directory]::CreateDirectory($Path) }
        catch { return "the folder ${Path} could not be made: $([string]$_.Exception.Message)" }
        if (-not (Test-Path -LiteralPath $Path -PathType Container)) { return "the folder ${Path} does not exist after it was made" }
    }
    return ''
}

function Invoke-Captured {
    # Starts a program with no window and closed standard input, with the HP_/PVW_/UV_ variables of the runner removed, and
    # waits up to TimeoutSeconds; a program that does not finish is stopped with its whole tree.
    param([string]$File, [string]$ArgLine, [string]$Dir, [int]$TimeoutSeconds, [hashtable]$EnvSet)
    $psi = New-Object System.Diagnostics.ProcessStartInfo
    $psi.FileName = $File
    $psi.Arguments = $ArgLine
    $psi.WorkingDirectory = $Dir
    $psi.UseShellExecute = $false
    $psi.CreateNoWindow = $true
    $psi.RedirectStandardInput = $true
    $psi.RedirectStandardOutput = $true
    $psi.RedirectStandardError = $true
    foreach ($key in @($psi.EnvironmentVariables.Keys)) {
        if ($key -match '^(HP_|PVW_|UV_)' -or $key -eq 'NOINPUT' -or $key -eq 'VIRTUAL_ENV') { $psi.EnvironmentVariables.Remove($key) }
    }
    if ($EnvSet) { foreach ($k in $EnvSet.Keys) { $psi.EnvironmentVariables[$k] = [string]$EnvSet[$k] } }
    $p = New-Object System.Diagnostics.Process
    $p.StartInfo = $psi
    $timedOut = $false
    $out = ''
    $err = ''
    $rc = -1
    try {
        [void]$p.Start()
        $p.StandardInput.Close()
        $outTask = $p.StandardOutput.ReadToEndAsync()
        $errTask = $p.StandardError.ReadToEndAsync()
        if (-not $p.WaitForExit($TimeoutSeconds * 1000)) {
            $timedOut = $true
            & taskkill.exe /F /T /PID $p.Id 2>&1 | Out-Null
            [void]$p.WaitForExit(15000)
        }
        [void]$outTask.Wait(15000)
        [void]$errTask.Wait(15000)
        if ($outTask.IsCompleted) { $out = $outTask.Result }
        if ($errTask.IsCompleted) { $err = $errTask.Result }
        if ($p.HasExited) { $rc = $p.ExitCode }
    } catch {
        $err = "could not start ${File}: $($_.Exception.Message)"
    }
    return @{ Rc = $rc; TimedOut = $timedOut; Out = $out; Err = $err }
}

function New-RecipeFixture {
    # A fictional PEP 723 program in the shape the bootstrapper's write-back produces (CRLF, indented dependency lines), with
    # older or newer versions than any real run: it writes RAN.sentinel first, then prints one JSON line.
    param([string]$Dir, [string]$Requires, [string[]]$Deps, [string[]]$Modules, [string[]]$ReqLines, [string]$RuntimeText)
    New-Item -ItemType Directory -Force -Path $Dir | Out-Null
    $lines = New-Object System.Collections.ArrayList
    if ($Requires -or @($Deps).Count -gt 0) {
        [void]$lines.Add('# /// script')
        if ($Requires) { [void]$lines.Add('# requires-python = "' + $Requires + '"') }
        [void]$lines.Add('# dependencies = [')
        foreach ($d in @($Deps)) { [void]$lines.Add('#     "' + $d + '",') }
        [void]$lines.Add('# ]')
        [void]$lines.Add('# ///')
    }
    [void]$lines.Add('import json, pathlib, sys')
    [void]$lines.Add('pathlib.Path("RAN.sentinel").write_text("ran")')
    [void]$lines.Add('import ' + (@($Modules) -join ', '))
    $pkgs = @($Modules | ForEach-Object { if ($_ -eq 'serial') { '"pyserial=" + serial.__version__' } else { '"' + $_ + '=" + ' + $_ + '.__version__' } })
    [void]$lines.Add('print(json.dumps({"minor": "%d.%d" % sys.version_info[:2], "py": sys.version.split()[0], "frozen": bool(getattr(sys, "frozen", False)), "pkgs": [' + ($pkgs -join ', ') + ']}))')
    [System.IO.File]::WriteAllText((Join-Path $Dir 'solve_my_probs.py'), (($lines -join "`r`n") + "`r`n"), [System.Text.Encoding]::ASCII)
    if ($ReqLines -and @($ReqLines).Count -gt 0) { [System.IO.File]::WriteAllText((Join-Path $Dir 'requirements.txt'), ((@($ReqLines) -join "`r`n") + "`r`n"), [System.Text.Encoding]::ASCII) }
    if ($RuntimeText) { [System.IO.File]::WriteAllText((Join-Path $Dir 'runtime.txt'), ($RuntimeText + "`r`n"), [System.Text.Encoding]::ASCII) }
}

function Invoke-RecipeRun {
    # Runs the recipe code in Dir under Windows PowerShell 5.1 and gathers the plain values Get-BuildProblems judges.
    param([string]$Dir, [string[]]$Code, [string[]]$UserFiles, [bool]$VenvAllowed)
    $before = @{}
    foreach ($f in $UserFiles) { $before[$f] = Get-TextHash (Join-Path $Dir $f) }
    $recipeFile = Join-Path $Dir '~recipe.ps1'
    # powershell.exe -File ends with 0 unless the script exits or throws, so the harness ends the file with the exit code of the recipe's
    # last native command (the doc's recipes do not carry this line): a failed pyinstaller or uv is then the recipe's exit code
    $recipeText = ((@($Code) -join "`r`n") + "`r`n" + 'exit $LASTEXITCODE' + "`r`n")
    [System.IO.File]::WriteAllText($recipeFile, $recipeText, [System.Text.Encoding]::ASCII)
    $ps51 = Join-Path $env:SystemRoot 'System32\WindowsPowerShell\v1.0\powershell.exe'
    $modulePath = (Join-Path $env:USERPROFILE 'Documents\WindowsPowerShell\Modules') + ';' + (Join-Path $env:ProgramFiles 'WindowsPowerShell\Modules') + ';' + (Join-Path $env:SystemRoot 'System32\WindowsPowerShell\v1.0\Modules')
    $run = Invoke-Captured -File $ps51 -ArgLine ('-NoProfile -NonInteractive -ExecutionPolicy Bypass -File "' + $recipeFile + '"') -Dir $Dir -TimeoutSeconds $exeSeconds -EnvSet @{ PSModulePath = $modulePath }
    [System.IO.File]::WriteAllText((Join-Path $Dir '~recipe.log'), ($run.Out + "`r`n---- stderr ----`r`n" + $run.Err), [System.Text.Encoding]::ASCII)
    $unchanged = $true
    foreach ($f in $UserFiles) { if ((Get-TextHash (Join-Path $Dir $f)) -ne $before[$f]) { $unchanged = $false } }
    $allowed = @($UserFiles) + @('build', 'dist', 'solve_my_probs.spec', '~recipe.ps1', '~recipe.log')
    if ($VenvAllowed) { $allowed += '.venv' }
    $extra = @(Get-ChildItem -LiteralPath $Dir -Force | ForEach-Object { $_.Name } | Where-Object { $allowed -notcontains $_ })
    $sentinelAfterBuild = Test-Path -LiteralPath (Join-Path $Dir 'RAN.sentinel')
    $exe = Join-Path $Dir 'dist\solve_my_probs.exe'
    $exeExists = Test-Path -LiteralPath $exe
    $exeLine = ''
    $exeRc = -1
    if ($exeExists) {
        $ran = Invoke-Captured -File $exe -ArgLine '' -Dir $Dir -TimeoutSeconds 180 -EnvSet @{}
        $exeRc = $ran.Rc
        $outLines = @($ran.Out -split '\r?\n' | Where-Object { $_.Trim() -ne '' })
        if ($outLines.Count -gt 0) { $exeLine = $outLines[$outLines.Count - 1] } elseif ($ran.Err) { $exeLine = 'stderr: ' + $ran.Err.Substring(0, [Math]::Min(300, $ran.Err.Length)) }
    }
    $sentinelAfterExe = Test-Path -LiteralPath (Join-Path $Dir 'RAN.sentinel')
    $logText = ($run.Out + "`n" + $run.Err)
    $tail = $logText.Substring([Math]::Max(0, $logText.Length - 1500)) -replace '[^\x20-\x7E\r\n]', '?'
    return @{
        Rc = $run.Rc; TimedOut = $run.TimedOut; ExeExists = $exeExists; SentinelAfterBuild = $sentinelAfterBuild; SentinelAfterExe = $sentinelAfterExe
        UserFilesUnchanged = $unchanged; ExtraFiles = $extra; ExeLine = $exeLine; ExeRc = $exeRc; LogTail = $tail; LogText = $logText
    }
}

function Get-RunDetails {
    param([hashtable]$Run, [string[]]$Problems)
    return [ordered]@{
        recipeExit = $Run.Rc; timedOut = $Run.TimedOut; exeExists = $Run.ExeExists; exeExit = $Run.ExeRc; sentinelAfterBuild = $Run.SentinelAfterBuild
        sentinelAfterExe = $Run.SentinelAfterExe; userFilesUnchanged = $Run.UserFilesUnchanged; extraFiles = @($Run.ExtraFiles)
        exeLine = $Run.ExeLine; problems = @($Problems); logTail = $Run.LogTail
    }
}

# ---- the doc and the shape row (static, runs on any host) ----
$docText = ''
if (Test-Path -LiteralPath $docPath) { $docText = [System.IO.File]::ReadAllText($docPath) }
$names = @('header', 'reqtxt', 'runtime', 'short')
$code = @{}
foreach ($n in $names) { $code[$n] = [string[]]@(Get-RecipeCode -DocText $docText -RecipeName $n) }

$anyRed = $false

$shapeProblems = New-Object System.Collections.ArrayList
if (-not $docText) { [void]$shapeProblems.Add('docs/lessons-uv-pyinstaller-recipe.md is missing') }
$lineCounts = [ordered]@{}
foreach ($n in $names) {
    foreach ($p in @(Get-ShapeProblems -RecipeName $n -Code $code[$n])) { [void]$shapeProblems.Add($p) }
    $lineCounts[$n] = @($code[$n] | Where-Object { $_.Trim() -ne '' -and -not $_.Trim().StartsWith('#') }).Count
}
$shapePass = ($shapeProblems.Count -eq 0)
if (-not $shapePass) { $anyRed = $true }
Write-RecipeRow -Id 'self.uvrecipe.shape' -Pass $shapePass -Desc 'Each recipe in the uv + PyInstaller lessons doc is at most 5 command lines, starts by getting uv, and neither uses the bootstrapper, edits the header, runs the program nor hard-codes a Python version' -Details ([ordered]@{ problems = @($shapeProblems); commandLines = $lineCounts })

# ---- the build rows (Windows only: the recipes are Windows PowerShell) ----
if (-not $onWindows) {
    $platform = [System.Environment]::OSVersion.Platform.ToString()
    Write-RecipeRow -Id 'self.uvrecipe.header' -Pass $true -Desc 'uv recipe from the PEP 723 header (skipped on non-Windows)' -Details ([ordered]@{ skip = $true; platform = $platform; reason = 'non-windows-host' })
    Write-RecipeRow -Id 'self.uvrecipe.pin' -Pass $true -Desc 'uv recipe honors a pinned requires-python (skipped on non-Windows)' -Details ([ordered]@{ skip = $true; platform = $platform; reason = 'non-windows-host' })
    Write-RecipeRow -Id 'self.uvrecipe.reqtxt' -Pass $true -Desc 'uv recipe from an existing requirements.txt (skipped on non-Windows)' -Details ([ordered]@{ skip = $true; platform = $platform; reason = 'non-windows-host' })
    Write-RecipeRow -Id 'self.uvrecipe.runtime' -Pass $true -Desc 'uv recipe from requirements.txt and runtime.txt (skipped on non-Windows)' -Details ([ordered]@{ skip = $true; platform = $platform; reason = 'non-windows-host' })
    Write-RecipeRow -Id 'self.uvrecipe.badruntime' -Pass $true -Desc 'runtime.txt recipe stops on a runtime.txt with no version (skipped on non-Windows)' -Details ([ordered]@{ skip = $true; platform = $platform; reason = 'non-windows-host' })
    Write-RecipeRow -Id 'self.uvrecipe.short' -Pass $true -Desc 'uv run recipe with an ephemeral environment (skipped on non-Windows)' -Details ([ordered]@{ skip = $true; platform = $platform; reason = 'non-windows-host' })
    if ($anyRed) { exit 1 }
    exit 0
}

$root = Join-Path $here '~selftest_uvrecipe'
$resetProblem = Reset-Folder -Path $root -Create
if ($resetProblem) {
    $resetDetails = [ordered]@{ problems = @($resetProblem) }
    Write-RecipeRow -Id 'self.uvrecipe.header' -Pass $false -Desc 'The header-only recipe builds an EXE (not run: the work folder could not be cleared)' -Details $resetDetails
    Write-RecipeRow -Id 'self.uvrecipe.pin' -Pass $false -Desc 'The same recipe text builds under the pinned Python (not run: the work folder could not be cleared)' -Details $resetDetails
    Write-RecipeRow -Id 'self.uvrecipe.reqtxt' -Pass $false -Desc 'The requirements.txt recipe builds an EXE (not run: the work folder could not be cleared)' -Details $resetDetails
    Write-RecipeRow -Id 'self.uvrecipe.runtime' -Pass $false -Desc 'The runtime.txt recipe builds under runtime.txt (not run: the work folder could not be cleared)' -Details $resetDetails
    Write-RecipeRow -Id 'self.uvrecipe.badruntime' -Pass $false -Desc 'A runtime.txt with no version stops the recipe (not run: the work folder could not be cleared)' -Details $resetDetails
    Write-RecipeRow -Id 'self.uvrecipe.short' -Pass $false -Desc 'The uv run recipe builds an EXE (not run: the work folder could not be cleared)' -Details $resetDetails
    exit 1
}
$trio = @('openpyxl~=3.1.2', 'pandas~=2.2.3', 'pyserial~=3.4')
$pair = @('openpyxl~=3.1.2', 'pyserial~=3.4')
$trioModules = @('openpyxl', 'pandas', 'serial')
$pairModules = @('openpyxl', 'serial')
$trioWant = @('openpyxl=3.1.', 'pandas=2.2.', 'pyserial=3.')
$pairWant = @('openpyxl=3.1.', 'pyserial=3.')

# header: a range, the newest Python it allows is picked (3.12 or 3.13 here), three packages
$dir = Join-Path $root 'header'
New-RecipeFixture -Dir $dir -Requires '>=3.12,<3.14' -Deps $trio -Modules $trioModules
$run = Invoke-RecipeRun -Dir $dir -Code $code['header'] -UserFiles @('solve_my_probs.py') -VenvAllowed $true
$problems = @(Get-BuildProblems -RecipeName 'header' -ExeExists $run.ExeExists -SentinelAfterBuild $run.SentinelAfterBuild -SentinelAfterExe $run.SentinelAfterExe -UserFilesUnchanged $run.UserFilesUnchanged -ExtraFiles $run.ExtraFiles -ExeLine $run.ExeLine -WantMinors @('3.12', '3.13') -WantPackages $trioWant -RecipeRc $run.Rc -TimedOut $run.TimedOut -ExeRc $run.ExeRc)
if ($code['header'].Count -eq 0) { $problems = @("recipe header is not in the doc") + $problems }
if ($problems.Count -gt 0) { $anyRed = $true }
Write-RecipeRow -Id 'self.uvrecipe.header' -Pass ($problems.Count -eq 0) -Desc 'The header-only recipe builds an EXE from a PEP 723 script with a requires-python range without running or editing it' -Details (Get-RunDetails -Run $run -Problems $problems)

# pin: the same recipe text twice, a pin of 3.12 and a pin of 3.13 written the way the bootstrapper's own header reads (==3.NN)
$pinMinor = @{}
$pinRuns = @{}
$pinProblems = @()
foreach ($pin in @('3.12', '3.13')) {
    $dir = Join-Path $root ('pin' + $pin.Replace('.', ''))
    New-RecipeFixture -Dir $dir -Requires ('==' + $pin) -Deps $pair -Modules $pairModules
    $r = Invoke-RecipeRun -Dir $dir -Code $code['header'] -UserFiles @('solve_my_probs.py') -VenvAllowed $true
    $pinRuns[$pin] = $r
    $pinProblems += @(Get-BuildProblems -RecipeName ('pin' + $pin) -ExeExists $r.ExeExists -SentinelAfterBuild $r.SentinelAfterBuild -SentinelAfterExe $r.SentinelAfterExe -UserFilesUnchanged $r.UserFilesUnchanged -ExtraFiles $r.ExtraFiles -ExeLine $r.ExeLine -WantMinors @($pin) -WantPackages $pairWant -RecipeRc $r.Rc -TimedOut $r.TimedOut -ExeRc $r.ExeRc)
    $minor = ''
    try { $minor = [string](($r.ExeLine | ConvertFrom-Json).minor) } catch { $minor = '' }
    $pinMinor[$pin] = $minor
}
$pinProblems += @(Get-PinProblems -MinorFirst $pinMinor['3.12'] -MinorSecond $pinMinor['3.13'] -WantFirst '3.12' -WantSecond '3.13' -SameRecipeText $true)
if ($code['header'].Count -eq 0) { $pinProblems = @("recipe header is not in the doc") + $pinProblems }
if ($pinProblems.Count -gt 0) { $anyRed = $true }
Write-RecipeRow -Id 'self.uvrecipe.pin' -Pass ($pinProblems.Count -eq 0) -Desc 'The same recipe text builds an EXE under 3.12 for a ==3.12 header and under 3.13 for a ==3.13 header, so the version is read and never hard-coded' -Details ([ordered]@{ minorFor312 = $pinMinor['3.12']; minorFor313 = $pinMinor['3.13']; problems = @($pinProblems); logTail312 = $pinRuns['3.12'].LogTail; logTail313 = $pinRuns['3.13'].LogTail })

# reqtxt: no header at all, the dependencies come from requirements.txt
$dir = Join-Path $root 'reqtxt'
New-RecipeFixture -Dir $dir -Requires '' -Deps @() -Modules $pairModules -ReqLines $pair
$run = Invoke-RecipeRun -Dir $dir -Code $code['reqtxt'] -UserFiles @('solve_my_probs.py', 'requirements.txt') -VenvAllowed $true
$problems = @(Get-BuildProblems -RecipeName 'reqtxt' -ExeExists $run.ExeExists -SentinelAfterBuild $run.SentinelAfterBuild -SentinelAfterExe $run.SentinelAfterExe -UserFilesUnchanged $run.UserFilesUnchanged -ExtraFiles $run.ExtraFiles -ExeLine $run.ExeLine -WantMinors @() -WantPackages $pairWant -RecipeRc $run.Rc -TimedOut $run.TimedOut -ExeRc $run.ExeRc)
if ($code['reqtxt'].Count -eq 0) { $problems = @("recipe reqtxt is not in the doc") + $problems }
if ($problems.Count -gt 0) { $anyRed = $true }
Write-RecipeRow -Id 'self.uvrecipe.reqtxt' -Pass ($problems.Count -eq 0) -Desc 'The requirements.txt recipe builds an EXE from the dependencies of an existing requirements.txt and leaves it alone' -Details (Get-RunDetails -Run $run -Problems $problems)

# runtime: requirements.txt, runtime.txt python-3.12.4 (the minor 3.12 is requested) and a header asking for >=3.13 that must lose
$dir = Join-Path $root 'runtime'
New-RecipeFixture -Dir $dir -Requires '>=3.13' -Deps @('openpyxl') -Modules $pairModules -ReqLines $pair -RuntimeText 'python-3.12.4'
$run = Invoke-RecipeRun -Dir $dir -Code $code['runtime'] -UserFiles @('solve_my_probs.py', 'requirements.txt', 'runtime.txt') -VenvAllowed $true
$problems = @(Get-BuildProblems -RecipeName 'runtime' -ExeExists $run.ExeExists -SentinelAfterBuild $run.SentinelAfterBuild -SentinelAfterExe $run.SentinelAfterExe -UserFilesUnchanged $run.UserFilesUnchanged -ExtraFiles $run.ExtraFiles -ExeLine $run.ExeLine -WantMinors @('3.12') -WantPackages $pairWant -RecipeRc $run.Rc -TimedOut $run.TimedOut -ExeRc $run.ExeRc)
if ($code['runtime'].Count -eq 0) { $problems = @("recipe runtime is not in the doc") + $problems }
if ($problems.Count -gt 0) { $anyRed = $true }
Write-RecipeRow -Id 'self.uvrecipe.runtime' -Pass ($problems.Count -eq 0) -Desc 'The runtime.txt recipe builds the EXE under the minor version runtime.txt names, ahead of a header that asks for a newer one' -Details (Get-RunDetails -Run $run -Problems $problems)

# badruntime: the runtime recipe on a runtime.txt with no version in it; it has to stop at the parse line and say so
$dir = Join-Path $root 'badruntime'
New-RecipeFixture -Dir $dir -Requires '' -Deps @() -Modules $pairModules -ReqLines $pair -RuntimeText 'latest'
$run = Invoke-RecipeRun -Dir $dir -Code $code['runtime'] -UserFiles @('solve_my_probs.py', 'requirements.txt', 'runtime.txt') -VenvAllowed $false
$buildExists = ($run.ExeExists -or (Test-Path -LiteralPath (Join-Path $dir 'build')) -or (Test-Path -LiteralPath (Join-Path $dir 'dist')))
$problems = @(Get-BadRuntimeProblems -RecipeRc $run.Rc -TimedOut $run.TimedOut -VenvExists (@($run.ExtraFiles) -contains '.venv') -BuildExists $buildExists -SentinelExists ($run.SentinelAfterBuild) -FilesIntact $run.UserFilesUnchanged -LogText $run.LogText)
if ($code['runtime'].Count -eq 0) { $problems = @("recipe runtime is not in the doc") + $problems }
if ($problems.Count -gt 0) { $anyRed = $true }
Write-RecipeRow -Id 'self.uvrecipe.badruntime' -Pass ($problems.Count -eq 0) -Desc 'A runtime.txt that names no Python version stops the runtime recipe at its parse line with a message that names runtime.txt, before any environment or EXE is made' -Details ([ordered]@{ recipeExit = $run.Rc; timedOut = $run.TimedOut; extraFiles = @($run.ExtraFiles); exeExists = $run.ExeExists; buildExists = $buildExists; sentinelAfterBuild = $run.SentinelAfterBuild; userFilesUnchanged = $run.UserFilesUnchanged; problems = @($problems); logTail = $run.LogTail })

# short: uv run with an ephemeral environment, no .venv folder may be left
$dir = Join-Path $root 'short'
New-RecipeFixture -Dir $dir -Requires '>=3.12,<3.14' -Deps $trio -Modules $trioModules
$run = Invoke-RecipeRun -Dir $dir -Code $code['short'] -UserFiles @('solve_my_probs.py') -VenvAllowed $false
$problems = @(Get-BuildProblems -RecipeName 'short' -ExeExists $run.ExeExists -SentinelAfterBuild $run.SentinelAfterBuild -SentinelAfterExe $run.SentinelAfterExe -UserFilesUnchanged $run.UserFilesUnchanged -ExtraFiles $run.ExtraFiles -ExeLine $run.ExeLine -WantMinors @('3.12', '3.13') -WantPackages $trioWant -RecipeRc $run.Rc -TimedOut $run.TimedOut -ExeRc $run.ExeRc)
if ($code['short'].Count -eq 0) { $problems = @("recipe short is not in the doc") + $problems }
if ($problems.Count -gt 0) { $anyRed = $true }
Write-RecipeRow -Id 'self.uvrecipe.short' -Pass ($problems.Count -eq 0) -Desc 'The uv run recipe builds the EXE in an ephemeral environment and leaves no .venv folder' -Details (Get-RunDetails -Run $run -Problems $problems)

if ($anyRed) { exit 1 }
exit 0
