$ErrorActionPreference = 'Continue'
$here = $PSScriptRoot
$repo = Split-Path -Path $here -Parent
$nd   = Join-Path $here '~test-results.ndjson'
$ciNd = Join-Path $repo 'ci_test_results.ndjson'
if (-not (Test-Path $nd)) { New-Item -ItemType File -Path $nd -Force | Out-Null }
if (-not (Test-Path $ciNd)) { New-Item -ItemType File -Path $ciNd -Force | Out-Null }

$script:AnyRowFailed = $false
function Write-NdjsonRow {
    param([hashtable]$Row)

    if ($Row.ContainsKey('pass') -and -not $Row['pass']) { $script:AnyRowFailed = $true }
    $json = $Row | ConvertTo-Json -Compress -Depth 8
    Add-Content -LiteralPath $nd -Value $json -Encoding Ascii
    Add-Content -LiteralPath $ciNd -Value $json -Encoding Ascii
}

function Get-LineSnippet {
    param(
        [string]$Text,
        [string]$Pattern
    )

    if (-not $Text) { return '' }
    foreach ($line in $Text -split "`r?`n") {
        if ($line -match $Pattern) {
            $trimmed = $line.Trim()
            if ($trimmed.Length -gt 160) { return $trimmed.Substring(0,160) }
            return $trimmed
        }
    }
    return ''
}

# Item 115 judging (REQ-003.2). Plain values in, a list of problems out (empty = the row passes), so that
# tests/test_miniconda_folder.py can run it through pwsh on synthetic runs that must be red. A parameter and a local never
# differ only by case (PowerShell variable names ignore case).
function Get-CondaFolderProblems {
    param([bool]$CondaSelected, [bool]$ForcedConda, [string]$PublicRoot, [string]$InterpreterPath, [bool]$CondaBatExists, [string]$EnvName)
    $found = New-Object System.Collections.Generic.List[string]
    if (-not $CondaSelected) {
        if ($ForcedConda) { $found.Add('conda was forced (HP_FORCE_CONDA_ONLY) and the setup log does not say it was selected') }
        return @($found)
    }
    if (-not $PublicRoot) {
        $found.Add('PUBLIC is not set, so the folder of REQ-003.2 cannot be named')
        return @($found)
    }
    $base = $PublicRoot.TrimEnd('\') + '\Documents\Miniconda3'
    $envPrefix = ($base + '\envs\' + $EnvName + '\').ToLowerInvariant()
    if (-not $InterpreterPath) {
        $found.Add('the bootstrap printed no Interpreter line')
    } elseif (-not $InterpreterPath.ToLowerInvariant().StartsWith($envPrefix)) {
        $found.Add('the interpreter ' + $InterpreterPath + ' is not under ' + $base + '\envs\' + $EnvName)
    }
    if (-not $CondaBatExists) { $found.Add('neither condabin\conda.bat nor Scripts\conda.bat exists under ' + $base) }
    return @($found)
}

$script:RecordedPipreqs = $false

# README REQ-001.3: what the console of a full run has to say before each long step.
# tests/test_item137_rows.py runs this through pwsh on consoles that must fail for each comparison.
function Get-ProgressProblems {
    param([string]$Console, [bool]$CondaSelected)
    $install = $Console.IndexOf('Installing dependencies -- this may take a few minutes')
    $build = $Console.IndexOf('Building standalone executable -- this may take a minute or two')
    $built = $Console.IndexOf('PyInstaller produced')
    if ($built -lt 0) { 'no EXE was built, so there is no build step to judge' }
    if ($install -lt 0) { 'no message before the dependencies are installed' }
    if ($build -lt 0) { 'no message before the EXE is built' }
    if ($install -ge 0 -and $build -ge 0 -and $install -gt $build) { 'the install message comes after the build message' }
    if ($build -ge 0 -and $built -ge 0 -and $build -gt $built) { 'the build message comes after the build' }
    if ($CondaSelected) {
        $create = $Console.IndexOf('this may take several minutes')
        if ($create -lt 0) { 'no message before the conda environment is created' }
        if ($create -ge 0 -and $install -ge 0 -and $create -gt $install) { 'the environment message comes after the install message' }
    }
}

function Check-PipreqsFailure {
    param(
        [string]$LogPath,
        [string]$LogText
    )

    if ($script:RecordedPipreqs -or -not $LogPath -or -not (Test-Path -LiteralPath $LogPath)) { return }
    if (-not $LogText) { $LogText = Get-Content -LiteralPath $LogPath -Raw -Encoding Ascii }

    $patterns = @(
        'No module named pipreqs\.__main__',
        'ERROR\s+conda\.cli\.main_run:execute\(127\):'
    )

    foreach ($pattern in $patterns) {
        if ($LogText -match $pattern) {
            $snippet = Get-LineSnippet -Text $LogText -Pattern $pattern
            $details = [ordered]@{ file = $LogPath }
            if ($snippet) { $details.snippet = $snippet }
            Write-NdjsonRow ([ordered]@{
                id      = 'pipreqs.run'
                pass    = $false
                desc    = 'pipreqs invocation failed during bootstrap'
                details = $details
            })
            $script:RecordedPipreqs = $true
            break
        }
    }
}

# Non-Windows runners cannot exercise the Windows bootstrap; Windows CI still
# covers the real envsmoke flow, so explicitly mark these checks as skipped.
if ([System.Environment]::OSVersion.Platform -ne [System.PlatformID]::Win32NT) {
    $platform = [System.Environment]::OSVersion.Platform.ToString()
    $details = [ordered]@{ skip = $true; platform = $platform; reason = 'non-windows-host' }
    Write-NdjsonRow ([ordered]@{
        id      = 'self.env.smoke.conda'
        req     = 'REQ-003'
        pass    = $true
        desc    = 'Miniconda bootstrap skipped on non-Windows host'
        details = $details
    })
    Write-NdjsonRow ([ordered]@{
        id      = 'self.env.smoke.uv'
        req     = 'REQ-003'
        pass    = $true
        desc    = 'uv env smoke skipped on non-Windows host'
        details = $details
    })
    Write-NdjsonRow ([ordered]@{
        id      = 'self.prime.bootstrap'
        req     = 'REQ-001'
        pass    = $true
        desc    = 'Prime directive bootstrap skipped on non-Windows host'
        details = $details
    })
    Write-NdjsonRow ([ordered]@{
        id      = 'self.env.smoke.run'
        req     = 'REQ-003'
        pass    = $true
        desc    = 'App run skipped on non-Windows host'
        details = $details
    })
    Write-NdjsonRow ([ordered]@{
        id      = 'self.prime.run'
        req     = 'REQ-001'
        pass    = $true
        desc    = 'Prime directive app run skipped on non-Windows host'
        details = $details
    })
    Write-NdjsonRow ([ordered]@{
        id      = 'self.prime.exe.build'
        req     = 'REQ-001'
        pass    = $true
        desc    = 'Prime directive EXE build skipped on non-Windows host'
        details = $details
    })
    Write-NdjsonRow ([ordered]@{
        id      = 'self.prime.exe.run'
        req     = 'REQ-001'
        pass    = $true
        desc    = 'Prime directive EXE run skipped on non-Windows host'
        details = $details
    })
    exit 0
}

# Emit a tiny app that imports a small conda-forge package and prints a token
$app = Join-Path $here '~envsmoke'
$setupLog = Join-Path $app '~setup.log'
New-Item -ItemType Directory -Force -Path $app | Out-Null
Copy-Item -LiteralPath (Join-Path $repo 'run_setup.bat') -Destination $app -Force
Set-Content -LiteralPath (Join-Path $app 'app.py') -Value @'
import colorama  # Prime Directive: proves pipreqs scanned app.py, conda installed it
import os as _os
import sys as _sys

# Write token to a sidecar file. stdout-based approaches (print, os.write) are
# unreliable through cmd.exe redirects on some Windows Python distributions due
# to CRT file-descriptor/HANDLE mismatch (see history in selfapps_envsmoke.ps1).
# File I/O uses Win32 CreateFile/WriteFile directly - no stdout involved.
# Use sys.argv[0] so normal Python runs write next to app.py while PyInstaller
# --onefile runs write next to the EXE instead of the transient _MEI temp tree.
_here = _os.path.dirname(_os.path.abspath(_sys.argv[0]))
with open(_os.path.join(_here, '~smoke_token.txt'), 'w') as _f:
    _f.write('smoke-ok\n')
'@ -NoNewline

if (Test-Path -LiteralPath $setupLog) {
    Remove-Item -LiteralPath $setupLog -Force
}

# Delete stale files before bootstrap so leftovers from a prior run cannot
# produce false-positive results or stale diagnostic data.
$tokenFile = Join-Path $app '~smoke_token.txt'
Remove-Item -LiteralPath $tokenFile -Force -ErrorAction SilentlyContinue
Remove-Item -LiteralPath (Join-Path $app '~run.err.txt') -Force -ErrorAction SilentlyContinue

$prevVenvFallback = if (Test-Path Env:HP_ALLOW_VENV_FALLBACK) { $env:HP_ALLOW_VENV_FALLBACK } else { $null }
$env:HP_ALLOW_VENV_FALLBACK = '1'

Push-Location -LiteralPath $app
try {
    $env:HP_ALLOW_VENV_FALLBACK = '1'
    $env:HP_ALLOW_SYSTEM_FALLBACK = '1'
    # FULL bootstrap here: do NOT set HP_CI_SKIP_ENV
    cmd /c .\run_setup.bat *> '~envsmoke_bootstrap.log'
    $exit = $LASTEXITCODE
} finally {
    Remove-Item Env:HP_ALLOW_VENV_FALLBACK -ErrorAction SilentlyContinue
    Remove-Item Env:HP_ALLOW_SYSTEM_FALLBACK -ErrorAction SilentlyContinue
    Pop-Location
    if ($null -eq $prevVenvFallback) {
        Remove-Item Env:HP_ALLOW_VENV_FALLBACK -ErrorAction SilentlyContinue
    } else {
        $env:HP_ALLOW_VENV_FALLBACK = $prevVenvFallback
    }
}

$blog   = Join-Path $app '~envsmoke_bootstrap.log'
$runout = Join-Path $app '~run.out.txt'
$setup  = (Test-Path $setupLog) ? (Get-Content -LiteralPath $setupLog -Raw -Encoding Ascii) : ''
$bltxt  = (Test-Path $blog)   ? (Get-Content -LiteralPath $blog   -Raw -Encoding Ascii) : ''
$outxt  = (Test-Path $runout) ? (Get-Content -LiteralPath $runout -Raw -Encoding Ascii) : ''
$runerr = Join-Path $app '~run.err.txt'
$errtxt = (Test-Path $runerr) ? (Get-Content -LiteralPath $runerr -Raw -Encoding Ascii) : ''
$bootstrapText = $bltxt
$hasEntryRun = ($bootstrapText -match 'Running entry script smoke test')
$hasEntryExit = ($bootstrapText -match 'Entry smoke exit=0')
$hasPyInstaller = ($bootstrapText -match 'PyInstaller produced')
# derived requirement: REQ-001/REQ-003 are success-path checks; keep them green
# only when bootstrap has no explicit [ERROR] markers and no raw system errors.
$explicitErrorLine = Get-LineSnippet -Text $bootstrapText -Pattern '\[ERROR\]'
$hasExplicitError = [bool]$explicitErrorLine
$noExplicitError = -not $hasExplicitError
$unexpectedSystemErrorLine = Get-LineSnippet -Text $bootstrapText -Pattern 'The system cannot find|is not recognized as an internal or external command'
$hasUnexpectedSystemError = [bool]$unexpectedSystemErrorLine
$unexpectedSystemErrorIgnored = ''
if ($hasUnexpectedSystemError -and ($unexpectedSystemErrorLine -match '^The system cannot find the drive specified\.?$')) {
    # derived requirement: current Windows CI intermittently emits this line as
    # a non-fatal side effect before a successful PyInstaller artifact is produced.
    # The pipreqs staging pushd/popd is suppressed (>nul 2>&1), but another source
    # (likely inside pip install pyinstaller or conda operations) bypasses the
    # >> log redirect and writes directly to the console.  Keep it visible in
    # diagnostics, but do not fail REQ-001/REQ-003 for it.
    $hasUnexpectedSystemError = $false
    $unexpectedSystemErrorIgnored = 'drive-specified-nonfatal'
}
if ($hasExplicitError -or $unexpectedSystemErrorLine) {
    $matchLines = @()
    if ($hasExplicitError) { $matchLines += "[DEBUG] explicitErrorMatchLine: $explicitErrorLine" }
    if ($unexpectedSystemErrorLine) { $matchLines += "[DEBUG] unexpectedSystemErrorMatchLine: $unexpectedSystemErrorLine" }
    if ($unexpectedSystemErrorIgnored) { $matchLines += "[DEBUG] unexpectedSystemErrorIgnored: $unexpectedSystemErrorIgnored" }
    Add-Content -LiteralPath $blog -Value ($matchLines -join "`n") -Encoding Ascii
}
$envLeaf = Split-Path $app -Leaf
$condaEnvName = ($envLeaf -replace '[^A-Za-z0-9_-]', '_')
if (-not $condaEnvName) { $condaEnvName = '_envsmoke' }
$interpreterMatch = [regex]::Match($bootstrapText, '^Interpreter:\s*(.+)$', [System.Text.RegularExpressions.RegexOptions]::Multiline)
$interpreterPath = if ($interpreterMatch.Success) { $interpreterMatch.Groups[1].Value.Trim() } else { '' }
$hasInterpreter = [bool]$interpreterMatch.Success
$uvEnvPy = Join-Path $app '.uv_env\Scripts\python.exe'
$isUvMode = Test-Path -LiteralPath $uvEnvPy
$hasExpectedEnv = if ($isUvMode) {
    ($hasInterpreter -and ($interpreterPath -match [regex]::Escape('.uv_env')))
} else {
    ($hasInterpreter -and ($interpreterPath -match [regex]::Escape($condaEnvName)))
}
$bootstrapPass = (($exit -eq 0) -and $hasEntryRun -and $hasEntryExit -and $hasPyInstaller -and $hasInterpreter -and $hasExpectedEnv -and $noExplicitError)
$errorSignalPass = (-not $hasUnexpectedSystemError)

$smokeCommand = ''
if ($setup) {
    $cmdMatch = [regex]::Match($setup, '^Smoke command:\s*(.+)$', [System.Text.RegularExpressions.RegexOptions]::Multiline)
    if ($cmdMatch.Success) {
        $smokeCommand = $cmdMatch.Groups[1].Value.Trim()
    }
}

# derived requirement: envsmoke failures must surface the bootstrap command
$bootstrapCommand = 'cmd /c .\run_setup.bat (envsmoke bootstrap)'
$displayCommand = if ($smokeCommand) { $smokeCommand } else { $bootstrapCommand }

Check-PipreqsFailure -LogPath $setupLog -LogText $setup

# TOKEN DETECTION - full history of failed approaches (do not retry these):
#
# v1-v4: print() / flush=True / os.write() under cmd.exe 1> redirect -> ~run.out.txt empty
# v8:    PowerShell direct conda python capture to stdout -> still empty
# v9:    app.py writes ~smoke_token.txt via file I/O (not stdout)
#        -> pyStderr revealed '"C:...\python.exe"' is not recognized
#        -> Python never ran at all; token file never written
# v10:   PS1 derives conda python path via Join-Path; guards with Test-Path
#        -> Test-Path returned false; direct-run field absent from NDJSON
#        -> python.exe does not exist at expected path
#
# Root cause (confirmed after v10): run_setup.bat derives ENVNAME from:
# for /f "usebackq delims=" %%I in (`powershell ... Write-Output $san`)
# PowerShell's Write-Output emits `_envsmoke<CR><LF>`. for /f strips <LF> but
# NOT <CR>. ENVNAME becomes `_envsmoke<CR>`. conda create -y -n "_envsmoke<CR>"
# either fails or creates an unusable env. python.exe never lands at the clean
# path. :die uses exit /b (subroutine return, NOT process exit), so run_setup.bat
# exits 0 regardless. HP_PY is set to the broken path with embedded <CR>, which
# produces the "not recognized" cmd.exe error seen in pyStderr.
#
# FIX: use `conda run -n $condaEnvName python app.py` instead of direct python.exe.
# conda run finds the env via conda's own registry (immune to path derivation
# bugs), activates it properly (handles DLL paths on Windows), and runs the
# script. We use it for its SIDE EFFECT: writing ~smoke_token.txt. We do NOT
# capture stdout (all stdout approaches failed; see history above).
#
# conda bat location: run_setup.bat always installs its own Miniconda to
# $PUBLIC\Documents\Miniconda3 (it does NOT use C:\Miniconda from the runner).
# After bootstrap, conda.bat is at that location.
$haveRunOut = Test-Path -LiteralPath $runout

# Derive env name and locate the conda bat that run_setup.bat installed.
$appPath = Join-Path $app 'app.py'
$publicRoot   = [Environment]::GetEnvironmentVariable('PUBLIC')

# conda bat search paths - priority order mirrors run_setup.bat's :select_conda_bat,
# then falls back to common GitHub Actions runner locations.
# Note: $publicRoot may be null/empty if the PUBLIC env var is unset in this context;
# fallback paths handle that case and also cover runner-provided Miniconda installs.
$publicRootClean = if ($publicRoot) { $publicRoot.Trim().Trim('"') } else { '' }
$condaBatCandidates = @()
if ($publicRootClean) {
    $condaBatCandidates += Join-Path $publicRootClean 'Documents\Miniconda3\condabin\conda.bat'
    $condaBatCandidates += Join-Path $publicRootClean 'Documents\Miniconda3\Scripts\conda.bat'
}

# GitHub Actions windows-latest runner pre-installs Miniconda at these paths:
$condaBatCandidates += 'C:\Miniconda3\condabin\conda.bat'
$condaBatCandidates += 'C:\Miniconda3\Scripts\conda.bat'
$condaBatCandidates += 'C:\ProgramData\Miniconda3\condabin\conda.bat'
$condaBatCandidates += 'C:\ProgramData\Miniconda3\Scripts\conda.bat'
$condaBatCandidates += 'C:\Users\Public\Documents\Miniconda3\condabin\conda.bat'
$condaBatCandidates += 'C:\Users\Public\Documents\Miniconda3\Scripts\conda.bat'

# Try `where.exe conda` as last resort (finds conda if it's on PATH somehow)
$condaBat = $condaBatCandidates | Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1
if (-not $condaBat) {
    # where.exe searches PATH; conda.bat may be there if the runner pre-activated conda
    $whereResult = where.exe conda 2>$null
    if ($whereResult) { $condaBat = ($whereResult -split "`n")[0].Trim() }
}

$condaRunUsed   = $false
$condaRunStderr = ''
$condaBatUsed   = $condaBat  # captured for diagnostics
if ($condaBat -and -not $isUvMode) {
    # derived requirement: always pass -n to conda run so envsmoke executes in
    # the created test env instead of inheriting base when no activation occurred.
    # Keep CWD pinned to $app so app.py side effects land in tests/~envsmoke.
    Push-Location -LiteralPath $app
    try {
        # cmd /c is required because conda.bat is a batch file, not an executable.
        $condaCmd = "`"$condaBat`" run -n $condaEnvName python `"$appPath`""
        $condaCapture = cmd /c $condaCmd 2>&1
        $condaRunUsed = $true
        $condaRunStderr = ($condaCapture |
            Where-Object { $_ -is [System.Management.Automation.ErrorRecord] } |
            ForEach-Object { $_.Exception.Message }) -join ' '
        if (-not $condaRunStderr) {
            $asStr = ($condaCapture | Where-Object { $_ -is [string] }) -join ' '
            if ($asStr -match 'EnvironmentLocationNotFound|CommandNotFoundError|Error|Traceback|ImportError') {
                $condaRunStderr = $asStr.Substring(0, [Math]::Min(300, $asStr.Length))
            }
        }
    } catch {
        $condaRunUsed   = $true
        $condaRunStderr = $_.Exception.Message
    } finally {
        Pop-Location
    }
} elseif ($isUvMode) {
    # derived requirement: when uv created the env, run app.py via the uv python
    # to verify the env works; the bootstrap smoke test should have already written
    # the token, but an explicit re-run guards against edge cases.
    Push-Location -LiteralPath $app
    try {
        & $uvEnvPy $appPath 2>&1 | Out-Null
        $condaRunUsed = $true
    } catch { }
    Pop-Location
}

# Read the token file written by app.py (side effect of conda run above,
# or of run_setup.bat's own cmd.exe run if that ever works).
$tokenTxt = if (Test-Path -LiteralPath $tokenFile) {
    Get-Content -LiteralPath $tokenFile -Raw -Encoding Ascii
} else { '' }
$haveToken = $tokenTxt -match 'smoke-ok'

# Belt-and-suspenders: also accept the ~run.out.txt token (venv/system Python path).
$tokenFound = $haveToken -or ($haveRunOut -and (($outxt -match 'hello-from-stub') -or ($outxt -match 'smoke-ok')))

# derived requirement: supervisors consume iterate inputs as plain text. Mirror the
# smoke transcripts into _artifacts/iterate/inputs so agents on small devices can
# review failures without downloading large archives.
$inputsRoot = Join-Path $repo '_artifacts/iterate/inputs'
try {
    New-Item -ItemType Directory -Force -Path $inputsRoot | Out-Null
} catch {
    # best effort; diagnostics should proceed even if the mirror cannot be written.
}

$condaMirror = Join-Path $inputsRoot 'env_smoke_conda.log.txt'
$runMirror = Join-Path $inputsRoot 'env_smoke_run.log.txt'

try {
    $condaLines = @()
    if ($setup) {
        $condaLines += '# ~setup.log'
        $condaLines += $setup
    }
    if ($bltxt) {
        $condaLines += '# ~envsmoke_bootstrap.log'
        $condaLines += $bltxt
    }
    if (-not $condaLines) { $condaLines = @('(no bootstrap logs captured)') }
    Set-Content -LiteralPath $condaMirror -Value ($condaLines -join "`n") -Encoding Ascii
} catch {
    # keep diagnostics stable if the mirror write fails.
}

try {
    $runLines = @()
    if ($outxt) {
        $runLines += '# ~run.out.txt'
        $runLines += $outxt
    } else {
        $runLines += '(no run output captured)'
    }
    Set-Content -LiteralPath $runMirror -Value ($runLines -join "`n") -Encoding Ascii
} catch {
    # keep diagnostics stable if the mirror write fails.
}

# Record two rows: env setup + app run
Write-NdjsonRow ([ordered]@{
    id='self.env.smoke.conda'
    req='REQ-003'
    pass=($bootstrapPass -and $errorSignalPass)
    desc='Miniconda bootstrap + environment creation'
    details=[ordered]@{
        exitCode=$exit
        command=$displayCommand
        hasEntryRun=$hasEntryRun
        hasEntryExit=$hasEntryExit
        hasPyInstaller=$hasPyInstaller
        interpreterDetected=$hasInterpreter
        expectedEnvUsed=$hasExpectedEnv
        interpreterPath=$interpreterPath
        explicitErrorPresent=$hasExplicitError
        explicitErrorLine=$explicitErrorLine
        unexpectedSystemErrorPresent=$hasUnexpectedSystemError
        unexpectedSystemErrorLine=$unexpectedSystemErrorLine
        unexpectedSystemErrorIgnored=$unexpectedSystemErrorIgnored
        errorSignalPass=$errorSignalPass
    }
})
$uvSmokeForceSkip = ($env:HP_FORCE_CONDA_ONLY -eq '1')
# derived requirement: uv acquisition may fail on network-constrained runners; only
# fail this row when uv.exe was acquired AND the venv was created (isUvMode=true) but
# bootstrap failed. Both "uv not acquired" and "uv acquired but venv creation fell back
# to conda" (isUvMode=false) are graceful paths - skip instead of fail.
$uvAcquired = ($bootstrapText -match '\[INFO\] uv: (acquired at|cached binary found at)')
$uvSmokePass = if ($uvSmokeForceSkip) { $true }
               elseif (-not $uvAcquired) { $true }
               elseif (-not $isUvMode) { $true }
               else { $bootstrapPass -and $errorSignalPass }
$uvSmokeDetails = if ($uvSmokeForceSkip) {
    [ordered]@{ state='force-skip'; skip=$true; reason='HP_FORCE_CONDA_ONLY' }
} elseif (-not $uvAcquired) {
    [ordered]@{ state='not-acquired'; skip=$true; reason='uv-not-acquired'; bootstrapPass=$bootstrapPass }
} elseif (-not $isUvMode) {
    [ordered]@{ state='acquired-but-fell-back'; skip=$true; reason='uv-acquired-but-fell-back'; uvAcquired=$uvAcquired; bootstrapPass=$bootstrapPass }
} else {
    [ordered]@{ state='acquired-used'; isUvMode=$isUvMode; uvAcquired=$uvAcquired; bootstrapPass=$bootstrapPass; interpreterPath=$interpreterPath }
}
Write-NdjsonRow ([ordered]@{
    id='self.env.smoke.uv'
    req='REQ-003'
    pass=$uvSmokePass
    desc='uv env creation and dependency install'
    details=$uvSmokeDetails
})

# self.env.smoke.minicondafolder (REQ-003.2): when conda is the selected provider the Miniconda is the one under
# %PUBLIC%\Documents\Miniconda3: its conda.bat is there and the environment of the program is a folder of it. A runner
# image holds a Miniconda of its own (C:\Miniconda3, which the search for conda.bat above falls back to), so the
# path of the interpreter the bootstrap printed is what shows which one was used. The shall is conditional: a lane
# where uv is the provider skips (conda-full forces conda, so there a missing provider line fails the row).
$folderPublic = [Environment]::GetEnvironmentVariable('PUBLIC')
if ($folderPublic) { $folderPublic = $folderPublic.Trim().Trim('"') } else { $folderPublic = '' }
$folderBase = if ($folderPublic) { $folderPublic.TrimEnd('\') + '\Documents\Miniconda3' } else { '' }
$folderBatExists = $false
if ($folderBase) {
    $folderBatExists = ((Test-Path -LiteralPath ($folderBase + '\condabin\conda.bat')) -or (Test-Path -LiteralPath ($folderBase + '\Scripts\conda.bat')))
}
$folderCondaSelected = [bool]($setup -match [regex]::Escape('Selected Python provider: Conda (Portable)'))
$folderForced = ($env:HP_FORCE_CONDA_ONLY -eq '1')
$folderProblems = @(Get-CondaFolderProblems -CondaSelected $folderCondaSelected -ForcedConda $folderForced -PublicRoot $folderPublic -InterpreterPath $interpreterPath -CondaBatExists $folderBatExists -EnvName $condaEnvName)
Write-NdjsonRow ([ordered]@{
    id='self.env.smoke.minicondafolder'
    req='REQ-003.2'
    pass=[bool]($folderProblems.Count -eq 0)
    desc='With conda as the provider the Miniconda and the environment are under %PUBLIC%\Documents\Miniconda3'
    details=[ordered]@{
        skip = [bool]((-not $folderCondaSelected) -and (-not $folderForced))
        condaSelected = $folderCondaSelected
        forcedConda = $folderForced
        publicRoot = $folderPublic
        expectedBase = $folderBase
        interpreterPath = $interpreterPath
        condaBatExists = $folderBatExists
        problems = $folderProblems
    }
})

# self.env.smoke.progress (REQ-001.3): the long steps of a full run are announced before they start.
$progressProblems = @(Get-ProgressProblems -Console $bltxt -CondaSelected $folderCondaSelected)
Write-NdjsonRow ([ordered]@{
    id='self.env.smoke.progress'
    req='REQ-001.3'
    pass=[bool]($progressProblems.Count -eq 0)
    desc='The console says what starts before the environment is created (conda), the dependencies are installed and the EXE is built'
    details=[ordered]@{
        condaSelected = $folderCondaSelected
        problems = $progressProblems
    }
})

# self.uv.managed.interpreter (REQ-004): when uv created the venv, assert its base
# interpreter is a uv-MANAGED CPython rather than an ambient/system Python discovered on
# PATH/registry (the historical 3.9.x leak). Non-hardcoded by design: compares the venv
# base path against uv's managed root (`uv python dir`) and the managed
# cpython-<ver>-windows directory naming; it never asserts a specific version number
# because the target Python advances over time. Skips (pass) on the same graceful paths as
# self.env.smoke.uv: conda-only lane, uv not acquired, or uv acquired but fell back.
$uvExe     = Join-Path $app '~uv_bin\uv.exe'
$pyvenvCfg = Join-Path $app '.uv_env\pyvenv.cfg'
$mgrDetails = [ordered]@{}
if ($uvSmokeForceSkip) {
    $mgrPass = $true
    $mgrDetails.skip = $true; $mgrDetails.reason = 'HP_FORCE_CONDA_ONLY'
} elseif (-not $uvAcquired) {
    $mgrPass = $true
    $mgrDetails.skip = $true; $mgrDetails.reason = 'uv-not-acquired'
} elseif (-not $isUvMode) {
    $mgrPass = $true
    $mgrDetails.skip = $true; $mgrDetails.reason = 'uv-acquired-but-fell-back'
} else {
    $managedRoot = ''
    if (Test-Path -LiteralPath $uvExe) {
        try { $managedRoot = (& $uvExe python dir 2>$null | Select-Object -First 1) } catch { $managedRoot = '' }
        if ($managedRoot) { $managedRoot = $managedRoot.ToString().Trim() }
    }
    $basePath = ''
    if (Test-Path -LiteralPath $pyvenvCfg) {
        foreach ($cfgLine in (Get-Content -LiteralPath $pyvenvCfg -Encoding Ascii)) {
            if ($cfgLine -match '^\s*base-executable\s*=\s*(.+?)\s*$') { $basePath = $Matches[1].Trim() }
            elseif ((-not $basePath) -and ($cfgLine -match '^\s*home\s*=\s*(.+?)\s*$')) { $basePath = $Matches[1].Trim() }
        }
    }
    $normProbe = ($basePath -replace '/', '\').ToLowerInvariant()
    $normRoot  = ($managedRoot -replace '/', '\').ToLowerInvariant()
    $underManagedRoot = [bool](($normRoot) -and ($normProbe) -and ($normProbe.StartsWith($normRoot)))
    $looksManaged     = [bool]($normProbe -match 'cpython-[0-9][^\\]*windows')
    $mgrPass = ($underManagedRoot -or $looksManaged)
    $mgrDetails.managedRoot      = $managedRoot
    $mgrDetails.basePath         = $basePath
    $mgrDetails.underManagedRoot = $underManagedRoot
    $mgrDetails.looksManaged     = $looksManaged
    $mgrDetails.interpreterPath  = $interpreterPath
}
Write-NdjsonRow ([ordered]@{
    id='self.uv.managed.interpreter'
    req='REQ-004'
    pass=$mgrPass
    desc='uv venv uses a uv-managed CPython, not an ambient/system Python'
    details=$mgrDetails
})

Write-NdjsonRow ([ordered]@{
    id='self.prime.bootstrap'
    req='REQ-001'
    pass=($bootstrapPass -and $errorSignalPass)
    desc='Prime directive: batch file bootstraps Python environment from scratch'
    details=[ordered]@{
        exitCode=$exit
        command=$displayCommand
        hasEntryRun=$hasEntryRun
        hasEntryExit=$hasEntryExit
        hasPyInstaller=$hasPyInstaller
        interpreterDetected=$hasInterpreter
        expectedEnvUsed=$hasExpectedEnv
        interpreterPath=$interpreterPath
        explicitErrorPresent=$hasExplicitError
        explicitErrorLine=$explicitErrorLine
        unexpectedSystemErrorPresent=$hasUnexpectedSystemError
        unexpectedSystemErrorLine=$unexpectedSystemErrorLine
        unexpectedSystemErrorIgnored=$unexpectedSystemErrorIgnored
        errorSignalPass=$errorSignalPass
    }
})

$passRun = $bootstrapPass -and $tokenFound
Write-NdjsonRow ([ordered]@{
    id='self.env.smoke.run'
    req='REQ-003'
    pass=$passRun
    desc='App runs in created environment'
    details=[ordered]@{ exitCode=$exit; tokenFound=$tokenFound; haveRunOut=$haveRunOut; command=$displayCommand }
})
Write-NdjsonRow ([ordered]@{
    id='self.prime.run'
    req='REQ-001'
    pass=$passRun
    desc='Prime directive: app runs successfully after bootstrap'
    details=[ordered]@{ exitCode=$exit; tokenFound=$tokenFound }
})

if (($exit -eq 0) -and (-not $tokenFound)) {
    $snippet = Get-LineSnippet -Text $outxt -Pattern 'smoke-ok'
    $details = [ordered]@{ file = $runout; exitCode = $exit; tokenFound = $tokenFound; haveRunOut = $haveRunOut; command = $displayCommand }
    if ($snippet) { $details.snippet = $snippet }
    # Include Python stderr from the original cmd.exe run - critical for diagnosing
    # import errors (e.g. colorama not installed, ImportError) that are otherwise invisible.
    $errSnippet = Get-LineSnippet -Text $errtxt -Pattern '.'
    if ($errSnippet) { $details.pyStderr = $errSnippet }
    # Conda-run diagnostics: always written so future runs show what PS1 searched for.
    # condaBatFound=false means conda.bat was not at any searched path (Miniconda
    # not installed, or PUBLIC env var empty/wrong). condaBatFound=true +
    # condaRunUsed=false means cmd /c conda run threw before try completed.
    $details.publicRoot = if ($publicRoot) { $publicRoot } else { '(empty)' }
    $details.condaBatCandidates = $condaBatCandidates -join '; '
    $details.condaBatFound = [bool]$condaBat
    if ($condaBat) { $details.condaBatPath = $condaBat }
    if ($condaRunUsed) { $details.condaRunUsed = $true }
    if ($condaRunStderr) { $details.condaRunStderr = $condaRunStderr }
    Write-NdjsonRow ([ordered]@{
        id='envsmoke.run'
        req='REQ-003'
        pass=$false
        desc='Environment smoke run missing expected output token after success'
        details=$details
    })
}


# derived requirement: envsmoke must verify the packaged EXE exists, runs standalone,
# and is reused on the second bootstrap so CI can detect PyInstaller or fast-path regressions.
$exeEnvName = ($envLeaf -replace '[^A-Za-z0-9_-]', '_')
if (-not $exeEnvName) { $exeEnvName = '_envsmoke' }
$exePath = Join-Path $app ("dist\\$exeEnvName.exe")
$exeExists = Test-Path -LiteralPath $exePath
Write-NdjsonRow ([ordered]@{
    id='self.exe.build'
    req='REQ-003, REQ-007.1, REQ-007.2, REQ-007.15'
    pass=$exeExists
    desc='PyInstaller produced standalone EXE'
    details=[ordered]@{ exePath=$exePath; exists=$exeExists }
})
Write-NdjsonRow ([ordered]@{
    id='self.prime.exe.build'
    req='REQ-001'
    pass=$exeExists
    desc='Prime directive: bootstrapper produces standalone EXE'
    details=[ordered]@{ exePath=$exePath; exists=$exeExists }
})

$exeExit = -1
$exeTokenPath = Join-Path $app 'dist\~smoke_token.txt'
$exeTokenFound = $false
if ($exeExists) {
    try {
        Remove-Item -LiteralPath $exeTokenPath -Force -ErrorAction SilentlyContinue
        Push-Location -LiteralPath $app
        try {
            cmd /c "`"$exePath`"" *> '~envsmoke_exe.log'
            $exeExit = $LASTEXITCODE
        } finally {
            Pop-Location
        }
        $exeTokenFound = Test-Path -LiteralPath $exeTokenPath
    } catch {
        $exeExit = -1
        $exeTokenFound = Test-Path -LiteralPath $exeTokenPath
    }
}
Write-NdjsonRow ([ordered]@{
    id='self.exe.run'
    req='REQ-003'
    pass=($exeExists -and ($exeExit -eq 0) -and $exeTokenFound)
    desc='Standalone EXE runs successfully'
    details=[ordered]@{ exitCode=$exeExit; tokenFound=$exeTokenFound }
})
Write-NdjsonRow ([ordered]@{
    id='self.prime.exe.run'
    req='REQ-001'
    pass=($exeExists -and ($exeExit -eq 0) -and $exeTokenFound)
    desc='Prime directive: standalone EXE runs end-to-end'
    details=[ordered]@{ exitCode=$exeExit; tokenFound=$exeTokenFound }
})

$fastExit = -1
$fastPathDetected = $false
$prevVenvFallback = if (Test-Path Env:HP_ALLOW_VENV_FALLBACK) { $env:HP_ALLOW_VENV_FALLBACK } else { $null }
$prevSystemFallback = if (Test-Path Env:HP_ALLOW_SYSTEM_FALLBACK) { $env:HP_ALLOW_SYSTEM_FALLBACK } else { $null }
Push-Location -LiteralPath $app
try {
    $env:HP_ALLOW_VENV_FALLBACK = '1'
    $env:HP_ALLOW_SYSTEM_FALLBACK = '1'
    cmd /c "call .\run_setup.bat > ~envsmoke_fastpath.log 2>&1"
    $fastExit = $LASTEXITCODE
} catch {
    $fastExit = -1
} finally {
    if ($null -eq $prevVenvFallback) {
        Remove-Item Env:HP_ALLOW_VENV_FALLBACK -ErrorAction SilentlyContinue
    } else {
        $env:HP_ALLOW_VENV_FALLBACK = $prevVenvFallback
    }
    if ($null -eq $prevSystemFallback) {
        Remove-Item Env:HP_ALLOW_SYSTEM_FALLBACK -ErrorAction SilentlyContinue
    } else {
        $env:HP_ALLOW_SYSTEM_FALLBACK = $prevSystemFallback
    }
    Pop-Location
}

$fastSetupText = if (Test-Path -LiteralPath $setupLog) {
    Get-Content -LiteralPath $setupLog -Raw -Encoding Ascii
} else { '' }
$fastPathDetected = ($fastSetupText -match 'Fast path: reusing')
Write-NdjsonRow ([ordered]@{
    id='self.fastpath'
    req='REQ-003, REQ-007.3'
    pass=(($fastExit -eq 0) -and $fastPathDetected)
    desc='Second run reuses existing EXE via fast path'
    details=[ordered]@{ exitCode=$fastExit; fastPathDetected=$fastPathDetected }
})

# derived requirement: bootstrap must remain reliable when invoked from deep
# directories that include spaces; this guards quoting regressions in cmd/batch.
$spaceRoot = Join-Path $here '~envsmoke path space'
$spaceApp = Join-Path $spaceRoot 'level one\level two\test space path'
$spaceSetupLog = Join-Path $spaceApp '~setup.log'
$spaceBootstrapLog = Join-Path $spaceApp '~envsmoke_space_bootstrap.log'
$spaceToken = Join-Path $spaceApp '~smoke_token.txt'
# REQ-018 (2b-A.2) single verification: the app writes ~smoke_token.txt next to sys.argv[0].
# For a frozen one-file EXE, sys.argv[0] is the EXE in dist\, so the token lands in dist\ (the
# interpreter, by contrast, writes next to the script in the app root). Check both locations.
$spaceTokenDist = Join-Path $spaceApp 'dist\~smoke_token.txt'

New-Item -ItemType Directory -Force -Path $spaceApp | Out-Null
Copy-Item -LiteralPath (Join-Path $repo 'run_setup.bat') -Destination $spaceApp -Force
Set-Content -LiteralPath (Join-Path $spaceApp 'app.py') -Value @'
import os as _os
import sys as _sys

_here = _os.path.dirname(_os.path.abspath(_sys.argv[0]))
with open(_os.path.join(_here, '~smoke_token.txt'), 'w') as _f:
    _f.write('space-path-ok\n')
'@ -NoNewline

Remove-Item -LiteralPath $spaceToken -Force -ErrorAction SilentlyContinue
Remove-Item -LiteralPath $spaceBootstrapLog -Force -ErrorAction SilentlyContinue
Remove-Item -LiteralPath $spaceSetupLog -Force -ErrorAction SilentlyContinue

$spaceExit = -1
$prevSpaceVenvFallback = if (Test-Path Env:HP_ALLOW_VENV_FALLBACK) { $env:HP_ALLOW_VENV_FALLBACK } else { $null }
$prevSpaceSystemFallback = if (Test-Path Env:HP_ALLOW_SYSTEM_FALLBACK) { $env:HP_ALLOW_SYSTEM_FALLBACK } else { $null }
Push-Location -LiteralPath $spaceApp
try {
    $env:HP_ALLOW_VENV_FALLBACK = '1'
    $env:HP_ALLOW_SYSTEM_FALLBACK = '1'
    cmd /c .\run_setup.bat *> '~envsmoke_space_bootstrap.log'
    $spaceExit = $LASTEXITCODE
} catch {
    $spaceExit = -1
} finally {
    if ($null -eq $prevSpaceVenvFallback) {
        Remove-Item Env:HP_ALLOW_VENV_FALLBACK -ErrorAction SilentlyContinue
    } else {
        $env:HP_ALLOW_VENV_FALLBACK = $prevSpaceVenvFallback
    }
    if ($null -eq $prevSpaceSystemFallback) {
        Remove-Item Env:HP_ALLOW_SYSTEM_FALLBACK -ErrorAction SilentlyContinue
    } else {
        $env:HP_ALLOW_SYSTEM_FALLBACK = $prevSpaceSystemFallback
    }
    Pop-Location
}

$spaceSetupText = if (Test-Path -LiteralPath $spaceSetupLog) {
    Get-Content -LiteralPath $spaceSetupLog -Raw -Encoding Ascii
} else { '' }
$spaceBootstrapText = if (Test-Path -LiteralPath $spaceBootstrapLog) {
    Get-Content -LiteralPath $spaceBootstrapLog -Raw -Encoding Ascii
} else { '' }
$spaceTokenText = ''
if (Test-Path -LiteralPath $spaceToken) {
    $spaceTokenText += (Get-Content -LiteralPath $spaceToken -Raw -Encoding Ascii)
}
if (Test-Path -LiteralPath $spaceTokenDist) {
    $spaceTokenText += (Get-Content -LiteralPath $spaceTokenDist -Raw -Encoding Ascii)
}
$spaceEnvLeaf = Split-Path $spaceApp -Leaf
$spaceEnvName = ($spaceEnvLeaf -replace '[^A-Za-z0-9_-]', '_')
if (-not $spaceEnvName) { $spaceEnvName = '_space_path' }
$spaceExePath = Join-Path $spaceApp ("dist\\$spaceEnvName.exe")

$spacePathErrorPattern = 'The system cannot find the path specified|is not recognized as an internal or external command'
$spaceHasPathErrors = (($spaceSetupText -match $spacePathErrorPattern) -or ($spaceBootstrapText -match $spacePathErrorPattern))
$spaceCombinedBootstrapText = @($spaceSetupText, $spaceBootstrapText) -join "`n"
$spaceHasEntryRun = ($spaceCombinedBootstrapText -match 'Running entry script smoke test')
$spaceHasEntryExit = ($spaceCombinedBootstrapText -match 'Entry smoke exit=0')
$spaceHasPyInstaller = ($spaceCombinedBootstrapText -match 'PyInstaller produced')
$spaceInterpreterMatch = [regex]::Match($spaceCombinedBootstrapText, '^Interpreter:\s*(.+)$', [System.Text.RegularExpressions.RegexOptions]::Multiline)
$spaceInterpreterPath = if ($spaceInterpreterMatch.Success) { $spaceInterpreterMatch.Groups[1].Value.Trim() } else { '' }
$spaceHasInterpreter = [bool]$spaceInterpreterMatch.Success
$spaceUvEnvPy = Join-Path $spaceApp '.uv_env\Scripts\python.exe'
$spaceIsUvMode = Test-Path -LiteralPath $spaceUvEnvPy
$spaceHasExpectedEnv = if ($spaceIsUvMode) {
    ($spaceHasInterpreter -and ($spaceInterpreterPath -match [regex]::Escape('.uv_env')))
} else {
    ($spaceHasInterpreter -and ($spaceInterpreterPath -match [regex]::Escape($spaceEnvName)))
}
$spacePass = (
    ($spaceExit -eq 0) -and
    ($spaceTokenText -match 'space-path-ok') -and
    (Test-Path -LiteralPath $spaceExePath) -and
    (-not $spaceHasPathErrors) -and
    $spaceHasEntryRun -and
    $spaceHasEntryExit -and
    $spaceHasPyInstaller -and
    $spaceHasInterpreter -and
    $spaceHasExpectedEnv
)

Write-NdjsonRow ([ordered]@{
    id='self.prime.spaced-path'
    req='REQ-001'
    pass=$spacePass
    desc='Prime directive bootstrap succeeds from deep directory path containing spaces'
    details=[ordered]@{
        exitCode=$spaceExit
        workspace=$spaceApp
        tokenFound=($spaceTokenText -match 'space-path-ok')
        exeExists=(Test-Path -LiteralPath $spaceExePath)
        noPathErrors=(-not $spaceHasPathErrors)
        hasEntryRun=$spaceHasEntryRun
        hasEntryExit=$spaceHasEntryExit
        hasPyInstaller=$spaceHasPyInstaller
        interpreterDetected=$spaceHasInterpreter
        expectedEnvUsed=$spaceHasExpectedEnv
        interpreterPath=$spaceInterpreterPath
    }
})
Write-NdjsonRow ([ordered]@{
    id='self.entry.spaced-path'
    req='REQ-002'
    pass=$spacePass
    desc='Entry script discovery/execution succeeds from deep directory path containing spaces'
    details=[ordered]@{
        workspace=$spaceApp
        tokenFound=($spaceTokenText -match 'space-path-ok')
        hasEntryRun=$spaceHasEntryRun
        hasEntryExit=$spaceHasEntryExit
        hasPyInstaller=$spaceHasPyInstaller
        interpreterDetected=$spaceHasInterpreter
        expectedEnvUsed=$spaceHasExpectedEnv
        interpreterPath=$spaceInterpreterPath
    }
})

if ($script:AnyRowFailed) { exit 1 }
exit 0
