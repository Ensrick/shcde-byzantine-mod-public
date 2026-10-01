param([string]$Out='art/hoplite/actions/_work/medieval_guard/fit_preview',[string]$Base='art/hoplite/medieval_guard_candidate/hoplite_guard_torso_r1.blend')
$ErrorActionPreference='Stop'
$repo=(Resolve-Path (Join-Path $PSScriptRoot '../../..')).Path
$target=[IO.Path]::GetFullPath((Join-Path $repo $Out))
New-Item -ItemType Directory -Force -Path $target | Out-Null
$env:HOPLITE_HELMET='metal';$env:HOPLITE_BEARD=''
$arguments=@('--background','-t','2','--factory-startup','--python-exit-code','1','--python','art/hoplite/review/tools/atlas_clip.py','--',
 '--out',"`"$target`"",'--base',$Base,'--source','b6_rest_relaxed/D3/rest.json','--action','Hoplite_B6_Rest_Relaxed_D3_Phases',
 '--phases','20','--facings','3','2','1','7','--samples','24','--body-close','--hide-shield')
$process=Start-Process 'C:/Program Files/Blender Foundation/Blender 4.4/blender.exe' -ArgumentList $arguments -WorkingDirectory $repo -WindowStyle Hidden -PassThru -RedirectStandardOutput "$target/render.log" -RedirectStandardError "$target/render.err"
$null=$process.Handle;$process.PriorityClass='BelowNormal';$process.WaitForExit()
Get-Content "$target/render.log" -Tail 5
if($process.ExitCode -ne 0){Get-Content "$target/render.err";throw 'Preview failed'}
