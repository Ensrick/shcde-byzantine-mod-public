[CmdletBinding()]
param(
 [Parameter(Mandatory=$true)][string]$GamePath,
 [Parameter(Mandatory=$true)][string]$PackagePath,
 [Parameter(Mandatory=$true)][string]$ExpectedVersion,
 [Parameter(Mandatory=$true)][string]$ExpectedPackageSha256,
 [Parameter(Mandatory=$true)][string]$ExpectedBaselineSha256,
 [Parameter(Mandatory=$true)][string]$BackupPath,
 [Parameter(Mandatory=$true)][string]$OutputPath,
 # Plugins rebuilt or migrated for the new SE (tools/abi/install_abi_migration.py bundle). Checked by the
 # compatibility gate in place of the files they replace and installed in the same transaction.
 [string]$DependentBundle,
 [string]$OwnerResultPath,
 [switch]$Recover,
 [string]$StoppedOwnerReceipt,
 [string]$ExpectedStoppedOwnerReceiptSha256
)
# Official complete bundle only. No launches, process input or recursive deletes.
$ErrorActionPreference='Stop'
. (Join-Path $PSScriptRoot 'check_script_extender.ps1')
. (Join-Path $PSScriptRoot 'se_update_transaction.ps1')
$game=[IO.Path]::GetFullPath($GamePath).TrimEnd('\')
$backup=[IO.Path]::GetFullPath($BackupPath).TrimEnd('\')
$package=[IO.Path]::GetFullPath($PackagePath)
$output=[IO.Path]::GetFullPath($OutputPath)
if($output.Equals($game,[StringComparison]::OrdinalIgnoreCase) -or $output.StartsWith($game+'\',[StringComparison]::OrdinalIgnoreCase) -or
 $output.Equals($backup,[StringComparison]::OrdinalIgnoreCase) -or $output.StartsWith($backup+'\',[StringComparison]::OrdinalIgnoreCase)){
 throw 'Receipt must be outside game and rollback bundle paths.'
}
function Assert-SEGameClosed {
 if(Get-Process -Name 'Stronghold Crusader Definitive Edition' -ErrorAction SilentlyContinue){throw 'Game running; dependency update refused. No launch/close/input is performed.'}
}
function SEHash([string]$path){(Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash}
function Assert-SEChild([string]$path,[string]$parent){
 $full=[IO.Path]::GetFullPath($path); $prefix=[IO.Path]::GetFullPath($parent).TrimEnd('\')+'\'
 if(-not $full.StartsWith($prefix,[StringComparison]::OrdinalIgnoreCase)){throw 'Resolved dependency path escapes its intended root.'}
}
if($Recover){
 Assert-SEGameClosed
 if(-not $StoppedOwnerReceipt -or $ExpectedStoppedOwnerReceiptSha256 -notmatch '^[0-9a-fA-F]{64}$' -or (SEHash $StoppedOwnerReceipt) -ine $ExpectedStoppedOwnerReceiptSha256){throw 'Exact closed-owner receipt required for crash recovery.'}
 $proof=(Read-SEBundleJSON $StoppedOwnerReceipt).Value
 if($proof.jobEmpty -ne $true -or $proof.jobClosedAndInvalidated -ne $true){throw 'Original owned Job closure is unproved.'}
 $state=Read-SEUpdatePrestate $game $backup $output $ExpectedVersion $ExpectedPackageSha256 $ExpectedBaselineSha256
 if($state.Dependent){throw 'Hard-kill recovery of dependent child writes is not qualified; preserve the cohort and lock.'}
 if(-not $state.OwnerResultPath -or -not([IO.Path]::GetFullPath($StoppedOwnerReceipt)).Equals($state.OwnerResultPath,[StringComparison]::OrdinalIgnoreCase)){throw 'Closed-owner receipt is not bound to this transaction.'}
 $writer=$null
 try{$writer=[Diagnostics.Process]::GetProcessById([int]$state.WriterPid)}catch [ArgumentException]{}
 if($writer){try{if($writer.StartTime.ToFileTimeUtc() -eq [long]$state.WriterStartFileTime){throw 'Original transaction writer is still alive; recovery refused.'}}finally{$writer.Dispose()}}
 Assert-SELockOwner $game $state.Token
 try{
  Restore-SEUpdatePrestate $state $game $backup $state.Token
  Assert-SEGameClosed
  & dotnet (Join-Path $PSScriptRoot '../abi/AbiCheck/bin/Release/net9.0/AbiCheck.dll') --game $game --native --quiet
  if($LASTEXITCODE -ne 0){throw 'Restored cohort native ABI check failed.'}
  Write-SERecoveryJSON (Join-Path $backup 'recovery-result.json') @{schema='official_se_crash_recovery/1';transactionId=$state.id;restoredOld=$true;nativeAbiPassed=$true;ownerReceipt=$StoppedOwnerReceipt;ownerReceiptSha256=$ExpectedStoppedOwnerReceiptSha256;gameStarted=$false}
  $lockScript=Join-Path $PSScriptRoot '../game_install/install_lock.py'
  & py -3 $lockScript record --game $game --session ('update_script_extender recovery '+$ExpectedVersion) --summary 'Interrupted SE transaction: complete old cohort restored and native ABI passed' --receipt (Join-Path $backup 'recovery-result.json') --abicheck 'PASS restored complete old cohort' | Out-Null
  if($LASTEXITCODE -ne 0){throw 'Recovery journal failed; retain lock and evidence.'}
  & py -3 $lockScript release --game $game --token $state.Token | Out-Null
  if($LASTEXITCODE -ne 0){throw 'Recovery lock release failed.'}
 }catch{Write-Warning -WarningAction Continue 'Recovery incomplete: preserve the exact lock, backup and original closed-Job evidence; do not launch.';throw}
 Write-Host 'RECOVERED: complete old cohort restored; no game launch.'
 return
}
Assert-SEGameClosed
if(Test-Path -LiteralPath $output -PathType Leaf){throw 'Use a fresh receipt file; existing output is protected.'}
if($OwnerResultPath){$OwnerResultPath=[IO.Path]::GetFullPath($OwnerResultPath)}
if(Test-Path -LiteralPath $backup){throw 'Use a fresh dependency backup directory.'}
if([IO.Path]::GetPathRoot($game) -ne [IO.Path]::GetPathRoot($backup)){throw 'Atomic bundle moves require backup on the game drive.'}
if($backup.StartsWith($game+'\',[StringComparison]::OrdinalIgnoreCase)){throw 'Keep dependency backup outside the game, especially plugin/patcher scanning paths.'}
if((SEHash $package) -ine $ExpectedPackageSha256){throw 'Official package checksum mismatch; no game files changed.'}
$prior=Test-ScriptExtenderCurrency -GamePath $game
if(-not $prior.latestVersion -or [version]$prior.latestVersion -ne [version]($ExpectedVersion+'.0')){throw 'Official latest stable changed or could not be verified; replan dependency update.'}
if($prior.installedSha256 -ine $ExpectedBaselineSha256){throw 'Installed dependency changed; replan against actual baseline.'}
$nonce=[Guid]::NewGuid().ToString('N')
$packages=@(Invoke-RestMethod -Uri ('https://gitlab.com/api/v4/projects/74440776/packages?package_type=generic&package_name=shcdese&per_page=100&order_by=created_at&sort=desc&check='+$nonce) -TimeoutSec 30 -Headers @{'Cache-Control'='no-cache'} | ForEach-Object {$_})
$officialPackage=@($packages | Where-Object {$_.name -ceq 'shcdese' -and $_.version -ceq $ExpectedVersion})
if($officialPackage.Count -ne 1){throw 'Official runtime package identity missing/ambiguous; no deployment.'}
$officialFiles=@(Invoke-RestMethod -Uri ('https://gitlab.com/api/v4/projects/74440776/packages/'+$officialPackage[0].id+'/package_files?per_page=100&check='+$nonce) -TimeoutSec 30 -Headers @{'Cache-Control'='no-cache'} | ForEach-Object {$_})
$officialArchive=@($officialFiles | Where-Object {$_.file_name -ceq 'SHCDESE.zip'})
if($officialArchive.Count -ne 1 -or $officialArchive[0].file_sha256 -ine $ExpectedPackageSha256){throw 'Caller package digest differs from official registry; no deployment.'}
$stage=$backup+'-official-stage'
if(Test-Path -LiteralPath $stage){throw 'Staging path already exists.'}
Assert-SEChild $stage (Split-Path $backup)
New-Item -ItemType Directory -Path $stage | Out-Null
Add-Type -AssemblyName System.IO.Compression.FileSystem
$zip=[IO.Compression.ZipFile]::OpenRead($package)
$entries=New-Object System.Collections.Generic.List[object]
try{
 foreach($entry in $zip.Entries){
  $name=$entry.FullName
  if($name -match '(^/|:|\\|(^|/)\.\.?(/|$))'){throw 'Unsafe archive path.'}
  if($name -notmatch '^(BepInEx/(plugins/000shcdese/|patchers/SHCDESE.KillSwitch/|config/)|BepInEx/(plugins|patchers)/$|msvcp140\.dll$|shcde-vanilla\.(bat|sh)$)'){throw 'Official package layout changed; inspect before deployment.'}
  $dest=Join-Path $stage ($name.Replace('/','\')); Assert-SEChild $dest $stage
  if($name.EndsWith('/')){New-Item -ItemType Directory -Force -Path $dest | Out-Null;continue}
  New-Item -ItemType Directory -Force -Path (Split-Path $dest) | Out-Null
  [IO.Compression.ZipFileExtensions]::ExtractToFile($entry,$dest,$false)
  $entries.Add([pscustomobject]@{path=$name;sha256=SEHash $dest;bytes=$entry.Length})
 }
}finally{$zip.Dispose()}
if((SEHash $package) -ine $ExpectedPackageSha256){throw 'Official package changed during preparation; no game files changed.'}
$newInfo=Get-Content -LiteralPath (Join-Path $stage 'BepInEx/plugins/000shcdese/info.json') -Raw | ConvertFrom-Json
$oldInfo=Get-Content -LiteralPath (Join-Path $game 'BepInEx/plugins/000shcdese/info.json') -Raw | ConvertFrom-Json
if($newInfo.Version -cne $ExpectedVersion){throw 'Official bundle metadata version mismatch.'}
if(@(Compare-Object @($oldInfo.SupportedGameVersions) @($newInfo.SupportedGameVersions)).Count){throw 'Supported game build set changed; audit actual game version before updating.'}
$newDll=Join-Path $stage 'BepInEx/plugins/000shcdese/SHCDESE.dll'
if([Reflection.AssemblyName]::GetAssemblyName($newDll).Version -ne [version]($ExpectedVersion+'.0')){throw 'Official assembly version mismatch.'}
# Compatibility gate (incident 2026-10-08, docs/incidents/2026-10-08_SE_2.14_ABI_BREAK.md): currency is
# not compatibility. Every installed plugin (with the dependent bundle applied) must link against the
# staged candidate and no plugin native site may collide with a hook the candidate adds. Mandatory:
# a failure stops here, before any game file changes.
$gateReport=$output+'.compat.json'
$gateArgs=@('-3',(Join-Path $PSScriptRoot '..\abi\check_candidate_se.py'),'--game',$game,'--candidate-se',(Join-Path $stage 'BepInEx\plugins\000shcdese'),'--json',$gateReport)
if($DependentBundle){$gateArgs+=@('--bundle',[IO.Path]::GetFullPath($DependentBundle))}
$gateOutput=& py @gateArgs 2>&1
$gateOutput | ForEach-Object {Write-Host $_}
if($LASTEXITCODE -ne 0){throw "Compatibility gate FAILED for SE ${ExpectedVersion}: installed plugins would break (report $gateReport). No game files changed. Migrate or rebuild the listed plugins and pass them with -DependentBundle."}
$owned=@('BepInEx/plugins/000shcdese','BepInEx/patchers/SHCDESE.KillSwitch')
function Protected-SEFingerprint([string[]]$Exclude=@()) {return Get-SEProtectedState $game $Exclude}
$protected=Protected-SEFingerprint
$configs=@(Get-ChildItem -LiteralPath (Join-Path $game 'BepInEx/config') -File | ForEach-Object {[pscustomobject]@{path=$_.Name;sha256=SEHash $_.FullName}})
$troopDll=Join-Path $game 'BepInEx/plugins/ByzantineUnits/ByzantineUnits.dll'
$troopHash=SEHash $troopDll
# One writer at a time for the shared game, and a journal entry for every change (incident 2026-10-08).
$lockScript=Join-Path $PSScriptRoot '..\game_install\install_lock.py'
$callerTokenExists=Test-Path Env:BYZANTINE_INSTALL_LOCK_TOKEN
$callerToken=$env:BYZANTINE_INSTALL_LOCK_TOKEN
$transactionFailure=$null;$transactionState=$null;$keepLock=$false
$lockToken=& py -3 $lockScript acquire --game $game --session ('update_script_extender '+$ExpectedVersion) --purpose ('Script Extender '+$prior.installedVersion+' -> '+$ExpectedVersion)
if($LASTEXITCODE -ne 0){throw 'Another session holds the game install lock; no game files changed.'}
$activeLockToken=([string]$lockToken -replace '^nested:','')
$env:BYZANTINE_INSTALL_LOCK_TOKEN=$activeLockToken
try{
Assert-SELockOwner $game $activeLockToken
New-Item -ItemType Directory -Path $backup | Out-Null
$moved=New-Object System.Collections.Generic.List[string]
$copied=New-Object System.Collections.Generic.List[string]
$dependentSnapshot=$null;$ownedBefore=@{};$ownedCandidate=@{};$rootBefore=@{};$replacementStarted=$false
try{
 if($DependentBundle){$dependentSnapshot=Save-SEDependentBefore $game ([IO.Path]::GetFullPath($DependentBundle)) $backup}
 foreach($relative in $owned){$ownedBefore[$relative]=Get-SETreeState (Join-Path $game $relative);$ownedCandidate[$relative]=Get-SETreeState (Join-Path $stage $relative)}
 $dependentTargets=@();if($dependentSnapshot){$dependentTargets=@($dependentSnapshot.Rows | ForEach-Object {$_.Target})}
 $protectedAfterDependent=Protected-SEFingerprint $dependentTargets
 Assert-SEGameClosed
 if((SEHash (Join-Path $game 'BepInEx/plugins/000shcdese/SHCDESE.dll')) -ine $ExpectedBaselineSha256 -or (Protected-SEFingerprint) -cne $protected){throw 'Baseline changed during preparation; no bundle replacement.'}
 Assert-SEDependentState $dependentSnapshot 'before'
 Assert-SELockOwner $game $activeLockToken
 $transactionState=Save-SEUpdatePrestate $game $backup $output $activeLockToken $ExpectedVersion $ExpectedPackageSha256 $ExpectedBaselineSha256 $ownedBefore $ownedCandidate $entries.ToArray() $dependentSnapshot $protected $protectedAfterDependent $OwnerResultPath
 $replacementStarted=$true
 foreach($relative in $owned){
  Assert-SEGameClosed;Assert-SELockOwner $game $activeLockToken
  $target=Join-Path $game $relative; Assert-SEChild $target $game
  $saved=Join-Path $backup $relative; Assert-SEChild $saved $backup
  New-Item -ItemType Directory -Force -Path (Split-Path $saved) | Out-Null
  Add-SERecoveryIntent $backup 'owned-old-move' $relative
  if(Test-Path -LiteralPath $target){Move-Item -LiteralPath $target -Destination $saved}
  $moved.Add($relative)
  Add-SERecoveryIntent $backup 'owned-candidate-move' $relative
  Move-Item -LiteralPath (Join-Path $stage $relative) -Destination $target
 }
 foreach($entry in $entries){
  $relative=$entry.path
  if($relative.StartsWith('BepInEx/plugins/') -or $relative.StartsWith('BepInEx/patchers/')){continue}
  # Existing user config remains byte-identical; BepInEx adds new defaults on load.
  if($relative.StartsWith('BepInEx/config/') -and (Test-Path -LiteralPath (Join-Path $game $relative))){continue}
  Assert-SEGameClosed;Assert-SELockOwner $game $activeLockToken
  $target=Join-Path $game $relative; Assert-SEChild $target $game
  $saved=Join-Path $backup $relative; Assert-SEChild $saved $backup
  $prepared=@($transactionState.Roots | Where-Object {$_.Relative -ceq $relative});if($prepared.Count -ne 1){throw 'Root replacement was not prepared.'}
  $rootBefore[$relative]=$prepared[0]
  Add-SERecoveryIntent $backup 'root-replace' $relative
  $copied.Add($relative)
  if($rootBefore[$relative].Before -and (SEHash $saved) -cne $rootBefore[$relative].Before){throw 'Root member backup differs before replacement.'}
  Copy-SEAtomicFile (Join-Path $stage $relative) $target $entry.sha256 $rootBefore[$relative].Before $backup
 }
 foreach($entry in $entries){
  if($entry.path.StartsWith('BepInEx/config/')){continue}
  if((SEHash (Join-Path $game $entry.path)) -cne $entry.sha256){throw 'Installed official bundle member checksum mismatch.'}
 }
 if((Protected-SEFingerprint) -cne $protected -or (SEHash $troopDll) -cne $troopHash){throw 'Protected plugins/config changed during update.'}
 foreach($cfg in $configs){if((SEHash (Join-Path $game ('BepInEx/config/'+$cfg.path))) -cne $cfg.sha256){throw 'User config changed.'}}
 $dependentReceipt=$null
 if($DependentBundle){
  Assert-SEGameClosed;Assert-SELockOwner $game $activeLockToken
  Add-SERecoveryIntent $backup 'dependent-install'
  $dep=& py -3 (Join-Path $PSScriptRoot '..\abi\install_abi_migration.py') --game $game --bundle $dependentSnapshot.Frozen --expected-targets (Join-Path $backup 'dependent-before.json') --receipt-dir (Join-Path $backup 'dependent-receipts') 2>&1
  $depExit=$LASTEXITCODE
  $dep | ForEach-Object {Write-Host $_}
  if($depExit -ne 0){throw 'Dependent plugin bundle failed; restoring the complete previous cohort.'}
  Assert-SEDependentState $dependentSnapshot 'after'
  if(-not(Test-SETreeEqual (Get-SETreeState $dependentSnapshot.Frozen) $dependentSnapshot.FrozenState)){throw 'Frozen dependent bundle changed.'}
  $receipts=@($dep | Where-Object {"$_" -like 'Receipt: *'})
  if($receipts.Count -ne 1){throw 'Dependent install did not return one receipt.'}
  $dependentReceipt=Assert-SEDependentReceipt ([string]$receipts[0] -replace '^Receipt: ','') $dependentSnapshot $game $backup ([IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../..')))
 }
 Assert-SEGameClosed
 if((Protected-SEFingerprint $dependentTargets) -cne $protectedAfterDependent){throw 'Unrelated plugins/config changed during dependent installation.'}
 foreach($cfg in $configs){if((SEHash (Join-Path $game ('BepInEx/config/'+$cfg.path))) -cne $cfg.sha256){throw 'User config changed.'}}
 # Validate the actual installed cohort before publishing success. Keep these fixed
 # passive checks inside this transaction so any rejection uses the same complete
 # owned/dependent/root recovery below, while the install lock is still held.
 Assert-SEGameClosed;Assert-SELockOwner $game $activeLockToken
 $installedPlugins=Join-Path $game 'BepInEx/plugins'
 $postPluginPaths=@(Get-ChildItem -LiteralPath $installedPlugins -Recurse -File -Filter '*.dll' | Where-Object {
  $parts=$_.FullName.Substring($installedPlugins.TrimEnd('\').Length+1).Split([char]'\')
  $parts[0] -ine '000shcdese' -and -not($parts -ccontains 'ARM64')
 } | ForEach-Object {$_.FullName})
 if(-not $postPluginPaths.Count){throw 'Installed postcheck cohort is empty.'}
 [Array]::Sort($postPluginPaths,[StringComparer]::OrdinalIgnoreCase)
 $postExpected=[Collections.Generic.Dictionary[string,string]]::new([StringComparer]::OrdinalIgnoreCase)
 foreach($path in $postPluginPaths){$postExpected.Add([IO.Path]::GetFullPath($path),(SEHash $path))}
 $installedAbiReport=$output+'.installed-abi.json'
 if(Test-Path -LiteralPath $installedAbiReport){throw 'Use a fresh installed ABI report path.'}
 [IO.Directory]::CreateDirectory((Split-Path $installedAbiReport)) | Out-Null
 $postAbiArgs=@((Join-Path $PSScriptRoot '../abi/AbiCheck/bin/Release/net9.0/AbiCheck.dll'),'--game',$game,'--native','--quiet','--json',$installedAbiReport)
 foreach($path in $postPluginPaths){$postAbiArgs+=@('--plugin',$path)}
 $postAbiOutput=@(& dotnet @postAbiArgs 2>&1);$postAbiExit=$LASTEXITCODE
 $postAbiOutput | ForEach-Object {Write-Host $_}
 if($postAbiExit -ne 0 -or -not(Test-Path -LiteralPath $installedAbiReport -PathType Leaf)){throw 'Installed native ABI postcheck failed or produced no report.'}
 $postAbi=Get-Content -LiteralPath $installedAbiReport -Raw | ConvertFrom-Json
 $postAbiText=$postAbiOutput -join "`n"
 $postSeen=[Collections.Generic.HashSet[string]]::new([StringComparer]::OrdinalIgnoreCase)
 $postManagedCount=0;$postNativeSiteCount=0L
 foreach($row in @($postAbi.Plugins)){
  $relative=[string]$row.Path
  if(-not $relative){throw 'Installed ABI report has no target path.'}
  $actualPath=[IO.Path]::GetFullPath((Join-Path $game $relative))
  if(-not $postExpected.ContainsKey($actualPath) -or -not $postSeen.Add($actualPath) -or
     $row.Sha256 -ine $postExpected[$actualPath] -or (SEHash $actualPath) -cne $postExpected[$actualPath]){throw 'Installed ABI report target/hash set differs.'}
  if($row.Status -notin @('OK','OK-WITH-WARNINGS','SKIPPED-NATIVE')){throw 'Installed ABI report contains a failed target.'}
  if($row.Status -cne 'SKIPPED-NATIVE'){$postManagedCount++}
  $postNativeSiteCount+=[long]$row.NativeSites
 }
 if($postSeen.Count -ne $postExpected.Count -or $postAbi.Summary.Targets -ne $postManagedCount){throw 'Installed ABI report cohort/summary differs.'}
 if($postAbi.NativeSha256 -notmatch '^[0-9a-fA-F]{64}$' -or -not $postAbi.NativeDll -or
    $postAbi.NativeSha256 -ine (SEHash (Join-Path $game $postAbi.NativeDll))){throw 'Installed native ABI report image differs.'}
 $postNativeMarker='(?m)^Native: '+$postAbi.SeHookPatterns+' SE byte patterns, '+$postAbi.SeHookMatches+' located in CrusaderDE\.dll \('+[regex]::Escape($postAbi.NativeSha256.Substring(0,12))+'\); '+$postNativeSiteCount+' plugin native sites checked\.\s*$'
 if($postAbi.SeVersion -cne ($ExpectedVersion+'.0') -or $postAbi.SeSha256 -ine (SEHash (Join-Path $game 'BepInEx/plugins/000shcdese/SHCDESE.dll')) -or
    $postAbi.Summary.Targets -le 0 -or $postAbi.Summary.Broken -ne 0 -or $postAbi.Summary.Errors -ne 0 -or
    @($postAbi.Plugins).Count -ne $postPluginPaths.Count -or
    $postAbi.SeHookPatterns -le 0 -or $postAbi.SeHookMatches -ne $postAbi.SeHookPatterns -or
    $postAbiText -match 'NATIVE CHECK SKIPPED' -or
    $postAbiText -notmatch $postNativeMarker -or
    $postAbiText -notmatch ('(?m)^PASS: '+$postAbi.Summary.Targets+' assemblies link against SE '+[regex]::Escape($postAbi.SeVersion)+';')){
  throw 'Installed native ABI postcheck lacks complete positive coverage.'
 }
 $sdkRequired=Test-Path -LiteralPath (Join-Path $installedPlugins 'ByzantineSdk/ByzantineSdk.dll') -PathType Leaf
 $sdkPassed=$false
 if($sdkRequired){
  Assert-SEGameClosed;Assert-SELockOwner $game $activeLockToken
  $sdkOutput=@(& dotnet (Join-Path $PSScriptRoot '../abi/AbiTests/bin/Release/net9.0/AbiTests.dll') sdk-contracts --se-dir (Join-Path $game 'BepInEx/plugins/000shcdese') --game $game 2>&1);$sdkExit=$LASTEXITCODE
  $sdkOutput | ForEach-Object {Write-Host $_}
  if($sdkExit -ne 0 -or ($sdkOutput -join "`n") -notmatch '(?m)^ALL [1-9][0-9]* CHECKS PASSED \(sdk-contracts\)\s*$'){throw 'Installed SDK postcheck failed or completion marker is absent.'}
  $sdkPassed=$true
 }else{
  # The candidate gate builds AbiTests only when SDK contracts are needed.
  # Plugin-graph is mandatory even without that SDK; build its committed tool
  # through the same normal command instead of borrowing an ambient binary.
  $graphBuildOutput=@(& dotnet build (Join-Path $PSScriptRoot '../abi/AbiTests/AbiTests.csproj') -c Release -nologo -v q 2>&1);$graphBuildExit=$LASTEXITCODE
  $graphBuildOutput | ForEach-Object {Write-Host $_}
  if($graphBuildExit -ne 0){throw 'Installed plugin graph tool build failed.'}
 }
 Assert-SEGameClosed;Assert-SELockOwner $game $activeLockToken
 $graphOutput=@(& dotnet (Join-Path $PSScriptRoot '../abi/AbiTests/bin/Release/net9.0/AbiTests.dll') plugin-graph --game $game 2>&1);$graphExit=$LASTEXITCODE
 $graphOutput | ForEach-Object {Write-Host $_}
 if($graphExit -ne 0 -or ($graphOutput -join "`n") -notmatch '(?m)^ALL [1-9][0-9]* CHECKS PASSED \(plugin-graph\)\s*$'){throw 'Installed plugin graph postcheck failed or completion marker is absent.'}
 Assert-SEGameClosed;Assert-SELockOwner $game $activeLockToken
 if((Protected-SEFingerprint $dependentTargets) -cne $protectedAfterDependent){throw 'Protected cohort changed during installed postchecks.'}
 Assert-SEDependentState $dependentSnapshot 'after'
 foreach($cfg in $configs){if((SEHash (Join-Path $game ('BepInEx/config/'+$cfg.path))) -cne $cfg.sha256){throw 'User config changed during installed postchecks.'}}
 $postInstallChecks=[ordered]@{nativeAbi=[ordered]@{passed=$true;report=$installedAbiReport};sdkContracts=[ordered]@{required=[bool]$sdkRequired;passed=$sdkPassed};pluginGraph=[ordered]@{passed=$true}}
 $result=[ordered]@{schema='official_se_dependency_update/1';transactionId=$transactionState.id;installedAtUtc=[DateTimeOffset]::UtcNow.ToString('o');version=$ExpectedVersion;
  releaseUrl=$prior.officialReleaseUrl;officialCommit=$prior.officialCommit;packageSha256=$ExpectedPackageSha256.ToUpperInvariant();officialPackageId=$officialPackage[0].id;officialPackageFileId=$officialArchive[0].id;
  oldVersion=$prior.installedVersion;oldSha256=$prior.installedSha256;installedSha256=SEHash (Join-Path $game 'BepInEx/plugins/000shcdese/SHCDESE.dll');
  completeBundle=$true;bundleFiles=$entries.ToArray();existingConfigPreserved=$true;otherPluginsPreserved=$true;byzantineUnitsSha256=SEHash $troopDll;
  rollback=([IO.Path]::GetRelativePath((Get-Location).Path,$backup));gameStarted=$false;runtimeActivation='pending agent-verified silent graphics/batch launch, then author visual/feel review';fireSiphonerCorrection='not included';
  compatibilityGate=[ordered]@{passed=$true;report=$gateReport};dependentBundleReceipt=$dependentReceipt;postInstallChecks=$postInstallChecks}
 [IO.Directory]::CreateDirectory((Split-Path $output)) | Out-Null
 $pendingReceipt=Join-Path $backup 'proposed-receipt.json'
 Write-SERecoveryJSON $pendingReceipt $result
 Add-SERecoveryIntent $backup 'publish-receipts'
 Write-SERecoveryJSON $output $result -CreateOnly
 Copy-SEAtomicFile $pendingReceipt (Join-Path $backup 'receipt.json') (SEHash $pendingReceipt) $null $backup
 $gateLine=@($gateOutput | Where-Object {"$_" -like 'GATE *'} | Select-Object -Last 1)
 & py -3 $lockScript record --game $game --session ('update_script_extender '+$ExpectedVersion) --summary ('Script Extender '+$prior.installedVersion+' -> '+$ExpectedVersion+' installed'+$(if($dependentReceipt){' with dependent bundle '+$dependentReceipt}else{''})) --receipt $output --abicheck ("$gateLine") | Out-Null
 if($LASTEXITCODE -ne 0){throw 'Install journal failed.'}
 Add-SERecoveryIntent $backup 'committed'
 Write-Host "INSTALLED official SE $ExpectedVersion bundle; configs/other plugins preserved; no game launch."
}catch{
 $reason=$_;$transactionFailure=$reason
 $recoveryErrors=New-Object 'System.Collections.Generic.List[string]'
 try{
  if($transactionState){Restore-SEUpdatePrestate $transactionState $game $backup $activeLockToken}
  Assert-SEGameClosed;Assert-SELockOwner $game $activeLockToken
  if((Protected-SEFingerprint) -cne $protected){throw 'Unrelated plugins/config differ; foreign changes were not overwritten.'}
  if($replacementStarted){
   $restoredABI=& dotnet (Join-Path $PSScriptRoot '../abi/AbiCheck/bin/Release/net9.0/AbiCheck.dll') --game $game --native --quiet 2>&1
   $restoredABIExit=$LASTEXITCODE;$restoredABI | ForEach-Object {Write-Host $_}
   if($restoredABIExit -ne 0){throw 'Restored cohort native ABI check failed.'}
  }
 }catch{$keepLock=$true;$recoveryErrors.Add($_.Exception.Message)}
 if($recoveryErrors.Count){throw ('Dependency update failed: '+$reason.Exception.Message+'; RECOVERY INCOMPLETE: '+($recoveryErrors -join '; ')+'. Preserve backup '+$backup)}
 throw ('Dependency update stopped/complete old cohort restored: '+$reason.Exception.Message)
}
}catch{
 if(-not $transactionFailure){$transactionFailure=$_}
 throw
}finally{
 if($callerTokenExists){$env:BYZANTINE_INSTALL_LOCK_TOKEN=$callerToken}else{Remove-Item Env:BYZANTINE_INSTALL_LOCK_TOKEN -ErrorAction SilentlyContinue}
 if($keepLock){Write-Warning -WarningAction Continue 'Recovery incomplete; install lock intentionally retained. No launch until exact recovery.'}
 else{& py -3 $lockScript release --game $game --token $lockToken | Out-Null}
 if(-not $keepLock -and $LASTEXITCODE -ne 0){
  if($transactionFailure){Write-Warning -WarningAction Continue 'Install-lock release also failed; preserve the primary failure and inspect lock ownership.'}
  else{throw 'Update committed, but install-lock release failed; inspect lock ownership before any further writes.'}
 }
}
