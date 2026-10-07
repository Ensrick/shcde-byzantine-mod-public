param([Parameter(Mandatory)][string]$PythonPath,[string]$OutputRoot='D:/CodexArtReviews/sentinel_game_ready_r67')
$ErrorActionPreference='Stop'
$repoRoot=Split-Path (Split-Path (Split-Path $PSScriptRoot))
$blender='C:/Program Files/Blender Foundation/Blender 4.4/blender.exe'
foreach($pattern in 1..7){
 $dest=Join-Path $OutputRoot "pattern_$pattern"
 New-Item -ItemType Directory -Force "$dest/logs" | Out-Null
 & $blender -b --factory-startup -t 2 --python-exit-code 1 --python "$PSScriptRoot/render_sweep.py" -- --block sweep --pattern $pattern --out $dest *> "$dest/logs/sweep.log"
 if($LASTEXITCODE){throw "R67 sweep render failed: pattern $pattern"}
 & $PythonPath "$repoRoot/art/hoplite/sprites/finish_sprites.py" --raw "$dest/raw" --out "$dest/finished" --groups sweep *> "$dest/logs/finish.log"
 if($LASTEXITCODE){throw "R67 sweep finish failed: pattern $pattern"}
 Write-Output "R67 sweep complete: pattern $pattern"
}
