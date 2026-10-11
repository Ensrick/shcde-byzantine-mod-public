param([int]$TimeoutSec=600)
$ErrorActionPreference='Stop'
$taskRepo=(Resolve-Path (Join-Path $PSScriptRoot '../../../..')).Path
$taskWork=Join-Path $PSScriptRoot '_work'
New-Item -ItemType Directory -Force $taskWork | Out-Null
$taskLog=Join-Path $taskWork 'audit.log';$taskErr=Join-Path $taskWork 'audit.err'
if((Test-Path -LiteralPath $taskLog) -or (Test-Path -LiteralPath $taskErr)){throw 'Preserve prior logs before repeating audit'}
$env:OPENBLAS_NUM_THREADS='1';$env:OMP_NUM_THREADS='2'
$taskArgs=@('--background','--factory-startup','-t','2','--python-exit-code','1','--python',"`"$(Join-Path $PSScriptRoot 'audit.py')`"")
$taskProcess=Start-Process -FilePath 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe' -ArgumentList $taskArgs -WorkingDirectory $taskRepo -WindowStyle Hidden -PassThru -RedirectStandardOutput $taskLog -RedirectStandardError $taskErr
$null=$taskProcess.Handle;$taskProcess.PriorityClass='BelowNormal';$taskProcess.ProcessorAffinity=[IntPtr]3
@{pid=$taskProcess.Id;started=(Get-Date).ToUniversalTime().ToString('o');script='audit.py'}|ConvertTo-Json|Set-Content (Join-Path $taskWork 'job.json')
if(!$taskProcess.WaitForExit($TimeoutSec*1000)){$taskProcess.Kill();throw 'Owned audit timed out; logs retained'}
@{pid=$taskProcess.Id;finished=(Get-Date).ToUniversalTime().ToString('o');exit_code=$taskProcess.ExitCode}|ConvertTo-Json|Set-Content (Join-Path $taskWork 'job.json')
Get-Content -LiteralPath $taskLog|Where-Object{$_ -match '^##'}
if($taskProcess.ExitCode -ne 0){Get-Content -LiteralPath $taskErr -Tail 20;throw 'R99 audit failed; preserve logs'}
