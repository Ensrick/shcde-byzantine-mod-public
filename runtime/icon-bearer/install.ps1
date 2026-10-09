# Build a committed, isolated Icon Bearer add-on. Never launch or stop the game.
[CmdletBinding()]
param([string]$GamePath, [string]$SourceCommit='HEAD', [switch]$DryRun)
$ErrorActionPreference='Stop'
. (Join-Path $PSScriptRoot '..\units\common.ps1')
if (-not $GamePath) { $GamePath=$DefaultGamePath }
$repo=(Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
$paths=Get-UnitsPaths $GamePath
$owner=Join-Path $paths.Target 'ByzantineUnits.dll'
if (-not (Test-Path -LiteralPath $owner)) { throw 'Install ByzantineUnits and its approved Icon Bearer art first.' }
$paths.Target=Join-Path $paths.Plugins 'ByzantineIconBearerController'
$paths.ConfigFile=Join-Path $paths.Config 'ByzantineIconBearerController.cfg'
$script:RecordPath=Join-Path $PSScriptRoot 'installed.json'
if (-not $DryRun) { Assert-GameClosed }
$owned=@('runtime/icon-bearer/src','runtime/icon-bearer/checks','runtime/icon-bearer/startup-checks','runtime/icon-bearer/IconBearerController.csproj',
 'runtime/icon-bearer/info.json','runtime/icon-bearer/install.ps1','runtime/icon-bearer/rollback.ps1',
 'runtime/preview/tools/unit_icon_bearer_attacks.py','runtime/preview/tools/unit_icon_bearer_final.py','runtime/preview/tools/unit_icon_bearer_victory.py',
 'runtime/preview/tools/icon_bearer_cut_timing.py','art/icon_bearer/cut_playback.json','art/icon_bearer/review/varangian_cut_timing_r19/CURRENT.json','art/icon_bearer/review/varangian_cut_install_r20/FINAL.json','art/icon_bearer/review/varangian_cut_install_r20/RENDER_CHECKS.json','art/icon_bearer/review/varangian_cut_install_r20/PROTECTED_THRUST.json',
 'art/icon_bearer/review/victory_r8/CURRENT.json','tools/dependencies/check_script_extender.ps1','runtime/units/src/NativeGuard.cs','runtime/units/common.ps1')
$dirty=Invoke-Native git (@('-C',$repo,'status','--porcelain','--')+$owned)
if ($dirty.ExitCode -ne 0 -or $dirty.Output.Trim()) { throw "Commit install inputs first: $($dirty.Output)" }
$resolved=Invoke-Native git @('-C',$repo,'rev-parse',"$SourceCommit^{commit}")
if ($resolved.ExitCode -ne 0) { throw $resolved.Output };$commit=$resolved.Output.Trim()
$run=Join-Path ([IO.Path]::GetTempPath()) ('icon-bearer-controller-'+$commit.Substring(0,10)+'-'+(Get-Date -Format 'yyyyMMdd-HHmmss'))
$source=Join-Path $run 'src';New-Item -ItemType Directory -Path $source | Out-Null
$export=Invoke-Native git @('-C',$repo,'archive','--format=tar','-o',(Join-Path $run 'source.tar'),$commit,'--',
 'runtime/icon-bearer','runtime/units/src/NativeGuard.cs','runtime/units/common.ps1','runtime/preview/tools/unit_icon_bearer_attacks.py',
 'runtime/preview/tools/unit_icon_bearer_final.py','runtime/preview/tools/unit_icon_bearer_victory.py',
 'runtime/preview/tools/icon_bearer_cut_timing.py','art/icon_bearer/cut_playback.json','art/icon_bearer/review/varangian_cut_timing_r19/CURRENT.json','art/icon_bearer/review/varangian_cut_install_r20/FINAL.json','art/icon_bearer/review/varangian_cut_install_r20/RENDER_CHECKS.json','art/icon_bearer/review/varangian_cut_install_r20/PROTECTED_THRUST.json',
 'art/icon_bearer/review/victory_r8/CURRENT.json','tools/dependencies/check_script_extender.ps1')
if ($export.ExitCode -ne 0) { throw $export.Output }
$unpack=Invoke-Native tar.exe @('-xf',(Join-Path $run 'source.tar'),'-C',$source)
if ($unpack.ExitCode -ne 0) { throw $unpack.Output }
[IO.File]::WriteAllText((Join-Path $source 'Directory.Build.props'),@'
<Project><PropertyGroup><PathMap>$(MSBuildThisFileDirectory)=/_/</PathMap><DebugType>none</DebugType><DebugSymbols>false</DebugSymbols></PropertyGroup></Project>
'@,$Utf8NoBom)
$project=Join-Path $source 'runtime\icon-bearer'
& (Join-Path $project 'checks/check_installed_abi.ps1') -GamePath $paths.Game -RepoPath $repo -OutputPath (Join-Path $run 'abi-before-build.json')
$dependencyPath=Join-Path $run 'dependency-stack.json'
& (Join-Path $project 'checks/check_dependency_stack.ps1') -GamePath $paths.Game -OutputPath $dependencyPath
$dependencies=Get-Content -LiteralPath $dependencyPath -Raw | ConvertFrom-Json
$ownerAtBuild=Get-Sha $owner
$controllerAtBuild=Get-Sha (Join-Path $paths.Target 'ByzantineIconBearerController.dll')
$built=Invoke-Native dotnet @('build',(Join-Path $project 'IconBearerController.csproj'),'-c','Release','--no-incremental','--nologo',"-p:GameDir=$($paths.Game)")
if ($built.ExitCode -ne 0) { throw $built.Output };Write-Host $built.Output
& (Join-Path $project 'checks\check_game_dependencies.ps1') -GamePath $paths.Game -AssemblyPath (Join-Path $project 'bin\Release\net481\ByzantineIconBearerController.dll')
& (Join-Path $project 'checks/verify_compiled_scope.ps1') -GamePath $paths.Game -Baseline (Join-Path $paths.Target 'ByzantineIconBearerController.dll') -Candidate (Join-Path $project 'bin/Release/net481/ByzantineIconBearerController.dll')
$atlas=Join-Path $repo 'runtime\preview\out\identity_units\IconBearerAttacks\body_bedouin_healer'
$victoryAtlas=Join-Path $repo 'runtime/preview/out/identity_units/IconBearerVictory/body_bedouin_healer'
& (Join-Path $project 'checks/reproduce_victory.ps1') -GamePath $paths.Game -AtlasPath $atlas -VictoryPath $victoryAtlas -RepoPath $repo
& (Join-Path $project 'checks\reproduce_serialization_failure.ps1') -GamePath $paths.Game -AtlasPath $atlas -RepoPath $repo
& (Join-Path $project 'checks/reproduce_cut_clock.ps1') -AtlasPath $atlas -RepoPath $repo
& (Join-Path $project 'checks\reproduce_chaining.ps1') -GamePath $paths.Game -RepoPath $repo
& (Join-Path $project 'checks\reproduce_presentation.ps1') -AtlasPath $atlas -RepoPath $repo
# The regression exports its failed baseline from Git; the archive has no .git.
# Run from the actual repository using the committed candidate fixture copies.
$env:ICON_BEARER_REGRESSION_REPO=$repo
try { & (Join-Path $project 'checks\reproduce_startup_guard.ps1') }
finally { Remove-Item Env:\ICON_BEARER_REGRESSION_REPO -ErrorAction SilentlyContinue }
$startup=Invoke-Native dotnet @('run','--project',(Join-Path $project 'startup-checks\StartupChecks.csproj'),'-c','Release','--framework','net9.0','--',$atlas)
[IO.File]::WriteAllText((Join-Path $run 'startup-checks.log'),$startup.Output,$Utf8NoBom)
if ($startup.ExitCode -ne 0 -or $startup.Output -notmatch 'ALL ICON BEARER STARTUP CHECKS PASSED') { throw $startup.Output }
Write-Host $startup.Output
$monoBuild=Invoke-Native dotnet @('build',(Join-Path $project 'startup-checks\StartupChecks.csproj'),'-c','Release','--framework','net481','--no-incremental',"-p:GameDir=$($paths.Game)")
if ($monoBuild.ExitCode -ne 0) {throw $monoBuild.Output}
$monoCheck=Invoke-Native py @('-3.13','-B',(Join-Path $project 'checks\run_game_mono.py'),'--game',$paths.Game,
 '--assembly',(Join-Path $project 'startup-checks\bin\Release\net481\StartupChecks.exe'),'--atlas',$atlas)
[IO.File]::WriteAllText((Join-Path $run 'installed-mono-checks.log'),$monoCheck.Output,$Utf8NoBom)
if ($monoCheck.ExitCode -ne 0 -or $monoCheck.Output -notmatch 'ALL INSTALLED MONO CHECKS PASSED') {throw $monoCheck.Output}
Write-Host $monoCheck.Output
$cutMono=Invoke-Native py @('-3.13','-B',(Join-Path $project 'checks/run_game_mono.py'),'--game',$paths.Game,
 '--assembly',(Join-Path $project 'startup-checks/bin/Release/net481/StartupChecks.exe'),'--atlas',$atlas,'--cut-clock-regression')
[IO.File]::WriteAllText((Join-Path $run 'cut-clock-mono.log'),$cutMono.Output,$Utf8NoBom)
if($cutMono.ExitCode -ne 0 -or $cutMono.Output -notmatch 'CUT_CLOCK_PASS'){throw $cutMono.Output}
Write-Host $cutMono.Output
$env:ICON_BEARER_TEST_VICTORY_ATLAS=$victoryAtlas
try {
 $victoryCheck=Invoke-Native py @('-3.13','-B',(Join-Path $project 'checks/run_game_mono.py'),'--game',$paths.Game,
  '--assembly',(Join-Path $project 'startup-checks/bin/Release/net481/StartupChecks.exe'),'--atlas',$atlas,'--victory-regression')
 [IO.File]::WriteAllText((Join-Path $run 'victory-mono-checks.log'),$victoryCheck.Output,$Utf8NoBom)
 if($victoryCheck.ExitCode -or $victoryCheck.Output -notmatch 'ALL ICON BEARER VICTORY CHECKS PASSED'){throw $victoryCheck.Output}
 Write-Host $victoryCheck.Output
} finally { Remove-Item Env:/ICON_BEARER_TEST_VICTORY_ATLAS -ErrorAction SilentlyContinue }
$audit=Invoke-Native py @('-3.13','-B','-m','unittest','discover','-s',(Join-Path $project 'checks'),'-p','test_audit_session.py')
[IO.File]::WriteAllText((Join-Path $run 'audit-checks.log'),$audit.Output,$Utf8NoBom)
if ($audit.ExitCode -ne 0) { throw $audit.Output };Write-Host $audit.Output
$checked=Invoke-Native dotnet @('run','--project',(Join-Path $project 'checks\ControllerChecks.csproj'),'-c','Release',"-p:GameDir=$($paths.Game)",'--',$paths.Game)
[IO.File]::WriteAllText((Join-Path $run 'native-checks.log'),$checked.Output,$Utf8NoBom)
if ($checked.ExitCode -ne 0 -or $checked.Output -notmatch 'ALL ICON BEARER CHECKS PASSED') { throw $checked.Output }
Write-Host $checked.Output
$atlas=Join-Path $repo 'runtime\preview\out\identity_units\IconBearerAttacks\body_bedouin_healer'
$verify=Invoke-Native py @('-3.13','-B',(Join-Path $project 'checks\verify_atlas.py'),$atlas)
if ($verify.ExitCode -ne 0) { throw $verify.Output };Write-Host $verify.Output
$manifest=Get-Content -LiteralPath (Join-Path $atlas 'manifest.json') -Raw | ConvertFrom-Json
$victoryVerify=Invoke-Native py @('-3.13','-B',(Join-Path $project 'checks/verify_victory_atlas.py'),$victoryAtlas)
if($victoryVerify.ExitCode){throw $victoryVerify.Output};Write-Host $victoryVerify.Output
$approval=Get-Content -LiteralPath (Join-Path $source 'art/icon_bearer/review/victory_r8/CURRENT.json') -Raw | ConvertFrom-Json
if($approval.author_review -cne 'approved' -or -not $approval.export_authorized -or
 $approval.candidate_sha256 -cne 'f0713e4e77c94c485644f65ebf6ce98bcd6c45297eaaaa86796813246970c067'){throw 'Exact R11 author approval missing.'}
$victoryModule=Join-Path $repo 'runtime/preview/tools/unit_icon_bearer_victory.py'
if([IO.File]::ReadAllText($victoryModule).Replace("`r`n","`n") -cne
 [IO.File]::ReadAllText((Join-Path $source 'runtime/preview/tools/unit_icon_bearer_victory.py')).Replace("`r`n","`n")){throw 'Victory exporter differs from committed candidate.'}
$victoryRaw=Get-Content -LiteralPath (Join-Path $repo 'runtime/preview/out/icon_bearer_victory/raw/victory/frames.json') -Raw | ConvertFrom-Json
if(@($victoryRaw.frames).Count -ne 1088){throw 'Incomplete approved victory raw bank.'}
foreach($frame in $victoryRaw.frames){
 if($frame.source.sha256 -cne $approval.candidate_sha256 -or $frame.source.unit_module_sha256 -ine (Get-Sha $victoryModule)){throw 'Unapproved or changed victory source.'}
}
if((Get-Sha (Join-Path $repo $victoryRaw.frames[0].source.source)) -ine $approval.candidate_sha256){throw 'Approved victory scene changed.'}
$victoryManifest=Get-Content -LiteralPath (Join-Path $victoryAtlas 'manifest.json') -Raw | ConvertFrom-Json
# Prove these frames were exported by the committed module, not a later working-tree edit.
$exportModule=Join-Path $source 'runtime\preview\tools\unit_icon_bearer_attacks.py'
$liveModule=Join-Path $repo 'runtime\preview\tools\unit_icon_bearer_attacks.py'
# Windows git archive can checkout CRLF while the rendered working module used LF.
# Prove committed text equivalence, then compare the raw frames' exact source bytes.
if ([IO.File]::ReadAllText($exportModule).Replace("`r`n","`n") -cne [IO.File]::ReadAllText($liveModule).Replace("`r`n","`n")) {
 throw 'Attack export module differs from the selected committed source.'
}
$cutProfile=Get-Content -LiteralPath (Join-Path $source 'art/icon_bearer/cut_playback.json') -Raw | ConvertFrom-Json
$cutFinal=Get-Content -LiteralPath (Join-Path $source 'art/icon_bearer/review/varangian_cut_install_r20/FINAL.json') -Raw | ConvertFrom-Json
if($cutProfile.freeze_state -cne 'FINAL' -or $cutProfile.rate -ne 0.8 -or $cutProfile.export_phases -ne 64 -or
 $cutProfile.scene_sha256 -cne 'e455d2df4550d7d8b6bb1f5cf76e0a2a27aacfceeb3b4d05c46903b89a5a8218' -or
 $cutProfile.cloak_return_guard.state -cne 'AUTHOR_RESOLVED' -or
 $cutProfile.installation_authorization.author_words -cne 'Install, the the cloak rest issue is fixed' -or
 $cutFinal.native_cycle_updates -ne 61){throw 'Exact R19 author approval/FINAL clock/cloth resolution missing.'}
foreach($input in $cutFinal.inputs.PSObject.Properties){
 if((Get-Sha (Join-Path $repo $input.Name)) -ine $input.Value){throw "Frozen render input changed: $($input.Name)"}
}
$moduleHash=Get-Sha $liveModule
$sceneHashes=[ordered]@{}
foreach ($block in @('thrust','cut')) {
 $raw=Get-Content -LiteralPath (Join-Path $repo "runtime\preview\out\icon_bearer_attacks\raw\$block\frames.json") -Raw | ConvertFrom-Json
 if (@($raw.frames).Count -ne 512) { throw "Incomplete source bank: $block" }
 $first=$raw.frames[0].source
 if ((Get-Sha (Join-Path $repo $first.source)) -ine $first.sha256) {throw "Approved scene changed: $block"}
 foreach ($frame in $raw.frames) {
  if ($frame.source.unit_module_sha256 -ine $moduleHash -or $frame.source.sha256 -ine $first.sha256 -or $frame.source.source -cne $first.source) {
   throw "Uncommitted or changed approved attack input: $block"
  }
 }
 if($block -eq 'cut' -and $first.sha256 -ine $cutProfile.scene_sha256){throw 'Cut raw bank does not use the selected R17 source.'}
 $sceneHashes[$block]=$raw.frames[0].source.sha256
}
$renderReport=Get-Content -LiteralPath (Join-Path $source 'art/icon_bearer/review/varangian_cut_install_r20/RENDER_CHECKS.json') -Raw | ConvertFrom-Json
$protectedThrust=Get-Content -LiteralPath (Join-Path $source 'art/icon_bearer/review/varangian_cut_install_r20/PROTECTED_THRUST.json') -Raw | ConvertFrom-Json
if($renderReport.state -cne 'PASS_RENDER_AND_THRUST_PRESERVATION' -or
 (Get-Sha (Join-Path $atlas 'manifest.json')) -ine $renderReport.atlas_manifest_sha256 -or
 (Get-Sha (Join-Path $paths.Target 'attacks/manifest.json')) -ine $renderReport.previous_atlas_manifest_sha256 -or
 $renderReport.thrust_installed_atlas_crops_and_masks_identical -ne 512 -or
 $protectedThrust.state -cne 'PRESERVED_ORIGINAL_FINISHED_THRUST'){throw 'Exact prior thrust preservation/new cut atlas evidence changed.'}
foreach($block in @('thrust','cut')){
 if((Get-Sha (Join-Path $repo ("runtime/preview/out/icon_bearer_attacks/raw/"+$block+"/frames.json"))) -ine $renderReport.raw_manifests_sha256.$block){throw 'Verified raw manifest changed after rendering.'}
}
$provenance=Join-Path (Split-Path $atlas -Parent) 'sources.json'
if (-not (Test-Path -LiteralPath $provenance)) { throw 'Private attack provenance sources.json is missing.' }
$plan=New-Object System.Collections.Generic.List[object]
$plan.Add(@{Name='ByzantineIconBearerController.dll';Source=(Join-Path $project 'bin\Release\net481\ByzantineIconBearerController.dll')})
$plan.Add(@{Name='info.json';Source=(Join-Path $project 'info.json')})
$plan.Add(@{Name='attacks\sources.json';Source=$provenance})
foreach ($name in @('manifest.json','frames.tsv')+@($manifest.pages | ForEach-Object {$_.name;$_.mask})) {
 if ([IO.Path]::GetFileName($name) -cne $name) { throw 'Invalid atlas leaf name.' }
 $plan.Add(@{Name=('attacks\'+$name);Source=(Join-Path $atlas $name)})
}
$plan.Add(@{Name='victory/sources.json';Source=(Join-Path (Split-Path $victoryAtlas -Parent) 'sources.json')})
foreach($name in @('manifest.json','frames.tsv')+@($victoryManifest.pages|ForEach-Object {$_.name;$_.mask})){
 if([IO.Path]::GetFileName($name) -cne $name){throw 'Invalid victory atlas leaf.'}
 $plan.Add(@{Name=('victory/'+$name);Source=(Join-Path $victoryAtlas $name)})
}
foreach ($item in $plan) {$item.Sha=Get-Sha $item.Source}
if ($DryRun) { $plan | ForEach-Object {Write-Host "Would install $($_.Name), SHA-256 $($_.Sha)"};return }
Assert-GameClosed
& (Join-Path $project 'checks/check_dependency_stack.ps1') -GamePath $paths.Game -OutputPath (Join-Path $run 'deployment-dependency-stack.json')
$freshDependencies=Get-Content -LiteralPath (Join-Path $run 'deployment-dependency-stack.json') -Raw | ConvertFrom-Json
if($dependencies.scriptExtender.installedSha256 -cne $freshDependencies.scriptExtender.installedSha256 -or
 ($dependencies.members|ConvertTo-Json -Depth 8 -Compress) -cne ($freshDependencies.members|ConvertTo-Json -Depth 8 -Compress)){throw 'Dependencies changed during build; staging invalidated.'}
if((Get-Sha $owner) -cne $ownerAtBuild -or (Get-Sha (Join-Path $paths.Target 'ByzantineIconBearerController.dll')) -cne $controllerAtBuild){throw 'Owner or companion changed during build; re-audit the new installed baseline.'}
Assert-GameClosed
$previousRecord=Read-Record
if($previousRecord){foreach($file in $previousRecord.files){if((Get-Sha (Join-Path $paths.Target $file.name)) -ine $file.sha256){throw 'Installed companion baseline differs from receipt.'}}}
$lockTool=Join-Path $repo 'tools/game_install/install_lock.py'
$lockResult=Invoke-Native py @('-3.13','-B',$lockTool,'acquire','--game',$paths.Game,'--session','Sol Icon Bearer installer','--purpose','Approved R19 cut atlas/controller transaction')
if($lockResult.ExitCode -ne 0){throw $lockResult.Output}
$installToken=$lockResult.Output.Trim()
try {
Assert-GameClosed
if((Get-Sha $owner) -cne $ownerAtBuild -or (Get-Sha (Join-Path $paths.Target 'ByzantineIconBearerController.dll')) -cne $controllerAtBuild){throw 'Installed baseline changed while acquiring the shared install lock.'}
& (Join-Path $project 'checks/check_installed_abi.ps1') -GamePath $paths.Game -RepoPath $repo -OutputPath (Join-Path $run 'abi-before-write.json')
$nativeMenuConfig=& (Join-Path $project 'checks/enable_native_cheer.ps1') -GamePath $paths.Game -BackupPath (Join-Path $run 'native-cheer-config-before.cfg')
$before=Get-OthersFingerprint $paths
$ownerSha=Get-Sha $owner
$backup=Join-Path $PSScriptRoot ('backups\'+(Get-Date -Format 'yyyyMMdd-HHmmss')+'-controller')
if (-not [IO.Path]::GetFullPath($paths.Target).StartsWith([IO.Path]::GetFullPath($paths.Plugins).TrimEnd('\')+'\',[StringComparison]::OrdinalIgnoreCase) -or
 -not [IO.Path]::GetFullPath($backup).StartsWith([IO.Path]::GetFullPath($PSScriptRoot).TrimEnd('\')+'\backups\',[StringComparison]::OrdinalIgnoreCase)) {throw 'Install folder or backup escapes its owner.'}
New-Item -ItemType Directory -Path $backup | Out-Null
if($nativeMenuConfig.changed){
 Copy-Item -LiteralPath (Join-Path $run 'native-cheer-config-before.cfg') -Destination (Join-Path $backup 'native-cheer-config-before.cfg')
 $nativeMenuConfig.backup=$backup.Substring($repo.Length+1).Replace('\','/')+'/native-cheer-config-before.cfg'
}
$hadPrevious=Test-Path -LiteralPath $paths.Target
Assert-GameClosed
if ($hadPrevious) { Move-Item -LiteralPath $paths.Target -Destination (Join-Path $backup 'previous') }
if (Test-Path -LiteralPath $RecordPath) { Copy-Item -LiteralPath $RecordPath -Destination (Join-Path $backup 'installed.json') }
try {
 New-Item -ItemType Directory -Path $paths.Target | Out-Null
 foreach ($item in $plan) {
  Assert-GameClosed
  $target=Join-Path $paths.Target $item.Name
  New-Item -ItemType Directory -Force -Path (Split-Path $target -Parent) | Out-Null
  Copy-Item -LiteralPath $item.Source -Destination $target
  if ((Get-Sha $target) -cne $item.Sha) { throw "Install checksum failed: $($item.Name)" }
 }
 if ((Compare-Fingerprint $before (Get-OthersFingerprint $paths)).Count -or (Get-Sha $owner) -cne $ownerSha) { throw 'Other installed files changed during install.' }
 & (Join-Path $project 'checks/check_installed_abi.ps1') -GamePath $paths.Game -RepoPath $repo -OutputPath (Join-Path $run 'abi-after-write.json')
 $abiAfter=Get-Content -LiteralPath (Join-Path $run 'abi-after-write.json') -Raw | ConvertFrom-Json
 $record=[ordered]@{schema='byzantine-icon-bearer-controller/1';version='0.1.6';state='INSTALLED';
  sourceCommit=$commit;installed=(Get-Date -Format o);target='BepInEx/plugins/ByzantineIconBearerController';
  backup=$backup.Substring($repo.Length+1).Replace('\','/');hadPrevious=$hadPrevious;
  ownerDllSha256=$ownerSha;approvedSceneSha256=$sceneHashes;
  cut=[ordered]@{sceneSha256=$cutProfile.scene_sha256;rate=0.8;intendedSeconds=1.53125;nativeSeconds=1.525;updates=61;phases=64;facings=8;authorWords=$cutProfile.installation_authorization.author_words;clockRegression='committed0.1.5 Rule RED; candidate real Paint full clock GREEN in desktop and installed game Mono, controlled Unity/native snapshots';historicalClothDiagnostics='retained; visible rest resolved by author'};
  victory=[ordered]@{sceneSha256=$approval.candidate_sha256;action=$approval.action;authorWords=$approval.author_words;frames=136;facings=8;fps=30;nativeHealingStateWritten=$false;
   regression='0.1.4 real Paint RED; production candidate full loader/paint GREEN in desktop and installed game Mono. Unity hosting/native controller are doubles in managed tests.'};
  dependencyStack=$freshDependencies;
  abiSummary=$abiAfter.Summary;
  nativeMenuConfig=$nativeMenuConfig;
  files=@($plan | ForEach-Object {[ordered]@{name=$_.Name.Replace('\','/');sha256=$_.Sha}});
  nativeChecks='passed; actual native enemy cursor/right-click AttackUnit command construction, exact selection gate, acquisition/FSM, 700-beat repeated combat with real native end routine (timer arithmetic simulated), ordinary-Healer passthrough, conflict/hash refusal and detach';
  chainingRegression='committed 0.1.3 RED: native cursor rejects carrier and settled pose tail; same fixture candidate GREEN';
  startupChecks='passed; production Awake, dependency replay, destroyed Unity owner, identity adapter, persistent driver, complete production AttackArt manifest/hash/texture/material/sprite loader, actual renderer assignment, delayed and failed startup';
  dependencyChecks='passed; compiled controller direct references resolve with matching identity from active installed game/core/extender directories, no SDK/GAC fallback or System.Runtime.Serialization';
  installedMonoChecks='passed; complete production managed startup and art loader run in isolated process using game embedded Mono and installed managed profile; Unity hosting and native hook are controlled doubles';
  baselineRegression='failed commit actual adapter RED (exit17); same fixture candidate GREEN; forced clean builds';
  serializationRegression='failed 0.1.1 actual loader RED (exact FileNotFoundException/exit17) in installed Mono; candidate same atlas GREEN';
  presentationRegression='previous 0.1.2 production Paint/full-size sprite and 195/98 attack clocks RED; candidate95% geometry and61/64 active-cycle clocks GREEN (approved R19 cut, original thrust retained)';
  presentation=[ordered]@{worldScale=0.95;cutPlaybackRate=0.8;thrustPlaybackRate=1.35;cutUpdates=61;thrustUpdates=64;cutPlayablePhases=64;thrustPlayablePhases=56;meleeAudio='OPEN I-09; no audio implementation changed'};
  auditChecks='passed; 10 session/file/config regressions; loaded versus activated, walk versus run, overwrite and stale-version evidence';
  review='runtime/icon-bearer/CUT_INSTALL_REVIEW_2026-10-08.md; formal self-audit; R19 cut/source timing author approved, new installed action/continuous chaining await author live verdict';
  diagnostics='IBDIAG in BepInEx log and owned diagnostics/session-*.log; 3000-record and 32-unit caps; TraceMovement defaults true';
  atlasChecks='1024 frames; all facings, hashes, page bounds, pivots and mask strength verified';
  others=[ordered]@{count=$before.Count;unchanged=$true};liveAcceptance='pending'}
 Write-Json $RecordPath $record
 $journal=Invoke-Native py @('-3.13','-B',$lockTool,'record','--game',$paths.Game,'--session','Sol Icon Bearer installer','--summary','Installed approved R19 cut/controller0.1.6 at80% timing/61 beats; all8facings and protected files verified; author live verdict pending.','--receipt','runtime/icon-bearer/installed.json','--abicheck',('PASS: '+$abiAfter.Summary.Targets+' assemblies; '+$abiAfter.Summary.Warnings+' warnings.'))
 if($journal.ExitCode -ne 0){throw $journal.Output}
 Write-Host "INSTALLED0.1.6 from $commit. Approved R19 cut:64 phases/eightfacings,80% timing/61 native beats with final recovery and immediate chaining. Thrust/Cheer/pace/size/other units preserved. Live review pending. Rollback: runtime/icon-bearer/rollback.ps1."
} catch {
 if(Get-Process -Name $script:GameProcess -ErrorAction SilentlyContinue){throw 'Game started during installation; further writes stopped. Retained rollback backup needs recovery after the game closes.'}
 if (Test-Path -LiteralPath $paths.Target) { Move-Item -LiteralPath $paths.Target -Destination (Join-Path $backup 'failed') }
 if ($hadPrevious) { Move-Item -LiteralPath (Join-Path $backup 'previous') -Destination $paths.Target }
 if (Test-Path -LiteralPath (Join-Path $backup 'installed.json')) {Copy-Item -LiteralPath (Join-Path $backup 'installed.json') -Destination $RecordPath -Force}
 elseif (Test-Path -LiteralPath $RecordPath) {Move-Item -LiteralPath $RecordPath -Destination (Join-Path $backup 'failed-receipt.json')}
 & (Join-Path $project 'checks/check_installed_abi.ps1') -GamePath $paths.Game -RepoPath $repo -OutputPath (Join-Path $run 'abi-after-rollback.json')
 $rolled=Get-Content -LiteralPath (Join-Path $run 'abi-after-rollback.json') -Raw | ConvertFrom-Json
 $rollbackJournal=Invoke-Native py @('-3.13','-B',$lockTool,'record','--game',$paths.Game,'--session','Sol Icon Bearer installer',
 '--summary','Failed0.1.6 transaction restored prior companion; ABI checked after rollback.','--receipt','runtime/icon-bearer/installed.json',
 '--abicheck',('PASS: '+$rolled.Summary.Targets+' assemblies; '+$rolled.Summary.Warnings+' warnings.'))
 if($rollbackJournal.ExitCode -ne 0){Write-Warning $rollbackJournal.Output}
 throw
}
} finally {
 $released=Invoke-Native py @('-3.13','-B',$lockTool,'release','--game',$paths.Game,'--token',$installToken)
 if($released.ExitCode -ne 0){Write-Warning $released.Output}
}
