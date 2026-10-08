[CmdletBinding()]
param(
 [Parameter(Mandatory=$true)][string]$FixtureGame,     # a fixture game folder (never the real game), e.g. the one test_compat_gate.ps1 built
 [Parameter(Mandatory=$true)][string]$BrokenPlugin,    # a plugin DLL that does NOT link against the fixture's SE (pre-migration ByzantinePreview.dll)
 [Parameter(Mandatory=$true)][string]$SdkDll,          # ByzantineSdk.dll
 [Parameter(Mandatory=$true)][string]$SdkConsumerDll,  # a plugin that hard-depends on ByzantineSdk (the rebound StrongholdStaticPreview.dll)
 [Parameter(Mandatory=$true)][string]$OtherDll,        # any other linking assembly with a different name (ByzantineAbiGuard.dll), used as a bad "upgrade"
 [Parameter(Mandatory=$true)][string]$WorkRoot         # fresh folder for bundles and receipts
)
# Tests the install guards added after the 2026-10-08 incident, on a fixture game only:
#   1. a new file that does not link is refused before any write;
#   2. "replaces" naming the wrong current SHA-256 is refused before any write;
#   3. a correct upgrade ("replaces" = current SHA-256) installs and keeps the old file in the backup;
#   4. an upgrade that links by itself but breaks a plugin depending on it is rolled back after install.
$ErrorActionPreference='Stop'
$repo=(Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
$game=[IO.Path]::GetFullPath($FixtureGame)
if($game -match '(?i)steamapps[\\/]common'){throw 'Use a fixture game, never the installed one.'}
if(Test-Path -LiteralPath $WorkRoot){throw 'Use a fresh work root.'}
New-Item -ItemType Directory -Path $WorkRoot | Out-Null
function FileSha([string]$p){(Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash}
function Bundle([string]$name,[object[]]$rows,[hashtable]$files){
 $dir=Join-Path $WorkRoot $name; New-Item -ItemType Directory -Path $dir | Out-Null
 foreach($k in $files.Keys){Copy-Item -LiteralPath $files[$k] -Destination (Join-Path $dir $k)}
 [IO.File]::WriteAllText((Join-Path $dir 'new-files.json'),(ConvertTo-Json -InputObject @($rows) -Depth 4))
 return $dir
}
$env:ABI_RECEIPT_DIR=Join-Path $WorkRoot 'receipts'
$installer=Join-Path $repo 'tools/abi/install_abi_migration.py'
$pass=0
try{
 # 1. A non-linking new file is refused before any write.
 $t1='BepInEx/plugins/GuardTestBroken/GuardTestBroken.dll'
 $b1=Bundle 'broken' @(@{target=$t1;source='GuardTestBroken.dll';sha256=(FileSha $BrokenPlugin);version='0.0.1'}) @{'GuardTestBroken.dll'=$BrokenPlugin}
 $out=& py -3 $installer --game $game --bundle $b1 2>&1
 if($LASTEXITCODE -eq 0 -or (Test-Path -LiteralPath (Join-Path $game $t1))){throw 'FAIL 1: a non-linking new file was installed.'}
 if(-not ($out -match 'AbiCheck failed for new file')){throw "FAIL 1: unexpected refusal: $($out | Select-Object -Last 3)"}
 Write-Output 'PASS 1: a new file that does not link is refused before any write'; $pass++

 # Setup: the SDK and a plugin that hard-depends on it.
 $sdkT='BepInEx/plugins/ByzantineSdk/ByzantineSdk.dll'; $conT='BepInEx/plugins/StrongholdStaticPreview/StrongholdStaticPreview.dll'
 $b2=Bundle 'sdk-and-consumer' @(@{target=$sdkT;source='ByzantineSdk.dll';sha256=(FileSha $SdkDll);version='1.0.0'},@{target=$conT;source='StrongholdStaticPreview.dll';sha256=(FileSha $SdkConsumerDll);version='0.5.4.1'}) @{'ByzantineSdk.dll'=$SdkDll;'StrongholdStaticPreview.dll'=$SdkConsumerDll}
 $out=& py -3 $installer --game $game --bundle $b2 2>&1
 if($LASTEXITCODE -ne 0){throw "FAIL setup: SDK + consumer not installed: $($out | Select-Object -Last 3)"}

 # 2. Wrong "replaces" hash -> refused before writing.
 $b3=Bundle 'upgrade-wrong' @(@{target=$sdkT;source='ByzantineSdk.dll';sha256=(FileSha $SdkDll);replaces=('0'*64);version='1.0.1'}) @{'ByzantineSdk.dll'=$SdkDll}
 $out=& py -3 $installer --game $game --bundle $b3 --dry-run 2>&1
 if($LASTEXITCODE -eq 0 -or -not ($out -match 'replaces')){throw 'FAIL 2: an upgrade with the wrong current hash was not refused.'}
 Write-Output 'PASS 2: an upgrade that misnames the file it replaces is refused before any write'; $pass++

 # 3. Correct "replaces" -> installed, old file kept in the backup.
 $b4=Bundle 'upgrade-right' @(@{target=$sdkT;source='ByzantineSdk.dll';sha256=(FileSha $SdkDll);replaces=(FileSha (Join-Path $game $sdkT));version='1.0.1'}) @{'ByzantineSdk.dll'=$SdkDll}
 $out=& py -3 $installer --game $game --bundle $b4 2>&1
 if($LASTEXITCODE -ne 0){throw "FAIL 3: correct upgrade refused: $($out | Select-Object -Last 3)"}
 $receipt=Get-ChildItem -LiteralPath (Join-Path $WorkRoot 'receipts') -Filter '*.json' | Sort-Object LastWriteTime | Select-Object -Last 1
 $r=Get-Content -LiteralPath $receipt.FullName -Raw | ConvertFrom-Json
 if(-not (Test-Path -LiteralPath (Join-Path (Join-Path $game $r.backup) $sdkT))){throw 'FAIL 3: replaced file not kept in the backup.'}
 Write-Output 'PASS 3: an upgrade that names the current hash installs and keeps the old file in the backup'; $pass++

 # 4. An "upgrade" that links by itself but removes what a dependent needs -> rolled back after install.
 $before=FileSha (Join-Path $game $sdkT)
 $b5=Bundle 'upgrade-breaks-dependent' @(@{target=$sdkT;source='ByzantineSdk.dll';sha256=(FileSha $OtherDll);replaces=$before;version='9.9.9'}) @{'ByzantineSdk.dll'=$OtherDll}
 $out=& py -3 $installer --game $game --bundle $b5 2>&1
 if($LASTEXITCODE -eq 0){throw 'FAIL 4: an upgrade that breaks a dependent was kept.'}
 if(-not ($out -match 'newly BROKEN')){throw "FAIL 4: unexpected refusal: $($out | Select-Object -Last 3)"}
 if((FileSha (Join-Path $game $sdkT)) -ne $before){throw 'FAIL 4: the previous SDK was not restored.'}
 Write-Output 'PASS 4: an upgrade that breaks a dependent plugin is rolled back and the previous file restored'; $pass++
}finally{Remove-Item Env:ABI_RECEIPT_DIR -ErrorAction SilentlyContinue}
Write-Output "PASS $pass install-guard scenarios on fixture $game"
