param([string]$Script='preflight.py',[string]$Tag='preflight',[int]$TimeoutSec=900,[string]$TaskArgs='')
$ErrorActionPreference='Stop'
$taskRepo=(Resolve-Path (Join-Path $PSScriptRoot '../../../..')).Path
$taskWork=Join-Path $PSScriptRoot '_work'
New-Item -ItemType Directory -Force $taskWork | Out-Null
$env:OPENBLAS_NUM_THREADS='1';$env:OMP_NUM_THREADS='2'
$taskBlender='C:\Program Files\Blender Foundation\Blender 4.4\blender.exe'
$taskScript=Join-Path $PSScriptRoot $Script
$taskArguments=@('--background','--factory-startup','-t','2','--python-exit-code','1','--python',"`"$taskScript`"")
if($TaskArgs){$taskArguments+=@('--',$TaskArgs)}
$taskProcess=Start-Process -FilePath $taskBlender -ArgumentList $taskArguments -WorkingDirectory $taskRepo -WindowStyle Hidden -PassThru -RedirectStandardOutput (Join-Path $taskWork "$Tag.log") -RedirectStandardError (Join-Path $taskWork "$Tag.err")
$null=$taskProcess.Handle;$taskProcess.PriorityClass='BelowNormal'
@{pid=$taskProcess.Id;script=$Script;started=(Get-Date).ToUniversalTime().ToString('o');timeout_seconds=$TimeoutSec} | ConvertTo-Json | Set-Content (Join-Path $taskWork 'job.json')
if(-not $taskProcess.WaitForExit($TimeoutSec*1000)){$taskProcess.Kill();throw "Owned R97 job timed out. Logs preserved: $Tag"}
@{pid=$taskProcess.Id;script=$Script;exit_code=$taskProcess.ExitCode;finished=(Get-Date).ToUniversalTime().ToString('o')} | ConvertTo-Json | Set-Content (Join-Path $taskWork 'job.json')
Get-Content (Join-Path $taskWork "$Tag.log") | Where-Object {$_ -match '^##'}
if($taskProcess.ExitCode -ne 0){Get-Content (Join-Path $taskWork "$Tag.err") -Tail 20;throw "R97 failed: $Tag"}
