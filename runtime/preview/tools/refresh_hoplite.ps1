<#
.SYNOPSIS
    Refreshes the preview's Hoplite states from hoplite-actions' committed B3 files. Never starts the game.

.DESCRIPTION
    1. Picks the blocks (default: every block of art\hoplite\sprites\sprite_config.json whose B3 file,
       art\hoplite\actions\b3\<state>.json or the file named in hoplite_b3_sources.json, is committed
       with no local change; others are listed as skipped) and checks that the shared inputs
       (b1/b2/b3_common, the B3 grip, the base body, the renderer, the finisher, the config) are
       committed and unchanged. It records every input's commit. (render_sprites' own fingerprint covers
       each block's file; after changing how render_hoplite_b3.py renders, rename out\hoplite_b3\raw.)
    2. Renders each block with the shared renderer through render_hoplite_b3.py: hidden Blender 4.4,
       --background -t 2 --factory-startup, BelowNormal priority, one process at a time,
       BLENDER_USER_RESOURCES in -BlenderUser. Unchanged frames are kept (render_sprites --resume);
       when a shared input's commit changes, the earlier renders are set aside and all are redone.
    3. Finishes them with art\hoplite\sprites\finish_sprites.py (shadow, _m mask, edge refusal).
    4. Rebuilds out\units\Hoplite\body_pikeman: the v1 atlas with those slots replaced
       (build_preview_assets.py --replace).
    Writes only under runtime\preview\out\ (git-ignored) and -BlenderUser; earlier folders are renamed to
    .bak.v<n>. After successful replacement, derived backups are bounded to two generations and
    2 GiB per family; unsafe families are left alone. Install the result with install.ps1.

.PARAMETER Blocks
    Blocks to refresh, for example idle,walk,walk_x. Each must have a committed B3 file.

.PARAMETER BlenderUser
    A scratch folder for Blender's user resources.

.PARAMETER Samples
    Render samples; 0 (default) keeps the config's 64.

.PARAMETER RenderOnly
    Stop after rendering (for rendering long blocks in separate runs; a later run reuses the frames).

.EXAMPLE
    pwsh -NoProfile -File runtime\preview\tools\refresh_hoplite.ps1 -BlenderUser $env:TEMP\byz_blender_user
#>
[CmdletBinding()]
param(
    [string[]]$Blocks,
    [Parameter(Mandatory)] [string]$BlenderUser,
    [int]$Samples = 0,
    [switch]$RenderOnly
)
$ErrorActionPreference = 'Stop'
$tools = $PSScriptRoot
$preview = Split-Path $tools -Parent
. (Join-Path $preview 'common.ps1')
$repo = Split-Path (Split-Path $preview -Parent) -Parent
$sprites = Join-Path $repo 'art\hoplite\sprites'
$work = Join-Path $preview 'out\hoplite_b3'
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

# 1. Blocks and inputs ---------------------------------------------------------------------------
$shared = @('art/hoplite/actions/b1_common.py', 'art/hoplite/actions/b2_common.py', 'art/hoplite/actions/b3_common.py',
    'art/hoplite/actions/b2_death.py', 'art/hoplite/actions/b2_dig.py',
    'art/hoplite/actions/grip/power_grip_hand_local_b3.json', 'art/tools/attachment_sockets.py',
    'art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend',
    'art/shared_humanoid/candidates/uniform_scale/attachment_frames_uniform.json',
    'art/shared_humanoid/candidates/uniform_scale/gear_frames_uniform.json',
    'art/hoplite/sprites/render_sprites.py', 'art/hoplite/sprites/finish_sprites.py',
    'art/hoplite/sprites/carrier.py', 'art/hoplite/sprites/sprite_config.json')
$inputs = [ordered]@{}
foreach ($rel in $shared) {
    $commit = Get-Commit $rel
    if (-not $commit) { throw "$rel is not committed or has local changes; refresh when it is committed." }
    $inputs[$rel] = $commit
}
$config = Get-Content -LiteralPath (Join-Path $sprites 'sprite_config.json') -Raw | ConvertFrom-Json
$overrides = (Get-Content -LiteralPath (Join-Path $tools 'hoplite_b3_sources.json') -Raw | ConvertFrom-Json).blocks
$chosen = [ordered]@{}
$skipped = [ordered]@{}
$candidates = if ($Blocks.Count) { $Blocks } else { @($config.blocks.PSObject.Properties.Name) }
foreach ($block in $candidates) {
    $spec = $config.blocks.$block
    if (-not $spec) { throw "$block is not a block in sprite_config.json." }
    $rel = 'art/hoplite/actions/b3/' + (Split-Path $spec.source -Leaf)
    if ($overrides.$block) { $rel = 'art/hoplite/actions/' + $overrides.$block.source }
    $commit = $null
    if (Test-Path -LiteralPath (Join-Path $repo $rel)) { $commit = Get-Commit $rel }
    if ($commit) { $chosen[$block] = [ordered]@{ file = $rel; commit = $commit } }
    elseif ($Blocks.Count) { throw "$block has no committed B3 file ($rel)." }
    else { $skipped[$block] = $(if (Test-Path -LiteralPath (Join-Path $repo $rel)) { "$rel not committed yet" } else { 'no B3 revision yet' }) }
}
if ($chosen.Count -eq 0) { throw 'No block has a committed B3 file.' }
Write-Host ("Refreshing: {0}" -f (($chosen.Keys | ForEach-Object { "$_ ($($chosen[$_].file) @ $($chosen[$_].commit.Substring(0, 7)))" }) -join ', '))
if ($skipped.Count) { Write-Host ("Kept from v1: {0}" -f (($skipped.Keys | ForEach-Object { "$_ ($($skipped[$_]))" }) -join ', ')) }

# Earlier renders are reused only while every shared input is at the same commit.
$storage = Join-Path $tools 'storage_retention.py'
# Count the selected carrier block recipes without starting Blender.
$space = Invoke-Native 'py' (@('-3.13', '-B', $storage, 'preflight', '--path', $work,
    '--unit', 'hoplite_b3', '--width', "$($config.canvas.width)", '--height', "$($config.canvas.height)",
    '--blocks') + @($chosen.Keys))
Write-Host $space.Output
if ($space.ExitCode -ne 0) { throw "Storage preflight refused refresh: $($space.Output)" }
New-Item -ItemType Directory -Force -Path $work | Out-Null
$stampPath = Join-Path $work 'inputs.json'
$stamp = ($inputs | ConvertTo-Json -Compress)
if ((Test-Path -LiteralPath $stampPath) -and ((Get-Content -LiteralPath $stampPath -Raw).Trim() -ne $stamp)) {
    Write-Host 'A shared input changed since the last refresh: the earlier renders are set aside.'
    Set-Aside (Join-Path $work 'raw')
}
[IO.File]::WriteAllText($stampPath, $stamp, $Utf8NoBom)

# 2. Render, one hidden Blender at a time ----------------------------------------------------------
$logs = Join-Path $work 'logs'
New-Item -ItemType Directory -Force -Path $logs, $BlenderUser | Out-Null
$env:BLENDER_USER_RESOURCES = $BlenderUser
$wrapper = Join-Path $tools 'render_hoplite_b3.py'
foreach ($block in $chosen.Keys) {
    $tag = "render-$block-" + (Get-Date -Format 'yyyyMMdd-HHmmss')
    $log = Join-Path $logs "$tag.log"
    $err = Join-Path $logs "$tag.err"
    $argList = @('--background', '-t', '2', '--factory-startup', '--python-exit-code', '1',
        '--python', "`"$wrapper`"", '--', '--out', "`"$work`"", '--blocks', $block, '--resume')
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
    $done = @(Select-String -LiteralPath $log -Pattern '^## (beauty|mask) pass ' | ForEach-Object { $_.Line }) -join '; '
    Write-Host ("Rendered {0} in {1:N0} s: {2}" -f $block, ((Get-Date) - $started).TotalSeconds, $done)
}
if ($RenderOnly) { Write-Host 'Rendered only (-RenderOnly); run again without it to finish and rebuild.'; return }

# 3. Finish into a fresh folder ------------------------------------------------------------------
$frames = Join-Path $work 'frames'
Set-Aside $frames
$finish = Invoke-Native 'py' (@('-3.13', '-B', (Join-Path $sprites 'finish_sprites.py'), '--raw', (Join-Path $work 'raw'),
    '--out', $frames, '--groups') + @($chosen.Keys))
Write-Host $finish.Output
if ($finish.ExitCode -ne 0) { throw "finish_sprites.py failed (exit $($finish.ExitCode))." }

# 4. Rebuild the unit's preview pages ------------------------------------------------------------
$build = Invoke-Native 'py' @('-3.13', '-B', (Join-Path $tools 'build_preview_assets.py'), '--unit', 'Hoplite',
    '--index', (Join-Path $sprites 'index\atlas.json'), '--atlas', (Join-Path $sprites 'out\atlas\atlas.png'),
    '--mask', (Join-Path $sprites 'out\atlas\atlas_m.png'), '--replace', $frames)
Write-Host $build.Output
if ($build.ExitCode -ne 0) { throw "build_preview_assets.py failed (exit $($build.ExitCode))." }

Write-Json (Join-Path $work 'sources.json') ([ordered]@{
    refreshedAt = (Get-Date).ToString('yyyy-MM-ddTHH:mm:sszzz'); blocks = $chosen; keptFromV1 = $skipped
    sharedInputs = $inputs; samples = $(if ($Samples -gt 0) { $Samples } else { 'config (64)' })
})
foreach ($kind in @('raw', 'frames')) {
    $retention = Invoke-Native 'py' @('-3.13', '-B', $storage, 'prune', '--current', (Join-Path $work $kind),
        '--kind', $kind, '--verified-success')
    Write-Host $retention.Output
    if ($retention.ExitCode -ne 0) { Write-Warning "Backup retention failed; replacement is valid: $($retention.Output)" }
}
Write-Host 'Done. Install with: pwsh -NoProfile -ExecutionPolicy Bypass -File runtime\preview\install.ps1'
