# Replace six voice banks only; preserve both installed DLLs, art, armor/combat SFX and settings.
[CmdletBinding()]
param([string]$GamePath, [switch]$DryRun)
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'preview\common.ps1')
if (-not $GamePath) { $GamePath = $DefaultGamePath }
$paths = Get-PreviewPaths $GamePath
$repo = Split-Path $PSScriptRoot -Parent
$out = Join-Path $PSScriptRoot 'preview\out'
$records = @{}
$recordPaths = @{}
$recordHashes = @{}
foreach ($plugin in @('ByzantinePreview', 'ByzantineUnits')) {
    $folder = if ($plugin -eq 'ByzantinePreview') { 'preview' } else { 'units' }
    $recordPaths[$plugin] = Join-Path $PSScriptRoot "$folder\installed.json"
    $records[$plugin] = Get-Content -LiteralPath $recordPaths[$plugin] -Raw | ConvertFrom-Json
    $recordHashes[$plugin] = Get-Sha $recordPaths[$plugin]
    if (-not $records[$plugin].installed -or $records[$plugin].game -ine $paths.Game) {
        throw "Installed $plugin receipt does not match this game."
    }
}
$plan = @()
foreach ($name in @('Hoplite', 'BorderRider', 'Sentinel', 'Vanguard', 'Varangian', 'IconBearer')) {
    $plugin = if ($name -in @('Hoplite', 'BorderRider')) { 'ByzantinePreview' } else { 'ByzantineUnits' }
    $file = $name + 'Voices.dat'
    $source = Join-Path $out "audio\$file"
    if ($name -eq 'Hoplite') { $file = 'HopliteAudio\HopliteVoices.dat' }
    $target = Join-Path $paths.Plugins "$plugin\$file"
    $manifest = Get-Content -LiteralPath ([IO.Path]::ChangeExtension($source, '.json')) -Raw | ConvertFrom-Json
    $sha = Get-Sha $source
    if ($sha -ine $manifest.containerSHA256 -or [int]$manifest.clips -ne @($manifest.entries).Count) {
        throw "Candidate $file differs from its manifest."
    }
    $existing = @($records[$plugin].files | Where-Object { $_.path -ceq $file })
    $old = Get-Sha $target
    if ($existing.Count -ne 1 -or $old -ine $existing[0].sha256) {
        throw "Installed $file differs from its receipt."
    }
    $plan += [pscustomobject]@{ Name=$name; File=$file; Plugin=$plugin; Source=$source;
        Target=$target; Sha=$sha; OldSha=$old; Clips=[int]$manifest.clips }
}
if (($plan | Measure-Object -Property Clips -Sum).Sum -ne 140) { throw 'Expected all 140 voice clips.' }
$previewChecks = Join-Path $PSScriptRoot 'preview\checks\bin\Release\net9.0\PreviewChecks.dll'
$unitsChecks = Join-Path $PSScriptRoot 'units\checks\bin\Release\net9.0\UnitsChecks.dll'
function Check-Voices([string]$layout) {
    foreach ($check in @(
        @{ DLL=$previewChecks; Source=(Join-Path $PSScriptRoot 'preview'); Plugin='ByzantinePreview' },
        @{ DLL=$unitsChecks; Source=(Join-Path $PSScriptRoot 'units'); Plugin='ByzantineUnits' }
    )) {
        $art = if ($layout -eq 'source') { $out } else { Join-Path $paths.Plugins "$($check.Plugin)\units" }
        $result = Invoke-Native 'dotnet' @($check.DLL, '--voices-only', $paths.Game, $check.Source, $art, $layout)
        if ($result.ExitCode -ne 0 -or $result.Output -notmatch 'ALL CHECKS PASSED') { throw $result.Output }
        if ($script:backup) {
            [IO.File]::WriteAllText((Join-Path $script:backup "$($check.Plugin)-$layout-checks.log"), $result.Output, $Utf8NoBom)
        }
    }
    $verifyArgs = @('-3.13', '-B', (Join-Path $repo 'art\voices\master_roster.py'), '--verify')
    if ($layout -eq 'installed') { $verifyArgs += @('--installed-game', $paths.Game) }
    $verified = Invoke-Native 'py' $verifyArgs
    if ($verified.ExitCode -ne 0 -or $verified.Output -notmatch 'ALL 140 VOICE CLIPS VERIFIED') { throw $verified.Output }
    if ($script:backup) { [IO.File]::WriteAllText((Join-Path $script:backup "$layout-pcm-checks.log"), $verified.Output, $Utf8NoBom) }
}
Check-Voices 'source'
if ($DryRun) {
    $plan | ForEach-Object { Write-Host "Would replace $($_.Plugin)/$($_.File): $($_.Clips) verified clips, SHA $($_.Sha)" }
    return
}
Assert-GameClosed
function Get-ProtectedFiles {
    $allFiles = foreach ($dir in @($paths.Plugins, $paths.Config)) {
        Get-ChildItem -LiteralPath $dir -Recurse -File -Force | Where-Object { $_.FullName -notin $plan.Target }
    }
    @($allFiles | ForEach-Object { $_.FullName + '|' + (Get-Sha $_.FullName) } | Sort-Object)
}
$protected = Get-ProtectedFiles
$script:backup = Join-Path $PSScriptRoot ('voice_backups\' + (Get-Date -Format 'yyyyMMdd-HHmmss') + '-roster-levels')
if (Test-Path -LiteralPath $backup) { throw 'Backup folder already exists.' }
New-Item -ItemType Directory -Path $backup | Out-Null
foreach ($plugin in $recordPaths.Keys) {
    New-Item -ItemType Directory -Path (Join-Path $backup $plugin) | Out-Null
    Copy-Item -LiteralPath $recordPaths[$plugin] -Destination (Join-Path $backup "$plugin\installed.json")
}
foreach ($item in $plan) {
    $saved = Join-Path $backup "$($item.Plugin)\$($item.File)"
    New-Item -ItemType Directory -Path (Split-Path $saved -Parent) -Force | Out-Null
    Copy-Item -LiteralPath $item.Target -Destination $saved
}
$copied = $false
try {
    Assert-GameClosed
    foreach ($plugin in $recordPaths.Keys) {
        if ((Get-Sha $recordPaths[$plugin]) -ine $recordHashes[$plugin]) { throw 'Installed receipt changed during preflight.' }
    }
    foreach ($item in $plan) {
        if ((Get-Sha $item.Target) -ine $item.OldSha -or (Get-Sha $item.Source) -ine $item.Sha) { throw 'Bank changed during preflight.' }
    }
    $copied = $true
    foreach ($item in $plan) {
        Copy-Item -LiteralPath $item.Source -Destination $item.Target -Force
        if ((Get-Sha $item.Target) -ine $item.Sha) { throw 'Installed bank checksum differs.' }
    }
    Check-Voices 'installed'
    if (@(Compare-Object $protected (Get-ProtectedFiles) -CaseSensitive).Count) { throw 'A protected runtime/art/SFX/config file changed.' }
    $head = Invoke-Native 'git' @('-C', $repo, 'rev-parse', 'HEAD')
    $receipt = [ordered]@{ schema='voice_roster_level_install/1'; at=[DateTimeOffset]::Now.ToString('o');
        sourceCommit=$head.Output.Trim(); game=$paths.Game; backup=$backup; clips=140;
        targetMedianLUFS=-14.0; truePeakCeilingDBTP=-1.0;
        files=@($plan | ForEach-Object { @{plugin=$_.Plugin; path=$_.File; sha256=$_.Sha; previousSHA256=$_.OldSha; clips=$_.Clips} });
        protectedFiles=$protected.Count; sourceChecks='ALL CHECKS PASSED'; installedChecks='ALL CHECKS PASSED';
        decodedPcmChecks='ALL 140 VOICE CLIPS VERIFIED'; runtimeChanged=$false; spritesChanged=$false;
        armorSfxChanged=$false; configChanged=$false; gameLaunched=$false; livePlaybackVerified=$false }
    foreach ($item in $plan) {
        $entry = @($records[$item.Plugin].files | Where-Object { $_.path -ceq $item.File })[0]
        $entry.sha256 = $item.Sha
        $entry.bytes = (Get-Item -LiteralPath $item.Target).Length
    }
    foreach ($plugin in $records.Keys) {
        $records[$plugin] | Add-Member -NotePropertyName voiceRosterLevelUpdate -NotePropertyValue $receipt -Force
        $records[$plugin].installedAt = $receipt.at
        [IO.File]::WriteAllText($recordPaths[$plugin], ($records[$plugin] | ConvertTo-Json -Depth 32), $Utf8NoBom)
    }
    Write-Json (Join-Path $PSScriptRoot 'voice_roster_level_install.json') $receipt
    Write-Host "Installed all 140 mastered voice clips. Six banks only; backup: $backup"
} catch {
    if ($copied) {
        foreach ($item in $plan) { Copy-Item -LiteralPath (Join-Path $backup "$($item.Plugin)\$($item.File)") -Destination $item.Target -Force }
        foreach ($plugin in $recordPaths.Keys) { Copy-Item -LiteralPath (Join-Path $backup "$plugin\installed.json") -Destination $recordPaths[$plugin] -Force }
    }
    throw
}
