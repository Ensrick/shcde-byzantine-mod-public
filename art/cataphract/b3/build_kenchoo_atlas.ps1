# Pack the complete Kenchoo render into an isolated Cataphract identity atlas.
# Run only after both candidate Blender render processes have finished.
# The Python preflight validates all raw frames before the first file is changed.
# From the repository root:
#   pwsh -NoProfile -File art/cataphract/b3/build_kenchoo_atlas.ps1
$ErrorActionPreference = 'Stop'
$packer = Join-Path $PSScriptRoot 'pack_kenchoo_identity.py'
& py -3.13 -B $packer
if ($LASTEXITCODE -ne 0) { throw "Kenchoo candidate atlas pack failed ($LASTEXITCODE)." }
