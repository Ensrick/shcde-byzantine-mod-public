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
$fixture = [IO.Path]::GetFullPath((Join-Path $outRoot 'art-only-installer-test'))
if (-not $fixture.StartsWith($outRoot + [IO.Path]::DirectorySeparatorChar,
    [StringComparison]::OrdinalIgnoreCase)) { throw 'Unsafe test fixture path.' }
if (Test-Path -LiteralPath $fixture) { throw "Test fixture already exists; refusing to overwrite: $fixture" }
$receiptBefore = Get-Sha $RecordPath
$configBefore = Get-Sha $paths.ConfigFile
$installedBefore = @((Get-ChildItem -LiteralPath $paths.Target -Recurse -File -Force) | ForEach-Object {
    [pscustomobject]@{ path = $_.FullName.Substring($paths.Target.Length + 1); sha256 = Get-Sha $_.FullName }
})
$tool = Join-Path $preview 'install_hoplite_art.ps1'
function Test-DryRun([string]$label, [bool]$shouldPass) {
    Write-Host $label
    & pwsh -NoProfile -ExecutionPolicy Bypass -File $tool -GamePath $GamePath -AtlasPath $fixture -DryRun
    if (($LASTEXITCODE -eq 0) -ne $shouldPass) { throw "Unexpected dry-run result: $label" }
}
try {
    Copy-Item -LiteralPath (Join-Path $preview 'out\units\Hoplite\body_pikeman') -Destination $fixture -Recurse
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
    Write-Host 'All art-only installer dry-run tests passed; installed files, config and receipt stayed byte-identical.'
}
finally {
    if (Test-Path -LiteralPath $fixture) {
        $resolved = [IO.Path]::GetFullPath($fixture)
        if (-not $resolved.StartsWith($outRoot + [IO.Path]::DirectorySeparatorChar,
            [StringComparison]::OrdinalIgnoreCase)) { throw 'Unsafe test fixture cleanup path.' }
        Remove-Item -LiteralPath $resolved -Recurse -Force
    }
}
