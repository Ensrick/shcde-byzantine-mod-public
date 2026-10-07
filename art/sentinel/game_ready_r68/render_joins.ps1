param([Parameter(Mandatory)][string]$PythonPath,
 [string]$OutputRoot='D:/CodexArtReviews/sentinel_game_ready_r68')
$ErrorActionPreference='Stop'
$repoRoot=Split-Path (Split-Path (Split-Path $PSScriptRoot))
$blender='C:/Program Files/Blender Foundation/Blender 4.4/blender.exe'
$dest=Join-Path $OutputRoot 'pattern_1'
foreach($block in 'chop_to_sweep','sweep_to_chop'){
 & $blender -b --factory-startup -t 2 --python-exit-code 1 --python "$PSScriptRoot/render_joins.py" -- --block $block --pattern 1 --out $dest *> "$dest/logs/$block.log"
 if($LASTEXITCODE){throw "R68 $block join render failed"}
 & $PythonPath "$repoRoot/art/hoplite/sprites/finish_sprites.py" --raw "$dest/raw" --out "$dest/finished" --groups $block *> "$dest/logs/finish_$block.log"
 if($LASTEXITCODE){throw "R68 $block join finish failed"}
 Write-Output "R68 $block join complete"
}
