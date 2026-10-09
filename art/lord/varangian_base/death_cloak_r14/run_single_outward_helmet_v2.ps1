param(
    [Parameter(Mandatory=$true)][string]$Scene,
    [Parameter(Mandatory=$true)][string]$Directory,
    [Parameter(Mandatory=$true)][string]$Tag
)
$ErrorActionPreference = 'Stop'
$lordRepo = (Resolve-Path (Join-Path $PSScriptRoot '../../../..')).Path
if (Test-Path -LiteralPath $Directory) { throw 'Use a fresh native directory' }
if ($Tag -notmatch '^lord_death_r14_single_outward_[a-z_0-9]+$') { throw 'Use a private margin-trial tag' }
$lordLogs = Join-Path $lordRepo 'art/varangian/_scratch/logs'
$lordLog = Join-Path $lordLogs "$Tag.log"; $lordErr = Join-Path $lordLogs "$Tag.err"
if ((Test-Path -LiteralPath $lordLog) -or (Test-Path -LiteralPath $lordErr)) { throw 'Do not overwrite logs' }
$env:BLENDER_USER_RESOURCES = Join-Path $lordRepo 'art/varangian/_scratch/blender_user'
$lordScript = Join-Path $PSScriptRoot 'native_single_outward_helmet_v2.py'
$lordArgs = @('--background','-t','2','--factory-startup','--python-exit-code','1',"`"$Scene`"",'--python',"`"$lordScript`"",'--',$Directory)
$lordJob = Start-Process -FilePath 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe' -ArgumentList $lordArgs -WorkingDirectory $lordRepo -PassThru -RedirectStandardOutput $lordLog -RedirectStandardError $lordErr -WindowStyle Hidden
$null = $lordJob.Handle
if (-not $lordJob.WaitForExit(3600000)) { $lordJob.Kill(); throw 'Native margin trial exceeded60-minute bound' }
if ($lordJob.ExitCode -ne 0) { Get-Content -LiteralPath $lordErr -Tail 30; throw 'Native margin trial failed' }
@{ state='Complete'; exitCode=$lordJob.ExitCode; nativeProcess=$lordJob.Id; totalBoundMilliseconds=3600000; launcher='run_single_outward_helmet_v2.ps1'; tag=$Tag } | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $Directory 'process_completion.json')
Get-Content -LiteralPath $lordLog | Where-Object { $_ -match '^##' }
