# R92 owned headless work: single-core budget, isolated preferences, no UI.
param([Parameter(Mandatory=$true)][string]$Stage,[Parameter(Mandatory=$true)][ValidateSet('walk','canter')][string]$Gait,[int]$TimeoutSec=1800)
$ErrorActionPreference='Stop'
$taskRoot=(Resolve-Path (Join-Path $PSScriptRoot '../../../..')).Path
$taskWork=Join-Path $PSScriptRoot '_work'
$taskLogs=Join-Path $taskWork 'logs'
$taskPrefs=Join-Path $taskWork 'blender_user'
New-Item -ItemType Directory -Force $taskLogs,$taskPrefs | Out-Null
$env:BLENDER_USER_RESOURCES=$taskPrefs
$taskScript=Join-Path $PSScriptRoot ($Stage+'.py')
if (!(Test-Path -LiteralPath $taskScript)) { throw 'Missing scoped Blender script' }
$taskArgs=@('--background','-t','2','--factory-startup','--python-exit-code','1','--python',"`"$taskScript`"",'--',$Gait)
$taskLog=Join-Path $taskLogs ($Stage+'_'+$Gait+'.log')
$taskErr=Join-Path $taskLogs ($Stage+'_'+$Gait+'.err')
if (Test-Path -LiteralPath $taskLog) { throw 'Preserve existing job log before repeating this tag' }
$taskJob=Start-Process -FilePath 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe' -ArgumentList $taskArgs -WorkingDirectory $taskRoot -PassThru -RedirectStandardOutput $taskLog -RedirectStandardError $taskErr -WindowStyle Hidden
$null=$taskJob.Handle
# BelowNormal was starved by concurrent normal CPU work. Normal on one logical
# core is a bounded budget (1/16 on this host), affecting only this process.
$taskJob.ProcessorAffinity=[IntPtr]([long]1 -shl ([Environment]::ProcessorCount-1))
$taskJob.PriorityClass='Normal'
if (!$taskJob.WaitForExit($TimeoutSec*1000)) { $taskJob.Kill(); throw "Owned job timed out; preserved $taskLog" }
Get-Content -LiteralPath $taskLog | Where-Object { $_ -match '^##' }
if ($taskJob.ExitCode -ne 0) { Get-Content -LiteralPath $taskErr -Tail 30; throw "Owned job failed; preserved $taskLog" }
