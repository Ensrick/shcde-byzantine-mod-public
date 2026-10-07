param([Parameter(Mandatory)][string]$PythonPath)
$ErrorActionPreference='Stop'
$repoRoot=Split-Path (Split-Path (Split-Path (Split-Path $PSScriptRoot)))
$blender='C:/Program Files/Blender Foundation/Blender 4.4/blender.exe'
$root='D:/CodexArtReviews/sentinel_axe_varangian_r69'
$dest="$root/pattern_1"
New-Item -ItemType Directory -Force "$dest/logs" | Out-Null
& $blender -b --factory-startup -t 2 --python-exit-code 1 --python "$PSScriptRoot/audit.py" *> "$root/audit.log"
if($LASTEXITCODE){throw 'R69 saved native audit failed'}
& $blender -b --factory-startup -t 2 --python-exit-code 1 --python "$PSScriptRoot/render.py" -- --block chop --pattern 1 --out $dest *> "$dest/logs/chop.log"
if($LASTEXITCODE){throw 'R69 current-look review render failed'}
& $PythonPath "$repoRoot/art/hoplite/sprites/finish_sprites.py" --raw "$dest/raw" --out "$dest/finished" --groups chop *> "$dest/logs/finish_chop.log"
if($LASTEXITCODE){throw 'R69 review finishing failed'}
& $PythonPath "$PSScriptRoot/review.py"
if($LASTEXITCODE){throw 'R69 review packaging failed'}
Write-Output 'R69 native four-view review complete'
