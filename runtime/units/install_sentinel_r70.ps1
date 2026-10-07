<# Install the committed Sentinel-only delta after full-bank playback gates.
Preserve the actual installed Garrison and Fire Siphoner audio-removal sources.
Never launch/close/control the game. -DryRun builds and verifies staging only. #>
[CmdletBinding()]
param([Parameter(Mandatory)][string]$PythonPath,[Parameter(Mandatory)][string]$OutputRoot,
 [string]$GamePath,[string]$SourceCommit='HEAD',[switch]$DryRun)
$ErrorActionPreference='Stop'
. (Join-Path $PSScriptRoot 'common.ps1')
if(-not $GamePath){$GamePath=$DefaultGamePath}
$paths=Get-UnitsPaths $GamePath;$repo=Split-Path (Split-Path $PSScriptRoot)
$OutputRoot=[IO.Path]::GetFullPath($OutputRoot)
$atlas=Join-Path $OutputRoot 'atlas/Sentinel/body_archer'
function Assert-Within([string]$root,[string]$child){
 $r=[IO.Path]::GetFullPath($root).TrimEnd('\')+'\';$c=[IO.Path]::GetFullPath($child)
 if(-not $c.StartsWith($r,[StringComparison]::OrdinalIgnoreCase)){throw "Path escapes intended directory: $child"}
}
Assert-Within $OutputRoot $atlas
$before=Read-Record;$receiptHash=Get-Sha $RecordPath
$baseline='A4289025483D1566E725F9FB2E9A06058FC707AC172A5E4558EF78F8D55B140D'
$installedDll=Join-Path $paths.Target 'ByzantineUnits.dll'
$targetAtlas=Join-Path $paths.Target 'units/Sentinel/body_archer'
$baselineAtlas='0BF15971481128DF2B9C822765B4896632099079AC78C738BA8A9084773C5AA8'
if($before.version -cne '0.1.49' -or (Get-Sha $installedDll) -cne $baseline -or
 (Get-Sha (Join-Path $targetAtlas 'manifest.json')) -cne $baselineAtlas){throw 'Installed baseline changed; re-audit before replacing it.'}
if(-not $DryRun){Assert-GameClosed}
$manifest=Get-Content -LiteralPath (Join-Path $atlas 'manifest.json') -Raw | ConvertFrom-Json
$coverage=Get-Content -LiteralPath (Join-Path $atlas 'coverage.json') -Raw | ConvertFrom-Json
$audit=Get-Content -LiteralPath (Join-Path $OutputRoot 'pack_audit.json') -Raw | ConvertFrom-Json
if($audit.manifest_sha256 -cne (Get-Sha (Join-Path $atlas 'manifest.json')) -or -not $audit.all_new_crops_roundtrip -or
 -not $audit.old_pages_identical -or -not $audit.old_rows_pivots_ppu_identical -or
 $manifest.frames -ne 25368 -or $coverage.normal -ne 23576 -or $coverage.alternate -ne 1792 -or
 $coverage.dense_frames -ne 10304 -or @($coverage.banks).Count -ne 7 -or @($coverage.banks | Where-Object status -ne 'complete').Count -or
 $manifest.sentinelR70.baseline_manifest_sha256 -cne $baselineAtlas -or $manifest.sentinelR70.size_factor -ne .85){throw 'R70 atlas audit/coverage mismatch'}
& "$PSScriptRoot/build_sentinel_r70.ps1" -GamePath $GamePath -SourceCommit $SourceCommit -OutputPlanPath (Join-Path $OutputRoot 'committed_build.json')
$plan=Get-Content -LiteralPath (Join-Path $OutputRoot 'committed_build.json') -Raw | ConvertFrom-Json
if($plan.workingCandidate -or $plan.baselineRecordSha256 -cne $receiptHash -or (Get-Sha $plan.dll) -cne $plan.dllSha256){throw 'Expected pinned committed build'}
& "$repo/art/sentinel/game_ready_r70/release_preflight.ps1" -PythonPath $PythonPath -OutputRoot $OutputRoot -CompiledTrace $plan.trace
$run=[string]$plan.run;$units=[string]$plan.units;$stage=Join-Path $run 'staged-plugin'
Copy-Item -LiteralPath $paths.Target -Destination $stage -Recurse
$stageAtlas=Join-Path $stage 'units/Sentinel/body_archer'
Assert-Within $stage $stageAtlas;Assert-Within $run (Join-Path $run 'old-staged-sentinel')
Move-Item -LiteralPath $stageAtlas -Destination (Join-Path $run 'old-staged-sentinel')
Copy-Item -LiteralPath $atlas -Destination $stageAtlas -Recurse
Copy-Item -LiteralPath $plan.dll -Destination (Join-Path $stage 'ByzantineUnits.dll') -Force
Copy-Item -LiteralPath $plan.info -Destination (Join-Path $stage 'info.json') -Force
function Check-Production([string]$assets,[string]$log){
 $check=Invoke-Native 'dotnet' @((Join-Path $units 'checks/bin/Release/net9.0/UnitsChecks.dll'),$paths.Game,$units,$assets,'installed')
 [IO.File]::WriteAllText($log,$check.Output,$Utf8NoBom)
 if($check.ExitCode -or $check.Output -notmatch 'ALL CHECKS PASSED'){throw "Production atlas check failed; read $log"}
 return [regex]::Matches($check.Output,'(?m)^PASS ').Count
}
$passed=Check-Production (Join-Path $stage 'units') (Join-Path $run 'preflight.log')
Write-Host "R70 committed build and full staged atlas: $passed production checks passed."
if($DryRun){Write-Host "DRY RUN: staging verified; installed files unchanged. Build: $run";return}
$prefix='units\Sentinel\body_archer\';$changed=@('ByzantineUnits.dll','info.json')
$unrelated=@(Get-ChildItem -LiteralPath $paths.Target -Recurse -File | Where-Object {
 $relative=$_.FullName.Substring($paths.Target.Length+1)
 $relative -notin $changed -and -not $relative.StartsWith($prefix,[StringComparison]::OrdinalIgnoreCase)
} | ForEach-Object { [pscustomobject]@{path=$_.FullName;sha256=Get-Sha $_.FullName} })
$external=Get-OthersFingerprint $paths
$externalHashes=@(foreach($directory in @($paths.Plugins,$paths.Config)){
 foreach($file in Get-ChildItem -LiteralPath $directory -Recurse -File -Force){
  if($file.FullName.StartsWith($paths.Target+'\',[StringComparison]::OrdinalIgnoreCase)){continue}
  [pscustomobject]@{path=$file.FullName;sha256=Get-Sha $file.FullName}
 }
})
$configHash=if(Test-Path -LiteralPath $paths.ConfigFile){Get-Sha $paths.ConfigFile}else{$null}
$backup=New-BackupFolder 'sentinel-r70';Assert-Within $paths.Target $targetAtlas;Assert-Within $PSScriptRoot $backup
Copy-Item -LiteralPath $RecordPath -Destination (Join-Path $backup 'installed.json')
foreach($name in $changed){Copy-Item -LiteralPath (Join-Path $paths.Target $name) -Destination (Join-Path $backup $name)}
$moved=$false
try{
 Assert-GameClosed
 if((Get-Sha $RecordPath) -cne $receiptHash -or (Get-Sha $installedDll) -cne $baseline -or
  (Get-Sha (Join-Path $targetAtlas 'manifest.json')) -cne $baselineAtlas){throw 'Installed state changed during preflight'}
 Move-Item -LiteralPath $targetAtlas -Destination (Join-Path $backup 'body_archer');$moved=$true
 Copy-Item -LiteralPath $stageAtlas -Destination $targetAtlas -Recurse
 Copy-Item -LiteralPath $plan.dll -Destination $installedDll -Force
 Copy-Item -LiteralPath $plan.info -Destination (Join-Path $paths.Target 'info.json') -Force
 foreach($entry in $unrelated){if((Get-Sha $entry.path) -cne $entry.sha256){throw "Unrelated owned file changed: $($entry.path)"}}
 if(@(Compare-Fingerprint $external (Get-OthersFingerprint $paths)).Count){throw 'Other plugin/config changed'}
 foreach($entry in $externalHashes){if((Get-Sha $entry.path) -cne $entry.sha256){throw "Other plugin/config bytes changed: $($entry.path)"}}
 $configAfter=if(Test-Path -LiteralPath $paths.ConfigFile){Get-Sha $paths.ConfigFile}else{$null}
 if($configAfter -cne $configHash){throw 'Units config changed'}
 foreach($file in Get-ChildItem -LiteralPath $stageAtlas -File){
  if((Get-Sha (Join-Path $targetAtlas $file.Name)) -cne (Get-Sha $file.FullName)){throw "Copied atlas differs: $($file.Name)"}
 }
 if((Get-Sha $installedDll) -cne $plan.dllSha256 -or (Get-Sha (Join-Path $paths.Target 'info.json')) -cne (Get-Sha $plan.info)){throw 'Copied runtime differs'}
 $postPassed=Check-Production (Join-Path $paths.Target 'units') (Join-Path $run 'installed-checks.log')
 $entries=@(Get-ChildItem -LiteralPath $paths.Target -Recurse -File | Where-Object {
  $relative=$_.FullName.Substring($paths.Target.Length+1)
  $relative -in $changed -or $relative.StartsWith($prefix,[StringComparison]::OrdinalIgnoreCase)
 } | ForEach-Object { [pscustomobject]@{path=$_.FullName.Substring($paths.Target.Length+1);sha256=Get-Sha $_.FullName;bytes=$_.Length} })
 $before.files=@($before.files | Where-Object {$_.path -notin $changed -and -not $_.path.StartsWith($prefix,[StringComparison]::OrdinalIgnoreCase)})+$entries
 $before.version='0.1.50';$before.sourceCommit=$plan.sourceCommit;$before.installedAt=(Get-Date).ToString('o');$before.buildFolder=$plan.source
 $before.builtFrom='Committed Sentinel R70 delta over exact installed 0.1.49 source; Garrison and withdrawn Fire Siphoner attack audio preserved'
 $event=[pscustomobject]@{sourceCommit=$plan.sourceCommit;version='0.1.50';at=(Get-Date).ToString('o');backup=$backup;assemblySha256=$plan.dllSha256;
  atlasManifestSha256=Get-Sha (Join-Path $targetAtlas 'manifest.json');offlineChecks=$passed;installedChecks=$postPassed;unrelatedOwnedFilesPreserved=$unrelated.Count;
  otherPluginsAndConfigPreserved=$true;externalFilesHashVerified=$externalHashes.Count;compiledScopeReport=$plan.compiledScope;traceSha256=Get-Sha $plan.trace;gameStarted=$false;
  patterns=7;denseFrames=10304;chopFrames=64;sweepFrames=88;joinFramesEach=16;poseHz=40;pairedCycleSeconds=4.6;sizeFactor=.85;
  movement='walk at live Crossbowman base';killAudio='native axe banks unchanged';digFill='stationary visible placeholder';liveAcceptance='pending author in-game review'}
 $history=@(if($before.PSObject.Properties['sentinelAnimationUpdates']){$before.sentinelAnimationUpdates})
 $before | Add-Member -NotePropertyName sentinelAnimationUpdates -NotePropertyValue @($history+$event) -Force
 Write-Json $RecordPath $before;Write-Json (Join-Path $OutputRoot 'install_receipt.json') $event
 Write-Host "INSTALLED Sentinel R70 / 0.1.50 for author in-game review. Backup: $backup"
}catch{
 $reason=$_
 if($moved){
  if(Test-Path -LiteralPath $targetAtlas){$failed=Join-Path $backup 'failed-candidate';Assert-Within $backup $failed;Move-Item -LiteralPath $targetAtlas -Destination $failed}
  Move-Item -LiteralPath (Join-Path $backup 'body_archer') -Destination $targetAtlas
  foreach($name in $changed){Copy-Item -LiteralPath (Join-Path $backup $name) -Destination (Join-Path $paths.Target $name) -Force}
  Copy-Item -LiteralPath (Join-Path $backup 'installed.json') -Destination $RecordPath -Force
 }
 throw "Sentinel R70 failed and previous installation restored: $reason"
}
