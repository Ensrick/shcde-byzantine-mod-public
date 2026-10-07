param([Parameter(Mandatory)][string]$PythonPath,[string]$OutputRoot='D:/CodexArtReviews/sentinel_game_ready_r70',
 [Parameter(Mandatory)][ValidateSet('chop','sweep','chop_to_sweep','sweep_to_chop')][string]$Block,[ValidateRange(1,7)][int]$StartPattern=1,[ValidateRange(1,7)][int]$EndPattern=7)
$ErrorActionPreference='Stop'
$repoRoot=Split-Path (Split-Path (Split-Path $PSScriptRoot))
$blender='C:/Program Files/Blender Foundation/Blender 4.4/blender.exe'
if($StartPattern -gt $EndPattern){throw 'Pattern range is reversed'}
foreach($pattern in $StartPattern..$EndPattern){
 $dest=Join-Path $OutputRoot "pattern_$pattern"
 New-Item -ItemType Directory -Force "$dest/logs" | Out-Null
 & $blender -b --factory-startup -t 2 --python-exit-code 1 --python "$PSScriptRoot/render.py" -- --block $Block --pattern $pattern --out $dest *> "$dest/logs/$Block.log"
 if($LASTEXITCODE){throw "R70 $Block pattern $pattern render failed"}
 & $PythonPath "$repoRoot/art/hoplite/sprites/finish_sprites.py" --raw "$dest/raw" --out "$dest/finished" --groups $Block *> "$dest/logs/finish_$Block.log"
 if($LASTEXITCODE){throw "R70 $Block pattern $pattern finish failed"}
 Write-Output "R70 $Block pattern $pattern complete"
}
