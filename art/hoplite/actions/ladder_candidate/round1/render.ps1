param([ValidateSet('probe','close','side','game')][string]$Mode='probe')
$ErrorActionPreference='Stop'
$repo=(Resolve-Path (Join-Path $PSScriptRoot '../../../../..')).Path
$target=Join-Path $repo "art/hoplite/actions/_work/ladder_current/$Mode"
New-Item -ItemType Directory -Force -Path $target | Out-Null
$env:HOPLITE_HELMET='metal';$env:HOPLITE_BEARD=''
$taskArgs=@('--background','-t','2','--factory-startup','--python-exit-code','1','--python','art/hoplite/actions/ladder_candidate/round1/render_clip.py','--','--out',"`"$target`"",'--base','art/hoplite/buckle_metal_candidate/hoplite_buckle_metal.blend','--source','ladder_candidate/round1/climb.json','--action','Hoplite_Ladder_Climb_Phases','--samples','16')
if($Mode -eq 'probe'){$taskArgs+=@('--phases','1','--facings','3','2','1','7','--body-close')}
elseif($Mode -eq 'close'){$taskArgs+=@('--facings','2','--body-close')}
elseif($Mode -eq 'side'){$taskArgs+=@('--facings','1','--body-close')}
else{$taskArgs+=@('--facings','2','--zoom','2')}
$p=Start-Process 'C:/Program Files/Blender Foundation/Blender 4.4/blender.exe' -ArgumentList $taskArgs -WorkingDirectory $repo -WindowStyle Hidden -PassThru -RedirectStandardOutput "$target/render.log" -RedirectStandardError "$target/render.err"
$null=$p.Handle;$p.PriorityClass='BelowNormal';$p.WaitForExit();Get-Content "$target/render.log" -Tail 5
if($p.ExitCode -ne 0){Get-Content "$target/render.err";throw 'Ladder preview failed'}
