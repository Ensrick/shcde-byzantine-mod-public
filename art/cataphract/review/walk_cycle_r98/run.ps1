param([string]$Script='seam.py',[string]$Tag='seam',[int]$TimeoutSec=1800)
$ErrorActionPreference='Stop'
$taskRepo=(Resolve-Path (Join-Path $PSScriptRoot '../../../..')).Path
$taskWork=Join-Path $PSScriptRoot '_work'
New-Item -ItemType Directory -Force $taskWork | Out-Null
if($Tag -notmatch '^[a-z0-9_]+$'){throw 'Invalid owned log tag'}
$taskLog=Join-Path $taskWork "$Tag.log";$taskErr=Join-Path $taskWork "$Tag.err"
if((Test-Path -LiteralPath $taskLog) -or (Test-Path -LiteralPath $taskErr)){throw 'Preserve previous logs; use fresh tag'}
$env:OPENBLAS_NUM_THREADS='1';$env:OMP_NUM_THREADS='2'
$taskScript=Join-Path $PSScriptRoot $Script
if(!(Test-Path -LiteralPath $taskScript)){throw 'Missing owned script'}
$taskArgs=@('--background','--factory-startup','-t','2','--python-exit-code','1','--python',"`"$taskScript`"")
$taskProcess=Start-Process -FilePath 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe' -ArgumentList $taskArgs -WorkingDirectory $taskRepo -WindowStyle Hidden -PassThru -RedirectStandardOutput $taskLog -RedirectStandardError $taskErr
$null=$taskProcess.Handle;$taskProcess.PriorityClass='BelowNormal'
@{pid=$taskProcess.Id;script=$Script;started=(Get-Date).ToUniversalTime().ToString('o');timeout_seconds=$TimeoutSec}|ConvertTo-Json|Set-Content (Join-Path $taskWork 'job.json')
if(!$taskProcess.WaitForExit($TimeoutSec*1000)){$taskProcess.Kill();throw "Owned R98 timeout; preserve $Tag logs"}
@{pid=$taskProcess.Id;script=$Script;exit_code=$taskProcess.ExitCode;finished=(Get-Date).ToUniversalTime().ToString('o')}|ConvertTo-Json|Set-Content (Join-Path $taskWork 'job.json')
Get-Content -LiteralPath $taskLog|Where-Object{$_ -match '^##'}
if($taskProcess.ExitCode -ne 0){Get-Content -LiteralPath $taskErr -Tail 20;throw "R98 failed; logs $Tag"}
