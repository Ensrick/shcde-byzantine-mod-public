[CmdletBinding()]
param(
 [Parameter(Mandatory=$true)][string]$PackagePath,
 [Parameter(Mandatory=$true)][string]$BaselineDll,
 [Parameter(Mandatory=$true)][string]$FixtureRoot,
 [string]$ExpectedVersion='2.14.0',
 [string]$ExpectedPackageSha256='9566e10b865f7a23d8fa8dfb572be7f1f729cb18b10fd2d820714c5ba420b34a',
 [string]$ExpectedInstalledSha256='EF943914B24CF1EEC313FF427E9F34F7CBE8711D1437BC106AB853E4638DEA9B'
)
# Explicit isolated boundary: only Get-Process is stubbed. Official release and
# package authority remain real. Never supply an installed game as FixtureRoot.
$ErrorActionPreference='Stop'
$fixture=[IO.Path]::GetFullPath($FixtureRoot)
if(Test-Path -LiteralPath $fixture){throw 'Use a fresh fixture root.'}
if($fixture -match '(?i)steamapps[\\/]common|BepInEx'){throw 'Fixture root must be outside game installations/scanning paths.'}
$baselineHash=(Get-FileHash -LiteralPath $BaselineDll -Algorithm SHA256).Hash
$baselineVersion=[Reflection.AssemblyName]::GetAssemblyName($BaselineDll).Version.ToString(3)
$global:SEUpdateFixtureGameRunning=$false
function Get-Process { param([string]$Name) if($global:SEUpdateFixtureGameRunning){[pscustomobject]@{Id=-1;ProcessName=$Name}} }
function Make-FixtureGame([string]$name){
 $root=Join-Path $fixture $name
 foreach($dir in @('BepInEx/plugins/000shcdese','BepInEx/plugins/ByzantineUnits','BepInEx/plugins/Other','BepInEx/config','BepInEx/patchers/SHCDESE.KillSwitch')){
  New-Item -ItemType Directory -Force -Path (Join-Path $root $dir) | Out-Null
 }
 Copy-Item -LiteralPath $BaselineDll -Destination (Join-Path $root 'BepInEx/plugins/000shcdese/SHCDESE.dll')
 [IO.File]::WriteAllText((Join-Path $root 'BepInEx/plugins/000shcdese/info.json'),(@{Version=$baselineVersion;SupportedGameVersions=@('2.8.0.2')} | ConvertTo-Json))
 [IO.File]::WriteAllText((Join-Path $root 'BepInEx/patchers/SHCDESE.KillSwitch/old-marker.txt'),'old bundle')
 foreach($relative in @('BepInEx/plugins/ByzantineUnits/ByzantineUnits.dll','BepInEx/plugins/Other/preserved.txt','BepInEx/config/000shcdese.cfg','BepInEx/config/uuimgui.cfg')){
  [IO.File]::WriteAllText((Join-Path $root $relative),'preserved fixture bytes')
 }
 [IO.File]::WriteAllText((Join-Path $root 'msvcp140.dll'),'old root fixture bytes')
 return $root
}
$updater=Join-Path $PSScriptRoot 'update_script_extender.ps1'
$common=@{PackagePath=$PackagePath;ExpectedVersion=$ExpectedVersion;ExpectedPackageSha256=$ExpectedPackageSha256;ExpectedBaselineSha256=$baselineHash}
$game=Make-FixtureGame 'blocked-game'
$global:SEUpdateFixtureGameRunning=$true
$blocked=$false
try{& $updater @common -GamePath $game -BackupPath (Join-Path $fixture 'blocked-backup') -OutputPath (Join-Path $fixture 'blocked.json')}
catch{if($_.Exception.Message -notlike 'Game running; dependency update refused*'){throw};$blocked=$true}
finally{$global:SEUpdateFixtureGameRunning=$false}
if(-not $blocked -or (Test-Path -LiteralPath (Join-Path $fixture 'blocked-backup'))){throw 'Running-game fixture gate failed.'}
if((Get-FileHash -LiteralPath (Join-Path $game 'BepInEx/plugins/000shcdese/SHCDESE.dll')).Hash -ne $baselineHash){throw 'Blocked update mutated baseline.'}
Write-Output 'PASS simulated running-game gate refuses before preparation/mutation'
$game=Make-FixtureGame 'success-game'
& $updater @common -GamePath $game -BackupPath (Join-Path $fixture 'success-backup') -OutputPath (Join-Path $fixture 'success.json')
if((Get-FileHash -LiteralPath (Join-Path $game 'BepInEx/plugins/000shcdese/SHCDESE.dll')).Hash -ne $ExpectedInstalledSha256){throw 'Successful bundle hash mismatch.'}
$rootCandidate=Join-Path $game 'msvcp140.dll'
$rootCandidateHash=(Get-FileHash -LiteralPath $rootCandidate -Algorithm SHA256).Hash
if([IO.File]::ReadAllText($rootCandidate) -ceq 'old root fixture bytes'){throw 'Existing root member was not replaced.'}
if([IO.File]::ReadAllText((Join-Path $fixture 'success-backup/msvcp140.dll')) -cne 'old root fixture bytes'){throw 'Existing root member backup differs.'}
if(@(Get-ChildItem -LiteralPath $game -Filter '*.se-update-*' -File).Count){throw 'Successful replacement left a sibling temporary root file.'}
foreach($relative in @('BepInEx/config/000shcdese.cfg','BepInEx/config/uuimgui.cfg','BepInEx/plugins/Other/preserved.txt','BepInEx/plugins/ByzantineUnits/ByzantineUnits.dll')){
 if([IO.File]::ReadAllText((Join-Path $game $relative)) -cne 'preserved fixture bytes'){throw 'Protected fixture file changed.'}
}
Write-Output 'PASS complete official swap preserves config and other plugins'
$game=Make-FixtureGame 'rollback-game'
$backup=Join-Path $fixture 'rollback-backup'
$badOutput=Join-Path $fixture 'receipt-is-a-directory'
New-Item -ItemType Directory -Path $badOutput | Out-Null
$failed=$false
try{& $updater @common -GamePath $game -BackupPath $backup -OutputPath $badOutput}
catch{if($_.Exception.Message -notlike 'Dependency update stopped/complete old cohort restored:*'){throw};$failed=$true}
if(-not $failed){throw 'Injected receipt-write failure did not reject.'}
if((Get-FileHash -LiteralPath (Join-Path $backup 'failed-new/BepInEx/plugins/000shcdese/SHCDESE.dll')).Hash -ne $ExpectedInstalledSha256){throw 'Failure never reached bundle mutation; rollback was not exercised.'}
if((Get-FileHash -LiteralPath (Join-Path $game 'BepInEx/plugins/000shcdese/SHCDESE.dll')).Hash -ne $baselineHash){throw 'Rollback failed to restore core.'}
if([IO.File]::ReadAllText((Join-Path $game 'BepInEx/patchers/SHCDESE.KillSwitch/old-marker.txt')) -cne 'old bundle'){throw 'Rollback failed to restore preloader.'}
if([IO.File]::ReadAllText((Join-Path $game 'msvcp140.dll')) -cne 'old root fixture bytes'){throw 'Existing root member was not restored after rollback.'}
if((Get-FileHash -LiteralPath (Join-Path $backup 'failed-new/msvcp140.dll') -Algorithm SHA256).Hash -cne $rootCandidateHash){throw 'Replaced root candidate was not archived after rollback.'}
if(@(Get-ChildItem -LiteralPath $game -Filter '*.se-update-*' -File).Count){throw 'Rollback left a sibling temporary root file.'}
Write-Output 'PASS post-mutation receipt-write failure restores bundle, preloader and replaced root members'
Write-Output 'PASS 3 isolated integration scenarios; process boundary stubbed, no actual game input/writes'
