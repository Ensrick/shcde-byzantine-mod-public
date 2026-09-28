# Finish the already-rendered B5 C private rest into an isolated 256-frame atlas.
# Never installs/stages game assets; fail rather than overwrite an existing candidate.
$ErrorActionPreference = 'Stop'
$rawRoot = 'runtime/preview/out/hoplite_rest_b5_lateral_raw'
$archerRoot = 'runtime/preview/out/hoplite_rest_b5_lateral_archer'
$candidateRoot = 'runtime/preview/out/hoplite_rest_b5_lateral_candidate'
$sourceAction = 'art/hoplite/actions/b5_rest_planted/lateral/rest.json'

function Require-Success { if ($LASTEXITCODE -ne 0) { throw "tool failed with exit code $LASTEXITCODE" } }
if (Test-Path -LiteralPath $archerRoot) { throw "candidate already exists: $archerRoot" }
if (Test-Path -LiteralPath $candidateRoot) { throw "candidate already exists: $candidateRoot" }
if (-not (Test-Path -LiteralPath "$rawRoot/raw/rest_private/frames.json")) {
    throw 'B5 full 256-frame Blender render has not completed'
}

py -3.13 -B art/hoplite/sprites/finish_sprites.py --raw "$rawRoot/raw" --out "$rawRoot/frames" --groups rest_private
Require-Success
py -3.13 -B art/hoplite/sprites/candidates/archer_colour/recolour_frames.py --source $rawRoot --out $archerRoot --expected-frames 256
Require-Success
py -3.13 -B runtime/preview/tools/build_preview_assets.py --unit Hoplite --replace "$archerRoot/frames" --max-slot 255 --preserve-team-colour --team-mask-strength 1.0 --sprite-scale 0.9 --out "$archerRoot/units"
Require-Success
py -3.13 -B art/hoplite/sprites/candidates/darker_colour/make_candidate.py --source $archerRoot --out $candidateRoot --file body_pikeman_rest --expected-frames 256
Require-Success
py -3.13 -B runtime/preview/tools/build_preview_assets.py --unit Hoplite --replace "$candidateRoot/frames" --max-slot 255 --preserve-team-colour --team-mask-strength 1.0 --sprite-scale 0.9 --out "$candidateRoot/units"
Require-Success
py -3.13 -B art/hoplite/sprites/candidates/darker_colour/check_candidate.py --source $archerRoot --candidate $candidateRoot --file body_pikeman_rest
Require-Success
Copy-Item -LiteralPath "$rawRoot/raw" -Destination "$candidateRoot/raw" -Recurse
py -3.13 -B runtime/preview/tools/check_hoplite_rest_8f_atlas.py --root $candidateRoot --action-source $sourceAction --action-name Hoplite_B5_Rest_Lateral_Phases --phase1-reference runtime/preview/out/hoplite_rest_8f_darker_candidate --review
Require-Success
Write-Output "VERIFIED CANDIDATE $candidateRoot/units/Hoplite/body_pikeman_rest"
