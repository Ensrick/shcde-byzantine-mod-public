[CmdletBinding()]
param(
 [Parameter(Mandatory=$true)][string]$GamePath,       # real game: read-only source of Managed, BepInEx/core, CrusaderDE.dll and the 2.14 SE
 [Parameter(Mandatory=$true)][string]$PackagePath,    # official SHCDESE.zip (2.14.0)
 [Parameter(Mandatory=$true)][string]$BaselineSeDir,  # the pre-update SE plugin folder (2.12 fork rollback copy)
 [Parameter(Mandatory=$true)][string]$BrokenPlugin,   # a plugin DLL built against the baseline SE that breaks on 2.14 (pre-migration ByzantinePreview.dll)
 [Parameter(Mandatory=$true)][string]$FixtureRoot,    # fresh folder outside the game
 [string]$ExpectedVersion='2.14.0',
 [string]$ExpectedPackageSha256='9566E10B865F7A23D8FA8DFB572BE7F1F729CB18B10FD2D820714C5BA420B34A'
)
# Integration test for the SE update compatibility gate (incident 2026-10-08). Builds an isolated
# fixture game that reproduces the 06:43 situation (old SE + a plugin compiled against it), then:
#   1. runs tools/dependencies/update_script_extender.ps1 without a dependent bundle: it must refuse
#      with "Compatibility gate FAILED" and leave the fixture's SE and plugin byte-identical;
#   2. migrates the plugin with AbiMigrate and runs the updater again with -DependentBundle: the SE
#      and the migrated plugin must be installed together and the receipt must record both.
# The real game is only read (junctions to Managed and BepInEx/core, a copy of CrusaderDE.dll); the
# junctions are removed when the test ends, pass or fail, so no temp folder keeps a link into the game.
# Official release queries are real (read-only GitLab API). No game launch, no input, no deletes.
$ErrorActionPreference='Stop'
$repo=(Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
$fixture=[IO.Path]::GetFullPath($FixtureRoot)
if(Test-Path -LiteralPath $fixture){throw 'Use a fresh fixture root.'}
if($fixture.StartsWith([IO.Path]::GetFullPath($GamePath),[StringComparison]::OrdinalIgnoreCase)){throw 'Fixture must be outside the game.'}
function FileSha([string]$p){(Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash}
$data='Stronghold Crusader Definitive Edition_Data'
$f=Join-Path $fixture 'game'
New-Item -ItemType Directory -Force -Path (Join-Path $f 'BepInEx/plugins'),(Join-Path $f 'BepInEx/config'),(Join-Path $f 'BepInEx/patchers'),(Join-Path $f "$data/Plugins/x86_64") | Out-Null
New-Item -ItemType Junction -Path (Join-Path $f 'BepInEx/core') -Target (Join-Path $GamePath 'BepInEx/core') | Out-Null
New-Item -ItemType Junction -Path (Join-Path $f "$data/Managed") -Target (Join-Path $GamePath "$data/Managed") | Out-Null
$junctions=@((Join-Path $f 'BepInEx/core'),(Join-Path $f "$data/Managed"))
# Removes only the links (RemoveDirectory on a junction never touches its target).
function Remove-FixtureJunctions{foreach($j in $junctions){if(Test-Path -LiteralPath $j){[IO.Directory]::Delete($j,$false)}}}
trap{Remove-FixtureJunctions;break}
Copy-Item -LiteralPath (Join-Path $GamePath "$data/Plugins/x86_64/CrusaderDE.dll") -Destination (Join-Path $f "$data/Plugins/x86_64/CrusaderDE.dll")
Copy-Item -LiteralPath $BaselineSeDir -Destination (Join-Path $f 'BepInEx/plugins/000shcdese') -Recurse
$killSwitch=Join-Path (Split-Path (Split-Path $BaselineSeDir)) 'patchers/SHCDESE.KillSwitch'
if(Test-Path -LiteralPath $killSwitch){Copy-Item -LiteralPath $killSwitch -Destination (Join-Path $f 'BepInEx/patchers/SHCDESE.KillSwitch') -Recurse}
foreach($cfg in '000shcdese.cfg','uuimgui.cfg'){[IO.File]::WriteAllText((Join-Path $f "BepInEx/config/$cfg"),'fixture config')}
# update_script_extender.ps1 fingerprints ByzantineUnits.dll; a non-assembly placeholder (as in its own fixture) is skipped by AbiCheck.
New-Item -ItemType Directory -Path (Join-Path $f 'BepInEx/plugins/ByzantineUnits') | Out-Null; [IO.File]::WriteAllText((Join-Path $f 'BepInEx/plugins/ByzantineUnits/ByzantineUnits.dll'),'preserved fixture bytes')
$pluginDir=Join-Path $f 'BepInEx/plugins/ByzantinePreview'; New-Item -ItemType Directory -Path $pluginDir | Out-Null
$plugin=Join-Path $pluginDir 'ByzantinePreview.dll'; Copy-Item -LiteralPath $BrokenPlugin -Destination $plugin
$baseHash=FileSha (Join-Path $f 'BepInEx/plugins/000shcdese/SHCDESE.dll'); $pluginHash=FileSha $plugin
$updater=Join-Path $repo 'tools/dependencies/update_script_extender.ps1'
$common=@{GamePath=$f;PackagePath=$PackagePath;ExpectedVersion=$ExpectedVersion;ExpectedPackageSha256=$ExpectedPackageSha256;ExpectedBaselineSha256=$baseHash}
$pass=0

# 1. Refusal without a dependent bundle.
$refused=$false
try{& $updater @common -BackupPath (Join-Path $fixture 'backup-1') -OutputPath (Join-Path $fixture 'receipt-1.json')}
catch{if($_.Exception.Message -notlike 'Compatibility gate FAILED*'){throw};$refused=$true}
if(-not $refused){throw 'FAIL: the updater installed an SE that breaks an installed plugin.'}
if((FileSha (Join-Path $f 'BepInEx/plugins/000shcdese/SHCDESE.dll')) -ne $baseHash -or (FileSha $plugin) -ne $pluginHash){throw 'FAIL: refusal changed game files.'}
if(Test-Path -LiteralPath (Join-Path $fixture 'backup-1')){throw 'FAIL: refusal created a backup (it got past the gate).'}
$report=Get-Content -LiteralPath (Join-Path $fixture 'receipt-1.json.compat.json') -Raw | ConvertFrom-Json
if(@($report.Plugins | Where-Object {$_.Status -eq 'BROKEN'}).Count -lt 1){throw 'FAIL: gate report does not name the broken plugin.'}
Write-Output 'PASS 1: updater refuses SE 2.14 while an installed plugin would break; SE and plugin unchanged; report names the plugin'; $pass++

# 2. Transactional update with the migrated plugin.
$bundle=Join-Path $fixture 'bundle'; New-Item -ItemType Directory -Path $bundle | Out-Null
dotnet build (Join-Path $repo 'tools/abi/AbiMigrate/AbiMigrate.csproj') -c Release -nologo -v q | Out-Null
dotnet (Join-Path $repo 'tools/abi/AbiMigrate/bin/Release/net9.0/AbiMigrate.dll') --in $plugin --out (Join-Path $bundle 'ByzantinePreview.dll') --game $f `
  --se-dir (Join-Path $GamePath 'BepInEx/plugins/000shcdese') --plugin-version 0.1.8.1 --receipt (Join-Path $bundle 'ByzantinePreview.receipt.json')
if($LASTEXITCODE -ne 0){throw 'FAIL: AbiMigrate could not prepare the dependent bundle.'}
$migratedHash=FileSha (Join-Path $bundle 'ByzantinePreview.dll')
$env:ABI_RECEIPT_DIR=Join-Path $fixture 'abi-receipts'
try{& $updater @common -BackupPath (Join-Path $fixture 'backup-2') -OutputPath (Join-Path $fixture 'receipt-2.json') -DependentBundle $bundle}
finally{Remove-Item Env:ABI_RECEIPT_DIR}
$newSe=FileSha (Join-Path $f 'BepInEx/plugins/000shcdese/SHCDESE.dll')
if([Reflection.AssemblyName]::GetAssemblyName((Join-Path $f 'BepInEx/plugins/000shcdese/SHCDESE.dll')).Version -ne [version]($ExpectedVersion+'.0')){throw 'FAIL: SE not updated.'}
if((FileSha $plugin) -ne $migratedHash){throw 'FAIL: migrated plugin not installed with the SE.'}
$receipt=Get-Content -LiteralPath (Join-Path $fixture 'receipt-2.json') -Raw | ConvertFrom-Json
if(-not $receipt.compatibilityGate.passed -or -not $receipt.dependentBundleReceipt){throw 'FAIL: receipt does not record the gate and the dependent install.'}
Write-Output "PASS 2: SE $ExpectedVersion and the migrated plugin installed in one transaction (SE $($newSe.Substring(0,12)), plugin $($migratedHash.Substring(0,12))); receipt records gate + dependent install"; $pass++
Remove-FixtureJunctions
Write-Output "PASS $pass compatibility-gate integration scenarios; fixture $fixture"
