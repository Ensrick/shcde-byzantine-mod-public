<#
Private fixture for the Hoplite 32-to-256 rest+DLL selective swap. No real game file is
written. The fake atlas repeats the old front pose eight times solely to exercise slot
coverage; it must never be used as production art.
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

function New-Fixture([string]$name, [bool]$injectFailure) {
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
        $_.path -ceq 'units\BorderRider\button.png' -or
        $_.path -ceq 'units\Lord\portrait.png' -or
        $_.path.StartsWith('units\Hoplite\body_pikeman_rest\', [StringComparison]::OrdinalIgnoreCase)
    })
    $receipt.units = @($receipt.units | Where-Object {
        $_.unit -ceq 'Hoplite' -and $_.file -cin @('body_pikeman', 'body_pikeman_rest')
    })
    if ($receipt.files.Count -lt 8 -or $receipt.units.Count -ne 2) { throw 'The real install lacks the Hoplite/Border Rider/Lord fixture inputs.' }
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
    $oldTable = @(Import-Csv -LiteralPath (Join-Path $candidate 'frames.tsv') -Delimiter "`t")
    if ($oldTable.Count -ne 32) { throw 'Fixture needs the installed 32-slot rest atlas.' }
    $table = [Collections.Generic.List[string]]::new()
    $table.Add("slot`talt`tpage`tx`ty`tw`th`tpivot_x`tpivot_y`tppu")
    for ($phase = 0; $phase -lt 32; $phase++) {
        $row = @($oldTable | Where-Object { [int]$_.slot -eq $phase })
        if ($row.Count -ne 1) { throw "Missing installed rest phase $phase." }
        for ($face = 0; $face -lt 8; $face++) {
            $r = $row[0]
            $table.Add(("{0}`t0`t{1}`t{2}`t{3}`t{4}`t{5}`t{6}`t{7}`t{8}" -f
                ($phase * 8 + $face), $r.page, $r.x, $r.y, $r.w, $r.h,
                $r.pivot_x, $r.pivot_y, $r.ppu))
        }
    }
    $tablePath = Join-Path $candidate 'frames.tsv'
    [IO.File]::WriteAllText($tablePath, (($table -join "`n") + "`n"), $utf8)
    $manifestPath = Join-Path $candidate 'manifest.json'
    $manifest = Get-Content -LiteralPath $manifestPath -Raw | ConvertFrom-Json
    $manifest.frames = 256; $manifest.normal = 256; $manifest.alternate = 0
    $manifest.framesSha256 = Get-Sha $tablePath
    [IO.File]::WriteAllText($manifestPath, ($manifest | ConvertTo-Json -Depth 20), $utf8)
    $builtDll = Join-Path $preview 'bin\Release\net481\ByzantinePreview.dll'
    $dll = Join-Path $base 'candidate\ByzantinePreview.dll'
    Copy-Item -LiteralPath $builtDll -Destination $dll
    if ((Get-Sha $dll) -ceq @($receipt.files | Where-Object { $_.path -ceq 'ByzantinePreview.dll' })[0].sha256) {
        throw 'Fixture needs a new built DLL hash; rebuild the directional runtime first.'
    }
    [pscustomobject]@{
        Game = $fakeGame; Preview = $fakePreview; Plugin = $fakeTarget; Receipt = $fakeReceipt
        Config = $fakeConfig; Candidate = $candidate; Dll = $dll
    }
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

try {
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

    $valid = New-Fixture 'success' $false
    $before = Snapshot-Fixture $valid
    if ((Invoke-Swap $valid $true) -ne 0) { throw 'Private dry-run failed.' }
    $afterDry = Snapshot-Fixture $valid
    if ($before.Receipt -cne $afterDry.Receipt -or $before.Config -cne $afterDry.Config -or
        (Compare-Object $before.Files $afterDry.Files)) { throw 'Dry-run wrote fixture files.' }
    if ((Invoke-Swap $valid $false) -ne 0) { throw 'Private rest+DLL swap failed.' }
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
    Write-Host 'Private selective rest+DLL swap passed; main Hoplite, Border Rider, Lord and config stayed byte-identical.'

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
