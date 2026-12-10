[CmdletBinding()]
param([switch]$DryRun)
$ErrorActionPreference='Stop'
$repo=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..\..'))
$structures=[IO.Path]::GetFullPath((Join-Path $repo '..\stronghold-static-preview'))
$validationPath=Join-Path $PSScriptRoot 'recruitment-release\manifest.json'
$v=Get-Content -LiteralPath $validationPath -Raw | ConvertFrom-Json
$armorReceiptPath=Join-Path $PSScriptRoot 'armorer_ui_installed.json'
$unitsReceiptPath=Join-Path $repo 'runtime\units\installed.json'
$garrisonReceiptPath=Join-Path $structures 'native-integration-installed.json'
$legacyReceiptPath=Join-Path $structures 'recruitment-installed.json'
$armor=Get-Content -LiteralPath $armorReceiptPath -Raw | ConvertFrom-Json
$units=Get-Content -LiteralPath $unitsReceiptPath -Raw | ConvertFrom-Json
$garrison=Get-Content -LiteralPath $garrisonReceiptPath -Raw | ConvertFrom-Json
$legacy=Get-Content -LiteralPath $legacyReceiptPath -Raw | ConvertFrom-Json
$game=[IO.Path]::GetFullPath($armor.game)
$plugins=Join-Path $game 'BepInEx\plugins'
$configs=Join-Path $game 'BepInEx\config'
$native=Join-Path $game 'Stronghold Crusader Definitive Edition_Data\Plugins\x86_64\CrusaderDE.dll'
$utf8=[Text.UTF8Encoding]::new($false)
function Sha([string]$path) { (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant() }
function WriteJson([string]$path,$value) { [IO.File]::WriteAllText($path,($value|ConvertTo-Json -Depth 20),$utf8) }
function Closed { if (Get-Process -Name 'Stronghold Crusader Definitive Edition' -ErrorAction SilentlyContinue) { throw 'Game is running; wait until it closes before applying this coordinated update.' } }
function VerifyReceipt([string]$folder,$files) {
    foreach($entry in $files) { if ((Sha (Join-Path $folder $entry.path)) -ne $entry.sha256) { throw "Installed receipt mismatch: $folder/$($entry.path)" } }
}
function OtherFiles {
    $rows=@(Get-ChildItem -LiteralPath $plugins,$configs -Recurse -File | Where-Object { $_.FullName -notin $targets -and $_.Extension -ne '.log' } |
        Sort-Object FullName | ForEach-Object { [ordered]@{path=$_.FullName;sha256=(Sha $_.FullName)} })
    ConvertTo-Json -InputObject $rows -Depth 4 -Compress
}
if (-not $DryRun) { Closed }
if($v.schema -ne 'medium_recruitment_release/1' -or $v.files.Count -ne 6 -or $v.controlledChecks -lt 1512) { throw 'Invalid release validation.' }
if ($v.unitsVersion -notmatch '^0\.1\.\d+$') { throw 'Invalid isolated Units version.' }
$versions=@{ByzantineArmorerUI='0.2.4';ByzantineUnits=$v.unitsVersion;StrongholdStaticPreview='0.5.4'}
$targets=@()
foreach($name in $versions.Keys) {
    foreach($file in @("$name.dll",'info.json')) { $targets+= [IO.Path]::GetFullPath((Join-Path $plugins "$name\$file")) }
}
if(@($v.files.target | Sort-Object -Unique).Count -ne 6) { throw 'Duplicate target.' }
foreach($entry in $v.files) {
    if($entry.target -notin $targets -or $entry.version -ne $versions[$entry.plugin]) { throw 'Unexpected target/version.' }
    if((Sha $entry.source) -ne $entry.sha256 -or (Sha $entry.target) -ne $entry.baselineSha256) { throw 'Candidate or installed baseline changed.' }
    if([IO.Path]::GetExtension($entry.source) -eq '.dll' -and [Diagnostics.FileVersionInfo]::GetVersionInfo($entry.source).FileVersion -ne ($entry.version+'.0')) { throw 'DLL version differs.' }
}
foreach($input in $v.sourceInputs) { if((Sha $input.path) -ne $input.sha256) { throw "Source changed after validation: $($input.path)" } }
if((Sha $v.sdk) -ne $v.sdkSha256 -or (Sha $native) -ne $v.nativeSha256) { throw 'SDK/native baseline changed.' }
VerifyReceipt $armor.target $armor.files
VerifyReceipt (Join-Path $plugins 'ByzantineUnits') $units.files
if((Sha $garrison.dll) -ne $garrison.dllSha256 -or (Sha (Join-Path $plugins 'StrongholdStaticPreview\info.json')) -ne $garrison.manifestSha256) { throw 'Garrison receipt mismatch.' }
$packagePath=Join-Path $PSScriptRoot 'package\manifest.json'
if((Sha $packagePath) -ne $v.armorerManifestSha256) { throw 'Armorer package changed.' }
$package=Get-Content -LiteralPath $packagePath -Raw | ConvertFrom-Json
foreach($entry in $package.files) {
    if($entry.path -notin @('ByzantineArmorerUI.dll','info.json') -and (Sha (Join-Path $armor.target $entry.path)) -ne $entry.sha256) { throw 'Artwork differs; this installer cannot change art.' }
}
$before=OtherFiles
if($DryRun) { Write-Output 'DRY RUN PASS: six DLL/metadata files across Armorer, Garrison and Units; installed receipts verified; SDK/art/config preserved. Actual installation requires the game closed.'; return }
$backup=Join-Path $PSScriptRoot ('backups\medium-recruitment-'+(Get-Date -Format 'yyyyMMdd-HHmmss-fff'))
New-Item -ItemType Directory -Path $backup | Out-Null
$paths=@($targets)+@($armorReceiptPath,$unitsReceiptPath,$garrisonReceiptPath,$legacyReceiptPath)
$saved=@()
for($i=0;$i -lt $paths.Count;$i++) {
    $copy=Join-Path $backup "$i.bak"; Copy-Item -LiteralPath $paths[$i] -Destination $copy
    $saved+=[ordered]@{path=$paths[$i];backup=$copy;sha256=(Sha $copy)}
}
WriteJson (Join-Path $backup 'rollback.json') $saved
try {
    Closed
    foreach($entry in $v.files) { Copy-Item -LiteralPath $entry.source -Destination $entry.target -Force }
    foreach($entry in $v.files) { if((Sha $entry.target) -ne $entry.sha256) { throw 'Installed hash mismatch.' } }
    if((OtherFiles) -cne $before) { throw 'An unrelated plugin, asset or config changed during installation.' }
    $installedAt=Get-Date -Format o
    $armor.version='0.2.4'; $armor.installedAt=$installedAt; $armor.files=$package.files
    $armor.packageManifestSha256=Sha $packagePath; $armor.scope=$package.scope; $armor.validation=$package.checks
    $armor.previousBackup=$backup; $armor.liveQA='Offline integration verified; live recruitment acceptance pending.'
    $armor.rollback='Restore all six files/receipts using coordinated rollback.json; do not downgrade one payment component alone.'
    $units.version=$v.unitsVersion; $units.installedAt=$installedAt
    $units.builtFrom='Isolated copy of latest installed unit export plus Medium receipt bridge/contract and version metadata. Other compiled unit inputs verified unchanged.'
    $units.buildFolder=$v.unitsBuildRoot; $units.sourceCommit=$null
    $units.uncommittedSourceChanges=@('GarrisonReceiptBridge.cs','GarrisonEquipmentContract.cs','version metadata')
    $units | Add-Member -NotePropertyName mediumBaselineVersion -NotePropertyValue $v.unitsBaselineVersion -Force
    $units | Add-Member -NotePropertyName mediumBaselineCommit -NotePropertyValue $v.unitsBaselineCommit -Force
    foreach($file in $units.files) {
        if($file.path -in @('ByzantineUnits.dll','info.json')) {
            $path=Join-Path $plugins ('ByzantineUnits\'+$file.path); $file.sha256=Sha $path; $file.bytes=(Get-Item -LiteralPath $path).Length
        }
    }
    $units | Add-Member -NotePropertyName mediumRecruitmentUpdate -NotePropertyValue ([ordered]@{backup=$backup;validation=$validationPath;sourceInputs=$v.sourceInputs;liveGameVerified=$false}) -Force
    $garrison.version='0.5.4'; $garrison.installedAt=$installedAt; $garrison.dllSha256=Sha $garrison.dll
    $garrison.manifestSha256=Sha (Join-Path $plugins 'StrongholdStaticPreview\info.json')
    $garrison.backup=$backup; $garrison.validation=$validationPath; $garrison.controlledChecks=$v.controlledChecks
    $garrison.liveGameVerified=$false; $garrison.sourceInputs=$v.sourceInputs
    $legacy.version='0.5.4'; $legacy.installedAt=$installedAt; $legacy.dllSha256=$garrison.dllSha256
    $legacy.manifestSha256=$garrison.manifestSha256; $legacy.backup=$backup; $legacy.sourceInputs=$v.sourceInputs
    $legacy.validation=@($v.checks)
    WriteJson $armorReceiptPath $armor; WriteJson $unitsReceiptPath $units
    WriteJson $garrisonReceiptPath $garrison; WriteJson $legacyReceiptPath $legacy
    $receipt=[ordered]@{schema='medium_recruitment_installed/1';installedAt=$installedAt;files=$v.files;backup=$backup;validation=$validationPath;
        sourceInputs=$v.sourceInputs;controlledChecks=$v.controlledChecks;liveGameVerified=$false;otherPluginAssetConfigHashesUnchanged=$true;sdkSha256=(Sha $v.sdk)}
    WriteJson (Join-Path $PSScriptRoot 'medium_recruitment_installed.json') $receipt
    Write-Output "INSTALLED: Armorer 0.2.4, Garrison 0.5.4, Units $($v.unitsVersion). Six files verified; all other plugin/art/config files unchanged. Backup: $backup"
} catch {
    foreach($entry in $saved) { Copy-Item -LiteralPath $entry.backup -Destination $entry.path -Force }
    throw
}
