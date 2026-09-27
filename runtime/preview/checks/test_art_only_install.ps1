<#
Read-only game-side tests for install_hoplite_art.ps1. The only temporary writes are in
runtime/preview/out/art-only-installer-test (ignored by Git). Never invokes a real install.
#>
[CmdletBinding()]
param([string]$GamePath)
$ErrorActionPreference = 'Stop'
$preview = Split-Path $PSScriptRoot -Parent
. (Join-Path $preview 'common.ps1')
if (-not $GamePath) { $GamePath = $DefaultGamePath }
$paths = Get-PreviewPaths $GamePath
$outRoot = [IO.Path]::GetFullPath((Join-Path $preview 'out'))
$fixtureRoot = [IO.Path]::GetFullPath((Join-Path $outRoot 'art-only-installer-test'))
if (-not $fixtureRoot.StartsWith($outRoot + [IO.Path]::DirectorySeparatorChar,
    [StringComparison]::OrdinalIgnoreCase)) { throw 'Unsafe test fixture path.' }
if (Test-Path -LiteralPath $fixtureRoot) { throw "Test fixture already exists; refusing to overwrite: $fixtureRoot" }
$fixture = Join-Path $fixtureRoot 'body_pikeman'
$alertFixture = Join-Path $fixtureRoot 'body_pikeman_alert'
$receiptBefore = Get-Sha $RecordPath
$configBefore = Get-Sha $paths.ConfigFile
$installedBefore = @((Get-ChildItem -LiteralPath $paths.Target -Recurse -File -Force) | ForEach-Object {
    [pscustomobject]@{ path = $_.FullName.Substring($paths.Target.Length + 1); sha256 = Get-Sha $_.FullName }
})
$tool = Join-Path $preview 'install_hoplite_art.ps1'
function Test-DryRun([string]$label, [bool]$shouldPass, [switch]$withAlert) {
    Write-Host $label
    if ($withAlert) {
        & pwsh -NoProfile -ExecutionPolicy Bypass -File $tool -GamePath $GamePath `
            -AtlasPath $fixture -AlertAtlasPath $alertFixture -DryRun
    } else {
        & pwsh -NoProfile -ExecutionPolicy Bypass -File $tool -GamePath $GamePath -AtlasPath $fixture -DryRun
    }
    if (($LASTEXITCODE -eq 0) -ne $shouldPass) { throw "Unexpected dry-run result: $label" }
}
function Test-RollbackAfterSwapFailure {
    # Exercise the real swap/catch/restore code in a private fake game tree, never the live game.
    $sandboxPreview = Join-Path $fixtureRoot 'sandbox-preview'
    $sandboxGame = Join-Path $fixtureRoot 'sandbox-game'
    $sandboxPlugin = Join-Path $sandboxGame 'BepInEx\plugins\ByzantinePreview'
    $sandboxConfig = Join-Path $sandboxGame 'BepInEx\config\ByzantinePreview.cfg'
    New-Item -ItemType Directory -Path $sandboxPreview, $sandboxPlugin, (Split-Path $sandboxConfig -Parent) -Force | Out-Null
    Copy-Item -LiteralPath (Join-Path $preview 'common.ps1') -Destination $sandboxPreview
    Copy-Item -LiteralPath $paths.ConfigFile -Destination $sandboxConfig
    $receipt = Get-Content -LiteralPath $RecordPath -Raw | ConvertFrom-Json
    $receipt.game = [IO.Path]::GetFullPath($sandboxGame)
    $receipt.files = @($receipt.files | Where-Object {
        $_.path -ceq 'ByzantinePreview.dll' -or
        $_.path.StartsWith('units\Hoplite\body_pikeman\', [StringComparison]::OrdinalIgnoreCase) -or
        $_.path.StartsWith('units\Hoplite\body_pikeman_alert\', [StringComparison]::OrdinalIgnoreCase)
    })
    $receipt.units = @($receipt.units | Where-Object {
        $_.unit -ceq 'Hoplite' -and $_.file -cin @('body_pikeman', 'body_pikeman_alert')
    })
    if ($receipt.files.Count -lt 11 -or $receipt.units.Count -ne 2) {
        throw 'The installed preview cannot supply the two-track rollback fixture.'
    }
    foreach ($entry in $receipt.files) {
        $destination = Join-Path $sandboxPlugin $entry.path
        New-Item -ItemType Directory -Path (Split-Path $destination -Parent) -Force | Out-Null
        Copy-Item -LiteralPath (Join-Path $paths.Target $entry.path) -Destination $destination
    }
    $sandboxReceipt = Join-Path $sandboxPreview 'installed.json'
    [IO.File]::WriteAllText($sandboxReceipt, ($receipt | ConvertTo-Json -Depth 20), $utf8)
    $receiptSha = Get-Sha $sandboxReceipt
    $configSha = Get-Sha $sandboxConfig
    $before = @((Get-ChildItem -LiteralPath $sandboxPlugin -Recurse -File -Force) | ForEach-Object {
        [pscustomobject]@{ path = $_.FullName.Substring($sandboxPlugin.Length + 1); sha256 = Get-Sha $_.FullName }
    })
    $source = [IO.File]::ReadAllText($tool).Replace("`r`n", "`n")
    $needle = '    $wasMoved = $true'
    if ($source.Split(@($needle), [StringSplitOptions]::None).Length -ne 2) {
        throw 'Could not locate the unique post-move rollback test injection point.'
    }
    $faultScript = Join-Path $sandboxPreview 'install_hoplite_art.ps1'
    $source = $source.Replace($needle, $needle + "`n    throw 'SIMULATED_POST_MOVE_FAILURE'")
    [IO.File]::WriteAllText($faultScript, $source, $utf8)
    Write-Host 'Simulated post-move failure must restore the private game fixture:'
    & pwsh -NoProfile -ExecutionPolicy Bypass -File $faultScript -GamePath $sandboxGame `
        -AtlasPath $fixture -AlertAtlasPath $alertFixture
    if ($LASTEXITCODE -eq 0) { throw 'Fault-injected swap unexpectedly succeeded.' }
    if ((Get-Sha $sandboxReceipt) -ne $receiptSha -or (Get-Sha $sandboxConfig) -ne $configSha) {
        throw 'Rollback changed the private fixture receipt or config.'
    }
    $after = @((Get-ChildItem -LiteralPath $sandboxPlugin -Recurse -File -Force) | ForEach-Object {
        [pscustomobject]@{ path = $_.FullName.Substring($sandboxPlugin.Length + 1); sha256 = Get-Sha $_.FullName }
    })
    if ($after.Count -ne $before.Count) { throw 'Rollback changed the fixture plugin file count.' }
    foreach ($file in $before) {
        if (@($after | Where-Object { $_.path -ceq $file.path -and $_.sha256 -ceq $file.sha256 }).Count -ne 1) {
            throw "Rollback changed private fixture file: $($file.path)"
        }
    }
    Write-Host "Rollback restored $($after.Count) private fixture plugin files plus its receipt and config."
}
try {
    New-Item -ItemType Directory -Path $fixtureRoot | Out-Null
    Copy-Item -LiteralPath (Join-Path $preview 'out\units\Hoplite\body_pikeman') -Destination $fixture -Recurse
    Copy-Item -LiteralPath (Join-Path $preview 'out\units\Hoplite\body_pikeman_alert') -Destination $alertFixture -Recurse
    $png = Join-Path $fixture 'page1.png'
    $tempPng = Join-Path $fixture 'changed_page1.png'
    Add-Type -AssemblyName System.Drawing
    $bitmap = [System.Drawing.Bitmap]::new($png)
    try {
        $old = $bitmap.GetPixel(0, 0)
        $bitmap.SetPixel(0, 0, [System.Drawing.Color]::FromArgb(
            $old.A, (($old.R + 1) % 256), $old.G, $old.B))
        $bitmap.Save($tempPng, [System.Drawing.Imaging.ImageFormat]::Png)
    }
    finally { $bitmap.Dispose() }
    Move-Item -LiteralPath $tempPng -Destination $png -Force
    $manifestPath = Join-Path $fixture 'manifest.json'
    $manifest = Get-Content -LiteralPath $manifestPath -Raw | ConvertFrom-Json
    $manifest.pages[1].sha256 = Get-Sha $png
    $utf8 = New-Object System.Text.UTF8Encoding($false)
    [IO.File]::WriteAllText($manifestPath, ($manifest | ConvertTo-Json -Depth 20), $utf8)
    Test-DryRun 'Valid changed page and matching manifest should pass:' $true

    $alertManifestPath = Join-Path $alertFixture 'manifest.json'
    $alertManifest = Get-Content -LiteralPath $alertManifestPath -Raw | ConvertFrom-Json
    $originalAlertScale = $alertManifest.spriteScale
    $originalAlertMaskStrength = $alertManifest.teamMaskStrength
    $alertPng = Join-Path $alertFixture 'page0.png'
    $alertTempPng = Join-Path $alertFixture 'changed_page0.png'
    $bitmap = [System.Drawing.Bitmap]::new($alertPng)
    try {
        $old = $bitmap.GetPixel(0, 0)
        $bitmap.SetPixel(0, 0, [System.Drawing.Color]::FromArgb(
            $old.A, (($old.R + 1) % 256), $old.G, $old.B))
        $bitmap.Save($alertTempPng, [System.Drawing.Imaging.ImageFormat]::Png)
    }
    finally { $bitmap.Dispose() }
    Move-Item -LiteralPath $alertTempPng -Destination $alertPng -Force
    $alertManifest.pages[0].sha256 = Get-Sha $alertPng
    [IO.File]::WriteAllText($alertManifestPath, ($alertManifest | ConvertTo-Json -Depth 20), $utf8)
    Test-DryRun 'Valid main and alert candidates pass as one atomic plan:' $true -withAlert
    Test-RollbackAfterSwapFailure

    $alertManifest.pages[0].sha256 = 'BAD_SHA256'
    [IO.File]::WriteAllText($alertManifestPath, ($alertManifest | ConvertTo-Json -Depth 20), $utf8)
    Test-DryRun 'Bad alert page hash refuses the whole plan:' $false -withAlert
    $alertManifest.pages[0].sha256 = Get-Sha $alertPng

    $alertManifest.spriteScale = 0.91
    [IO.File]::WriteAllText($alertManifestPath, ($alertManifest | ConvertTo-Json -Depth 20), $utf8)
    Test-DryRun 'Alert/main scale mismatch refuses the whole plan:' $false -withAlert
    $alertManifest.spriteScale = $originalAlertScale

    $alertManifest.teamMaskStrength = 0.75
    [IO.File]::WriteAllText($alertManifestPath, ($alertManifest | ConvertTo-Json -Depth 20), $utf8)
    Test-DryRun 'Alert/main team-mask mismatch refuses the whole plan:' $false -withAlert
    $alertManifest.teamMaskStrength = $originalAlertMaskStrength
    [IO.File]::WriteAllText($alertManifestPath, ($alertManifest | ConvertTo-Json -Depth 20), $utf8)

    $alertTablePath = Join-Path $alertFixture 'frames.tsv'
    $alertLines = [IO.File]::ReadAllText($alertTablePath).Replace("`r`n", "`n").Split("`n")
    $alertUsedNormal = New-Object System.Collections.Generic.HashSet[int]
    for ($i = 1; $i -lt $alertLines.Length; $i++) {
        if ($alertLines[$i] -eq '') { continue }
        $cells = $alertLines[$i].Split("`t")
        if ($cells[1] -eq '0') { [void]$alertUsedNormal.Add([int]$cells[0]) }
    }
    $alertUnused = @(0..1177 | Where-Object { -not $alertUsedNormal.Contains($_) })[0]
    if ($null -eq $alertUnused) { throw 'No unused normal alert carrier slot for the negative test.' }
    $alertFirst = $alertLines[1].Split("`t")
    $alertFirst[0] = [string]$alertUnused
    $alertLines[1] = $alertFirst -join "`t"
    [IO.File]::WriteAllText($alertTablePath, ($alertLines -join "`n"), $utf8)
    $alertManifest.framesSha256 = Get-Sha $alertTablePath
    [IO.File]::WriteAllText($alertManifestPath, ($alertManifest | ConvertTo-Json -Depth 20), $utf8)
    Test-DryRun 'Alert carrier slot change refuses the whole plan:' $false -withAlert

    $manifest.pages[1].sha256 = 'BAD_SHA256'
    [IO.File]::WriteAllText($manifestPath, ($manifest | ConvertTo-Json -Depth 20), $utf8)
    Test-DryRun 'Page/manifest SHA mismatch should fail:' $false

    $manifest.pages[1].sha256 = Get-Sha $png
    $tablePath = Join-Path $fixture 'frames.tsv'
    $lines = [IO.File]::ReadAllText($tablePath).Replace("`r`n", "`n").Split("`n")
    $usedNormal = New-Object System.Collections.Generic.HashSet[int]
    for ($i = 1; $i -lt $lines.Length; $i++) {
        if ($lines[$i] -eq '') { continue }
        $cells = $lines[$i].Split("`t")
        if ($cells[1] -eq '0') { [void]$usedNormal.Add([int]$cells[0]) }
    }
    $unused = @(0..1177 | Where-Object { -not $usedNormal.Contains($_) })[0]
    if ($null -eq $unused) { throw 'No unused normal carrier slot for the negative test.' }
    $first = $lines[1].Split("`t")
    if ($first[1] -ne '0') { throw 'Fixture first frame was unexpectedly alternate.' }
    $first[0] = [string]$unused
    $lines[1] = $first -join "`t"
    [IO.File]::WriteAllText($tablePath, ($lines -join "`n"), $utf8)
    $manifest.framesSha256 = Get-Sha $tablePath
    [IO.File]::WriteAllText($manifestPath, ($manifest | ConvertTo-Json -Depth 20), $utf8)
    Test-DryRun 'Internally valid atlas with missing/replaced carrier slot should fail:' $false

    if ((Get-Sha $RecordPath) -ne $receiptBefore -or (Get-Sha $paths.ConfigFile) -ne $configBefore) {
        throw 'Dry-run modified the receipt or config.'
    }
    $installedAfter = @((Get-ChildItem -LiteralPath $paths.Target -Recurse -File -Force) | ForEach-Object {
        [pscustomobject]@{ path = $_.FullName.Substring($paths.Target.Length + 1); sha256 = Get-Sha $_.FullName }
    })
    if ($installedAfter.Count -ne $installedBefore.Count) { throw 'Dry-run changed installed file count.' }
    foreach ($file in $installedBefore) {
        $match = @($installedAfter | Where-Object { $_.path -ceq $file.path -and $_.sha256 -ceq $file.sha256 })
        if ($match.Count -ne 1) { throw "Dry-run changed installed file: $($file.path)" }
    }
    Write-Host "All art-only installer dry-run tests passed; all $($installedAfter.Count) installed files, config and receipt stayed byte-identical."
}
finally {
    if (Test-Path -LiteralPath $fixtureRoot) {
        $resolved = [IO.Path]::GetFullPath($fixtureRoot)
        if (-not $resolved.StartsWith($outRoot + [IO.Path]::DirectorySeparatorChar,
            [StringComparison]::OrdinalIgnoreCase)) { throw 'Unsafe test fixture cleanup path.' }
        Remove-Item -LiteralPath $resolved -Recurse -Force
    }
}
