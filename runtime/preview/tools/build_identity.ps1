<#
.SYNOPSIS
    Build rendered blocks into a unit's git-ignored identity atlas: runtime/preview/out/identity_units/<Unit>/<file>/
    with coverage.json beside the manifest, and sources.json (inputs, the prepared gear the frames show) beside it.

.DESCRIPTION
    The blocks come from render_identity_sprites.py (or render_unit_sprites.py) under runtime/preview/out/<Unit>/raw:
    1. Every block must come from its .blend as that file is now (each block's frames.json names its own).
    2. Blocks without a rendered team mask get alpha-only masks (alpha_masks.py); blocks with one keep it.
    3. finish_sprites.py (shadow, the game's _m mask), then build_preview_assets.py; with -TeamColour the mask's red is
       kept at strength 0.76 (--preserve-team-colour --team-mask-strength 0.76), otherwise zeroed.
    4. identity_coverage.py; identity_gear.py merges the blocks' prepared gear files with their registry keys.
    Renames, never deletes: an earlier frames folder, atlas or sources.json is set aside as .bak.v<n>.

.PARAMETER Unit
    The unit module (unit_<Unit>.py): the atlas's unit, file and highest slot, and the raw folder out/<Unit>/raw.
.PARAMETER Blocks
    The blocks to build, all of them for a full atlas.
.PARAMETER AlsoUnits
    Other unit modules whose blocks were rendered into the same raw folder (their inputs are recorded too).
.PARAMETER AtlasUnit
    The atlas's unit folder instead of the module's (the Varangian's loadouts: Varangian/<loadout>).
.PARAMETER FramesName
    The finished frames' folder under out/<Unit>/ (default frames; the Varangian's loadouts: frames_<loadout>).
.PARAMETER TeamColour
    Keep the rendered team mask (every team-colour block must have one).
.PARAMETER TeamMaskStrength
    The kept mask's strength (default 0.76). The Icon Bearer's team cloth was tuned for 0.94
    (art/icon_bearer/review/team_cloth_r35 contract: 0.76 washes its colours out).
.PARAMETER MaxSlot
    The atlas's highest slot, where it holds slots above the carrier file's (the Vanguard's relaxed-idle clips,
    2428-3195: runtime/units/IDLE_CLIPS.md); otherwise the module's MAX_SLOT.
.PARAMETER SourcesOnly
    Write sources.json again for the atlas already built from these blocks (it must hold exactly their frames), without
    finishing or packing: after an input's commit changes nothing the frames show, or to add a -Note.
.PARAMETER Note
    A line for sources.json ("buildNote"): how the frames were rendered, where the record alone can't say it.

.EXAMPLE
    pwsh -NoProfile -File runtime\preview\tools\build_identity.ps1 -Unit cataphract -TeamColour `
        -Blocks walk_A,walk_B,gallop_A,gallop_B,idle_A,idle_B,celebrate_A,celebrate_B,melee_A,melee_B,deathA,deathB
#>
param([Parameter(Mandatory)] [string]$Unit, [Parameter(Mandatory)] [string[]]$Blocks, [string[]]$AlsoUnits = @(),
      [string]$AtlasUnit, [string]$FramesName = 'frames', [switch]$TeamColour, [double]$TeamMaskStrength = 0.76, [int]$MaxSlot = 0,
      [switch]$SourcesOnly, [string]$Note)
$ErrorActionPreference = 'Stop'
$tools = $PSScriptRoot
$repo = (Resolve-Path (Join-Path $tools '..\..\..')).Path
# a comma list passed through -File arrives as one string
$Blocks = @($Blocks | ForEach-Object { $_ -split ',' } | Where-Object { $_ })
$AlsoUnits = @($AlsoUnits | ForEach-Object { $_ -split ',' } | Where-Object { $_ })
$spec = (& py -3.13 -B (Join-Path $tools 'unit_info.py') $Unit) | ConvertFrom-Json
$atlasUnit = if ($AtlasUnit) { $AtlasUnit } else { $spec.unit }
$work = Join-Path $repo "runtime\preview\out\$Unit"
$raw = Join-Path $work 'raw'
$identity = Join-Path $repo 'runtime\preview\out\identity_units'

function Set-Aside([string]$path) {
    if (-not (Test-Path -LiteralPath $path)) { return }
    $n = 1
    while (Test-Path -LiteralPath "$path.bak.v$n") { $n++ }
    Rename-Item -LiteralPath $path -NewName ((Split-Path $path -Leaf) + ".bak.v$n")
    Write-Host "set aside $path as .bak.v$n"
}

$shas = @{}
$alphaOnly = @()
$teamBlocks = @()
$counts = @{}
$environments = [ordered]@{}
foreach ($block in $Blocks) {
    $manifest = Join-Path (Join-Path $raw $block) 'frames.json'
    if (-not (Test-Path -LiteralPath $manifest)) { throw "$block has not been rendered ($manifest)." }
    $m = Get-Content -LiteralPath $manifest -Raw | ConvertFrom-Json
    $counts[$block] = @($m.frames).Count
    if ($m.environment) { $environments[$block] = $m.environment }
    $source = $m.frames[0].source
    if (-not $shas.ContainsKey($source.source)) {
        $shas[$source.source] = (Get-FileHash -LiteralPath (Join-Path $repo $source.source) -Algorithm SHA256).Hash.ToLowerInvariant()
    }
    if ($source.sha256 -ne $shas[$source.source]) { throw "$block was rendered from another version of $($source.source)." }
    if ($m.team_colour -and $m.team_colour.mask -eq 'rendered') {
        $teamBlocks += $block
        $team = 'team mask rendered: ' + ($m.team_colour.materials -join ', ')
    } else {
        $alphaOnly += $block
        $team = 'no team colour'
    }
    Write-Host ("{0}: {1} frames from {2} ({3}), written {4}; {5}" -f $block, @($m.frames).Count, $source.source,
        $source.unit_module, $m.written, $team)
}
if ($TeamColour -and -not $teamBlocks.Count) { throw '-TeamColour, but no block has a rendered team mask.' }
if ($teamBlocks.Count -and -not $TeamColour) { throw "Blocks $($teamBlocks -join ', ') have team masks: build with -TeamColour." }
$atlas = Join-Path (Join-Path $identity $atlasUnit) $spec.file
if ($SourcesOnly) {
    # the atlas already built must hold exactly these blocks' frames (its manifest's framesFrom)
    $built = (Get-Content -LiteralPath (Join-Path $atlas 'manifest.json') -Raw | ConvertFrom-Json).framesFrom
    $have = @{}
    $built.PSObject.Properties | ForEach-Object { $have[$_.Name] = [int]$_.Value }
    $differ = @($Blocks | Where-Object { $have[$_] -ne $counts[$_] }) + @($have.Keys | Where-Object { $_ -notin $Blocks })
    if ($differ.Count) { throw "-SourcesOnly: the atlas at $atlas was not built from these blocks ($($differ -join ', '))." }
    Write-Host "sources only: the atlas holds the $($Blocks.Count) blocks' frames"
} else {
    if ($alphaOnly.Count) {
        & py -3.13 -B (Join-Path $tools 'alpha_masks.py') --raw $raw --groups @alphaOnly
        if ($LASTEXITCODE -ne 0) { throw "alpha_masks.py failed ($LASTEXITCODE)" }
    }
    $frames = Join-Path $work $FramesName
    Set-Aside $frames
    & py -3.13 -B (Join-Path $repo 'art\hoplite\sprites\finish_sprites.py') --raw $raw --out $frames --groups @Blocks
    if ($LASTEXITCODE -ne 0) { throw "finish_sprites.py failed ($LASTEXITCODE)" }
    # the earlier atlas goes to out/old/identity_units/<unit>/ first: the packer's own set-aside would put a deeper
    # atlas's (Varangian/<loadout>) under identity_units/old/, where it would read as a unit folder
    if (Test-Path -LiteralPath $atlas) {
        $oldRoot = Join-Path $repo "runtime\preview\out\old\identity_units\$atlasUnit"
        New-Item -ItemType Directory -Force -Path $oldRoot | Out-Null
        $n = 1
        while (Test-Path -LiteralPath (Join-Path $oldRoot "$($spec.file).bak.v$n")) { $n++ }
        Move-Item -LiteralPath $atlas -Destination (Join-Path $oldRoot "$($spec.file).bak.v$n")
        Write-Host "set aside the earlier atlas as out\old\identity_units\$atlasUnit\$($spec.file).bak.v$n"
    }
    $top = if ($MaxSlot -gt 0) { $MaxSlot } else { $spec.maxSlot }
    $pack = @('--unit', $atlasUnit, '--replace', $frames, '--max-slot', "$top", '--out', $identity)
    if ($TeamColour) { $pack += @('--preserve-team-colour', '--team-mask-strength', "$TeamMaskStrength") }
    & py -3.13 -B (Join-Path $tools 'build_preview_assets.py') @pack
    if ($LASTEXITCODE -ne 0) { throw "build_preview_assets.py failed ($LASTEXITCODE)" }
    & py -3.13 -B (Join-Path $tools 'identity_coverage.py') $atlas
    if ($LASTEXITCODE -ne 0) { throw "identity_coverage.py failed ($LASTEXITCODE)" }
}

$inputs = [ordered]@{}
$modules = @($Unit) + $AlsoUnits
$rels = @()
foreach ($u in $modules) {
    $s = (& py -3.13 -B (Join-Path $tools 'unit_info.py') $u) | ConvertFrom-Json
    $rels += @($s.inputs) + @("runtime/preview/tools/unit_$u.py")
}
$rels += @('runtime/preview/tools/render_identity_sprites.py', 'runtime/preview/tools/render_unit_sprites.py',
    'runtime/preview/tools/build_identity.ps1', 'runtime/preview/tools/identity_gear.py')
foreach ($rel in ($rels | Select-Object -Unique)) {
    $commit = (& git -C $repo log -1 --format=%h -- $rel)
    $dirty = [bool](& git -C $repo status --porcelain -- $rel)
    $inputs[$rel] = [ordered]@{ commit = $commit; localChanges = $dirty
        sha256 = (Get-FileHash -LiteralPath (Join-Path $repo $rel) -Algorithm SHA256).Hash.ToLowerInvariant() }
}
$gearJson = (& py -3.13 -B (Join-Path $tools 'identity_gear.py') $raw @Blocks)
if ($LASTEXITCODE -ne 0) { throw "identity_gear.py failed ($LASTEXITCODE): $gearJson" }
$gear = ConvertFrom-Json ($gearJson -join "`n") -NoEnumerate      # a list, [] when the frames show no prepared gear
foreach ($g in $gear) {
    Write-Host ("gear {0} {1} ({2})" -f $(if ($g.registry) { $g.registry } else { '(no registry key)' }), $g.path,
        $g.sha256.Substring(0, 12))
}
$src = Join-Path (Join-Path $identity $atlasUnit) 'sources.json'
Set-Aside $src
$record = [ordered]@{
    builtAt = (Get-Date).ToString('yyyy-MM-ddTHH:mm:sszzz'); unit = $atlasUnit; file = $spec.file; blocks = $Blocks
    modules = $modules; inputs = $inputs; gear = $gear; samples = 'config (64)'
    head = (& git -C $repo rev-parse --short HEAD)
    teamColour = $(if ($TeamColour) { "mask red from the rendered team mask pass, packed at strength $TeamMaskStrength" } else { 'none (mask red zeroed)' })
    note = ('localChanges: the working copy differed from its commit when the atlas was built; a unit module that ' +
        'reads committed data (git HEAD) is unaffected. gear: every prepared third-party gear file the frames show ' +
        '(path, sha256, key, registry: the key in tools/release/third_party_models.json); [] when none')
}
# the unit switches the renderer saw (each block's frames.json "environment", from render_identity_sprites.py)
if ($environments.Count) { $record['renderEnvironment'] = $environments }
if ($Note) { $record['buildNote'] = $Note }
if ($SourcesOnly) { $record['sourcesOnly'] = 'written again for the atlas already built; its pages were not rebuilt' }
$record | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath $src -Encoding utf8NoBOM
Write-Host "Done: $atlasUnit/$($spec.file)"
