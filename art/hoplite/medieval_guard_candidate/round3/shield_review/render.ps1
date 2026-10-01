param([switch]$Proof)
$ErrorActionPreference='Stop'
$repo=(Resolve-Path (Join-Path $PSScriptRoot '../../../../..')).Path
$kind=if($Proof){'proof'}else{'run'}
$target=Join-Path $repo "art/hoplite/actions/_work/medieval_guard_round3/shield-$kind"
New-Item -ItemType Directory -Force -Path $target | Out-Null
$env:HOPLITE_HELMET='metal';$env:HOPLITE_BEARD=''
$taskArgs=@('--background','-t','2','--factory-startup','--python-exit-code','1','--python','art/hoplite/review/tools/atlas_clip.py','--',
 '--out',"`"$target`"",'--base','art/hoplite/medieval_guard_candidate/round3/hoplite_guard_refit_r3.blend',
 '--source','../medieval_guard_candidate/round3/run.json','--action','Hoplite_Run_Phases','--samples','16','--body-close')
if($Proof){$taskArgs+=@('--phases','0','--facings','2','1','5','6')}
else{$taskArgs+=@('--facings','2','6')}
$p=Start-Process 'C:/Program Files/Blender Foundation/Blender 4.4/blender.exe' -ArgumentList $taskArgs -WorkingDirectory $repo -WindowStyle Hidden -PassThru -RedirectStandardOutput "$target/render.log" -RedirectStandardError "$target/render.err"
$null=$p.Handle;$p.PriorityClass='BelowNormal';$p.WaitForExit()
Get-Content "$target/render.log" -Tail 5
if($p.ExitCode -ne 0){Get-Content "$target/render.err";throw 'Equipped shield preview failed'}
