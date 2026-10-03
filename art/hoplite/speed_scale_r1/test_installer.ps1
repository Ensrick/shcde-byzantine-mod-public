$ErrorActionPreference='Stop'
$taskRepo=(Resolve-Path (Join-Path $PSScriptRoot '../../..')).Path
. "$taskRepo/runtime/preview/common.ps1"
$taskActual=Get-PreviewPaths $DefaultGamePath
$taskMockRoot=Join-Path $PSScriptRoot ('out/installer_test_'+[Guid]::NewGuid().ToString())
if(Test-Path -LiteralPath $taskMockRoot){throw 'Preserve existing mock output'}
$taskMockGame=Join-Path $taskMockRoot 'game'
$taskMockPlugin=Join-Path $taskMockGame 'BepInEx/plugins/ByzantinePreview'
New-Item -ItemType Directory -Force -Path (Split-Path $taskMockPlugin),"$taskMockGame/BepInEx/config","$taskMockGame/BepInEx/plugins/ByzantineHopliteBalance","$taskMockGame/Stronghold Crusader Definitive Edition_Data/Plugins/x86_64" | Out-Null
Copy-Item -LiteralPath $taskActual.Target -Destination $taskMockPlugin -Recurse
Copy-Item -LiteralPath "$($taskActual.Plugins)/ByzantineHopliteBalance/ByzantineHopliteBalance.dll" -Destination "$taskMockGame/BepInEx/plugins/ByzantineHopliteBalance/ByzantineHopliteBalance.dll"
Copy-Item -LiteralPath $taskActual.ConfigFile -Destination "$taskMockGame/BepInEx/config/ByzantinePreview.cfg"
Copy-Item -LiteralPath "$($taskActual.Config)/ByzantineHopliteBalance.cfg" -Destination "$taskMockGame/BepInEx/config/ByzantineHopliteBalance.cfg"
Copy-Item -LiteralPath "$DefaultGamePath/Stronghold Crusader Definitive Edition_Data/Plugins/x86_64/CrusaderDE.dll" -Destination "$taskMockGame/Stronghold Crusader Definitive Edition_Data/Plugins/x86_64/CrusaderDE.dll"
Copy-Item -LiteralPath $RecordPath -Destination "$taskMockRoot/preview-installed.json"
Copy-Item -LiteralPath "$taskRepo/runtime/hoplite-balance/installed.json" -Destination "$taskMockRoot/balance-installed.json"
New-Item -ItemType Directory -Force -Path "$taskMockRoot/mirror" | Out-Null
Copy-Item -LiteralPath "$taskRepo/runtime/preview/out/units/Hoplite" -Destination "$taskMockRoot/mirror/Hoplite" -Recurse
Set-Content -LiteralPath "$taskMockGame/BepInEx/config/other-plugin.cfg" -Value 'protected'
function TaskMockInventory {
 return (@(Get-ChildItem "$taskMockRoot/game","$taskMockRoot/mirror" -Recurse -File | Sort-Object FullName | ForEach-Object {"$($_.FullName)|$(Get-Sha $_.FullName)"}) -join "`n")
}
$taskBefore=TaskMockInventory
$taskRecordHashes=@((Get-Sha "$taskMockRoot/preview-installed.json"),(Get-Sha "$taskMockRoot/balance-installed.json"))
$taskCaught=$false
try{& "$PSScriptRoot/install.ps1" -GamePath $taskMockGame -ReceiptRoot $taskMockRoot -InjectFailure | Out-Null}
catch{if($_.Exception.Message -notmatch 'INJECTED rollback test'){throw};$taskCaught=$true}
if(-not $taskCaught -or (TaskMockInventory) -cne $taskBefore -or (Get-Sha "$taskMockRoot/preview-installed.json") -cne $taskRecordHashes[0] -or (Get-Sha "$taskMockRoot/balance-installed.json") -cne $taskRecordHashes[1]){throw 'Injected-failure rollback failed'}
& "$PSScriptRoot/install.ps1" -GamePath $taskMockGame -ReceiptRoot $taskMockRoot | Out-Null
$taskInstalled=Get-Content "$taskMockRoot/preview-installed.json" -Raw | ConvertFrom-Json
foreach($taskFile in $taskInstalled.files){if((Get-Sha (Join-Path $taskMockPlugin $taskFile.path)) -ine $taskFile.sha256){throw 'Mock installed inventory mismatch'}}
Write-Json "$PSScriptRoot/installer_checks.json" ([ordered]@{status='PASS';actualGameTouched=$false;successfulInstallVerified=$true;injectedPostCopyFailureRestoredArtDllAndBothReceipts=$true})
Get-Content "$PSScriptRoot/installer_checks.json"
