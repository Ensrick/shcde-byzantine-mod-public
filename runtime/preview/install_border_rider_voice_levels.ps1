# Replace only the Border Rider voice DAT; preserve the installed runtime, art and config.
[CmdletBinding()]
param([string]$GamePath, [switch]$DryRun)
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'common.ps1')
if (-not $GamePath) { $GamePath = $DefaultGamePath }
$paths = Get-PreviewPaths $GamePath
$record = Read-Record
if (-not $record.installed -or $record.game -ine $paths.Game) { throw 'Preview installation receipt does not match this game.' }
$receiptHash = Get-Sha $RecordPath
$pack = Join-Path $PSScriptRoot 'out\audio\BorderRiderVoices.dat'
$target = Join-Path $paths.Target 'BorderRiderVoices.dat'
$manifest = Get-Content -LiteralPath ([IO.Path]::ChangeExtension($pack, '.json')) -Raw | ConvertFrom-Json
$candidateHash = Get-Sha $pack
if ([int]$manifest.clips -ne 20 -or @($manifest.entries).Count -ne 20 -or
    $candidateHash -ine $manifest.containerSHA256) { throw 'Candidate must match its verified 20-clip manifest.' }
$entry = @($record.files | Where-Object { $_.path -ceq 'BorderRiderVoices.dat' })
if ($entry.Count -ne 1 -or (Get-Sha $target) -ine $entry[0].sha256) { throw 'Installed Border Rider pack differs from its receipt.' }
$checks = Join-Path $PSScriptRoot 'checks\bin\Release\net9.0\PreviewChecks.dll'
$checked = Invoke-Native 'dotnet' @($checks, '--border-voice-only', $paths.Game, $PSScriptRoot,
    (Join-Path $PSScriptRoot 'out'), 'source')
if ($checked.ExitCode -ne 0 -or $checked.Output -notmatch 'ALL CHECKS PASSED') { throw $checked.Output }
if ($DryRun) {
    Write-Host "Would replace BorderRiderVoices.dat only: $($manifest.gainDB) dB gain, $($manifest.samplePeakCeilingDBFS) dBFS sample-peak ceiling."
    Write-Host "Source checks passed; SHA-256 $candidateHash. No running-game files touched."
    return
}
Assert-GameClosed
function Get-RetainedFiles {
    @((Get-ChildItem -LiteralPath $paths.Target -Recurse -File -Force | Where-Object { $_.FullName -ine $target }) |
        ForEach-Object { $_.FullName.Substring($paths.Target.Length+1) + '|' + (Get-Sha $_.FullName) } | Sort-Object)
}
$others = Get-OthersFingerprint $paths
$retained = Get-RetainedFiles
$configHash = Get-Sha $paths.ConfigFile
$oldPackHash = Get-Sha $target
$runtimeHash = Get-Sha (Join-Path $paths.Target 'ByzantinePreview.dll')
$backup = New-BackupFolder 'border-rider-voice-levels'
Copy-Item -LiteralPath $target -Destination (Join-Path $backup 'BorderRiderVoices.dat')
Copy-Item -LiteralPath $RecordPath -Destination (Join-Path $backup 'installed.json')
$copied = $false
try {
    Assert-GameClosed
    if ((Get-Sha $RecordPath) -ine $receiptHash -or (Get-Sha $target) -ine $oldPackHash -or
        (Get-Sha $paths.ConfigFile) -ine $configHash -or (Get-Sha $pack) -ine $candidateHash) {
        throw 'A candidate or installed file changed during preflight.'
    }
    Copy-Item -LiteralPath $pack -Destination $target -Force
    $copied = $true
    if ((Get-Sha $target) -ine $candidateHash) { throw 'Installed bank hash differs.' }
    $installed = Invoke-Native 'dotnet' @($checks, '--border-voice-only', $paths.Game, $PSScriptRoot,
        (Join-Path $paths.Target 'units'), 'installed')
    [IO.File]::WriteAllText((Join-Path $backup 'installed-checks.log'), $installed.Output, $Utf8NoBom)
    if ($installed.ExitCode -ne 0 -or $installed.Output -notmatch 'ALL CHECKS PASSED') { throw $installed.Output }
    if (@(Compare-Fingerprint $others (Get-OthersFingerprint $paths)).Count -or
        @(Compare-Object $retained (Get-RetainedFiles) -CaseSensitive).Count -or
        (Get-Sha $paths.ConfigFile) -ine $configHash) { throw 'A protected runtime/art/audio/config file changed.' }
    $entry[0].sha256 = $candidateHash
    $entry[0].bytes = (Get-Item -LiteralPath $target).Length
    $repo = Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
    $commit = Invoke-Native 'git' @('-C', $repo, 'rev-parse', 'HEAD')
    $receipt = [ordered]@{ schema='border_rider_voice_level_install/1'; at=[DateTimeOffset]::Now.ToString('o');
        sourceCommit=$commit.Output.Trim(); game=$paths.Game; backup=$backup; clips=20;
        oldPackSHA256=$oldPackHash; packSHA256=$candidateHash; gainDB=$manifest.gainDB;
        samplePeakCeilingDBFS=$manifest.samplePeakCeilingDBFS; runtimeDLLSHA256=$runtimeHash;
        sourceChecks='ALL CHECKS PASSED'; installedChecks='ALL CHECKS PASSED';
        retainedPreviewFiles=$retained.Count; otherPluginConfigFiles=$others.Count;
        runtimeChanged=$false; spritesChanged=$false; configChanged=$false; gameLaunched=$false; livePlaybackVerified=$false }
    $record | Add-Member -NotePropertyName borderRiderVoiceLevelUpdate -NotePropertyValue $receipt -Force
    $record.installedAt = $receipt.at
    [IO.File]::WriteAllText($RecordPath, ($record | ConvertTo-Json -Depth 32), $Utf8NoBom)
    Write-Json (Join-Path $PSScriptRoot 'border_rider_voice_level_install.json') $receipt
    Write-Host "Installed louder Border Rider recordings only. Previous pack backed up at $backup."
} catch {
    if ($copied) {
        Copy-Item -LiteralPath (Join-Path $backup 'BorderRiderVoices.dat') -Destination $target -Force
        Copy-Item -LiteralPath (Join-Path $backup 'installed.json') -Destination $RecordPath -Force
    }
    throw
}

