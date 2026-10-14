param([string]$Script='inventory.py',[string]$Tag='inventory',[int]$TimeoutSec=1800,[string]$TaskArgs='')
$ErrorActionPreference='Stop'
$taskRepo=(Resolve-Path (Join-Path $PSScriptRoot '../../../..')).Path
$taskWork=Join-Path $PSScriptRoot '_work'
New-Item -ItemType Directory -Force $taskWork | Out-Null
$taskLog=Join-Path $taskWork "$Tag.log";$taskErr=Join-Path $taskWork "$Tag.err"
if((Test-Path -LiteralPath $taskLog) -or (Test-Path -LiteralPath $taskErr)){throw 'Preserve prior logs; choose a new tag'}
if(Get-CimInstance Win32_Process | Where-Object { $_.Name -eq 'blender.exe' -and $_.CommandLine -match 'variant_fit_finish_r114' }){throw 'R114 already running'}
$env:OPENBLAS_NUM_THREADS='1';$env:OMP_NUM_THREADS='2'
$taskArguments=@('--background','--factory-startup','-t','2','--python-exit-code','1','--python',"`"$(Join-Path $PSScriptRoot $Script)`"")
if($TaskArgs){$taskArguments+=@('--',$TaskArgs)}
$taskProcess=Start-Process -FilePath 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe' -ArgumentList $taskArguments -WorkingDirectory $taskRepo -WindowStyle Hidden -PassThru -RedirectStandardOutput $taskLog -RedirectStandardError $taskErr
$null=$taskProcess.Handle;$taskProcess.PriorityClass='Normal';$taskProcess.ProcessorAffinity=[IntPtr]$(if([Environment]::ProcessorCount -ge 16){49152}else{3})
@{pid=$taskProcess.Id;started=(Get-Date).ToUniversalTime().ToString('o');script=$Script}|ConvertTo-Json|Set-Content (Join-Path $taskWork 'job.json')
if(!$taskProcess.WaitForExit($TimeoutSec*1000)){$taskProcess.Kill();throw 'Owned R114 job timed out; logs retained'}
@{pid=$taskProcess.Id;finished=(Get-Date).ToUniversalTime().ToString('o');exit_code=$taskProcess.ExitCode;script=$Script}|ConvertTo-Json|Set-Content (Join-Path $taskWork 'job.json')
Get-Content -LiteralPath $taskLog|Where-Object{$_ -match '^##'}
if($taskProcess.ExitCode -ne 0){Get-Content -LiteralPath $taskErr -Tail 25;throw 'R114 job failed; preserve logs'}
