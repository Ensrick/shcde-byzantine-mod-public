[CmdletBinding()]param([switch]$DryRun,[switch]$InjectFailure,[string]$GamePath,[string]$ReceiptRoot)
$ErrorActionPreference='Stop'
$taskRepo=(Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../../..')).Path
. (Join-Path $taskRepo 'runtime/preview/common.ps1')
if(-not $GamePath){$GamePath=$DefaultGamePath}
$taskMock=-not [string]::IsNullOrEmpty($ReceiptRoot)
if($taskMock){
 $taskAllowed=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot 'out'))+'\'
 foreach($taskPath in @($GamePath,$ReceiptRoot)){if(-not [IO.Path]::GetFullPath($taskPath).StartsWith($taskAllowed,[StringComparison]::OrdinalIgnoreCase)){throw 'Mock paths must stay inside this task output'}}
}else{Assert-GameClosed}
$taskPaths=Get-PreviewPaths $GamePath
$taskPreviewReceipt=if($taskMock){Join-Path $ReceiptRoot 'preview-installed.json'}else{$RecordPath}
$taskBalanceReceipt=if($taskMock){Join-Path $ReceiptRoot 'balance-installed.json'}else{Join-Path $taskRepo 'runtime/hoplite-balance/installed.json'}
$taskInstallReceipt=if($taskMock){Join-Path $ReceiptRoot 'installation.json'}else{Join-Path $PSScriptRoot 'installation.json'}
$taskPreview=Get-Content $taskPreviewReceipt -Raw | ConvertFrom-Json
$taskBalance=Get-Content $taskBalanceReceipt -Raw | ConvertFrom-Json
$taskArt=Get-Content "$PSScriptRoot/art_receipt.json" -Raw | ConvertFrom-Json
$taskBaseline=Get-Content "$PSScriptRoot/baseline.json" -Raw | ConvertFrom-Json
$taskValidation=Get-Content "$PSScriptRoot/validation.json" -Raw | ConvertFrom-Json
$taskProof=Get-Content "$PSScriptRoot/source_proof.json" -Raw | ConvertFrom-Json
$taskSnapshot=Join-Path $PSScriptRoot 'out/snapshot'
$taskCandidate=Join-Path $taskSnapshot 'runtime/hoplite-balance/bin/Release/net481/ByzantineHopliteBalance.dll'
$taskBalanceDll=Join-Path $taskPaths.Plugins 'ByzantineHopliteBalance/ByzantineHopliteBalance.dll'
$taskBalanceConfig=Join-Path $taskPaths.Config 'ByzantineHopliteBalance.cfg'
$taskUnit=Join-Path $taskPaths.Target 'units/Hoplite'
$taskMirror=if($taskMock){Join-Path $ReceiptRoot 'mirror/Hoplite'}else{Join-Path $taskRepo 'runtime/preview/out/units/Hoplite'}
$taskStaged=Join-Path $PSScriptRoot 'out/staged/units/Hoplite'
if($taskValidation.status -cne 'ALL CHECKS PASSED' -or (Get-Sha $taskCandidate) -ine $taskValidation.candidateDllSha256 -or
 (Get-Sha "$PSScriptRoot/art_receipt.json") -ine $taskValidation.artReceiptSha256 -or
 (Get-Sha "$PSScriptRoot/source_proof.json") -ine $taskValidation.sourceProofSha256){throw 'Candidate validation drift'}
foreach($taskGroup in @($taskProof.protected_sources,$taskProof.candidate_sources)){
 foreach($taskProperty in $taskGroup.PSObject.Properties){if((Get-Sha (Join-Path $taskSnapshot $taskProperty.Name)) -ine $taskProperty.Value){throw 'Frozen movement source drift'}}
}
if((Get-Sha $taskBalanceDll) -ine $taskBaseline.movement.dllSha256 -or (Get-Sha $taskBalanceDll) -ine $taskBalance.dllSha256){throw 'Movement owner changed since freeze'}
if((Get-Sha (Join-Path $taskPaths.Target 'ByzantinePreview.dll')) -ine $taskBaseline.installed_preview_dll_sha256){throw 'Preview updated since validation; preserve it'}
if((Get-Sha (Join-Path $GamePath 'Stronghold Crusader Definitive Edition_Data/Plugins/x86_64/CrusaderDE.dll')) -ine $taskBaseline.movement.nativeDllSha256){throw 'Native game build changed'}
$taskSeen=[Collections.Generic.HashSet[string]]::new([StringComparer]::OrdinalIgnoreCase)
foreach($taskFile in $taskPreview.files){
 if([IO.Path]::IsPathRooted($taskFile.path) -or $taskFile.path -match '(^|[\\/])\.\.([\\/]|$)' -or -not $taskSeen.Add($taskFile.path)){throw 'Unsafe installed path'}
 $taskPath=Join-Path $taskPaths.Target $taskFile.path
 if((Get-Sha $taskPath) -ine $taskFile.sha256 -or (Get-Item $taskPath).Length -ne $taskFile.bytes){throw "Installed drift: $($taskFile.path)"}
}
$taskActual=@(Get-ChildItem $taskPaths.Target -Recurse -File -Force)
if($taskActual.Count -ne $taskSeen.Count){throw 'Installed inventory count changed'}
foreach($taskFile in $taskActual){if(-not $taskSeen.Contains($taskFile.FullName.Substring($taskPaths.Target.Length+1))){throw 'Unrecorded installed file'}}
foreach($taskProperty in $taskArt.before.PSObject.Properties){
 foreach($taskRoot in @($taskUnit,$taskMirror)){if((Get-Sha (Join-Path $taskRoot $taskProperty.Name)) -ine $taskProperty.Value){throw 'Hoplite art baseline changed'}}
}
foreach($taskProperty in $taskArt.after.PSObject.Properties){if((Get-Sha (Join-Path $taskStaged $taskProperty.Name)) -ine $taskProperty.Value){throw 'Candidate art drift'}}
$taskChanged=@($taskArt.changed)
if($taskChanged.Count -ne 211 -or $taskArt.ladderFilesUnchanged -ne 60){throw 'Unexpected scale scope'}
foreach($taskRelative in $taskChanged){
 if($taskRelative -ne 'assets.sha256' -and $taskRelative -notmatch '^(variants/[a-z_]+/)?body_pikeman(_alert|_rest|_dig|_run|_attack|_combat)?/(frames\.tsv|manifest\.json)$'){throw 'Outside non-ladder metadata scope'}
}
function TaskOtherFiles {
 $taskLines=@(Get-ChildItem $taskPaths.Plugins,$taskPaths.Config -Recurse -File -Force | Where-Object {
  -not $_.FullName.StartsWith($taskPaths.Target+'\',[StringComparison]::OrdinalIgnoreCase) -and $_.FullName -ine $taskBalanceDll
 } | Sort-Object FullName | ForEach-Object {"$($_.FullName)|$($_.Length)|$(Get-Sha $_.FullName)"})
 return ($taskLines -join "`n")
}
$taskOthers=TaskOtherFiles
$taskReceiptHashes=@((Get-Sha $taskPreviewReceipt),(Get-Sha $taskBalanceReceipt))
if($DryRun){Write-Output 'DRY RUN PASSED: Spearman-base movement DLL plus211 metadata files;60 ladder files and all pixels retained';return}
$taskBackup=if($taskMock){Join-Path $ReceiptRoot ('backup-'+[Guid]::NewGuid().ToString())}else{New-BackupFolder 'hoplite-speed-scale-r1'}
New-Item -ItemType Directory -Force -Path $taskBackup | Out-Null
$taskTargets=@($taskBalanceDll,$taskPreviewReceipt,$taskBalanceReceipt)+@($taskChanged | ForEach-Object {
 foreach($taskRoot in @($taskUnit,$taskMirror)){Join-Path $taskRoot $_}
})
$taskSaved=@();$taskIndex=0
foreach($taskPath in $taskTargets){
 $taskCopy=Join-Path $taskBackup "$taskIndex.bak"
 Copy-Item -LiteralPath $taskPath -Destination $taskCopy
 $taskSaved+=[pscustomobject]@{path=$taskPath;backup=$taskCopy;beforeSha256=(Get-Sha $taskPath)}
 $taskIndex++
}
Write-Json (Join-Path $taskBackup 'before.json') $taskSaved
if(-not $taskMock){Assert-GameClosed}
if((Get-Sha $taskPreviewReceipt) -cne $taskReceiptHashes[0] -or (Get-Sha $taskBalanceReceipt) -cne $taskReceiptHashes[1] -or (TaskOtherFiles) -cne $taskOthers){throw 'Installation state changed during preflight'}
$taskStarted=$false
try{
 $taskStarted=$true
 foreach($taskRelative in $taskChanged){
  if((Get-Sha (Join-Path $taskStaged $taskRelative)) -ine $taskArt.after.PSObject.Properties[$taskRelative].Value){throw 'Candidate changed during copy'}
  foreach($taskRoot in @($taskUnit,$taskMirror)){Copy-Item -LiteralPath (Join-Path $taskStaged $taskRelative) -Destination (Join-Path $taskRoot $taskRelative) -Force}
 }
 Copy-Item -LiteralPath $taskCandidate -Destination $taskBalanceDll -Force
 if($InjectFailure){throw 'INJECTED rollback test'}
 foreach($taskProperty in $taskArt.after.PSObject.Properties){
  foreach($taskRoot in @($taskUnit,$taskMirror)){if((Get-Sha (Join-Path $taskRoot $taskProperty.Name)) -ine $taskProperty.Value){throw 'Installed art mismatch'}}
 }
 foreach($taskFile in $taskPreview.files){
  $taskRelative=$taskFile.path.Replace('\','/')
  if($taskRelative.StartsWith('units/Hoplite/') -and $taskChanged -contains $taskRelative.Substring(14)){continue}
  if((Get-Sha (Join-Path $taskPaths.Target $taskFile.path)) -ine $taskFile.sha256){throw 'Protected Preview file changed'}
 }
 if((Get-Sha $taskBalanceDll) -ine $taskValidation.candidateDllSha256 -or (TaskOtherFiles) -cne $taskOthers){throw 'Movement DLL or unrelated files changed'}
 $taskAt=(Get-Date).ToString('yyyy-MM-ddTHH:mm:sszzz')
 $taskReceipt=[ordered]@{schema='hoplite_speed_scale_install/1';at=$taskAt;backup=$taskBackup;displayMultiplier=1.1;oldDisplayScale=.9;newDisplayScale=.99;ladderMultiplier=1.0;ladderFilesUnchanged=60;appearances=14;tracksEnlarged=105;changedMetadataFiles=211;imagePixelsChanged=$false;pivotsChanged=$false;animationChanged=$false;combatTimingChanged=$false;previewDllChanged=$false;retainedPreviewDllSha256=$taskBaseline.installed_preview_dll_sha256;movementDllSha256=$taskValidation.candidateDllSha256;priorMovementDllSha256=$taskBaseline.movement.dllSha256;movement='live Spearman base; walking states101/105/122; native pending wait, terrain/formation/run modifiers retained';activeWaitEdited=$false;rosterCombatChanged=$false;configChanged=$false;checks='ALL CHECKS PASSED';liveSpeedAndSizeVerified=$false;gameLaunched=$false}
 foreach($taskFile in $taskPreview.files){
  $taskRelative=$taskFile.path.Replace('\','/')
  if($taskRelative.StartsWith('units/Hoplite/') -and $taskChanged -contains $taskRelative.Substring(14)){
   $taskPath=Join-Path $taskPaths.Target $taskFile.path;$taskFile.sha256=Get-Sha $taskPath;$taskFile.bytes=(Get-Item $taskPath).Length
  }
 }
 $taskPreview.installedAt=$taskAt
 $taskPreview | Add-Member -NotePropertyName hopliteSpeedScaleR1 -NotePropertyValue ([pscustomobject]$taskReceipt) -Force
 $taskBalance.installedAt=$taskAt;$taskBalance.dllSha256=$taskValidation.candidateDllSha256;$taskBalance.backup=$taskBackup
 $taskBalance.configSha256=Get-Sha $taskBalanceConfig
 $taskBalance | Add-Member -NotePropertyName pluginVersion -NotePropertyValue '0.3.0' -Force
 $taskBalance.profile.walking='live Spearman base delay, walking states101/105/122; native active waits and modifiers untouched'
 $taskBalance | Add-Member -NotePropertyName hopliteSpeedScaleR1 -NotePropertyValue ([pscustomobject]$taskReceipt) -Force
 $taskBalance.sourceInputs=@($taskBaseline.movement.sourceInputs | ForEach-Object {
  $taskRelative=$_.path.Substring($taskRepo.Length+1)
  $taskSource=Join-Path $taskSnapshot $taskRelative
  [pscustomobject]@{path=$taskSource;sha256=(Get-Sha $taskSource).ToLowerInvariant()}
 })
 [IO.File]::WriteAllText($taskPreviewReceipt,($taskPreview|ConvertTo-Json -Depth 32),$Utf8NoBom)
 [IO.File]::WriteAllText($taskBalanceReceipt,($taskBalance|ConvertTo-Json -Depth 32),$Utf8NoBom)
 foreach($taskItem in $taskSaved){$taskItem | Add-Member -NotePropertyName afterSha256 -NotePropertyValue (Get-Sha $taskItem.path)}
 Write-Json (Join-Path $taskBackup 'rollback.json') $taskSaved
 Write-Json $taskInstallReceipt $taskReceipt
 $taskReceipt | ConvertTo-Json -Depth 8
}catch{
 if($taskStarted){foreach($taskItem in $taskSaved){Copy-Item -LiteralPath $taskItem.backup -Destination $taskItem.path -Force}
  foreach($taskItem in $taskSaved){if((Get-Sha $taskItem.path) -ine $taskItem.beforeSha256){throw 'Rollback restoration failed'}}
 }
 throw
}
