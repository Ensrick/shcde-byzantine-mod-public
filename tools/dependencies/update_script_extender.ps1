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
 [string]$DependentBundle
)
# Official complete bundle only. No launches, process input or recursive deletes.
$ErrorActionPreference='Stop'
. (Join-Path $PSScriptRoot 'check_script_extender.ps1')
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
Assert-SEGameClosed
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
function Protected-SEFingerprint {
 $lines=@(Get-ChildItem -LiteralPath (Join-Path $game 'BepInEx/plugins'),(Join-Path $game 'BepInEx/config'),(Join-Path $game 'BepInEx/patchers') -Recurse -File | Where-Object {
  $full=$_.FullName; -not(@($owned | Where-Object {$full.StartsWith((Join-Path $game $_)+'\',[StringComparison]::OrdinalIgnoreCase)}).Count)
 } | ForEach-Object {$_.FullName.Substring($game.Length+1)+'|'+(SEHash $_.FullName)} | Sort-Object)
 return $lines -join "`n"
}
$protected=Protected-SEFingerprint
$configs=@(Get-ChildItem -LiteralPath (Join-Path $game 'BepInEx/config') -File | ForEach-Object {[pscustomobject]@{path=$_.Name;sha256=SEHash $_.FullName}})
$troopDll=Join-Path $game 'BepInEx/plugins/ByzantineUnits/ByzantineUnits.dll'
$troopHash=SEHash $troopDll
# One writer at a time for the shared game, and a journal entry for every change (incident 2026-10-08).
$lockScript=Join-Path $PSScriptRoot '..\game_install\install_lock.py'
$lockToken=& py -3 $lockScript acquire --game $game --session ('update_script_extender '+$ExpectedVersion) --purpose ('Script Extender '+$prior.installedVersion+' -> '+$ExpectedVersion)
if($LASTEXITCODE -ne 0){throw 'Another session holds the game install lock; no game files changed.'}
$env:BYZANTINE_INSTALL_LOCK_TOKEN=$lockToken
try{
New-Item -ItemType Directory -Path $backup | Out-Null
$moved=New-Object System.Collections.Generic.List[string]
$copied=New-Object System.Collections.Generic.List[string]
try{
 Assert-SEGameClosed
 if((SEHash (Join-Path $game 'BepInEx/plugins/000shcdese/SHCDESE.dll')) -ine $ExpectedBaselineSha256 -or (Protected-SEFingerprint) -cne $protected){throw 'Baseline changed during preparation; no bundle replacement.'}
 foreach($relative in $owned){
  Assert-SEGameClosed
  $target=Join-Path $game $relative; Assert-SEChild $target $game
  $saved=Join-Path $backup $relative; Assert-SEChild $saved $backup
  New-Item -ItemType Directory -Force -Path (Split-Path $saved) | Out-Null
  if(Test-Path -LiteralPath $target){Move-Item -LiteralPath $target -Destination $saved}
  $moved.Add($relative)
  Move-Item -LiteralPath (Join-Path $stage $relative) -Destination $target
 }
 foreach($entry in $entries){
  $relative=$entry.path
  if($relative.StartsWith('BepInEx/plugins/') -or $relative.StartsWith('BepInEx/patchers/')){continue}
  # Existing user config remains byte-identical; BepInEx adds new defaults on load.
  if($relative.StartsWith('BepInEx/config/') -and (Test-Path -LiteralPath (Join-Path $game $relative))){continue}
  Assert-SEGameClosed
  $target=Join-Path $game $relative; Assert-SEChild $target $game
  $saved=Join-Path $backup $relative; Assert-SEChild $saved $backup
  if(Test-Path -LiteralPath $target){New-Item -ItemType Directory -Force -Path (Split-Path $saved) | Out-Null;Copy-Item -LiteralPath $target -Destination $saved}
  $copied.Add($relative); Copy-Item -LiteralPath (Join-Path $stage $relative) -Destination $target -Force
 }
 foreach($entry in $entries){
  if($entry.path.StartsWith('BepInEx/config/')){continue}
  if((SEHash (Join-Path $game $entry.path)) -cne $entry.sha256){throw 'Installed official bundle member checksum mismatch.'}
 }
 if((Protected-SEFingerprint) -cne $protected -or (SEHash $troopDll) -cne $troopHash){throw 'Protected plugins/config changed during update.'}
 foreach($cfg in $configs){if((SEHash (Join-Path $game ('BepInEx/config/'+$cfg.path))) -cne $cfg.sha256){throw 'User config changed.'}}
 $dependentReceipt=$null
 if($DependentBundle){
  Assert-SEGameClosed
  $dep=& py -3 (Join-Path $PSScriptRoot '..\abi\install_abi_migration.py') --game $game --bundle ([IO.Path]::GetFullPath($DependentBundle)) 2>&1
  $dep | ForEach-Object {Write-Host $_}
  if($LASTEXITCODE -ne 0){throw 'Dependent plugin bundle failed to install; restoring the previous SE.'}
  $dependentReceipt=(@($dep | Where-Object {"$_" -like 'Receipt: *'})[0] -replace '^Receipt: ','')
 }
 Assert-SEGameClosed
 $result=[ordered]@{schema='official_se_dependency_update/1';installedAtUtc=[DateTimeOffset]::UtcNow.ToString('o');version=$ExpectedVersion;
  releaseUrl=$prior.officialReleaseUrl;officialCommit=$prior.officialCommit;packageSha256=$ExpectedPackageSha256.ToUpperInvariant();officialPackageId=$officialPackage[0].id;officialPackageFileId=$officialArchive[0].id;
  oldVersion=$prior.installedVersion;oldSha256=$prior.installedSha256;installedSha256=SEHash (Join-Path $game 'BepInEx/plugins/000shcdese/SHCDESE.dll');
  completeBundle=$true;bundleFiles=$entries.ToArray();existingConfigPreserved=$true;otherPluginsPreserved=$true;byzantineUnitsSha256=$troopHash;
  rollback=([IO.Path]::GetRelativePath((Get-Location).Path,$backup));gameStarted=$false;runtimeActivation='pending author launch';fireSiphonerCorrection='not included';
  compatibilityGate=[ordered]@{passed=$true;report=$gateReport};dependentBundleReceipt=$dependentReceipt}
 [IO.Directory]::CreateDirectory((Split-Path $output)) | Out-Null
 [IO.File]::WriteAllText($output,($result | ConvertTo-Json -Depth 6)+"`n",[Text.UTF8Encoding]::new($false))
 Copy-Item -LiteralPath $output -Destination (Join-Path $backup 'receipt.json')
 $gateLine=@($gateOutput | Where-Object {"$_" -like 'GATE *'} | Select-Object -Last 1)
 & py -3 $lockScript record --game $game --session ('update_script_extender '+$ExpectedVersion) --summary ('Script Extender '+$prior.installedVersion+' -> '+$ExpectedVersion+' installed'+$(if($dependentReceipt){' with dependent bundle '+$dependentReceipt}else{''})) --receipt $output --abicheck ("$gateLine") | Out-Null
 Write-Host "INSTALLED official SE $ExpectedVersion bundle; configs/other plugins preserved; no game launch."
}catch{
 $reason=$_
 if(Get-Process -Name 'Stronghold Crusader Definitive Edition' -ErrorAction SilentlyContinue){
  throw "Game started during dependency update; stopped further writes. Preserve backup $backup for closed-game recovery. Cause: $reason"
 }
 foreach($relative in $copied){
  $target=Join-Path $game $relative; $saved=Join-Path $backup $relative
  Assert-SEChild $target $game; Assert-SEChild $saved $backup
  if(Test-Path -LiteralPath $saved){Copy-Item -LiteralPath $saved -Destination $target -Force}
  elseif(Test-Path -LiteralPath $target){$failed=Join-Path $backup ('failed-new/'+$relative);Assert-SEChild $failed $backup;New-Item -ItemType Directory -Force -Path (Split-Path $failed) | Out-Null;Move-Item -LiteralPath $target -Destination $failed}
 }
 foreach($relative in $moved){
  $target=Join-Path $game $relative; $saved=Join-Path $backup $relative
  Assert-SEChild $target $game; Assert-SEChild $saved $backup
  if(Test-Path -LiteralPath $target){$failed=Join-Path $backup ('failed-new/'+$relative);Assert-SEChild $failed $backup;New-Item -ItemType Directory -Force -Path (Split-Path $failed) | Out-Null;Move-Item -LiteralPath $target -Destination $failed}
  if(Test-Path -LiteralPath $saved){Move-Item -LiteralPath $saved -Destination $target}
 }
 throw "Dependency update stopped/owned files restored: $reason"
}
}finally{
 Remove-Item Env:BYZANTINE_INSTALL_LOCK_TOKEN -ErrorAction SilentlyContinue
 & py -3 $lockScript release --game $game --token $lockToken | Out-Null
}
