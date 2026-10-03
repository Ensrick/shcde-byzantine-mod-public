<# Scoped transaction: new Hoplite attack tracks, unit hash inventory and the verified runtime. #>
[CmdletBinding()]param([switch]$DryRun,[switch]$InjectFailure)
$ErrorActionPreference='Stop'
$repo=(Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../../..')).Path
$preview=Join-Path $repo 'runtime/preview'
. (Join-Path $preview 'common.ps1')
Assert-GameClosed
$paths=Get-PreviewPaths $DefaultGamePath
$record=Read-Record;$recordHash=Get-Sha $RecordPath
$export=Get-Content -LiteralPath (Join-Path $PSScriptRoot 'receipt.json') -Raw | ConvertFrom-Json
$validation=Get-Content -LiteralPath (Join-Path $PSScriptRoot 'runtime_validation.json') -Raw | ConvertFrom-Json
$dll=Join-Path $PSScriptRoot 'out/runtime_snapshot/runtime/preview/bin/Release/net481/ByzantinePreview.dll'
if($export.schema -cne 'hoplite_combat_export/6' -or $export.unique_rendered_frames -ne 32256 -or
   $validation.checks -cne 'ALL CHECKS PASSED' -or (Get-Sha $dll) -ine $validation.dllSha256){throw 'Candidate/validation mismatch.'}
if((Get-Sha (Join-Path $PSScriptRoot 'runtime_source_proof.json')) -ine $validation.sourceProofSha256 -or
   (Get-Sha (Join-Path $PSScriptRoot 'pose_checks.json')) -ine $validation.poseChecksSha256 -or
   (Get-Sha (Join-Path $PSScriptRoot 'transition_checks.json')) -ine $validation.transitionChecksSha256){throw 'Runtime/pose/transition proof drift.'}
$unit=Join-Path $paths.Target 'units/Hoplite'
$repoUnit=Join-Path $preview 'out/units/Hoplite'
$candidate=Join-Path $PSScriptRoot 'out/staged/units/Hoplite'
$seen=[Collections.Generic.HashSet[string]]::new([StringComparer]::OrdinalIgnoreCase)
foreach($f in $record.files){
 if([IO.Path]::IsPathRooted($f.path) -or $f.path -match '(^|[\\/])\.\.([\\/]|$)' -or -not $seen.Add($f.path)){throw 'Unsafe/duplicate installed path.'}
 $p=Join-Path $paths.Target $f.path
 if((Get-Sha $p) -ine $f.sha256 -or (Get-Item -LiteralPath $p).Length -ne $f.bytes){throw "Installed drift: $($f.path)"}
}
$actual=@(Get-ChildItem -LiteralPath $paths.Target -Recurse -File -Force)
if($actual.Count -ne $seen.Count){throw 'Installed inventory count differs.'}
foreach($f in $actual){if(-not $seen.Contains($f.FullName.Substring($paths.Target.Length+1))){throw 'Unrecorded installed file.'}}
$oldDllHash=Get-Sha (Join-Path $paths.Target 'ByzantinePreview.dll')
if($oldDllHash -ine $validation.baselineDllSha256){throw 'Installed runtime changed since source validation.'}
foreach($p in $export.before.PSObject.Properties){
 if((Get-Sha (Join-Path $unit $p.Name)) -ine $p.Value -or (Get-Sha (Join-Path $repoUnit $p.Name)) -ine $p.Value){throw 'Hoplite baseline drift.'}
}
foreach($p in $export.after.PSObject.Properties){if((Get-Sha (Join-Path $candidate $p.Name)) -ine $p.Value){throw 'Candidate art drift.'}}
$frozen=Get-Content -LiteralPath (Join-Path $PSScriptRoot 'inputs.json') -Raw | ConvertFrom-Json
if((Get-Sha (Join-Path $PSScriptRoot 'inputs.json')) -ine $export.inputs_sha256 -or
 (Get-Sha (Join-Path $PSScriptRoot 'decoded_checks.json')) -ine $export.decoded_checks_sha256 -or
 (Get-Sha (Join-Path $PSScriptRoot 'frame_checks.json')) -ine $export.frame_checks_sha256 -or
 (Get-Sha (Join-Path $candidate 'assets.sha256')) -ine $validation.hopliteAssetsSha256){throw 'Art validation receipt drift.'}
foreach($p in $frozen.inputs.PSObject.Properties){if((Get-Sha (Join-Path $repo $p.Name)) -ine $p.Value){throw "Frozen input drift: $($p.Name)"}}
foreach($p in $frozen.patterns.PSObject.Properties){if((Get-Sha (Join-Path $repo $p.Value.scene)) -ine $p.Value.sha256){throw 'Frozen appearance drift.'}}
$changes=@($export.changed)
foreach($rel in $changes){
 if($rel -ne 'assets.sha256' -and $rel -notmatch '^(variants/[a-z_]+/)?body_pikeman_combat/(manifest\.json|frames\.tsv|page\d+(_m)?\.png)$'){throw "Outside attack scope: $rel"}
 if($rel -ne 'assets.sha256' -and ($export.before.PSObject.Properties[$rel] -or (Test-Path -LiteralPath (Join-Path $unit $rel)))){throw 'Attack target already exists.'}
}
$configHash=Get-Sha $paths.ConfigFile;$others=Get-OthersFingerprint $paths
if($DryRun){Write-Output "DRY RUN PASSED: $($changes.Count) art/inventory files plus the attack runtime; config/audio retained.";return}
$backup=New-BackupFolder 'hoplite-combat-r6'
Copy-Item -LiteralPath $RecordPath -Destination (Join-Path $backup 'installed.json')
Copy-Item -LiteralPath (Join-Path $paths.Target 'ByzantinePreview.dll') -Destination (Join-Path $backup 'ByzantinePreview.dll')
Copy-Item -LiteralPath (Join-Path $unit 'assets.sha256') -Destination (Join-Path $backup 'game-assets.sha256')
Copy-Item -LiteralPath (Join-Path $repoUnit 'assets.sha256') -Destination (Join-Path $backup 'repo-assets.sha256')
Assert-GameClosed
if((Get-Sha $RecordPath) -cne $recordHash -or (Get-Sha $paths.ConfigFile) -cne $configHash){throw 'Receipt/config changed during preflight.'}
$started=$false
try{
 $started=$true
 foreach($rel in $changes){
  if((Get-Sha (Join-Path $candidate $rel)) -ine $export.after.PSObject.Properties[$rel].Value){throw 'Candidate changed after preflight.'}
  foreach($rootPath in @($unit,$repoUnit)){
   $target=Join-Path $rootPath $rel
   New-Item -ItemType Directory -Force -Path (Split-Path $target) | Out-Null
   Copy-Item -LiteralPath (Join-Path $candidate $rel) -Destination $target -Force
  }
 }
 Copy-Item -LiteralPath $dll -Destination (Join-Path $paths.Target 'ByzantinePreview.dll') -Force
 if($InjectFailure){throw 'INJECTED rollback test'}
 foreach($p in $export.after.PSObject.Properties){
  if((Get-Sha (Join-Path $unit $p.Name)) -ine $p.Value -or (Get-Sha (Join-Path $repoUnit $p.Name)) -ine $p.Value){throw 'Installed art/mirror mismatch.'}
 }
 foreach($f in $record.files){
  if($f.path -ieq 'ByzantinePreview.dll' -or $f.path.Replace('\','/') -eq 'units/Hoplite/assets.sha256'){continue}
  if((Get-Sha (Join-Path $paths.Target $f.path)) -ine $f.sha256){throw 'Protected installed file changed.'}
 }
 if((Get-Sha (Join-Path $paths.Target 'ByzantinePreview.dll')) -ine $validation.dllSha256 -or
 (Get-Sha $paths.ConfigFile) -cne $configHash -or @(Compare-Fingerprint $others (Get-OthersFingerprint $paths)).Count){throw 'Runtime/config/other plugin mismatch.'}
 $record.files=@($record.files | Where-Object {$_.path -ine 'ByzantinePreview.dll' -and $_.path.Replace('\','/') -ne 'units/Hoplite/assets.sha256'})
 foreach($rel in $changes){$p=Join-Path $unit $rel;$record.files+=([pscustomobject]@{path=('units\Hoplite\'+$rel.Replace('/','\'));sha256=(Get-Sha $p);bytes=(Get-Item -LiteralPath $p).Length})}
 $record.files+=([pscustomobject]@{path='ByzantinePreview.dll';sha256=$validation.dllSha256;bytes=(Get-Item -LiteralPath $dll).Length})
 $receipt=[ordered]@{schema='hoplite_combat_install/6';at=(Get-Date).ToString('yyyy-MM-ddTHH:mm:sszzz');backup=$backup
  author='Approved R3 double pokes and R6 overhead; requested in-game verification';approvedMotionCommit='5107489';runtimeCommit=$validation.runtimeCommit;appearances=14;uniqueFramesChecked=32256;installedPrivateFrames=34560
  nativePasses='low-double/overhead/high-double/overhead';normalSpeedSeconds=@(1.125,.725,1.125,.725);nativeCycleUpdates=148;recoveryMs=400;nativeDamageAmountChanged=$false;nativeDamageCadenceChanged=$true;cycleExtensionUpdates=16;nativeHitCounter=3;nativeDamageChanged=$true
  attackSlots=2304;configChanged=$false;audioChanged=$true;spearBankChanged=$false;voicesChanged=$false;deathsChanged=$false;climbingChanged=$false;buildingAttacksChanged=$false;runtimeChanged=$true;gameLaunched=$false;livePlaybackVerified=$false
  dllSha256=$validation.dllSha256;priorDllSha256=$oldDllHash;configSha256=$configHash;changedArtFiles=$changes.Count;installedPluginFiles=$record.files.Count;otherPluginConfigFilesVerified=$others.Count
  exportReceiptSha256=(Get-Sha (Join-Path $PSScriptRoot 'receipt.json'));checks='Approved R3/R6 timing, native terminal table/hash, 148-update clock model and candidate assembly checks passed; all 32,256 unique sprites and masks decoded, every new crop round-tripped; every unrelated installed file retained. Live native detour and interrupted combat remain author QA.'}
 $record.installedAt=$receipt.at
 $record | Add-Member -NotePropertyName runtimeDllSha256 -NotePropertyValue $validation.dllSha256 -Force
 $record | Add-Member -NotePropertyName hopliteCombatR6 -NotePropertyValue $receipt -Force
 [IO.File]::WriteAllText($RecordPath,($record | ConvertTo-Json -Depth 32),$Utf8NoBom)
 Write-Json (Join-Path $PSScriptRoot 'installation.json') $receipt
 Write-Json (Join-Path $backup 'installation.json') $receipt
 $receipt | ConvertTo-Json -Depth 8
}catch{
 if($started){
  foreach($rel in $changes | Where-Object {$_ -ne 'assets.sha256'}){
   foreach($rootPath in @($unit,$repoUnit)){
    $target=[IO.Path]::GetFullPath((Join-Path $rootPath $rel))
    if(-not $target.StartsWith([IO.Path]::GetFullPath($rootPath)+'\',[StringComparison]::OrdinalIgnoreCase)){throw 'Unsafe rollback file.'}
    if(Test-Path -LiteralPath $target){Remove-Item -LiteralPath $target}
   }
  }
  foreach($rootPath in @($unit,$repoUnit)){
   $folders=@('body_pikeman_combat')+@($frozen.patterns.PSObject.Properties | ForEach-Object {foreach($beard in $frozen.beards){"variants/$($_.Name)_$beard/body_pikeman_combat"}})
   foreach($rel in $folders){
    $target=[IO.Path]::GetFullPath((Join-Path $rootPath $rel))
    if(-not $target.StartsWith([IO.Path]::GetFullPath($rootPath)+'\',[StringComparison]::OrdinalIgnoreCase) -or $rel -notmatch '^(variants/[a-z_]+/)?body_pikeman_combat$'){throw 'Unsafe rollback directory.'}
    if(Test-Path -LiteralPath $target){if(@(Get-ChildItem -LiteralPath $target -Force).Count){throw 'Unexpected file in rollback directory.'};Remove-Item -LiteralPath $target}
   }
  }
  Copy-Item -LiteralPath (Join-Path $backup 'game-assets.sha256') -Destination (Join-Path $unit 'assets.sha256') -Force
  Copy-Item -LiteralPath (Join-Path $backup 'repo-assets.sha256') -Destination (Join-Path $repoUnit 'assets.sha256') -Force
  Copy-Item -LiteralPath (Join-Path $backup 'ByzantinePreview.dll') -Destination (Join-Path $paths.Target 'ByzantinePreview.dll') -Force
  Copy-Item -LiteralPath (Join-Path $backup 'installed.json') -Destination $RecordPath -Force
 }
 throw
}
