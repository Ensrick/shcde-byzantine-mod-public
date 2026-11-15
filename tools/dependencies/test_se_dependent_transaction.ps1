[CmdletBinding()]
param(
 [Parameter(Mandatory=$true)][string]$BaselineUpdater,
 [Parameter(Mandatory=$true)][string]$CandidateUpdater,
 [Parameter(Mandatory=$true)][string]$FailedTransactionHelper,
 [Parameter(Mandatory=$true)][string]$BaselineDll,
 [Parameter(Mandatory=$true)][string]$CandidateDll,
 [Parameter(Mandatory=$true)][string]$FixtureRoot,
 [string]$PostGateBaselineUpdater
)
# Actual old/new updater entry points and real isolated filesystem/ZIP/PE reads.
# API, process, Python gate/child/lock, and dotnet ABI are explicit external stubs.
# No compiler, API request, native hook, real lock or game is exercised here.
$ErrorActionPreference='Stop'
$fixture=[IO.Path]::GetFullPath($FixtureRoot)
if(Test-Path -LiteralPath $fixture){throw 'Use a fresh fixture root.'}
if($fixture -match '(?i)steamapps[\\/]common|[\\/]BepInEx([\\/]|$)'){throw 'Never use a game/scanning root.'}
$baseline=[IO.Path]::GetFullPath($BaselineDll);$candidate=[IO.Path]::GetFullPath($CandidateDll)
$baselineHash=(Get-FileHash -LiteralPath $baseline -Algorithm SHA256).Hash
$candidateHash=(Get-FileHash -LiteralPath $candidate -Algorithm SHA256).Hash
$baselineVersion=[Reflection.AssemblyName]::GetAssemblyName($baseline).Version.ToString(3)
$candidateVersion=[Reflection.AssemblyName]::GetAssemblyName($candidate).Version.ToString(3)
New-Item -ItemType Directory -Path $fixture | Out-Null
function Assert-Fixture([bool]$Pass,[string]$Message){if(-not $Pass){throw $Message}}
function Fixture-Hash([string]$Path){(Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash}
function Fixture-Write([string]$Path,[string]$Text){New-Item -ItemType Directory -Force -Path (Split-Path $Path) | Out-Null;[IO.File]::WriteAllText($Path,$Text,[Text.UTF8Encoding]::new($false))}
function Test-FixtureAtomicHelper([string]$Helper,[string]$Name,[bool]$ExpectFailure){
 # Execute the frozen failed production helper, then the candidate; do not rewrite
 # the File.Replace call in the fixture. Ordinary $null binds as an empty string.
 . $Helper
 function SEHash([string]$Path){Fixture-Hash $Path}
 $case=Join-Path $fixture $Name;$source=Join-Path $case 'source';$target=Join-Path $case 'shcde-vanilla.bat';$backup=Join-Path $case 'backup'
 Fixture-Write $source 'ATOMIC-CANDIDATE';Fixture-Write $target 'ATOMIC-BEFORE'
 $before=Fixture-Hash $target;$candidate=Fixture-Hash $source;$errorText=$null;$errorType=$null;$parameter=$null
 try{Copy-SEAtomicFile $source $target $candidate $before $backup}catch{
  $errorText=$_.Exception.Message;$cause=$_.Exception.GetBaseException();$errorType=$cause.GetType().FullName
  if($cause -is [ArgumentException]){$parameter=$cause.ParamName}
 }
 $archived=@(Get-ChildItem -LiteralPath (Join-Path $backup 'failed-transfers') -File -ErrorAction SilentlyContinue)
 if($ExpectFailure){
  Assert-Fixture ($errorType -ceq 'System.ArgumentException' -and $parameter -ceq 'path') ('Expected actual plain-null File.Replace RED: '+$errorText)
  Assert-Fixture ((Fixture-Hash $target) -ceq $before) 'Failed File.Replace changed the existing target'
  Assert-Fixture ($archived.Count -eq 1 -and (Fixture-Hash $archived[0].FullName) -ceq $candidate) 'Failed helper did not preserve the candidate temporary copy'
 }else{
  Assert-Fixture (-not $errorText -and (Fixture-Hash $target) -ceq $candidate) ('Existing-target atomic replacement failed: '+$errorText)
  Assert-Fixture ($archived.Count -eq 0) 'Successful replacement left a failed transfer'
 }
 Assert-Fixture ((Fixture-Hash $source) -ceq $candidate) 'Atomic replacement changed its source'
 Assert-Fixture (@(Get-ChildItem -LiteralPath $case -Filter '*.se-update-*' -File).Count -eq 0) 'Atomic replacement left a sibling temporary file'
 return [pscustomobject]@{helper=[IO.Path]::GetFullPath($Helper);helperSha256=(Fixture-Hash $Helper);expectedRED=$ExpectFailure;error=$errorText;errorType=$errorType;parameter=$parameter;passed=$true}
}
$atomicCases=@(Test-FixtureAtomicHelper $FailedTransactionHelper 'failed-existing-root-atomic' $true
 Test-FixtureAtomicHelper (Join-Path (Split-Path $CandidateUpdater) 'se_update_transaction.ps1') 'candidate-existing-root-atomic' $false)
function global:Move-Item {
 [CmdletBinding()]param([string]$LiteralPath,[string]$Destination,[switch]$Force)
 Microsoft.PowerShell.Management\Move-Item -LiteralPath $LiteralPath -Destination $Destination -Force:$Force
 if($global:TxnFixture -and $global:TxnFixture.Mode -eq 'rename-then-throw' -and -not $global:TxnFixture.Injected -and $LiteralPath -eq (Join-Path $global:TxnFixture.Game 'BepInEx/plugins/000shcdese')){
  $global:TxnFixture.Injected=$true;throw 'fixture: old SE move completed then threw'
 }
}
function global:Get-Process {param([string]$Name) if($global:TxnFixture.Running){[pscustomobject]@{Id=-1;ProcessName=$Name}}}
function global:Invoke-WebRequest {
 param($Uri,$Method,[switch]$UseBasicParsing,$TimeoutSec,$Headers)
 $release=@{tag_name=('v'+$candidateVersion);released_at=[DateTimeOffset]::UtcNow.AddHours(-1).ToString('o');upcoming_release=$false;commit=@{id=('f'*40)}}
 return [pscustomobject]@{StatusCode=200;Content=('[{0}]' -f ($release | ConvertTo-Json -Compress -Depth 4));Headers=@{'X-Next-Page'=''}}
}
function global:Invoke-RestMethod {
 param($Uri,$TimeoutSec,$Headers)
 if($Uri -like '*package_files*'){return [pscustomobject]@{file_name='SHCDESE.zip';file_sha256=$global:TxnFixture.PackageHash;id=2}}
 return [pscustomobject]@{name='shcdese';version=$candidateVersion;id=1}
}
function global:dotnet {
 $global:LASTEXITCODE=0
 $current=Fixture-Hash (Join-Path $global:TxnFixture.Game 'BepInEx/plugins/000shcdese/SHCDESE.dll')
 if($current -cne $baselineHash){
  Assert-Fixture ($current -ceq $candidateHash) 'Postcheck saw neither reviewed SE image'
  $a=@($args);$fault=$global:TxnFixture.PostFault
  if($a -contains 'build'){
   Assert-Fixture (($a -join ' ') -like '*AbiTests.csproj*') 'Unexpected postcheck tool build'
   $global:TxnFixture.PostToolBuild++
   if($fault -eq 'post-graph-build-nonzero'){$global:LASTEXITCODE=7}
   'fixture normal AbiTests build boundary';return
  }
  if($a -contains '--json'){
   $global:TxnFixture.PostABI++
   $paths=@();for($i=0;$i -lt $a.Count;$i++){if($a[$i] -ceq '--plugin'){$paths+=([string]$a[$i+1])}}
   Assert-Fixture ($paths.Count -gt 0) 'Installed ABI postcheck did not select its actual cohort'
   Assert-Fixture (-not(@($paths|Where-Object {$_ -like '*000shcdese*' -or $_ -like '*ARM64*'}).Count)) 'Excluded postcheck provider entered the target cohort'
   $nativeRelative='Stronghold Crusader Definitive Edition_Data/Plugins/x86_64/CrusaderDE.dll'
   $nativeHash=Fixture-Hash (Join-Path $global:TxnFixture.Game $nativeRelative)
   $report=@{SeVersion=($candidateVersion+'.0');SeSha256=$candidateHash;SeHookPatterns=2;SeHookMatches=2;NativeDll=$nativeRelative;NativeSha256=$nativeHash;
    Summary=@{Targets=$paths.Count;Broken=0;Errors=0};Plugins=@($paths|ForEach-Object {@{Path=$_.Substring($global:TxnFixture.Game.Length+1).Replace('\','/');Sha256=(Fixture-Hash $_);Status='OK';NativeSites=0}})}
   if($fault -eq 'post-abi-wrong-path'){$report.Plugins[0].Path='BepInEx/plugins/not-selected.dll'}
   if($fault -eq 'post-abi-duplicate-path'){$report.Plugins[1].Path=$report.Plugins[0].Path}
   if($fault -eq 'post-abi-bad-hash'){$report.Plugins[0].Sha256='0'*64}
   if($fault -eq 'post-abi-bad-summary'){$report.Summary.Targets++}
   Fixture-Write ([string]$a[[Array]::IndexOf($a,'--json')+1]) ($report|ConvertTo-Json -Depth 6)
   if($fault -eq 'post-abi-nonzero'){$global:LASTEXITCODE=7}
   if($fault -ne 'post-abi-missing-marker'){'Native: 2 SE byte patterns, 2 located in CrusaderDE.dll ('+$nativeHash.Substring(0,12)+'); 0 plugin native sites checked.'}
   'PASS: '+$paths.Count+' assemblies link against SE '+$candidateVersion+'.0; 0 warnings.'
   return
  }
  if($a -contains 'sdk-contracts'){
   $global:TxnFixture.PostSDK++
   if($fault -eq 'post-sdk-nonzero'){$global:LASTEXITCODE=7}
   if($fault -ne 'post-sdk-missing-marker'){'ALL 11 CHECKS PASSED (sdk-contracts)'}
   return
  }
  if($a -contains 'plugin-graph'){
   $global:TxnFixture.PostGraph++
   if($fault -eq 'post-graph-nonzero'){$global:LASTEXITCODE=7}
   if($fault -ne 'post-graph-missing-marker'){'ALL 2 CHECKS PASSED (plugin-graph)'}
   return
  }
  throw 'Unexpected candidate dotnet boundary'
 }
 $global:TxnFixture.ABI++
 # Restoration must finish BOTH sides before the existing ABI boundary is called.
 Assert-Fixture ((Fixture-Hash (Join-Path $global:TxnFixture.Game 'BepInEx/plugins/000shcdese/SHCDESE.dll')) -ceq $baselineHash) 'ABI ran before old SE restoration'
 foreach($row in $global:TxnFixture.Before.GetEnumerator()){
  if($null -eq $row.Value){Assert-Fixture (-not(Test-Path -LiteralPath (Join-Path $global:TxnFixture.Game $row.Key))) 'ABI ran before absent-target restoration'}
  else{Assert-Fixture ((Fixture-Hash (Join-Path $global:TxnFixture.Game $row.Key)) -ceq $row.Value) 'ABI ran before old dependent restoration'}
 }
 Assert-Fixture ((Fixture-Hash (Join-Path $global:TxnFixture.Game 'shcde-vanilla.bat')) -ceq $global:TxnFixture.RootBefore) 'ABI ran before existing root restoration'
 Assert-Fixture (-not(Test-Path -LiteralPath (Join-Path $global:TxnFixture.Game 'msvcp140.dll'))) 'ABI ran before absent root restoration'
 'PASS fixture ABI boundary'
}
function global:py {
 $a=@($args);$script=[string]$a[1];$global:LASTEXITCODE=0
 if($script -like '*install_lock.py'){
  switch([string]$a[2]){
   'acquire' {$raw=if($env:BYZANTINE_INSTALL_LOCK_TOKEN){$env:BYZANTINE_INSTALL_LOCK_TOKEN}else{'0011223344556677'};Fixture-Write (Join-Path $global:TxnFixture.Game 'BepInEx/byzantine-install.lock') (@{token=$raw} | ConvertTo-Json);if($env:BYZANTINE_INSTALL_LOCK_TOKEN){'nested:'+$raw}else{$raw}}
   'release' {if($global:TxnFixture.Mode -eq 'release-failure'){$global:LASTEXITCODE=4}}
    'record' {$global:TxnFixture.JournalRecords++;if($global:TxnFixture.Mode -eq 'journal-failure'){$global:LASTEXITCODE=1}}
  };return
 }
 if($script -like '*check_candidate_se.py'){'GATE PASS fixture external candidate gate';return}
 if($script -notlike '*install_abi_migration.py'){throw ('Unexpected external Python boundary: '+$script)}
 $global:TxnFixture.Child++
 $global:TxnFixture.ChildToken=$env:BYZANTINE_INSTALL_LOCK_TOKEN
 $bundle=[string]$a[[Array]::IndexOf($a,'--bundle')+1]
 $rows=New-Object 'System.Collections.Generic.List[object]'
 foreach($row in @(Get-Content -LiteralPath (Join-Path $bundle 'new-files.json') -Raw | ConvertFrom-Json | ForEach-Object {$_})){
  $rows.Add([pscustomobject]@{Source=(Join-Path $bundle $row.source);Target=(Join-Path $global:TxnFixture.Game $row.target)})
 }
 foreach($p in @(Get-ChildItem -LiteralPath $bundle -Filter '*.receipt.json')){
  $r=Get-Content -LiteralPath $p.FullName -Raw | ConvertFrom-Json
  $rows.Add([pscustomobject]@{Source=(Join-Path $bundle ($p.Name -replace '\.receipt\.json$','.dll'));Target=$r.input.path})
 }
 foreach($r in $rows){New-Item -ItemType Directory -Force -Path (Split-Path $r.Target) | Out-Null;Copy-Item -LiteralPath $r.Source -Destination $r.Target -Force}
 if($global:TxnFixture.Mode -eq 'foreign-lock'){Fixture-Write (Join-Path $global:TxnFixture.Game 'BepInEx/byzantine-install.lock') (@{token='foreign'} | ConvertTo-Json);$global:LASTEXITCODE=7;return}
 if($global:TxnFixture.Mode -eq 'child-nonzero'){$global:LASTEXITCODE=7;return}
 if($global:TxnFixture.Mode -eq 'foreign-dependent'){Fixture-Write (Join-Path $global:TxnFixture.Game 'BepInEx/plugins/ByzantineUnits/ByzantineUnits.dll') 'FOREIGN';$global:LASTEXITCODE=7;return}
 if($global:TxnFixture.Mode -eq 'game-started'){$global:TxnFixture.Running=$true;$global:LASTEXITCODE=7;return}
 if($global:TxnFixture.Mode -eq 'child-no-receipt'){return}
 $snapshotArg=[Array]::IndexOf($a,'--expected-targets')
 if($snapshotArg -ge 0){$snap=Get-Content -LiteralPath ([string]$a[$snapshotArg+1]) -Raw | ConvertFrom-Json;$receiptDir=[string]$a[[Array]::IndexOf($a,'--receipt-dir')+1]}else{
  $snap=[pscustomobject]@{Rows=@()};$receiptDir=Join-Path (Split-Path $global:TxnFixture.Game) 'baseline-child-receipts'
 }
 $receiptPath=Join-Path $receiptDir 'fixture.json'
 if($global:TxnFixture.Mode -ne 'child-missing-receipt'){
  $newFiles=@($snap.Rows | ForEach-Object {[pscustomobject]@{target=$_.Target.Substring($global:TxnFixture.Game.Length+1);sha256=$_.Candidate;inputSha256=$_.Before}})
  $receipt=@{schema='byzantine_abi_migration_install/1';game=$global:TxnFixture.Game;seSha256=(Fixture-Hash (Join-Path $global:TxnFixture.Game 'BepInEx/plugins/000shcdese/SHCDESE.dll'));abicheckAfterExit=0;items=@();newFiles=$newFiles}
  Fixture-Write $receiptPath ($receipt | ConvertTo-Json -Depth 8)
 }
 'Receipt: '+$receiptPath
}
$results=New-Object 'System.Collections.Generic.List[object]'
$postFailures=@('post-abi-nonzero','post-abi-missing-marker','post-abi-wrong-path','post-abi-duplicate-path','post-abi-bad-hash','post-abi-bad-summary','post-sdk-nonzero','post-sdk-missing-marker','post-graph-build-nonzero','post-graph-nonzero','post-graph-missing-marker','post-abi-nonzero-no-dependent','post-graph-missing-marker-no-dependent')
$modes=@('receipt-failure','child-nonzero','child-no-receipt','child-missing-receipt','journal-failure','rename-then-throw','success','nested-success','foreign-dependent','foreign-lock','game-started','release-failure','duplicate-target','traversal-target','se-overlap')
$modes+=@('success-sdk','success-no-dependent')+$postFailures
$variants=@('baseline','candidate');if($PostGateBaselineUpdater){$variants+='postgate-baseline'}
foreach($variant in $variants){
 foreach($mode in $modes){
  if($variant -eq 'baseline' -and $mode -ne 'receipt-failure'){continue}
  if($variant -eq 'postgate-baseline' -and $mode -notin $postFailures){continue}
  $noDependent=$mode.EndsWith('-no-dependent')
  $case=Join-Path $fixture ($variant+'-'+$mode);$game=Join-Path $case 'game';$bundle=Join-Path $case 'bundle';$backup=Join-Path $case 'backup';$output=Join-Path $case 'result.json'
  New-Item -ItemType Directory -Force -Path (Join-Path $game 'BepInEx/plugins/000shcdese'),(Join-Path $game 'BepInEx/patchers/SHCDESE.KillSwitch'),(Join-Path $game 'BepInEx/config'),$bundle | Out-Null
  Copy-Item -LiteralPath $baseline -Destination (Join-Path $game 'BepInEx/plugins/000shcdese/SHCDESE.dll')
  Fixture-Write (Join-Path $game 'BepInEx/plugins/000shcdese/info.json') (@{Version=$baselineVersion;SupportedGameVersions=@('fixture')} | ConvertTo-Json)
  Fixture-Write (Join-Path $game 'BepInEx/patchers/SHCDESE.KillSwitch/old.txt') 'OLD-PRELOADER'
  Fixture-Write (Join-Path $game 'BepInEx/config/000shcdese.cfg') 'KEEP-CONFIG'
  Fixture-Write (Join-Path $game 'Stronghold Crusader Definitive Edition_Data/Plugins/x86_64/CrusaderDE.dll') 'CONTROLLED-NATIVE-FILE-HASH-BOUNDARY'
  Fixture-Write (Join-Path $game 'BepInEx/plugins/Architecture/ARM64/ignored.dll') 'CONTROLLED-EXCLUDED-COHORT'
  Fixture-Write (Join-Path $game 'shcde-vanilla.bat') 'OLD-ROOT-MEMBER'
  $sdkPresent=$mode.StartsWith('post-sdk-') -or $mode -eq 'success-sdk'
  if($sdkPresent){Fixture-Write (Join-Path $game 'BepInEx/plugins/ByzantineSdk/ByzantineSdk.dll') 'CONTROLLED-SDK-PRESENCE'}
  $rootBefore=Fixture-Hash (Join-Path $game 'shcde-vanilla.bat')
  $before=@{};$nf=New-Object 'System.Collections.Generic.List[object]'
  foreach($r in @(@('ByzantineUnits/ByzantineUnits.dll','OLD-UNITS','NEW-UNITS'),@('A/info.json','OLD-INFO','NEW-INFO'),@('NewPlugin/new.txt',$null,'NEW-ADDITION'))){
   $target='BepInEx/plugins/'+$r[0];$source=($r[0] -replace '/','_');Fixture-Write (Join-Path $bundle $source) $r[2]
   $row=@{target=$target;source=$source;sha256=(Fixture-Hash (Join-Path $bundle $source));sourceCommit='fixture';version='1'}
   if($null -ne $r[1]){Fixture-Write (Join-Path $game $target) $r[1];$row.replaces=Fixture-Hash (Join-Path $game $target);$before[$target]=$row.replaces}else{$before[$target]=$null}
   $nf.Add($row)
  }
  Fixture-Write (Join-Path $bundle 'new-files.json') (ConvertTo-Json -InputObject @($nf | ForEach-Object {$_}) -Depth 5)
  $migTarget=Join-Path $game 'BepInEx/plugins/M/M.dll';Fixture-Write $migTarget 'OLD-MIGRATION';Fixture-Write (Join-Path $bundle 'M.dll') 'NEW-MIGRATION';$before['BepInEx/plugins/M/M.dll']=Fixture-Hash $migTarget
  Fixture-Write (Join-Path $bundle 'M.receipt.json') (@{input=@{path=$migTarget;sha256=(Fixture-Hash $migTarget)};output=@{sha256=(Fixture-Hash (Join-Path $bundle 'M.dll'))}} | ConvertTo-Json -Depth 4)
  if($mode -in @('duplicate-target','traversal-target','se-overlap')){
   if($mode -eq 'duplicate-target'){$bad='BepInEx/plugins/byzantineunits/BYZANTINEUNITS.dll'}elseif($mode -eq 'traversal-target'){$bad='BepInEx/plugins/A/../escape.txt'}else{$bad='BepInEx/plugins/000shcdese/foreign.txt'}
   $nf.Add(@{target=$bad;source='ByzantineUnits_ByzantineUnits.dll';sha256=(Fixture-Hash (Join-Path $bundle 'ByzantineUnits_ByzantineUnits.dll'));replaces=$before['BepInEx/plugins/ByzantineUnits/ByzantineUnits.dll']})
   Fixture-Write (Join-Path $bundle 'new-files.json') (ConvertTo-Json -InputObject @($nf | ForEach-Object {$_}) -Depth 5)
  }
  $packageTree=Join-Path $case 'package';New-Item -ItemType Directory -Force -Path (Join-Path $packageTree 'BepInEx/plugins/000shcdese') | Out-Null
  Copy-Item -LiteralPath $candidate -Destination (Join-Path $packageTree 'BepInEx/plugins/000shcdese/SHCDESE.dll')
  Fixture-Write (Join-Path $packageTree 'BepInEx/plugins/000shcdese/info.json') (@{Version=$candidateVersion;SupportedGameVersions=@('fixture')} | ConvertTo-Json)
  Fixture-Write (Join-Path $packageTree 'BepInEx/patchers/SHCDESE.KillSwitch/new.txt') 'NEW-PRELOADER'
  Fixture-Write (Join-Path $packageTree 'BepInEx/config/000shcdese.cfg') 'DO-NOT-OVERWRITE'
  Fixture-Write (Join-Path $packageTree 'msvcp140.dll') 'SYNTHETIC-ROOT-MEMBER'
  Fixture-Write (Join-Path $packageTree 'shcde-vanilla.bat') 'NEW-ROOT-MEMBER'
  $rootCandidate=Fixture-Hash (Join-Path $packageTree 'shcde-vanilla.bat')
  Add-Type -AssemblyName System.IO.Compression.FileSystem
  $zip=Join-Path $case 'SHCDESE.zip';[IO.Compression.ZipFile]::CreateFromDirectory($packageTree,$zip)
  if($mode -eq 'receipt-failure'){New-Item -ItemType Directory -Path $output | Out-Null}
  $global:TxnFixture=@{Game=$game;Mode=$mode;PostFault=($mode -replace '-no-dependent$','');Running=$false;PackageHash=(Fixture-Hash $zip);Before=$before;RootBefore=$rootBefore;ABI=0;PostABI=0;PostSDK=0;PostToolBuild=0;PostGraph=0;JournalRecords=0;Child=0;ChildToken=$null;Injected=$false}
  $previousToken=$env:BYZANTINE_INSTALL_LOCK_TOKEN;$hadToken=Test-Path Env:BYZANTINE_INSTALL_LOCK_TOKEN
  if($mode -eq 'nested-success'){$env:BYZANTINE_INSTALL_LOCK_TOKEN='ffeeddccbbaa9988'}else{Remove-Item Env:BYZANTINE_INSTALL_LOCK_TOKEN -ErrorAction SilentlyContinue}
  $expectedToken=$env:BYZANTINE_INSTALL_LOCK_TOKEN;$errorText=$null
  try{
   $updater=if($variant -eq 'baseline'){$BaselineUpdater}elseif($variant -eq 'postgate-baseline'){$PostGateBaselineUpdater}else{$CandidateUpdater}
   $call=@{GamePath=$game;PackagePath=$zip;ExpectedVersion=$candidateVersion;ExpectedPackageSha256=$global:TxnFixture.PackageHash;ExpectedBaselineSha256=$baselineHash;BackupPath=$backup;OutputPath=$output}
   if(-not $noDependent){$call.DependentBundle=$bundle}
   & $updater @call
  }catch{$errorText=$_.Exception.Message}
  $tokenRestored=([string]$env:BYZANTINE_INSTALL_LOCK_TOKEN -ceq [string]$expectedToken)
  if($hadToken){$env:BYZANTINE_INSTALL_LOCK_TOKEN=$previousToken}else{Remove-Item Env:BYZANTINE_INSTALL_LOCK_TOKEN -ErrorAction SilentlyContinue}
  $oldCore=(Fixture-Hash (Join-Path $game 'BepInEx/plugins/000shcdese/SHCDESE.dll')) -ceq $baselineHash
  $oldDeps=$true
  foreach($entry in $before.GetEnumerator()){
   $p=Join-Path $game $entry.Key
   if($null -eq $entry.Value){$oldDeps=$oldDeps -and -not(Test-Path -LiteralPath $p)}else{$oldDeps=$oldDeps -and (Test-Path -LiteralPath $p) -and ((Fixture-Hash $p) -ceq $entry.Value)}
  }
  [IO.File]::WriteAllText((Join-Path $case 'OBSERVATION.json'),(@{variant=$variant;mode=$mode;capturedUpdaterError=$errorText;oldCore=$oldCore;oldDependents=$oldDeps;childCalls=$global:TxnFixture.Child;abiBoundaryCalls=$global:TxnFixture.ABI;callerTokenRestored=$tokenRestored} | ConvertTo-Json -Depth 4)+"`n",[Text.UTF8Encoding]::new($false))
  Assert-Fixture ([IO.File]::ReadAllText((Join-Path $game 'BepInEx/config/000shcdese.cfg')) -ceq 'KEEP-CONFIG') 'Config changed'
  if($variant -eq 'baseline'){
   Assert-Fixture ($errorText -and $oldCore -and -not $oldDeps) 'Expected real old-updater mismatched-cohort RED was not reproduced'
  }elseif($variant -eq 'postgate-baseline'){
   Assert-Fixture (-not $errorText -and -not $oldCore -and ($oldDeps -eq $noDependent) -and $global:TxnFixture.PostABI -eq 0 -and (Test-Path -LiteralPath $output -PathType Leaf)) 'Expected old-source postgate RED was not reproduced'
  }elseif($mode -in $postFailures){
   Assert-Fixture ($errorText -and $oldCore -and $oldDeps -and $global:TxnFixture.ABI -eq 1 -and $global:TxnFixture.PostABI -eq 1) ('Postcheck failure did not restore the whole old cohort: '+$mode+' '+$errorText)
   Assert-Fixture ($global:TxnFixture.JournalRecords -eq 0 -and -not(Test-Path -LiteralPath $output -PathType Leaf) -and -not(Test-Path -LiteralPath (Join-Path $backup 'receipt.json'))) 'Postcheck rejection published a success receipt/journal'
   Assert-Fixture ($global:TxnFixture.Child -eq $(if($noDependent){0}else{1})) 'Unexpected dependent mutation in postcheck case'
   Assert-Fixture ((Fixture-Hash (Join-Path $game 'shcde-vanilla.bat')) -ceq $rootBefore) 'Postcheck failure did not restore root preimage'
   Assert-Fixture (-not(Test-Path -LiteralPath (Join-Path $game 'msvcp140.dll'))) 'Postcheck failure left a new root member'
   Assert-Fixture (-not(Test-Path -LiteralPath (Join-Path $game 'BepInEx/plugins/NewPlugin'))) 'Postcheck failure left an absent plugin directory'
  }elseif($mode -in @('receipt-failure','child-nonzero','child-no-receipt','child-missing-receipt','journal-failure','rename-then-throw')){
   Assert-Fixture ($errorText -and $oldCore -and $oldDeps -and $global:TxnFixture.ABI -eq 1) ('Old cohort was not restored: '+$mode+' '+$errorText)
   Assert-Fixture ((Fixture-Hash (Join-Path $game 'shcde-vanilla.bat')) -ceq $rootBefore) 'Existing root member was not restored'
   if($mode -ne 'rename-then-throw'){
    Assert-Fixture ($global:TxnFixture.Child -eq 1) 'Injected late failure never reached the dependent child'
    Assert-Fixture (Test-Path -LiteralPath (Join-Path $backup 'failed-dependents/BepInEx/plugins/M/M.dll')) 'Migration candidate was not archived'
    Assert-Fixture ((Fixture-Hash (Join-Path $backup 'shcde-vanilla.bat')) -ceq $rootBefore) 'Existing root backup differs'
    Assert-Fixture ((Fixture-Hash (Join-Path $backup 'failed-new/shcde-vanilla.bat')) -ceq $rootCandidate) 'Replaced root candidate was not archived'
   }
   Assert-Fixture (-not(Test-Path -LiteralPath (Join-Path $game 'msvcp140.dll'))) 'New root member remained'
   Assert-Fixture (-not(Test-Path -LiteralPath (Join-Path $game 'BepInEx/plugins/NewPlugin'))) 'Originally absent scanned plugin directory remained'
  }elseif($mode -in @('duplicate-target','traversal-target','se-overlap')){
   Assert-Fixture ($errorText -and $oldCore -and $oldDeps -and $global:TxnFixture.Child -eq 0 -and $global:TxnFixture.ABI -eq 0) 'Invalid target domain reached writes/child'
  }elseif($mode -eq 'foreign-dependent'){
   Assert-Fixture ($errorText -like '*RECOVERY INCOMPLETE*' -and [IO.File]::ReadAllText((Join-Path $game 'BepInEx/plugins/ByzantineUnits/ByzantineUnits.dll')) -ceq 'FOREIGN' -and -not $oldCore) 'Foreign dependent was overwritten or old SE restored alone'
  }elseif($mode -eq 'foreign-lock'){
   Assert-Fixture ($errorText -like '*RECOVERY INCOMPLETE*' -and -not $oldCore -and -not $oldDeps -and $global:TxnFixture.ABI -eq 0) 'Lost-lock boundary wrote recovery'
  }elseif($mode -eq 'game-started'){
   Assert-Fixture ($errorText -like '*RECOVERY INCOMPLETE*' -and -not $oldCore -and -not $oldDeps -and $global:TxnFixture.ABI -eq 0) 'Started-game boundary wrote recovery'
  }else{
   Assert-Fixture (-not $oldCore -and ($oldDeps -eq $noDependent)) 'Successful candidate cohort missing'
   if($mode -eq 'release-failure'){Assert-Fixture ($errorText -like '*lock release failed*') 'Release failure was silent'}else{Assert-Fixture (-not $errorText) ('Unexpected updater error: '+$errorText)}
   $receipt=Get-Content -LiteralPath $output -Raw | ConvertFrom-Json
   Assert-Fixture ($receipt.postInstallChecks.nativeAbi.passed -and $receipt.postInstallChecks.pluginGraph.passed -and $receipt.postInstallChecks.sdkContracts.required -eq $sdkPresent -and $receipt.postInstallChecks.sdkContracts.passed -eq $sdkPresent) 'Installed postcheck receipt differs'
   Assert-Fixture ($global:TxnFixture.PostABI -eq 1 -and $global:TxnFixture.PostGraph -eq 1 -and $global:TxnFixture.PostSDK -eq $(if($sdkPresent){1}else{0})) 'Installed postchecks missing or replayed'
   Assert-Fixture ($global:TxnFixture.PostToolBuild -eq $(if($sdkPresent){0}else{1})) 'Graph tool build missing or duplicated an SDK gate build'
   Assert-Fixture ($receipt.byzantineUnitsSha256 -ceq (Fixture-Hash (Join-Path $game 'BepInEx/plugins/ByzantineUnits/ByzantineUnits.dll'))) 'Success receipt reports old Units hash'
   Assert-Fixture ((Fixture-Hash (Join-Path $game 'shcde-vanilla.bat')) -ceq $rootCandidate) 'Successful existing root replacement differs'
   Assert-Fixture ((Fixture-Hash (Join-Path $backup 'shcde-vanilla.bat')) -ceq $rootBefore) 'Successful existing root backup differs'
   Assert-Fixture ([IO.File]::ReadAllText((Join-Path $game 'msvcp140.dll')) -ceq 'SYNTHETIC-ROOT-MEMBER') 'Successful absent root addition differs'
  }
  Assert-Fixture (@(Get-ChildItem -LiteralPath $game -Filter '*.se-update-*' -File).Count -eq 0) 'Updater left a sibling temporary root file'
  if($variant -eq 'candidate'){Assert-Fixture $tokenRestored 'Caller token was not restored';if($mode -eq 'nested-success'){Assert-Fixture ($global:TxnFixture.ChildToken -ceq 'ffeeddccbbaa9988') 'Nested raw token was not forwarded'}}
  $results.Add([pscustomobject]@{variant=$variant;mode=$mode;expectedOldRED=($variant -in @('baseline','postgate-baseline'));error=$errorText;oldCore=$oldCore;oldDependents=$oldDeps;childCalls=$global:TxnFixture.Child;restoredABIBoundaryCalls=$global:TxnFixture.ABI;installedABICalls=$global:TxnFixture.PostABI;installedSDKCalls=$global:TxnFixture.PostSDK;graphToolBuildCalls=$global:TxnFixture.PostToolBuild;installedGraphCalls=$global:TxnFixture.PostGraph;passed=$true})
 }
}
[IO.File]::WriteAllText((Join-Path $fixture 'RESULT.json'),(@{schema='se_dependent_transaction_controlflow_fixture/2';passed=$true;powerShellVersion=$PSVersionTable.PSVersion.ToString();atomicHelperCases=$atomicCases;cases=@($results | ForEach-Object {$_});boundary='Actual updater/helper/filesystem/ZIP/PE only; API/process/Python child+lock/gate and dotnet tool-build/postcheck/restoration boundaries stubbed. No real installation, native ABI, SDK or game proof.'} | ConvertTo-Json -Depth 8)+"`n",[Text.UTF8Encoding]::new($false))
Write-Output ('PASS 2 actual atomic-helper cases and '+$results.Count+' actual-updater cases; frozen plain-null and mismatched-cohort RED plus existing/absent root restoration/guard controls')
