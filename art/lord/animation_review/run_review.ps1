param(
    [Parameter(Mandatory=$true)][string]$Scene,
    [Parameter(Mandatory=$true)][string]$Script,
    [Parameter(Mandatory=$true)][string]$Mode,
    [Parameter(Mandatory=$true)][string]$Tag
)
# Bounded local reviews: headless, hidden, two CPU threads. Normal priority
# avoids starving behind other concurrent render jobs; no shared launcher edit.
$ErrorActionPreference = 'Stop'
$lordRepo = (Resolve-Path (Join-Path $PSScriptRoot '../../..')).Path
$lordLogDir = Join-Path $lordRepo 'art/varangian/_scratch/logs'
$env:BLENDER_USER_RESOURCES = Join-Path $lordRepo 'art/varangian/_scratch/blender_user'
$lordLog = Join-Path $lordLogDir "$Tag.log"
$lordErr = Join-Path $lordLogDir "$Tag.err"
$lordArgs = @('--background','-t','2','--factory-startup','--python-exit-code','1',"`"$Scene`"",'--python',"`"$Script`"",'--',$Mode)
$lordJob = Start-Process -FilePath 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe' -ArgumentList $lordArgs -WorkingDirectory $lordRepo -PassThru -RedirectStandardOutput $lordLog -RedirectStandardError $lordErr -WindowStyle Hidden
$null = $lordJob.Handle
if (-not $lordJob.WaitForExit(900000)) { $lordJob.Kill(); throw "Lord review $Mode timed out" }
if ($lordJob.ExitCode -ne 0) { Get-Content -LiteralPath $lordErr -Tail 30; throw "Lord review $Mode failed; see $lordLog" }
Get-Content -LiteralPath $lordLog | Where-Object { $_ -match '^##' }
