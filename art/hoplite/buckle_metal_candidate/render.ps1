param([ValidateSet('selection','fit','run','game','native','native_before')][string]$Mode='fit')
$ErrorActionPreference='Stop'
$repo=(Resolve-Path (Join-Path $PSScriptRoot '../../..')).Path
$target=Join-Path $repo "art/hoplite/actions/_work/buckle_metal/$Mode"
New-Item -ItemType Directory -Force -Path $target | Out-Null
$env:HOPLITE_HELMET='metal';$env:HOPLITE_BEARD=''
$taskArgs=@('--background','-t','2','--factory-startup','--python-exit-code','1','--python','art/hoplite/review/tools/atlas_clip.py','--',
 '--out',"`"$target`"",'--base','art/hoplite/buckle_metal_candidate/hoplite_buckle_metal.blend',
 '--source','../medieval_guard_candidate/round3/run.json','--action','Hoplite_Run_Phases','--samples','16')
if($Mode -eq 'selection'){$taskArgs[$taskArgs.IndexOf('art/hoplite/review/tools/atlas_clip.py')]='art/hoplite/buckle_metal_candidate/selection_preview.py';$taskArgs[$taskArgs.IndexOf('art/hoplite/buckle_metal_candidate/hoplite_buckle_metal.blend')]='art/hoplite/skirt_buckle_candidate/hoplite_skirt_buckle.blend';$taskArgs+=@('--phases','0','--facings','3','7','--body-close','--hide-shield')}
elseif($Mode -eq 'fit'){$taskArgs+=@('--phases','0','--facings','3','2','1','7','--body-close','--hide-shield')}
elseif($Mode -eq 'run'){$taskArgs+=@('--facings','2','--body-close')}
elseif($Mode -eq 'game'){$taskArgs+=@('--facings','2','--zoom','2')}
else{$taskArgs+=@('--phases','0','--facings','2','--zoom','1');if($Mode -eq 'native_before'){$taskArgs[$taskArgs.IndexOf('art/hoplite/buckle_metal_candidate/hoplite_buckle_metal.blend')]='art/hoplite/skirt_buckle_candidate/hoplite_skirt_buckle.blend'}}
$p=Start-Process 'C:/Program Files/Blender Foundation/Blender 4.4/blender.exe' -ArgumentList $taskArgs -WorkingDirectory $repo -WindowStyle Hidden -PassThru -RedirectStandardOutput "$target/render.log" -RedirectStandardError "$target/render.err"
$null=$p.Handle;$p.PriorityClass='BelowNormal';$p.WaitForExit();Get-Content "$target/render.log" -Tail 5
if($p.ExitCode -ne 0){Get-Content "$target/render.err";throw 'Buckle metal preview failed'}
