param([string]$Script='audit_sources.py',[string]$Tag='source_audit',[int]$TimeoutSec=1800)
$ErrorActionPreference='Stop'
$taskRepo=(Resolve-Path (Join-Path $PSScriptRoot '../../../..')).Path
$taskWork=Join-Path $PSScriptRoot '_work'
New-Item -ItemType Directory -Force $taskWork | Out-Null
$taskLog=Join-Path $taskWork "$Tag.log"; $taskErr=Join-Path $taskWork "$Tag.err"
if((Test-Path -LiteralPath $taskLog) -or (Test-Path -LiteralPath $taskErr)){throw 'Retain prior logs and use a fresh tag'}
if(Get-CimInstance Win32_Process | Where-Object { $_.Name -eq 'blender.exe' -and $_.CommandLine -match 'cataphract[/\\]production[/\\]r115' }){throw 'Owned R115 Blender already active'}
$env:OPENBLAS_NUM_THREADS='1'; $env:OMP_NUM_THREADS='2'
$taskArguments=@('--background','--factory-startup','-t','2','--python-exit-code','1','--python',"`"$(Join-Path $PSScriptRoot $Script)`"")
$taskProcess=Start-Process -FilePath 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe' -ArgumentList $taskArguments -WorkingDirectory $taskRepo -WindowStyle Hidden -PassThru -RedirectStandardOutput $taskLog -RedirectStandardError $taskErr
$null=$taskProcess.Handle; $taskProcess.PriorityClass='Normal'
$taskProcess.ProcessorAffinity=[IntPtr]$(if([Environment]::ProcessorCount -ge 16){49152}else{3})
@{pid=$taskProcess.Id;started=(Get-Date).ToUniversalTime().ToString('o');script=$Script}|ConvertTo-Json|Set-Content (Join-Path $taskWork 'job.json')
if(!$taskProcess.WaitForExit($TimeoutSec*1000)){$taskProcess.Kill();throw 'Owned R115 job timed out; evidence retained'}
@{pid=$taskProcess.Id;finished=(Get-Date).ToUniversalTime().ToString('o');exit_code=$taskProcess.ExitCode;script=$Script}|ConvertTo-Json|Set-Content (Join-Path $taskWork 'job.json')
Get-Content -LiteralPath $taskLog|Where-Object{$_ -match '^##'}
if($taskProcess.ExitCode -ne 0){Get-Content -LiteralPath $taskErr -Tail 20;throw 'R115 failed; inspect preserved logs before repair'}
