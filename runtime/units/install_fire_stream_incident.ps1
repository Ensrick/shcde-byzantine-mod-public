# Install only a committed, scope-checked plan; never launch/close/control game.
param([Parameter(Mandatory=$true)][string]$PlanPath,[string]$GamePath)
$ErrorActionPreference='Stop'
. (Join-Path $PSScriptRoot 'common.ps1')
if(-not $GamePath){$GamePath=$DefaultGamePath}
$paths=Get-UnitsPaths $GamePath; Assert-GameClosed
$plan=Get-Content -LiteralPath $PlanPath -Raw | ConvertFrom-Json
if($plan.workingCandidate){throw 'Only a committed-export plan can be installed.'}
$repo=Split-Path (Split-Path $PSScriptRoot)
. (Join-Path $repo 'tools/dependencies/check_script_extender.ps1')
$seCurrency=Test-ScriptExtenderCurrency -GamePath $paths.Game
if(-not $seCurrency.passed){throw "Required dependency currency blocked: $($seCurrency.reason)"}
if(-not $plan.scriptExtender -or -not $plan.scriptExtender.passed -or
 $seCurrency.installedSha256 -cne $plan.scriptExtender.installedSha256){throw 'Build dependency receipt missing/stale; rebuild against current SE before installing.'}
# Another chat is already preparing Sentinel 0.1.50 from 0.1.49. Do not invalidate
# its versioned installation plan; rebase/verify this candidate on that release.
if([version]$plan.baselineVersion -lt [version]'0.1.50'){throw 'Await/rebase on concurrent Sentinel 0.1.50; no game files changed.'}
$before=Read-Record; $dll=Join-Path $paths.Target 'ByzantineUnits.dll'
if((Get-Sha $dll) -cne $plan.baselineSha256 -or (Get-Sha $RecordPath) -cne $plan.baselineRecordSha256){throw 'Installed runtime changed after build.'}
if((Get-Sha $plan.dll) -cne $plan.dllSha256 -or (Get-Sha $plan.info) -cne $plan.infoSha256 -or
 (Get-Sha $plan.compiledScope) -cne $plan.compiledScopeSha256 -or $plan.offlineChecks -lt 404){throw 'Candidate hash/check receipt invalid.'}
$scope=Get-Content -LiteralPath $plan.compiledScope -Raw | ConvertFrom-Json
if($scope.baselineSha256 -cne $plan.baselineSha256 -or $scope.candidateSha256 -cne $plan.dllSha256){throw 'Scope receipt mismatch.'}
$protected=@(Get-ChildItem -LiteralPath $paths.Target -Recurse -File | Where-Object {$_.FullName -notin @($dll,(Join-Path $paths.Target 'info.json'))} | ForEach-Object {
 [pscustomobject]@{path=$_.FullName;sha256=Get-Sha $_.FullName}
})
$cfgHash=Get-Sha $paths.ConfigFile
$others=Get-OthersFingerprint $paths; $backup=New-BackupFolder 'fire-stream-incident'
foreach($name in @('ByzantineUnits.dll','info.json')){Copy-Item -LiteralPath (Join-Path $paths.Target $name) -Destination (Join-Path $backup $name)}
Copy-Item -LiteralPath $RecordPath -Destination (Join-Path $backup 'installed.json')
$changed=$false
try{
 Assert-GameClosed
 if((Get-Sha (Join-Path $paths.Game 'BepInEx/plugins/000shcdese/SHCDESE.dll')) -cne $seCurrency.installedSha256){throw 'Dependency changed during installation preflight.'}
 if((Get-Sha $dll) -cne $plan.baselineSha256 -or (Get-Sha $RecordPath) -cne $plan.baselineRecordSha256){throw 'Another release changed baseline during preflight.'}
 $changed=$true
 Copy-Item -LiteralPath $plan.dll -Destination $dll -Force
 Copy-Item -LiteralPath $plan.info -Destination (Join-Path $paths.Target 'info.json') -Force
 if((Get-Sha $dll) -cne $plan.dllSha256 -or (Get-Sha (Join-Path $paths.Target 'info.json')) -cne $plan.infoSha256){throw 'Installed file hash mismatch.'}
 foreach($entry in $protected){if((Get-Sha $entry.path) -cne $entry.sha256){throw 'Protected troop asset changed.'}}
 if((Get-Sha $paths.ConfigFile) -cne $cfgHash -or @(Compare-Fingerprint $others (Get-OthersFingerprint $paths)).Count){throw 'Other plugin/config changed.'}
 $before.version=$plan.version; $before.sourceCommit=$plan.sourceCommit; $before.installedAt=(Get-Date).ToString('o')
 $before.scriptExtender=$seCurrency.installedVersion
 $before | Add-Member -NotePropertyName scriptExtenderCurrency -NotePropertyValue $seCurrency -Force
 $before.builtFrom="Committed Fire Siphoner scoped delta over exact installed $($plan.baselineVersion) source; Sentinel/Garrison and withdrawn attack audio preserved"
 $before.buildFolder=$plan.source; $before.gameStarted=$false
 $before.files=@($before.files | Where-Object {$_.path -notin @('ByzantineUnits.dll','info.json')})+@(
  foreach($name in @('ByzantineUnits.dll','info.json')){
   $file=Get-Item -LiteralPath (Join-Path $paths.Target $name)
   [pscustomobject]@{path=$name;sha256=Get-Sha $file.FullName;bytes=$file.Length}
  })
 $event=[pscustomobject]@{version=$plan.version;sourceCommit=$plan.sourceCommit;assemblySha256=$plan.dllSha256;
  backup=$backup;rangeTiles=7;fanRadiusNearFine=2;fanModel='nearest-facing 22.5-degree sector; circular seven-tile cap';orderedTargetPursuit=$true;fixedGunFacing=$true;damagePerPulse=834;pulseTicks=4;attackSounds='withdrawn';offlineChecks=$plan.offlineChecks;liveAcceptance='pending author';gameStarted=$false}
 $before | Add-Member -NotePropertyName fireStreamIncident -NotePropertyValue $event -Force
 Write-Json $RecordPath $before; Write-Json (Join-Path $backup 'receipt.json') $event
 Copy-Item -LiteralPath $plan.compiledScope -Destination (Join-Path $backup 'compiled-scope.json')
 Write-Host "INSTALLED $($plan.version); rollback: $backup; author live QA pending."
}catch{
 $reason=$_
 if($changed){
  foreach($name in @('ByzantineUnits.dll','info.json')){Copy-Item -LiteralPath (Join-Path $backup $name) -Destination (Join-Path $paths.Target $name) -Force}
  Copy-Item -LiteralPath (Join-Path $backup 'installed.json') -Destination $RecordPath -Force
 }
 throw "Install stopped/restored: $reason"
}
