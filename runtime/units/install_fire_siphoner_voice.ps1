# Install only the committed units DLL, metadata and FireSiphoner voice bank. Never starts the game.
[CmdletBinding()]
param([string]$GamePath, [switch]$DryRun)
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'common.ps1')
if (-not $GamePath) { $GamePath = $DefaultGamePath }
$paths = Get-UnitsPaths $GamePath
if (-not $DryRun) { Assert-GameClosed }
if (-not (Test-Path -LiteralPath $paths.Target)) { throw 'Install ByzantineUnits before its FireSiphoner voice update.' }
$repo = Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
$head = Invoke-Native 'git' @('-C', $repo, 'rev-parse', 'HEAD')
if ($head.ExitCode -ne 0) { throw $head.Output }
$commit = $head.Output.Trim()
$run = Join-Path ([IO.Path]::GetTempPath()) ('fire_siphoner-voice-' + $commit.Substring(0,10) + '-' + (Get-Date -Format 'yyyyMMdd-HHmmss'))
$source = Join-Path $run 'src'
New-Item -ItemType Directory -Path $source | Out-Null
$archive = Invoke-Native 'git' @('-C', $repo, 'archive', '--format=tar', '-o', (Join-Path $run 'src.tar'), $commit,
    '--', 'runtime/units', 'runtime/shared', 'runtime/preview/src', 'art/icon_bearer/audio', 'art/vanguard/audio', 'art/sentinel/audio', 'art/varangian/audio', 'art/fire_siphoner/audio',
    'art/cataphract/lamellar/check_gold_atlases.py', 'art/cataphract/lamellar/recolor_lamellar.py',
    'art/cataphract/lamellar/render_lamellar_masks.py', 'art/cataphract/lamellar/material_mask.py')
if ($archive.ExitCode -ne 0) { throw $archive.Output }
$untar = Invoke-Native 'tar.exe' @('-xf', (Join-Path $run 'src.tar'), '-C', $source)
if ($untar.ExitCode -ne 0) { throw $untar.Output }
[IO.File]::WriteAllText((Join-Path $source 'Directory.Build.props'), @'
<Project><PropertyGroup><PathMap>$(MSBuildThisFileDirectory)=/_/</PathMap><DebugType>none</DebugType><DebugSymbols>false</DebugSymbols></PropertyGroup></Project>
'@, $Utf8NoBom)
$unitsSource = Join-Path $source 'runtime\units'
$artRoot = Join-Path $repo 'runtime\preview\out'
$pack = Join-Path $artRoot 'audio\FireSiphonerVoices.dat'
$manifest = Get-Content -LiteralPath ([IO.Path]::ChangeExtension($pack, '.json')) -Raw | ConvertFrom-Json
if ([int]$manifest.clips -ne 19 -or @($manifest.entries).Count -ne 19 -or
    (Get-Sha $pack) -ine $manifest.containerSHA256) { throw 'FireSiphoner bank must match its verified 19-clip manifest.' }
$previewDll = Join-Path $paths.Plugins 'ByzantinePreview\ByzantinePreview.dll'
if (-not (Test-Path -LiteralPath $previewDll) -or
    -not [Text.Encoding]::GetEncoding(28591).GetString([IO.File]::ReadAllBytes($previewDll)).Contains('ByzantineVoiceBridge')) {
    throw 'The installed preview plugin must contain the shared voice bridge.'
}
foreach ($project in @((Join-Path $unitsSource 'ByzantineUnits.csproj'), (Join-Path $unitsSource 'checks\UnitsChecks.csproj'))) {
    $build = Invoke-Native 'dotnet' @('build', $project, '-c', 'Release', '-nologo', '--no-incremental', "-p:GameDir=$($paths.Game)")
    if ($build.ExitCode -ne 0 -or $build.Output -notmatch '(?m)^\s*0 Warning\(s\)') { throw $build.Output }
}
$checks = Join-Path $unitsSource 'checks\bin\Release\net9.0\UnitsChecks.dll'
$checked = Invoke-Native 'dotnet' @($checks, $paths.Game, $unitsSource, $artRoot, 'source')
[IO.File]::WriteAllText((Join-Path $run 'source-checks.log'), $checked.Output, $Utf8NoBom)
if ($checked.ExitCode -ne 0 -or $checked.Output -notmatch 'ALL CHECKS PASSED') { throw $checked.Output }
$plan = @(
    @{ Name='ByzantineUnits.dll'; Source=(Join-Path $unitsSource 'bin\Release\net481\ByzantineUnits.dll') },
    @{ Name='info.json'; Source=(Join-Path $unitsSource 'info.json') },
    @{ Name='FireSiphonerVoices.dat'; Source=$pack }
)
foreach ($item in $plan) { $item.Sha = Get-Sha $item.Source }
$recordBefore = Read-Record
$recordHash = Get-Sha $RecordPath
if (-not $recordBefore.installed -or $recordBefore.game -ine $paths.Game) { throw 'Installed units receipt does not match this game.' }
foreach ($item in $plan) {
    $existing = @($recordBefore.files | Where-Object { $_.path -ceq $item.Name })
    if ($item.Name -eq "FireSiphonerVoices.dat" -and $existing.Count -eq 0 -and
        -not (Test-Path -LiteralPath (Join-Path $paths.Target $item.Name))) { continue }
    if ($existing.Count -ne 1 -or (Get-Sha (Join-Path $paths.Target $item.Name)) -ine $existing[0].sha256) {
        throw "Installed $($item.Name) differs from its receipt; preserve the current deployment before replacing it."
    }
}
if ($DryRun) { $plan | ForEach-Object { Write-Host "Would install $($_.Name), SHA-256 $($_.Sha)" }; return }

# Protect every file in the units plugin except the three named targets, plus other plugins/config.
function Get-RetainedFiles {
    @((Get-ChildItem -LiteralPath $paths.Target -Recurse -File -Force | Where-Object {
        $_.FullName -notin @($plan | ForEach-Object { Join-Path $paths.Target $_.Name })
    }) | ForEach-Object { $_.FullName.Substring($paths.Target.Length + 1) + '|' + (Get-Sha $_.FullName) } | Sort-Object)
}
Assert-GameClosed
$others = Get-OthersFingerprint $paths
$retained = Get-RetainedFiles
$configHash = Get-Sha $paths.ConfigFile
$backup = New-BackupFolder 'fire_siphoner-voice'
Copy-Item -LiteralPath $RecordPath -Destination (Join-Path $backup 'installed.json')
foreach ($item in $plan) {
    $target = Join-Path $paths.Target $item.Name
    $item.Existed = Test-Path -LiteralPath $target
    if ($item.Existed) { Copy-Item -LiteralPath $target -Destination (Join-Path $backup $item.Name) }
}
try {
    Assert-GameClosed
    if ((Get-Sha $RecordPath) -ine $recordHash) { throw 'Installed receipt changed during preflight.' }
    foreach ($item in $plan) {
        $target = Join-Path $paths.Target $item.Name
        Copy-Item -LiteralPath $item.Source -Destination $target -Force
        if ((Get-Sha $target) -cne $item.Sha) { throw "Installed checksum differs: $($item.Name)" }
    }
    $installed = Invoke-Native 'dotnet' @($checks, $paths.Game, $unitsSource, (Join-Path $paths.Target 'units'), 'installed')
    [IO.File]::WriteAllText((Join-Path $run 'installed-checks.log'), $installed.Output, $Utf8NoBom)
    if ($installed.ExitCode -ne 0 -or $installed.Output -notmatch 'ALL CHECKS PASSED') { throw $installed.Output }
    if (@(Compare-Fingerprint $others (Get-OthersFingerprint $paths)).Count -gt 0 -or
        @(Compare-Object $retained (Get-RetainedFiles) -CaseSensitive).Count -gt 0 -or
        (Get-Sha $paths.ConfigFile) -ine $configHash) { throw 'A protected plugin/config/art file changed.' }
    $record = Read-Record
    $record.version = (Get-Content -LiteralPath (Join-Path $paths.Target 'info.json') -Raw | ConvertFrom-Json).Version
    foreach ($item in $plan) {
        $entry = [pscustomobject]@{ path=$item.Name; sha256=$item.Sha; bytes=(Get-Item -LiteralPath (Join-Path $paths.Target $item.Name)).Length }
        $record.files = @($record.files | Where-Object { $_.path -ine $item.Name }) + $entry
    }
    $receipt = [ordered]@{ schema='fire_siphoner_voice_install/1'; at=[DateTimeOffset]::Now.ToString('o'); sourceCommit=$commit;
        game=$paths.Game; backup=$backup; buildFolder=$run; clips=19; files=@($plan | ForEach-Object { @{path=$_.Name; sha256=$_.Sha} });
        retainedPluginFiles=$retained.Count; otherPluginConfigFiles=$others.Count; sourceChecks='ALL CHECKS PASSED';
        installedChecks='ALL CHECKS PASSED'; spritesChanged=$false; gameLaunched=$false; livePlaybackVerified=$false }
    $record | Add-Member -NotePropertyName fireSiphonerVoiceUpdate -NotePropertyValue $receipt -Force
    [IO.File]::WriteAllText($RecordPath, ($record | ConvertTo-Json -Depth 32), $Utf8NoBom)
    Write-Json (Join-Path $PSScriptRoot 'fire_siphoner_voice_install.json') $receipt
    Write-Host "Installed FireSiphoner's 19 recordings and units runtime $($record.version). Backup: $backup"
} catch {
    foreach ($item in $plan) {
        $target = Join-Path $paths.Target $item.Name
        if ($item.Existed) { Copy-Item -LiteralPath (Join-Path $backup $item.Name) -Destination $target -Force }
        elseif (Test-Path -LiteralPath $target) { Remove-Item -LiteralPath $target }
    }
    Copy-Item -LiteralPath (Join-Path $backup 'installed.json') -Destination $RecordPath -Force
    throw
}




