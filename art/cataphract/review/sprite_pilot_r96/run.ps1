# R95 owned headless work: bounded CPU budget, isolated preferences, no UI.
param([Parameter(Mandatory=$true)][string]$Stage,[string]$Gait='reference',[int]$TimeoutSec=1800,[string]$LogSuffix='')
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
if ($LogSuffix -notmatch '^[a-z0-9_]*$') { throw 'Invalid scoped log suffix' }
$taskLog=Join-Path $taskLogs ($Stage+$LogSuffix+'_'+$Gait+'.log')
$taskErr=Join-Path $taskLogs ($Stage+$LogSuffix+'_'+$Gait+'.err')
if (Test-Path -LiteralPath $taskLog) { throw 'Preserve existing job log before repeating this tag' }
$taskJob=Start-Process -FilePath 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe' -ArgumentList $taskArgs -WorkingDirectory $taskRoot -PassThru -RedirectStandardOutput $taskLog -RedirectStandardError $taskErr -WindowStyle Hidden
$null=$taskJob.Handle
# BelowNormal was starved by concurrent normal CPU work. Normal on one logical
# core for fitting/checks, two cores for GPU render feeding; only this process.
$taskMask=[long]1 -shl ([Environment]::ProcessorCount-2)
if ($Stage -eq 'check') { $taskMask=[long]1 -shl ([Environment]::ProcessorCount-3) }
if ($Stage -eq 'render') { $taskMask=$taskMask -bor ([long]1 -shl ([Environment]::ProcessorCount-3)) }
$taskJob.ProcessorAffinity=[IntPtr]$taskMask
$taskJob.PriorityClass='Normal'
if (!$taskJob.WaitForExit($TimeoutSec*1000)) { $taskJob.Kill(); throw "Owned job timed out; preserved $taskLog" }
Get-Content -LiteralPath $taskLog | Where-Object { $_ -match '^##' }
if ($taskJob.ExitCode -ne 0) { Get-Content -LiteralPath $taskErr -Tail 30; throw "Owned job failed; preserved $taskLog" }
