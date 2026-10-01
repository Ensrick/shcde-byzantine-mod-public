param([ValidateSet('run','walk')][string]$Motion='run',[string]$Out='', [switch]$Diagnostic)
$ErrorActionPreference='Stop'
$repo=(Resolve-Path (Join-Path $PSScriptRoot '../../..')).Path
if(-not $Out){$Out="art/hoplite/actions/_work/medieval_guard/$Motion"}
$target=[IO.Path]::GetFullPath((Join-Path $repo $Out))
New-Item -ItemType Directory -Force -Path $target | Out-Null
$env:HOPLITE_HELMET='metal';$env:HOPLITE_BEARD=''
if($Motion -eq 'run'){$source='run_candidate/round2/run.json';$action='Hoplite_Run_Phases'}
else{$source='b3/walk.json';$action='Hoplite_B3_Walk_Phases'}
$taskArgs=@('--background','-t','2','--factory-startup','--python-exit-code','1','--python','art/hoplite/review/tools/atlas_clip.py','--',
 '--out',"`"$target`"",'--base','art/hoplite/medieval_guard_candidate/hoplite_guard_torso_r1.blend','--source',$source,'--action',$action,
 '--samples','16')
if($Diagnostic){$taskArgs+=@('--phases','0','4','8','12','--facings','2','7','--body-close','--hide-shield')}
else{$taskArgs+=@('--facings','2','--zoom','3')}
$process=Start-Process 'C:/Program Files/Blender Foundation/Blender 4.4/blender.exe' -ArgumentList $taskArgs -WorkingDirectory $repo -WindowStyle Hidden -PassThru -RedirectStandardOutput "$target/render.log" -RedirectStandardError "$target/render.err"
$null=$process.Handle;$process.PriorityClass='BelowNormal';$process.WaitForExit()
Get-Content "$target/render.log" -Tail 5
if($process.ExitCode -ne 0){Get-Content "$target/render.err";throw 'Motion preview failed'}
