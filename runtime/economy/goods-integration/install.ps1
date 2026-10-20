[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$GamePath,
    [Parameter(Mandatory)][string]$StagePath,
    [switch]$DryRun
)
$ErrorActionPreference = 'Stop'
$goodsRepo = (git -C $PSScriptRoot rev-parse --show-toplevel).Trim()
if ($LASTEXITCODE -ne 0) { throw 'Run the installer inside this source repository or its staged export.' }
$goodsStage = [IO.Path]::GetFullPath($StagePath)
$goodsGame = [IO.Path]::GetFullPath($GamePath)
$goodsPlan = Get-Content -LiteralPath (Join-Path $goodsStage 'plan.json') -Raw | ConvertFrom-Json
if ($goodsPlan.schema -ne 'medium_goods_stage/1') { throw 'Unknown goods stage schema.' }
if (Get-Process -Name 'Stronghold Crusader Definitive Edition', 'SHCDE' -ErrorAction SilentlyContinue) {
    throw 'The game is running; the prepared candidate is unchanged. Installation requires it closed.'
}
$goodsLockToken = py -3 (Join-Path $goodsRepo 'tools/game_install/install_lock.py') acquire --game $goodsGame --session 'Medium goods integration 0.1.2' --purpose 'Guarded issue58 Medium policy/statistics installation'
if ($LASTEXITCODE -ne 0) { throw 'Another session owns the shared game install; retain the prepared stage.' }
$goodsOldLockEnvironment = $env:BYZANTINE_INSTALL_LOCK_TOKEN
$env:BYZANTINE_INSTALL_LOCK_TOKEN = $goodsLockToken
try {
foreach ($goodsDependency in $goodsPlan.dependencies.PSObject.Properties) {
    $goodsCurrentHash = (Get-FileHash -LiteralPath (Join-Path $goodsGame $goodsDependency.Name) -Algorithm SHA256).Hash.ToLowerInvariant()
    if ($goodsCurrentHash -cne $goodsDependency.Value) { throw ('Shared dependency changed since staging: ' + $goodsDependency.Name) }
}
foreach ($goodsFile in $goodsPlan.files) {
    $goodsCurrentHash = (Get-FileHash -LiteralPath (Join-Path $goodsStage ('bundle/' + $goodsFile.source)) -Algorithm SHA256).Hash.ToLowerInvariant()
    if ($goodsCurrentHash -cne $goodsFile.sha256) { throw ('Staged file changed: ' + $goodsFile.source) }
}
$goodsExpectedManifest = @($goodsPlan.files) | ConvertTo-Json -Depth 8 -Compress
$goodsActualManifest = @(Get-Content -LiteralPath (Join-Path $goodsStage 'bundle/new-files.json') -Raw | ConvertFrom-Json) | ConvertTo-Json -Depth 8 -Compress
if ($goodsActualManifest -cne $goodsExpectedManifest) { throw 'New-files install manifest differs from the verified plan.' }
$goodsPrivateVersion = Join-Path $goodsStage ('export/runtime/economy/goods-integration/install.ps1')
function Get-GoodsSourceHash([string]$SourcePath) {
    $goodsNormalizedBytes = [Text.Encoding]::UTF8.GetBytes([IO.File]::ReadAllText($SourcePath).Replace("`r`n", "`n"))
    $goodsSourceHasher = [Security.Cryptography.SHA256]::Create()
    try { [BitConverter]::ToString($goodsSourceHasher.ComputeHash($goodsNormalizedBytes)).Replace('-', '') }
    finally { $goodsSourceHasher.Dispose() }
}
if ((Get-GoodsSourceHash $PSCommandPath) -cne (Get-GoodsSourceHash $goodsPrivateVersion)) {
    throw 'Installer bytes differ from the committed export; restage before installing.'
}
pwsh -NoProfile -File (Join-Path $goodsRepo 'tools/dependencies/check_script_extender.ps1') -GamePath $goodsGame -OutputPath (Join-Path $goodsStage 'preinstall-currency.json')
if ($LASTEXITCODE -ne 0) { throw 'Fresh dependency currency gate failed.' }
& (Join-Path $goodsStage 'export/runtime/economy/goods-integration/checks/bin/Release/net481/GoodsChecks.exe') $goodsGame
if ($LASTEXITCODE -ne 0) { throw 'Private contract/production hook checks failed.' }
dotnet (Join-Path $goodsRepo 'tools/abi/AbiCheck/bin/Release/net9.0/AbiCheck.dll') --game $goodsGame --native --quiet
if ($LASTEXITCODE -ne 0) { throw 'Whole installed environment is incompatible before this change.' }
$goodsArguments = @('-3', (Join-Path $goodsRepo 'tools/abi/install_abi_migration.py'), '--game', $goodsGame, '--bundle', (Join-Path $goodsStage 'bundle'))
if ($DryRun) { $goodsArguments += '--dry-run' }
py @goodsArguments
if ($LASTEXITCODE -ne 0) { throw 'Guarded install refused or rolled back; retain the stage and installer output.' }
if (-not $DryRun) {
    dotnet (Join-Path $goodsRepo 'tools/abi/AbiCheck/bin/Release/net9.0/AbiCheck.dll') --game $goodsGame --native --quiet
    if ($LASTEXITCODE -ne 0) { throw 'Post-install ABI failure; roll back through the retained installation receipt before testing.' }
}
} finally {
    $env:BYZANTINE_INSTALL_LOCK_TOKEN = $goodsOldLockEnvironment
    py -3 (Join-Path $goodsRepo 'tools/game_install/install_lock.py') release --game $goodsGame --token $goodsLockToken
    if ($LASTEXITCODE -ne 0) { Write-Error 'The owned install lock could not be released; inspect its journal.' }
}
