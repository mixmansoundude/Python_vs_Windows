# ASCII only
# selfapps_unused_pkg.ps1 - README REQ-007.12: an installed library that the program does not use is not put into the EXE.
#
# The unit test of the gate (tests/test_collect_submodules.py, GatingMatrix) shows that tools/collect_submodules.py names a curated
# package only when the source imports it AND it is installed. What no row showed is the build: that the EXE of a program that never
# imports an installed curated package does not carry it. The twin row self.collect.submodules (tests/selfapps_collect.ps1) shows
# the other half, that the pre-build step fires and the EXE builds when the program does use the package.
#
#   self.collect.unused   REQ-007.12  one default bootstrap of a program that uses the standard library only, in a folder whose
#                                     requirements.txt names plotly (a curated package, installed by the run): the listing of the
#                                     contents of dist\<env>.exe (PyInstaller's own archive viewer, recursive) names no plotly
#                                     module, the setup log shows no pre-build --collect-submodules flag for it, and the EXE
#                                     itself, started by the row, runs and reports that it cannot load plotly
#
# The control is the premise, not an extra. The same program is built once more by hand with --collect-submodules=plotly in the same
# interpreter: that listing must name plotly more than a hundred times and that EXE must be able to load it. A row that only saw
# "plotly is not there" could pass for a listing that cannot see it or a package that cannot be collected at all. When a later
# plotly or PyInstaller stops giving a control that holds the package, the row goes red and says so; the repair is another curated
# package or fixture, never a relaxed row.
#
# The judging lives in functions that take plain values and return a list of problems: tests/test_unused_pkg_row.py runs each of
# them through real pwsh on synthetic runs that must be red for every comparison.
#
# derived requirement: ids and req tags stay literal at each Write-NdjsonRow call site (tools/check_ndjson_registry.py and the
# requirement-trace tests scan text, not PowerShell). The program never writes the package name in one piece (a static scan would
# then see an import), and no name the listing shows contains the package name: the EXE's own name is in the header lines of the
# listing, so neither _selftest_unused nor unusedctl may (the listing is searched for the package name in any letter case).
#
# Lane: contract-uv only, gating from its first run (AGENTS.md "New tests gate immediately"). One bootstrap with the build, two
# listings (the control build is the larger one, about a thousand modules) and two starts of an EXE, a few minutes in all.
# Emits: self.collect.unused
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
    Write-NdjsonRow ([ordered]@{ id = 'self.collect.unused'; req = 'REQ-007.12'; pass = $true; desc = 'An installed library the program does not use is not in the EXE (skipped on non-Windows)'; details = [ordered]@{ skip = $true; reason = 'non-windows-host' } })
    exit 0
}
$batchPath = Join-Path $repo 'run_setup.bat'
if (-not (Test-Path $batchPath)) {
    Write-NdjsonRow ([ordered]@{ id = 'self.collect.unused'; req = 'REQ-007.12'; pass = $false; desc = 'An installed library the program does not use is not in the EXE: run_setup.bat not found'; details = [ordered]@{ error = 'run_setup.bat not found at ' + $batchPath } })
    exit 1
}

# --- pure helpers (no file system, no process): the unit test runs them through real pwsh ---

# The interpreter the bootstrapper prepared: the last "Interpreter: <path>" line of its console (the line is printed again when a
# provider cascade re-enters the step, and the last one is the one the build used), or $Fallback. Never empty when $Fallback is not.
# The path must start with a non-blank character: an empty "Interpreter: " line, whose line end is CR LF, would otherwise read the CR
# as the path (a regex dollar sign stops before LF only) and the Fallback would never be used.
function Get-InterpreterPath {
    param([string]$Console, [string]$Fallback)
    $found = ''
    foreach ($m in [regex]::Matches([string]$Console, '(?m)^Interpreter: (\S.*?)\s*$')) { $found = [string]$m.Groups[1].Value }
    if ($found) { return $found }
    return $Fallback
}

# What the archive viewer's listing of an EXE shows. An entry is a line with exactly one leading space and a name after it (the
# header lines of the viewer have none); HasJson says that the module json, which the program imports, is listed as an entry of its
# own, so a listing that holds it is a recursive listing of a real one-file program. PackageLines counts every line, an entry or a
# header, that holds the package name in any letter case: the claim of REQ-007.12 is that it is zero.
function Get-ListingFacts {
    param([string]$Listing, [string]$Package)
    $entries = 0
    $hasJson = $false
    $named = New-Object System.Collections.ArrayList
    foreach ($l in @(([string]$Listing) -split "`r?`n")) {
        if ($l -match '^ \S') {
            $entries++
            if ($l -match '^ json\s*$') { $hasJson = $true }
        }
        if ($Package -and ($l.IndexOf($Package, [System.StringComparison]::OrdinalIgnoreCase) -ge 0)) { [void]$named.Add($l) }
    }
    $sample = @($named | Select-Object -First 5 | ForEach-Object { (([string]$_) -replace '[^\x20-\x7E]', '?') })
    return [pscustomobject][ordered]@{ Entries = $entries; HasJson = $hasJson; PackageLines = $named.Count; Sample = $sample }
}

# Whether the package freeze of the run (uv pip freeze, one name==version per line) lists the package. A package whose name only
# starts like it (the name followed by a dash) is another package.
function Test-PackageFrozen {
    param([string]$Freeze, [string]$Package)
    return [regex]::IsMatch([string]$Freeze, '(?im)^' + [regex]::Escape($Package) + '(?:\s*==|\s*@)')
}

# What is wrong with the claim of REQ-007.12 for the program that never imports the package; nothing when the bootstrap built an EXE
# in an environment that holds the package, the EXE does not hold it, no pre-build flag named it, and the EXE ran and could not load it.
# $ExeOut is the standard output of the EXE as the row started it; $SetupLog the setup log of the run.
function Get-UnusedProblems {
    param([bool]$Finished, [int]$BootstrapExit, [string]$StatusState, [bool]$ExeExists, [bool]$Installed, [bool]$ListingRan, [int]$Entries, [bool]$HasJson, [int]$PackageLines, [string]$SetupLog, [bool]$ExeFinished, [string]$ExeOut, [string]$Package)
    $out = New-Object System.Collections.ArrayList
    if (-not $Finished) { return @('the bootstrap did not finish within the time limit') }
    if ($BootstrapExit -ne 0) { [void]$out.Add(('the bootstrap ended with exit code {0}, not 0' -f $BootstrapExit)) }
    if ($StatusState -ne 'ok') { [void]$out.Add(('the status file says state "{0}", not "ok"' -f $StatusState)) }
    if (-not $ExeExists) {
        [void]$out.Add('the bootstrap did not leave the EXE, so there is nothing to look into')
        return $out.ToArray()
    }
    if (-not $Installed) { [void]$out.Add(('the package freeze of the run does not list {0}, so the premise (installed, never imported) does not hold' -f $Package)) }
    if (-not $ListingRan) { [void]$out.Add('the listing of the contents of the EXE did not run, so the claim was not looked at') }
    if ($ListingRan -and ($Entries -lt 40)) { [void]$out.Add(('the listing names only {0} entries, which is no listing of a one-file program' -f $Entries)) }
    if ($ListingRan -and (-not $HasJson)) { [void]$out.Add('the listing does not hold json, a module the program imports, so it is not the recursive listing of the EXE') }
    if ($ListingRan -and ($PackageLines -gt 0)) {
        [void]$out.Add(('the EXE carries {0}: {1} lines of its contents name it, although the program never imports it' -f $Package, $PackageLines))
    }
    if ([regex]::IsMatch([string]$SetupLog, 'Pre-build collect-submodules:[^\r\n]*--collect-submodules=' + [regex]::Escape($Package) + '(?![A-Za-z0-9_])')) {
        [void]$out.Add(('the setup log shows the pre-build step collecting {0} (--collect-submodules={0}) although the program never imports it' -f $Package))
    }
    if (-not $ExeFinished) { [void]$out.Add('the EXE, started by the row, did not finish within the time limit') }
    if (-not [regex]::IsMatch([string]$ExeOut, '(?m)^UNUSED_APP_RAN frozen=True items=\[1, 2\]\s*$')) {
        [void]$out.Add('the EXE did not print its own line as a frozen program (UNUSED_APP_RAN frozen=True items=[1, 2])')
    }
    if (-not [regex]::IsMatch([string]$ExeOut, '(?m)^UNUSED_PROBE stdlib=True unused=False\s*$')) {
        $probe = [regex]::Match([string]$ExeOut, '(?m)^UNUSED_PROBE .*$')
        $seen = 'no UNUSED_PROBE line'
        if ($probe.Success) { $seen = $probe.Value.Trim() }
        [void]$out.Add(('the program inside the EXE did not report that it cannot load {0} (wanted UNUSED_PROBE stdlib=True unused=False, got: {1})' -f $Package, $seen))
    }
    return $out.ToArray()
}

# What is wrong with the control: the same program built by hand with --collect-submodules=<package> in the same interpreter. It has to
# build, its listing has to name the package many times over (the floor is a hundred; plotly gives about fifteen hundred) and the EXE
# has to be able to load it. A control that fails any of that means the row could not have seen the difference.
function Get-ControlProblems {
    param([bool]$Built, [bool]$ListingRan, [int]$PackageLines, [bool]$ExeFinished, [string]$ExeOut, [string]$Package)
    $out = New-Object System.Collections.ArrayList
    if (-not $Built) { return @(('the control EXE (the same program built by hand with --collect-submodules={0}) was not produced, so the row cannot tell an absent package from one it could not see' -f $Package)) }
    if (-not $ListingRan) { [void]$out.Add('the listing of the control EXE did not run') }
    if ($ListingRan -and ($PackageLines -lt 100)) {
        [void]$out.Add(('the listing of the control EXE names {0} only {1} times, so the row proves nothing about the other EXE (at least 100 are needed; use another curated package)' -f $Package, $PackageLines))
    }
    if (-not $ExeFinished) { [void]$out.Add('the control EXE did not finish within the time limit') }
    if (-not [regex]::IsMatch([string]$ExeOut, '(?m)^UNUSED_PROBE stdlib=True unused=True\s*$')) {
        [void]$out.Add(('the control EXE did not load {0} (wanted UNUSED_PROBE stdlib=True unused=True), so the probe of the other EXE proves nothing' -f $Package))
    }
    return $out.ToArray()
}

# A short, printable excerpt of a text for the details of a row: the last lines, ASCII only, so a red row shows what the run said.
function Get-Excerpt {
    param([string]$Text, [int]$Lines = 40)
    $all = @((([string]$Text) -replace '[\r\n]+$', '') -split "`r?`n")
    $tail = @($all | Select-Object -Last $Lines)
    return @($tail | ForEach-Object { (([string]$_) -replace '[^\x20-\x7E]', '?') })
}

# --- the file system and the bootstrapper ---

$utf8 = New-Object System.Text.UTF8Encoding($false)
$package = 'plotly'
$envName = '_selftest_unused'
# The program uses the standard library only. The package name is joined at run time, so no scan of the source sees an import of
# it (pipreqs, the pre-build step, PyInstaller), and the probe asks the import system whether the EXE could load it. In a one-file
# EXE the import system finds only what the build put inside, so unused=False means the package is not in the EXE and unused=True
# means it is.
$appCode = @'
import importlib.util
import json
import sys


def present(name):
    try:
        return importlib.util.find_spec(name) is not None
    except (ImportError, ValueError):
        return False


if __name__ == "__main__":
    print("UNUSED_APP_RAN frozen=" + str(bool(getattr(sys, "frozen", False))) + " items=" + json.dumps([1, 2]))
    print("UNUSED_PROBE stdlib=" + str(present("json")) + " unused=" + str(present("".join(("plot", "ly")))))
'@
# A hang must be a red row; the bootstrap of a tiny program with the build needs a few minutes at most.
$runTimeoutMs = 15 * 60 * 1000

function Read-Text {
    param([string]$Path)
    if ($Path -and (Test-Path -LiteralPath $Path)) {
        $t = Get-Content -LiteralPath $Path -Raw -Encoding ASCII
        if ($null -ne $t) { return [string]$t }
    }
    return ''
}

function Get-StatusState {
    param([string]$Dir)
    $p = Join-Path $Dir '~bootstrap.status.json'
    if (-not (Test-Path -LiteralPath $p)) { return '' }
    try { return [string]((Get-Content -LiteralPath $p -Raw -Encoding ASCII | ConvertFrom-Json).state) } catch { return '' }
}

# One bootstrap of the folder; never throws. The variables the run needs are set in the launched shell and cleared again after it:
# every one that could start, skip or answer for the program is named, so the runner's own settings cannot decide the result.
function Invoke-Run {
    param([string]$Dir)
    $res = [ordered]@{ Finished = $false; Exit = -1; State = ''; Console = ''; Setup = ''; Error = '' }
    try {
        $logName = '~unused_console.log'
        $wrapper = Join-Path $Dir '~unused_launch.cmd'
        $vars = [ordered]@{
            HP_SKIP_PIPREQS = '1'; HP_SKIP_AUTOPEP_DISCOVERY = '1'; HP_SKIP_NIVISA = '1'
            HP_SKIP_ENTRY_SMOKE = ''; HP_SKIP_EXE_SMOKERUN = ''; HP_TEST_FORCE_EMIT_FAIL = ''; HP_TEST_REPAIR_ANSWER = ''
            HP_TEST_LASTCHANCE_ANSWER = ''; HP_TEST_CHECKPOINT_ANSWER = ''; HP_TEST_RTM_ANSWER = ''; HP_PVW_KNOWN_IDEMPOTENT = ''
            PVW_BUILDER = ''; PVW_PROVIDER = ''
        }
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
            $p = Start-Process -FilePath 'cmd.exe' -ArgumentList @('/c', 'call ~unused_launch.cmd') -WorkingDirectory $Dir -NoNewWindow -PassThru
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
        $res.State = Get-StatusState $Dir
    } catch {
        $res.Error = [string]$_.Exception.Message
    }
    return [pscustomobject]$res
}

# One program, bounded: its standard output and error go to files, it is ended with its whole tree when it outlives $TimeoutMs, and
# nothing here throws. $ArgumentLine is one string with its own quotes (Start-Process rejects an empty one, so it is passed only when
# there is something to pass).
function Invoke-Bounded {
    param([string]$FilePath, [string]$ArgumentLine, [string]$WorkDir, [string]$OutFile, [string]$ErrFile, [int]$TimeoutMs)
    $res = [ordered]@{ Finished = $false; Exit = -1; Out = ''; Err = ''; Error = '' }
    try {
        $sp = @{ FilePath = $FilePath; WorkingDirectory = $WorkDir; NoNewWindow = $true; PassThru = $true; RedirectStandardOutput = $OutFile; RedirectStandardError = $ErrFile }
        if ($ArgumentLine) { $sp['ArgumentList'] = $ArgumentLine }
        $p = Start-Process @sp
        $null = $p.Handle   # keeps ExitCode readable after WaitForExit(ms)
        if ($p.WaitForExit($TimeoutMs)) {
            $res.Finished = $true
            $res.Exit = $p.ExitCode
        } else {
            & taskkill.exe /F /T /PID $p.Id 2>&1 | Out-Null
            $null = $p.WaitForExit(30000)
        }
        $res.Out = Read-Text $OutFile
        $res.Err = Read-Text $ErrFile
    } catch {
        $res.Error = [string]$_.Exception.Message
    }
    return [pscustomobject]$res
}

# The listing of the contents of an EXE with PyInstaller's own archive viewer (-l list, -r into the embedded archives, -b names only,
# one entry per line). Ran is true only when it finished, exited 0 and printed something. The files go to the program folder.
function Get-ArchiveListing {
    param([string]$Python, [string]$Exe, [string]$Prefix, [string]$Dir)
    $res = [ordered]@{ Ran = $false; Text = ''; Error = '' }
    $outFile = Join-Path $Dir ('~unused_' + $Prefix + '_listing.txt')
    $errFile = Join-Path $Dir ('~unused_' + $Prefix + '_listing.err.txt')
    $r = Invoke-Bounded -FilePath $Python -ArgumentLine ('-m PyInstaller.utils.cliutils.archive_viewer -l -r -b "' + $Exe + '"') -WorkDir $Dir -OutFile $outFile -ErrFile $errFile -TimeoutMs (5 * 60 * 1000)
    $res.Text = [string]$r.Out
    if ($r.Error) {
        $res.Error = [string]$r.Error
    } elseif (-not $r.Finished) {
        $res.Error = 'the listing did not finish within the time limit'
    } elseif ($r.Exit -ne 0) {
        $res.Error = ('the listing exited with code {0}: {1}' -f $r.Exit, ((@(Get-Excerpt $r.Err 5)) -join ' | '))
    } elseif (-not $res.Text.Trim()) {
        $res.Error = 'the listing is empty'
    } else {
        $res.Ran = $true
    }
    return [pscustomobject]$res
}

# The control: the same program built by hand with --collect-submodules=<package> in the interpreter of the run, in a folder of its
# own below the program folder (so that no upload pattern reaches its build tree), listed and started like the other EXE. Never
# throws; every step is bounded. $ExeFile is the file name PyInstaller gives the EXE (unusedctl.exe on Windows).
function Invoke-Control {
    param([string]$Python, [string]$Dir, [string]$AppText, [string]$Package, [string]$ExeFile)
    $res = [ordered]@{ Built = $false; BuildExit = -1; ListingRan = $false; Entries = 0; PackageLines = 0; Sample = @(); ExeFinished = $false; ExeOut = ''; ExeErr = ''; Error = '' }
    try {
        $root = Join-Path $Dir '~control'
        New-Item -ItemType Directory -Force -Path $root | Out-Null
        $appPath = Join-Path $root 'app.py'
        [System.IO.File]::WriteAllText($appPath, $AppText, (New-Object System.Text.UTF8Encoding($false)))
        $line = '-m PyInstaller -y --onefile --clean --log-level WARN --collect-submodules=' + $Package + ' --distpath "' + (Join-Path $root 'dist') + '" --workpath "' + (Join-Path $root 'work') + '" --specpath "' + $root + '" --name unusedctl "' + $appPath + '"'
        $b = Invoke-Bounded -FilePath $Python -ArgumentLine $line -WorkDir $root -OutFile (Join-Path $Dir '~unused_control_build.log') -ErrFile (Join-Path $Dir '~unused_control_build.err.txt') -TimeoutMs (20 * 60 * 1000)
        if ($b.Error) { $res.Error = [string]$b.Error }
        if ($b.Finished) { $res.BuildExit = $b.Exit }
        $exePath = Join-Path (Join-Path $root 'dist') $ExeFile
        $res.Built = [bool]($b.Finished -and ($b.Exit -eq 0) -and (Test-Path -LiteralPath $exePath))
        if ($res.Built) {
            $l = Get-ArchiveListing -Python $Python -Exe $exePath -Prefix 'control' -Dir $Dir
            $res.ListingRan = [bool]$l.Ran
            if ($l.Error) { $res.Error = [string]$l.Error }
            $facts = Get-ListingFacts -Listing $l.Text -Package $Package
            $res.Entries = $facts.Entries
            $res.PackageLines = $facts.PackageLines
            $res.Sample = @($facts.Sample | Select-Object -First 3)
            $e = Invoke-Bounded -FilePath $exePath -ArgumentLine '' -WorkDir $root -OutFile (Join-Path $Dir '~unused_control_exe.out.txt') -ErrFile (Join-Path $Dir '~unused_control_exe.err.txt') -TimeoutMs (2 * 60 * 1000)
            $res.ExeFinished = [bool]$e.Finished
            $res.ExeOut = [string]$e.Out
            $res.ExeErr = [string]$e.Err
            if ($e.Error) { $res.Error = [string]$e.Error }
        }
    } catch {
        $res.Error = [string]$_.Exception.Message
    }
    return [pscustomobject]$res
}

$dir = Join-Path $here '~selftest_unused'
if (Test-Path -LiteralPath $dir) { Remove-Item -LiteralPath $dir -Recurse -Force }
New-Item -ItemType Directory -Force -Path $dir | Out-Null
Copy-Item -LiteralPath $batchPath -Destination $dir -Force
[System.IO.File]::WriteAllText((Join-Path $dir 'app.py'), $appCode, $utf8)
Set-Content -LiteralPath (Join-Path $dir 'requirements.txt') -Value $package -Encoding ASCII

$run = Invoke-Run -Dir $dir
Write-Host '=== unused package: the bootstrap ==='
Write-Host ("finished={0} exit={1} state={2}" -f $run.Finished, $run.Exit, $run.State)
foreach ($l in @(Get-Excerpt $run.Console 25)) { Write-Host ('console: ' + $l) }
if ($run.Error) { Write-Host ('error: ' + $run.Error) }

$exePath = Join-Path $dir ('dist\' + $envName + '.exe')
$exeExists = [bool](Test-Path -LiteralPath $exePath)
$installed = Test-PackageFrozen -Freeze (Read-Text (Join-Path $dir '~dependency_installed.txt')) -Package $package
$python = Get-InterpreterPath -Console $run.Console -Fallback (Join-Path $dir '.uv_env\Scripts\python.exe')
$pythonExists = [bool](Test-Path -LiteralPath $python)
Write-Host ("exeExists={0} installed={1} interpreter={2} interpreterExists={3}" -f $exeExists, $installed, $python, $pythonExists)

$listingRan = $false
$listingError = ''
$facts = Get-ListingFacts -Listing '' -Package $package
$exeRun = [pscustomobject][ordered]@{ Finished = $false; Exit = -1; Out = ''; Err = ''; Error = '' }
$ctl = $null
if ($exeExists -and $pythonExists) {
    $listing = Get-ArchiveListing -Python $python -Exe $exePath -Prefix 'default' -Dir $dir
    $listingRan = [bool]$listing.Ran
    $listingError = [string]$listing.Error
    $facts = Get-ListingFacts -Listing $listing.Text -Package $package
    Write-Host ("default listing: ran={0} entries={1} hasJson={2} packageLines={3} {4}" -f $listingRan, $facts.Entries, $facts.HasJson, $facts.PackageLines, $listingError)
    $exeRun = Invoke-Bounded -FilePath $exePath -ArgumentLine '' -WorkDir $dir -OutFile (Join-Path $dir '~unused_exe.out.txt') -ErrFile (Join-Path $dir '~unused_exe.err.txt') -TimeoutMs (2 * 60 * 1000)
    Write-Host ("default exe: finished={0} exit={1} output=[{2}] {3}" -f $exeRun.Finished, $exeRun.Exit, ((@(Get-Excerpt $exeRun.Out 4)) -join ' | '), $exeRun.Error)
    $ctl = Invoke-Control -Python $python -Dir $dir -AppText $appCode -Package $package -ExeFile 'unusedctl.exe'
    Write-Host ("control: built={0} buildExit={1} listingRan={2} entries={3} packageLines={4} exeFinished={5} output=[{6}] {7}" -f $ctl.Built, $ctl.BuildExit, $ctl.ListingRan, $ctl.Entries, $ctl.PackageLines, $ctl.ExeFinished, ((@(Get-Excerpt $ctl.ExeOut 4)) -join ' | '), $ctl.Error)
}

$problems = @(Get-UnusedProblems -Finished ([bool]$run.Finished) -BootstrapExit ([int]$run.Exit) -StatusState ([string]$run.State) -ExeExists $exeExists -Installed ([bool]$installed) -ListingRan $listingRan -Entries ([int]$facts.Entries) -HasJson ([bool]$facts.HasJson) -PackageLines ([int]$facts.PackageLines) -SetupLog ([string]$run.Setup) -ExeFinished ([bool]$exeRun.Finished) -ExeOut ([string]$exeRun.Out) -Package $package)
if ($run.Error) { $problems = @(('the script could not run the bootstrap: ' + $run.Error)) + $problems }
if ($listingError) { $problems = $problems + @(('the listing of the EXE: ' + $listingError)) }
$ctlProblems = @()
if ($null -ne $ctl) {
    $ctlProblems = @(Get-ControlProblems -Built ([bool]$ctl.Built) -ListingRan ([bool]$ctl.ListingRan) -PackageLines ([int]$ctl.PackageLines) -ExeFinished ([bool]$ctl.ExeFinished) -ExeOut ([string]$ctl.ExeOut) -Package $package)
    if ($ctl.Error) { $ctlProblems = $ctlProblems + @(('the control: ' + $ctl.Error)) }
}
$allProblems = @($problems) + @($ctlProblems)

$collectLine = ''
$cm = [regex]::Match([string]$run.Setup, '(?m)^.*Pre-build collect-submodules:.*$')
if ($cm.Success) { $collectLine = (($cm.Value.Trim()) -replace '[^\x20-\x7E]', '?') }

$pass = ($allProblems.Count -eq 0)
Write-NdjsonRow ([ordered]@{
    id      = 'self.collect.unused'
    req     = 'REQ-007.12'
    pass    = $pass
    desc    = 'An installed curated package that the program never imports is not collected into the EXE: its listing names no module of it, no pre-build flag names it, the EXE cannot load it, and the control build with the flag holds it'
    details = [ordered]@{
        problems = @($allProblems); finished = [bool]$run.Finished; exitCode = $run.Exit; state = $run.State
        exeExists = $exeExists; installed = [bool]$installed; interpreter = (($python -replace '[^\x20-\x7E]', '?')); interpreterExists = $pythonExists
        listingRan = $listingRan; entries = [int]$facts.Entries; hasJson = [bool]$facts.HasJson; packageLines = [int]$facts.PackageLines; packageSample = @($facts.Sample)
        setupCollectLine = $collectLine
        exeFinished = [bool]$exeRun.Finished; exeExit = $exeRun.Exit; exeOutput = @(Get-Excerpt $exeRun.Out 6)
        controlAttempted = [bool]($null -ne $ctl)
        controlBuilt = $(if ($null -ne $ctl) { [bool]$ctl.Built } else { $false })
        controlBuildExit = $(if ($null -ne $ctl) { $ctl.BuildExit } else { -1 })
        controlListingRan = $(if ($null -ne $ctl) { [bool]$ctl.ListingRan } else { $false })
        controlEntries = $(if ($null -ne $ctl) { [int]$ctl.Entries } else { 0 })
        controlPackageLines = $(if ($null -ne $ctl) { [int]$ctl.PackageLines } else { 0 })
        controlSample = $(if ($null -ne $ctl) { @($ctl.Sample) } else { @() })
        controlExeFinished = $(if ($null -ne $ctl) { [bool]$ctl.ExeFinished } else { $false })
        controlOutput = $(if ($null -ne $ctl) { @(Get-Excerpt $ctl.ExeOut 6) } else { @() })
        excerpt = $(if ($pass) { @() } else { @(Get-Excerpt $run.Console 40) })
    }
})

if (-not $pass) { exit 1 }
exit 0
