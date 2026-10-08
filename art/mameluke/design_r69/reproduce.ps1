param([ValidateSet('downward','upward','both')][string]$Stroke='both')
$ErrorActionPreference='Stop'
$mamRunner='C:/Users/danjo/source/repos/shcde-byzantine-mod/art/varangian/gear/run_blender.ps1'
$mamStrokes=if($Stroke -eq 'both'){@('downward','upward')}else{@($Stroke)}
foreach($mamStroke in $mamStrokes){
  & $mamRunner -Script (Join-Path $PSScriptRoot 'pipeline.py') -Tag "mam_r69_${mamStroke}_reproduction" -TimeoutSec 2400 -ScriptArgs @('action=uppercut','mode=check',"stroke=$mamStroke")
}
