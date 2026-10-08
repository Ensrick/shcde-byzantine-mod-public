param([ValidateSet('medium','downward','all')][string]$Stroke='all',[switch]$Render,[switch]$Bake)
$ErrorActionPreference='Stop'
$mamRoot=$PSScriptRoot
$runner='C:/Users/danjo/source/repos/shcde-byzantine-mod/art/varangian/gear/run_blender.ps1'
& $runner -Script (Join-Path $mamRoot 'inventory.py') -Tag mam_r67_inventory_reproduction -TimeoutSec 900
$mamStrokes=if($Stroke -eq 'all'){@('medium','downward')}else{@($Stroke)}
foreach($mamStroke in $mamStrokes){
  $mamArgs=@('action=overhand','mode=check',"stroke=$mamStroke",'views=right+front_right+arm')
  & $runner -Script (Join-Path $mamRoot 'melee.py') -Tag "mam_r67_${mamStroke}_check" -TimeoutSec 1800 -ScriptArgs $mamArgs
  if($Render){& $runner -Script (Join-Path $mamRoot 'render.py') -Tag "mam_r67_${mamStroke}_render" -TimeoutSec 1800 -ScriptArgs $mamArgs}
  if($Bake){& $runner -Script (Join-Path $mamRoot 'bake.py') -Tag "mam_r67_${mamStroke}_bake" -TimeoutSec 1800 -ScriptArgs $mamArgs}
}
