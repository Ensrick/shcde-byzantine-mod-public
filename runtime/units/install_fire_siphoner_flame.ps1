<#
.SYNOPSIS
Builds the committed 0.1.46 runtime and installs only DLL/info for the Fire Siphoner stream combat test.
Never launches, closes or controls the game. Refuses an active game; backups and rollback
cover only the two replaced files and the local receipt. Other art/audio/config stays intact.
#>
[CmdletBinding()]
param([string]$GamePath, [switch]$DryRun,
    [string]$BaselineSource = (Join-Path $PSScriptRoot '..\economy\recruitment-release\units-source-20261004-163020-237513\runtime\units\src'))
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'common.ps1')
if (-not $GamePath) { $GamePath = $DefaultGamePath }
$paths = Get-UnitsPaths $GamePath
$repo = Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
$commit = (& git -C $repo rev-parse HEAD).Trim()
if ($LASTEXITCODE -ne 0) { throw 'Cannot resolve source commit.' }
$atlas = Join-Path $paths.Target 'units\FireSiphoner\body_arab_grenadier\manifest.json'
if ((Get-Sha $atlas) -cne 'A33678A6903D0365542024B742CA048A933A5D1D30F05A20C55CC2368803174F') {
    throw 'Installed Fire Siphoner atlas differs from the reviewed nozzle source.'
}
$oldInfo = Get-Content -LiteralPath (Join-Path $paths.Target 'info.json') -Raw | ConvertFrom-Json
if ($oldInfo.Version -cne '0.1.45') { throw 'Expected installed audio/Medium baseline 0.1.45; re-audit before overwriting another update.' }
$installedDll = Join-Path $paths.Target 'ByzantineUnits.dll'
$installedHash = Get-Sha $installedDll
if ($installedHash -cne '06F6AACC58FA2D0E8C01C0CE27446AB5011F86E3D9D02B5CC874133607EA976B') {
    throw 'Installed runtime differs from the reviewed 0.1.45 baseline.'
}
if (-not $DryRun) { Assert-GameClosed }
$sourcePaths = @('runtime/units','runtime/shared','runtime/preview/src','runtime/fire-siphoner-flame/FlamePlan.cs',
    'art/cataphract/lamellar/check_gold_atlases.py','art/cataphract/lamellar/recolor_lamellar.py',
    'art/cataphract/lamellar/render_lamellar_masks.py','art/cataphract/lamellar/material_mask.py')
$run = Join-Path ([IO.Path]::GetTempPath()) ('shcde-flame-' + $commit.Substring(0,10) + '-' + (Get-Date -Format 'yyyyMMdd-HHmmss'))
$source = Join-Path $run 'src'
New-Item -ItemType Directory -Path $source -Force | Out-Null
$tar = Join-Path $run 'source.tar'
$export = Invoke-Native 'git' (@('-C',$repo,'archive','--format=tar','-o',$tar,$commit,'--') + $sourcePaths)
if ($export.ExitCode -ne 0) { throw "Source export failed: $($export.Output)" }
$unpack = Invoke-Native 'tar.exe' @('-xf',$tar,'-C',$source)
if ($unpack.ExitCode -ne 0) { throw "Source unpack failed: $($unpack.Output)" }
[IO.File]::WriteAllText((Join-Path $source 'Directory.Build.props'), @'
<Project><PropertyGroup><PathMap>$(MSBuildThisFileDirectory)=/_/</PathMap><DebugType>none</DebugType><DebugSymbols>false</DebugSymbols></PropertyGroup></Project>
'@, $Utf8NoBom)
$units = Join-Path $source 'runtime\units'
# Preserve the source snapshot that produced installed Medium/Garrison behavior.
# These two inputs predate this release; never read the live shared working copies.
$baselineFiles = @{
    'GarrisonReceiptBridge.cs'='B8A62372AA671B74499D601B3CE2B149767CB94E80285A1D054E962A71036049';
    'GarrisonEquipmentContract.cs'='C8DD3B45C287E227ED8B62D638ED3B3DCD58353622360762CAFBFACD72637784'
}
foreach ($name in $baselineFiles.Keys) {
    $inputFile = Join-Path $BaselineSource $name
    if ((Get-Sha $inputFile) -cne $baselineFiles[$name]) { throw "Pinned prior source differs: $name" }
    Copy-Item -LiteralPath $inputFile -Destination (Join-Path $units ('src\' + $name)) -Force
}
foreach ($project in @('ByzantineUnits.csproj','checks\UnitsChecks.csproj')) {
    $build = Invoke-Native 'dotnet' @('build',(Join-Path $units $project),'-c','Release','--nologo','--no-incremental',"-p:GameDir=$($paths.Game)")
    [IO.File]::WriteAllText((Join-Path $run (($project -replace '[\\/]','_') + '.log')),$build.Output,$Utf8NoBom)
    if ($build.ExitCode -ne 0 -or $build.Output -notmatch '(?m)^\s*0 Warning\(s\)') { throw "Build failed/warned: $($build.Output)" }
}
$dll = Join-Path $units 'bin\Release\net481\ByzantineUnits.dll'
$info = Join-Path $units 'info.json'
if ([Reflection.AssemblyName]::GetAssemblyName($dll).Version -ne [version]'0.1.46.0' -or
    (Get-Content -LiteralPath $info -Raw | ConvertFrom-Json).Version -cne '0.1.46') { throw 'Expected committed 0.1.46.' }
$scope = Invoke-Native 'dotnet' @('run','--project',(Join-Path $units 'flame-release-check\FlameReleaseCheck.csproj'),
    '-c','Release',"-p:GameDir=$($paths.Game)",'--',$installedDll,$dll,$paths.Game,(Join-Path $run 'compiled-scope.json'))
[IO.File]::WriteAllText((Join-Path $run 'compiled-scope.log'),$scope.Output,$Utf8NoBom)
if ($scope.ExitCode -ne 0) { throw "Compiled preservation check failed: $($scope.Output)" }
Write-Host $scope.Output
$checksDll = Join-Path $units 'checks\bin\Release\net9.0\UnitsChecks.dll'
$check = Invoke-Native 'dotnet' @($checksDll,$paths.Game,$units,(Join-Path $paths.Target 'units'),'installed')
[IO.File]::WriteAllText((Join-Path $run 'preflight.log'),$check.Output,$Utf8NoBom)
if ($check.ExitCode -ne 0 -or $check.Output -notmatch 'ALL CHECKS PASSED') { throw "Offline preflight failed: $($check.Output)" }
$passed = [regex]::Matches($check.Output,'(?m)^PASS ').Count
Write-Host "Committed runtime ${commit}: $passed checks passed; zero build warnings."
if ($DryRun) { Write-Host "DRY RUN: would replace only ByzantineUnits.dll and info.json. Build: $run"; return }

Assert-GameClosed
$before = Read-Record
if (-not $before -or -not $before.installed) { throw 'Missing existing install receipt.' }
$receiptHash = Get-Sha $RecordPath
$backup = New-BackupFolder 'fire-siphoner-stream'
$changedPaths = @('ByzantineUnits.dll','info.json')
# Snapshot actual files, rather than assuming previous receipts contain newer work by other chats.
$unchanged = @(Get-ChildItem -LiteralPath $paths.Target -Recurse -File | Where-Object {
    $_.FullName -notin @((Join-Path $paths.Target 'ByzantineUnits.dll'),(Join-Path $paths.Target 'info.json'))
} | ForEach-Object { [pscustomobject]@{ path=$_.FullName; sha256=Get-Sha $_.FullName } })
$externalBefore = Get-OthersFingerprint $paths
$configHash = if (Test-Path -LiteralPath $paths.ConfigFile) { Get-Sha $paths.ConfigFile } else { $null }
Copy-Item -LiteralPath $RecordPath -Destination (Join-Path $backup 'installed.json')
foreach ($name in $changedPaths) { Copy-Item -LiteralPath (Join-Path $paths.Target $name) -Destination (Join-Path $backup $name) }
$changed = $false
try {
    Assert-GameClosed
    if ((Get-Sha $RecordPath) -cne $receiptHash -or (Get-Sha $installedDll) -cne $installedHash -or
        (Get-Sha $atlas) -cne 'A33678A6903D0365542024B742CA048A933A5D1D30F05A20C55CC2368803174F') {
        throw 'Installed runtime, receipt or atlas changed during preflight.'
    }
    $changed = $true
    Copy-Item -LiteralPath $dll -Destination (Join-Path $paths.Target 'ByzantineUnits.dll') -Force
    Copy-Item -LiteralPath $info -Destination (Join-Path $paths.Target 'info.json') -Force
    foreach ($name in $changedPaths) {
        $expected = if ($name -eq 'info.json') { Get-Sha $info } else { Get-Sha $dll }
        if ((Get-Sha (Join-Path $paths.Target $name)) -cne $expected) { throw "Installed hash mismatch: $name" }
    }
    foreach ($entry in $unchanged) { if ((Get-Sha $entry.path) -cne $entry.sha256) { throw "Unrelated file changed: $($entry.path)" } }
    if ($configHash -and (Get-Sha $paths.ConfigFile) -cne $configHash) { throw 'Config changed.' }
    if (@(Compare-Fingerprint $externalBefore (Get-OthersFingerprint $paths)).Count) { throw 'Other plugin/config changed.' }
    $entries = @($changedPaths | ForEach-Object {
        $file = Get-Item -LiteralPath (Join-Path $paths.Target $_)
        [pscustomobject]@{path=$_;sha256=Get-Sha $file.FullName;bytes=$file.Length}
    })
    $before.files = @($before.files | Where-Object { $_.path -notin $changedPaths }) + $entries
    $before.version = '0.1.46'; $before.sourceCommit = $commit
    $before.installedAt = (Get-Date).ToString('o'); $before.buildFolder = $source
    $before.builtFrom = 'Committed flame export plus hash-pinned installed Medium/Garrison source snapshot; all unrelated compiled methods verified against installed 0.1.45'
    $before.gameStarted = $false
    $event = [pscustomobject]@{at=(Get-Date).ToString('o');sourceCommit=$commit;version='0.1.46';
        assemblySha256=Get-Sha $dll;backup=$backup;offlineChecks=$passed;gameStarted=$false;compiledScopeReport=(Join-Path $run 'compiled-scope.json');
        continuousStreamDamage=$true;nativeFirepotCombat=$false;rangeTiles=10.5;spriteScale=0.9;meleeUpdatesPerPhase=2;maceHitKillAccents=$true;teamTrousersDeployed=$false;fireDamageTakenPercent=10;ignitionPercentPerCell=20;ignitionTimePercent=50;ignitionWindowTicks=143;maxIgnitionsPerWindow=2;continuousEmission=$true;damagePerSecond=500;liveAcceptance='pending author test'}
    $history = @(if ($before.PSObject.Properties['fireSiphonerFlameUpdates']) { $before.fireSiphonerFlameUpdates })
    $before | Add-Member -NotePropertyName fireSiphonerFlameUpdates -NotePropertyValue @($history+$event) -Force
    Write-Json $RecordPath $before
    [IO.File]::WriteAllText((Join-Path $backup 'preflight.log'),$check.Output,$Utf8NoBom)
    Write-Host "INSTALLED 0.1.46: stream combat test. Backup: $backup"
    Write-Host 'Every other installed troop asset, audio pack, icon and config verified unchanged. Game not launched.'
}
catch {
    $reason = $_
    if ($changed) {
        foreach ($name in $changedPaths) { Copy-Item -LiteralPath (Join-Path $backup $name) -Destination (Join-Path $paths.Target $name) -Force }
        Copy-Item -LiteralPath (Join-Path $backup 'installed.json') -Destination $RecordPath -Force
    }
    throw "Scoped runtime update restored: $reason"
}
