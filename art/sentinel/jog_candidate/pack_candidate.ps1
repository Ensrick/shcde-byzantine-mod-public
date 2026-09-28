<# Finish a headlessly rendered Sentinel run and repack against the exact installed atlas. No install. #>
[CmdletBinding()]
param([ValidateSet('grounded','double')][string]$Variant = 'grounded')
$ErrorActionPreference = 'Stop'
$repo = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../../..')).Path
$work = Join-Path $repo "runtime/preview/out/sentinel_${Variant}_candidate"
$raw = Join-Path $work 'raw'
$frames = Join-Path $work 'frames'
$packed = Join-Path $work 'packed'
$run = Join-Path $raw 'run/frames.json'
if (-not (Test-Path -LiteralPath $run -PathType Leaf)) { throw "Run render is incomplete: $run" }
$manifest = Get-Content -LiteralPath $run -Raw | ConvertFrom-Json
if (@($manifest.frames).Count -ne 256) { throw 'Run render must contain 256 complete frames.' }

& py -3.13 -B (Join-Path $repo 'runtime/preview/tools/alpha_masks.py') --raw $raw --groups run
if ($LASTEXITCODE -ne 0) { throw 'alpha_masks failed' }
& py -3.13 -B (Join-Path $repo 'art/hoplite/sprites/finish_sprites.py') --raw $raw --out $frames --groups run
if ($LASTEXITCODE -ne 0) { throw 'finish_sprites failed' }
$index = Join-Path $work 'installed_base_index.json'
& py -3.13 -B (Join-Path $PSScriptRoot 'prepare_installed_base.py') --raw-manifest $run --out $index
if ($LASTEXITCODE -ne 0) { throw 'installed base verification failed' }

$receipt = Get-Content -LiteralPath (Join-Path $repo 'runtime/units/installed.json') -Raw | ConvertFrom-Json
$base = Join-Path $receipt.game 'BepInEx/plugins/ByzantineUnits/units/Sentinel/body_archer'
& py -3.13 -B (Join-Path $repo 'runtime/preview/tools/build_preview_assets.py') `
    --unit Sentinel --index $index `
    --atlas (Join-Path $base 'page0.png') --mask (Join-Path $base 'page0_m.png') `
    --replace $frames --out $packed --preserve-team-colour
if ($LASTEXITCODE -ne 0) { throw 'candidate repack failed' }
& py -3.13 -B (Join-Path $PSScriptRoot 'verify_candidate.py') --candidate (Join-Path $packed 'Sentinel/body_archer')
if ($LASTEXITCODE -ne 0) { throw 'candidate verification failed' }
Write-Host 'Candidate only: no game files or installed receipt were changed.'
