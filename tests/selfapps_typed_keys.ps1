# ASCII only
# selfapps_typed_keys.ps1 - README REQ-018.42, REQ-018.44 to REQ-018.48, REQ-018.52, REQ-018.66 and REQ-021.20: a key pressed while the
# program ran, or while setup worked, cannot answer a question that follows.
#
# A person who presses keys while their program runs leaves them in the console's input buffer, and the next "set /p" reads them:
# a stray "y" and Enter answers the question before it is seen. Seven questions follow a run of the program: the last-chance
# offer (REQ-018.42), the "run again via the interpreter" checkpoint (REQ-018.44), "did the window open and work" (REQ-018.45),
# "did it work anyway" after an error under Miniconda (REQ-018.52), the optimized build (REQ-018.46), the install of a missing
# package (REQ-018.47) and the repair of the EXE (REQ-018.48). The last two are timed "choice" questions; their later answer is "y", so that a run that takes it also shows that typed keys
# reach choice. choice.exe discards the pending keys itself, so those two blocks have no flush line of their own; their rows
# hold the behavior. Two more "set /p" questions are asked outside that: the package-folder question before the build
# (REQ-021.20) and the question about another Python at the end of a run (REQ-018.66).
# A redirected input (a pipe or a file) is not a person at a keyboard, so nothing may be discarded or read from it.
#
# How a key is typed. The script starts each driver with a new hidden console window of its own, whose standard input is that
# console's input buffer. A small helper writes key events into that buffer with WriteConsoleInputW, which is what a keyboard
# does: once from inside the driver, before the question (the stray keys, as if pressed while the program ran), and once from
# outside after the question has been on screen for six seconds (the person's own answer, helper attached with AttachConsole).
# A question that is still waiting after six seconds was not answered by the stray keys; it must then take the later answer.
#
# Each question row also runs the same block with standard input redirected from a file: the answer in the file must be taken,
# which shows that the flush reads nothing from a redirected input.
#
# The seven "set /p" questions also run once "early": a helper that watches the console log types the non-default answer the moment
# the question's last heading line is shown, as a person who reads fast does. The answer must be taken: the keys pressed before the
# question was asked are discarded, the ones pressed after it is shown are not. The last-chance row also runs "rerun": R is
# typed early, the program that runs again presses a stray C, and W typed the moment the question is asked again must be taken.
# A lost answer leaves the question waiting; the script then presses Enter so that the run ends with the default and is judged.
#
# The control row types into two bare "set /p" lines with no flush: the first must take the stray keys and the second the later
# answer; a third run types early into one bare "set /p". It shows that typed keys reach a question at all, so a question row
# cannot pass because nothing was ever typed. A red control turns every question row red.
#
# Each block is cut out of run_setup.bat from its label up to the next label this script names (the technique of
# selfapps_choice_cancel.ps1), so the real lines run; the subroutines they call are replaced by stubs that only record.
#
# derived requirement: ids and tags stay literal at each Write-NdjsonRow call site (tools/check_ndjson_registry.py and the
# requirement-trace tests scan text, not PowerShell), and the judging function takes plain values and returns a list of problems
# (tests/test_typed_keys.py runs it through a real pwsh on synthetic runs).
#
# Lane: contract-uv (the lane with the most wall-clock headroom). Gating from its first run (AGENTS.md, "New tests gate
# immediately"). Twenty-eight short driver runs.
# Emits: self.typedkeys.control, self.typedkeys.checkpoint, self.typedkeys.window, self.typedkeys.conda,
# self.typedkeys.lastchance,
# self.typedkeys.optbuild, self.typedkeys.runtimeinstall, self.typedkeys.repair, self.typedkeys.package, self.typedkeys.pyswitch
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

# Used when all the rows share one outcome (a skip, or an input that is missing); the real emissions below are literal too.
function Write-AllRows {
    param([bool]$Pass, [string]$Desc, [hashtable]$Details)
    Write-NdjsonRow ([ordered]@{ id = 'self.typedkeys.control'; req = 'N/A'; pass = $Pass; desc = $Desc; details = $Details })
    Write-NdjsonRow ([ordered]@{ id = 'self.typedkeys.checkpoint'; req = 'REQ-018.44'; pass = $Pass; desc = $Desc; details = $Details })
    Write-NdjsonRow ([ordered]@{ id = 'self.typedkeys.window'; req = 'REQ-018.45'; pass = $Pass; desc = $Desc; details = $Details })
    Write-NdjsonRow ([ordered]@{ id = 'self.typedkeys.conda'; req = 'REQ-018.52'; pass = $Pass; desc = $Desc; details = $Details })
    Write-NdjsonRow ([ordered]@{ id = 'self.typedkeys.lastchance'; req = 'REQ-018.42'; pass = $Pass; desc = $Desc; details = $Details })
    Write-NdjsonRow ([ordered]@{ id = 'self.typedkeys.optbuild'; req = 'REQ-018.46'; pass = $Pass; desc = $Desc; details = $Details })
    Write-NdjsonRow ([ordered]@{ id = 'self.typedkeys.runtimeinstall'; req = 'REQ-018.47'; pass = $Pass; desc = $Desc; details = $Details })
    Write-NdjsonRow ([ordered]@{ id = 'self.typedkeys.repair'; req = 'REQ-018.48'; pass = $Pass; desc = $Desc; details = $Details })
    Write-NdjsonRow ([ordered]@{ id = 'self.typedkeys.package'; req = 'REQ-021.20'; pass = $Pass; desc = $Desc; details = $Details })
    Write-NdjsonRow ([ordered]@{ id = 'self.typedkeys.pyswitch'; req = 'REQ-018.66'; pass = $Pass; desc = $Desc; details = $Details })
}

if ([System.Environment]::OSVersion.Platform -ne [System.PlatformID]::Win32NT) {
    Write-AllRows -Pass $true -Desc 'Keys typed before a question (skipped on non-Windows)' -Details ([ordered]@{ skip = $true; reason = 'non-windows-host' })
    exit 0
}
$batchPath = Join-Path $repo 'run_setup.bat'
if (-not (Test-Path $batchPath)) {
    Write-AllRows -Pass $false -Desc 'Keys typed before a question: run_setup.bat not found' -Details ([ordered]@{ error = 'run_setup.bat not found at ' + $batchPath })
    exit 1
}

# ---------------------------------------------------------------------------------------------------------------------
# the judging function: plain values in, a list of sentences out; nothing when the run shows what the row expects
# ---------------------------------------------------------------------------------------------------------------------
function Get-TypedKeysProblems {
    param([string]$Label, [string]$Mode, [string]$StrayResult, [bool]$PromptSeen, [bool]$AnsweredEarly, [string]$LateResult,
          [bool]$Finished, [string]$Evidence, [string]$Expect, [string]$Forbid)
    $out = New-Object System.Collections.ArrayList
    $tag = "${Label} (${Mode})"
    if ($Mode -eq 'console') {
        if ($StrayResult -notmatch '^TYPED written=[1-9]') { [void]$out.Add("${tag}: the keys pressed before the question were not typed into the console") }
        if (-not $PromptSeen) { [void]$out.Add("${tag}: the question was never shown") }
        if ($AnsweredEarly) {
            [void]$out.Add("${tag}: a key typed before the question answered it")
        } elseif ($PromptSeen -and $LateResult -notmatch '^TYPED written=[1-9]') {
            [void]$out.Add("${tag}: the answer typed after the question was not typed into the console")
        }
    }
    if ($Mode -eq 'early' -or $Mode -eq 'rerun') {
        $typed = [regex]::Matches($LateResult, '(?m)^TYPED written=[1-9]').Count
        $want = 1
        if ($Mode -eq 'rerun') { $want = 2 }
        if (-not $PromptSeen) {
            [void]$out.Add("${tag}: the question was never shown")
        } elseif ($typed -ne $want) {
            [void]$out.Add("${tag}: ${typed} of ${want} answer(s) were typed the moment the question was shown")
        }
        if ($Mode -eq 'rerun' -and $StrayResult -notmatch '^TYPED written=[1-9]') {
            [void]$out.Add("${tag}: the keys pressed while the program ran again were not typed into the console")
        }
    }
    if (-not $Finished) { [void]$out.Add("${tag}: the run did not finish") }
    $seen = [regex]::Matches($Evidence, $Expect).Count
    if ($seen -ne 1) { [void]$out.Add("${tag}: the expected line was seen ${seen} time(s), expected 1: ${Expect}") }
    if ($Forbid -and $Evidence -match $Forbid) { [void]$out.Add("${tag}: a line that must not appear was seen: ${Forbid}") }
    return $out.ToArray()
}

# ---------------------------------------------------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------------------------------------------------
$evidencePath = Join-Path $here '~typed_keys_evidence.txt'
Set-Content -LiteralPath $evidencePath -Value 'selfapps_typed_keys.ps1 evidence (printable ASCII only)' -Encoding Ascii
$work = Join-Path $here '~typed_keys'
if (Test-Path -LiteralPath $work) { Remove-Item -LiteralPath $work -Recurse -Force -ErrorAction SilentlyContinue }
New-Item -ItemType Directory -Path $work -Force | Out-Null

function Add-Evidence {
    param([string]$Title, [string]$Text)
    $keep = New-Object System.Collections.ArrayList
    foreach ($l in ($Text -split "`r?`n")) {
        $clean = ($l -replace '[^\x20-\x7E]', '?')
        if ($clean.Length -gt 220) { $clean = $clean.Substring(0, 220) }
        [void]$keep.Add($clean)
        if ($keep.Count -ge 60) { break }
    }
    Add-Content -LiteralPath $evidencePath -Value @('', ('=== ' + $Title + ' ==='), $keep.ToArray()) -Encoding Ascii
}

function Write-CrLf {
    param([string]$Path, [string[]]$Lines)
    [System.IO.File]::WriteAllText($Path, (($Lines -join "`r`n") + "`r`n"), [System.Text.Encoding]::ASCII)
}

# Reads a file another process may still be writing.
function Read-Shared {
    param([string]$Path)
    if (-not (Test-Path -LiteralPath $Path)) { return '' }
    try {
        $fs = [System.IO.File]::Open($Path, [System.IO.FileMode]::Open, [System.IO.FileAccess]::Read, [System.IO.FileShare]::ReadWrite)
        try {
            $sr = New-Object System.IO.StreamReader($fs)
            return [string]$sr.ReadToEnd()
        } finally { $fs.Dispose() }
    } catch { return '' }
}

# The key typist. With no target pid it types into the console it was started in; with one it first attaches to that console.
# CONIN$ names the console's input buffer whatever the process's standard handles are.
$typist = Join-Path $work 'typekeys.ps1'
Write-CrLf $typist (@'
param([int]$TargetPid = 0, [string]$Text = '', [string]$ResultPath = '', [string]$WatchPath = '', [string]$TriggerPath = '', [string]$ReadyPath = '')
$line = 'TYPED failed'
try {
    Add-Type -TypeDefinition @"
using System;
using System.Runtime.InteropServices;
public static class HpKeys {
    [StructLayout(LayoutKind.Explicit)]
    public struct Rec {
        [FieldOffset(0)] public ushort EventType;
        [FieldOffset(4)] public int KeyDown;
        [FieldOffset(8)] public ushort Repeat;
        [FieldOffset(10)] public ushort VirtualKey;
        [FieldOffset(12)] public ushort ScanCode;
        [FieldOffset(14)] public ushort Char;
        [FieldOffset(16)] public uint Control;
    }
    [DllImport("kernel32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
    static extern IntPtr CreateFileW(string name, uint access, uint share, IntPtr security, uint disposition, uint flags, IntPtr template);
    [DllImport("kernel32.dll", SetLastError = true)]
    static extern bool WriteConsoleInputW(IntPtr handle, Rec[] buffer, uint length, out uint written);
    [DllImport("kernel32.dll", SetLastError = true)] public static extern bool FreeConsole();
    [DllImport("kernel32.dll", SetLastError = true)] public static extern bool AttachConsole(uint pid);
    [DllImport("kernel32.dll")] static extern bool CloseHandle(IntPtr handle);
    public static int Type(string text) {
        IntPtr h = CreateFileW("CONIN$", 0xC0000000u, 3u, IntPtr.Zero, 3u, 0u, IntPtr.Zero);
        if (h == new IntPtr(-1)) return -Marshal.GetLastWin32Error();
        Rec[] recs = new Rec[text.Length * 2];
        for (int i = 0; i < text.Length; i++) {
            char c = text[i];
            for (int up = 0; up < 2; up++) {
                Rec r = new Rec();
                r.EventType = 1;
                r.KeyDown = up == 0 ? 1 : 0;
                r.Repeat = 1;
                r.VirtualKey = c == '\r' ? (ushort)13 : (ushort)char.ToUpperInvariant(c);
                r.Char = c;
                recs[i * 2 + up] = r;
            }
        }
        uint written;
        bool ok = WriteConsoleInputW(h, recs, (uint)recs.Length, out written);
        int error = Marshal.GetLastWin32Error();
        CloseHandle(h);
        return ok ? (int)written : -error;
    }
}
"@
    if ($TargetPid -gt 0) {
        [void][HpKeys]::FreeConsole()
        if (-not [HpKeys]::AttachConsole([uint32]$TargetPid)) { throw ('AttachConsole failed ' + [Runtime.InteropServices.Marshal]::GetLastWin32Error()) }
    }
    if ($ReadyPath) { [System.IO.File]::WriteAllText($ReadyPath, 'ready') }
    if ($WatchPath) {
        # type the moment the question's last heading line is shown, before a "set /p" that follows it can read
        $trigger = [System.IO.File]::ReadAllText($TriggerPath).Trim()
        $stop = Join-Path (Split-Path -Parent $WatchPath) '~stop.txt'
        $deadline = (Get-Date).AddSeconds(90)
        $seen = $false
        while ((Get-Date) -lt $deadline -and -not (Test-Path -LiteralPath $stop)) {
            try {
                $fs = [System.IO.File]::Open($WatchPath, 'Open', 'Read', 'ReadWrite')
                try { $seen = (New-Object System.IO.StreamReader($fs)).ReadToEnd().Contains($trigger) } finally { $fs.Dispose() }
            } catch { $seen = $false }
            if ($seen) { break }
            Start-Sleep -Milliseconds 5
        }
        if (-not $seen) { throw 'the question was never shown' }
    }
    $n = [HpKeys]::Type($Text + "`r")
    $line = 'TYPED written=' + $n
} catch {
    $line = 'TYPED failed ' + $_.Exception.Message
}
[System.IO.File]::WriteAllText($ResultPath, $line)
'@ -split "`r?`n")

$batLines = [System.IO.File]::ReadAllLines($batchPath)

# Lines from the line that is exactly StartLabel up to, not including, the line that is exactly EndLabel.
function Get-BatBlock {
    param([string]$StartLabel, [string]$EndLabel)
    $start = -1
    for ($i = 0; $i -lt $batLines.Length; $i++) {
        if ($batLines[$i].Trim() -eq $StartLabel) { $start = $i; break }
    }
    if ($start -lt 0) { return $null }
    for ($j = $start + 1; $j -lt $batLines.Length; $j++) {
        if ($batLines[$j].Trim() -eq $EndLabel) { return $batLines[$start..($j - 1)] }
    }
    return $null
}

# The runtime-install question is only reached with an interpreter that can map the missing module to a package name.
function Find-RunnerPython {
    foreach ($name in @('python', 'python3')) {
        $c = Get-Command $name -ErrorAction SilentlyContinue | Select-Object -First 1
        if ($c -and $c.Source) {
            & $c.Source -c 'import sys; sys.exit(0)' 2>$null
            if ($LASTEXITCODE -eq 0) { return [string]$c.Source }
        }
    }
    return ''
}
$runnerPython = Find-RunnerPython
$scanHelper = Join-Path $repo 'tools\runtime_module_scan.py'

# ---------------------------------------------------------------------------------------------------------------------
# what is asked
# ---------------------------------------------------------------------------------------------------------------------
# Start and End are the labels the block is cut between; Setup sets every variable the block reads (a variable inherited from
# the runner could answer for it); Call runs the block; Stubs replace the subroutines the block calls. Stray is what is typed
# before the question and Late what is typed once it has been on screen for six seconds; Redirected is the line the
# redirected-input run reads from its file. Early is the non-default answer typed the moment the line Trigger is shown.
# tests/test_typed_keys.py pins every text to run_setup.bat.
$logStub = @(':log', 'setlocal', 'set "MSG=%~1"', '>>"%LOG%" echo %MSG%', 'endlocal', 'exit /b 0')
$probeStub = @(':run_failfast_probe', '>>"%LEDGER%" echo PROBE %~1', 'exit /b 0')
$lcOwn = @(':lc_last_line', 'set "HP_LC_HAVE_LINE="', 'exit /b 0', ':lc_row', '>>"%LEDGER%" echo LCROW %HP_LC_STATE%', 'exit /b 0',
           ':provider_memory_note_pass', 'exit /b 0')
$lcStubs = $lcOwn + $probeStub
# the program run again after R: it presses a stray C while it runs, typed by the typist from inside the stub
$rerunStubs = $lcOwn + @(':run_failfast_probe',
    'powershell -NoProfile -ExecutionPolicy Bypass -File "%HP_TK_DIR%..\typekeys.ps1" -Text c -ResultPath "%HP_TK_DIR%~stray.txt" <nul >nul 2>&1',
    '>>"%LEDGER%" echo PROBE %~1', 'set "HP_SMOKE_RC=7"', 'exit /b 0')
$lcClear = @('set "HP_FASTPATH_USED="', 'set "HP_CASCADE_APPROVED="', 'set "HP_RTI_OFFERED="', 'set "HP_LC_CKPT_RC="',
             'set "HP_TEST_LASTCHANCE_ANSWER="', 'set "HP_TEST_FORCE_INTERACTIVE_LASTCHANCE="', 'set "HP_TEST_WINDOWOK_ANSWER="',
             'set "HP_TEST_FORCE_INTERACTIVE_WINDOWOK="', 'set "HP_TEST_CONDAOK_ANSWER="',
             'set "HP_TEST_FORCE_INTERACTIVE_CONDAOK="', 'set "HP_LC_CHOICE="', 'set "HP_LC_RAW="')
$questions = @{
    control = [pscustomobject]@{
        Start = ''; End = ''; Prompt = 'Second control question:'; Stray = 'y'; Late = 'z'; Redirected = ''
        Early = 'y'; Trigger = 'Control heading of the early run'
        EarlyCall = @('echo *** Control heading of the early run ***', 'ping -n 3 127.0.0.1 <nul >nul',
                      'set /p "HP_TK_X=  Control question: "', '>>"%LEDGER%" echo CONTROL=[%HP_TK_X%]')
        Setup = @('set "HP_TK_X="', 'set "HP_TK_Z="')
        Call = @('set /p "HP_TK_X=  Control question: "', '>>"%LEDGER%" echo CONTROL=[%HP_TK_X%]',
                 'set /p "HP_TK_Z=  Second control question: "', '>>"%LEDGER%" echo CONTROL2=[%HP_TK_Z%]')
        Stubs = @()
    }
    checkpoint = [pscustomobject]@{
        Start = ':run_postexec_checkpoint'; End = ':offer_optimized_build'; Prompt = 'Run again via the interpreter now? [Y/N]'
        Stray = 'y'; Late = 'n'; Redirected = 'y'
        Early = 'y'; Trigger = 'A second run repeats whatever your program does'
        Setup = @('set "HP_TEST_CHECKPOINT_ANSWER="', 'set "HP_CHECKPOINT_RAW="')
        Call = @('call :run_postexec_checkpoint interpreter')
        Stubs = $probeStub
    }
    window = [pscustomobject]@{
        Start = ':last_chance_offer'; End = ':lc_last_line'; Prompt = 'Your answer, Y or N [N]:'; Stray = 'y'; Late = 'n'; Redirected = 'y'
        Early = 'y'; Trigger = 'Did it open and work? [y/N]'
        Setup = $lcClear + @('set "HP_LC_EXIT=-1"', 'set "HP_LC_SITE=exe"', 'set "HP_ENV_MODE=conda"', 'set "HP_CASCADE_TRIED_UV=1"',
                             'set "HP_EXE_KILLED_SILENT=1"')
        Call = @('call :last_chance_offer')
        Stubs = $lcStubs
    }
    conda = [pscustomobject]@{
        Start = ':last_chance_offer'; End = ':lc_last_line'; Prompt = 'Your answer, Y or N [N]:'; Stray = 'y'; Late = 'n'; Redirected = 'y'
        Early = 'y'; Trigger = 'Did it work anyway? If yes, later setups start with Miniconda.'
        Setup = $lcClear + @('set "HP_LC_EXIT=1"', 'set "HP_LC_SITE=exe"', 'set "HP_ENV_MODE=conda"', 'set "HP_CASCADE_TRIED_UV=1"',
                             'set "HP_BOOTSTRAP_STATE=ok"', 'set "HP_EXE_KILLED_SILENT="')
        Call = @('call :last_chance_offer')
        Stubs = $lcStubs
    }
    lastchance = [pscustomobject]@{
        Start = ':last_chance_offer'; End = ':lc_last_line'; Prompt = 'Your choice, W or R or C or N [N]:'; Stray = 'w'; Late = 'n'; Redirected = 'w'
        Early = 'w'; Trigger = "[N] It didn't work, or I'm not sure. This is the default."
        Setup = $lcClear + @('set "HP_LC_EXIT=1"', 'set "HP_LC_SITE=exe"', 'set "HP_ENV_MODE=uv"', 'set "HP_CASCADE_TRIED_UV="',
                             'set "HP_EXE_KILLED_SILENT="')
        Call = @('call :last_chance_offer')
        Stubs = $lcStubs
    }
    optbuild = [pscustomobject]@{
        Start = ':offer_optimized_build'; End = ':optbuild_build'; Prompt = 'Build the optimized version now? [Y/N]'
        Stray = 'y'; Late = 'n'; Redirected = 'y'
        Early = 'y'; Trigger = 'Building it starts your program once more for up to 30 seconds'
        Setup = @('set "HP_TEST_OPTBUILD_ANSWER="', 'set "HP_OPTBUILD_RAW="', 'set "HP_BUILDER=auto"',
                  'set "HP_NUITKA_FALLBACK_USED="', 'set "HP_EXE_EXIT=0"')
        Call = @('call :offer_optimized_build')
        Stubs = @(':optbuild_build', '>>"%LEDGER%" echo OPTBUILD', 'exit /b 0')
    }
    runtimeinstall = [pscustomobject]@{
        Start = ':runtime_install_offer'; End = ':rti_accepted'; Prompt = 'Install and check? [Y/N'
        Stray = 'y'; Late = 'y'; Redirected = 'y'
        Setup = @('set "HP_TEST_RTM_ANSWER="', 'set "HP_RTI_OFFERED="', 'set "HP_RTI_VERIFYING="', 'set "HP_NUITKA_FALLBACK_USED="',
                  'set "HP_RTM_FOUND=1"', 'set "HP_ENV_MODE=uv"', ('set "HP_PY=' + $runnerPython + '"'),
                  '>"~runtime_missing_modules.txt" echo xlsxwriter')
        Call = @('call :runtime_install_offer interpreter')
        Stubs = @(':rti_accepted', '>>"%LEDGER%" echo ACCEPTED', 'exit /b 0', ':rti_cleanup', 'exit /b 0',
                  ':rti_row', '>>"%LEDGER%" echo ROW %~1', 'exit /b 0',
                  ':emit_from_base64', ('copy /y "' + $scanHelper + '" "%~1" >nul 2>&1'), 'exit /b 0')
    }
    repair = [pscustomobject]@{
        Start = ':hidden_import_consent'; End = ':run_exe_smokerun'; Prompt = 'Start your program again to try the repair? [Y/N'
        Stray = 'y'; Late = 'y'; Redirected = 'y'
        Setup = @('set "HP_TEST_REPAIR_ANSWER="', 'set "HP_PVW_KNOWN_IDEMPOTENT="', 'set "HP_HIC_ANSWER="', 'set "HP_EXE_EXIT=1"')
        Call = @('call :hidden_import_consent')
        Stubs = @()
    }
    # The package-folder question (REQ-021.9) follows setup's own work, not a run. Its two helpers are the real ones, run by
    # the runner's python on a made-up package. The entry is a full path, so the driver never changes folder.
    package = [pscustomobject]@{
        Start = ':package_gate'; End = ':compute_collect_flags'; Prompt = 'Your choice, A or S or N [N]:'
        Stray = 's'; Late = 'n'; Redirected = 's'
        Early = 's'; Trigger = "None of these changes your package's own files."
        Files = @{ 'proj\mypkg\__init__.py' = @(''); 'proj\mypkg\helper.py' = @('VALUE = 1')
                   'proj\mypkg\cli.py' = @('from .helper import VALUE', '', '', 'def main():', '    print(VALUE)') }
        Setup = @('set "HP_TEST_PACKAGE_ANSWER="', 'set "HP_TEST_FORCE_INTERACTIVE_PACKAGE="',
                  ('set "HP_PY=' + $runnerPython + '"'), 'set "HP_ENTRY=%~dp0proj\mypkg\cli.py"')
        Call = @('call :package_gate')
        Stubs = @(':emit_from_base64',
                  ('if "%~1"=="~preflight_check.py" copy /y "' + (Join-Path $repo 'tools\preflight_check.py') + '" "%~1" >nul 2>&1'),
                  ('if "%~1"=="~package_gate.py" copy /y "' + (Join-Path $repo 'tools\package_gate.py') + '" "%~1" >nul 2>&1'),
                  'exit /b 0')
    }
    # The question about another Python (REQ-018.60) follows the run that named it. Its helper is the real one, run by the
    # runner's python on a made-up runtime.txt in the run's own folder.
    pyswitch = [pscustomobject]@{
        Start = ':python_switch_gate'; End = ':write_runtime_txt'; Prompt = 'Your choice, A or S or N [N]:'
        Stray = 's'; Late = 'n'; Redirected = 's'
        Early = 's'; Trigger = "None of these changes your program's own files."
        Files = @{ 'runtime.txt' = @('python-3.14') }
        Setup = @('set "HP_TEST_PYSWITCH_ANSWER="', 'set "HP_PYSW_TO=python-3.9"', 'set "HP_PYSW_SAID=python-3.9"',
                  'set "HP_PYSW_TRIED="', ('set "HP_PY=' + $runnerPython + '"'))
        Call = @('call :python_switch_gate')
        Stubs = @(':emit_from_base64', ('copy /y "' + (Join-Path $repo 'tools\python_switch.py') + '" "%~1" >nul 2>&1'), 'exit /b 0')
    }
}

# The watchers that type an answer the moment a question is shown; the block starts only once each is ready (at most a minute).
function Get-WatcherLines {
    param([string]$Dir, [object[]]$Answers)
    $lines = @()
    $i = 0
    foreach ($a in $Answers) {
        $i++
        Write-CrLf (Join-Path $Dir ('trigger' + $i + '.txt')) @($a.Trigger)
        $lines += ('start "" /b powershell -NoProfile -ExecutionPolicy Bypass -File "%HP_TK_DIR%..\typekeys.ps1" -Text ' + $a.Text +
                   ' -ResultPath "%HP_TK_DIR%' + $a.File + '" -WatchPath "%HP_TK_DIR%~console.log" -TriggerPath "%HP_TK_DIR%trigger' + $i +
                   '.txt" -ReadyPath "%HP_TK_DIR%ready' + $i + '.txt" <nul >nul 2>&1')
    }
    $lines += @('set "HP_TK_WAIT=0"', ':hp_tk_wait', 'set /a HP_TK_WAIT+=1', 'if %HP_TK_WAIT% GEQ 60 goto :hp_tk_go')
    for ($k = 1; $k -le $i; $k++) { $lines += ('if not exist "%HP_TK_DIR%ready' + $k + '.txt" goto :hp_tk_sleep') }
    $lines += @('goto :hp_tk_go', ':hp_tk_sleep', 'ping -n 2 127.0.0.1 <nul >nul', 'goto :hp_tk_wait', ':hp_tk_go')
    return $lines
}

# Writes the driver of one run and returns its folder; an empty string when the block is missing.
function New-RunFolder {
    param([string]$Key, [string]$Mode)
    $q = $questions[$Key]
    $block = @()
    if ($q.Start) {
        $block = Get-BatBlock $q.Start $q.End
        if ($null -eq $block) { return '' }
    }
    $dir = Join-Path $work ($Key + '_' + $Mode)
    New-Item -ItemType Directory -Path $dir -Force | Out-Null
    if ($q.PSObject.Properties['Files']) {
        foreach ($rel in $q.Files.Keys) {
            $path = Join-Path $dir $rel
            New-Item -ItemType Directory -Path (Split-Path -Parent $path) -Force | Out-Null
            Write-CrLf $path $q.Files[$rel]
        }
    }
    $lines = @('@echo off', 'cd /d "%~dp0"', 'set "HP_TK_DIR=%~dp0"', 'set "HP_CI_LANE="', 'set "HP_NONINTERACTIVE="',
               'set "LOG=%~dp0~driver.log"', 'set "LEDGER=%~dp0~ledger.txt"', '>>"%LEDGER%" echo STARTED')
    if ($Mode -eq 'console') {
        $lines += ('powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0..\typekeys.ps1" -Text ' + $q.Stray + ' -ResultPath "%~dp0~stray.txt" <nul >nul 2>&1')
    }
    if ($Mode -eq 'early') {
        $lines += Get-WatcherLines -Dir $dir -Answers @([pscustomobject]@{ Trigger = $q.Trigger; Text = $q.Early; File = '~late.txt' })
    }
    if ($Mode -eq 'rerun') {
        $lines += Get-WatcherLines -Dir $dir -Answers @([pscustomobject]@{ Trigger = $q.Trigger; Text = 'r'; File = '~late.txt' },
                                                        [pscustomobject]@{ Trigger = 'Choose from the list above.'; Text = 'w'; File = '~late2.txt' })
    }
    $lines += $q.Setup
    if ($Mode -eq 'early' -and $q.EarlyCall) { $lines += $q.EarlyCall } else { $lines += $q.Call }
    $lines += @('>>"%LEDGER%" echo DONE', 'exit /b 0')
    $lines += $logStub
    if ($Mode -eq 'rerun') { $lines += $rerunStubs } else { $lines += $q.Stubs }
    $lines += $block
    Write-CrLf (Join-Path $dir 'driver.cmd') $lines
    if ($Mode -ne 'redirected') {
        Write-CrLf (Join-Path $dir 'launch.cmd') @('@echo off', 'call driver.cmd > "~console.log" 2>&1')
    } else {
        Write-CrLf (Join-Path $dir 'answer.txt') @($q.Redirected)
        Write-CrLf (Join-Path $dir 'launch.cmd') @('@echo off', 'call driver.cmd < "answer.txt" > "~console.log" 2>&1')
    }
    return $dir
}

function Wait-Until {
    param([scriptblock]$Condition, [int]$Seconds)
    $deadline = (Get-Date).AddSeconds($Seconds)
    while ((Get-Date) -lt $deadline) {
        if (& $Condition) { return $true }
        Start-Sleep -Milliseconds 200
    }
    return [bool](& $Condition)
}

# One run of one question: the driver in a console of its own, the later answer typed once the question has been on screen for
# six seconds, and the program tree stopped if it has not ended by then plus a minute.
function Invoke-Run {
    param([string]$Key, [string]$Mode)
    $q = $questions[$Key]
    $run = [ordered]@{ stray = ''; promptSeen = $false; answeredEarly = $false; late = ''; finished = $false; enterNeeded = $false; seconds = 0; error = ''; evidence = '' }
    $started = Get-Date
    try {
        $dir = New-RunFolder -Key $Key -Mode $Mode
        if (-not $dir) { $run.error = 'block not found: ' + $q.Start; return $run }
        $consoleLog = Join-Path $dir '~console.log'
        $ledger = Join-Path $dir '~ledger.txt'
        $p = Start-Process -FilePath $env:ComSpec -ArgumentList @('/c', 'call launch.cmd') -WorkingDirectory $dir -WindowStyle Hidden -PassThru
        $null = $p.Handle
        if ($Mode -eq 'console') {
            $null = Wait-Until { $p.HasExited -or (Read-Shared $consoleLog).Contains($q.Prompt) } 120
            $run.promptSeen = (Read-Shared $consoleLog).Contains($q.Prompt)
            if ($run.promptSeen) {
                Start-Sleep -Seconds 6
                $run.answeredEarly = (Read-Shared $ledger) -match '(?m)^DONE'
                if (-not $run.answeredEarly) {
                    $lateResult = Join-Path $dir '~late.txt'
                    $typeArgs = @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', ('"' + $typist + '"'), '-TargetPid', [string]$p.Id,
                                  '-Text', $q.Late, '-ResultPath', ('"' + $lateResult + '"'))
                    $t = Start-Process -FilePath 'powershell.exe' -ArgumentList $typeArgs -WindowStyle Hidden -PassThru
                    $null = $t.Handle
                    if (-not $t.WaitForExit(60000)) { & taskkill.exe /F /T /PID $t.Id 2>&1 | Out-Null }
                    $run.late = Read-Shared $lateResult
                }
            }
        }
        if ($Mode -eq 'early' -or $Mode -eq 'rerun') {
            $firstAnswer = Join-Path $dir '~late.txt'
            $null = Wait-Until { $p.HasExited -or (Test-Path -LiteralPath $firstAnswer) } 150
            $run.promptSeen = (Read-Shared $consoleLog).Contains($q.Trigger)
            $null = Wait-Until { $p.HasExited -or (Read-Shared $ledger) -match '(?m)^DONE' } 30
            if (-not $p.HasExited -and -not ((Read-Shared $ledger) -match '(?m)^DONE')) {
                # the answer did not reach the question; Enter lets the run end with the default, which is then judged
                $run.enterNeeded = $true
                $enterArgs = @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', ('"' + $typist + '"'), '-TargetPid', [string]$p.Id,
                               '-ResultPath', ('"' + (Join-Path $dir '~enter.txt') + '"'))
                $t = Start-Process -FilePath 'powershell.exe' -ArgumentList $enterArgs -WindowStyle Hidden -PassThru
                $null = $t.Handle
                if (-not $t.WaitForExit(60000)) { & taskkill.exe /F /T /PID $t.Id 2>&1 | Out-Null }
            }
        }
        if (-not $p.WaitForExit(60000)) {
            & taskkill.exe /F /T /PID $p.Id 2>&1 | Out-Null
            $null = $p.WaitForExit(30000)
        }
        Set-Content -LiteralPath (Join-Path $dir '~stop.txt') -Value 'stop' -Encoding Ascii
        $run.stray = Read-Shared (Join-Path $dir '~stray.txt')
        if ($Mode -eq 'early' -or $Mode -eq 'rerun') {
            $run.late = (Read-Shared (Join-Path $dir '~late.txt')) + "`n" + (Read-Shared (Join-Path $dir '~late2.txt'))
        }
        $ledgerText = Read-Shared $ledger
        $run.finished = $ledgerText -match '(?m)^DONE'
        $run.evidence = $ledgerText + "`n" + (Read-Shared (Join-Path $dir '~driver.log'))
        Add-Evidence ($Key + ' ' + $Mode + ': ledger and log') $run.evidence
        Add-Evidence ($Key + ' ' + $Mode + ': console') (Read-Shared $consoleLog)
    } catch {
        $run.error = [string]$_.Exception.Message
    }
    $run.seconds = [int]((Get-Date) - $started).TotalSeconds
    Add-Evidence ($Key + ' ' + $Mode + ': values') ('stray=' + $run.stray + ' promptSeen=' + $run.promptSeen + ' answeredEarly=' + $run.answeredEarly + ' late=' + $run.late + ' finished=' + $run.finished + ' enterNeeded=' + $run.enterNeeded + ' seconds=' + $run.seconds + ' error=' + $run.error)
    return $run
}

function Get-RunProblems {
    param([string]$Label, [string]$Mode, [object]$Run, [string]$Expect, [string]$Forbid)
    $list = @(Get-TypedKeysProblems -Label $Label -Mode $Mode -StrayResult $Run.stray -PromptSeen $Run.promptSeen `
            -AnsweredEarly $Run.answeredEarly -LateResult $Run.late -Finished $Run.finished -Evidence $Run.evidence -Expect $Expect -Forbid $Forbid)
    if ($Run.error) { $list += ($Label + ' (' + $Mode + '): ' + $Run.error) }
    return $list
}

function Get-Summary {
    param([object]$Run)
    return [ordered]@{ stray = $Run.stray; promptSeen = $Run.promptSeen; answeredEarly = $Run.answeredEarly; late = $Run.late
                       finished = $Run.finished; enterNeeded = $Run.enterNeeded; seconds = $Run.seconds }
}

# The control runs first; its verdict is a part of every other row.
$controlRun = Invoke-Run -Key 'control' -Mode 'console'
$controlProblems = @(Get-RunProblems -Label 'control first question' -Mode 'console' -Run $controlRun -Expect '(?m)^CONTROL=\[y\]\s*$' -Forbid '')
$controlProblems += @(Get-RunProblems -Label 'control second question' -Mode 'console' -Run $controlRun -Expect '(?m)^CONTROL2=\[z\]\s*$' -Forbid '')
$controlEarly = Invoke-Run -Key 'control' -Mode 'early'
$controlProblems += @(Get-RunProblems -Label 'control early answer' -Mode 'early' -Run $controlEarly -Expect '(?m)^CONTROL=\[y\]\s*$' -Forbid '')
$controlNote = @()
if ($controlProblems.Count -gt 0) { $controlNote = @('the control run did not show that typed keys reach a question, so this verdict proves nothing') }

$cpConsole = Invoke-Run -Key 'checkpoint' -Mode 'console'
$cpRedirected = Invoke-Run -Key 'checkpoint' -Mode 'redirected'
$cpProblems = @(Get-RunProblems -Label 'checkpoint' -Mode 'console' -Run $cpConsole -Expect 'post-execution checkpoint \(interpreter\): declined' -Forbid 'accepted; running a second time')
$cpProblems += @(Get-RunProblems -Label 'checkpoint' -Mode 'redirected' -Run $cpRedirected -Expect 'accepted; running a second time' -Forbid 'declined \(run footprint')
$cpEarly = Invoke-Run -Key 'checkpoint' -Mode 'early'
$cpProblems += @(Get-RunProblems -Label 'checkpoint' -Mode 'early' -Run $cpEarly -Expect 'accepted; running a second time' -Forbid 'declined \(run footprint')
$cpProblems += $controlNote

$winConsole = Invoke-Run -Key 'window' -Mode 'console'
$winRedirected = Invoke-Run -Key 'window' -Mode 'redirected'
$winProblems = @(Get-RunProblems -Label 'window question' -Mode 'console' -Run $winConsole -Expect 'window not confirmed; keeping this build\.' -Forbid 'you said the window opened and worked')
$winProblems += @(Get-RunProblems -Label 'window question' -Mode 'redirected' -Run $winRedirected -Expect 'you said the window opened and worked' -Forbid 'window not confirmed')
$winEarly = Invoke-Run -Key 'window' -Mode 'early'
$winProblems += @(Get-RunProblems -Label 'window question' -Mode 'early' -Run $winEarly -Expect 'you said the window opened and worked' -Forbid 'window not confirmed')
$winProblems += $controlNote

$mcConsole = Invoke-Run -Key 'conda' -Mode 'console'
$mcRedirected = Invoke-Run -Key 'conda' -Mode 'redirected'
$mcProblems = @(Get-RunProblems -Label 'Miniconda question' -Mode 'console' -Run $mcConsole -Expect 'not confirmed under Miniconda; nothing is changed\.' -Forbid 'you said it worked under Miniconda')
$mcProblems += @(Get-RunProblems -Label 'Miniconda question' -Mode 'redirected' -Run $mcRedirected -Expect 'you said it worked under Miniconda' -Forbid 'not confirmed under Miniconda')
$mcEarly = Invoke-Run -Key 'conda' -Mode 'early'
$mcProblems += @(Get-RunProblems -Label 'Miniconda question' -Mode 'early' -Run $mcEarly -Expect 'you said it worked under Miniconda' -Forbid 'not confirmed under Miniconda')
$mcProblems += $controlNote

$lcConsole = Invoke-Run -Key 'lastchance' -Mode 'console'
$lcRedirected = Invoke-Run -Key 'lastchance' -Mode 'redirected'
$lcProblems = @(Get-RunProblems -Label 'last chance' -Mode 'console' -Run $lcConsole -Expect 'Last chance: neither; keeping this build\.' -Forbid 'you said it worked')
$lcProblems += @(Get-RunProblems -Label 'last chance' -Mode 'redirected' -Run $lcRedirected -Expect 'you said it worked; keeping this build' -Forbid 'neither; keeping this build')
$lcEarly = Invoke-Run -Key 'lastchance' -Mode 'early'
$lcProblems += @(Get-RunProblems -Label 'last chance' -Mode 'early' -Run $lcEarly -Expect 'you said it worked; keeping this build' -Forbid 'neither; keeping this build')
$lcRerun = Invoke-Run -Key 'lastchance' -Mode 'rerun'
$lcProblems += @(Get-RunProblems -Label 'last chance after R' -Mode 'rerun' -Run $lcRerun -Expect 'you said it worked; keeping this build' -Forbid 'neither; keeping this build|cascade approved')
$lcProblems += $controlNote

$obConsole = Invoke-Run -Key 'optbuild' -Mode 'console'
$obRedirected = Invoke-Run -Key 'optbuild' -Mode 'redirected'
$obProblems = @(Get-RunProblems -Label 'optimized build' -Mode 'console' -Run $obConsole -Expect 'Optimized build: declined\.' -Forbid 'Optimized build: accepted')
$obProblems += @(Get-RunProblems -Label 'optimized build' -Mode 'redirected' -Run $obRedirected -Expect 'Optimized build: accepted' -Forbid 'Optimized build: declined')
$obEarly = Invoke-Run -Key 'optbuild' -Mode 'early'
$obProblems += @(Get-RunProblems -Label 'optimized build' -Mode 'early' -Run $obEarly -Expect 'Optimized build: accepted' -Forbid 'Optimized build: declined')
$obProblems += $controlNote

$rtiConsole = Invoke-Run -Key 'runtimeinstall' -Mode 'console'
$rtiRedirected = Invoke-Run -Key 'runtimeinstall' -Mode 'redirected'
$rtiProblems = @(Get-RunProblems -Label 'runtime install' -Mode 'console' -Run $rtiConsole -Expect '(?m)^ACCEPTED' -Forbid 'Runtime install: declined')
$rtiProblems += @(Get-RunProblems -Label 'runtime install' -Mode 'redirected' -Run $rtiRedirected -Expect '(?m)^ACCEPTED' -Forbid 'Runtime install: declined')
if (-not $runnerPython) { $rtiProblems += 'runtime install: no python was found on this runner' }
$rtiProblems += $controlNote

$hicConsole = Invoke-Run -Key 'repair' -Mode 'console'
$hicRedirected = Invoke-Run -Key 'repair' -Mode 'redirected'
$hicProblems = @(Get-RunProblems -Label 'repair' -Mode 'console' -Run $hicConsole -Expect 'Repair loop: accepted\.' -Forbid 'Repair loop: declined')
$hicProblems += @(Get-RunProblems -Label 'repair' -Mode 'redirected' -Run $hicRedirected -Expect 'Repair loop: accepted\.' -Forbid 'Repair loop: declined')
$hicProblems += $controlNote

$pkConsole = Invoke-Run -Key 'package' -Mode 'console'
$pkRedirected = Invoke-Run -Key 'package' -Mode 'redirected'
$pkProblems = @(Get-RunProblems -Label 'package question' -Mode 'console' -Run $pkConsole -Expect 'Package folder: nothing was changed\. The steps' -Forbid 'Package folder: step 1 is done')
$pkProblems += @(Get-RunProblems -Label 'package question' -Mode 'redirected' -Run $pkRedirected -Expect 'Package folder: step 1 is done' -Forbid 'Package folder: nothing was changed\. The steps')
$pkEarly = Invoke-Run -Key 'package' -Mode 'early'
$pkProblems += @(Get-RunProblems -Label 'package question' -Mode 'early' -Run $pkEarly -Expect 'Package folder: step 1 is done' -Forbid 'Package folder: nothing was changed\. The steps')
if (-not $runnerPython) { $pkProblems += 'package question: no python was found on this runner' }
$pkProblems += $controlNote

$psConsole = Invoke-Run -Key 'pyswitch' -Mode 'console'
$psRedirected = Invoke-Run -Key 'pyswitch' -Mode 'redirected'
$psProblems = @(Get-RunProblems -Label 'Python switch question' -Mode 'console' -Run $psConsole -Expect 'Another Python: nothing was changed\. The steps' -Forbid 'runtime\.txt now says')
$psProblems += @(Get-RunProblems -Label 'Python switch question' -Mode 'redirected' -Run $psRedirected -Expect 'Another Python: runtime\.txt now says python-3\.9\. Run this batch again' -Forbid 'nothing was changed\. The steps')
$psEarly = Invoke-Run -Key 'pyswitch' -Mode 'early'
$psProblems += @(Get-RunProblems -Label 'Python switch question' -Mode 'early' -Run $psEarly -Expect 'Another Python: runtime\.txt now says python-3\.9\. Run this batch again' -Forbid 'nothing was changed\. The steps')
if (-not $runnerPython) { $psProblems += 'Python switch question: no python was found on this runner' }
$psProblems += $controlNote

foreach ($set in @($controlProblems, $cpProblems, $winProblems, $mcProblems, $lcProblems, $obProblems, $rtiProblems, $hicProblems, $pkProblems, $psProblems)) {
    foreach ($s in $set) { Write-Host ('PROBLEM: ' + $s) }
}
Add-Evidence 'problems' ((@($controlProblems) + @($cpProblems) + @($winProblems) + @($mcProblems) + @($lcProblems) + @($obProblems) + @($rtiProblems) + @($hicProblems) + @($pkProblems) + @($psProblems)) -join "`n")

Write-NdjsonRow ([ordered]@{ id = 'self.typedkeys.control'; req = 'N/A'; pass = ($controlProblems.Count -eq 0)
    desc = 'Control: keys typed into the console reach a question, both before it is asked and while it waits'
    details = [ordered]@{ console = (Get-Summary $controlRun); early = (Get-Summary $controlEarly); problems = @($controlProblems) } })
Write-NdjsonRow ([ordered]@{ id = 'self.typedkeys.checkpoint'; req = 'REQ-018.44'; pass = ($cpProblems.Count -eq 0)
    desc = 'REQ-018.44: a key pressed before the run-again question cannot answer it, one pressed as it is shown does, and a redirected answer is taken'
    details = [ordered]@{ console = (Get-Summary $cpConsole); early = (Get-Summary $cpEarly); redirected = (Get-Summary $cpRedirected); problems = @($cpProblems) } })
Write-NdjsonRow ([ordered]@{ id = 'self.typedkeys.window'; req = 'REQ-018.45'; pass = ($winProblems.Count -eq 0)
    desc = 'REQ-018.45: a key pressed before the window question cannot answer it, one pressed as it is shown does, and a redirected answer is taken'
    details = [ordered]@{ console = (Get-Summary $winConsole); early = (Get-Summary $winEarly); redirected = (Get-Summary $winRedirected); problems = @($winProblems) } })
Write-NdjsonRow ([ordered]@{ id = 'self.typedkeys.conda'; req = 'REQ-018.52'; pass = ($mcProblems.Count -eq 0)
    desc = 'REQ-018.52: a key pressed before the question after Miniconda cannot answer it, one pressed as it is shown does, and a redirected answer is taken'
    details = [ordered]@{ console = (Get-Summary $mcConsole); early = (Get-Summary $mcEarly); redirected = (Get-Summary $mcRedirected); problems = @($mcProblems) } })
Write-NdjsonRow ([ordered]@{ id = 'self.typedkeys.lastchance'; req = 'REQ-018.42'; pass = ($lcProblems.Count -eq 0)
    desc = 'REQ-018.42: a key pressed before the last-chance choice cannot answer it, one pressed as it is shown does, after R too, and a redirected answer is taken'
    details = [ordered]@{ console = (Get-Summary $lcConsole); early = (Get-Summary $lcEarly); rerun = (Get-Summary $lcRerun); redirected = (Get-Summary $lcRedirected); problems = @($lcProblems) } })
Write-NdjsonRow ([ordered]@{ id = 'self.typedkeys.optbuild'; req = 'REQ-018.46'; pass = ($obProblems.Count -eq 0)
    desc = 'REQ-018.46: a key pressed before the optimized-build question cannot answer it, one pressed as it is shown does, and a redirected answer is taken'
    details = [ordered]@{ console = (Get-Summary $obConsole); early = (Get-Summary $obEarly); redirected = (Get-Summary $obRedirected); problems = @($obProblems) } })
Write-NdjsonRow ([ordered]@{ id = 'self.typedkeys.runtimeinstall'; req = 'REQ-018.47'; pass = ($rtiProblems.Count -eq 0)
    desc = 'REQ-018.47: a key pressed before the install question cannot answer it, and a redirected answer is taken'
    details = [ordered]@{ console = (Get-Summary $rtiConsole); redirected = (Get-Summary $rtiRedirected); problems = @($rtiProblems) } })
Write-NdjsonRow ([ordered]@{ id = 'self.typedkeys.repair'; req = 'REQ-018.48'; pass = ($hicProblems.Count -eq 0)
    desc = 'REQ-018.48: a key pressed before the repair question cannot answer it, and a redirected answer is taken'
    details = [ordered]@{ console = (Get-Summary $hicConsole); redirected = (Get-Summary $hicRedirected); problems = @($hicProblems) } })
Write-NdjsonRow ([ordered]@{ id = 'self.typedkeys.package'; req = 'REQ-021.20'; pass = ($pkProblems.Count -eq 0)
    desc = 'REQ-021.20: a key pressed before the package-folder question cannot answer it, one pressed as it is shown does, and a redirected answer is taken'
    details = [ordered]@{ console = (Get-Summary $pkConsole); early = (Get-Summary $pkEarly); redirected = (Get-Summary $pkRedirected); problems = @($pkProblems) } })
Write-NdjsonRow ([ordered]@{ id = 'self.typedkeys.pyswitch'; req = 'REQ-018.66'; pass = ($psProblems.Count -eq 0)
    desc = 'REQ-018.66: a key pressed before the question about another Python cannot answer it, one pressed as it is shown does, and a redirected answer is taken'
    details = [ordered]@{ console = (Get-Summary $psConsole); early = (Get-Summary $psEarly); redirected = (Get-Summary $psRedirected); problems = @($psProblems) } })

if ($controlProblems.Count + $cpProblems.Count + $winProblems.Count + $mcProblems.Count + $lcProblems.Count + $obProblems.Count + $rtiProblems.Count + $hicProblems.Count + $pkProblems.Count + $psProblems.Count -gt 0) { exit 1 }
exit 0
