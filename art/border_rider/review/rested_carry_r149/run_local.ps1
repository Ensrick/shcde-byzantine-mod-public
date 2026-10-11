param([Parameter(Mandatory=$true)][string]$Script,[Parameter(Mandatory=$true)][string]$Tag,[int]$TimeoutSec=600)
$ErrorActionPreference='Stop'
$taskRepo=(Resolve-Path (Join-Path $PSScriptRoot '../../../..')).Path
$taskLogs=Join-Path $taskRepo 'art/varangian/_scratch/logs'
$env:OPENBLAS_NUM_THREADS='1';$env:OMP_NUM_THREADS='2';$env:MKL_NUM_THREADS='2'
$taskOut=Join-Path $taskLogs ($Tag+'.log');$taskErr=Join-Path $taskLogs ($Tag+'.err')
if ((Test-Path -LiteralPath $taskOut) -or (Test-Path -LiteralPath $taskErr)){throw 'Use a fresh log tag; failed evidence is immutable.'}
$taskArgs=@('--background','-t','2','--factory-startup','--python-exit-code','1','--python',('"'+$Script+'"'))
$taskProcess=Start-Process -FilePath 'C:/Program Files/Blender Foundation/Blender 4.4/blender.exe' -ArgumentList $taskArgs -WorkingDirectory $taskRepo -RedirectStandardOutput $taskOut -RedirectStandardError $taskErr -WindowStyle Hidden -PassThru
$null=$taskProcess.Handle;$taskProcess.PriorityClass='Normal'
if (-not $taskProcess.WaitForExit($TimeoutSec*1000)){$taskProcess.Kill();throw 'Scoped headless R149 job timed out; retain its log.'}
Get-Content -LiteralPath $taskOut | Where-Object {$_ -match '^##'}
if ($taskProcess.ExitCode -ne 0){Get-Content -LiteralPath $taskErr -Tail 15;throw ('R149 Blender exited '+$taskProcess.ExitCode)}
