<#
Private fixture for the Hoplite 32-to-256 rest+DLL upgrade and 256-to-256 DLL-only
refresh. No real game file is written. The optional fake 32-slot old rest points to
the existing front-facing sprites solely to exercise packaging.
#>
[CmdletBinding()]
param()
$ErrorActionPreference = 'Stop'
$preview = Split-Path $PSScriptRoot -Parent
. (Join-Path $preview 'common.ps1')
$real = Get-PreviewPaths $DefaultGamePath
$realReceipt = Read-Record
$root = [IO.Path]::GetFullPath((Join-Path $preview 'out\rest-runtime-installer-test'))
$out = [IO.Path]::GetFullPath((Join-Path $preview 'out'))
if (-not $root.StartsWith($out + '\', [StringComparison]::OrdinalIgnoreCase) -or
    [string]::Equals($root, $real.Game, [StringComparison]::OrdinalIgnoreCase)) {
    throw 'Unsafe private fixture path.'
}
if (Test-Path -LiteralPath $root) { throw "Fixture already exists: $root" }
$utf8 = [Text.UTF8Encoding]::new($false)

function New-Fixture([string]$name, [bool]$injectFailure, [bool]$fullMain = $false) {
    $base = Join-Path $root $name
    $fakePreview = Join-Path $base 'runtime\preview'
    $fakeGame = Join-Path $base 'game'
    $fakeTarget = Join-Path $fakeGame 'BepInEx\plugins\ByzantinePreview'
    $fakeConfig = Join-Path $fakeGame 'BepInEx\config\ByzantinePreview.cfg'
    $candidate = Join-Path $base 'candidate\body_pikeman_rest'
    New-Item -ItemType Directory -Path $fakePreview, $fakeTarget, (Split-Path $fakeConfig -Parent), $candidate -Force | Out-Null
    $commonText = [IO.File]::ReadAllText((Join-Path $preview 'common.ps1'))
    $commonText = $commonText.Replace(
        "`$script:GameProcess = 'Stronghold Crusader Definitive Edition'",
        "`$script:GameProcess = 'ByzantineInstallerPrivateFixtureOnly'")
    [IO.File]::WriteAllText((Join-Path $fakePreview 'common.ps1'), $commonText, $utf8)
    $toolText = [IO.File]::ReadAllText((Join-Path $preview 'install_hoplite_art.ps1'))
    if ($injectFailure) {
        $needle = '    $wasMoved = $true'
        if ($toolText.Split(@($needle), [StringSplitOptions]::None).Length -ne 2) {
            throw 'Fault injection point is not unique.'
        }
        $toolText = $toolText.Replace($needle, $needle + "`n    throw 'SIMULATED_POST_MOVE_FAILURE'")
    }
    [IO.File]::WriteAllText((Join-Path $fakePreview 'install_hoplite_art.ps1'), $toolText, $utf8)
    Copy-Item -LiteralPath $real.ConfigFile -Destination $fakeConfig
    $receipt = Get-Content -LiteralPath $RecordPath -Raw | ConvertFrom-Json
    $receipt.game = [IO.Path]::GetFullPath($fakeGame)
    $receipt.files = @($receipt.files | Where-Object {
        $_.path -ceq 'ByzantinePreview.dll' -or
        $_.path -ceq 'units\Hoplite\body_pikeman\manifest.json' -or
        ($fullMain -and $_.path.StartsWith('units\Hoplite\body_pikeman\', [StringComparison]::OrdinalIgnoreCase)) -or
        $_.path -ceq 'units\Hoplite\body_pikeman_alert\manifest.json' -or
        $_.path -ceq 'units\Hoplite\body_pikeman_dig\manifest.json' -or
        $_.path -ceq 'units\BorderRider\button.png' -or
        $_.path -ceq 'units\Lord\portrait.png' -or
        $_.path.StartsWith('units\Hoplite\body_pikeman_rest\', [StringComparison]::OrdinalIgnoreCase)
    })
    $receipt.units = @($receipt.units | Where-Object {
        $_.unit -ceq 'Hoplite' -and $_.file -cin @('body_pikeman', 'body_pikeman_rest')
    })
    if ($receipt.files.Count -lt 10 -or $receipt.units.Count -ne 2) { throw 'The real install lacks the Hoplite/Border Rider/Lord fixture inputs.' }
    foreach ($entry in $receipt.files) {
        $dest = Join-Path $fakeTarget $entry.path
        New-Item -ItemType Directory -Path (Split-Path $dest -Parent) -Force | Out-Null
        Copy-Item -LiteralPath (Join-Path $real.Target $entry.path) -Destination $dest
    }
    $receipt.config.sha256 = Get-Sha $fakeConfig
    $fakeReceipt = Join-Path $fakePreview 'installed.json'
    [IO.File]::WriteAllText($fakeReceipt, ($receipt | ConvertTo-Json -Depth 20), $utf8)
    foreach ($file in (Get-ChildItem -LiteralPath (Join-Path $real.Target 'units\Hoplite\body_pikeman_rest') -File)) {
        Copy-Item -LiteralPath $file.FullName -Destination $candidate
    }
    $candidateRows = @(Import-Csv -LiteralPath (Join-Path $candidate 'frames.tsv') -Delimiter "`t")
    if ($candidateRows.Count -ne 256) { throw 'Fixture needs the installed 256-slot rest atlas.' }
    $builtDll = Join-Path $preview 'bin\Release\net481\ByzantinePreview.dll'
    $dll = Join-Path $base 'candidate\ByzantinePreview.dll'
    Copy-Item -LiteralPath $builtDll -Destination $dll
    if ((Get-Sha $dll) -ceq @($receipt.files | Where-Object { $_.path -ceq 'ByzantinePreview.dll' })[0].sha256) {
        # A private packaging test still needs two different hashes after the real DLL
        # catches up. A trailing PE overlay byte changes this fixture's hash without
        # changing the assembly identity; this fake DLL is never a deploy candidate.
        $stream = [IO.File]::OpenWrite($dll)
        try { [void]$stream.Seek(0, [IO.SeekOrigin]::End); $stream.WriteByte(0xA5) }
        finally { $stream.Dispose() }
        if ([Reflection.AssemblyName]::GetAssemblyName($dll).Name -cne 'ByzantinePreview') {
            throw 'Could not make a private alternate-hash DLL fixture.'
        }
    }
    [pscustomobject]@{
        Game = $fakeGame; Preview = $fakePreview; Plugin = $fakeTarget; Receipt = $fakeReceipt
        Config = $fakeConfig; Candidate = $candidate; Dll = $dll
    }
}

function Downgrade-Fixture-Rest($fixture) {
    $restPath = Join-Path $fixture.Plugin 'units\Hoplite\body_pikeman_rest'
    $rows = @(Import-Csv -LiteralPath (Join-Path $restPath 'frames.tsv') -Delimiter "`t")
    if ($rows.Count -ne 256) { throw 'Upgrade fixture needs a 256-slot starting atlas.' }
    $table = [Collections.Generic.List[string]]::new()
    $table.Add("slot`talt`tpage`tx`ty`tw`th`tpivot_x`tpivot_y`tppu")
    for ($phase = 0; $phase -lt 32; $phase++) {
        $sourceSlot = $phase * 8
        $r = @($rows | Where-Object { [int]$_.slot -eq $sourceSlot })
        if ($r.Count -ne 1) { throw "Missing phase $phase facing zero." }
        $f = $r[0]
        $table.Add(("{0}`t0`t{1}`t{2}`t{3}`t{4}`t{5}`t{6}`t{7}`t{8}" -f
            $phase, $f.page, $f.x, $f.y, $f.w, $f.h, $f.pivot_x, $f.pivot_y, $f.ppu))
    }
    $tablePath = Join-Path $restPath 'frames.tsv'
    [IO.File]::WriteAllText($tablePath, (($table -join "`n") + "`n"), $utf8)
    $manifestPath = Join-Path $restPath 'manifest.json'
    $manifest = Get-Content -LiteralPath $manifestPath -Raw | ConvertFrom-Json
    $manifest.frames = 32; $manifest.normal = 32; $manifest.alternate = 0
    $manifest.framesSha256 = Get-Sha $tablePath
    [IO.File]::WriteAllText($manifestPath, ($manifest | ConvertTo-Json -Depth 20), $utf8)
    $receipt = Get-Content -LiteralPath $fixture.Receipt -Raw | ConvertFrom-Json
    foreach ($file in @($receipt.files | Where-Object {
        $_.path -ceq 'units\Hoplite\body_pikeman_rest\frames.tsv' -or
        $_.path -ceq 'units\Hoplite\body_pikeman_rest\manifest.json'
    })) {
        $path = Join-Path $fixture.Plugin $file.path
        $file.sha256 = Get-Sha $path
        $file.bytes = (Get-Item -LiteralPath $path).Length
    }
    $summary = @($receipt.units | Where-Object { $_.unit -ceq 'Hoplite' -and $_.file -ceq 'body_pikeman_rest' })[0]
    $summary.frames = 32
    [IO.File]::WriteAllText($fixture.Receipt, ($receipt | ConvertTo-Json -Depth 20), $utf8)
}

function Snapshot-Fixture($fixture) {
    $files = @(Get-ChildItem -LiteralPath $fixture.Plugin -Recurse -File -Force | ForEach-Object {
        "{0}|{1}" -f $_.FullName.Substring($fixture.Plugin.Length + 1), (Get-Sha $_.FullName)
    } | Sort-Object)
    [pscustomobject]@{ Files = $files; Receipt = Get-Sha $fixture.Receipt; Config = Get-Sha $fixture.Config }
}

function Invoke-Swap($fixture, [bool]$dryRun) {
    $invokeArgs = @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File',
        (Join-Path $fixture.Preview 'install_hoplite_art.ps1'), '-GamePath', $fixture.Game,
        '-OnlyRest', '-RestAtlasPath', $fixture.Candidate, '-RuntimeDllPath', $fixture.Dll,
        '-AllowRestExpansion')
    if ($dryRun) { $invokeArgs += '-DryRun' }
    & pwsh @invokeArgs | Out-Host
    $LASTEXITCODE
}

function Invoke-ArtSwap($fixture, [bool]$dryRun) {
    $invokeArgs = @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File',
        (Join-Path $fixture.Preview 'install_hoplite_art.ps1'), '-GamePath', $fixture.Game,
        '-OnlyRestArt', '-RestAtlasPath', $fixture.Candidate)
    if ($dryRun) { $invokeArgs += '-DryRun' }
    & pwsh @invokeArgs | Out-Host
    $LASTEXITCODE
}

function Invoke-FullArtDryRun($fixture) {
    $main = Join-Path $preview 'out\hoplite_b4_reach_darker_candidate\units\Hoplite\body_pikeman'
    & pwsh -NoProfile -ExecutionPolicy Bypass -File (Join-Path $fixture.Preview 'install_hoplite_art.ps1') `
        -GamePath $fixture.Game -AtlasPath $main -DryRun | Out-Host
    $LASTEXITCODE
}

function Set-ReceiptConfigHash($fixture, [string]$hash) {
    $receipt = Get-Content -LiteralPath $fixture.Receipt -Raw | ConvertFrom-Json
    $receipt.config.sha256 = $hash
    [IO.File]::WriteAllText($fixture.Receipt, ($receipt | ConvertTo-Json -Depth 20), $utf8)
}

function Get-Utf8Sha([string]$content) {
    $sha = [Security.Cryptography.SHA256]::Create()
    try { [BitConverter]::ToString($sha.ComputeHash($utf8.GetBytes($content))).Replace('-', '') }
    finally { $sha.Dispose() }
}

try {
    $rewrite = New-Fixture 'config-default-addition' $false
    $currentConfig = [IO.File]::ReadAllText($rewrite.Config)
    $hopliteSection = [regex]::Match($currentConfig, '(?ms)^\[Hoplite\]\r?\n.*?(?=^\[Lord\])')
    if (-not $hopliteSection.Success) { throw 'Expected generated Hoplite config section is missing.' }
    Set-ReceiptConfigHash $rewrite (Get-Utf8Sha ($currentConfig.Remove($hopliteSection.Index, $hopliteSection.Length)))
    $rewriteBefore = Snapshot-Fixture $rewrite
    if ((Invoke-Swap $rewrite $true) -ne 0) { throw 'Exact generated config addition was not recognized.' }
    $rewriteAfter = Snapshot-Fixture $rewrite
    if ($rewriteBefore.Receipt -cne $rewriteAfter.Receipt -or
        (Compare-Object $rewriteBefore.Files $rewriteAfter.Files)) {
        throw 'Config-rewrite dry-run changed fixture files.'
    }
    if ((Invoke-Swap $rewrite $false) -ne 0) { throw 'Exact generated config addition could not be receipted.' }
    $rebaselined = Get-Content -LiteralPath $rewrite.Receipt -Raw | ConvertFrom-Json
    if ($rebaselined.config.sha256 -cne (Get-Sha $rewrite.Config) -or
        (Get-Sha $rewrite.Config) -cne $rewriteBefore.Config -or
        $rebaselined.configDefaultAddition -notmatch 'Hoplite') {
        throw 'Config default addition was not recorded without changing user config bytes.'
    }
    Write-Host 'Exact BepInEx Hoplite default addition is receipted without writing the config.'

    $userEdit = New-Fixture 'config-user-edit' $false
    Set-ReceiptConfigHash $userEdit (Get-Utf8Sha ($currentConfig.Remove($hopliteSection.Index, $hopliteSection.Length)))
    $edited = [IO.File]::ReadAllText($userEdit.Config).Replace('Hoplite = true', 'Hoplite = false')
    [IO.File]::WriteAllText($userEdit.Config, $edited, $utf8)
    if ((Invoke-Swap $userEdit $true) -eq 0) { throw 'Unrecorded user config edit was wrongly accepted.' }
    Write-Host 'Unrecorded user config value change was rejected.'

    $fullArt = New-Fixture 'config-full-art' $false $true
    Set-ReceiptConfigHash $fullArt (Get-Utf8Sha ($currentConfig.Remove($hopliteSection.Index, $hopliteSection.Length)))
    $fullBefore = Snapshot-Fixture $fullArt
    if ((Invoke-FullArtDryRun $fullArt) -ne 0) {
        throw 'Full Hoplite art dry-run rejected the exact generated default config block.'
    }
    $fullAfter = Snapshot-Fixture $fullArt
    if ($fullBefore.Receipt -cne $fullAfter.Receipt -or $fullBefore.Config -cne $fullAfter.Config -or
        (Compare-Object $fullBefore.Files $fullAfter.Files)) {
        throw 'Full Hoplite art dry-run changed fixture files.'
    }
    Write-Host 'Full Hoplite art mode accepts only the exact generated config addition, with zero writes.'

    $fullEdited = New-Fixture 'config-full-art-user-edit' $false $true
    Set-ReceiptConfigHash $fullEdited (Get-Utf8Sha ($currentConfig.Remove($hopliteSection.Index, $hopliteSection.Length)))
    $fullEditedText = [IO.File]::ReadAllText($fullEdited.Config).Replace('Hoplite = true', 'Hoplite = false')
    [IO.File]::WriteAllText($fullEdited.Config, $fullEditedText, $utf8)
    if ((Invoke-FullArtDryRun $fullEdited) -eq 0) {
        throw 'Full Hoplite art mode accepted an unrecorded config value edit.'
    }
    Write-Host 'Full Hoplite art mode still rejects an unrecorded config value edit.'

    $editor = New-Fixture 'config-editor-default' $false
    $editorBlock = @(
        '[Editor]', '',
        "## Enable the native Byzantine menu's additional stock/Byzantine Cheer callback. Off preserves that menu's Hoplite/Pikeman-only action; the existing small developer Cheer button is unchanged. Takes effect next game start.",
        '# Setting type: Boolean', '# Default value: false', 'BroadCheer = false', '', ''
    ) -join "`r`n"
    $editorText = [IO.File]::ReadAllText($editor.Config)
    $editorText = $editorText.Replace("[General]`r`n", $editorBlock + "[General]`r`n")
    [IO.File]::WriteAllText($editor.Config, $editorText, $utf8)
    if ((Invoke-Swap $editor $true) -ne 0) { throw 'Future exact Editor default addition was not recognized.' }
    Write-Host 'Future exact BepInEx Editor BroadCheer=false default addition is recognized.'

    $invalid = New-Fixture 'invalid' $false
    $invalidBefore = Snapshot-Fixture $invalid
    $badManifestPath = Join-Path $invalid.Candidate 'manifest.json'
    $badManifest = Get-Content -LiteralPath $badManifestPath -Raw | ConvertFrom-Json
    $badManifest.normal = 255; $badManifest.frames = 255
    [IO.File]::WriteAllText($badManifestPath, ($badManifest | ConvertTo-Json -Depth 20), $utf8)
    if ((Invoke-Swap $invalid $true) -eq 0) { throw 'Incomplete 255-slot rest unexpectedly passed.' }
    $invalidAfter = Snapshot-Fixture $invalid
    if ($invalidBefore.Receipt -cne $invalidAfter.Receipt -or
        (Compare-Object $invalidBefore.Files $invalidAfter.Files)) {
        throw 'Rejected candidate altered fixture install.'
    }
    Write-Host 'Incomplete directional rest was rejected before any fixture install write.'

    $changed = New-Fixture 'changed-art' $false
    $changedBefore = Snapshot-Fixture $changed
    $changedManifestPath = Join-Path $changed.Candidate 'manifest.json'
    $changedManifest = Get-Content -LiteralPath $changedManifestPath -Raw | ConvertFrom-Json
    $changedManifest.source = 'private-fixture-intentionally-changed'
    [IO.File]::WriteAllText($changedManifestPath, ($changedManifest | ConvertTo-Json -Depth 20), $utf8)
    if ((Invoke-Swap $changed $true) -eq 0) { throw '256-to-256 art change unexpectedly passed as a DLL-only refresh.' }
    $changedAfter = Snapshot-Fixture $changed
    if ($changedBefore.Receipt -cne $changedAfter.Receipt -or
        (Compare-Object $changedBefore.Files $changedAfter.Files)) {
        throw 'Rejected changed art altered fixture install.'
    }
    Write-Host 'Changed 256-frame rest metadata was rejected before any fixture install write.'

    $art = New-Fixture 'rest-art-only' $false
    $b5 = Join-Path $preview 'out\hoplite_rest_b5_lateral_candidate\units\Hoplite\body_pikeman_rest'
    if (-not (Test-Path -LiteralPath $b5 -PathType Container)) { throw "B5 rest candidate is missing: $b5" }
    foreach ($file in (Get-ChildItem -LiteralPath $b5 -File)) {
        Copy-Item -LiteralPath $file.FullName -Destination $art.Candidate -Force
    }
    $artBefore = Snapshot-Fixture $art
    if ((Invoke-ArtSwap $art $true) -ne 0) { throw 'Private B5 rest-art-only dry-run failed.' }
    $artDry = Snapshot-Fixture $art
    if ($artBefore.Receipt -cne $artDry.Receipt -or $artBefore.Config -cne $artDry.Config -or
        (Compare-Object $artBefore.Files $artDry.Files)) { throw 'Rest-art-only dry-run wrote fixture files.' }
    if ((Invoke-ArtSwap $art $false) -ne 0) { throw 'Private B5 rest-art-only swap failed.' }
    $artAfter = Snapshot-Fixture $art
    $otherBefore = @($artBefore.Files | Where-Object {
        -not $_.StartsWith('units\Hoplite\body_pikeman_rest\')
    })
    $otherAfter = @($artAfter.Files | Where-Object {
        -not $_.StartsWith('units\Hoplite\body_pikeman_rest\')
    })
    if (Compare-Object $otherBefore $otherAfter) {
        throw 'Rest-art-only swap changed DLL or another unit file.'
    }
    foreach ($file in (Get-ChildItem -LiteralPath $b5 -File)) {
        if ((Get-Sha (Join-Path $art.Plugin ("units\Hoplite\body_pikeman_rest\" + $file.Name))) -cne
            (Get-Sha $file.FullName)) { throw "Installed B5 fixture file differs: $($file.Name)" }
    }
    $artReceipt = Get-Content -LiteralPath $art.Receipt -Raw | ConvertFrom-Json
    if ($artReceipt.assetOnlyCorrection -notmatch 'rest atlas only' -or
        $artReceipt.config.sha256 -cne (Get-Sha $art.Config)) {
        throw 'Rest-art-only receipt lacks scope or config verification.'
    }
    Write-Host 'Private B5 rest-art-only swap passed; DLL, main/alert/dig, Border Rider, Lord and config stayed byte-identical.'

    $artFault = New-Fixture 'rest-art-rollback' $true
    foreach ($file in (Get-ChildItem -LiteralPath $b5 -File)) {
        Copy-Item -LiteralPath $file.FullName -Destination $artFault.Candidate -Force
    }
    $artFaultBefore = Snapshot-Fixture $artFault
    if ((Invoke-ArtSwap $artFault $false) -eq 0) { throw 'Fault-injected rest-art swap unexpectedly passed.' }
    $artFaultAfter = Snapshot-Fixture $artFault
    if ($artFaultBefore.Receipt -cne $artFaultAfter.Receipt -or
        $artFaultBefore.Config -cne $artFaultAfter.Config -or
        (Compare-Object $artFaultBefore.Files $artFaultAfter.Files)) {
        throw 'Rest-art fault rollback failed to restore the fixture.'
    }
    Write-Host 'Private rest-art post-move fault restored the previous plugin and receipt.'

    $oldArt = New-Fixture 'old-rest-art-only' $false
    Downgrade-Fixture-Rest $oldArt
    if ((Invoke-ArtSwap $oldArt $true) -eq 0) { throw '32-frame installed rest wrongly passed 256-to-256 art-only route.' }
    Write-Host 'Rest-art-only route correctly rejects a 32-frame installed baseline.'

    $valid = New-Fixture 'success' $false
    $before = Snapshot-Fixture $valid
    if ((Invoke-Swap $valid $true) -ne 0) { throw 'Private dry-run failed.' }
    $afterDry = Snapshot-Fixture $valid
    if ($before.Receipt -cne $afterDry.Receipt -or $before.Config -cne $afterDry.Config -or
        (Compare-Object $before.Files $afterDry.Files)) { throw 'Dry-run wrote fixture files.' }
    if ((Invoke-Swap $valid $false) -ne 0) { throw 'Private rest+DLL swap failed.' }
    $afterSwap = Snapshot-Fixture $valid
    $oldRest = @($before.Files | Where-Object { $_.StartsWith('units\Hoplite\body_pikeman_rest\') })
    $newRest = @($afterSwap.Files | Where-Object { $_.StartsWith('units\Hoplite\body_pikeman_rest\') })
    if (Compare-Object $oldRest $newRest) { throw 'DLL-only refresh changed approved rest art.' }
    $updated = Get-Content -LiteralPath $valid.Receipt -Raw | ConvertFrom-Json
    $rest = @($updated.units | Where-Object { $_.unit -ceq 'Hoplite' -and $_.file -ceq 'body_pikeman_rest' })
    if ($rest.Count -ne 1 -or [int]$rest[0].frames -ne 256 -or
        (Get-Sha (Join-Path $valid.Plugin 'ByzantinePreview.dll')) -cne (Get-Sha $valid.Dll) -or
        (Get-Sha (Join-Path $valid.Plugin 'units\Hoplite\body_pikeman\manifest.json')) -cne
          (Get-Sha (Join-Path $real.Target 'units\Hoplite\body_pikeman\manifest.json')) -or
        (Get-Sha (Join-Path $valid.Plugin 'units\BorderRider\button.png')) -cne
          (Get-Sha (Join-Path $real.Target 'units\BorderRider\button.png')) -or
        (Get-Sha (Join-Path $valid.Plugin 'units\Lord\portrait.png')) -cne
          (Get-Sha (Join-Path $real.Target 'units\Lord\portrait.png')) -or
        (Get-Sha $valid.Config) -cne $before.Config) { throw 'Selective swap changed or omitted unexpected fixture files.' }
    foreach ($entry in @($updated.files)) {
        if ((Get-Sha (Join-Path $valid.Plugin $entry.path)) -cne $entry.sha256) {
            throw "Selective swap receipt mismatch: $($entry.path)"
        }
    }
    Write-Host 'Private DLL-only refresh passed; 256-frame rest, main Hoplite, Border Rider, Lord and config stayed byte-identical.'

    $upgrade = New-Fixture 'upgrade' $false
    Downgrade-Fixture-Rest $upgrade
    if ((Invoke-Swap $upgrade $true) -ne 0 -or (Invoke-Swap $upgrade $false) -ne 0) {
        throw 'Private 32-to-256 upgrade regression failed.'
    }
    $upgraded = Get-Content -LiteralPath $upgrade.Receipt -Raw | ConvertFrom-Json
    $upgradedRest = @($upgraded.units | Where-Object { $_.unit -ceq 'Hoplite' -and $_.file -ceq 'body_pikeman_rest' })
    if ($upgradedRest.Count -ne 1 -or [int]$upgradedRest[0].frames -ne 256) {
        throw 'Upgrade fixture did not record 256 rest frames.'
    }
    Write-Host 'Private 32-to-256 rest+DLL upgrade still passes.'

    $failed = New-Fixture 'rollback' $true
    $beforeFault = Snapshot-Fixture $failed
    if ((Invoke-Swap $failed $false) -eq 0) { throw 'Fault-injected swap unexpectedly passed.' }
    $afterFault = Snapshot-Fixture $failed
    if ($beforeFault.Receipt -cne $afterFault.Receipt -or $beforeFault.Config -cne $afterFault.Config -or
        (Compare-Object $beforeFault.Files $afterFault.Files)) { throw 'Fault rollback failed to restore the fixture.' }
    Write-Host 'Private post-move fault rollback restored the entire previous plugin and receipt.'
}
finally {
    if (Test-Path -LiteralPath $root) {
        $resolved = [IO.Path]::GetFullPath($root)
        if (-not $resolved.StartsWith($out + '\', [StringComparison]::OrdinalIgnoreCase)) {
            throw 'Unsafe fixture cleanup path.'
        }
        Remove-Item -LiteralPath $resolved -Recurse -Force
    }
}
