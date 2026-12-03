<#
.SYNOPSIS
    One command for a coordinated dependency cohort: the official APIShared package, then the official
    Script Extender bundle with its dependent plugin bundle, under ONE outer game install lock.

.DESCRIPTION
    DEPENDENCY_MAINTENANCE.md: a dependency changes only through its gate, together with its dependents,
    and the game is never handed back between the swap and its rebuilds. The two maintained updaters stay
    the only writers; this script orders them, holds the lock across both (their own lock requests nest,
    install_lock.py), checks everything first and restores the complete previous cohort on any failure.

      -DryRun     every check, no game write: game closed, lock free, committed tools, package digests
                  (SE against the official GitLab registry, APIShared against its provenance), installed
                  baselines and dependent preimages, SE currency, the APIShared updater's own dry run, the
                  dependent installer's dry run, the SE compatibility gate for the FINAL cohort (candidate SE
                  + APIShared DLLs + dependents) and for the INTERMEDIATE cohort (installed SE + APIShared),
                  and a fingerprint of the install. Writes DRYRUN.json under -OutputRoot.
      (default)   the same checks, then: outer lock; update_apishared.py install; update_script_extender.ps1
                  -DependentBundle; candidate hashes and whole-install AbiCheck --native; COHORT_RECEIPT.json;
                  journal; lock release. A failure after the first write restores the previous cohort (the
                  SE updater restores its own part; APIShared by its receipt) and requires the whole install
                  to equal the starting fingerprint again; otherwise the lock is retained.
      -Rollback   undo a completed cohort (-CohortReceipt): the SE transaction's own durable prestate restore
                  (SE, KillSwitch, root files, dependents), then the APIShared receipt rollback, then the
                  starting fingerprint must match. It refuses before writing when files outside the cohort
                  changed since the install (an ordinary play session that rewrote configs); the silent
                  self-test runner puts its runs' changes back, so rollback works after those.

    -GamePath points the same command at a copy of the game (D:\SHCDE-rig\game, a fixture). For any path
    other than the live game, APIShared receipts go to <OutputRoot>\apishared-receipts instead of the
    repository's live record. -FixtureFailAfterApiShared injects an SE-step failure (refused on the live
    game) to exercise the restore path. No game launch, input or window. Run with PowerShell 7.

.EXAMPLE
    pwsh -NoProfile -File tools\dependencies\apply_dependency_cohort.ps1 -Manifest <cohort.json> -OutputRoot <fresh dir> -DryRun
    pwsh -NoProfile -File tools\dependencies\apply_dependency_cohort.ps1 -Manifest <cohort.json> -OutputRoot <fresh dir>
    pwsh -NoProfile -File tools\dependencies\apply_dependency_cohort.ps1 -Rollback -CohortReceipt <dir>\COHORT_RECEIPT.json -OutputRoot <fresh dir>
#>
[CmdletBinding()]
param(
    [string]$Manifest,
    [Parameter(Mandatory)][string]$OutputRoot,
    [string]$GamePath,
    [switch]$DryRun,
    [switch]$Rollback,
    [string]$CohortReceipt,
    [switch]$FixtureFailAfterApiShared,
    [string]$InternalRestoreSe
)
$ErrorActionPreference = 'Stop'
$repo = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..\..'))
$liveGame = 'C:\Program Files (x86)\Steam\steamapps\common\Stronghold Crusader Definitive Edition'
$lockScript = Join-Path $repo 'tools\game_install\install_lock.py'
$apiUpdater = Join-Path $repo 'tools\dependencies\update_apishared.py'
$abiCheck = Join-Path $repo 'tools\abi\AbiCheck\bin\Release\net9.0\AbiCheck.dll'
$selfRelative = 'tools/dependencies/apply_dependency_cohort.ps1'

function Get-Sha([string]$Path) { (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToUpperInvariant() }
function Get-Full([string]$Path) { [IO.Path]::GetFullPath($Path).TrimEnd('\') }
function Write-Json([string]$Path, $Value) {
    [IO.File]::WriteAllText($Path, (ConvertTo-Json -InputObject $Value -Depth 12) + "`n", [Text.UTF8Encoding]::new($false))
}
function Add-Log([string]$Log, [string[]]$Lines) { [IO.File]::AppendAllLines($Log, $Lines, [Text.UTF8Encoding]::new($false)) }
function Assert-GameClosed {
    $p = @(Get-Process | Where-Object { $_.ProcessName -match '(?i)^(SHCDE|Stronghold.*Crusader)' })
    if ($p.Count) { throw "A Stronghold process runs (PID $(($p | ForEach-Object Id) -join ', ')); nothing changed. No process is touched." }
}
function Invoke-Logged([string]$Log, [string]$Exe, [string[]]$Arguments) {
    $ErrorActionPreference = 'Continue'
    $lines = @(& $Exe @Arguments 2>&1 | ForEach-Object { "$_" })
    $code = $LASTEXITCODE
    Add-Log $Log (@("### $Exe $($Arguments -join ' ')") + $lines + @("### exit $code"))
    $lines | ForEach-Object { Write-Host $_ }
    [pscustomobject]@{ Exit = $code; Lines = $lines }
}
# Every file the cohort could touch plus everything the updaters protect; logs excluded.
function Get-Fingerprint([string]$Game) {
    $rows = [Collections.Generic.SortedDictionary[string, string]]::new([StringComparer]::OrdinalIgnoreCase)
    foreach ($rel in 'BepInEx\core', 'BepInEx\config', 'BepInEx\patchers', 'BepInEx\plugins', 'BepInEx\tools') {
        $dir = Join-Path $Game $rel
        if (-not (Test-Path -LiteralPath $dir)) { continue }
        foreach ($f in [IO.Directory]::EnumerateFiles($dir, '*', [IO.SearchOption]::AllDirectories)) {
            if ($f -match '\.log$') { continue }
            $rows[$f.Substring($Game.Length + 1)] = Get-Sha $f
        }
    }
    foreach ($name in 'msvcp140.dll', 'shcde-vanilla.bat', 'shcde-vanilla.sh', 'doorstop_config.ini', 'winhttp.dll') {
        $f = Join-Path $Game $name
        if (Test-Path -LiteralPath $f -PathType Leaf) { $rows[$name] = Get-Sha $f }
    }
    return , $rows
}
function Compare-Fingerprint($Expected, $Actual) {
    $diff = New-Object Collections.Generic.List[string]
    foreach ($k in $Expected.Keys) { if (-not $Actual.ContainsKey($k)) { $diff.Add("missing $k") } elseif ($Actual[$k] -cne $Expected[$k]) { $diff.Add("changed $k") } }
    foreach ($k in $Actual.Keys) { if (-not $Expected.ContainsKey($k)) { $diff.Add("added $k") } }
    return , $diff
}
function Read-Fingerprint([string]$Path) {
    $d = [Collections.Generic.SortedDictionary[string, string]]::new([StringComparer]::OrdinalIgnoreCase)
    (Get-Content -LiteralPath $Path -Raw | ConvertFrom-Json).files.PSObject.Properties | ForEach-Object { $d[$_.Name] = $_.Value }
    return , $d
}
function Save-Fingerprint([string]$Path, $Rows, [string]$Game) {
    $o = [ordered]@{}; foreach ($k in $Rows.Keys) { $o[$k] = $Rows[$k] }
    Write-Json $Path ([ordered]@{ schema = 'dependency_cohort_fingerprint/1'; game = $Game; count = $Rows.Count; files = $o })
}
function Test-CandidateCohort([string]$Game, $Se, $Api, $Dependents) {
    if ((Get-Sha (Join-Path $Game 'BepInEx\plugins\000shcdese\SHCDESE.dll')) -cne ([string]$Se.candidateDllSha256).ToUpperInvariant()) { return $false }
    if ((Get-Sha (Join-Path $Game 'BepInEx\plugins\APIShared_Serp\APIShared.dll')) -cne ([string]$Api.candidateRuntimeSha256).ToUpperInvariant()) { return $false }
    foreach ($d in $Dependents) {
        $t = Join-Path $Game $d.target
        if (-not (Test-Path -LiteralPath $t -PathType Leaf) -or (Get-Sha $t) -cne ([string]$d.installed).ToUpperInvariant()) { return $false }
    }
    return $true
}
# Restore the previous cohort after a completed SE step: SE transaction prestate (SE trees, roots,
# dependents) first, while APIShared is still the candidate it was snapshotted with, then APIShared.
function Invoke-CohortRestore([string]$Game, $Se, [string]$ApiReceipt, $Prestate, [string]$Token, [string]$Dir, [string]$Log) {
    $req = Join-Path $Dir 'restore-se-request.json'
    Write-Json $req ([ordered]@{ game = $Game; backup = $Se.backup; output = $Se.receipt; version = $Se.version
            packageSha256 = $Se.packageSha256; baselineSha256 = $Se.baselineSha256; token = $Token })
    $r = Invoke-Logged $Log 'pwsh' @('-NoProfile', '-NonInteractive', '-File', $PSCommandPath, '-OutputRoot', (Join-Path $Dir 'se-restore-child'), '-InternalRestoreSe', $req)
    if ($r.Exit -ne 0 -or -not ($r.Lines -contains 'SE_PRESTATE_RESTORED')) { throw 'SE prestate restore failed or refused; see the log.' }
    $r = Invoke-Logged $Log 'py' @('-3', $apiUpdater, 'rollback', '--game', $Game, '--receipt', $ApiReceipt)
    if ($r.Exit -ne 0) { throw 'APIShared rollback failed; see the log.' }
    $diff = Compare-Fingerprint $Prestate (Get-Fingerprint $Game)
    if ($diff.Count) { [IO.File]::WriteAllLines((Join-Path $Dir 'restore-differences.txt'), [string[]]$diff); throw "Restored install differs from the prestate in $($diff.Count) file(s)." }
}

# --- Child mode: restore one completed SE transaction from its durable prestate. ---
if ($InternalRestoreSe) {
    $req = Get-Content -LiteralPath $InternalRestoreSe -Raw | ConvertFrom-Json
    . (Join-Path $PSScriptRoot 'check_script_extender.ps1')
    . (Join-Path $PSScriptRoot 'se_update_transaction.ps1')
    # The same three helpers update_script_extender.ps1 defines before it uses the transaction library.
    function Assert-SEGameClosed { if (Get-Process -Name 'Stronghold Crusader Definitive Edition' -ErrorAction SilentlyContinue) { throw 'Game running; restore refused.' } }
    function SEHash([string]$path) { (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash }
    function Assert-SEChild([string]$path, [string]$parent) {
        $full = [IO.Path]::GetFullPath($path); $prefix = [IO.Path]::GetFullPath($parent).TrimEnd('\') + '\'
        if (-not $full.StartsWith($prefix, [StringComparison]::OrdinalIgnoreCase)) { throw 'Resolved dependency path escapes its intended root.' }
    }
    $state = Read-SEUpdatePrestate $req.game $req.backup $req.output $req.version $req.packageSha256 $req.baselineSha256
    Restore-SEUpdatePrestate $state $req.game $req.backup $req.token
    & dotnet $abiCheck --game $req.game --native --quiet
    if ($LASTEXITCODE -ne 0) { throw 'Restored cohort native ABI check failed.' }
    Write-Host 'SE_PRESTATE_RESTORED'
    return
}

if ($PSVersionTable.PSVersion.Major -lt 7) { throw 'Run with PowerShell 7 (pwsh).' }
$out = Get-Full $OutputRoot
if (Test-Path -LiteralPath $out) { throw "Use a fresh -OutputRoot; $out exists." }

# The command and every tool it orders must be committed source.
$dirty = (& git -C $repo status --porcelain -- $selfRelative 'tools/dependencies/update_apishared.py' 'tools/dependencies/update_script_extender.ps1' 'tools/dependencies/se_update_transaction.ps1' 'tools/dependencies/check_script_extender.ps1' 'tools/abi' 'tools/game_install') -join "`n"
if ($LASTEXITCODE -ne 0 -or $dirty) { throw "Dependency tools have uncommitted changes; run only committed tools:`n$dirty" }
$selfCommit = (& git -C $repo log -1 --format=%H -- $selfRelative).Trim()
if (-not $selfCommit) { throw 'This command is not committed.' }

# ---------------------------------------------------------------- Rollback ----
if ($Rollback) {
    if (-not $CohortReceipt) { throw '-Rollback needs -CohortReceipt.' }
    $rcPath = Get-Full $CohortReceipt
    $rc = Get-Content -LiteralPath $rcPath -Raw | ConvertFrom-Json
    if ($rc.schema -cne 'dependency_cohort_install/1') { throw 'Not a dependency cohort receipt.' }
    $game = $rc.game
    if ($GamePath -and (Get-Full $GamePath) -cne $game) { throw 'Receipt game differs from -GamePath.' }
    if ((Get-Sha $rc.prestate.path) -cne $rc.prestate.sha256) { throw 'Prestate fingerprint file changed.' }
    $prestate = Read-Fingerprint $rc.prestate.path
    New-Item -ItemType Directory -Path $out | Out-Null
    $log = Join-Path $out 'rollback.log'
    Assert-GameClosed
    if (-not (Test-CandidateCohort $game $rc.scriptExtender $rc.apiShared $rc.dependents)) { throw 'Installed files are not the cohort this receipt installed; nothing changed.' }
    $token = (& py -3 $lockScript acquire --game $game --session ('apply_dependency_cohort rollback ' + $rc.name) --purpose ('roll back ' + $rc.name) --minutes 120 | Select-Object -Last 1)
    if ($LASTEXITCODE -ne 0 -or -not $token) { throw 'Install lock held by another session; nothing changed.' }
    $savedToken = $env:BYZANTINE_INSTALL_LOCK_TOKEN; $savedReceiptDir = $env:APISHARED_RECEIPT_DIR; $keepLock = $true
    try {
        $env:BYZANTINE_INSTALL_LOCK_TOKEN = $token
        if ($rc.apiShared.receiptDir) { $env:APISHARED_RECEIPT_DIR = $rc.apiShared.receiptDir } else { Remove-Item Env:APISHARED_RECEIPT_DIR -ErrorAction SilentlyContinue }
        try { Invoke-CohortRestore $game $rc.scriptExtender $rc.apiShared.receipt $prestate $token $out $log }
        catch {
            # A refusal before the first restore write leaves the complete candidate cohort: release.
            if (Test-CandidateCohort $game $rc.scriptExtender $rc.apiShared $rc.dependents) { $keepLock = $false }
            throw
        }
        $abi = Invoke-Logged $log 'dotnet' @($abiCheck, '--game', $game, '--native', '--quiet')
        $pass = @($abi.Lines | Where-Object { $_ -like 'PASS:*' } | Select-Object -Last 1)
        if ($abi.Exit -ne 0 -or -not $pass.Count) { throw 'Rolled-back install AbiCheck failed.' }
        Write-Json (Join-Path $out 'ROLLBACK.json') ([ordered]@{ schema = 'dependency_cohort_rollback/1'; atUtc = [DateTimeOffset]::UtcNow.ToString('o'); game = $game
                cohortReceipt = $rcPath; prestateRestoredExactly = $true; prestateFiles = $prestate.Count; abicheck = "$($pass[0])"; commandCommit = $selfCommit; gameStarted = $false })
        & py -3 $lockScript record --game $game --session ('apply_dependency_cohort rollback ' + $rc.name) --summary ("Dependency cohort $($rc.name) rolled back; install equals its prestate ($($prestate.Count) files)") --receipt (Join-Path $out 'ROLLBACK.json') --abicheck "$($pass[0])" | Out-Null
        $keepLock = $false
        Write-Host "ROLLED BACK $($rc.name): install equals the prestate fingerprint; $($pass[0])"
    }
    finally {
        if ($null -ne $savedToken) { $env:BYZANTINE_INSTALL_LOCK_TOKEN = $savedToken } else { Remove-Item Env:BYZANTINE_INSTALL_LOCK_TOKEN -ErrorAction SilentlyContinue }
        if ($null -ne $savedReceiptDir) { $env:APISHARED_RECEIPT_DIR = $savedReceiptDir } else { Remove-Item Env:APISHARED_RECEIPT_DIR -ErrorAction SilentlyContinue }
        if ($keepLock) { Write-Warning "Rollback incomplete: install lock retained with all backups ($out). Do not launch." }
        else { & py -3 $lockScript release --game $game --token $token | Out-Null }
    }
    return
}

# ---------------------------------------------------------------- Apply / DryRun ----
if (-not $Manifest) { throw '-Manifest is required.' }
$manifestPath = Get-Full $Manifest
$m = Get-Content -LiteralPath $manifestPath -Raw | ConvertFrom-Json
if ($m.schema -cne 'dependency_cohort/1') { throw 'Manifest schema must be dependency_cohort/1.' }
$game = Get-Full $(if ($GamePath) { $GamePath } else { $m.game })
$isLive = $game.Equals((Get-Full $liveGame), [StringComparison]::OrdinalIgnoreCase)
if ($FixtureFailAfterApiShared -and $isLive) { throw 'Fixture failure injection is refused on the live game.' }
if ([IO.Path]::GetPathRoot($out) -ne [IO.Path]::GetPathRoot($game)) { throw 'OutputRoot must be on the game drive (the SE backup moves trees atomically).' }
if ($out.StartsWith($game + '\', [StringComparison]::OrdinalIgnoreCase)) { throw 'OutputRoot must be outside the game folder.' }
$se = $m.scriptExtender; $api = $m.apiShared; $dep = Get-Full $m.dependentBundle
New-Item -ItemType Directory -Path $out | Out-Null
$log = Join-Path $out 'cohort.log'
$checks = [ordered]@{}
function Pass([string]$Name, $Detail) { $checks[$Name] = $Detail; Write-Host "CHECK PASS $Name"; Add-Log $log @("CHECK PASS $Name") }

Assert-GameClosed; Pass 'game-closed' $true
$lockStatus = (& py -3 $lockScript status --game $game --tail 1 | Select-Object -First 1)
if ($lockStatus -notmatch '^lock: free') { throw "Install lock is not free: $lockStatus" }
Pass 'install-lock-free' $true
Pass 'committed-command' $selfCommit

# Package digests.
if ((Get-Sha $se.package) -cne ([string]$se.packageSha256).ToUpperInvariant()) { throw 'SE package digest differs from the manifest.' }
$nonce = [Guid]::NewGuid().ToString('N')
$pk = @(Invoke-RestMethod -Uri ('https://gitlab.com/api/v4/projects/74440776/packages?package_type=generic&package_name=shcdese&per_page=100&order_by=created_at&sort=desc&check=' + $nonce) -TimeoutSec 30 -Headers @{ 'Cache-Control' = 'no-cache' } | ForEach-Object { $_ } | Where-Object { $_.name -ceq 'shcdese' -and $_.version -ceq $se.version })
if ($pk.Count -ne 1) { throw 'Official SE package identity missing or ambiguous.' }
$pf = @(Invoke-RestMethod -Uri ('https://gitlab.com/api/v4/projects/74440776/packages/' + $pk[0].id + '/package_files?per_page=100&check=' + $nonce) -TimeoutSec 30 -Headers @{ 'Cache-Control' = 'no-cache' } | ForEach-Object { $_ } | Where-Object { $_.file_name -ceq 'SHCDESE.zip' })
if ($pf.Count -ne 1 -or $pf[0].file_sha256 -ine $se.packageSha256) { throw 'SE package digest differs from the official registry.' }
Pass 'se-package-official' ([ordered]@{ packageId = $pk[0].id; fileId = $pf[0].id; sha256 = $se.packageSha256 })
if ((Get-Sha $api.zip) -cne ([string]$api.zipSha256).ToUpperInvariant() -or (Get-Sha $api.provenance) -cne ([string]$api.provenanceSha256).ToUpperInvariant()) { throw 'APIShared zip/provenance digest differs from the manifest.' }
$prov = Get-Content -LiteralPath $api.provenance -Raw | ConvertFrom-Json
if ($prov.PluginGuid -cne 'APIShared_Serp' -or $prov.Version -cne $api.version -or $prov.Package.Sha256 -ine $api.zipSha256) { throw 'APIShared provenance does not describe this package.' }
Pass 'apishared-package' ([ordered]@{ version = $prov.Version; commit = $prov.Commit; zipSha256 = $api.zipSha256 })

# Installed baselines and dependent preimages.
$seDll = Join-Path $game 'BepInEx\plugins\000shcdese\SHCDESE.dll'
$apiDll = Join-Path $game 'BepInEx\plugins\APIShared_Serp\APIShared.dll'
if ((Get-Sha $seDll) -cne ([string]$se.baselineSha256).ToUpperInvariant()) { throw "Installed SE differs from the planned baseline $($se.baselineSha256)." }
if ((Get-Sha $apiDll) -cne ([string]$api.baselineRuntimeSha256).ToUpperInvariant()) { throw "Installed APIShared differs from the planned baseline $($api.baselineRuntimeSha256)." }
$depRows = @(Get-Content -LiteralPath (Join-Path $dep 'new-files.json') -Raw | ConvertFrom-Json)
foreach ($r in $depRows) {
    $t = Join-Path $game $r.target
    $now = if (Test-Path -LiteralPath $t -PathType Leaf) { Get-Sha $t } else { '' }
    if ($now -cne ([string]$r.replaces).ToUpperInvariant()) { throw "Dependent preimage differs: $($r.target)" }
    if ((Get-Sha (Join-Path $dep $r.source)) -cne ([string]$r.sha256).ToUpperInvariant()) { throw "Dependent candidate differs: $($r.source)" }
}
Pass 'baselines' ([ordered]@{ se = $se.baselineSha256; apiShared = $api.baselineRuntimeSha256; dependents = $depRows.Count })

# Fresh SE currency (the updater repeats this before writing).
. (Join-Path $PSScriptRoot 'check_script_extender.ps1')
$cur = Test-ScriptExtenderCurrency -GamePath $game
if (-not $cur.latestVersion -or [version]$cur.latestVersion -ne [version]($se.version + '.0')) { throw "Official latest SE is $($cur.latestVersion), not $($se.version); replan." }
Pass 'se-currency' ([ordered]@{ latest = $cur.latestVersion; installed = $cur.installedVersion; officialCommit = $cur.officialCommit })

# The two installers' own dry runs.
$r = Invoke-Logged $log 'py' @('-3', $apiUpdater, 'install', '--game', $game, '--zip', $api.zip, '--sha256', $api.zipSha256, '--dry-run')
if ($r.Exit -ne 0 -or -not ($r.Lines -match "^plan: APIShared install $([regex]::Escape($api.version)) \| \d+ existing package members")) { throw 'APIShared updater dry run failed.' }
Pass 'apishared-updater-dry-run' ($r.Lines | Select-Object -Last 1)
$r = Invoke-Logged $log 'py' @('-3', (Join-Path $repo 'tools\abi\install_abi_migration.py'), '--game', $game, '--bundle', $dep, '--dry-run')
if ($r.Exit -ne 0 -or -not ($r.Lines -match '^DRY RUN: every precondition passed')) { throw 'Dependent installer dry run failed.' }
Pass 'dependent-installer-dry-run' ($r.Lines | Select-Object -Last 1)

# Candidate SE extracted with the updater's layout rule; gate bundles from the exact package bytes.
Add-Type -AssemblyName System.IO.Compression.FileSystem
$seStage = Join-Path $out 'se-candidate'
$zip = [IO.Compression.ZipFile]::OpenRead($se.package)
try {
    foreach ($e in $zip.Entries) {
        $n = $e.FullName
        if ($n -match '(^/|:|\\|(^|/)\.\.?(/|$))') { throw 'Unsafe SE archive path.' }
        if ($n -notmatch '^(BepInEx/(plugins/000shcdese/|patchers/SHCDESE.KillSwitch/|config/)|BepInEx/(plugins|patchers)/$|msvcp140\.dll$|shcde-vanilla\.(bat|sh)$)') { throw "SE package layout changed ($n); the updater would refuse." }
        $dst = Join-Path $seStage ($n.Replace('/', '\'))
        if ($n.EndsWith('/')) { New-Item -ItemType Directory -Force -Path $dst | Out-Null; continue }
        New-Item -ItemType Directory -Force -Path (Split-Path $dst) | Out-Null
        [IO.Compression.ZipFileExtensions]::ExtractToFile($e, $dst, $false)
    }
}
finally { $zip.Dispose() }
$candSe = Join-Path $seStage 'BepInEx\plugins\000shcdese'
if ((Get-Sha (Join-Path $candSe 'SHCDESE.dll')) -cne ([string]$se.candidateDllSha256).ToUpperInvariant()) { throw 'Candidate SHCDESE.dll differs from the manifest.' }
Pass 'se-layout-and-candidate' $se.candidateDllSha256
$apiCandidate = $null
function New-GateBundle([string]$Dir, [bool]$WithDependents) {
    New-Item -ItemType Directory -Path $Dir | Out-Null
    $rows = New-Object Collections.Generic.List[object]
    if ($WithDependents) { foreach ($r in $depRows) { Copy-Item -LiteralPath (Join-Path $dep $r.source) -Destination (Join-Path $Dir $r.source); $rows.Add($r) } }
    $z = [IO.Compression.ZipFile]::OpenRead($api.zip)
    try {
        foreach ($e in $z.Entries) {
            # The official APIShared zip stores Windows separators; Python's zipfile (the updater) normalizes them.
            $name = $e.FullName.Replace('\', '/')
            if ($name -notmatch '^BepInEx/plugins/APIShared_Serp/[^/]+\.dll$') { continue }
            $src = 'apishared__' + $name.Substring($name.LastIndexOf('/') + 1)
            [IO.Compression.ZipFileExtensions]::ExtractToFile($e, (Join-Path $Dir $src), $false)
            $t = Join-Path $game ($name.Replace('/', '\'))
            $rows.Add([ordered]@{ target = $name; source = $src; sha256 = Get-Sha (Join-Path $Dir $src); replaces = $(if (Test-Path -LiteralPath $t) { Get-Sha $t } else { $null }); version = $api.version })
        }
    }
    finally { $z.Dispose() }
    Write-Json (Join-Path $Dir 'new-files.json') $rows.ToArray()
}
New-GateBundle (Join-Path $out 'gate-final') $true
New-GateBundle (Join-Path $out 'gate-intermediate') $false
if (-not (Test-Path -LiteralPath (Join-Path $out 'gate-final\apishared__APIShared.dll'))) { throw 'APIShared package has no BepInEx/plugins/APIShared_Serp/APIShared.dll entry.' }
if ((Get-Sha (Join-Path $out 'gate-final\apishared__APIShared.dll')) -cne ([string]$api.candidateRuntimeSha256).ToUpperInvariant()) { throw 'Package APIShared.dll differs from the manifest candidate.' }
foreach ($g in @(@{ Name = 'final'; Se = $candSe; Bundle = (Join-Path $out 'gate-final') }, @{ Name = 'intermediate'; Se = (Join-Path $game 'BepInEx\plugins\000shcdese'); Bundle = (Join-Path $out 'gate-intermediate') })) {
    $r = Invoke-Logged $log 'py' @('-3', (Join-Path $repo 'tools\abi\check_candidate_se.py'), '--game', $game, '--candidate-se', $g.Se, '--bundle', $g.Bundle, '--json', (Join-Path $out ("gate-$($g.Name).json")))
    if ($r.Exit -ne 0 -or -not ($r.Lines -match '^GATE PASS')) { throw "Compatibility gate ($($g.Name) cohort) failed." }
    Pass "gate-$($g.Name)" (@($r.Lines | Where-Object { $_ -match '^(PASS:|ALL .* CHECKS PASSED|Native:)' }))
}
$pre = Get-Fingerprint $game
$prePath = Join-Path $out 'prestate-fingerprint.json'
Save-Fingerprint $prePath $pre $game
Pass 'prestate-fingerprint' ([ordered]@{ files = $pre.Count; sha256 = Get-Sha $prePath })

if ($DryRun) {
    Write-Json (Join-Path $out 'DRYRUN.json') ([ordered]@{ schema = 'dependency_cohort_dryrun/1'; atUtc = [DateTimeOffset]::UtcNow.ToString('o'); result = 'PASS'; game = $game
            manifest = $manifestPath; manifestSha256 = Get-Sha $manifestPath; commandCommit = $selfCommit; checks = $checks; gameWrites = $false })
    Write-Host "DRY RUN PASS: $($checks.Count) checks; nothing in the game was written."
    return
}

# Real transaction under one outer lock.
$dependents = @($depRows | ForEach-Object { [ordered]@{ target = $_.target; before = $_.replaces; installed = $_.sha256; sourceCommit = $_.sourceCommit; version = $_.version } })
$seInfo = [ordered]@{ version = $se.version; receipt = (Join-Path $out 'se-receipt.json'); backup = (Join-Path $out 'se-backup'); packageSha256 = ([string]$se.packageSha256).ToUpperInvariant()
    baselineSha256 = ([string]$se.baselineSha256).ToUpperInvariant(); candidateDllSha256 = ([string]$se.candidateDllSha256).ToUpperInvariant() }
$apiInfo = [ordered]@{ version = $api.version; receipt = $null; receiptDir = $null; candidateRuntimeSha256 = ([string]$api.candidateRuntimeSha256).ToUpperInvariant() }
$token = (& py -3 $lockScript acquire --game $game --session ('apply_dependency_cohort ' + $m.name) --purpose ("install dependency cohort $($m.name)") --minutes 120 | Select-Object -Last 1)
if ($LASTEXITCODE -ne 0 -or -not $token) { throw 'Install lock held by another session; nothing changed.' }
$savedToken = $env:BYZANTINE_INSTALL_LOCK_TOKEN; $savedReceiptDir = $env:APISHARED_RECEIPT_DIR
$keepLock = $false
try {
    $env:BYZANTINE_INSTALL_LOCK_TOKEN = $token
    if ($isLive) { Remove-Item Env:APISHARED_RECEIPT_DIR -ErrorAction SilentlyContinue }
    else { $apiInfo.receiptDir = Join-Path $out 'apishared-receipts'; New-Item -ItemType Directory -Path $apiInfo.receiptDir | Out-Null; $env:APISHARED_RECEIPT_DIR = $apiInfo.receiptDir }
    Assert-GameClosed
    $diff = Compare-Fingerprint $pre (Get-Fingerprint $game)
    if ($diff.Count) { throw "Install changed after the checks ($($diff.Count) files); nothing changed." }

    # 1. APIShared (valid on the installed SE as well: the intermediate gate above).
    $keepLock = $true
    $r = Invoke-Logged $log 'py' @('-3', $apiUpdater, 'install', '--game', $game, '--zip', $api.zip, '--sha256', $api.zipSha256)
    $line = @($r.Lines | Where-Object { $_ -like 'Receipt: *' } | Select-Object -Last 1)
    if ($line.Count) { $apiInfo.receipt = $line[0].Substring(9).Trim(); if (-not [IO.Path]::IsPathRooted($apiInfo.receipt)) { $apiInfo.receipt = Join-Path $repo $apiInfo.receipt } }
    if ($r.Exit -ne 0) {
        if ((Compare-Fingerprint $pre (Get-Fingerprint $game)).Count -eq 0) { $keepLock = $false; throw 'APIShared install failed and restored itself; the install equals its prestate.' }
        throw 'APIShared install failed and the install differs from its prestate; lock retained. Do not launch.'
    }
    if (-not $apiInfo.receipt -or -not (Test-Path -LiteralPath $apiInfo.receipt)) { throw 'APIShared installed but its receipt was not found; lock retained.' }
    Pass 'apishared-installed' ([ordered]@{ receipt = $apiInfo.receipt; sha256 = Get-Sha $apiInfo.receipt })

    # 2. Script Extender with its dependent bundle (its own gate, prestate journal, postchecks, restore).
    $seOk = $false
    if ($FixtureFailAfterApiShared) { Add-Log $log @('FIXTURE: injected SE-step failure') }
    else {
        $r = Invoke-Logged $log 'pwsh' @('-NoProfile', '-NonInteractive', '-File', (Join-Path $PSScriptRoot 'update_script_extender.ps1'), '-GamePath', $game, '-PackagePath', $se.package,
            '-ExpectedVersion', $se.version, '-ExpectedPackageSha256', $se.packageSha256, '-ExpectedBaselineSha256', $se.baselineSha256, '-BackupPath', $seInfo.backup, '-OutputPath', $seInfo.receipt, '-DependentBundle', $dep)
        $seOk = ($r.Exit -eq 0 -and ($r.Lines -match '^INSTALLED official SE'))
        if (-not $seOk -and ($r.Lines -match 'RECOVERY INCOMPLETE|install lock intentionally retained')) { throw 'SE update failed and could not restore itself; lock and backups retained. Do not launch.' }
    }
    if (-not $seOk) {
        $rb = Invoke-Logged $log 'py' @('-3', $apiUpdater, 'rollback', '--game', $game, '--receipt', $apiInfo.receipt)
        if ($rb.Exit -ne 0) { throw 'SE step failed and the APIShared rollback failed; lock retained. Do not launch.' }
        $diff = Compare-Fingerprint $pre (Get-Fingerprint $game)
        if ($diff.Count) { [IO.File]::WriteAllLines((Join-Path $out 'restore-differences.txt'), [string[]]$diff); throw "SE step failed; restored install differs from the prestate in $($diff.Count) file(s); lock retained." }
        $keepLock = $false
        throw 'SE step failed; the complete previous cohort is restored (install equals the prestate fingerprint).'
    }
    Pass 'se-installed' ([ordered]@{ receipt = $seInfo.receipt; sha256 = Get-Sha $seInfo.receipt; backup = $seInfo.backup })

    # 3. Candidate cohort present and the whole install links; otherwise restore everything.
    $pass = @()
    try {
        if (-not (Test-CandidateCohort $game $seInfo $apiInfo $dependents)) { throw 'Installed files differ from the cohort candidates.' }
        $abi = Invoke-Logged $log 'dotnet' @($abiCheck, '--game', $game, '--native', '--quiet', '--json', (Join-Path $out 'final-abicheck.json'))
        $pass = @($abi.Lines | Where-Object { $_ -like 'PASS:*' } | Select-Object -Last 1)
        if ($abi.Exit -ne 0 -or -not $pass.Count -or $pass[0] -notmatch [regex]::Escape("SE $($se.version).0")) { throw 'Whole-install AbiCheck after the cohort failed.' }
    }
    catch {
        $why = $_.Exception.Message
        Invoke-CohortRestore $game $seInfo $apiInfo.receipt $pre $token (Join-Path $out 'postcheck-restore') $log
        $keepLock = $false
        throw "Cohort postcheck failed ($why); the complete previous cohort is restored."
    }
    $receipt = [ordered]@{
        schema = 'dependency_cohort_install/1'; name = $m.name; atUtc = [DateTimeOffset]::UtcNow.ToString('o'); game = $game; commandCommit = $selfCommit
        manifest = $manifestPath; manifestSha256 = Get-Sha $manifestPath
        prestate = [ordered]@{ path = $prePath; sha256 = Get-Sha $prePath; files = $pre.Count }
        apiShared = $apiInfo; scriptExtender = $seInfo; dependents = $dependents
        abicheck = "$($pass[0])"; checks = $checks; gameStarted = $false
        runtimeActivation = 'pending: silent G0/S1/S5 on this install, then the author''s visual/feel review'
        rollback = "pwsh -NoProfile -File tools\dependencies\apply_dependency_cohort.ps1 -Rollback -CohortReceipt `"$out\COHORT_RECEIPT.json`" -OutputRoot <fresh dir on the game drive>"
    }
    $apiInfo.receiptSha256 = Get-Sha $apiInfo.receipt; $seInfo.receiptSha256 = Get-Sha $seInfo.receipt
    Write-Json (Join-Path $out 'COHORT_RECEIPT.json') $receipt
    & py -3 $lockScript record --game $game --session ('apply_dependency_cohort ' + $m.name) --summary ("Dependency cohort $($m.name) installed: APIShared -> $($api.version), Script Extender -> $($se.version), $($depRows.Count) dependent file(s)") --receipt (Join-Path $out 'COHORT_RECEIPT.json') --abicheck "$($pass[0])" | Out-Null
    if ($LASTEXITCODE -ne 0) { throw 'Journal record failed; lock retained.' }
    $keepLock = $false
    Write-Host "INSTALLED dependency cohort $($m.name); $($pass[0]); receipt $out\COHORT_RECEIPT.json; no game launch."
}
finally {
    if ($null -ne $savedToken) { $env:BYZANTINE_INSTALL_LOCK_TOKEN = $savedToken } else { Remove-Item Env:BYZANTINE_INSTALL_LOCK_TOKEN -ErrorAction SilentlyContinue }
    if ($null -ne $savedReceiptDir) { $env:APISHARED_RECEIPT_DIR = $savedReceiptDir } else { Remove-Item Env:APISHARED_RECEIPT_DIR -ErrorAction SilentlyContinue }
    if ($keepLock) { Write-Warning "Install lock retained. Preserve $out and the game; do not launch." }
    else { & py -3 $lockScript release --game $game --token $token | Out-Null }
}
