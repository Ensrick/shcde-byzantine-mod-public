[CmdletBinding()]
param(
 [Parameter(Mandatory=$true)][string]$FixtureGame,     # a fixture game folder (never the real game), e.g. the one test_compat_gate.ps1 built
 [Parameter(Mandatory=$true)][string]$BrokenPlugin,    # a plugin DLL that does NOT link against the fixture's SE (pre-migration ByzantinePreview.dll)
 [Parameter(Mandatory=$true)][string]$GoodPlugin,      # a plugin DLL that links (for example ByzantineAbiGuard.dll)
 [Parameter(Mandatory=$true)][string]$WorkRoot         # fresh folder for bundles and receipts
)
# Tests the install guards added after the 2026-10-08 incident, on a fixture game only:
#   1. a bundle whose new file does not link -> install_abi_migration.py rolls back, game unchanged;
#   2. "replaces" with a wrong current SHA-256 -> refused before any write;
#   3. "replaces" with the right SHA-256 -> upgrade installed, old file kept in the backup.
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
 # 1. Newly broken assembly -> automatic rollback.
 $target='BepInEx/plugins/GuardTestBroken/GuardTestBroken.dll'
 $b1=Bundle 'broken' @(@{target=$target;source='GuardTestBroken.dll';sha256=(FileSha $BrokenPlugin);version='0.0.1'}) @{'GuardTestBroken.dll'=$BrokenPlugin}
 $out=& py -3 $installer --game $game --bundle $b1 2>&1
 if($LASTEXITCODE -eq 0){throw 'FAIL 1: an install that adds a non-linking assembly succeeded.'}
 if(Test-Path -LiteralPath (Join-Path $game $target)){throw 'FAIL 1: the non-linking file was left in the game.'}
 if(-not ($out -match 'newly BROKEN')){throw "FAIL 1: unexpected refusal: $($out | Select-Object -Last 3)"}
 Write-Output 'PASS 1: a newly BROKEN assembly is rolled back automatically; the game is unchanged'; $pass++

 # Install a good file to upgrade afterwards.
 $target2='BepInEx/plugins/GuardTestGood/GuardTestGood.dll'
 $b2=Bundle 'good' @(@{target=$target2;source='GuardTestGood.dll';sha256=(FileSha $GoodPlugin);version='0.0.1'}) @{'GuardTestGood.dll'=$GoodPlugin}
 & py -3 $installer --game $game --bundle $b2 | Out-Null
 if($LASTEXITCODE -ne 0 -or (FileSha (Join-Path $game $target2)) -ne (FileSha $GoodPlugin)){throw 'FAIL setup: good file not installed.'}

 # 2. Upgrade naming the wrong current hash -> refused before writing.
 $b3=Bundle 'upgrade-wrong' @(@{target=$target2;source='GuardTestGood.dll';sha256=(FileSha $GoodPlugin);replaces=('0'*64);version='0.0.2'}) @{'GuardTestGood.dll'=$GoodPlugin}
 $out=& py -3 $installer --game $game --bundle $b3 --dry-run 2>&1
 if($LASTEXITCODE -eq 0 -or -not ($out -match 'replaces')){throw 'FAIL 2: an upgrade with the wrong current hash was not refused.'}
 Write-Output 'PASS 2: an upgrade that misnames the file it replaces is refused before any write'; $pass++

 # 3. Upgrade naming the right current hash -> installed, old file in the backup.
 $b4=Bundle 'upgrade-right' @(@{target=$target2;source='GuardTestGood.dll';sha256=(FileSha $GoodPlugin);replaces=(FileSha (Join-Path $game $target2));version='0.0.2'}) @{'GuardTestGood.dll'=$GoodPlugin}
 $out=& py -3 $installer --game $game --bundle $b4 2>&1
 if($LASTEXITCODE -ne 0){throw "FAIL 3: correct upgrade refused: $($out | Select-Object -Last 3)"}
 $receipt=Get-ChildItem -LiteralPath (Join-Path $WorkRoot 'receipts') -Filter '*.json' | Sort-Object LastWriteTime | Select-Object -Last 1
 $r=Get-Content -LiteralPath $receipt.FullName -Raw | ConvertFrom-Json
 if(-not (Test-Path -LiteralPath (Join-Path (Join-Path $game $r.backup) $target2))){throw 'FAIL 3: replaced file not kept in the backup.'}
 Write-Output 'PASS 3: an upgrade that names the current hash installs and keeps the old file in the backup'; $pass++
}finally{Remove-Item Env:ABI_RECEIPT_DIR -ErrorAction SilentlyContinue}
Write-Output "PASS $pass install-guard scenarios on fixture $game"
