param([Parameter(Mandatory=$true)][string]$Stage,[Parameter(Mandatory=$true)][string]$Tag,[int]$TimeoutSec=1800)
$ErrorActionPreference='Stop'
$taskLogs=Join-Path $PSScriptRoot 'logs'
$taskPrefs=Join-Path $PSScriptRoot '_work/blender_user'
New-Item -ItemType Directory -Force $taskLogs,$taskPrefs | Out-Null
$env:BLENDER_USER_RESOURCES=$taskPrefs
$taskScript=Join-Path $PSScriptRoot ($Stage+'.py')
if (!(Test-Path -LiteralPath $taskScript)) { throw 'Missing scoped script' }
$taskLog=Join-Path $taskLogs ($Tag+'.log');$taskErr=Join-Path $taskLogs ($Tag+'.err')
if ((Test-Path -LiteralPath $taskLog) -or (Test-Path -LiteralPath $taskErr)) { throw 'Preserve existing logs; use a new tag' }
$taskArgs=@('--background','-t','1','--factory-startup','--python-exit-code','1','--python',"`"$taskScript`"")
$taskRoot=[System.IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../../..'))
$taskJob=Start-Process -FilePath 'C:/Program Files/Blender Foundation/Blender 4.4/blender.exe' -ArgumentList $taskArgs -WorkingDirectory $taskRoot -PassThru -RedirectStandardOutput $taskLog -RedirectStandardError $taskErr -WindowStyle Hidden
$null=$taskJob.Handle
# One logical core; use the penultimate core to avoid this chat's earlier last-core queue.
# Only this owned background job is configured; other jobs/preferences stay untouched.
$taskJob.ProcessorAffinity=[IntPtr]([long]1 -shl ([Environment]::ProcessorCount-2))
$taskJob.PriorityClass='Normal'
if (!$taskJob.WaitForExit($TimeoutSec*1000)) { $taskJob.Kill(); throw "Own job timed out; preserved $taskLog" }
Get-Content -LiteralPath $taskLog | Where-Object { $_ -match '^##' }
if ($taskJob.ExitCode -ne 0) { Get-Content -LiteralPath $taskErr -Tail 30; throw "Own job failed; preserved $taskLog" }
