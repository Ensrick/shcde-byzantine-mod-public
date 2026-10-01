param([ValidateSet('fit','before-fit','run-close','run-game','walk-fit','rest-fit')][string]$Mode='fit')
$ErrorActionPreference='Stop'
$repo=(Resolve-Path (Join-Path $PSScriptRoot '../../../..')).Path
$target=Join-Path $repo "art/hoplite/actions/_work/medieval_guard_round3/$Mode"
New-Item -ItemType Directory -Force -Path $target | Out-Null
$env:HOPLITE_HELMET='metal';$env:HOPLITE_BEARD=''
$source='../medieval_guard_candidate/round3/run.json';$action='Hoplite_Run_Phases'
$base='art/hoplite/medieval_guard_candidate/round3/hoplite_guard_refit_r3.blend'
if($Mode -eq 'before-fit'){$source='run_candidate/round2/run.json';$base='art/hoplite/medieval_guard_candidate/round2/hoplite_guard_refit_r2.blend'}
if($Mode -eq 'walk-fit'){$source='../medieval_guard_candidate/round3/walk.json';$action='Hoplite_B3_Walk_Phases'}
if($Mode -eq 'rest-fit'){$source='../medieval_guard_candidate/round3/rest.json';$action='Hoplite_B6_Rest_Relaxed_D3_Phases'}
$taskArgs=@('--background','-t','2','--factory-startup','--python-exit-code','1','--python','art/hoplite/review/tools/atlas_clip.py','--',
 '--out',"`"$target`"",'--base',$base,'--source',$source,'--action',$action,'--samples','16')
if($Mode -eq 'run-game'){$taskArgs+=@('--facings','2','--zoom','2')}
elseif($Mode -eq 'run-close'){$taskArgs+=@('--facings','1','2','3','7','--body-close','--hide-shield')}
elseif($Mode -eq 'walk-fit'){$taskArgs+=@('--phases','0','4','8','12','--facings','1','2','3','7','--body-close','--hide-shield')}
elseif($Mode -eq 'rest-fit'){$taskArgs+=@('--phases','20','--facings','1','2','3','7','--body-close','--hide-shield')}
else{$taskArgs+=@('--phases','0','--facings','1','2','3','7','--body-close','--hide-shield')}
$p=Start-Process 'C:/Program Files/Blender Foundation/Blender 4.4/blender.exe' -ArgumentList $taskArgs -WorkingDirectory $repo -WindowStyle Hidden -PassThru -RedirectStandardOutput "$target/render.log" -RedirectStandardError "$target/render.err"
$null=$p.Handle;$p.PriorityClass='BelowNormal';$p.WaitForExit()
Get-Content "$target/render.log" -Tail 5
if($p.ExitCode -ne 0){Get-Content "$target/render.err";throw 'R3 preview failed'}
