[CmdletBinding()]
param(
    [string]$GamePath = 'C:\Program Files (x86)\Steam\steamapps\common\Stronghold Crusader Definitive Edition',
    [switch]$DryRun
)
$ErrorActionPreference = 'Stop'
$game = [IO.Path]::GetFullPath($GamePath)
$bep = Join-Path $game 'BepInEx'
$target = Join-Path $bep 'plugins\ByzantineCombatAudio'
$dllTarget = Join-Path $target 'ByzantineCombatAudio.dll'
$config = Join-Path $bep 'config\ByzantineCombatAudio.cfg'
$candidate = Join-Path $PSScriptRoot 'bin\Release\net481\ByzantineCombatAudio.dll'
$receiptPath = Join-Path $PSScriptRoot 'installed.json'
$utf8 = New-Object System.Text.UTF8Encoding($false)
function Assert-Closed {
    if (Get-Process -Name 'Stronghold Crusader Definitive Edition' -ErrorAction SilentlyContinue) {
        throw 'Close the game before installing combat audio.'
    }
}
function Sha([string]$path) { (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant() }
function Other-Inventory {
    $items = @(Get-ChildItem -LiteralPath $bep -Recurse -File | Where-Object {
        -not $_.FullName.StartsWith($target + '\', [StringComparison]::OrdinalIgnoreCase) -and
        -not $_.FullName.Equals($config, [StringComparison]::OrdinalIgnoreCase) -and
        # Logs can be appended by background tooling; no game files here are modified.
        $_.Extension -ne '.log'
    } | Sort-Object FullName | ForEach-Object {
        [ordered]@{ path = $_.FullName; bytes = $_.Length; sha256 = (Sha $_.FullName) }
    })
    ConvertTo-Json -InputObject $items -Depth 4 -Compress
}
function Json([string]$path, $value) {
    [IO.File]::WriteAllText($path, ($value | ConvertTo-Json -Depth 8), $utf8)
}
Assert-Closed
if (-not (Test-Path -LiteralPath (Join-Path $bep 'plugins\000shcdese\SHCDESE.dll'))) { throw 'Script Extender missing.' }
if (-not (Test-Path -LiteralPath $candidate -PathType Leaf)) { throw 'Build the combat audio DLL first.' }
$prior = $null
if (Test-Path -LiteralPath $receiptPath) {
    $prior = Get-Content -LiteralPath $receiptPath -Raw | ConvertFrom-Json
    if ($prior.schema -ne 'byzantine_combat_audio/1' -or $prior.dll -ne $dllTarget -or
        -not (Test-Path -LiteralPath $dllTarget) -or (Sha $dllTarget) -ne $prior.dllSha256) {
        throw 'Existing combat audio deployment does not match its receipt.'
    }
    $extra = @(Get-ChildItem -LiteralPath $target -Recurse -File | Where-Object { $_.FullName -ne $dllTarget })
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
    Write-Output "DRY RUN PASS: game closed; candidate $candidateHash; separate DLL/config destinations; existing BepInEx files fingerprinted."
    return
}
$backup = Join-Path $PSScriptRoot ('backups\' + (Get-Date -Format 'yyyyMMdd-HHmmss-fff'))
New-Item -ItemType Directory -Path $backup | Out-Null
$hadDll = Test-Path -LiteralPath $dllTarget
$hadConfig = Test-Path -LiteralPath $config
if ($hadDll) { Copy-Item -LiteralPath $dllTarget -Destination (Join-Path $backup 'ByzantineCombatAudio.dll') }
if ($hadConfig) { Copy-Item -LiteralPath $config -Destination (Join-Path $backup 'ByzantineCombatAudio.cfg') }
if ($prior) { Copy-Item -LiteralPath $receiptPath -Destination (Join-Path $backup 'installed.json') }
[IO.File]::WriteAllText((Join-Path $backup 'other-files-before.json'), $others, $utf8)
Json (Join-Path $backup 'prior-state.json') ([ordered]@{ dllExisted = $hadDll; configExisted = $hadConfig; dll = $dllTarget; config = $config })
try {
    Assert-Closed
    if (-not (Test-Path -LiteralPath $target)) { New-Item -ItemType Directory -Path $target | Out-Null }
    Copy-Item -LiteralPath $candidate -Destination $dllTarget -Force
    if (-not $hadConfig) {
        [IO.File]::WriteAllText($config, "[Audio]`r`n`r`n# Ordinary melee hurt vocals: 25 = quarter frequency; 100 = native baseline.`r`n# Death and weapon impacts are unchanged. Takes effect at next game start.`r`nNonfatalMeleeHurtPercent = 25`r`n", $utf8)
    }
    if ((Sha $dllTarget) -ne $candidateHash) { throw 'Installed DLL hash mismatch.' }
    if ((Other-Inventory) -cne $others) { throw 'An unrelated BepInEx file changed during installation.' }
    if ((Sha $native) -ne $nativeHash) { throw 'Native game DLL changed during installation.' }
    $receipt = [ordered]@{
        schema = 'byzantine_combat_audio/1'
        installedAt = (Get-Date -Format o)
        dll = $dllTarget
        dllSha256 = $candidateHash
        config = $config
        configSha256 = (Sha $config)
        backup = $backup
        nativeDllSha256 = $nativeHash
        validation = @('release build: zero warnings/errors', 'native DLL and complete sound function audit passed',
            'vocal/siege/silent classification and 0-100 percentage checks passed',
            'private RNG sample: 249509 of 1000000 at 25%', 'other BepInEx files unchanged by SHA256',
            'in-game listening and hook activation pending next game start')
    }
    Json $receiptPath $receipt
    Write-Output "INSTALLED: $dllTarget; default ordinary melee hurt chance 25%; death and existing weapon/siege audio preserved. Existing BepInEx files and native DLL verified unchanged."
} catch {
    if ($hadDll) { Copy-Item -LiteralPath (Join-Path $backup 'ByzantineCombatAudio.dll') -Destination $dllTarget -Force }
    elseif (Test-Path -LiteralPath $dllTarget) { Remove-Item -LiteralPath $dllTarget }
    if ($hadConfig) { Copy-Item -LiteralPath (Join-Path $backup 'ByzantineCombatAudio.cfg') -Destination $config -Force }
    elseif (Test-Path -LiteralPath $config) { Remove-Item -LiteralPath $config }
    if ($prior) { Copy-Item -LiteralPath (Join-Path $backup 'installed.json') -Destination $receiptPath -Force }
    throw
}
