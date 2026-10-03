<# DLL-only audio update from the isolated, installed-source candidate. Never starts the game. #>
[CmdletBinding()]
param([string]$GamePath, [ValidateSet(3,4)][int]$Revision = 4, [switch]$DryRun)
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'common.ps1')
if (-not $GamePath) { $GamePath = $DefaultGamePath }
$paths = Get-PreviewPaths $GamePath
Assert-GameClosed
$out = Join-Path $PSScriptRoot "out/spear_audio_r$Revision"
$proof = Get-Content -LiteralPath (Join-Path $out 'validation.json') -Raw | ConvertFrom-Json
$candidate = Join-Path $out 'runtime_snapshot/runtime/preview/bin/Release/net481/ByzantinePreview.dll'
$target = Join-Path $paths.Target 'ByzantinePreview.dll'
$record = Read-Record
$recordHash = Get-Sha $RecordPath
if (-not $record.installed -or $record.schema -cne 'byzantine_preview_installed/1' -or $record.game -ine $paths.Game) { throw 'Preview receipt/game mismatch.' }
$entry = @($record.files | Where-Object { $_.path -ceq 'ByzantinePreview.dll' })
if ($entry.Count -ne 1 -or $entry[0].sha256 -ine $proof.baselineDllSha256 -or (Get-Sha $target) -ine $proof.baselineDllSha256) { throw 'Installed DLL changed since the audio baseline was verified.' }
$expectedProtected = if ($Revision -eq 4) { 44 } else { 39 }
$expectedMethods = if ($Revision -eq 4) { 556 } else { 515 }
if ($proof.protectedSourceFiles -ne $expectedProtected -or $proof.baselineMethodsVerified -ne $expectedMethods -or
    $proof.checks -cne 'ALL CHECKS PASSED' -or (Get-Sha $candidate) -ine $proof.candidateDllSha256 -or
    (Get-Sha (Join-Path $out 'preview-checks.log')) -ine $proof.previewChecksSha256) { throw 'Audio candidate validation mismatch.' }
foreach ($source in $proof.candidateSources.PSObject.Properties) {
    if ((Get-Sha (Join-Path $out ('runtime_snapshot/runtime/preview/src/' + $source.Name))) -ine $source.Value) { throw "Candidate source drift: $($source.Name)" }
}
if ((Get-Sha (Join-Path $paths.Target 'SpearAudio/SpearImpacts.dat')) -ine $proof.spearBankSha256) { throw 'Installed spear bank differs.' }
# SHA256 includes every retained plugin/config file, including all preview sprites and voice banks.
function Get-ProtectedInventory {
    @((Get-ChildItem -LiteralPath $paths.Plugins,$paths.Config -Recurse -File -Force | Where-Object {
        $_.FullName -ine $target
    } | Sort-Object FullName) | ForEach-Object { $_.FullName + '|' + $_.Length + '|' + (Get-Sha $_.FullName) })
}
$retained = Get-ProtectedInventory
$candidateHash = Get-Sha $candidate
Write-Host "Preflight passed: DLL-only spear audio update; $($retained.Count) retained plugin/config files fingerprinted."
if ($DryRun) { Write-Host 'Dry run: no installed files changed.'; return }
Assert-GameClosed
if ((Get-Sha $RecordPath) -cne $recordHash -or (Get-Sha $target) -ine $proof.baselineDllSha256) { throw 'Deployment changed during preflight.' }
$backup = New-BackupFolder "spear-audio-r$Revision"
Copy-Item -LiteralPath $target -Destination (Join-Path $backup 'ByzantinePreview.dll')
Copy-Item -LiteralPath $RecordPath -Destination (Join-Path $backup 'installed.json')
$started = $false
try {
    if ((Get-Sha $candidate) -cne $candidateHash) { throw 'Candidate changed during preflight.' }
    $started = $true
    Copy-Item -LiteralPath $candidate -Destination $target -Force
    if ((Get-Sha $target) -cne $candidateHash -or @(Compare-Object $retained (Get-ProtectedInventory) -CaseSensitive).Count) { throw 'Installed DLL or retained files mismatch.' }
    $entry[0].sha256 = $candidateHash
    $entry[0].bytes = (Get-Item -LiteralPath $target).Length
    $update = [ordered]@{
        schema='spear_audio_install/1'; at=[DateTimeOffset]::Now.ToString('o'); backup=$backup
        baselineDllSha256=$proof.baselineDllSha256; dllSha256=$candidateHash
        protectedSourceFiles=$expectedProtected; baselineMethodsVerified=$expectedMethods; retainedPluginConfigFiles=$retained.Count
        customImpacts=16; sourceRecordings=6; nativeSpearDeathClips=16
        killMix='two spear / one native Pikeman per shuffled group of three eligible exact-Hoplite kill cues'
        impactShuffle='shared across rendered contacts; selection after visibility, volume and free-channel checks'
        impactCadence=$(if ($Revision -eq 4) { 'first contact plays; then skip/play alternately per attacker; includes reviewed visual overhead contacts; map unload resets cadence' } else { 'every eligible contact' })
        validation=$proof.checks; gameLaunched=$false; liveListeningVerified=$false
        spritesChanged=$false; voicesChanged=$false; configChanged=$false; spearBankChanged=$false
    }
    $record.installedAt=$update.at
    $record | Add-Member -NotePropertyName runtimeDllSha256 -NotePropertyValue $candidateHash -Force
    $record | Add-Member -NotePropertyName "spearAudioR$Revision" -NotePropertyValue $update -Force
    [IO.File]::WriteAllText($RecordPath, ($record | ConvertTo-Json -Depth 32), $Utf8NoBom)
    Write-Json (Join-Path $PSScriptRoot 'spear_audio_install.json') $update
    Write-Host "Installed spear audio update. Rollback DLL and receipt: $backup. Restart game for the update."
} catch {
    if ($started) {
        Copy-Item -LiteralPath (Join-Path $backup 'ByzantinePreview.dll') -Destination $target -Force
        Copy-Item -LiteralPath (Join-Path $backup 'installed.json') -Destination $RecordPath -Force
    }
    throw
}
