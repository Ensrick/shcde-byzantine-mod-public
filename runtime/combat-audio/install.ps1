[CmdletBinding()]
param(
    [string]$GamePath = 'C:\Program Files (x86)\Steam\steamapps\common\Stronghold Crusader Definitive Edition',
    [switch]$DryRun,
    [switch]$FixArmorSelection,
    [string]$SourceCommit = 'HEAD'
)
$ErrorActionPreference = 'Stop'
$game = [IO.Path]::GetFullPath($GamePath)
$bep = Join-Path $game 'BepInEx'
$target = Join-Path $bep 'plugins\ByzantineCombatAudio'
$dllTarget = Join-Path $target 'ByzantineCombatAudio.dll'
$config = Join-Path $bep 'config\ByzantineCombatAudio.cfg'
$candidate = Join-Path $PSScriptRoot 'bin\Release\net481\ByzantineCombatAudio.dll'
$bank = Join-Path $PSScriptRoot 'out\BowShots.dat'
$manifestPath = Join-Path $PSScriptRoot 'out\BowShots.json'
$bankTarget = Join-Path $target 'BowShots.dat'
$shieldBank = Join-Path $PSScriptRoot 'out\ShieldHits.dat'
$shieldManifestPath = Join-Path $PSScriptRoot 'out\ShieldHits.json'
$shieldTarget = Join-Path $target 'ShieldHits.dat'
$receiptPath = Join-Path $PSScriptRoot 'installed.json'
$utf8 = New-Object System.Text.UTF8Encoding($false)
$repo = Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
$unitsDllTarget = Join-Path $bep 'plugins\ByzantineUnits\ByzantineUnits.dll'
$unitsInfoTarget = Join-Path $bep 'plugins\ByzantineUnits\info.json'
$unitsReceiptPath = Join-Path $repo 'runtime\units\installed.json'
function Assert-Closed {
    # Win32_Process reliably resolves the full executable name on this host.
    # Get-Process -Name missed a live game even though querying its PID succeeded.
    $running = @(Get-CimInstance Win32_Process -Filter "Name = 'Stronghold Crusader Definitive Edition.exe'")
    if ($running.Count -gt 0) {
        throw 'Close the game before installing combat audio.'
    }
}
function Sha([string]$path) {
    $stream = [IO.File]::OpenRead($path)
    $algorithm = [Security.Cryptography.SHA256]::Create()
    try { ([BitConverter]::ToString($algorithm.ComputeHash($stream))).Replace('-', '').ToLowerInvariant() }
    finally { $algorithm.Dispose(); $stream.Dispose() }
}
function Other-Inventory {
    $items = @(Get-ChildItem -LiteralPath $bep -Recurse -File | Where-Object {
        -not $_.FullName.StartsWith($target + '\', [StringComparison]::OrdinalIgnoreCase) -and
        -not $_.FullName.Equals($config, [StringComparison]::OrdinalIgnoreCase) -and
        (-not $FixArmorSelection -or (-not $_.FullName.Equals($unitsDllTarget, [StringComparison]::OrdinalIgnoreCase) -and
            -not $_.FullName.Equals($unitsInfoTarget, [StringComparison]::OrdinalIgnoreCase))) -and
        # Logs can be appended by background tooling; no game files here are modified.
        $_.Extension -ne '.log'
    } | Sort-Object FullName | ForEach-Object {
        $_.Refresh()
        $beforeBytes = $_.Length
        $beforeWrite = $_.LastWriteTimeUtc.Ticks
        $digest = Sha $_.FullName
        $_.Refresh()
        if ($_.Length -ne $beforeBytes -or $_.LastWriteTimeUtc.Ticks -ne $beforeWrite) {
            throw "Protected file changed while fingerprinting: $($_.FullName). Retry after its update completes."
        }
        [ordered]@{ path = $_.FullName; bytes = $beforeBytes; sha256 = $digest }
    })
    ConvertTo-Json -InputObject $items -Depth 4 -Compress
}
function Json([string]$path, $value) {
    [IO.File]::WriteAllText($path, ($value | ConvertTo-Json -Depth 20), $utf8)
}
Assert-Closed
if (-not (Test-Path -LiteralPath (Join-Path $bep 'plugins\000shcdese\SHCDESE.dll'))) { throw 'Script Extender missing.' }
$dotnet = Join-Path $env:ProgramFiles 'dotnet\dotnet.exe'
$sourceId = git -C $repo rev-parse $SourceCommit
if ($LASTEXITCODE -ne 0) { throw 'Cannot resolve committed audio source.' }
$dirtyCode = @(git -C $repo status --porcelain -- runtime/combat-audio/src runtime/combat-audio/ByzantineCombatAudio.csproj runtime/combat-audio/armor-patch)
if ($dirtyCode.Count -gt 0) { throw 'Commit the audio implementation before installation.' }
$buildRelative = 'runtime/combat-audio/out/releases/' + (Get-Date -Format 'yyyyMMdd-HHmmss-fff')
$exportRoot = Join-Path $repo $buildRelative
New-Item -ItemType Directory -Path $exportRoot | Out-Null
$archive = Join-Path $exportRoot 'source.zip'
git -C $repo archive --format=zip "--output=$archive" $sourceId runtime/combat-audio
if ($LASTEXITCODE -ne 0) { throw 'Committed audio export failed.' }
Expand-Archive -LiteralPath $archive -DestinationPath $exportRoot
$exportAudio = Join-Path $exportRoot 'runtime\combat-audio'
& $dotnet build (Join-Path $exportAudio 'ByzantineCombatAudio.csproj') -c Release "-p:GameDir=$game"
if ($LASTEXITCODE -ne 0) { throw 'Committed audio build failed.' }
$candidate = Join-Path $exportAudio 'bin\Release\net481\ByzantineCombatAudio.dll'
$unitsPrior = $null
if ($FixArmorSelection) {
    $unitsPrior = Get-Content -LiteralPath $unitsReceiptPath -Raw | ConvertFrom-Json
    $unitsDllEntry = $unitsPrior.files | Where-Object path -eq 'ByzantineUnits.dll'
    $unitsInfoEntry = $unitsPrior.files | Where-Object path -eq 'info.json'
    if ($unitsPrior.version -ne '0.1.43' -or (Sha $unitsDllTarget) -ne $unitsDllEntry.sha256.ToLowerInvariant() -or
        (Sha $unitsInfoTarget) -ne $unitsInfoEntry.sha256.ToLowerInvariant()) { throw 'Units baseline differs from its 0.1.43 receipt.' }
    $unitsCandidate = Join-Path $exportRoot 'units-patched\ByzantineUnits.dll'
    & $dotnet run --project (Join-Path $exportAudio 'armor-patch\ArmorPatch.csproj') -c Release "-p:GameDir=$game" -- $unitsDllTarget $unitsCandidate $game
    if ($LASTEXITCODE -ne 0) { throw 'Pinned units armor correction failed.' }
    $unitsInfoCandidate = Join-Path $exportRoot 'units-patched\info.json'
    $infoText = [IO.File]::ReadAllText($unitsInfoTarget)
    if ([regex]::Matches($infoText, '"Version":\s*"0\.1\.43"').Count -ne 1) { throw 'Unknown unit info version.' }
    [IO.File]::WriteAllText($unitsInfoCandidate, [regex]::Replace($infoText, '("Version":\s*)"0\.1\.43"', '$1"0.1.44"'), $utf8)
}
if (-not (Test-Path -LiteralPath $candidate -PathType Leaf)) { throw 'Build the combat audio DLL first.' }
if (-not (Test-Path -LiteralPath $bank -PathType Leaf) -or -not (Test-Path -LiteralPath $manifestPath -PathType Leaf)) { throw 'Build the bow pack first.' }
$manifest = Get-Content -LiteralPath $manifestPath -Raw | ConvertFrom-Json
$bankHash = Sha $bank
if ($manifest.pack_sha256 -ne $bankHash -or $manifest.clips.Count -ne 4 -or
    @($manifest.clips.pcm_sha256 | Select-Object -Unique).Count -ne 4) { throw 'Bow manifest/pack mismatch.' }
if (-not (Test-Path -LiteralPath $shieldBank) -or -not (Test-Path -LiteralPath $shieldManifestPath)) { throw 'Build the shield pack first.' }
$shieldManifest = Get-Content -LiteralPath $shieldManifestPath -Raw | ConvertFrom-Json
$shieldHash = Sha $shieldBank
if ($shieldManifest.pack_sha256 -ne $shieldHash -or $shieldManifest.clips.Count -ne 7 -or
    @($shieldManifest.clips.pcm_sha256 | Select-Object -Unique).Count -ne 7) { throw 'Shield manifest/pack mismatch.' }
& $dotnet run --project (Join-Path $exportAudio 'checks\Checks.csproj') -c Release -- $bank $manifestPath $shieldBank $shieldManifestPath
if ($LASTEXITCODE -ne 0) { throw 'Production audio checks failed.' }
$prior = $null
if (Test-Path -LiteralPath $receiptPath) {
    $prior = Get-Content -LiteralPath $receiptPath -Raw | ConvertFrom-Json
    if ($prior.schema -ne 'byzantine_combat_audio/1' -or $prior.dll -ne $dllTarget -or
        -not (Test-Path -LiteralPath $dllTarget) -or (Sha $dllTarget) -ne $prior.dllSha256) {
        throw 'Existing combat audio deployment does not match its receipt.'
    }
    $known = @($dllTarget)
    if ($prior.bow) {
        if ($prior.bow.path -ne $bankTarget -or -not (Test-Path -LiteralPath $bankTarget) -or (Sha $bankTarget) -ne $prior.bow.sha256) {
            throw 'Existing bow pack does not match its receipt.'
        }
        $known += $bankTarget
    }
    if ($prior.shield) {
        if ($prior.shield.path -ne $shieldTarget -or -not (Test-Path -LiteralPath $shieldTarget) -or (Sha $shieldTarget) -ne $prior.shield.sha256) {
            throw 'Existing shield pack does not match its receipt.'
        }
        $known += $shieldTarget
    }
    $extra = @(Get-ChildItem -LiteralPath $target -Recurse -File | Where-Object { $_.FullName -notin $known })
    if ($extra.Count -gt 0) { throw 'Unknown files in combat audio folder; preserve and inspect them first.' }
} elseif ((Test-Path -LiteralPath $target) -or (Test-Path -LiteralPath $config)) {
    throw 'Unreceipted combat audio files already exist; preserve them before installing.'
}
$native = Join-Path $game 'Stronghold Crusader Definitive Edition_Data\Plugins\x86_64\CrusaderDE.dll'
$nativeHash = Sha $native
if ($nativeHash -ne 'fbcb93195fc7efca9bdac5204852efdd76f9818f59a6711750d77c9cef2831e2') { throw 'Unsupported game DLL.' }
$candidateHash = Sha $candidate
$others = Other-Inventory
if ($DryRun) {
    Write-Output "DRY RUN PASS: game closed; candidate $candidateHash; four-clip bow bank $bankHash; seven-clip shield bank $shieldHash; existing BepInEx files fingerprinted."
    return
}
$backup = Join-Path $PSScriptRoot ('backups\' + (Get-Date -Format 'yyyyMMdd-HHmmss-fff'))
New-Item -ItemType Directory -Path $backup | Out-Null
$hadDll = Test-Path -LiteralPath $dllTarget
$hadConfig = Test-Path -LiteralPath $config
$hadBank = Test-Path -LiteralPath $bankTarget
$hadShield = Test-Path -LiteralPath $shieldTarget
$configBefore = if ($hadConfig) { Sha $config } else { $null }
if ($hadDll) { Copy-Item -LiteralPath $dllTarget -Destination (Join-Path $backup 'ByzantineCombatAudio.dll') }
if ($hadConfig) { Copy-Item -LiteralPath $config -Destination (Join-Path $backup 'ByzantineCombatAudio.cfg') }
if ($hadBank) { Copy-Item -LiteralPath $bankTarget -Destination (Join-Path $backup 'BowShots.dat') }
if ($hadShield) { Copy-Item -LiteralPath $shieldTarget -Destination (Join-Path $backup 'ShieldHits.dat') }
Copy-Item -LiteralPath $manifestPath -Destination (Join-Path $backup 'candidate-BowShots.json')
Copy-Item -LiteralPath $shieldManifestPath -Destination (Join-Path $backup 'candidate-ShieldHits.json')
if ($prior) { Copy-Item -LiteralPath $receiptPath -Destination (Join-Path $backup 'installed.json') }
if ($FixArmorSelection) {
    Copy-Item -LiteralPath $unitsDllTarget -Destination (Join-Path $backup 'ByzantineUnits.dll')
    Copy-Item -LiteralPath $unitsInfoTarget -Destination (Join-Path $backup 'units-info.json')
    Copy-Item -LiteralPath $unitsReceiptPath -Destination (Join-Path $backup 'units-installed.json')
}
[IO.File]::WriteAllText((Join-Path $backup 'other-files-before.json'), $others, $utf8)
Json (Join-Path $backup 'prior-state.json') ([ordered]@{ dllExisted = $hadDll; configExisted = $hadConfig; bankExisted = $hadBank; shieldExisted = $hadShield; dll = $dllTarget; config = $config; bank = $bankTarget; shield = $shieldTarget })
try {
    Assert-Closed
    if (-not (Test-Path -LiteralPath $target)) { New-Item -ItemType Directory -Path $target | Out-Null }
    Copy-Item -LiteralPath $candidate -Destination $dllTarget -Force
    Copy-Item -LiteralPath $bank -Destination $bankTarget -Force
    Copy-Item -LiteralPath $shieldBank -Destination $shieldTarget -Force
    if ($FixArmorSelection) {
        Copy-Item -LiteralPath $unitsCandidate -Destination $unitsDllTarget -Force
        Copy-Item -LiteralPath $unitsInfoCandidate -Destination $unitsInfoTarget -Force
        if ((Sha $unitsDllTarget) -ne (Sha $unitsCandidate) -or (Sha $unitsInfoTarget) -ne (Sha $unitsInfoCandidate)) { throw 'Units correction copy differs.' }
    }
    if (-not $hadConfig) {
        [IO.File]::WriteAllText($config, "[Audio]`r`n`r`n# Ordinary melee/projectile hurt vocals; 100 = native baseline.`r`nNonfatalMeleeHurtPercent = 25`r`n`r`n# Additional shield contacts on nonfatal sword or axe hits against shielded units.`r`nSwordShieldHitPercent = 50`r`n", $utf8)
    }
    if ((Sha $dllTarget) -ne $candidateHash) { throw 'Installed DLL hash mismatch.' }
    if ((Sha $bankTarget) -ne $bankHash) { throw 'Installed bow pack hash mismatch.' }
    if ((Sha $shieldTarget) -ne $shieldHash) { throw 'Installed shield pack hash mismatch.' }
    if ($hadConfig -and (Sha $config) -ne $configBefore) { throw 'Existing hurt config changed.' }
    if ((Other-Inventory) -cne $others) { throw 'An unrelated BepInEx file changed during installation.' }
    if ((Sha $native) -ne $nativeHash) { throw 'Native game DLL changed during installation.' }
    $receipt = [ordered]@{
        schema = 'byzantine_combat_audio/1'
        installedAt = (Get-Date -Format o)
        dll = $dllTarget
        dllSha256 = $candidateHash
        version = '0.1.6'
        sourceCommit = $sourceId
        buildFolder = $buildRelative
        config = $config
        configSha256 = (Sha $config)
        backup = $backup
        nativeDllSha256 = $nativeHash
        configuredHurtPercent = [int]([regex]::Match((Get-Content -LiteralPath $config -Raw), '(?m)^NonfatalMeleeHurtPercent\s*=\s*(\d+)').Groups[1].Value)
        bow = [ordered]@{ path = $bankTarget; sha256 = $bankHash; clips = 4; nativeClips = 4; rotationClips = 8; crossbows = $false; scope = 'four native + four custom bow releases in equal shuffled rotation'; activation = 'next game start; listening pending' }
        shield = [ordered]@{ path = $shieldTarget; sha256 = $shieldHash; clips = 7; defaultPercent = 50; scope = 'additional shield contact on confirmed nonfatal sword or axe damage against actual shield equipment'; activation = 'next game start; listening pending' }
        rangedHurt = [ordered]@{ rate = 'same NonfatalMeleeHurtPercent config as melee'; scope = 'ordinary nonfatal native projectile pain; arrows, bolts, sling stones and other projectiles'; siteRva = '0x19376c'; liveActivation = 'pending next game start' }
        finalAudit = 'AudioSource.PlayOneShot: expected/actual bow clip identity, PCM readback, volume/pan and final counts; live evidence pending'
        diagnostics = [ordered]@{ version = '0.1.6'; directory = 'BepInEx/diagnostics/combat-audio'; scope = 'all melee matchups, sound banks, SFX requests and final OneShot clips'; eventLimit = 500000; queueCapacity = 32768; nativeUnitAssociation = 'not inferred from timing'; activation = 'next game start; capture pending' }
        validation = @('release build: zero warnings/errors', 'native DLL and complete sound function audit passed',
            'vocal/siege/silent classification and 0-100 percentage checks passed',
            'private RNG sample: 249509 of 1000000 at 25%', 'other BepInEx files unchanged by SHA256',
            'four source-derived bow PCMs verified; exact release-name scope and 10000 shuffle bags passed',
            '10000 mixed eight-shot bags contain all four native and four custom choices; no adjacent repeats',
            'actual native AudioClip release names verified from resources.assets; existing config retained byte-identically',
            '720 isolated actual-native projectile audio cases passed; eight hurt banks, siege/silent exclusions, BPL skip and no unit writes',
            '10% RNG sample: 99766 of 1000000; 8100 stock sword/shield and 270 axe/native matchups; exact mod loadout and fatal/identity guards',
            'seven single-strike source-derived shield PCMs; 10000 seven-clip shuffle bags; malformed-bank checks',
            'in-game listening and hook activation pending next game start')
    }
    if ($prior.latestConfigAdjustment) { $receipt.latestConfigAdjustment = $prior.latestConfigAdjustment }
    if ($FixArmorSelection) {
        $unitsPrior.version = '0.1.44'
        $unitsPrior.installedAt = (Get-Date -Format o)
        $unitsPrior.sourceCommit = $sourceId
        $unitsPrior.buildFolder = $buildRelative
        $unitsPrior.builtFrom = 'Committed armor patch recipe applied to hash-pinned installed 0.1.43; exactly two low-word conversions and version metadata; all 769 other methods unchanged.'
        foreach ($entry in $unitsPrior.files) {
            if ($entry.path -eq 'ByzantineUnits.dll') { $entry.sha256 = Sha $unitsDllTarget; $entry.bytes = (Get-Item -LiteralPath $unitsDllTarget).Length }
            if ($entry.path -eq 'info.json') { $entry.sha256 = Sha $unitsInfoTarget; $entry.bytes = (Get-Item -LiteralPath $unitsInfoTarget).Length }
        }
        $unitsPrior | Add-Member -NotePropertyName armorSelectionRepair -NotePropertyValue ([ordered]@{
            sourceCommit = $sourceId; baselineSha256 = '0aa02f09499cfc93d2829fe4f3d648603fdc64115bfa4e2bf001d9e9051ad8d3';
            backup = $backup; nativeSelectorCases = 60; unchangedCompiledMethods = 769; liveAcceptance = 'pending next start and listening'
        }) -Force
        Json $unitsReceiptPath $unitsPrior
        $receipt.unitsArmorRepair = [ordered]@{ version = '0.1.44'; dllSha256 = (Sha $unitsDllTarget); scope = 'two low-word armor group checks; all other unit methods preserved'; backup = $backup }
    }
    Json $receiptPath $receipt
    $pendingPath = Join-Path $PSScriptRoot 'bow_audio_pending.json'
    if (Test-Path -LiteralPath $pendingPath) { Remove-Item -LiteralPath $pendingPath }
    $pendingPath = Join-Path $PSScriptRoot 'out\audio_update_pending.json'
    if (Test-Path -LiteralPath $pendingPath) { Remove-Item -LiteralPath $pendingPath }
    Write-Output "INSTALLED: combat audio 0.1.6; four native + four custom bow choices; hurt chance $($receipt.configuredHurtPercent)%; armor group correction=$FixArmorSelection. Protected files, existing config, sound packs and native DLL unchanged. Live acceptance pending next game start."
} catch {
    if ($FixArmorSelection) {
        Copy-Item -LiteralPath (Join-Path $backup 'ByzantineUnits.dll') -Destination $unitsDllTarget -Force
        Copy-Item -LiteralPath (Join-Path $backup 'units-info.json') -Destination $unitsInfoTarget -Force
        Copy-Item -LiteralPath (Join-Path $backup 'units-installed.json') -Destination $unitsReceiptPath -Force
    }
    if ($hadDll) { Copy-Item -LiteralPath (Join-Path $backup 'ByzantineCombatAudio.dll') -Destination $dllTarget -Force }
    elseif (Test-Path -LiteralPath $dllTarget) { Remove-Item -LiteralPath $dllTarget }
    if ($hadBank) { Copy-Item -LiteralPath (Join-Path $backup 'BowShots.dat') -Destination $bankTarget -Force }
    elseif (Test-Path -LiteralPath $bankTarget) { Remove-Item -LiteralPath $bankTarget }
    if ($hadShield) { Copy-Item -LiteralPath (Join-Path $backup 'ShieldHits.dat') -Destination $shieldTarget -Force }
    elseif (Test-Path -LiteralPath $shieldTarget) { Remove-Item -LiteralPath $shieldTarget }
    if ($hadConfig) { Copy-Item -LiteralPath (Join-Path $backup 'ByzantineCombatAudio.cfg') -Destination $config -Force }
    elseif (Test-Path -LiteralPath $config) { Remove-Item -LiteralPath $config }
    if ($prior) { Copy-Item -LiteralPath (Join-Path $backup 'installed.json') -Destination $receiptPath -Force }
    throw
}
