# Dedicated private cheer contract; do not replace any existing Healer slots.
param([switch]$ReusePacked)
$ErrorActionPreference='Stop'
$repo=(Resolve-Path (Join-Path $PSScriptRoot '../..')).Path
$tools=Join-Path $repo 'runtime/preview/tools'
$work=Join-Path $repo 'runtime/preview/out/icon_bearer_victory'
$atlas=Join-Path $repo 'runtime/preview/out/identity_units/IconBearerVictory/body_bedouin_healer'
if(-not $ReusePacked){
 & py -3.13 -B (Join-Path $repo 'art/hoplite/sprites/finish_sprites.py') --raw (Join-Path $work 'raw') --out (Join-Path $work 'frames') --groups victory
 if($LASTEXITCODE){throw 'Victory finishing failed.'}
 & py -3.13 -B (Join-Path $tools 'build_preview_assets.py') --unit IconBearerVictory --replace (Join-Path $work 'frames') --max-slot 1087 --out (Join-Path $repo 'runtime/preview/out/identity_units') --preserve-team-colour --team-mask-strength 1.0
 if($LASTEXITCODE){throw 'Victory packing failed.'}
}
& py -3.13 -B (Join-Path $PSScriptRoot 'checks/verify_victory_atlas.py') $atlas
if($LASTEXITCODE){throw 'Victory atlas contract failed.'}
& (Join-Path $tools 'build_identity.ps1') -Unit icon_bearer_victory -Blocks victory -TeamColour -TeamMaskStrength 1.0 -MaxSlot 1087 -SourcesOnly -Note 'Author-approved exact R11 cheer f85..220 inclusive, 136 phases at30fps x eight facings. Full native banner/cape recovery, source materials R96 .374 and original shadow policy. Dedicated private bank; no Healer state7 or shared/native slots changed.'
