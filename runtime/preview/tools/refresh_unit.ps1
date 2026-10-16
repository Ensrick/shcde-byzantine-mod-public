<#
.SYNOPSIS
    Renders a unit's committed Blender actions into the preview (the Vanguard, and later units). Never
    starts the game.

.DESCRIPTION
    For the unit module tools\unit_<Unit>.py:
    1. Checks that the unit's inputs (its INPUTS: the .blend and the reports its maps come from) and the
       shared ones (the Hoplite sprite config and renderer, finish_sprites.py, anim_cookbook.py) are
       committed with no local change, and records their commits.
    2. Renders each block through render_unit_sprites.py in hidden Blender 4.4 (--background -t 2
       --factory-startup, BelowNormal priority, one process at a time, BLENDER_USER_RESOURCES in
       -BlenderUser). Frames already rendered from the same inputs are kept (--resume).
    3. Writes the alpha-only raw masks (alpha_masks.py) and finishes the frames with
       art\hoplite\sprites\finish_sprites.py (shadow, _m mask, edge refusal).
    4. Builds out\units\<Unit>\<file> from those frames alone (build_preview_assets.py, no base atlas);
       the carrier's other slots keep the stock frames in the game.
    Writes only under runtime\preview\out\ and -BlenderUser. After successful replacement, derived
    backups are bounded to two generations and 2 GiB per family; unsafe families are left alone.
    Install the result with install.ps1.

.EXAMPLE
    pwsh -NoProfile -File runtime\preview\tools\refresh_unit.ps1 -Unit vanguard -BlenderUser $env:TEMP\byz_blender_user
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory)] [string]$Unit,
    [string[]]$Blocks,
    [Parameter(Mandatory)] [string]$BlenderUser,
    [int]$Samples = 0,
    [switch]$RenderOnly,
    # finish and build only, from blocks rendered earlier (for example by parallel -RenderOnly runs)
    [switch]$SkipRender
)
$ErrorActionPreference = 'Stop'
$tools = $PSScriptRoot
$preview = Split-Path $tools -Parent
. (Join-Path $preview 'common.ps1')
$repo = Split-Path (Split-Path $preview -Parent) -Parent
$sprites = Join-Path $repo 'art\hoplite\sprites'
$blender = 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe'
$Blocks = @($Blocks | ForEach-Object { $_ -split ',' } | Where-Object { $_ })

function Get-Commit([string]$relative) {
    # The last commit of a tracked file with no local change, else $null.
    $tracked = (Invoke-Native 'git' @('-C', $repo, 'ls-files', '--error-unmatch', '--', $relative)).ExitCode -eq 0
    $status = (Invoke-Native 'git' @('-C', $repo, 'status', '--porcelain', '--', $relative)).Output.Trim()
    if (-not $tracked -or $status) { return $null }
    (Invoke-Native 'git' @('-C', $repo, 'log', '-1', '--format=%H', '--', $relative)).Output.Trim()
}

function Set-Aside([string]$folder) {
    if (-not (Test-Path -LiteralPath $folder)) { return }
    $version = Invoke-Native 'py' @('-3.13', '-B', (Join-Path $tools 'storage_retention.py'),
        'next-version', '--parent', (Split-Path $folder -Parent), '--basename', (Split-Path $folder -Leaf))
    if ($version.ExitCode -ne 0) { throw "Could not allocate a backup generation: $($version.Output)" }
    $n = [long]$version.Output.Trim()
    Rename-Item -LiteralPath $folder -NewName ((Split-Path $folder -Leaf) + ".bak.v$n")
}

# 1. The unit and its inputs ----------------------------------------------------------------------
$info = Invoke-Native 'py' @('-3.13', '-B', (Join-Path $tools 'unit_info.py'), $Unit)
if ($info.ExitCode -ne 0) { throw "No preview unit '$Unit': $($info.Output)" }
$spec = $info.Output | ConvertFrom-Json
if (-not $Blocks.Count) { $Blocks = @($spec.blocks) }
foreach ($block in $Blocks) { if ($spec.blocks -notcontains $block) { throw "$block is not a $($spec.unit) block ($($spec.blocks -join ', '))." } }
$inputs = [ordered]@{}
$shared = @('art/hoplite/sprites/sprite_config.json', 'art/hoplite/sprites/render_sprites.py',
    'art/hoplite/sprites/finish_sprites.py', 'art/tools/anim_cookbook.py')
foreach ($rel in @($spec.inputs) + $shared) {
    $commit = Get-Commit $rel
    if (-not $commit) { throw "$rel is not committed or has local changes; refresh when it is committed." }
    $inputs[$rel] = $commit
}
Write-Host ("{0} on {1}: blocks {2}" -f $spec.unit, $spec.file, ($Blocks -join ', '))
$work = Join-Path $preview ('out\' + $Unit)
$storage = Join-Path $tools 'storage_retention.py'
$canvas = (Get-Content -LiteralPath (Join-Path $sprites 'sprite_config.json') -Raw | ConvertFrom-Json).canvas
# Count the selected block recipes without starting Blender.
$space = Invoke-Native 'py' (@('-3.13', '-B', $storage, 'preflight', '--path', $work,
    '--unit', $Unit, '--width', "$($canvas.width)", '--height', "$($canvas.height)", '--blocks') + $Blocks)
Write-Host $space.Output
if ($space.ExitCode -ne 0) { throw "Storage preflight refused refresh: $($space.Output)" }
New-Item -ItemType Directory -Force -Path $work | Out-Null

# 2. Render, one hidden Blender at a time ----------------------------------------------------------
$logs = Join-Path $work 'logs'
New-Item -ItemType Directory -Force -Path $logs, $BlenderUser | Out-Null
$env:BLENDER_USER_RESOURCES = $BlenderUser
$renderer = Join-Path $tools 'render_unit_sprites.py'
foreach ($block in $(if ($SkipRender) { @() } else { $Blocks })) {
    # the unit's author may be committing while this runs: each block renders from the checked commit
    foreach ($rel in @($spec.inputs)) {
        if ((Get-Commit $rel) -ne $inputs[$rel]) { throw "$rel changed during the refresh (before $block); run it again." }
    }
    $tag = "render-$block-" + (Get-Date -Format 'yyyyMMdd-HHmmss')
    $log = Join-Path $logs "$tag.log"
    $err = Join-Path $logs "$tag.err"
    $argList = @('--background', '-t', '2', '--factory-startup', '--python-exit-code', '1',
        '--python', "`"$renderer`"", '--', '--unit', $Unit, '--out', "`"$work`"", '--blocks', $block, '--resume')
    if ($Samples -gt 0) { $argList += @('--samples', "$Samples") }
    $started = Get-Date
    $p = Start-Process -FilePath $blender -ArgumentList $argList -NoNewWindow -PassThru `
        -RedirectStandardOutput $log -RedirectStandardError $err
    $null = $p.Handle
    try { $p.PriorityClass = 'BelowNormal' } catch { Write-Warning "Could not lower Blender's priority: $_" }
    $p.WaitForExit()
    if ($p.ExitCode -ne 0) {
        Get-Content -LiteralPath $log -Tail 25
        Get-Content -LiteralPath $err -Tail 25
        throw "Blender failed on $block (exit $($p.ExitCode)); log $log"
    }
    $done = @(Select-String -LiteralPath $log -Pattern '^## (geometry|beauty pass) ' | ForEach-Object { $_.Line }) -join '; '
    Write-Host ("Rendered {0} in {1:N0} s: {2}" -f $block, ((Get-Date) - $started).TotalSeconds, $done)
}
if ($RenderOnly) { Write-Host 'Rendered only (-RenderOnly); run again without it to finish and rebuild.'; return }

# 3. Raw masks and finish into a fresh folder ---------------------------------------------------------
$raw = Join-Path $work 'raw'
# every block must come from the unit's .blend as it is now (parallel or earlier runs included)
$blendSha = (Get-FileHash -LiteralPath (Join-Path $repo $spec.inputs[0]) -Algorithm SHA256).Hash.ToLowerInvariant()
foreach ($block in $Blocks) {
    $manifest = Join-Path (Join-Path $raw $block) 'frames.json'
    if (-not (Test-Path -LiteralPath $manifest)) { throw "$block has not been rendered ($manifest)." }
    $made = (Get-Content -LiteralPath $manifest -Raw | ConvertFrom-Json).frames[0].source.sha256
    if ($made -ne $blendSha) { throw "$block was rendered from another version of $($spec.inputs[0]); render it again." }
}
$masks = Invoke-Native 'py' (@('-3.13', '-B', (Join-Path $tools 'alpha_masks.py'), '--raw', $raw, '--groups') + $Blocks)
Write-Host $masks.Output
if ($masks.ExitCode -ne 0) { throw "alpha_masks.py failed (exit $($masks.ExitCode))." }
$frames = Join-Path $work 'frames'
Set-Aside $frames
$finish = Invoke-Native 'py' (@('-3.13', '-B', (Join-Path $sprites 'finish_sprites.py'), '--raw', $raw, '--out', $frames,
    '--groups') + $Blocks)
Write-Host $finish.Output
if ($finish.ExitCode -ne 0) { throw "finish_sprites.py failed (exit $($finish.ExitCode))." }

# 4. Build the unit's preview pages from these frames alone ------------------------------------------
$build = Invoke-Native 'py' @('-3.13', '-B', (Join-Path $tools 'build_preview_assets.py'), '--unit', $spec.unit,
    '--replace', $frames, '--max-slot', "$($spec.maxSlot)")
Write-Host $build.Output
if ($build.ExitCode -ne 0) { throw "build_preview_assets.py failed (exit $($build.ExitCode))." }

Write-Json (Join-Path $work 'sources.json') ([ordered]@{
    refreshedAt = (Get-Date).ToString('yyyy-MM-ddTHH:mm:sszzz'); unit = $spec.unit; file = $spec.file
    blocks = $Blocks; inputs = $inputs; samples = $(if ($Samples -gt 0) { $Samples } else { 'config (64)' })
})
foreach ($kind in @('raw', 'frames')) {
    $retention = Invoke-Native 'py' @('-3.13', '-B', $storage, 'prune', '--current', (Join-Path $work $kind),
        '--kind', $kind, '--verified-success')
    Write-Host $retention.Output
    if ($retention.ExitCode -ne 0) { Write-Warning "Backup retention failed; replacement is valid: $($retention.Output)" }
}
Write-Host 'Done. Install with: pwsh -NoProfile -ExecutionPolicy Bypass -File runtime\preview\install.ps1'
