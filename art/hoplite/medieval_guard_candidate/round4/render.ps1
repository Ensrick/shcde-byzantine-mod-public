param([ValidateSet('fit','equipped','run','game')][string]$Mode='fit')
$ErrorActionPreference='Stop'
$repo=(Resolve-Path (Join-Path $PSScriptRoot '../../../..')).Path
$target=Join-Path $repo "art/hoplite/actions/_work/medieval_guard_round4/$Mode"
New-Item -ItemType Directory -Force -Path $target | Out-Null
$env:HOPLITE_HELMET='metal';$env:HOPLITE_BEARD=''
$taskArgs=@('--background','-t','2','--factory-startup','--python-exit-code','1','--python','art/hoplite/review/tools/atlas_clip.py','--',
 '--out',"`"$target`"",'--base','art/hoplite/medieval_guard_candidate/round4/hoplite_guard_no_shoulders_r4.blend',
 '--source','../medieval_guard_candidate/round3/run.json','--action','Hoplite_Run_Phases','--samples','16')
if($Mode -eq 'fit'){$taskArgs+=@('--phases','0','--facings','3','2','1','7','--body-close','--hide-shield')}
elseif($Mode -eq 'equipped'){$taskArgs+=@('--phases','0','--facings','2','1','5','6','--body-close')}
elseif($Mode -eq 'run'){$taskArgs+=@('--facings','2','--body-close')}
else{$taskArgs+=@('--facings','2','--zoom','2')}
$p=Start-Process 'C:/Program Files/Blender Foundation/Blender 4.4/blender.exe' -ArgumentList $taskArgs -WorkingDirectory $repo -WindowStyle Hidden -PassThru -RedirectStandardOutput "$target/render.log" -RedirectStandardError "$target/render.err"
$null=$p.Handle;$p.PriorityClass='BelowNormal';$p.WaitForExit();Get-Content "$target/render.log" -Tail 5
if($p.ExitCode -ne 0){Get-Content "$target/render.err";throw 'R4 preview failed'}
