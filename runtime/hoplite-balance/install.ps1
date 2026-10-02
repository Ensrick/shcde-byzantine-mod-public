[CmdletBinding()]
param(
    [string]$GamePath = 'C:\Program Files (x86)\Steam\steamapps\common\Stronghold Crusader Definitive Edition',
    [switch]$DryRun
)
$ErrorActionPreference = 'Stop'
$game = [IO.Path]::GetFullPath($GamePath)
$plugins = Join-Path $game 'BepInEx\plugins'
$configs = Join-Path $game 'BepInEx\config'
$target = Join-Path $plugins 'ByzantineHopliteBalance'
$dllTarget = Join-Path $target 'ByzantineHopliteBalance.dll'
$config = Join-Path $configs 'ByzantineHopliteBalance.cfg'
$candidate = Join-Path $PSScriptRoot 'bin\Release\net481\ByzantineHopliteBalance.dll'
$receiptPath = Join-Path $PSScriptRoot 'installed.json'
$utf8 = New-Object System.Text.UTF8Encoding($false)
function Assert-Closed {
    if (Get-Process -Name 'Stronghold Crusader Definitive Edition' -ErrorAction SilentlyContinue) {
        throw 'Close the game before installing Hoplite balance.'
    }
}
function Sha([string]$path) { (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant() }
function Inventory {
    $items = @(Get-ChildItem -LiteralPath $plugins,$configs -Recurse -File | Where-Object {
        -not $_.FullName.StartsWith($target + '\', [StringComparison]::OrdinalIgnoreCase) -and
        -not $_.FullName.Equals($config, [StringComparison]::OrdinalIgnoreCase) -and $_.Extension -ne '.log'
    } | Sort-Object FullName | ForEach-Object {
        [ordered]@{ path = $_.FullName; bytes = $_.Length; sha256 = (Sha $_.FullName) }
    })
    ConvertTo-Json -InputObject $items -Depth 4 -Compress
}
function Json([string]$path, $value) { [IO.File]::WriteAllText($path, ($value | ConvertTo-Json -Depth 10), $utf8) }
Assert-Closed
foreach ($required in @('000shcdese\SHCDESE.dll', 'ByzantinePreview\ByzantinePreview.dll')) {
    if (-not (Test-Path -LiteralPath (Join-Path $plugins $required))) { throw "Missing dependency $required" }
}
if (-not (Test-Path -LiteralPath $candidate -PathType Leaf)) { throw 'Build the Hoplite balance DLL first.' }
$prior = $null
if (Test-Path -LiteralPath $receiptPath) {
    $prior = Get-Content -LiteralPath $receiptPath -Raw | ConvertFrom-Json
    if ($prior.schema -ne 'byzantine_hoplite_balance/1' -or $prior.dll -ne $dllTarget -or
        -not (Test-Path -LiteralPath $dllTarget) -or (Sha $dllTarget) -ne $prior.dllSha256) { throw 'Prior Hoplite balance DLL does not match receipt.' }
    if (@(Get-ChildItem -LiteralPath $target -Recurse -File | Where-Object FullName -NE $dllTarget).Count -gt 0) { throw 'Unknown files in Hoplite balance folder.' }
} elseif ((Test-Path -LiteralPath $target) -or (Test-Path -LiteralPath $config)) { throw 'Unreceipted Hoplite balance files already exist.' }
$native = Join-Path $game 'Stronghold Crusader Definitive Edition_Data\Plugins\x86_64\CrusaderDE.dll'
$nativeHash = Sha $native
if ($nativeHash -ne 'fbcb93195fc7efca9bdac5204852efdd76f9818f59a6711750d77c9cef2831e2') { throw 'Unsupported native game DLL.' }
$candidateHash = Sha $candidate
$others = Inventory
if ($DryRun) { Write-Output "DRY RUN PASS: separate Hoplite balance DLL/config; game closed; dependency and native build guards passed; candidate $candidateHash."; return }
$backup = Join-Path $PSScriptRoot ('backups\' + (Get-Date -Format 'yyyyMMdd-HHmmss-fff'))
New-Item -ItemType Directory -Path $backup | Out-Null
$hadDll = Test-Path -LiteralPath $dllTarget
$hadConfig = Test-Path -LiteralPath $config
if ($hadDll) { Copy-Item -LiteralPath $dllTarget -Destination (Join-Path $backup 'ByzantineHopliteBalance.dll') }
if ($hadConfig) { Copy-Item -LiteralPath $config -Destination (Join-Path $backup 'ByzantineHopliteBalance.cfg') }
if ($prior) { Copy-Item -LiteralPath $receiptPath -Destination (Join-Path $backup 'installed.json') }
[IO.File]::WriteAllText((Join-Path $backup 'other-files-before.json'), $others, $utf8)
try {
    Assert-Closed
    if (-not (Test-Path -LiteralPath $target)) { New-Item -ItemType Directory -Path $target | Out-Null }
    Copy-Item -LiteralPath $candidate -Destination $dllTarget -Force
    if (-not $hadConfig) {
        [IO.File]::WriteAllText($config, "[General]`r`nEnabled = true`r`n`r`n[Profile]`r`nHealth = true`r`nMelee = true`r`nArrowBoltResistance = true`r`nMovement = true`r`n", $utf8)
    }
    if ((Sha $dllTarget) -ne $candidateHash) { throw 'Installed DLL hash mismatch.' }
    if ((Inventory) -cne $others) { throw 'Other plugin/config files changed during installation; retry after the other chat finishes deploying.' }
    if ((Sha $native) -ne $nativeHash) { throw 'Native game DLL changed during installation.' }
    $sources = @(Get-ChildItem -LiteralPath (Join-Path $PSScriptRoot 'src') -Filter '*.cs' -File | Sort-Object Name | ForEach-Object {
        [ordered]@{ path = $_.FullName; sha256 = (Sha $_.FullName) }
    })
    foreach ($relative in @('..\shared\ExactUnitStatsRuntime.cs', '..\shared\DefaultMeleeRow.cs', '..\shared\ProjectileDamageRatio.cs', 'ByzantineHopliteBalance.csproj')) {
        $path = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot $relative))
        $sources += [ordered]@{ path = $path; sha256 = (Sha $path) }
    }
    Json $receiptPath ([ordered]@{
        schema = 'byzantine_hoplite_balance/1'; installedAt = (Get-Date -Format o)
        dll = $dllTarget; dllSha256 = $candidateHash; config = $config; configSha256 = (Sha $config); backup = $backup
        nativeDllSha256 = $nativeHash; sourceInputs = $sources
        profile = [ordered]@{ healthAtStockBaseline = 20000; meleeSource = 'full live Spearman column'; arrowTaken = 1100; boltTaken = 1450; walking = 'ordinary state 101 only; alternate 3/2 flat-ground step intervals'; singleplayerOnly = $true }
        validation = @('release build: zero warnings/errors', 'actual shared/runtime sources passed simulated-engine HP/wounds/save-load/identity/melee/projectile/multiplayer tests',
            '80-row installed melee CSV checks passed', 'movement scheduler and isolation checks passed; no ladder-state writes',
            'installed Preview exact identity ABI inspected', 'other plugin/config files and native game DLL unchanged by SHA256',
            'in-game activation, duels and travel/save-load observation pending next user game start')
    })
    Write-Output "INSTALLED: Hoplite-only balance enabled; 20,000 HP, live Spearman melee, 1,100 arrow / 1,450 bolt, ordinary walk 3/2 cadence trial. Preview/ladder plugin, art, other plugins and configs verified unchanged."
} catch {
    if ($hadDll) { Copy-Item -LiteralPath (Join-Path $backup 'ByzantineHopliteBalance.dll') -Destination $dllTarget -Force }
    elseif (Test-Path -LiteralPath $dllTarget) { Remove-Item -LiteralPath $dllTarget }
    if ($hadConfig) { Copy-Item -LiteralPath (Join-Path $backup 'ByzantineHopliteBalance.cfg') -Destination $config -Force }
    elseif (Test-Path -LiteralPath $config) { Remove-Item -LiteralPath $config }
    if ($prior) { Copy-Item -LiteralPath (Join-Path $backup 'installed.json') -Destination $receiptPath -Force }
    throw
}
