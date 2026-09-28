<#
Exercises the selective art installer and explicit rollback in an isolated fake game.
Copies only the current Vanguard atlas as test data; never writes to the real game.
#>
[CmdletBinding()]
param()
$ErrorActionPreference = 'Stop'
$units = Split-Path $PSScriptRoot -Parent
. (Join-Path $units 'common.ps1')
$repo = Split-Path (Split-Path $units -Parent) -Parent
$fixture = Join-Path ([IO.Path]::GetTempPath()) ('byzantine-unit-art-test-' + [guid]::NewGuid().ToString('N'))
$fakeRepo = Join-Path $fixture 'repo'
$fakeUnits = Join-Path $fakeRepo 'runtime\units'
$game = Join-Path $fixture 'game'
$plugin = Join-Path $game 'BepInEx\plugins\ByzantineUnits'
$config = Join-Path $game 'BepInEx\config\ByzantineUnits.cfg'
$atlasRel = 'units\Vanguard\body_skirmisher'
$oldAtlas = Join-Path $plugin $atlasRel
$candidate = Join-Path $fixture 'candidate\body_skirmisher'
$candidateRoot = Split-Path $candidate -Parent
$realAtlas = Join-Path $repo 'runtime\preview\out\identity_units\Vanguard\body_skirmisher'
$utf8 = New-Object System.Text.UTF8Encoding($false)
function Assert([bool]$ok, [string]$message) { if (-not $ok) { throw $message } }
function Inventory([string]$root) {
    @((Get-ChildItem -LiteralPath $root -Recurse -File -Force) | ForEach-Object {
        $_.FullName.Substring($root.Length + 1) + ':' + (Get-Sha $_.FullName)
    } | Sort-Object)
}
try {
    New-Item -ItemType Directory -Path $fakeUnits, $oldAtlas, $candidate, (Split-Path $config -Parent) -Force | Out-Null
    foreach ($name in @('common.ps1', 'install_unit_art.ps1', 'rollback_unit_art.ps1')) {
        Copy-Item -LiteralPath (Join-Path $units $name) -Destination (Join-Path $fakeUnits $name)
    }
    foreach ($source in (Get-ChildItem -LiteralPath $realAtlas -File | Where-Object { $_.Name -ne 'coverage.json' })) {
        Copy-Item -LiteralPath $source.FullName -Destination (Join-Path $oldAtlas $source.Name)
        Copy-Item -LiteralPath $source.FullName -Destination (Join-Path $candidate $source.Name)
    }
    [IO.File]::WriteAllText((Join-Path $plugin 'ByzantineUnits.dll'), 'synthetic-test-dll', $utf8)
    [IO.File]::WriteAllText($config, 'synthetic-test-config', $utf8)
    $beforeFiles = Inventory $plugin
    $configHash = Get-Sha $config
    $oldEntries = @((Get-ChildItem -LiteralPath $plugin -Recurse -File) | ForEach-Object {
        [ordered]@{ path = $_.FullName.Substring($plugin.Length + 1); sha256 = Get-Sha $_.FullName; bytes = $_.Length }
    })
    $summary = [pscustomobject]@{ unit = 'Vanguard'; file = 'body_skirmisher'; frames = 2392
        inBetweens = 512; slots = '0-2427'; blocks = 'synthetic'; teamColour = 'test'
        from = 'synthetic'; to = 'BepInEx\plugins\ByzantineUnits\units\Vanguard\body_skirmisher'
        files = 6; megabytes = 30.2 }
    $receipt = [ordered]@{ schema = 'byzantine_units_installed/1'; installed = $true
        name = 'Byzantine units'; version = '0.1.23'; installedAt = '2026-09-27T00:00:00-05:00'
        game = [IO.Path]::GetFullPath($game); pluginFolder = 'BepInEx\plugins\ByzantineUnits'
        files = $oldEntries; units = @($summary); backup = $null; replacedEarlierInstall = $false
        gameStarted = $true }
    Write-Json (Join-Path $fakeUnits 'installed.json') $receipt
    $oldReceiptHash = Get-Sha (Join-Path $fakeUnits 'installed.json')
    $sourceDir = Join-Path $fakeRepo 'synthetic'
    New-Item -ItemType Directory -Path $sourceDir | Out-Null
    [IO.File]::WriteAllText((Join-Path $sourceDir 'input.bin'), 'synthetic-input', $utf8)
    [IO.File]::WriteAllText((Join-Path $sourceDir 'gear.bin'), 'synthetic-gear', $utf8)
    $manifestPath = Join-Path $candidate 'manifest.json'
    $manifest = Get-Content -LiteralPath $manifestPath -Raw | ConvertFrom-Json
    $report = [ordered]@{ schema = 'byzantine_identity_coverage/1'; unit = 'Vanguard'
        file = 'body_skirmisher'; maxSlot = 2427; frames = [int]$manifest.frames
        complete = $true; covered = @('synthetic full coverage'); partial = @(); missing = @()
        framesSha256 = $manifest.framesSha256 }
    Write-Json (Join-Path $candidate 'coverage.json') $report
    $recordInputs = [ordered]@{ 'synthetic/input.bin' = [ordered]@{ sha256 = (Get-Sha (Join-Path $sourceDir 'input.bin')) } }
    $recordGear = @([ordered]@{ path = 'synthetic/gear.bin'; sha256 = (Get-Sha (Join-Path $sourceDir 'gear.bin')) })
    $sourceRecord = [ordered]@{ unit = 'Vanguard'; file = 'body_skirmisher'
        blocks = @($manifest.framesFrom.PSObject.Properties.Name); inputs = $recordInputs; gear = $recordGear }
    Write-Json (Join-Path $candidateRoot 'sources.json') $sourceRecord
    # A changed, valid PNG and matching manifest exercise the actual swap.
    Add-Type -AssemblyName System.Drawing
    $png = Join-Path $candidate 'page0.png'
    $edited = Join-Path $candidate 'edited.png'
    $bitmap = [System.Drawing.Bitmap]::new($png)
    try {
        $bitmap.SetPixel(0, 0, [System.Drawing.Color]::FromArgb(255, 171, 37, 219))
        $bitmap.Save($edited, [System.Drawing.Imaging.ImageFormat]::Png)
    }
    finally { $bitmap.Dispose() }
    Move-Item -LiteralPath $edited -Destination $png -Force
    $manifest.pages[0].sha256 = Get-Sha $png
    [IO.File]::WriteAllText($manifestPath, ($manifest | ConvertTo-Json -Depth 20), $utf8)
    $installer = Join-Path $fakeUnits 'install_unit_art.ps1'
    $rollback = Join-Path $fakeUnits 'rollback_unit_art.ps1'
    & pwsh -NoProfile -File $installer -Unit Vanguard -AtlasPath $candidate -GamePath $game -DryRun
    Assert ($LASTEXITCODE -eq 0) 'Synthetic dry run failed.'
    Assert ((Get-Sha (Join-Path $fakeUnits 'installed.json')) -ceq $oldReceiptHash) 'Dry run changed receipt.'
    Assert (((Inventory $plugin) -join "`n") -ceq ($beforeFiles -join "`n")) 'Dry run changed plugin.'
    [IO.File]::WriteAllText((Join-Path $sourceDir 'input.bin'), 'changed-after-render', $utf8)
    & pwsh -NoProfile -File $installer -Unit Vanguard -AtlasPath $candidate -GamePath $game -DryRun
    Assert ($LASTEXITCODE -ne 0) 'Stale source input unexpectedly passed.'
    [IO.File]::WriteAllText((Join-Path $sourceDir 'input.bin'), 'synthetic-input', $utf8)
    $manifest.pages[0].sha256 = 'BAD_SHA256'
    [IO.File]::WriteAllText($manifestPath, ($manifest | ConvertTo-Json -Depth 20), $utf8)
    & pwsh -NoProfile -File $installer -Unit Vanguard -AtlasPath $candidate -GamePath $game -DryRun
    Assert ($LASTEXITCODE -ne 0) 'Wrong page hash unexpectedly passed.'
    $manifest.pages[0].sha256 = Get-Sha $png
    [IO.File]::WriteAllText($manifestPath, ($manifest | ConvertTo-Json -Depth 20), $utf8)
    & pwsh -NoProfile -File $installer -Unit Vanguard -AtlasPath $candidate -GamePath $game
    Assert ($LASTEXITCODE -eq 0) 'Synthetic install failed.'
    Assert ((Get-Sha (Join-Path $plugin 'ByzantineUnits.dll')) -ceq ($oldEntries | Where-Object path -eq 'ByzantineUnits.dll').sha256) 'DLL changed.'
    Assert ((Get-Sha $config) -ceq $configHash) 'Config changed.'
    $newReceipt = Get-Content -LiteralPath (Join-Path $fakeUnits 'installed.json') -Raw | ConvertFrom-Json
    Assert (@($newReceipt.artUpdates).Count -eq 1 -and -not $newReceipt.gameStarted) 'New receipt did not record pending live QA.'
    & pwsh -NoProfile -File $rollback -GamePath $game -DryRun
    Assert ($LASTEXITCODE -eq 0) 'Synthetic rollback dry run failed.'
    & pwsh -NoProfile -File $rollback -GamePath $game
    Assert ($LASTEXITCODE -eq 0) 'Synthetic rollback failed.'
    Assert ((Get-Sha (Join-Path $fakeUnits 'installed.json')) -ceq $oldReceiptHash) 'Rollback did not restore receipt.'
    Assert (((Inventory $plugin) -join "`n") -ceq ($beforeFiles -join "`n")) 'Rollback did not restore plugin.'
    Assert ((Get-Sha $config) -ceq $configHash) 'Rollback changed config.'
    Write-Host 'PASS: synthetic selective install and rollback preserved all other files.'
}
finally {
    # The unique test tree is always under the OS temp directory. Check the resolved
    # target before recursive cleanup; never touch the real repo or game.
    $temp = [IO.Path]::GetFullPath([IO.Path]::GetTempPath()).TrimEnd('\')
    $resolved = [IO.Path]::GetFullPath($fixture).TrimEnd('\')
    if ($resolved.StartsWith($temp + '\byzantine-unit-art-test-', [StringComparison]::OrdinalIgnoreCase) -and
        (Split-Path $resolved -Parent) -ceq $temp -and (Test-Path -LiteralPath $resolved)) {
        Remove-Item -LiteralPath $resolved -Recurse -Force
    }
}
