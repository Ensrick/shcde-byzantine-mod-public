[CmdletBinding()]
param(
    [string]$GamePath = 'C:\Program Files (x86)\Steam\steamapps\common\Stronghold Crusader Definitive Edition',
    [switch]$DryRun,
    [string]$SourceCommit = 'HEAD'
)
# Combat audio 0.2.0 installer. Builds from an exported commit, installs one DLL and two sound packs,
# verifies every other BepInEx file is unchanged, writes a receipt and keeps a rollback backup.
# The 0.1.x armor-group repair lived here as -FixArmorSelection; it is installed (units 0.1.44) and
# its recipe stays in armor-patch/ and the 0.1.6 history.
$ErrorActionPreference = 'Stop'
$version = '0.2.0'
$game = [IO.Path]::GetFullPath($GamePath)
$bep = Join-Path $game 'BepInEx'
$target = Join-Path $bep 'plugins\ByzantineCombatAudio'
$dllTarget = Join-Path $target 'ByzantineCombatAudio.dll'
$config = Join-Path $bep 'config\ByzantineCombatAudio.cfg'
$bank = Join-Path $PSScriptRoot 'out\BowShots.dat'
$manifestPath = Join-Path $PSScriptRoot 'out\BowShots.json'
$bankTarget = Join-Path $target 'BowShots.dat'
$shieldBank = Join-Path $PSScriptRoot 'out\ShieldHits.dat'
$shieldManifestPath = Join-Path $PSScriptRoot 'out\ShieldHits.json'
$shieldTarget = Join-Path $target 'ShieldHits.dat'
$receiptPath = Join-Path $PSScriptRoot 'installed.json'
$utf8 = New-Object System.Text.UTF8Encoding($false)
$repo = Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
function Assert-Closed {
    # Win32_Process reliably resolves the full executable name on this host.
    $running = @(Get-CimInstance Win32_Process -Filter "Name = 'Stronghold Crusader Definitive Edition.exe'")
    if ($running.Count -gt 0) { throw 'Close the game before installing combat audio.' }
}
function Sha([string]$path) { (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant() }
function Other-Inventory {
    $items = @(Get-ChildItem -LiteralPath $bep -Recurse -File | Where-Object {
        -not $_.FullName.StartsWith($target + '\', [StringComparison]::OrdinalIgnoreCase) -and
        -not $_.FullName.Equals($config, [StringComparison]::OrdinalIgnoreCase) -and
        $_.Extension -ne '.log' # Logs can be appended by background tooling.
    } | Sort-Object FullName | ForEach-Object { [ordered]@{ path = $_.FullName; bytes = $_.Length; sha256 = (Sha $_.FullName) } })
    ConvertTo-Json -InputObject $items -Depth 4 -Compress
}
function Json([string]$path, $value) { [IO.File]::WriteAllText($path, ($value | ConvertTo-Json -Depth 20), $utf8) }

Assert-Closed
if (-not (Test-Path -LiteralPath (Join-Path $bep 'plugins\000shcdese\SHCDESE.dll'))) { throw 'Script Extender missing.' }
$dotnet = Join-Path $env:ProgramFiles 'dotnet\dotnet.exe'
$sourceId = git -C $repo rev-parse $SourceCommit
if ($LASTEXITCODE -ne 0) { throw 'Cannot resolve committed audio source.' }
$dirtyCode = @(git -C $repo status --porcelain -- runtime/combat-audio/src runtime/combat-audio/checks runtime/combat-audio/ByzantineCombatAudio.csproj)
if ($dirtyCode.Count -gt 0) { throw 'Commit the audio implementation before installation.' }

# Prior state: nothing installed (reset receipt) or a receipted 0.2.x deployment.
$prior = Get-Content -LiteralPath $receiptPath -Raw | ConvertFrom-Json
$known = @()
if ($prior.schema -eq 'byzantine_combat_audio_reset/1') {
    if ((Test-Path -LiteralPath $target) -or (Test-Path -LiteralPath $config)) { throw 'Reset receipt says nothing is installed, but combat audio files exist; inspect them first.' }
} elseif ($prior.schema -eq 'byzantine_combat_audio/2') {
    foreach ($entry in @(@{ p = $dllTarget; h = $prior.dllSha256 }, @{ p = $bankTarget; h = $prior.bow.sha256 }, @{ p = $shieldTarget; h = $prior.shield.sha256 })) {
        if (-not (Test-Path -LiteralPath $entry.p) -or (Sha $entry.p) -ne $entry.h) { throw "Installed file differs from its receipt: $($entry.p)" }
        $known += $entry.p
    }
    $extra = @(Get-ChildItem -LiteralPath $target -Recurse -File | Where-Object { $_.FullName -notin $known })
    if ($extra.Count -gt 0) { throw 'Unknown files in combat audio folder; preserve and inspect them first.' }
} else { throw "Unknown receipt schema '$($prior.schema)'; inspect installed.json first." }

# Build and check from the exported commit, never from the working tree.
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
if ((Get-Item -LiteralPath $candidate).VersionInfo.ProductVersion -notlike "$version*") { throw "Built DLL is not version $version." }
foreach ($p in @($bank, $manifestPath, $shieldBank, $shieldManifestPath)) { if (-not (Test-Path -LiteralPath $p -PathType Leaf)) { throw "Missing sound pack file: $p" } }
$bankHash = Sha $bank
$shieldHash = Sha $shieldBank
if ((Get-Content -LiteralPath $manifestPath -Raw | ConvertFrom-Json).pack_sha256 -ne $bankHash) { throw 'Bow manifest/pack mismatch.' }
if ((Get-Content -LiteralPath $shieldManifestPath -Raw | ConvertFrom-Json).pack_sha256 -ne $shieldHash) { throw 'Shield manifest/pack mismatch.' }
& $dotnet run --project (Join-Path $exportAudio 'checks\Checks.csproj') -c Release -- $bank $manifestPath $shieldBank $shieldManifestPath
if ($LASTEXITCODE -ne 0) { throw 'Production audio checks failed.' }
$candidateHash = Sha $candidate
$native = Join-Path $game 'Stronghold Crusader Definitive Edition_Data\Plugins\x86_64\CrusaderDE.dll'
$nativeHash = Sha $native
$others = Other-Inventory
if ($DryRun) {
    Write-Output "DRY RUN PASS: game closed; $version candidate $candidateHash from $sourceId; bow pack $bankHash; shield pack $shieldHash; other BepInEx files fingerprinted."
    return
}

$backup = Join-Path $PSScriptRoot ('backups\' + (Get-Date -Format 'yyyyMMdd-HHmmss-fff'))
New-Item -ItemType Directory -Path $backup | Out-Null
$hadPlugin = Test-Path -LiteralPath $target
$hadConfig = Test-Path -LiteralPath $config
if ($hadPlugin) { Copy-Item -LiteralPath $target -Destination (Join-Path $backup 'plugin') -Recurse }
if ($hadConfig) { Copy-Item -LiteralPath $config -Destination (Join-Path $backup 'ByzantineCombatAudio.cfg') }
Copy-Item -LiteralPath $receiptPath -Destination (Join-Path $backup 'installed-before.json')
[IO.File]::WriteAllText((Join-Path $backup 'other-files-before.json'), $others, $utf8)
try {
    Assert-Closed
    if (-not $hadPlugin) { New-Item -ItemType Directory -Path $target | Out-Null }
    Copy-Item -LiteralPath $candidate -Destination $dllTarget -Force
    Copy-Item -LiteralPath $bank -Destination $bankTarget -Force
    Copy-Item -LiteralPath $shieldBank -Destination $shieldTarget -Force
    if (-not $hadConfig) {
        [IO.File]::WriteAllText($config, ("[Audio]`r`n`r`n" +
            "# Bow releases rotate four custom and four vanilla recordings. false = vanilla only.`r`nBowCustomRotation = true`r`n`r`n" +
            "# Share of the game's own sword-impact sounds that use a custom blade-on-shield recording instead.`r`n" +
            "# Never adds sounds. 0 = vanilla only, 100 = custom only.`r`nSwordImpactCustomPercent = 50`r`n`r`n" +
            "# Nonfatal melee/projectile pain vocal chance. 100 = vanilla (filter not attached).`r`nNonfatalMeleeHurtPercent = 100`r`n"), $utf8)
    }
    if ((Sha $dllTarget) -ne $candidateHash) { throw 'Installed DLL hash mismatch.' }
    if ((Sha $bankTarget) -ne $bankHash) { throw 'Installed bow pack hash mismatch.' }
    if ((Sha $shieldTarget) -ne $shieldHash) { throw 'Installed shield pack hash mismatch.' }
    if ((Other-Inventory) -cne $others) { throw 'An unrelated BepInEx file changed during installation.' }
    if ((Sha $native) -ne $nativeHash) { throw 'Native game DLL changed during installation.' }
    $receipt = [ordered]@{
        schema = 'byzantine_combat_audio/2'
        installedAt = (Get-Date -Format o)
        version = $version
        sourceCommit = $sourceId
        buildFolder = $buildRelative
        dll = $dllTarget
        dllSha256 = $candidateHash
        config = $config
        configSha256 = (Sha $config)
        backup = $backup
        nativeDllSha256 = $nativeHash
        model = 'swap-only: one hook on MyAudioManager.playSFX; a custom clip may fill a slot the game itself requested; never an extra sound'
        bow = [ordered]@{ path = $bankTarget; sha256 = $bankHash; clips = 4; nativeClips = 4; scope = 'four native + four custom bow releases in one shuffled bag (0.1.3 behaviour)' }
        shield = [ordered]@{ path = $shieldTarget; sha256 = $shieldHash; clips = 7; defaultPercent = 50; scope = 'native sword-impact banks 65/66 (16 clips); configured share swapped for custom blade-on-shield hits' }
        hurt = 'NonfatalMeleeHurtPercent default 100: native melee/projectile pain routes unhooked unless lowered'
        state = 'INSTALLED; listening pending'
    }
    Json $receiptPath $receipt
    Write-Output "INSTALLED: combat audio $version from $sourceId; bows 4 custom + 4 vanilla; sword impacts swap-only. Other BepInEx files and native DLL unchanged. Backup: $backup"
} catch {
    if (Test-Path -LiteralPath $target) { Remove-Item -LiteralPath $dllTarget, $bankTarget, $shieldTarget -ErrorAction SilentlyContinue }
    if ($hadPlugin) { Copy-Item -Path (Join-Path (Join-Path $backup 'plugin') '*') -Destination $target -Force }
    elseif ((Test-Path -LiteralPath $target) -and @(Get-ChildItem -LiteralPath $target -Force).Count -eq 0) { Remove-Item -LiteralPath $target }
    if ($hadConfig) { Copy-Item -LiteralPath (Join-Path $backup 'ByzantineCombatAudio.cfg') -Destination $config -Force }
    elseif (Test-Path -LiteralPath $config) { Remove-Item -LiteralPath $config }
    Copy-Item -LiteralPath (Join-Path $backup 'installed-before.json') -Destination $receiptPath -Force
    throw
}
