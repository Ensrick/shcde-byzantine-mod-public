<# Exercise the actual installer against ordinary copies in the workspace. #>
$ErrorActionPreference='Stop'
$repo=(Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../../..')).Path
$taskMockRoot=Join-Path $PSScriptRoot 'out/installer_test_r3'
if(Test-Path -LiteralPath $taskMockRoot){throw 'Preserve an existing installer test.'}
. (Join-Path $repo 'runtime/preview/common.ps1')
$actual=Get-PreviewPaths $DefaultGamePath
$taskMockTarget=Join-Path $taskMockRoot 'game/plugins/ByzantinePreview'
$taskMockRepoUnit=Join-Path $taskMockRoot 'repo/units/Hoplite'
$taskMockRecord=Join-Path $taskMockRoot 'installed.json'
$taskMockConfig=Join-Path $taskMockRoot 'game/config/ByzantinePreview.cfg'
New-Item -ItemType Directory -Force -Path (Split-Path $taskMockRecord),(Split-Path $taskMockConfig) | Out-Null
$original=Read-Record
foreach($f in $original.files){
 $destination=Join-Path $taskMockTarget $f.path
 New-Item -ItemType Directory -Force -Path (Split-Path $destination) | Out-Null
 Copy-Item -LiteralPath (Join-Path $actual.Target $f.path) -Destination $destination
}
Copy-Item -LiteralPath $RecordPath -Destination $taskMockRecord
Copy-Item -LiteralPath $actual.ConfigFile -Destination $taskMockConfig
New-Item -ItemType Directory -Force -Path (Split-Path $taskMockRepoUnit) | Out-Null
Copy-Item -LiteralPath (Join-Path $repo 'runtime/preview/out/units/Hoplite') -Destination $taskMockRepoUnit -Recurse
$code=Get-Content -LiteralPath (Join-Path $PSScriptRoot 'install.ps1') -Raw
$code=$code.Replace('$paths=Get-PreviewPaths $DefaultGamePath',@'
$RecordPath=$taskMockRecord
$paths=[pscustomobject]@{Game=(Join-Path $taskMockRoot 'game');Plugins=(Join-Path $taskMockRoot 'game/plugins');Config=(Join-Path $taskMockRoot 'game/config');Target=$taskMockTarget;ConfigFile=$taskMockConfig}
'@)
$code=$code.Replace('$repoUnit=Join-Path $preview ''out/units/Hoplite''','$repoUnit=$taskMockRepoUnit')
$code=$code.Replace('$backup=New-BackupFolder ''hoplite-deaths-ragdoll-r1''',@'
$backup=Join-Path $taskMockRoot $taskBackupName
New-Item -ItemType Directory -Path $backup | Out-Null
'@)
$code=$code.Replace("Write-Json (Join-Path `$PSScriptRoot 'installation.json') `$receipt","Write-Json (Join-Path `$taskMockRoot 'installation.json') `$receipt")
$code=$code.Replace('$PSScriptRoot',("'"+$PSScriptRoot.Replace("'","''")+"'"))
$taskBackupName='success_backup';$DryRun=$false
Invoke-Expression $code | Out-Null
$export=Get-Content -LiteralPath (Join-Path $PSScriptRoot 'receipt.json') -Raw | ConvertFrom-Json
$newRecord=Get-Content -LiteralPath $taskMockRecord -Raw | ConvertFrom-Json
foreach($f in $newRecord.files){if((Get-Sha (Join-Path $taskMockTarget $f.path)) -ine $f.sha256){throw 'Mock installed inventory mismatch.'}}
$removed=@($export.before.PSObject.Properties | Where-Object {-not $export.after.PSObject.Properties[$_.Name]})
if($removed.Count -ne 30){throw 'Expected thirty obsolete pages from fifteen main tracks.'}
foreach($p in $removed){if(Test-Path -LiteralPath (Join-Path $taskMockTarget "units/Hoplite/$($p.Name)")){throw 'Obsolete mock page remains.'}}
# Reset only the scope-checked changed files from the successful run's backup.
foreach($rel in $export.changed){
 Copy-Item -LiteralPath (Join-Path $taskMockRoot "success_backup/game/$rel") -Destination (Join-Path $taskMockTarget "units/Hoplite/$rel") -Force
 Copy-Item -LiteralPath (Join-Path $taskMockRoot "success_backup/repo/$rel") -Destination (Join-Path $taskMockRepoUnit $rel) -Force
}
Copy-Item -LiteralPath (Join-Path $taskMockRoot 'success_backup/installed.json') -Destination $taskMockRecord -Force
$beforeRecord=Get-Sha $taskMockRecord
$needle='    foreach($f in $record.files){'+[Environment]::NewLine+'        $expected=$f.sha256'
if(-not $code.Contains($needle)){$needle=$needle.Replace([Environment]::NewLine,"`n")}
if(-not $code.Contains($needle)){throw 'Cannot identify the post-write validation point.'}
$failure=$code.Replace($needle,('    throw ''INJECTED rollback test'''+"`n"+$needle))
$taskBackupName='failure_backup'
$caught=$false
try{Invoke-Expression $failure | Out-Null}catch{if($_.Exception.Message -notmatch 'INJECTED rollback test'){throw};$caught=$true}
if(-not $caught){throw 'Rollback failure injection was not reached.'}
if((Get-Sha $taskMockRecord) -cne $beforeRecord){throw 'Rollback did not restore the receipt.'}
foreach($p in $export.before.PSObject.Properties){
 if((Get-Sha (Join-Path $taskMockTarget "units/Hoplite/$($p.Name)")) -ine $p.Value -or (Get-Sha (Join-Path $taskMockRepoUnit $p.Name)) -ine $p.Value){throw 'Rollback did not restore an original Hoplite file.'}
}
$result=[ordered]@{schema='hoplite_deaths_installer_checks/1';successInventoryVerified=$true;obsoletePagesRemoved=30;injectedFailureAfterMutation=$true;rollbackRestoredAllOriginalHopliteFiles=$true;rollbackRestoredOriginalReceipt=$true;actualGameTouched=$false;gameLaunched=$false}
Write-Json (Join-Path $PSScriptRoot 'installer_checks.json') $result
$result | ConvertTo-Json
