# Run one headless Blender 4.4 job for the Sentinel's gear, from the repository root:
#   pwsh -File art/sentinel/gear/run_blender.ps1 -Script <script.py> [-Blend <file.blend>] [-Tag <log name>]
#        [-TimeoutSec 1800] [-ScriptArgs a,b]
# Blender runs with --background, 2 threads and --factory-startup at BelowNormal priority, one process at a
# time; BLENDER_USER_RESOURCES points at art/sentinel/_scratch/blender_user. Logs go to
# art/sentinel/_scratch/gear_logs/<tag>.log and .err.
param(
    [Parameter(Mandatory = $true)][string]$Script,
    [string]$Blend = '',
    [string]$Tag = 'gear',
    [int]$TimeoutSec = 1800,
    [string[]]$ScriptArgs = @()
)
$ErrorActionPreference = 'Stop'
$ScriptArgs = @($ScriptArgs | ForEach-Object { $_ -split ',' } | Where-Object { $_ })
$repo = (Resolve-Path (Join-Path $PSScriptRoot '../../..')).Path
$scratch = Join-Path $PSScriptRoot '../_scratch'
$user = Join-Path $scratch 'blender_user'
$logs = Join-Path $scratch 'gear_logs'
New-Item -ItemType Directory -Force $user, $logs | Out-Null
$env:BLENDER_USER_RESOURCES = (Resolve-Path $user).Path
$blender = 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe'
$argList = @('--background', '-t', '2', '--factory-startup', '--python-exit-code', '1')
if ($Blend) { $argList += "`"$Blend`"" }
$argList += @('--python', "`"$Script`"")
if ($ScriptArgs.Count -gt 0) { $argList += '--'; $argList += $ScriptArgs }
$log = Join-Path (Resolve-Path $logs).Path "$Tag.log"
$err = Join-Path (Resolve-Path $logs).Path "$Tag.err"
$p = Start-Process -FilePath $blender -ArgumentList $argList -WorkingDirectory $repo -PassThru `
    -RedirectStandardOutput $log -RedirectStandardError $err -WindowStyle Hidden
$null = $p.Handle
$p.PriorityClass = 'BelowNormal'
if (-not $p.WaitForExit($TimeoutSec * 1000)) {
    $p.Kill()
    throw "Blender timed out after $TimeoutSec s; see $log"
}
Get-Content $log | Where-Object { $_ -match '^##' }
if ($p.ExitCode -ne 0) {
    Get-Content $err -Tail 40
    throw "Blender failed with exit code $($p.ExitCode); see $log"
}
