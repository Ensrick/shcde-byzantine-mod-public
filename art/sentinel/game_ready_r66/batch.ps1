param([int]$Pattern=1,[string]$OutputRoot='D:/CodexArtReviews/sentinel_game_ready_r66', [switch]$Smoke, [string]$PythonPath='python', [string[]]$Blocks)
$ErrorActionPreference='Stop'
$repoRoot=Split-Path (Split-Path (Split-Path $PSScriptRoot))
$blender='C:/Program Files/Blender Foundation/Blender 4.4/blender.exe'
$python=$PythonPath
$runtimePath=Join-Path $OutputRoot 'python_path.txt'
if($PythonPath -eq 'python' -and (Test-Path -LiteralPath $runtimePath)) {
  $python=(Get-Content -LiteralPath $runtimePath -Raw).Trim()
}
if($python -eq 'python' -and (Get-Command python -ErrorAction SilentlyContinue).Source -like '*WindowsApps*') {
  throw 'Pass -PythonPath for the configured runtime; do not invoke the Windows Store alias.'
}
$blocks=@('walk','sprint','draw_level','aim_level','release_level','draw_up','aim_up','release_up','draw_down','aim_down','release_down','alert','relaxed','rest','chop','sweep','celebrate','climb','dig_placeholder','death_arrow','death_melee','death_disease')
if($PSBoundParameters.ContainsKey('Blocks')) {
  $requested=$PSBoundParameters['Blocks']
  foreach($name in $requested){if($name -notin $blocks){throw "Unknown action $name"}}
  $blocks=$requested
}
$dest=Join-Path $OutputRoot "pattern_$Pattern"
New-Item -ItemType Directory -Force "$dest/logs" | Out-Null
foreach($block in $blocks) {
  if($Pattern -gt 1) {
    $reference=Join-Path $OutputRoot "pattern_1/finished/$block/frames.json"
    while(-not (Test-Path -LiteralPath $reference)) { Start-Sleep -Seconds 5 }
  }
  $taskArgs=@('-b','--factory-startup','-t','2','--python-exit-code','1','--python',"$PSScriptRoot/render.py",'--','--block',$block,'--pattern',"$Pattern",'--out',$dest)
  if($Smoke){$taskArgs+='--smoke'}
  & $blender @taskArgs *> "$dest/logs/$block.log"
  if($LASTEXITCODE -ne 0){throw "Sentinel $block failed; see $dest/logs/$block.log"}
  & $python "$repoRoot/art/hoplite/sprites/finish_sprites.py" --raw "$dest/raw" --out "$dest/finished" --groups $block *> "$dest/logs/$block-finish.log"
  if($LASTEXITCODE -ne 0){throw "Sentinel $block finishing failed"}
  Write-Output "R66 FINISHED pattern $Pattern $block"
}
