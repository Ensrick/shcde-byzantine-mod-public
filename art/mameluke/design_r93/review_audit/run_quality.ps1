param([string]$Tag='triangle_quality_v1',[int]$TimeoutSec=1200)
$ErrorActionPreference='Stop'
$auditLogs=Join-Path $PSScriptRoot 'logs'
$auditPrefs=Join-Path $PSScriptRoot '_work/blender_user'
New-Item -ItemType Directory -Force $auditLogs,$auditPrefs | Out-Null
$env:BLENDER_USER_RESOURCES=$auditPrefs
$auditOut=Join-Path $auditLogs ($Tag+'.log');$auditErr=Join-Path $auditLogs ($Tag+'.err')
if ((Test-Path -LiteralPath $auditOut) -or (Test-Path -LiteralPath $auditErr)) { throw 'Preserve logs; use fresh tag' }
$auditScript=Join-Path $PSScriptRoot 'triangle_quality.py'
$auditArgs=@('--background','-t','1','--factory-startup','--python-exit-code','1','--python',"`"$auditScript`"")
$auditJob=Start-Process -FilePath 'C:/Program Files/Blender Foundation/Blender 4.4/blender.exe' -ArgumentList $auditArgs -WorkingDirectory 'C:/Users/danjo/source/repos/shcde-mameluke-design' -PassThru -RedirectStandardOutput $auditOut -RedirectStandardError $auditErr -WindowStyle Hidden
$null=$auditJob.Handle;$auditJob.PriorityClass='Normal'
if (!$auditJob.WaitForExit($TimeoutSec*1000)) { $auditJob.Kill(); throw 'Own read-only audit timed out' }
Get-Content -LiteralPath $auditOut | Where-Object { $_ -match '^##' }
if ($auditJob.ExitCode -ne 0) { Get-Content -LiteralPath $auditErr -Tail 30; throw 'Own audit failed' }
