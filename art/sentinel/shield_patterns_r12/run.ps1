param([string]$Script='probe.py',[string[]]$Extra=@())
$ErrorActionPreference='Stop'
$taskRepo=(Resolve-Path (Join-Path $PSScriptRoot '../../..')).Path
$taskTag=($Script.Replace('.py','')+'_'+($Extra -join '_'))
$taskArgs=@('--background','-t','2','--factory-startup','--python-exit-code','1','--python',("art/sentinel/shield_patterns_r12/"+$Script),'--')+$Extra
$taskP=Start-Process 'C:/Program Files/Blender Foundation/Blender 4.4/blender.exe' -ArgumentList $taskArgs -WorkingDirectory $taskRepo -WindowStyle Hidden -PassThru -RedirectStandardOutput "$PSScriptRoot/$taskTag.log" -RedirectStandardError "$PSScriptRoot/$taskTag.err"
$taskP.PriorityClass='BelowNormal';$taskP.WaitForExit()
Get-Content "$PSScriptRoot/$taskTag.log" -Tail 5
if($taskP.ExitCode -ne 0){Get-Content "$PSScriptRoot/$taskTag.err";throw 'Sentinel round shield operation failed'}
