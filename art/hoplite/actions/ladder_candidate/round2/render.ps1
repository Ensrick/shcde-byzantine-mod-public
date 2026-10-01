param([ValidateSet('probe','before','selection','close','side','game')][string]$Mode='probe')
$ErrorActionPreference='Stop'
$repo=(Resolve-Path (Join-Path $PSScriptRoot '../../../../..')).Path
$target=Join-Path $repo "art/hoplite/actions/_work/ladder_r2/$Mode"
New-Item -ItemType Directory -Force -Path $target | Out-Null
$env:HOPLITE_HELMET='metal';$env:HOPLITE_BEARD=''
$taskArgs=@('--background','-t','2','--factory-startup','--python-exit-code','1','--python','art/hoplite/actions/ladder_candidate/round2/render_clip.py','--','--out',"`"$target`"",'--base','art/hoplite/buckle_metal_candidate/hoplite_buckle_metal.blend','--source','ladder_candidate/round2/climb.json','--action','Hoplite_Ladder_Climb_Phases','--samples','16')
if($Mode -in @('probe','before','selection')){$taskArgs+=@('--phases','1','--facings','3','2','5','7','--body-close');if($Mode -ne 'probe'){$taskArgs[$taskArgs.IndexOf('ladder_candidate/round2/climb.json')]='ladder_candidate/round1/climb.json'};if($Mode -eq 'selection'){$taskArgs+=@('--selection-proof')}}
elseif($Mode -eq 'close'){$taskArgs+=@('--facings','2','--body-close')}
elseif($Mode -eq 'side'){$taskArgs+=@('--facings','5','--body-close')}
else{$taskArgs+=@('--facings','6','--zoom','2')}
$p=Start-Process 'C:/Program Files/Blender Foundation/Blender 4.4/blender.exe' -ArgumentList $taskArgs -WorkingDirectory $repo -WindowStyle Hidden -PassThru -RedirectStandardOutput "$target/render.log" -RedirectStandardError "$target/render.err"
$null=$p.Handle;$p.PriorityClass='BelowNormal';$p.WaitForExit();Get-Content "$target/render.log" -Tail 5
if($p.ExitCode -ne 0){Get-Content "$target/render.err";throw 'Ladder preview failed'}
