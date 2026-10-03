<# Test the actual transaction against workspace copies, including post-write rollback. #>
$ErrorActionPreference='Stop'
$repo=(Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../../..')).Path
. (Join-Path $repo 'runtime/preview/common.ps1')
$actual=Get-PreviewPaths $DefaultGamePath
$taskMockRoot=Join-Path $PSScriptRoot 'out/installer_test'
if(Test-Path -LiteralPath $taskMockRoot){throw 'Preserve existing test output.'}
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
# These transactions target workspace copies only; leave the real game alone.
$code=$code.Replace('Assert-GameClosed','# Mock paths only: no live game writes.')
$code=[regex]::Replace($code,'(?m)^\[CmdletBinding\(\)\]param\([^\r\n]*\)\r?\n','')
$code=$code.Replace('$paths=Get-PreviewPaths $DefaultGamePath',@'
$RecordPath=$taskMockRecord
$paths=[pscustomobject]@{Game=(Join-Path $taskMockRoot 'game');Plugins=(Join-Path $taskMockRoot 'game/plugins');Config=(Join-Path $taskMockRoot 'game/config');Target=$taskMockTarget;ConfigFile=$taskMockConfig}
'@)
$code=$code.Replace('$repoUnit=Join-Path $preview ''out/units/Hoplite''','$repoUnit=$taskMockRepoUnit')
$code=$code.Replace('$backup=New-BackupFolder ''hoplite-three-attacks-r2''',@'
$backup=Join-Path $taskMockRoot $taskBackupName
New-Item -ItemType Directory -Path $backup | Out-Null
'@)
$code=$code.Replace("Write-Json (Join-Path `$PSScriptRoot 'installation.json') `$receipt","Write-Json (Join-Path `$taskMockRoot 'installation.json') `$receipt")
$code=$code.Replace('$PSScriptRoot',("'"+$PSScriptRoot.Replace("'","''")+"'"))
$export=Get-Content -LiteralPath (Join-Path $PSScriptRoot 'receipt.json') -Raw | ConvertFrom-Json
$originalRecordHash=Get-Sha $taskMockRecord
$DryRun=$false;$InjectFailure=$true;$taskBackupName='failure_backup';$caught=$false
try{Invoke-Expression $code | Out-Null}catch{if($_.Exception.Message -notmatch 'INJECTED rollback test'){throw};$caught=$true}
if(-not $caught -or (Get-Sha $taskMockRecord) -cne $originalRecordHash){throw 'Rollback did not restore receipt.'}
foreach($f in $original.files){if((Get-Sha (Join-Path $taskMockTarget $f.path)) -ine $f.sha256){throw 'Rollback did not restore original runtime/inventory.'}}
foreach($p in $export.before.PSObject.Properties){
 if((Get-Sha (Join-Path $taskMockTarget "units/Hoplite/$($p.Name)")) -ine $p.Value -or (Get-Sha (Join-Path $taskMockRepoUnit $p.Name)) -ine $p.Value){throw 'Rollback altered original art.'}
}
foreach($rel in $export.changed | Where-Object {$_ -ne 'assets.sha256'}){if(Test-Path -LiteralPath (Join-Path $taskMockTarget "units/Hoplite/$rel")){throw 'Rollback left new art.'}}
$InjectFailure=$false;$taskBackupName='success_backup'
Invoke-Expression $code | Out-Null
$newRecord=Get-Content -LiteralPath $taskMockRecord -Raw | ConvertFrom-Json
foreach($f in $newRecord.files){if((Get-Sha (Join-Path $taskMockTarget $f.path)) -ine $f.sha256){throw 'Mock installed inventory mismatch.'}}
$result=[ordered]@{schema='hoplite_attacks_installer_checks/2';successInventoryVerified=$true;injectedFailureAfterMutation=$true;rollbackRestoredOriginalArtAndRuntime=$true;rollbackRestoredOriginalReceipt=$true;newFilesRemovedOnRollback=$true;actualGameTouched=$false;gameLaunched=$false}
Write-Json (Join-Path $PSScriptRoot 'installer_checks.json') $result
$result | ConvertTo-Json
