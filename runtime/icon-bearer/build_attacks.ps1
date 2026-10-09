# Private banks have their own slot contract; stock Healer coverage rules do not apply.
param([switch]$ReusePacked)
$ErrorActionPreference='Stop'
$repo=(Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
$tools=Join-Path $repo 'runtime\preview\tools'
$work=Join-Path $repo 'runtime\preview\out\icon_bearer_attacks'
$raw=Join-Path $work 'raw';$frames=Join-Path $work 'frames'
$atlas=Join-Path $repo 'runtime\preview\out\identity_units\IconBearerAttacks\body_bedouin_healer'
if (-not $ReusePacked) {
 if (Test-Path -LiteralPath $frames) {Rename-Item -LiteralPath $frames -NewName ('frames.bak.'+(Get-Date -Format 'yyyyMMdd-HHmmss'))}
 & py -3.13 -B (Join-Path $repo 'art\hoplite\sprites\finish_sprites.py') --raw $raw --out $frames --groups thrust cut
 if ($LASTEXITCODE -ne 0) {throw 'Attack finish failed.'}
 & py -3.13 -B (Join-Path $tools 'build_preview_assets.py') --unit IconBearerAttacks --replace $frames --max-slot 1023 `
  --out (Join-Path $repo 'runtime\preview\out\identity_units') --preserve-team-colour --team-mask-strength 1.0
 if ($LASTEXITCODE -ne 0) {throw 'Private attack pack failed.'}
}
& py -3.13 -B (Join-Path $PSScriptRoot 'checks\verify_atlas.py') $atlas
if ($LASTEXITCODE -ne 0) {throw 'Private attack bank contract failed.'}
& (Join-Path $tools 'build_identity.ps1') -Unit icon_bearer_attacks -Blocks thrust,cut -TeamColour -TeamMaskStrength 1.0 `
 -MaxSlot 1023 -SourcesOnly -Note 'Private slots: thrust0-511, cut512-1023; stock carrier coverage is inapplicable. Dedicated verify_atlas.py passed. Approved R94 thrust and R17/R19 cut scenes read only;64 phases by8facings, R19 rate0.8/full1.531250s, source team materials and R96 tint preserved.'
