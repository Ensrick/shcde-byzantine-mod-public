[CmdletBinding()]
param(
 [Parameter(Mandatory=$true)][string]$BaselineUpdater,
 [Parameter(Mandatory=$true)][string]$CandidateUpdater,
 [Parameter(Mandatory=$true)][string]$BaselineDll,
 [Parameter(Mandatory=$true)][string]$CandidateDll,
 [Parameter(Mandatory=$true)][string]$FixtureRoot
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
 $global:LASTEXITCODE=0;$global:TxnFixture.ABI++
 # Restoration must finish BOTH sides before the existing ABI boundary is called.
 Assert-Fixture ((Fixture-Hash (Join-Path $global:TxnFixture.Game 'BepInEx/plugins/000shcdese/SHCDESE.dll')) -ceq $baselineHash) 'ABI ran before old SE restoration'
 foreach($row in $global:TxnFixture.Before.GetEnumerator()){
  if($null -eq $row.Value){Assert-Fixture (-not(Test-Path -LiteralPath (Join-Path $global:TxnFixture.Game $row.Key))) 'ABI ran before absent-target restoration'}
  else{Assert-Fixture ((Fixture-Hash (Join-Path $global:TxnFixture.Game $row.Key)) -ceq $row.Value) 'ABI ran before old dependent restoration'}
 }
 'PASS fixture ABI boundary'
}
function global:py {
 $a=@($args);$script=[string]$a[1];$global:LASTEXITCODE=0
 if($script -like '*install_lock.py'){
  switch([string]$a[2]){
   'acquire' {$raw=if($env:BYZANTINE_INSTALL_LOCK_TOKEN){$env:BYZANTINE_INSTALL_LOCK_TOKEN}else{'0011223344556677'};Fixture-Write (Join-Path $global:TxnFixture.Game 'BepInEx/byzantine-install.lock') (@{token=$raw} | ConvertTo-Json);if($env:BYZANTINE_INSTALL_LOCK_TOKEN){'nested:'+$raw}else{$raw}}
   'release' {if($global:TxnFixture.Mode -eq 'release-failure'){$global:LASTEXITCODE=4}}
   'record' {if($global:TxnFixture.Mode -eq 'journal-failure'){$global:LASTEXITCODE=1}}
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
$modes=@('receipt-failure','child-nonzero','child-no-receipt','child-missing-receipt','journal-failure','rename-then-throw','success','nested-success','foreign-dependent','foreign-lock','game-started','release-failure','duplicate-target','traversal-target','se-overlap')
foreach($variant in @('baseline','candidate')){
 foreach($mode in $modes){
  if($variant -eq 'baseline' -and $mode -ne 'receipt-failure'){continue}
  $case=Join-Path $fixture ($variant+'-'+$mode);$game=Join-Path $case 'game';$bundle=Join-Path $case 'bundle';$backup=Join-Path $case 'backup';$output=Join-Path $case 'result.json'
  New-Item -ItemType Directory -Force -Path (Join-Path $game 'BepInEx/plugins/000shcdese'),(Join-Path $game 'BepInEx/patchers/SHCDESE.KillSwitch'),(Join-Path $game 'BepInEx/config'),$bundle | Out-Null
  Copy-Item -LiteralPath $baseline -Destination (Join-Path $game 'BepInEx/plugins/000shcdese/SHCDESE.dll')
  Fixture-Write (Join-Path $game 'BepInEx/plugins/000shcdese/info.json') (@{Version=$baselineVersion;SupportedGameVersions=@('fixture')} | ConvertTo-Json)
  Fixture-Write (Join-Path $game 'BepInEx/patchers/SHCDESE.KillSwitch/old.txt') 'OLD-PRELOADER'
  Fixture-Write (Join-Path $game 'BepInEx/config/000shcdese.cfg') 'KEEP-CONFIG'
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
  Add-Type -AssemblyName System.IO.Compression.FileSystem
  $zip=Join-Path $case 'SHCDESE.zip';[IO.Compression.ZipFile]::CreateFromDirectory($packageTree,$zip)
  if($mode -eq 'receipt-failure'){New-Item -ItemType Directory -Path $output | Out-Null}
  $global:TxnFixture=@{Game=$game;Mode=$mode;Running=$false;PackageHash=(Fixture-Hash $zip);Before=$before;ABI=0;Child=0;ChildToken=$null;Injected=$false}
  $previousToken=$env:BYZANTINE_INSTALL_LOCK_TOKEN;$hadToken=Test-Path Env:BYZANTINE_INSTALL_LOCK_TOKEN
  if($mode -eq 'nested-success'){$env:BYZANTINE_INSTALL_LOCK_TOKEN='ffeeddccbbaa9988'}else{Remove-Item Env:BYZANTINE_INSTALL_LOCK_TOKEN -ErrorAction SilentlyContinue}
  $expectedToken=$env:BYZANTINE_INSTALL_LOCK_TOKEN;$errorText=$null
  try{
   $updater=if($variant -eq 'baseline'){$BaselineUpdater}else{$CandidateUpdater}
   & $updater -GamePath $game -PackagePath $zip -ExpectedVersion $candidateVersion -ExpectedPackageSha256 $global:TxnFixture.PackageHash -ExpectedBaselineSha256 $baselineHash -BackupPath $backup -OutputPath $output -DependentBundle $bundle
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
  }elseif($mode -in @('receipt-failure','child-nonzero','child-no-receipt','child-missing-receipt','journal-failure','rename-then-throw')){
   Assert-Fixture ($errorText -and $oldCore -and $oldDeps -and $global:TxnFixture.ABI -eq 1) ('Old cohort was not restored: '+$mode+' '+$errorText)
   if($mode -ne 'rename-then-throw'){Assert-Fixture (Test-Path -LiteralPath (Join-Path $backup 'failed-dependents/BepInEx/plugins/M/M.dll')) 'Migration candidate was not archived'}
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
   Assert-Fixture (-not $oldCore -and -not $oldDeps) 'Successful candidate cohort missing'
   if($mode -eq 'release-failure'){Assert-Fixture ($errorText -like '*lock release failed*') 'Release failure was silent'}else{Assert-Fixture (-not $errorText) ('Unexpected updater error: '+$errorText)}
   $receipt=Get-Content -LiteralPath $output -Raw | ConvertFrom-Json
   Assert-Fixture ($receipt.byzantineUnitsSha256 -ceq (Fixture-Hash (Join-Path $game 'BepInEx/plugins/ByzantineUnits/ByzantineUnits.dll'))) 'Success receipt reports old Units hash'
  }
  if($variant -eq 'candidate'){Assert-Fixture $tokenRestored 'Caller token was not restored';if($mode -eq 'nested-success'){Assert-Fixture ($global:TxnFixture.ChildToken -ceq 'ffeeddccbbaa9988') 'Nested raw token was not forwarded'}}
  $results.Add([pscustomobject]@{variant=$variant;mode=$mode;expectedOldRED=($variant -eq 'baseline');error=$errorText;oldCore=$oldCore;oldDependents=$oldDeps;childCalls=$global:TxnFixture.Child;restoredABIBoundaryCalls=$global:TxnFixture.ABI;passed=$true})
 }
}
[IO.File]::WriteAllText((Join-Path $fixture 'RESULT.json'),(@{schema='se_dependent_transaction_controlflow_fixture/1';passed=$true;cases=@($results | ForEach-Object {$_});boundary='Actual updater/filesystem/ZIP/PE only; API/process/Python child+lock/gate/dotnet ABI stubbed. No real installation, native ABI, SDK or game proof.'} | ConvertTo-Json -Depth 8)+"`n",[Text.UTF8Encoding]::new($false))
Write-Output ('PASS '+$results.Count+' actual-updater cases; old mismatched-cohort RED plus candidate restoration/guard controls')
