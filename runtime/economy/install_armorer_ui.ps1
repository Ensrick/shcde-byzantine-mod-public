[CmdletBinding()]
param(
    [string]$GamePath = 'C:\Program Files (x86)\Steam\steamapps\common\Stronghold Crusader Definitive Edition',
    [switch]$DryRun,
    [switch]$Rollback
)
$ErrorActionPreference = 'Stop'
$gameRoot = [IO.Path]::GetFullPath($GamePath).TrimEnd('\')
$pluginRoot = Join-Path $gameRoot 'BepInEx\plugins'
$target = [IO.Path]::GetFullPath((Join-Path $pluginRoot 'ByzantineArmorerUI'))
$package = Join-Path $PSScriptRoot 'package\ByzantineArmorerUI'
$receiptPath = Join-Path $PSScriptRoot 'armorer_ui_installed.json'
function Assert-Closed {
    if (Get-Process -Name 'Stronghold Crusader Definitive Edition' -ErrorAction SilentlyContinue) {
        throw 'Close the game before installing or rolling back the Armorer GUI.'
    }
}
function Sha([string]$path) { (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant() }
function WriteJson([string]$path, $value) { [IO.File]::WriteAllText($path, ($value | ConvertTo-Json -Depth 12), [Text.UTF8Encoding]::new($false)) }
function Verify-Files([string]$base, $files) {
    $names = [Collections.Generic.HashSet[string]]::new([StringComparer]::OrdinalIgnoreCase)
    foreach ($entry in $files) {
        $relative = [string]$entry.path
        if (-not $relative -or [IO.Path]::IsPathRooted($relative) -or $relative -match '(^|[\\/])\.\.([\\/]|$)' -or -not $names.Add($relative.Replace('/','\'))) { throw 'Unsafe/duplicate manifest path.' }
        $file = Join-Path $base $relative
        if (-not (Test-Path -LiteralPath $file -PathType Leaf) -or (Sha $file) -ne $entry.sha256 -or (Get-Item -LiteralPath $file).Length -ne $entry.bytes) { throw "File verification failed: $file" }
    }
    $actual = @(Get-ChildItem -LiteralPath $base -Recurse -File -Force)
    if ($actual.Count -ne $names.Count -or @($actual | Where-Object { -not $names.Contains($_.FullName.Substring($base.Length+1)) }).Count) { throw 'Unreceipted files in plugin/package.' }
}
if (-not $DryRun) { Assert-Closed }
if (-not (Test-Path -LiteralPath (Join-Path $pluginRoot '000shcdese\SHCDESE.dll'))) { throw 'Installed Script Extender missing.' }
if ($target -ne (Join-Path ([IO.Path]::GetFullPath($pluginRoot)) 'ByzantineArmorerUI')) { throw 'Target escaped its plugin directory.' }
if ($Rollback) {
    $receipt = Get-Content -LiteralPath $receiptPath -Raw | ConvertFrom-Json
    if (-not $receipt.installed -or $receipt.target -ne $target) { throw 'No matching installed Armorer UI receipt.' }
    Verify-Files $target $receipt.files
    if ($DryRun) { Write-Output 'Rollback dry run passed: only ByzantineArmorerUI will be disabled.'; return }
    $backup = Join-Path $PSScriptRoot ('backups\disabled-' + (Get-Date -Format 'yyyyMMdd-HHmmss'))
    if (Test-Path -LiteralPath $backup) { throw 'Backup already exists.' }
    New-Item -ItemType Directory -Path (Split-Path $backup) -Force | Out-Null
    # Absolute source is the verified single plugin directory above, never a computed parent.
    Assert-Closed
    Move-Item -LiteralPath $target -Destination $backup
    $receipt.installed = $false
    $receipt | Add-Member -NotePropertyName rollbackBackup -NotePropertyValue $backup -Force
    WriteJson $receiptPath $receipt
    Write-Output "Armorer UI disabled and preserved at $backup"
    return
}
$manifestPath = Join-Path $PSScriptRoot 'package\manifest.json'
$manifest = Get-Content -LiteralPath $manifestPath -Raw | ConvertFrom-Json
if ($manifest.schema -ne 'byzantine_armorer_ui_package/1') { throw 'Unknown package format.' }
Verify-Files $package $manifest.files
$previousReceipt = $null
$backup = $null
if (Test-Path -LiteralPath $target) {
    # Upgrade only the exact previous receipted plugin; preserve it in a recoverable backup.
    $previousReceipt = Get-Content -LiteralPath $receiptPath -Raw | ConvertFrom-Json
    if (-not $previousReceipt.installed -or $previousReceipt.target -ne $target) { throw 'Existing plugin has no matching install receipt.' }
    Verify-Files $target $previousReceipt.files
    if ($previousReceipt.packageManifestSha256 -eq (Sha $manifestPath)) {
        Verify-Files $target $manifest.files
        Write-Output 'Exact package is already installed; no changes required.'; return
    }
}
if ($DryRun) { Write-Output "Dry run passed: install $($manifest.files.Count) files in $target; verified previous version will be backed up if present."; return }
Assert-Closed
if ($previousReceipt) {
    $backup = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot ('backups\upgrade-' + (Get-Date -Format 'yyyyMMdd-HHmmss-fff'))))
    $backupRoot = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot 'backups')).TrimEnd('\') + '\'
    if (-not $backup.StartsWith($backupRoot,[StringComparison]::OrdinalIgnoreCase) -or (Test-Path -LiteralPath $backup)) { throw 'Unsafe or existing backup path.' }
    New-Item -ItemType Directory -Path (Split-Path $backup) -Force | Out-Null
    Move-Item -LiteralPath $target -Destination $backup
    WriteJson ($backup + '-receipt.json') $previousReceipt
}
New-Item -ItemType Directory -Path $target | Out-Null
try {
foreach ($entry in $manifest.files) {
    $destination = Join-Path $target $entry.path
    New-Item -ItemType Directory -Path (Split-Path $destination) -Force | Out-Null
    Copy-Item -LiteralPath (Join-Path $package $entry.path) -Destination $destination
}
Verify-Files $target $manifest.files
$receipt = [ordered]@{schema='byzantine_armorer_ui_installed/1';installed=$true;version=$manifest.version;installedAt=(Get-Date -Format o);game=$gameRoot;target=$target;packageManifestSha256=(Sha $manifestPath);files=$manifest.files;scope=$manifest.scope;validation=$manifest.checks;liveQA='Not yet loaded/visually verified in game';previousBackup=$backup;rollback='install_armorer_ui.ps1 -Rollback (game closed)'}
WriteJson $receiptPath $receipt
Write-Output "Installed and SHA-256 verified $($manifest.files.Count) Armorer UI files. Next game start loads the plugin."
} catch {
    # Only the brand-new, exact target checked above can reach this recovery path.
    $failedInstall = Join-Path $PSScriptRoot ('backups\failed-' + (Get-Date -Format 'yyyyMMdd-HHmmss-fff'))
    New-Item -ItemType Directory -Path (Split-Path $failedInstall) -Force | Out-Null
    if ($target -ne (Join-Path ([IO.Path]::GetFullPath($pluginRoot)) 'ByzantineArmorerUI')) { throw 'Unsafe recovery target.' }
    Move-Item -LiteralPath $target -Destination $failedInstall
    if ($backup -and (Test-Path -LiteralPath $backup)) {
        Verify-Files $backup $previousReceipt.files
        Move-Item -LiteralPath $backup -Destination $target
        WriteJson $receiptPath $previousReceipt
    }
    throw
}
