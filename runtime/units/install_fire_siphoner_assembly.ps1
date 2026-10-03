<#
.SYNOPSIS
Installs the approved Fire Siphoner atlas, separate nozzle metadata and 0.1.38 runtime.
.DESCRIPTION
Keeps every other unit atlas, icon, sound pack and config byte-identical. Uses
the art installer's full preflight, backs up the previous Fire Siphoner and
runtime, runs offline checks before and after. Never starts or closes the game.
DryRun does not modify the game or receipt. Runtime replacement is needed for
private banks; future art-only revisions can use install_unit_art.ps1 directly.
#>
[CmdletBinding()]
param([Parameter(Mandatory)][string]$AtlasPath,
      [Parameter(Mandatory)][string]$AttachmentsPath,
      [string]$GamePath, [switch]$DryRun)
$ErrorActionPreference='Stop'
. (Join-Path $PSScriptRoot 'common.ps1')
if (-not $GamePath) { $GamePath=$DefaultGamePath }
$paths=Get-UnitsPaths $GamePath
$repo=Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
$AtlasPath=[IO.Path]::GetFullPath($AtlasPath)
$AttachmentsPath=[IO.Path]::GetFullPath($AttachmentsPath)
$dll=Join-Path $PSScriptRoot 'bin\Release\net481\ByzantineUnits.dll'
$info=Join-Path $PSScriptRoot 'info.json'
$checkDll=Join-Path $PSScriptRoot 'checks\bin\Release\net9.0\UnitsChecks.dll'
$newInfo=Get-Content -LiteralPath $info -Raw | ConvertFrom-Json
if ($newInfo.Version -cne '0.1.38' -or
    [Reflection.AssemblyName]::GetAssemblyName($dll).Version -ne [version]'0.1.38.0') {
    throw 'Expected the built 0.1.38 private-animation runtime.'
}
if (-not $DryRun) { Assert-GameClosed }
$receiptSha=Get-Sha $RecordPath
$before=Read-Record
if (-not $before -or -not $before.installed) { throw 'No existing installed ByzantineUnits receipt.' }
$manifestSha=Get-Sha (Join-Path $AtlasPath 'manifest.json')
$attachment=Get-Content -LiteralPath $AttachmentsPath -Raw | ConvertFrom-Json
if ($attachment.schema -cne 'byzantine_fire_siphoner_attachments/1' -or
    $attachment.identity -cne 'byzantine:fire_siphoner' -or
    -not $attachment.separate_effect -or $attachment.fire_baked_into_sprites -or
    @($attachment.frames).Count -ne 3496 -or
    $attachment.atlas_manifest_sha256 -cne $manifestSha.ToLowerInvariant()) {
    throw 'The separate attachment table does not match the complete candidate atlas.'
}
$assemblySha=Get-Sha $dll
$infoSha=Get-Sha $info
$attachmentSha=Get-Sha $AttachmentsPath
# Source/runtime/API checks against current installed art (including old-atlas
# fallback), plus the existing installer's independent complete atlas preflight.
$check=Invoke-Native 'dotnet' @($checkDll,$paths.Game,$PSScriptRoot,(Join-Path $paths.Target 'units'),'installed')
if ($check.ExitCode -ne 0 -or $check.Output -notmatch 'ALL CHECKS PASSED') { throw "Offline preflight failed:`n$($check.Output)" }
& (Join-Path $PSScriptRoot 'install_unit_art.ps1') -Unit FireSiphoner -AtlasPath $AtlasPath -GamePath $paths.Game -DryRun
if ((Get-Sha $RecordPath) -cne $receiptSha) { throw 'Receipt changed during preflight.' }
Write-Host 'Runtime/API/voice checks passed; separate nozzle metadata: 3496 frames.'
Write-Host 'Plan: Fire Siphoner atlas + ByzantineUnits.dll + info.json + separate attachment table.'
if ($DryRun) { Write-Host 'DRY RUN: no game, backup or receipt files changed.'; return }

Assert-GameClosed
$backup=New-BackupFolder 'fire-siphoner-assembly'
$atlasRelative='units\FireSiphoner\body_arab_grenadier'
$attachRelative='units\FireSiphoner\siphon_attachments.json'
$targetAtlas=Join-Path $paths.Target $atlasRelative
$targetAttachment=Join-Path $paths.Target $attachRelative
# All move destinations are explicitly confined to our installed Fire Siphoner
# atlas or this repository backup. There is no recursive delete.
$targetAtlas=[IO.Path]::GetFullPath($targetAtlas)
$backup=[IO.Path]::GetFullPath($backup)
if (-not $targetAtlas.StartsWith($paths.Target+'\units\FireSiphoner\',[StringComparison]::OrdinalIgnoreCase) -or
    -not $backup.StartsWith([IO.Path]::GetFullPath((Join-Path $PSScriptRoot 'backups'))+'\',[StringComparison]::OrdinalIgnoreCase)) {
    throw 'Invalid scoped backup or atlas target.'
}
Copy-Item -LiteralPath $RecordPath -Destination (Join-Path $backup 'installed.json')
Copy-Item -LiteralPath (Join-Path $paths.Target 'ByzantineUnits.dll') -Destination (Join-Path $backup 'ByzantineUnits.dll')
Copy-Item -LiteralPath (Join-Path $paths.Target 'info.json') -Destination (Join-Path $backup 'info.json')
Copy-Item -LiteralPath $targetAtlas -Destination (Join-Path $backup 'previous_atlas') -Recurse
$hadAttachment=Test-Path -LiteralPath $targetAttachment
if ($hadAttachment) { Copy-Item -LiteralPath $targetAttachment -Destination (Join-Path $backup 'siphon_attachments.json') }
$externalBefore=Get-OthersFingerprint $paths
$configSha=if (Test-Path -LiteralPath $paths.ConfigFile) { Get-Sha $paths.ConfigFile } else { $null }
$changed=$false
try {
    Assert-GameClosed
    if ((Get-Sha $RecordPath) -cne $receiptSha -or (Get-Sha $dll) -cne $assemblySha -or
        (Get-Sha $info) -cne $infoSha -or (Get-Sha $AttachmentsPath) -cne $attachmentSha) {
        throw 'An input or install receipt changed before the scoped swap.'
    }
    $changed=$true
    Copy-Item -LiteralPath $dll -Destination (Join-Path $paths.Target 'ByzantineUnits.dll') -Force
    Copy-Item -LiteralPath $info -Destination (Join-Path $paths.Target 'info.json') -Force
    Copy-Item -LiteralPath $AttachmentsPath -Destination $targetAttachment -Force
    $corePaths=@('ByzantineUnits.dll','info.json',$attachRelative)
    $coreEntries=@($corePaths | ForEach-Object {
        $item=Get-Item -LiteralPath (Join-Path $paths.Target $_)
        [pscustomobject]@{path=$_;sha256=Get-Sha $item.FullName;bytes=$item.Length}
    })
    $before.files=@($before.files | Where-Object { $_.path -notin $corePaths })+$coreEntries
    $before.version='0.1.38'; $before.gameStarted=$false
    $before.sourceCommit=(& git -C $repo rev-parse HEAD)
    $before.builtFrom='Committed runtime/units and runtime/shared sources; scoped Fire Siphoner assembly update, preserving installed art for other units'
    $before.buildFolder=$PSScriptRoot
    $event=[pscustomobject]@{at=(Get-Date).ToString('o');version='0.1.38';scope='Fire Siphoner private animation routing';
        sourceCommit=(& git -C $repo rev-parse HEAD);assemblySha256=$assemblySha;
        attachmentSha256=$attachmentSha;backup=$backup;gameStarted=$false}
    $history=@(if ($before.PSObject.Properties['fireSiphonerAssemblyUpdates']) { $before.fireSiphonerAssemblyUpdates })
    $before | Add-Member -NotePropertyName fireSiphonerAssemblyUpdates -NotePropertyValue @($history+$event) -Force
    Write-Json $RecordPath $before
    & (Join-Path $PSScriptRoot 'install_unit_art.ps1') -Unit FireSiphoner -AtlasPath $AtlasPath -GamePath $paths.Game
    $post=Read-Record
    # Prove every old byte outside the explicitly changed four paths is intact.
    $oldReceipt=Get-Content -LiteralPath (Join-Path $backup 'installed.json') -Raw | ConvertFrom-Json
    foreach ($entry in $oldReceipt.files) {
        if ($entry.path -in $corePaths -or $entry.path.StartsWith($atlasRelative+'\',[StringComparison]::OrdinalIgnoreCase)) { continue }
        if ((Get-Sha (Join-Path $paths.Target $entry.path)) -ne $entry.sha256) { throw "Unrelated plugin file changed: $($entry.path)" }
    }
    if ($configSha -and (Get-Sha $paths.ConfigFile) -cne $configSha) { throw 'Plugin config changed.' }
    if (@(Compare-Fingerprint $externalBefore (Get-OthersFingerprint $paths)).Count) { throw 'Other plugins/config changed.' }
    $check=Invoke-Native 'dotnet' @($checkDll,$paths.Game,$PSScriptRoot,(Join-Path $paths.Target 'units'),'installed')
    [IO.File]::WriteAllText((Join-Path $backup 'installed_checks.log'),$check.Output,$Utf8NoBom)
    if ($check.ExitCode -ne 0 -or $check.Output -notmatch 'ALL CHECKS PASSED') { throw "Installed offline checks failed:`n$($check.Output)" }
    Write-Host "INSTALLED: Fire Siphoner 3496-frame assembly; separate effect metadata. Backup: $backup"
    Write-Host 'Other troop art, voices, icons and config verified unchanged. Game not launched; live QA pending.'
}
catch {
    $reason=$_
    if ($changed) {
        # Restore only the known scoped paths. Preserve the failed atlas for diagnosis.
        if (Test-Path -LiteralPath $targetAtlas) { Move-Item -LiteralPath $targetAtlas -Destination (Join-Path $backup 'failed_atlas') }
        Copy-Item -LiteralPath (Join-Path $backup 'previous_atlas') -Destination $targetAtlas -Recurse
        Copy-Item -LiteralPath (Join-Path $backup 'ByzantineUnits.dll') -Destination (Join-Path $paths.Target 'ByzantineUnits.dll') -Force
        Copy-Item -LiteralPath (Join-Path $backup 'info.json') -Destination (Join-Path $paths.Target 'info.json') -Force
        if ($hadAttachment) { Copy-Item -LiteralPath (Join-Path $backup 'siphon_attachments.json') -Destination $targetAttachment -Force }
        elseif (Test-Path -LiteralPath $targetAttachment) { Remove-Item -LiteralPath $targetAttachment }
        Copy-Item -LiteralPath (Join-Path $backup 'installed.json') -Destination $RecordPath -Force
    }
    throw "Fire Siphoner assembly restored to its previous install: $reason"
}
