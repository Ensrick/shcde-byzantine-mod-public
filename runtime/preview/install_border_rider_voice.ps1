# Install the Border Rider bank and a preview DLL based on the verified installed source.
[CmdletBinding()]
param([string]$GamePath, [Parameter(Mandatory=$true)][string]$SourceSnapshot, [switch]$DryRun)
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'common.ps1')
if (-not $GamePath) { $GamePath = $DefaultGamePath }
$paths = Get-PreviewPaths $GamePath
Assert-GameClosed
$repo = Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
$record = Read-Record
if (-not $record.installed -or $record.game -ine $paths.Game) { throw 'Installed preview receipt does not match this game.' }
$receiptHash = Get-Sha $RecordPath
$baseline = Join-Path $SourceSnapshot 'baseline.dll'
$baselineHash = Get-Sha $baseline
$dllEntry = @($record.files | Where-Object { $_.path -ceq 'ByzantinePreview.dll' })
if ($dllEntry.Count -ne 1 -or $dllEntry[0].sha256 -ine $baselineHash -or
    (Get-Sha (Join-Path $paths.Target 'ByzantinePreview.dll')) -ine $baselineHash) {
    throw 'The installed preview changed since its source was reproduced; refresh the baseline first.'
}
# Only these three existing sources may differ from the source that reproduced baseline.dll.
$changed = @('BorderRiderPlacement.cs', 'ByzantineVoiceBridge.cs', 'HopliteAudioRuntime.cs')
foreach ($entry in (Get-Content -LiteralPath (Join-Path $SourceSnapshot 'baseline.json') -Raw | ConvertFrom-Json)) {
    if ([IO.Path]::GetFileName($entry.Path) -notin $changed -and (Get-Sha $entry.Path) -ine $entry.Hash) {
        throw "Unrelated preview source changed: $($entry.Path)"
    }
}
$pack = Join-Path $PSScriptRoot 'out\audio\BorderRiderVoices.dat'
$manifest = Get-Content -LiteralPath ([IO.Path]::ChangeExtension($pack, '.json')) -Raw | ConvertFrom-Json
if ([int]$manifest.clips -ne 20 -or @($manifest.entries).Count -ne 20 -or
    (Get-Sha $pack) -ine $manifest.containerSHA256) { throw 'Border Rider bank must match its verified 20-clip manifest.' }
$checks = Join-Path $PSScriptRoot 'checks\bin\Release\net9.0\PreviewChecks.dll'
$checked = Invoke-Native 'dotnet' @($checks, $paths.Game, $PSScriptRoot)
[IO.File]::WriteAllText((Join-Path $SourceSnapshot 'source-checks.log'), $checked.Output, $Utf8NoBom)
if ($checked.ExitCode -ne 0 -or $checked.Output -notmatch 'ALL CHECKS PASSED') { throw $checked.Output }
$plan = @(
    @{ Name='ByzantinePreview.dll'; Source=(Join-Path $PSScriptRoot 'bin\Release\net481\ByzantinePreview.dll') },
    @{ Name='BorderRiderVoices.dat'; Source=$pack }
)
foreach ($item in $plan) { $item.Sha = Get-Sha $item.Source }
$sourceHashes = @((Get-ChildItem -LiteralPath (Join-Path $PSScriptRoot 'src') -File -Filter '*.cs') |
    ForEach-Object { [ordered]@{path=$_.FullName.Substring($repo.Length+1);sha256=(Get-Sha $_.FullName)} })
if ($DryRun) { $plan | ForEach-Object { Write-Host "Would install $($_.Name), SHA-256 $($_.Sha)" }; return }
function Get-RetainedFiles {
    @((Get-ChildItem -LiteralPath $paths.Target -Recurse -File -Force | Where-Object {
        $_.FullName -notin @($plan | ForEach-Object { Join-Path $paths.Target $_.Name })
    }) | ForEach-Object { $_.FullName.Substring($paths.Target.Length + 1) + '|' + (Get-Sha $_.FullName) } | Sort-Object)
}
$others = Get-OthersFingerprint $paths
$retained = Get-RetainedFiles
$configHash = Get-Sha $paths.ConfigFile
$backup = New-BackupFolder 'border-rider-voice'
Copy-Item -LiteralPath $RecordPath -Destination (Join-Path $backup 'installed.json')
foreach ($item in $plan) {
    $target = Join-Path $paths.Target $item.Name
    $item.Existed = Test-Path -LiteralPath $target
    if ($item.Existed) { Copy-Item -LiteralPath $target -Destination (Join-Path $backup $item.Name) }
}
try {
    Assert-GameClosed
    if ((Get-Sha $RecordPath) -ine $receiptHash -or (Get-Sha $paths.ConfigFile) -ine $configHash) { throw 'Receipt/config changed during preflight.' }
    foreach ($item in $plan) {
        if ((Get-Sha $item.Source) -ine $item.Sha) { throw 'Candidate changed during preflight.' }
        $target = Join-Path $paths.Target $item.Name
        Copy-Item -LiteralPath $item.Source -Destination $target -Force
        if ((Get-Sha $target) -ine $item.Sha) { throw "Installed checksum differs: $($item.Name)" }
    }
    $installed = Invoke-Native 'dotnet' @($checks, $paths.Game, $PSScriptRoot, (Join-Path $paths.Target 'units'), 'installed')
    [IO.File]::WriteAllText((Join-Path $SourceSnapshot 'installed-checks.log'), $installed.Output, $Utf8NoBom)
    if ($installed.ExitCode -ne 0 -or $installed.Output -notmatch 'ALL CHECKS PASSED') { throw $installed.Output }
    if (@(Compare-Fingerprint $others (Get-OthersFingerprint $paths)).Count -or
        @(Compare-Object $retained (Get-RetainedFiles) -CaseSensitive).Count -or
        (Get-Sha $paths.ConfigFile) -ine $configHash) { throw 'Protected art/audio/plugin/config changed.' }
    foreach ($item in $plan) {
        $entry = [pscustomobject]@{path=$item.Name;sha256=$item.Sha;bytes=(Get-Item -LiteralPath (Join-Path $paths.Target $item.Name)).Length}
        $record.files = @($record.files | Where-Object { $_.path -ine $item.Name }) + $entry
    }
    $receipt = [ordered]@{ schema='border_rider_voice_install/1'; at=[DateTimeOffset]::Now.ToString('o');
        backup=$backup; game=$paths.Game; baselineDllSHA256=$baselineHash; baselineReproduced=$true;
        clips=20; files=@($plan | ForEach-Object { @{path=$_.Name;sha256=$_.Sha} }); previewSourceHashes=$sourceHashes;
        sourceChecks='ALL CHECKS PASSED'; installedChecks='ALL CHECKS PASSED'; retainedPluginFiles=$retained.Count;
        otherPluginConfigFiles=$others.Count; spritesChanged=$false; configChanged=$false;
        gameLaunched=$false; livePlaybackVerified=$false }
    $record.installedAt = $receipt.at
    $record | Add-Member -NotePropertyName runtimeDllSha256 -NotePropertyValue $plan[0].Sha -Force
    $record | Add-Member -NotePropertyName borderRiderVoiceUpdate -NotePropertyValue $receipt -Force
    [IO.File]::WriteAllText($RecordPath, ($record | ConvertTo-Json -Depth 32), $Utf8NoBom)
    Write-Json (Join-Path $PSScriptRoot 'border_rider_voice_install.json') $receipt
    Write-Host "Installed Border Rider's 20 recordings. Backup: $backup. Game not started."
} catch {
    foreach ($item in $plan) {
        $target = Join-Path $paths.Target $item.Name
        if ($item.Existed) { Copy-Item -LiteralPath (Join-Path $backup $item.Name) -Destination $target -Force }
        elseif (Test-Path -LiteralPath $target) { Remove-Item -LiteralPath $target }
    }
    Copy-Item -LiteralPath (Join-Path $backup 'installed.json') -Destination $RecordPath -Force
    throw
}

