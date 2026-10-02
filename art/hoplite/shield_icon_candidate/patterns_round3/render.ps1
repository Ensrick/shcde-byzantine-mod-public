$ErrorActionPreference='Stop'
$repo=(Resolve-Path (Join-Path $PSScriptRoot '../../../..')).Path
$blender='C:/Program Files/Blender Foundation/Blender 4.4/blender.exe'
function Invoke-HopliteBlender($TaskArgs,$Log) {
 $p=Start-Process $blender -ArgumentList (@('--background','-t','2','--factory-startup','--python-exit-code','1')+$TaskArgs) -WorkingDirectory $repo -WindowStyle Hidden -PassThru -RedirectStandardOutput "$Log.log" -RedirectStandardError "$Log.err"
 $null=$p.Handle;$p.PriorityClass='BelowNormal';$p.WaitForExit()
 if($p.ExitCode -ne 0){Get-Content "$Log.err";Get-Content "$Log.log" -Tail 10;throw 'Shield R3 render/build failed'}
}
Invoke-HopliteBlender @('--python','art/hoplite/shield_icon_candidate/patterns_round3/build.py') "$PSScriptRoot/build"
Invoke-HopliteBlender @('--python','art/hoplite/shield_icon_candidate/patterns_round3/audit.py') "$PSScriptRoot/audit"
$env:HOPLITE_HELMET='metal';$env:HOPLITE_BEARD=''
foreach($pattern in @('tetragrammatic_cross','four_discs_cross')) {
 foreach($mode in @('detail','turn','native')) {
  $target=Join-Path $repo "art/hoplite/actions/_work/shield_cross_r3/$pattern/$mode"
  New-Item -ItemType Directory -Force -Path $target | Out-Null
  $args=@('--python','art/hoplite/shield_icon_candidate/patterns_round3/render_clip.py','--','--out',"`"$target`"",'--base',"art/hoplite/shield_icon_candidate/patterns_round3/$pattern/hoplite_$pattern.blend",'--config','art/hoplite/shield_icon_candidate/patterns_round3/sprite_config.candidate.json','--source','../medieval_guard_candidate/round3/rest.json','--action','Hoplite_B6_Rest_Relaxed_D3_Phases','--phases','22','--samples','24')
  if($mode -eq 'detail'){$args+=@('--facings','3','--shield-close')}
  elseif($mode -eq 'turn'){$args+=@('--facings','3','2','5','7','--body-close')}
  else{$args+=@('--facings','0','1','2','3','4','5','6','7','--zoom','1')}
  Invoke-HopliteBlender $args "$target/render"
  Write-Output "Rendered $pattern/$mode"
 }
}
