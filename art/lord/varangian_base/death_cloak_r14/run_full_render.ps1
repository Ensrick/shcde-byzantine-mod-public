param(
    [Parameter(Mandatory=$true)][string]$Scene,
    [Parameter(Mandatory=$true)][ValidateSet('game_rear','quarter')][string]$View,
    [Parameter(Mandatory=$true)][string]$Directory,
    [Parameter(Mandatory=$true)][string]$Tag
)
# The complete325-frame review needs a larger bounded budget than five poses.
# Keep headless two-thread jobs and private logs; never launch a window/game.
$ErrorActionPreference = 'Stop'
$lordRepo = (Resolve-Path (Join-Path $PSScriptRoot '../../../..')).Path
$lordLogDir = Join-Path $lordRepo 'art/varangian/_scratch/logs'
if ($Tag -notmatch '^lord_death_r14_full_[a-z_0-9]+$') { throw 'Use a private R14 full-render log tag' }
if (Test-Path -LiteralPath $Directory) { throw 'Use a fresh full-render output directory' }
$lordLog = Join-Path $lordLogDir "$Tag.log"
$lordErr = Join-Path $lordLogDir "$Tag.err"
if ((Test-Path -LiteralPath $lordLog) -or (Test-Path -LiteralPath $lordErr)) { throw 'Do not overwrite a previous review log' }
$env:BLENDER_USER_RESOURCES = Join-Path $lordRepo 'art/varangian/_scratch/blender_user'
$lordScript = Join-Path $PSScriptRoot 'render_action.py'
$lordArgs = @('--background','-t','2','--factory-startup','--python-exit-code','1',"`"$Scene`"",'--python',"`"$lordScript`"",'--',$View,$Directory)
$lordJob = Start-Process -FilePath 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe' -ArgumentList $lordArgs -WorkingDirectory $lordRepo -PassThru -RedirectStandardOutput $lordLog -RedirectStandardError $lordErr -WindowStyle Hidden
$null = $lordJob.Handle
if (-not $lordJob.WaitForExit(1800000)) { $lordJob.Kill(); throw "Full R14 render $View exceeded30-minute bound" }
if ($lordJob.ExitCode -ne 0) { Get-Content -LiteralPath $lordErr -Tail 30; throw "Full R14 render $View failed; see $lordLog" }
Get-Content -LiteralPath $lordLog | Where-Object { $_ -match '^##' }
