param(
    [Parameter(Mandatory=$true)][string]$Scene,
    [Parameter(Mandatory=$true)][string]$Directory,
    [Parameter(Mandatory=$true)][string]$Tag,
    [ValidateSet('rear','clasp')][string]$Adapter='rear'
)
# Fresh reproduction of the heavier complete garment. Headless, two threads,
# unique logs,30-minute hard bound. No game, UI, cleanup or shared launcher edit.
$ErrorActionPreference = 'Stop'
$lordRepo = (Resolve-Path (Join-Path $PSScriptRoot '../../../..')).Path
if (Test-Path -LiteralPath $Directory) { throw 'Use a fresh native output directory' }
if ($Tag -notmatch '^lord_death_r14_unified_[a-z_0-9]+$') { throw 'Use an owned R14 native log tag' }
$lordLogDir = Join-Path $lordRepo 'art/varangian/_scratch/logs'
$lordLog = Join-Path $lordLogDir "$Tag.log"; $lordErr = Join-Path $lordLogDir "$Tag.err"
if ((Test-Path -LiteralPath $lordLog) -or (Test-Path -LiteralPath $lordErr)) { throw 'Do not overwrite existing logs' }
$env:BLENDER_USER_RESOURCES = Join-Path $lordRepo 'art/varangian/_scratch/blender_user'
$lordAdapterName = if ($Adapter -eq 'clasp') { 'native_unified_clasp.py' } else { 'native_unified_rear_pins.py' }
$lordScript = Join-Path $PSScriptRoot $lordAdapterName
$lordArgs = @('--background','-t','2','--factory-startup','--python-exit-code','1',"`"$Scene`"",'--python',"`"$lordScript`"",'--',$Directory)
$lordJob = Start-Process -FilePath 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe' -ArgumentList $lordArgs -WorkingDirectory $lordRepo -PassThru -RedirectStandardOutput $lordLog -RedirectStandardError $lordErr -WindowStyle Hidden
$null = $lordJob.Handle
if (-not $lordJob.WaitForExit(1800000)) { $lordJob.Kill(); throw 'Unified cloth exceeded30-minute bound' }
if ($lordJob.ExitCode -ne 0) { Get-Content -LiteralPath $lordErr -Tail 30; throw 'Unified cloth failed' }
Get-Content -LiteralPath $lordLog | Where-Object { $_ -match '^##' }
