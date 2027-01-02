# ASCII only
param()
$ErrorActionPreference = "Stop"
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
$ProgressPreference = 'SilentlyContinue'
$OutDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$ProjDir = Split-Path -Parent $OutDir
$BatchPath = Join-Path $ProjDir "run_setup.bat"
$ResultsPath = Join-Path $OutDir "~test-results.ndjson"
$SummaryPath = Join-Path $OutDir "~test-summary.txt"
$ExtractDir = Join-Path $OutDir "extracted"

function Invoke-Download {
  param(
    [string]$Url,
    [string]$Dest,
    [int]$Retries = 3
  )
  for ($i = 1; $i -le $Retries; $i++) {
    try {
      Invoke-WebRequest -Uri $Url -OutFile $Dest -UseBasicParsing -MaximumRedirection 5 -ErrorAction Stop
      if ((Test-Path $Dest) -and ((Get-Item $Dest).Length -gt 0)) {
        return $true
      }
      throw "Zero-length download: $Url"
    } catch {
      Write-Warning ("Download attempt {0} failed: {1}" -f $i, $_.Exception.Message)
      Start-Sleep -Seconds ([int][Math]::Min(3 * $i, 15))
    }
  }
  return $false
}

function Test-MinicondaUrl {
  param([string]$Url)
  $tmp = Join-Path $env:RUNNER_TEMP "conda_probe.tmp"
  if (Test-Path $tmp) { Remove-Item -LiteralPath $tmp -Force -ErrorAction SilentlyContinue }
  $ok = Invoke-Download -Url $Url -Dest $tmp -Retries 3
  if (-not $ok) {
    Write-Host ("[ERROR] Miniconda download probe failed for URL: {0}" -f $Url)
  }
  if (Test-Path $tmp) { Remove-Item -LiteralPath $tmp -Force -ErrorAction SilentlyContinue }
  return $ok
}
$bootstrapRows = @()
if (Test-Path $ResultsPath) {
  foreach ($line in Get-Content -LiteralPath $ResultsPath -Encoding Ascii) {
    $trim = $line.Trim()
    if (-not $trim) { continue }
    try {
      $bootstrapRows += ($trim | ConvertFrom-Json)
    } catch {
      # derived requirement: tolerate legacy rows when harvesting helper status.
    }
  }
  Remove-Item -Force $ResultsPath
}
$entryHelperRow = $bootstrapRows | Where-Object { $_.id -eq 'helper.find_entry.syntax' } | Select-Object -First 1
if (!(Test-Path $BatchPath)) { Write-Host "run_setup.bat not found next to run_tests.bat." -ForegroundColor Red; exit 2 }
if ($env:HP_CACHE_CORRUPTED -eq '1') {
  Write-Host "::warning:: Cache corruption detected; harness tests skipped (HP_CACHE_CORRUPTED=1)"
  $rec = [ordered]@{ id='self.cache.corrupted'; pass=$true; desc='Cache corruption detected; harness tests skipped'; details=[ordered]@{ corrupted=$true } }
  Add-Content -Path $ResultsPath -Value ($rec | ConvertTo-Json -Compress -Depth 8) -Encoding Ascii
  exit 0
}
if (-not (Test-Path ".\~ci_bootstrap_marker")) {
  throw "CI bootstrap marker not found. Did run_setup.bat run?"
}
$StatusFile = Join-Path $ProjDir "~bootstrap.status.json"
if (-not (Test-Path $StatusFile)) {
  throw "Bootstrap status file ~bootstrap.status.json missing. Did run_setup.bat emit status?"
}
try {
  $BootstrapStatus = Get-Content -LiteralPath $StatusFile -Encoding ASCII -Raw | ConvertFrom-Json
} catch {
  throw "Bootstrap status JSON invalid: $($_.Exception.Message)"
}
New-Item -ItemType Directory -Force -Path $ExtractDir | Out-Null
function Write-Result { param($Id,$Desc,[bool]$Pass,$Details,[hashtable]$Tag)
  $rec = [ordered]@{ id=$Id; pass=$Pass; desc=$Desc; details=$Details }
  if ($Tag -and $Tag.req) { $rec['req'] = $Tag.req }
  $json = $rec | ConvertTo-Json -Compress -Depth 8
  Add-Content -Path $ResultsPath -Value $json -Encoding Ascii
}
if ($entryHelperRow) {
  Write-Result 'entry.helper.ok' 'Entry helper compile probe succeeded' ([bool]$entryHelperRow.pass) ([ordered]@{
    source = 'run_setup.ndjson'
    pass   = $entryHelperRow.pass
    details = $entryHelperRow.details
  })
}
$Lines = Get-Content -LiteralPath $BatchPath -Encoding ASCII
$AllText = [string]::Join("`n", $Lines)
if (Get-Command Get-FileHash -ErrorAction SilentlyContinue) {
  $sha = (Get-FileHash -Algorithm SHA256 -LiteralPath $BatchPath).Hash
} else {
  $stream = [IO.File]::Open($BatchPath, [IO.FileMode]::Open, [IO.FileAccess]::Read, [IO.FileShare]::Read)
  try {
    $sha256 = [System.Security.Cryptography.SHA256]::Create()
    $hashBytes = $sha256.ComputeHash($stream)
  } finally {
    $stream.Dispose()
  }
  $builder = New-Object System.Text.StringBuilder
  foreach ($b in $hashBytes) {
    [void]$builder.AppendFormat("{0:X2}", $b)
  }
  $sha = $builder.ToString()
  Write-Host ("SHA256 (fallback): {0}" -f $sha)
}
Write-Result "file.hash" "SHA256 of run_setup.bat" $true @{ sha256 = $sha }
$allowedStates = @('ok','no_python_files','venv_env','degraded_env','embed_env','cache_corrupted')
$stateOk = $allowedStates -contains $BootstrapStatus.state
Write-Result "bootstrap.state" "Bootstrap status state is ok/no_python_files/venv_env/degraded_env/embed_env" $stateOk @{ state=$BootstrapStatus.state; exitCode=$BootstrapStatus.exitCode; pyFiles=$BootstrapStatus.pyFiles; allowed=$allowedStates }
Write-Result "bootstrap.exit" "Bootstrap exitCode is 0" ($BootstrapStatus.exitCode -eq 0) @{ exitCode=$BootstrapStatus.exitCode }
$payloads = @{}
foreach ($line in $Lines) {
  if ($line -match '^set "([A-Za-z0-9_]+)=([^\"]+)"$') {
    $name = $Matches[1]
    $value = $Matches[2]
    if ($name -like 'HP_*') {
      $payloads[$name] = $value
    }
  }
}
$emitMatches = [regex]::Matches($AllText, 'call\s+:emit_from_base64\s+"([^"]+)"\s+([A-Za-z0-9_]+)')
$emitted = @()
foreach ($match in $emitMatches) {
  $outFile = $match.Groups[1].Value
  $varName = $match.Groups[2].Value
  $dest = Join-Path $ExtractDir $outFile
  if ($payloads.ContainsKey($varName)) {
    try {
      $bytes = [Convert]::FromBase64String($payloads[$varName])
      [IO.File]::WriteAllBytes($dest, $bytes)
      $emitted += $outFile
      Write-Result "emit.extract" "Extracted $outFile from run_setup.bat payloads" $true @{ file=$outFile; var=$varName }
    } catch {
      Write-Result "emit.extract" "Failed to decode payload for $outFile ($varName)" $false @{ error=$_.Exception.Message }
    }
  } else {
    Write-Result "emit.extract" "Missing payload for $outFile ($varName)" $false @{ var=$varName }
  }
}
$hasDisable = ($Lines | Select-String -SimpleMatch "setlocal DisableDelayedExpansion").Count -gt 0
Write-Result "batch.delayed.off" "DisableDelayedExpansion present" $hasDisable @{}
$hasEnable = ($Lines | Select-String -SimpleMatch "EnableDelayedExpansion").Count -gt 0
Write-Result "batch.delayed.enable_absent" "EnableDelayedExpansion not present" (-not $hasEnable) @{}
$bangHits = @()
$inHere = $false
for ($i=0; $i -lt $Lines.Count; $i++) {
  $ln = $Lines[$i]
  if (-not $inHere -and $ln -match "@'") { $inHere = $true; continue }
  if ($inHere) {
    if ($ln -match "'@") { $inHere = $false }
    continue
  }
  if ($ln -match '^\s*(rem|echo)\b') { continue }
  if ($ln -like "*!*") { $bangHits += ("line {0}: {1}" -f ($i+1), $ln.Trim()) }
}
Write-Result "batch.bang.scan" "No '!' in live batch code lines" ($bangHits.Count -eq 0) @{ hits=$bangHits }
$badConda = @()
for ($i=0; $i -lt $Lines.Count; $i++) {
  $ln = $Lines[$i]
  if ($ln -match '^\s*call\s+(?!:)(?:(?:"?%[^%\s]*conda[^%\s]*%"?)|(?:"[^"]*conda\.bat"|[^\s]*conda\.bat))\s+(create|install|update)\b') {
    $window = ($ln + " " + ($(if ($i+1 -lt $Lines.Count) { $Lines[$i+1] } else { "" })) + " " + ($(if ($i+2 -lt $Lines.Count) { $Lines[$i+2] } else { "" })))
    if ($window -notmatch "--override-channels" -or $window -notmatch "-c\s+conda-forge") {
      $badConda += ("line {0}: {1}" -f ($i+1), $ln.Trim())
    }
  }
}
Write-Result "conda.channels" "All conda create/install/update use --override-channels -c conda-forge" ($badConda.Count -eq 0) @{ misses=$badConda } -Tag @{ req = 'REQ-006.2' }
$expectedPipreqs = @('pipreqs.pipreqs', '.', '--force', '--mode', 'compat', '--savepath', 'requirements.auto.txt')
# Prefer the actual Python -m invocation; fall back to logged command text when
# the run only records the pipreqs CLI (e.g., bootstrap log summaries).
$pipreqsLine = $Lines | Where-Object { $_ -match '\-m\s+pipreqs\.pipreqs\b' -and $_ -match '--savepath' } | Select-Object -First 1
$pipreqsSource = 'script'
if (-not $pipreqsLine) {
  $pipreqsLine = $Lines | Where-Object { $_ -match 'pipreqs\.pipreqs\s+\.\s+--force\s+--mode\s+compat\s+--savepath' } | Select-Object -First 1
  if ($pipreqsLine) { $pipreqsSource = 'log' } else { $pipreqsSource = 'missing' }
}
$observedTokens = @()
if ($pipreqsLine) {
  $tail = $pipreqsLine.Substring($pipreqsLine.IndexOf('pipreqs'))
  $tail = ($tail -replace '\s+>>.*$', '').Trim()
  foreach ($m in [regex]::Matches($tail, '("[^"]*"|[^\s]+)')) {
    $observedTokens += $m.Value
  }
}
$normalized = @()
foreach ($token in $observedTokens) {
  switch ($token) {
    '"%HP_PIPREQS_TARGET%"' { $normalized += 'requirements.auto.txt'; continue }
    '%HP_PIPREQS_TARGET%'   { $normalized += 'requirements.auto.txt'; continue }
    default { $normalized += $token }
  }
}
$pipreqsOk = $false
$expectedPrefixCount = $expectedPipreqs.Count - 1
if ($normalized.Count -ge $expectedPipreqs.Count) {
  $pipreqsOk = $true
  for ($i = 0; $i -lt $expectedPrefixCount; $i++) {
    if ($normalized[$i] -ne $expectedPipreqs[$i]) {
      $pipreqsOk = $false
      break
    }
  }
}
# CLAUDE.md Item 63: pipreqs reads with the locale encoding unless told otherwise, and one undecodable
# file aborts the whole scan, so the invocation must carry --encoding utf-8.
$encodingIdx = [array]::IndexOf($normalized, '--encoding')
$hasEncodingUtf8 = ($encodingIdx -ge 0) -and ($normalized.Count -gt ($encodingIdx + 1)) -and ($normalized[$encodingIdx + 1] -eq 'utf-8')
$pipreqsOk = $pipreqsOk -and $hasEncodingUtf8
$expectedCommand = ($expectedPipreqs -join ' ') + ' --encoding utf-8'
$observedCommand = if ($normalized.Count -gt 0) { $normalized -join ' ' } else { '<missing>' }
$details = [ordered]@{
  expected = $expectedPipreqs
  observed = $normalized
  rawTokens = $observedTokens
  line = if ($pipreqsLine) { $pipreqsLine.Trim() } else { '<pipreqs invocation not found>' }
  source = $pipreqsSource
  hasModulePrefix = ($pipreqsLine -match '\-m\s+pipreqs\.pipreqs\b')
  hasIgnore = ($normalized -contains '--ignore')
  hasEncodingUtf8 = $hasEncodingUtf8
  extraArgs = if ($normalized.Count -gt $expectedPipreqs.Count) { $normalized[$expectedPipreqs.Count..($normalized.Count-1)] } else { @() }
  message = "expected: $expectedCommand | observed: $observedCommand"
}
Write-Result 'pipreqs.flags' 'pipreqs argv matches canonical flags' $pipreqsOk $details
$hasPyInst = ($AllText -match "pyinstaller\s+-y\s+--onefile.*--name\s+""%ENVNAME%""")
Write-Result "pyi.onefile" "PyInstaller one-file named %ENVNAME%" $hasPyInst @{} 
# log.rotate (a text search for the rotation threshold) was replaced by the behavior rows self.log.rotate.over/.under
# in tests/selfapps_log_rotate.ps1 (REQ-028).
$tildeCount = ([regex]::Matches($AllText, "~setup\.log|~reqs_conda\.txt|~pipreqs\.diff\.txt|~entry\.txt|~run\.err\.txt")).Count
Write-Result "tilde.naming" "Tilde prefix used for crashable artifacts" ($tildeCount -ge 3) @{ count=$tildeCount }
$visa = ($AllText -match "pyvisa" -or $AllText -match "import[ ]*visa")
Write-Result "visa.detect" "NI-VISA import detection present" $visa @{} 
$need = @("~detect_python.py","~prep_requirements.py","~print_pyver.py","~find_entry.py","~env_state.py","~dep_check.py")
$missing = $need | Where-Object { $_ -notin $emitted }
Write-Result "emit.helpers" "All helper scripts extractable from run_setup.bat" ($missing.Count -eq 0) @{ missing=$missing }
$esPath = Join-Path $ExtractDir "~env_state.py"
$esHasWrite = $false
if (Test-Path $esPath) { $esHasWrite = ((Get-Content $esPath -Encoding ASCII) | Select-String -SimpleMatch 'write_state').Count -gt 0 }
Write-Result "env.state.write" "env_state has write_state function" $esHasWrite @{}
$dcPath = Join-Path $ExtractDir "~dep_check.py"
$dcHasLock = $false
if (Test-Path $dcPath) { $dcHasLock = ((Get-Content $dcPath -Encoding ASCII) | Select-String -SimpleMatch 'parse_lock').Count -gt 0 }
Write-Result "dep.check.parse_lock" "dep_check has parse_lock function" $dcHasLock @{}
$dpPath = Join-Path $ExtractDir "~detect_python.py"
$dpHasCompat = $false
if (Test-Path $dpPath) { $dpHasCompat = ((Get-Content $dpPath -Encoding ASCII) | Select-String -SimpleMatch 'op == "~="').Count -gt 0 }
Write-Result "dp.compat" "detect_python handles ~= in requires-python" $dpHasCompat @{} 
$prPath = Join-Path $ExtractDir "~prep_requirements.py"
$fmtOK = $false
if (Test-Path $prPath) {
  $txt = Get-Content $prPath -Encoding ASCII
  $fmtOK = ($txt | Select-String -SimpleMatch 'return [f"{name} " + ",".join(ops)] if ops else [name]').Count -gt 0
}
Write-Result "prep.multi.constraint" "prep_requirements formats multi-constraints as name >=X,<Y" $fmtOK @{} 
$paren = 0; $imbalance = @()
for ($k=0; $k -lt $Lines.Count; $k++) {
  $ln = $Lines[$k]
  $open = ([regex]::Matches($ln, "\(")).Count
  $close = ([regex]::Matches($ln, "\)")).Count
  $paren += ($open - $close)
  if ($paren -lt 0) { $imbalance += ("line {0}: {1} (paren={2})" -f ($k+1), $ln.Trim(), $paren) }
}
Write-Result "batch.paren.balance" "No negative parenthesis balance while scanning" ($imbalance.Count -eq 0) @{ issues=$imbalance }
$pauseHits = @(); $ungatedPauses = @()
for ($k = 0; $k -lt $Lines.Count; $k++) {
  if ($Lines[$k] -match '^\s*pause\s*$') {
    $pauseHits += $k
    $start = [Math]::Max(0, $k - 2)
    $preceding = if ($k -ge 1) { $Lines[$start..($k-1)] -join ' ' } else { '' }
    if ($preceding -notmatch 'not defined HP_NOPAUSE') {
      $ungatedPauses += ("line {0}: {1}" -f ($k+1), $Lines[$k].Trim())
    }
  }
}
$pauseGated = ($pauseHits.Count -ge 1) -and ($ungatedPauses.Count -eq 0)
Write-Result 'batch.ux.pause.gated' 'REQ-016.8: all pause statements gated on HP_NOPAUSE (CI marker or HP_NONINTERACTIVE)' $pauseGated @{ pauseCount = $pauseHits.Count; ungated = $ungatedPauses }
# Item 107: %%~nxI keeps the whole folder name; %%~nI cut it at its last dot (Report.v2.1 became Report_v2).
$envLine = ($AllText -match 'for %%I in \("%CD%"\) do set "ENVNAME=%%~nxI"')
Write-Result "env.foldername" "Env name equals folder name" $envLine @{} 
$instPathOk = ($AllText -match "%PUBLIC%\\Documents\\Miniconda3")
Write-Result "conda.path" "Miniconda path is %PUBLIC%\Documents\Miniconda3" $instPathOk @{}
$hasVersionMetadata = ($AllText -match '\[VERSION_METADATA\]')
Write-Result "version.metadata" "VERSION_METADATA block present in run_setup.bat" $hasVersionMetadata @{}
$hasHostOS = ($AllText -match 'Host OS:')
Write-Result "host.env.os" "Host OS diagnostic print present" $hasHostOS @{}
$hasHostPS = ($AllText -match 'Host PowerShell:')
Write-Result "host.env.ps" "Host PowerShell diagnostic print present" $hasHostPS @{}
$hasHostPython = ($AllText -match 'Host Python:')
Write-Result "host.env.python" "Host Python diagnostic print present" $hasHostPython @{}
$hasReq010 = ($AllText -match 'set\s+"PYTHONPATH="') -and ($AllText -match 'set\s+"PYTHONHOME="')
Write-Result "batch.req010.isolation" "REQ-010: PYTHONPATH and PYTHONHOME cleared at script start" $hasReq010 @{}
$hasReq011 = ($AllText -match 'REQ-011') -and ($AllText -match '%~dp1')
Write-Result "batch.req011.dircheck" "REQ-011: directory integrity check present in run_setup.bat" $hasReq011 @{}
$req012Patterns = @('HP_SKIP_ENTRY_SMOKE set; skipping entry-script smoke', 'HP_SKIP_EXE_SMOKERUN set; skipping EXE verification')
$hasReq012 = ($req012Patterns | Where-Object { -not ($AllText -match $_) }).Count -eq 0
Write-Result "batch.req012.skiphooks" "REQ-012: HP_SKIP_ENTRY_SMOKE and HP_SKIP_EXE_SMOKERUN execution-skip log lines present in run_setup.bat" $hasReq012 @{}
# CLAUDE.md Active Backlog Item 45: :run_entry_smoke must gate on HP_PY actually existing
# BEFORE :preflight_compile is ever called, so a failed env-create that fell through :die with
# a broken HP_PY can never reach the PyInstaller build/warnfix/repair block. Scoped (not a
# whole-file match) to the text between the :run_entry_smoke label and its first
# "call :preflight_compile" -- both the guard's presence AND its ordering before the call are
# proven together, since a guard placed anywhere after the call would fall outside this window.
$item45Scope = [regex]::Match($AllText, '(?ms)^:run_entry_smoke\r?\n.*?call :preflight_compile')
$hasItem45Guard = $item45Scope.Success -and ($item45Scope.Value -match [regex]::Escape('if not exist "%HP_PY%" set "HP_NO_INTERPRETER=1"'))
Write-Result "batch.entrysmoke.no_interpreter_guard" "CLAUDE.md Item 45: :run_entry_smoke gates HP_PY existence before :preflight_compile is called" $hasItem45Guard @{}
$req009Patterns = @('\[BOOT\] REQ-009.*Selected.*UV', '\[BOOT\] REQ-009.*Selected.*Conda', '\[BOOT\] REQ-009.*Selected.*Embedded Python', '\[BOOT\] REQ-009.*Selected.*Local venv', '\[BOOT\] REQ-009.*Selected.*System Python')
$hasReq009 = ($req009Patterns | Where-Object { -not ($AllText -match $_) }).Count -eq 0
Write-Result "batch.req009.provider_logs" "REQ-009: all five provider log lines present in run_setup.bat" $hasReq009 @{}
$venvGuardFound = $AllText -match [regex]::Escape('"%HP_ALLOW_VENV_FALLBACK%"=="1"')
Write-Result "batch.req009.venv_unconditional" "REQ-009: venv fallback not guarded by HP_ALLOW_VENV_FALLBACK (fallback is unconditional)" (-not $venvGuardFound) @{ guardFound = $venvGuardFound }
$cascadeDetectPatterns = @(':warnfix_cascade_detect', 'cascade candidate detected', 'HP_TEST_FORCE_WARNFIX_UNRESOLVED', 'HP_CASCADE_CANDIDATE')
$hasCascadeDetect = ($cascadeDetectPatterns | Where-Object { -not ($AllText -match [regex]::Escape($_)) }).Count -eq 0
Write-Result "batch.req009.cascade_detect" "REQ-009/REQ-005.10: warnfix cascade-candidate detection (subroutine + log + test flag) present in run_setup.bat" $hasCascadeDetect @{}
$cascadeConsentPatterns = @(':cascade_consent_gate', 'cascade consent: accepted', 'cascade consent: declined', 'HP_TEST_CASCADE_ANSWER')
$hasCascadeConsent = ($cascadeConsentPatterns | Where-Object { -not ($AllText -match [regex]::Escape($_)) }).Count -eq 0
Write-Result "batch.req009.cascade_consent" "REQ-009/REQ-005.10: cascade consent gate (subroutine + accept/decline logs + test flag) present in run_setup.bat" $hasCascadeConsent @{}
# REQ-009/REQ-005.10 slice 3: cascade EXECUTION scaffolding -- dispatch label, the priority
# uv->conda tier, per-tier no-retry guards, the on-demand Miniconda acquisition, and the
# approval-gated dispatch on the main line. All five must be present in run_setup.bat.
$cascadeExecPatterns = @(':provider_cascade', ':cascade_from_uv', 'cascading provider uv to conda', 'HP_CASCADE_TRIED_UV', ':cascade_acquire_conda', 'if defined HP_CASCADE_APPROVED goto :provider_cascade')
$hasCascadeExec = ($cascadeExecPatterns | Where-Object { -not ($AllText -match [regex]::Escape($_)) }).Count -eq 0
Write-Result "batch.req009.cascade_exec" "REQ-009/REQ-005.10: provider cascade execution (dispatch + uv->conda tier + per-tier no-retry guards + on-demand conda acquire) present in run_setup.bat" $hasCascadeExec @{}
$hasReq002Entry = $AllText -match '\[BOOT\] REQ-002.*Entry selected'
Write-Result "batch.req002.entry_log" "REQ-002: entry selection log line present in run_setup.bat" $hasReq002Entry @{}
$feMatch = [regex]::Match($AllText, 'set "HP_FIND_ENTRY=([A-Za-z0-9+/=]+)"')
if ($feMatch.Success) {
  $feDecoded = [System.Text.Encoding]::UTF8.GetString([System.Convert]::FromBase64String($feMatch.Groups[1].Value))
  $hasReq002Payload = $feDecoded -match '\[BOOT\] REQ-002:'
} else { $hasReq002Payload = $false }
Write-Result "batch.req002.findentry_payload" "REQ-002: HP_FIND_ENTRY payload has decision-chain logging" $hasReq002Payload @{}
$hasCli = $feMatch.Success -and ($feDecoded -match '"cli\.py"')
Write-Result "batch.req002.findentry_cli" "REQ-002: HP_FIND_ENTRY PREFERRED includes cli.py" $hasCli @{}
$hasRun = $feMatch.Success -and ($feDecoded -match '"run\.py"')
Write-Result "batch.req002.findentry_run" "REQ-002: HP_FIND_ENTRY PREFERRED includes run.py" $hasRun @{}
$hasPickerSub    = $AllText -match ':pick_entry_interactive'
$hasNonintGuard  = $AllText -match 'if\s+defined\s+HP_NONINTERACTIVE'
$hasPickerForce  = $AllText -match 'HP_TEST_FORCE_PICKER'
$hasPickerLog    = $AllText.Contains('[INFO] REQ-002: Picker entry selected:')
$pickerOk = $hasPickerSub -and $hasNonintGuard -and $hasPickerForce -and $hasPickerLog
Write-Result 'batch.req002.picker' 'REQ-002: interactive picker subroutine, non-interactive guards, test-force flag, and resolution log present' $pickerOk @{
    hasPickerSub    = $hasPickerSub
    hasNonintGuard  = $hasNonintGuard
    hasPickerForce  = $hasPickerForce
    hasPickerLog    = $hasPickerLog
}
$hasDiffTrace = ($Lines | Select-String -SimpleMatch 'REQ-005.5').Count -gt 0
Write-Result "batch.dep.diff.trace" "REQ-005.5: dependency diff log line present in run_setup.bat source" $hasDiffTrace @{}
$hasCondaWarmup = ($AllText -match 'if defined HP_CONDA_JUST_INSTALLED\s+if defined CONDA_BAT') -and ($AllText -match 'call\s+"%CONDA_BAT%"\s+info\s+>nul')
Write-Result "batch.conda.warmup" "REQ-020: fresh-install conda warm-up (HP_CONDA_JUST_INSTALLED guard) present in run_setup.bat" $hasCondaWarmup @{}
$req013Patterns = @('REQ-013: Connectivity check: internet reachable', 'REQ-013: Offline mode: skipping', 'HP_TEST_OFFLINE')
$hasReq013 = ($req013Patterns | Where-Object { -not ($AllText -match $_) }).Count -eq 0
Write-Result 'batch.req013.connectivity' 'REQ-013: connectivity guard log lines and HP_TEST_OFFLINE CI flag present in run_setup.bat' $hasReq013 @{}
$req014Patterns = @('REQ-014: System Python fallback aborted', 'REQ-014: System Python consent: user accepted', 'HP_TEST_FORCE_CONSENT_CHECK', 'HP_TEST_SYSCON_ANSWER')
$hasReq014 = ($req014Patterns | Where-Object { -not ($AllText -match $_) }).Count -eq 0
Write-Result 'batch.req014.consent' 'REQ-014: system Python consent gate log lines + HP_TEST_FORCE_CONSENT_CHECK/HP_TEST_SYSCON_ANSWER CI flags present in run_setup.bat' $hasReq014 @{}
# Configuration-presence check (NOT a runtime assertion): confirms the orchestration layer
# pins uv to managed-only CPython so it cannot pick up an ambient/system interpreter. The
# runtime proof that this is actually honored lives in self.uv.managed.interpreter
# (tests/selfapps_envsmoke.ps1). See docs/agent-lessons-learned.md.
$hasUvPref = ($AllText -match 'set\s+"UV_PYTHON_PREFERENCE=only-managed"')
Write-Result 'uv.python.preference.configured' 'config: run_setup.bat sets UV_PYTHON_PREFERENCE=only-managed (managed-only orchestration; no ambient Python)' $hasUvPref @{}
# CLAUDE.md Active Backlog Item 40: the HP_SCRIPT_ROOT trailing-backslash guard used to compare a
# one-character substring against a two-character literal ("\\", not an escaped backslash --
# cmd.exe's IF does no backslash-escaping), which is always false, so the backslash was always
# appended even when %~dp0 already ended in one -- producing a doubled separator (confirmed
# reaching real console output). Fixed to the one-character form the sibling HP_CRUMB_FILE guard
# already uses correctly. Assert the fixed form is present and the buggy two-backslash comparison
# is gone, so a future edit cannot silently reintroduce the always-true condition.
$scriptRootFixedForm = 'if not "%HP_SCRIPT_ROOT:~-1%"=="\" set "HP_SCRIPT_ROOT=%HP_SCRIPT_ROOT%\"'
$hasScriptRootFixedForm = $AllText.Contains($scriptRootFixedForm)
$scriptRootBuggyForm = '"%HP_SCRIPT_ROOT:~-1%"=="\\"'
$hasScriptRootBuggyForm = $AllText.Contains($scriptRootBuggyForm)
$scriptRootGuardOk = $hasScriptRootFixedForm -and (-not $hasScriptRootBuggyForm)
Write-Result -Id 'batch.script_root.trailing_backslash' -Desc 'HP_SCRIPT_ROOT trailing-backslash guard uses the correct one-character comparison, not the always-true two-backslash form' -Pass $scriptRootGuardOk -Details @{
    hasScriptRootFixedForm = $hasScriptRootFixedForm
    hasScriptRootBuggyForm = $hasScriptRootBuggyForm
}
# CLAUDE.md Item 68: the static row batch.req005.warn_gate that stood here matched the text of the
# pipreqs auto-detect warning and its gate, and passed for years while the gate (`if not defined
# DEP_SOURCE`) was dead code, because DEP_SOURCE is initialized to unknown near the top of the batch. It is
# retired; behavior now decides: self.wording.dep_source_warn_shown (selfapps_honest_wording.ps1, warning
# shown when pipreqs is the only source) and self.pipreqs.warn.gated (selftest.ps1, absent when the user
# has a requirements.txt).
# CLAUDE.md Item 68: the two Nuitka messages used to promise a minute or two while a real build took
# about an hour with its output only in ~setup.log. Both must now say it can take a long time (tens of
# minutes) and point at ~setup.log. The leading phrases the uv-lane scenarios match on stay unchanged.
$nuitkaMsgLines = @($AllText -split "\r?\n" | Where-Object { $_ -match '^\s*call :log ".*(Optimized build: accepted|attempting a fallback build)' })
$nuitkaMsgGood = @($nuitkaMsgLines | Where-Object { ($_ -notmatch 'minute or two') -and ($_ -match 'tens of minutes') -and ($_ -match '~setup\.log') })
$nuitkaMsgOk = ($nuitkaMsgLines.Count -eq 2) -and ($nuitkaMsgGood.Count -eq 2)
Write-Result -Id 'batch.wording.nuitka_duration' -Desc 'Item 68: the Nuitka fallback and optimized-build messages say the build can take a long time and point at ~setup.log' -Pass $nuitkaMsgOk -Details @{ messageLines = $nuitkaMsgLines.Count; honestLines = $nuitkaMsgGood.Count }
# CLAUDE.md Item 68 / README REQ-018.2: accepting the optimized-build offer starts the user's program once
# more (a 30 second verification launch of the new binary), which can matter for a program that sends mail or
# writes files. The prompt must say so before the question, in the echo lines above the set /p.
$optOfferStart = $AllText.IndexOf(':offer_optimized_build')
$optOfferAsk = if ($optOfferStart -ge 0) { $AllText.IndexOf('set /p "HP_OPTBUILD_RAW=', $optOfferStart) } else { -1 }
$optRerunSentence = 'Building it starts your program once more for up to 30 seconds to check it works, so say no if running it twice could cause harm.'
$optRerunPos = if ($optOfferStart -ge 0) { $AllText.IndexOf($optRerunSentence, $optOfferStart) } else { -1 }
$optRerunLineOk = $false
if ($optRerunPos -ge 0) {
    $optLineStart = $AllText.LastIndexOf("`n", $optRerunPos) + 1
    $optRerunLineOk = $AllText.Substring($optLineStart, [Math]::Min(8, $AllText.Length - $optLineStart)) -match '^echo '
}
$optRerunOk = ($optRerunPos -gt $optOfferStart) -and ($optOfferAsk -gt $optRerunPos) -and $optRerunLineOk
Write-Result -Id 'batch.wording.optbuild_rerun' -Desc 'Item 68: the optimized-build prompt says, in an echo line before the question, that accepting runs the program once more' -Pass $optRerunOk -Details @{ sentenceAfterLabel = ($optRerunPos -gt $optOfferStart); beforeQuestion = ($optOfferAsk -gt $optRerunPos); isEchoLine = $optRerunLineOk }
# CLAUDE.md Item 68 (maintainer 2026-10-16): the optimized-build offer never asks and never starts the program
# in a non-interactive run. Source order check: the answer is resolved from the test hook, then the CI lane,
# and HP_NONINTERACTIVE (each defaulting to n), and only the final else reaches the set /p question.
# The one line allowed between that else and the question discards keys typed earlier (README REQ-018.46).
$optGateRx = 'else if defined HP_CI_LANE \(\s*set "HP_OPTBUILD_RAW=n"\s*\) else if defined HP_NONINTERACTIVE \(\s*set "HP_OPTBUILD_RAW=n"\s*\) else \(\s*(?:powershell [^\r\n]*\[Console\]::ReadKey[^\r\n]*\s+)?set /p "HP_OPTBUILD_RAW='
$optGateOk = ($optOfferStart -ge 0) -and ($AllText.Substring($optOfferStart) -match $optGateRx)
Write-Result -Id 'batch.optbuild.noninteractive_default' -Desc 'Item 68: the optimized-build offer defaults to no without prompting under HP_CI_LANE and HP_NONINTERACTIVE' -Pass $optGateOk -Details @{ gateChainFound = $optGateOk }
# CLAUDE.md Item 68 (second report, 2026-10-09): running the printed interpreter path with no script opens a
# Python prompt, and a user read "pipreqs and pip are not defined" there as "not installed in this env". Both
# panels that print the run command (the EXE briefing and the no-EXE briefing) must follow it with a note that
# a bare interpreter opens a prompt and that pip is run as -m pip.
$ipLines = @($AllText -split "\r?\n")
$ipCmdIdx = @(for ($ipI = 0; $ipI -lt $ipLines.Count; $ipI++) { if ($ipLines[$ipI] -match '^\s*echo\s+"%HP_PY%" "%HP_ENTRY%"\s*$') { $ipI } })
$ipNoteIdx = @(for ($ipI = 0; $ipI -lt $ipLines.Count; $ipI++) { if ($ipLines[$ipI] -match 'opens an interactive Python prompt') { $ipI } })
$ipPipIdx = @(for ($ipI = 0; $ipI -lt $ipLines.Count; $ipI++) { if ($ipLines[$ipI] -match '^\s*echo\s+"%HP_PY%" -m pip ') { $ipI } })
$ipEachFollows = ($ipCmdIdx.Count -eq 2) -and ($ipNoteIdx.Count -eq 2) -and ($ipPipIdx.Count -eq 2)
if ($ipEachFollows) { for ($ipK = 0; $ipK -lt 2; $ipK++) { if (-not (($ipNoteIdx[$ipK] -gt $ipCmdIdx[$ipK]) -and ($ipNoteIdx[$ipK] - $ipCmdIdx[$ipK] -le 3) -and ($ipPipIdx[$ipK] -gt $ipNoteIdx[$ipK]))) { $ipEachFollows = $false } } }
Write-Result -Id 'batch.wording.interpreter_prompt_note' -Desc 'Item 68: both run-command panels say a bare interpreter opens a Python prompt and show python -m pip for pip' -Pass $ipEachFollows -Details @{ commandLines = $ipCmdIdx.Count; noteLines = $ipNoteIdx.Count; pipLines = $ipPipIdx.Count }
# derived requirement: the Miniconda URL probe must be deferred to after uv detection
# so uv-first runs do not waste ~99 MB downloading Miniconda when it will not be used.
# Verified by: (a) probe call appears after UV_PYTHON_PREFERENCE in the file, and
# (b) HP_UV_PROVIDING_PYTHON guard is present so probe skips when uv is the provider.
$uvAcqPos    = $AllText.IndexOf('set "UV_PYTHON_PREFERENCE=only-managed"')
$probeCallPos = $AllText.IndexOf('call :probe_conda_url')
$probeAfterUv = ($uvAcqPos -ge 0) -and ($probeCallPos -ge 0) -and ($probeCallPos -gt $uvAcqPos)
$probeGuard  = $AllText -match 'if not defined HP_UV_PROVIDING_PYTHON'
$hasProbeDeferred = $probeAfterUv -and $probeGuard
Write-Result 'batch.conda.probe.deferred' 'Miniconda URL probe deferred to after uv detection (HP_UV_PROVIDING_PYTHON guard present; probe call appears after UV_PYTHON_PREFERENCE)' $hasProbeDeferred @{ probeAfterUv = $probeAfterUv; probeGuard = $probeGuard }
# derived requirement: operations taking more than ~5s must emit a user-facing progress
# message before the silent work begins so the script never appears to hang.
$condaMsgPos  = $AllText.IndexOf('[INFO] Creating Python environment')
$condaCallPos = $AllText.IndexOf('create -y -n "%ENVNAME%"')
$condaCreateProgress = ($condaMsgPos -ge 0) -and ($condaCallPos -ge 0) -and ($condaMsgPos -lt $condaCallPos)
Write-Result 'batch.progress.conda_create' "Progress message before conda create: user sees 'Creating Python environment' before the slow conda env create step" $condaCreateProgress @{ msgIdx = $condaMsgPos; opIdx = $condaCallPos; ordered = $condaCreateProgress }
$pyiMsgPos      = $AllText.IndexOf('[INFO] Building standalone executable')
$pyiCallPos     = $AllText.IndexOf('-m PyInstaller -y --onefile')
$pyiOrdered     = ($pyiMsgPos -ge 0) -and ($pyiCallPos -ge 0) -and ($pyiMsgPos -lt $pyiCallPos)
$warnfixMsgPos  = $AllText.IndexOf('[INFO] Rebuilding standalone executable after warnfix')
$warnfixCallPos = $AllText.IndexOf('-m PyInstaller -y --onefile', ($pyiCallPos + 1))
$warnfixOrdered = ($warnfixMsgPos -ge 0) -and ($warnfixCallPos -ge 0) -and ($warnfixMsgPos -lt $warnfixCallPos)
$pyiProgress = $pyiOrdered -and $warnfixOrdered
Write-Result 'batch.progress.pyi_build' "Progress message before PyInstaller build: user sees 'Building standalone executable' before the slow install+build step; warnfix rebuild also has its own progress message" $pyiProgress @{ msgIdx = $pyiMsgPos; opIdx = $pyiCallPos; ordered = $pyiOrdered; warnfixMsgIdx = $warnfixMsgPos; warnfixOpIdx = $warnfixCallPos; warnfixOrdered = $warnfixOrdered }
# derived requirement (CLAUDE.md Item 42 precondition): the dependency-install phase had no
# [INFO]-tier progress line before this fix -- only [TRACE]/[INSTALL] lines, which a future
# console-tiering change could suppress by default with no "something is happening" signal left.
$depMsgPos  = $AllText.IndexOf('[INFO] Installing dependencies')
$depCallPos = $AllText.IndexOf('[TRACE] heuristic augmentation: ~prep_requirements.py')
$depInstallProgress = ($depMsgPos -ge 0) -and ($depCallPos -ge 0) -and ($depMsgPos -lt $depCallPos)
Write-Result 'batch.progress.dep_install' "Progress message before dependency install phase: user sees 'Installing dependencies' before the slow pip/conda/uv install step" $depInstallProgress @{ msgIdx = $depMsgPos; opIdx = $depCallPos; ordered = $depInstallProgress }
# derived requirement (CLAUDE.md Active Backlog Item 39): the EXE fast path's freshness
# check switched from mtime-only to a content-hash comparison; the hash must be (re)written
# after a genuine fresh build (:success, gated on HP_FRESH_BUILD_OK -- set ONLY in
# :run_entry_smoke's own genuine build-success branches, never on a skipped/failed rebuild
# or a fast-path reuse -- CodeRabbit review, PR #460, caught the original HP_FASTPATH_USED
# -only gate wrongly allowing a stale leftover EXE's hash to be overwritten) via a dedicated
# subroutine (not inlined, to avoid the parenthesized-block set-then-read hazard). Bodies are
# extracted (bounded by the next label) rather than matched against the whole file, so this
# check cannot pass on unrelated text elsewhere -- mirrors the :hidden_import_recover /
# :dll_bundle_recover scoped-extraction precedent above (see $hiLogSizeAdvance). Static
# wiring guard only -- runtime proof is tests/test_fast_check.py (the embedded script
# itself, via real pwsh) plus tests/selfapps_fastpath_hash.ps1's end-to-end coverage.
$successMatch = [regex]::Match($AllText, '(?ms)^:success\r?\n(?<body>.*?)(?=^:provider_cascade)')
$hasWriteFastHashCall = $successMatch.Success -and (
  $successMatch.Groups['body'].Value -match [regex]::Escape('if defined HP_FRESH_BUILD_OK call :write_fast_hash')
)
$writeFastHashMatch = [regex]::Match($AllText, '(?ms)^:write_fast_hash\r?\n(?<body>.*?)(?=^:run_entry_smoke)')
$hasWriteFastHashLabel = $writeFastHashMatch.Success
$hasWriteModeArg = $writeFastHashMatch.Success -and (
  $writeFastHashMatch.Groups['body'].Value -match '"%HP_FAST_CHECK_PS%"\s+"dist\\%ENVNAME%\.exe"\s+write'
)
$hasFastHashWiring = $hasWriteFastHashLabel -and $hasWriteFastHashCall -and $hasWriteModeArg
Write-Result 'batch.fastpath.hash_write' 'EXE fast path freshness check: :write_fast_hash subroutine exists, is called from :success gated on HP_FRESH_BUILD_OK, and invokes the payload in write mode' $hasFastHashWiring @{ hasLabel = $hasWriteFastHashLabel; hasCall = $hasWriteFastHashCall; hasWriteModeArg = $hasWriteModeArg }
# derived requirement (CodeRabbit review, PR #464): a failed warnfix rebuild previously left
# HP_FRESH_BUILD_OK set from the ORIGINAL build, so :write_fast_hash would pair the CURRENT
# sources with a stale, warnfix-incomplete dist\ EXE -- the next run's fast path would then
# wrongly trust it as fresh and skip retrying the repair. Both warnfix-rebuild-failure
# branches must clear the flag immediately after setting HP_BOOTSTRAP_STATE=error. Scoped to
# :run_entry_smoke's own body (bounded by the next label) so this cannot pass on unrelated
# text elsewhere, mirroring the $successMatch/$writeFastHashMatch scoped-extraction precedent
# above. Static wiring guard only.
$runEntrySmokeMatch = [regex]::Match($AllText, '(?ms)^:run_entry_smoke\r?\n(?<body>.*?)(?=^:preflight_compile)')
$warnfixExecFailBody = if ($runEntrySmokeMatch.Success) { [regex]::Match($runEntrySmokeMatch.Groups['body'].Value, '(?s)PyInstaller execution failed during warnfix rebuild.*?\)') } else { $null }
$warnfixExecFailClearsFlag = $warnfixExecFailBody -and $warnfixExecFailBody.Success -and ($warnfixExecFailBody.Value -match [regex]::Escape('set "HP_FRESH_BUILD_OK="'))
$warnfixMissingOutputBody = if ($runEntrySmokeMatch.Success) { [regex]::Match($runEntrySmokeMatch.Groups['body'].Value, '(?s)PyInstaller did not produce dist\\%ENVNAME%\.exe during warnfix rebuild.*?\)') } else { $null }
$warnfixMissingOutputClearsFlag = $warnfixMissingOutputBody -and $warnfixMissingOutputBody.Success -and ($warnfixMissingOutputBody.Value -match [regex]::Escape('set "HP_FRESH_BUILD_OK="'))
$hasWarnfixFreshBuildOkClear = $warnfixExecFailClearsFlag -and $warnfixMissingOutputClearsFlag
Write-Result 'batch.warnfix.fresh_build_ok_clear' 'Warnfix rebuild failure branches clear HP_FRESH_BUILD_OK so a stale, warnfix-incomplete EXE is never trusted as fresh by the next run' $hasWarnfixFreshBuildOkClear @{ execFailClears = $warnfixExecFailClearsFlag; missingOutputClears = $warnfixMissingOutputClearsFlag }
# derived requirement: pre-build --collect-submodules double-gate (REQ-005.x) must stay wired.
# Static guard against silent deletion; runtime proof is self.collect.submodules (selfapps_collect.ps1).
$collectCall    = $AllText -match 'call :compute_collect_flags'
$collectLabel   = ([regex]::Matches($AllText, ':compute_collect_flags')).Count -ge 2
$collectPayload = $AllText -match 'set "HP_COLLECT_SUBMODULES='
$collectEmit    = $AllText -match 'emit_from_base64 "~collect_submodules.py" HP_COLLECT_SUBMODULES'
$collectInject  = ([regex]::Matches($AllText, [regex]::Escape('--log-level WARN %HP_PYI_EXPAT% %HP_PYI_COLLECT% --name'))).Count -eq 2
$hasCollectPrecheck = $collectCall -and $collectLabel -and $collectPayload -and $collectEmit -and $collectInject
Write-Result 'batch.pyi.collect.precheck' 'REQ-005: pre-build --collect-submodules double-gate wired (subroutine called + payload + emitted + injected into both PyInstaller calls)' $hasCollectPrecheck @{ call = $collectCall; label = $collectLabel; payload = $collectPayload; emit = $collectEmit; injectedBoth = $collectInject }
# derived requirement: Slice 2 strict --hidden-import auto-recovery (REQ-016) must stay wired.
# Static guard against silent deletion; runtime proof is self.exe.hidden_import (selfapps_hidden_import.ps1).
$hiCall    = $AllText -match 'call :hidden_import_recover'
$hiLabel   = ([regex]::Matches($AllText, ':hidden_import_recover')).Count -ge 2
$hiPayload = $AllText -match 'set "HP_HIDDEN_IMPORT_SCAN='
$hiEmit    = $AllText -match 'emit_from_base64 "~hidden_import_scan.py" HP_HIDDEN_IMPORT_SCAN'
$hiCap     = $AllText -match [regex]::Escape('if %HP_HIDDEN_ITER% GEQ 3')
$hiRepair  = $AllText -match [regex]::Escape('[REPAIR][HIDDEN_IMPORT] Adding --hidden-import=')
# derived requirement (CLAUDE.md Item 28): --collect-submodules=X must be composed and injected
# on the same rebuild as --hidden-import=X -- static guard against silent deletion; runtime proof
# is self.exe.hidden_import's own collectLogged/collectInvoked assertions.
$hiCollectVar    = $AllText -match 'set "HP_PYI_HID_COLLECT='
$hiCollectAppend = $AllText -match [regex]::Escape('set "HP_PYI_HID_COLLECT=%HP_PYI_HID_COLLECT% --collect-submodules=%HP_NEXT_HIDDEN%"')
$hiCollectInject = $AllText -match [regex]::Escape('%HP_PYI_HIDDEN_IMPORTS% %HP_PYI_HID_COLLECT% --name')
$hasHiddenRecover = $hiCall -and $hiLabel -and $hiPayload -and $hiEmit -and $hiCap -and $hiRepair -and $hiCollectVar -and $hiCollectAppend -and $hiCollectInject
Write-Result 'batch.pyi.hidden_import.recover' 'REQ-016: strict --hidden-import auto-recovery wired (recover subroutine called + payload + emit + 3-iter cap + repair log + collect-submodules pairing)' $hasHiddenRecover @{ call=$hiCall; label=$hiLabel; payload=$hiPayload; emit=$hiEmit; cap=$hiCap; repair=$hiRepair; collectVar=$hiCollectVar; collectAppend=$hiCollectAppend; collectInject=$hiCollectInject }
# derived requirement (CLAUDE.md Item 29): a hidden-import rebuild's own --collect-submodules=X
# can surface a NEW native-DLL warning :dll_bundle_recover never saw (it only ran once, before
# any hidden-import rebuild). Static guard against silent deletion/regression of the second-pass
# wiring; runtime proof is self.layered_e2e.chain's own chainPass (cache lane, non-gating).
$dllSecondCall     = ([regex]::Matches($AllText, [regex]::Escape('call :dll_bundle_recover'))).Count -ge 2
$hiSecondCall      = ([regex]::Matches($AllText, [regex]::Escape('call :hidden_import_recover'))).Count -ge 2
$dllRebuildHasHid  = $AllText -match [regex]::Escape('%HP_PYI_DLLBIND% %HP_PYI_HIDDEN_IMPORTS% %HP_PYI_HID_COLLECT% --name')
$dllRepairedSet    = $AllText -match [regex]::Escape('set "HP_DLL_REPAIRED=1"')
$dllRepairedCheck  = $AllText -match [regex]::Escape('if defined HP_DLL_REPAIRED')
# Regression guard for the two state-leak bugs this same fix had to close: HP_PYI_DLLBIND and
# HP_PYI_HIDDEN_IMPORTS/HP_PYI_HID_COLLECT must each be reset exactly once per fresh build
# attempt (in :run_entry_smoke), NOT once per call to :dll_bundle_recover/:hidden_import_recover
# -- a reintroduced per-call reset would silently wipe an earlier call's own accumulated flags
# on the second pass. An exact occurrence count of the bare reset line catches this: DLLBIND is
# reset twice on purpose (the fresh-build-attempt reset plus :run_entry_smoke's own end-of-pass
# trailer, pre-existing); the hidden-import pair is reset once (the fresh-build-attempt reset
# only -- no end-of-pass trailer reset for these two, since HP_PYI_DLLBIND's own precedent never
# needed one either).
$dllbindResetCount   = ([regex]::Matches($AllText, [regex]::Escape('set "HP_PYI_DLLBIND="'))).Count
$hiddenImportsResetCount = ([regex]::Matches($AllText, [regex]::Escape('set "HP_PYI_HIDDEN_IMPORTS="'))).Count
$hidCollectResetCount    = ([regex]::Matches($AllText, [regex]::Escape('set "HP_PYI_HID_COLLECT="'))).Count
$noPerCallResetLeak = ($dllbindResetCount -eq 2) -and ($hiddenImportsResetCount -eq 1) -and ($hidCollectResetCount -eq 1)
# derived requirement (CodeRabbit review finding on PR #421): the second :dll_bundle_recover
# call must be gated on :hidden_import_recover having actually rebuilt something -- otherwise
# it re-scans a log window that hasn't grown since the FIRST :dll_bundle_recover call already
# covered it, for no purpose. HP_HIDDEN_REPAIRED (reset at :hidden_import_recover's own entry,
# before any early-return path, set only where a rebuild is genuinely attempted) is the
# reliable per-call signal for this, mirroring HP_DLL_REPAIRED's identical shape. Also guards
# that HP_LOG_SIZE_BEFORE advances to right before EACH hidden-import rebuild (mirroring
# :dll_bundle_loop's own identical pattern), tightening the second pass's own scan window to
# just the LAST hidden-import rebuild's output. The advance check is scoped to
# :hidden_import_recover's own body (not a whole-file -match) -- CodeRabbit review finding on
# PR #421: the same "for %%Z in (...) do set HP_LOG_SIZE_BEFORE" text already exists in the
# initial build and in :dll_bundle_loop, so an unscoped -match would stay true even if the new
# occurrence inside :hidden_import_loop were deleted, silently defeating the regression guard.
$hiRepairedSet     = $AllText -match [regex]::Escape('set "HP_HIDDEN_REPAIRED=1"')
$hiRepairedReset    = $AllText -match [regex]::Escape('set "HP_HIDDEN_REPAIRED="')
$hiddenRecoverMatch = [regex]::Match($AllText, '(?ms)^:hidden_import_recover\r?\n(?<body>.*?)(?=^:warn_user_code_launch)')
$hiLogSizeAdvance  = $hiddenRecoverMatch.Success -and (
  $hiddenRecoverMatch.Groups['body'].Value -match (
    [regex]::Escape('for %%Z in ("%LOG%") do set "HP_LOG_SIZE_BEFORE=%%~zZ"') +
    '\s*\r?\n\s*"%HP_PY%" %HP_STD_PYI% -m PyInstaller'
  )
)
$dllSecondCallGated = $AllText -match [regex]::Escape('if not "%HP_EXE_EXIT%"=="-1" if defined HP_HIDDEN_REPAIRED call :dll_bundle_recover')
$hasDllBundleSecondPass = $dllSecondCall -and $hiSecondCall -and $dllRebuildHasHid -and $dllRepairedSet -and $dllRepairedCheck -and $noPerCallResetLeak -and $hiRepairedSet -and $hiRepairedReset -and $hiLogSizeAdvance -and $dllSecondCallGated
Write-Result 'batch.dll_bundle.second_pass' 'CLAUDE.md Item 29: a second :dll_bundle_recover pass runs after :hidden_import_recover (gated on HP_HIDDEN_REPAIRED, so it only fires when a rebuild actually happened), threading its own accumulated hidden-import flags through the DLL rebuild, then giving :hidden_import_recover one more bounded pass if a DLL was actually bundled -- with a regression guard on the exact-once-per-fresh-build-attempt reset counts for the three cross-call accumulator variables' $hasDllBundleSecondPass @{ dllSecondCall=$dllSecondCall; hiSecondCall=$hiSecondCall; dllRebuildHasHid=$dllRebuildHasHid; dllRepairedSet=$dllRepairedSet; dllRepairedCheck=$dllRepairedCheck; dllbindResetCount=$dllbindResetCount; hiddenImportsResetCount=$hiddenImportsResetCount; hidCollectResetCount=$hidCollectResetCount; hiRepairedSet=$hiRepairedSet; hiRepairedReset=$hiRepairedReset; hiLogSizeAdvance=$hiLogSizeAdvance; dllSecondCallGated=$dllSecondCallGated }
# derived requirement: docs/open-questions.md item 1 (answered yes) -- the post-flight caveat
# panel surfaces a DLL-specific hint using a real, already-computed fact from :dll_bundle_recover
# (CLAUDE.md Item 24/25/28/29) instead of staying purely generic. A review pass on PR #414 (see
# docs/agent-interconnect.md's DLL-bundling section) required modeling 3 distinct wording states,
# not 1 -- "skipped" (no repair attempted), "failed"/"exhausted" (attempted, did not fully
# resolve), and "repaired" (fixed; this caveat firing anyway means something else is wrong) --
# so guard all three buckets exist, not just that some hint text exists. HP_DLL_HINT_STATE must
# be captured BEFORE :emit_dll_bundle_row's own HP_NDJSON early-return (so the hint still works
# with NDJSON disabled) and reset once per fresh build attempt (alongside the pre-existing
# HP_PYI_HID_COLLECT reset), matching the same cross-call state-leak precedent CLAUDE.md Item 29
# already established for HP_PYI_DLLBIND/HP_PYI_HIDDEN_IMPORTS.
$dllHintResetInInit = $AllText -match (
  [regex]::Escape('set "HP_PYI_HID_COLLECT="') + '(?:.|\r?\n)*?' + [regex]::Escape('set "HP_DLL_HINT_STATE="')
)
$emitRowMatch = [regex]::Match($AllText, '(?ms)^:emit_dll_bundle_row\r?\n(?<body>.*?)(?=^:hidden_import_recover)')
$dllHintSetBeforeNdjsonGate = $false
if ($emitRowMatch.Success) {
  $emitRowBody = $emitRowMatch.Groups['body'].Value
  $dllHintSetIdx = $emitRowBody.IndexOf('set "HP_DLL_HINT_STATE=%~1"')
  $ndjsonGateIdx = $emitRowBody.IndexOf('if not defined HP_NDJSON exit /b 0')
  $dllHintSetBeforeNdjsonGate = ($dllHintSetIdx -ge 0) -and ($ndjsonGateIdx -ge 0) -and ($dllHintSetIdx -lt $ndjsonGateIdx)
}
$pfbCallsDllHint = $AllText -match [regex]::Escape('if defined HP_DLL_HINT_STATE call :pfb_dll_hint')
$dllHintSub = $AllText -match '(?m)^:pfb_dll_hint\r?\n'
$dllHintStates = @('repaired', 'failed_rebuild', 'failed_missing_exe', 'exhausted')
$dllHintStateChecks = $dllHintStates | ForEach-Object { $AllText -match [regex]::Escape('if "%HP_DLL_HINT_STATE%"=="' + $_ + '"') }
$dllHintAllStatesDispatched = ($dllHintStateChecks | Where-Object { -not $_ }).Count -eq 0
$dllHintThreeBuckets = ($AllText -match '(?m)^:pfb_dll_hint_skipped\r?\n') -and ($AllText -match '(?m)^:pfb_dll_hint_failed\r?\n') -and ($AllText -match '(?m)^:pfb_dll_hint_repaired\r?\n')
$hasDllHint = $dllHintResetInInit -and $dllHintSetBeforeNdjsonGate -and $pfbCallsDllHint -and $dllHintSub -and $dllHintAllStatesDispatched -and $dllHintThreeBuckets
Write-Result 'batch.dll_bundle.caveat_hint' 'docs/open-questions.md item 1 (answered yes): post-flight caveat panel surfaces a DLL-specific hint derived from the DLL-bundling repair loop outcome (reset once per fresh build attempt, captured before the HP_NDJSON gate so it still works with NDJSON disabled, dispatched into 3 distinct wording buckets: skipped/failed/repaired)' $hasDllHint @{ resetInInit=$dllHintResetInInit; setBeforeGate=$dllHintSetBeforeNdjsonGate; caveatCalls=$pfbCallsDllHint; subExists=$dllHintSub; allStatesDispatched=$dllHintAllStatesDispatched; threeBuckets=$dllHintThreeBuckets }
# derived requirement: tightly-scoped 30s-kill warning must precede launches that force-stop
# user code (EXE smoke + hidden-import recovery), so users do not lose work in a verification run.
$warnSubCount = ([regex]::Matches($AllText, ':warn_user_code_launch')).Count
$warnMsg = $AllText -match [regex]::Escape('force-stopped after about 30')
$hasKillWarn = ($warnSubCount -ge 3) -and $warnMsg
Write-Result 'batch.smoke.kill_warn' 'REQ-016: scoped force-stop-at-30s warning before EXE smoke + recovery (subroutine defined + called at both kill sites)' $hasKillWarn @{ subCount = $warnSubCount; msg = $warnMsg }
# derived requirement: REQ-021 static syntax pre-flight must stay wired (guard against silent
# deletion). Runtime proof is self.preflight.syntax (selfapps_preflight.ps1) and the two
# self.preflight.pycache.* rows (selfapps_preflight_pycache.ps1). The check runs the emitted
# ~preflight_check.py helper, not py_compile: py_compile writes a .pyc and failed valid programs (Item 83).
$pfSub     = $AllText -match [regex]::Escape('REQ-021: static pre-flight -- check the entry syntax')
$pfCall    = $AllText -match 'call :preflight_compile'
$pfCompile = $AllText -match [regex]::Escape('"%HP_PY%" -I "~preflight_check.py" "%HP_ENTRY%"')
$pfMsg     = $AllText -match [regex]::Escape('[ERROR] REQ-021:')
$pfGuard   = $AllText -match [regex]::Escape('if defined HP_PREFLIGHT_FAILED')
$hasPreflight = $pfSub -and $pfCall -and $pfCompile -and $pfMsg -and $pfGuard
Write-Result 'batch.preflight.compile' 'REQ-021: static syntax pre-flight wired (subroutine + call site + in-memory syntax helper + REQ-021 message + graceful error-state guard)' $hasPreflight @{ sub=$pfSub; call=$pfCall; compile=$pfCompile; msg=$pfMsg; guard=$pfGuard }
# derived requirement: REQ-007 provider-independent build must stay wired -- the EXE build is no
# longer gated out for system mode; system Python builds only behind :system_build_consent_gate.
# Guard against silent reversion to the old "system -> skip build" behavior.
$pbGate    = $AllText -match 'call :system_build_consent_gate'
$pbLabel   = $AllText -match '(?m)^:system_build_consent_gate'
$pbFlag    = $AllText -match [regex]::Escape('set "HP_BUILD_OK=1"')
$pbAnswer  = $AllText -match 'HP_TEST_SYSBUILD_ANSWER'
$pbDecline = $AllText -match [regex]::Escape('system-Python EXE build not consented; skipping PyInstaller packaging')
$pbNoSkip  = -not ($AllText -match [regex]::Escape('System fallback: skipping PyInstaller packaging'))
$hasProviderBuild = $pbGate -and $pbLabel -and $pbFlag -and $pbAnswer -and $pbDecline -and $pbNoSkip
Write-Result 'batch.req007.provider_build' 'REQ-007: provider-independent build wired (system build consent gate + HP_BUILD_OK + CI-safe answer flag); old unconditional system skip removed' $hasProviderBuild @{ gate=$pbGate; label=$pbLabel; flag=$pbFlag; answer=$pbAnswer; decline=$pbDecline; oldSkipRemoved=$pbNoSkip }
# derived requirement: REQ-018 (2b-A) telemetry readout -- the single verification run emits a
# [STATUS] Run Status line (SUCCESS / TIMED OUT / FAILED) that :run_postexec_checkpoint (shipped
# in the 2b-C post-execution checkpoint slice, see batch.postexec.checkpoint below) shows the
# user before offering the elective second run. Guard the three branches against silent removal.
$tmStatus  = $AllText -match [regex]::Escape('[STATUS] Run Status:')
$tmSuccess = $AllText -match [regex]::Escape('Run Status: SUCCESS (Exit Code: 0)')
$tmTimeout = $AllText -match [regex]::Escape('Run Status: TIMED OUT')
$tmFailed  = $AllText -match [regex]::Escape('Run Status: FAILED (Exit Code:')
$hasTelemetry = $tmStatus -and $tmSuccess -and $tmTimeout -and $tmFailed
Write-Result 'batch.smoke.telemetry' 'REQ-018: single-verification telemetry readout wired ([STATUS] Run Status SUCCESS/TIMED OUT/FAILED branches present)' $hasTelemetry @{ status=$tmStatus; success=$tmSuccess; timeout=$tmTimeout; failed=$tmFailed }
# derived requirement: REQ-018 (2b-A.2) single-verification pass. The redundant pre-build
# interpreter smoke and :try_entry_smoke_after_warnfix are removed; the timed EXE smoke is the sole
# verification in the EXE path (and captures the app stdout to ~run.out.txt), while the no-EXE path
# runs the interpreter once via :verify_no_exe_interpreter. Guard against reverting to the double-run.
# The literal 'Set-Content -Path ..\~run.out.txt' this check used to match moved into the emitted
# ~exe_smokerun.ps1 helper (tools/exe_smokerun.ps1, HP_EXE_SMOKERUN base64 payload) as part of the
# live-echo redesign (docs/plan-cli-interactive-verification.md) -- it is no longer plain text in
# run_setup.bat itself, so this now checks the wiring that emits and invokes that helper instead;
# the helper's own capture behavior is verified by tests/test_exe_smokerun.py (PayloadSync +
# FastExit/OutputPaths), a stronger check than a fragile plain-text substring match ever was.
$svNoExeLabel = $AllText -match '(?m)^:verify_no_exe_interpreter'
$svNoExeCall  = $AllText -match 'call :verify_no_exe_interpreter'
$svOldGone    = -not ($AllText -match 'try_entry_smoke_after_warnfix')
$svExeVocab   = $AllText -match [regex]::Escape('Running entry script smoke test via packaged EXE')
$svExeCapture = ($AllText -match [regex]::Escape('call :emit_from_base64 "~exe_smokerun.ps1" HP_EXE_SMOKERUN')) -and ($AllText -match [regex]::Escape('powershell -NoProfile -ExecutionPolicy Bypass -File "~exe_smokerun.ps1"'))
$hasSingleVerify = $svNoExeLabel -and $svNoExeCall -and $svOldGone -and $svExeVocab -and $svExeCapture
Write-Result 'batch.smoke.single_verify' 'REQ-018: single-verification pass wired (no-EXE interpreter subroutine + EXE smoke captures ~run.out.txt + unified vocab); legacy post-warnfix interpreter retry removed' $hasSingleVerify @{ noExeLabel=$svNoExeLabel; noExeCall=$svNoExeCall; oldRemoved=$svOldGone; exeVocab=$svExeVocab; exeCapture=$svExeCapture }
# derived requirement: Slice 2b-C fail-fast probe -- guard against silent removal of the shared
# interactivity determination, the shared probe subroutine, the CI-safe test-forcing override, and
# the top-of-file HP_FASTPATH_USED/HP_SMOKE_RC decoupling fix (the "silent success" bug where a
# fast-path reuse could report full bootstrap success while hiding a real post-probe app failure).
$ffInteractiveSub = $AllText -match '(?m)^:compute_interactive_run'
$ffProbeSub        = $AllText -match '(?m)^:run_failfast_probe'
$ffTestOverride    = $AllText -match 'HP_TEST_FORCE_INTERACTIVE_PROBE'
$ffProbeMs         = $AllText -match [regex]::Escape('set "HP_FAILFAST_PROBE_MS=10000"')
$ffExceededVar     = $AllText -match 'HP_PROBE_EXCEEDED'
$ffDecoupleGuard   = $AllText -match [regex]::Escape('set "HP_FASTPATH_RUN_FAILED=')
$hasFailfastProbe = $ffInteractiveSub -and $ffProbeSub -and $ffTestOverride -and $ffProbeMs -and $ffExceededVar -and $ffDecoupleGuard
Write-Result 'batch.failfast.probe' 'REQ-018 (2b-C): fail-fast probe wired (interactivity subroutine + shared probe subroutine + CI-safe test override + default probe window + HP_PROBE_EXCEEDED state + HP_FASTPATH_USED/HP_SMOKE_RC decoupling guard)' $hasFailfastProbe @{ interactiveSub=$ffInteractiveSub; probeSub=$ffProbeSub; testOverride=$ffTestOverride; probeMs=$ffProbeMs; exceededVar=$ffExceededVar; decoupleGuard=$ffDecoupleGuard }
# derived requirement: Slice 2b-C post-execution checkpoint -- guard against silent removal of
# the checkpoint subroutine, the CI-safe test override, the unconditional prompt echo (so
# prompt-shown assertions never silently stop matching), and both call sites (EXE smoke path
# via :smokerun_ndjson, no-EXE interpreter path via both branches of :verify_no_exe_interpreter).
$cpSub          = $AllText -match '(?m)^:run_postexec_checkpoint'
$cpTestOverride = $AllText -match 'HP_TEST_CHECKPOINT_ANSWER'
$cpPrompt       = $AllText -match [regex]::Escape('Verification finished -- see the Run Status above.')
$cpAccept       = $AllText -match [regex]::Escape('post-execution checkpoint (%HP_CHECKPOINT_SITE%): accepted')
$cpDecline      = $AllText -match [regex]::Escape('post-execution checkpoint (%HP_CHECKPOINT_SITE%): declined')
$cpCallCount    = ([regex]::Matches($AllText, 'call :run_postexec_checkpoint')).Count
$hasCheckpoint = $cpSub -and $cpTestOverride -and $cpPrompt -and $cpAccept -and $cpDecline -and ($cpCallCount -ge 3)
Write-Result 'batch.postexec.checkpoint' 'REQ-018 (2b-C): post-execution checkpoint wired (subroutine + CI-safe test override + unconditional prompt echo + accept/decline log lines + call sites at EXE smoke and both no-EXE interpreter branches)' $hasCheckpoint @{ sub=$cpSub; testOverride=$cpTestOverride; prompt=$cpPrompt; accept=$cpAccept; decline=$cpDecline; callSites=$cpCallCount }
# derived requirement: CLAUDE.md Item 24 -- guard against silent removal of the native-DLL
# recovery loop's NDJSON emission subroutine and its 7 call sites (one per outcome state:
# skipped_nuitka, skipped_non_conda, repaired, unlocatable, exhausted, failed_rebuild,
# failed_missing_exe). A CodeRabbit review finding on PR #414 required a dedicated
# machine-readable record for these outcomes (previously :log console text only).
# "exhausted" (Item 25) was added when a CodeRabbit review round on PR #414 found that hitting
# the 3-iteration cap with a real, locatable candidate still pending was silently reported as
# "repaired" instead of a distinct outcome.
$dbSub        = $AllText -match '(?m)^:emit_dll_bundle_row'
$dbRowId      = $AllText -match [regex]::Escape("id='self.dll_bundle.recover'")
$dbCallCount  = ([regex]::Matches($AllText, 'call :emit_dll_bundle_row')).Count
$dbStates     = @('skipped_nuitka','skipped_non_conda','repaired','unlocatable','exhausted','failed_rebuild','failed_missing_exe')
$dbAllStates  = $true
foreach ($s in $dbStates) { if ($AllText -notmatch [regex]::Escape("call :emit_dll_bundle_row $s")) { $dbAllStates = $false } }
$hasDllBundleRow = $dbSub -and $dbRowId -and $dbAllStates -and ($dbCallCount -ge 7)
Write-Result 'batch.dll_bundle.ndjson' 'CLAUDE.md Item 24/25: native-DLL bundling recovery loop emits a dedicated NDJSON row (self.dll_bundle.recover) for every outcome state (skipped_nuitka/skipped_non_conda/repaired/unlocatable/exhausted/failed_rebuild/failed_missing_exe)' $hasDllBundleRow @{ sub=$dbSub; rowId=$dbRowId; allStates=$dbAllStates; callSites=$dbCallCount }
# derived requirement: CLAUDE.md Item 24 -- an earlier version of HP_DLL_DETECTED_SAFE/
# HP_NEXT_DLL_SAFE/HP_NEXT_DLL_PATH_SAFE's display-only sanitization stripped a literal
# percent sign via cmd.exe's own %VAR:%%=_% doubled-percent substitution idiom (confirmed
# BROKEN live on real Windows CI -- an undocumented cmd.exe parsing quirk), then via inline
# `-Command` text with a lone, unpaired % (confirmed broken a SECOND time, same live-CI method
# -- see docs/agent-lessons-learned.md's ":log echoes UNQUOTED" entry for the full trace of
# both). Root cause both times: literal % text living on a line cmd.exe itself parses. Fixed by
# moving the sanitizer into a real emitted file, tools/dll_pct_sanitize.ps1 -- its own body is
# never parsed by cmd.exe's tokenizer, only the outer `-File "path" arg...` invocation is, and
# that's plain argv with no %-pairing hazard. This fixture now exercises that REAL file (the
# same canonical source run_setup.bat's embedded HP_DLL_PCT_SANITIZE payload is synced from,
# per PayloadSync in tests/test_dll_pct_sanitize.py) under a real cmd.exe + PowerShell child
# process, and additionally proves the actual security property the whole sanitization exists
# for: a raw value shaped like "%SECRET%" must not leak the real SECRET variable's value
# through `call`'s own second cmd.exe expansion pass (see docs/agent-lessons-learned.md's
# "call triggers a second expansion pass" entry) once it has been through this sanitizer.
$dllPctScript = Join-Path $ProjDir 'tools\dll_pct_sanitize.ps1'
$pctFixture = Join-Path $env:TEMP 'verify-percent-sanitizer.cmd'
$pctScript = @'
@echo off
setlocal DisableDelayedExpansion
set "SECRET=must-not-appear"
set "HP_DLL_DETECTED_SAFE=prefix%%SECRET%%suffix^caretend"
powershell -NoProfile -ExecutionPolicy Bypass -File "__PCTSCRIPT__" HP_DLL_DETECTED_SAFE "%TEMP%\pct_safe_out.txt" > nul 2>&1
set "SAFE="
for /f "usebackq delims=" %%X in ("%TEMP%\pct_safe_out.txt") do set "SAFE=%%X"
if exist "%TEMP%\pct_safe_out.txt" del "%TEMP%\pct_safe_out.txt" >nul 2>&1
call :log "%SAFE%"
exit /b
:log
echo %~1
'@
$pctScript = $pctScript.Replace('__PCTSCRIPT__', $dllPctScript)
Set-Content -LiteralPath $pctFixture -Value $pctScript -Encoding Ascii
$pctOutput = ''
$pctExit = 1
try {
  $pctOutput = (& cmd.exe /d /v:off /c $pctFixture | Out-String).Trim()
  $pctExit = $LASTEXITCODE
} catch {
  $pctOutput = "EXCEPTION: $($_.Exception.Message)"
}
Remove-Item -LiteralPath $pctFixture -Force -ErrorAction SilentlyContinue
$hasPctSanitizer = ($pctExit -eq 0) -and ($pctOutput -eq 'prefix_SECRET_suffix_caretend')
Write-Result 'batch.dll_bundle.pct_sanitizer' 'CLAUDE.md Item 24: tools/dll_pct_sanitize.ps1 (the emitted-.ps1 replacement for the DLL-bundle loops _SAFE display sanitization) genuinely strips % and ^ under a real cmd.exe + PowerShell child process, and the sanitized value survives a real call-based second expansion pass without leaking the shadowed SECRET variable (live-executed fixture against the real canonical source, not static reasoning -- this repo previously got cmd.exes own %-handling wrong via reasoning alone, twice)' $hasPctSanitizer @{ output=$pctOutput; exitCode=$pctExit }
$results = Get-Content -LiteralPath $ResultsPath -Encoding ASCII | ForEach-Object { $_ | ConvertFrom-Json }
$fail = @($results | Where-Object { -not $_.pass })
$pass = @($results | Where-Object { $_.pass })
$sb = New-Object System.Text.StringBuilder
$null = $sb.AppendLine("=== Static Test Summary ===")
$null = $sb.AppendLine("run_setup.bat sha256: " + $sha.ToLower())
$null = $sb.AppendLine("PASS: " + $pass.Count + "    FAIL: " + $fail.Count)
if ($BootstrapStatus.state -eq 'no_python_files') {
  $null = $sb.AppendLine("Bootstrap reported no Python files; environment bootstrap skipped.")
}
if ($fail.Count -gt 0) { $null = $sb.AppendLine("---- Failures ----"); foreach ($f in $fail) { $null = $sb.AppendLine(("* " + $f.id + " :: " + $f.desc)) } }
$null = $sb.AppendLine("Artifacts:")
$null = $sb.AppendLine("  tests\~test-results.ndjson")
$null = $sb.AppendLine("  tests\extracted\ (helper sources)")
[IO.File]::WriteAllText($SummaryPath, $sb.ToString(), [Text.Encoding]::ASCII)
if ($fail.Count -gt 0) { exit 1 } else { exit 0 }
