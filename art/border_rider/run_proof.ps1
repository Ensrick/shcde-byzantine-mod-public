<# Run one isolated Border Rider proof in hidden, one-thread headless Blender. #>
param(
    [Parameter(Mandatory=$true)][string]$Blend,
    [Parameter(Mandatory=$true)][string]$Script,
    [Parameter(Mandatory=$true)][string]$Name,
    [string]$Mode = '',
    [string]$Extra = ''
)

$ErrorActionPreference = 'Stop'
$blenderPath = 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe'
$artRoot = Split-Path -Parent $PSCommandPath
$workspaceRoot = Resolve-Path (Join-Path $artRoot '../..')
$work = Join-Path $artRoot '_work'
$logs = Join-Path $work 'logs'
$userResources = Join-Path $work 'blender_user'
New-Item -ItemType Directory -Force $logs, $userResources | Out-Null
$env:BLENDER_USER_RESOURCES = (Resolve-Path $userResources).Path
$blendPath = (Resolve-Path (Join-Path $workspaceRoot $Blend)).Path
$scriptPath = (Resolve-Path (Join-Path $workspaceRoot $Script)).Path
$arguments = @('--background', '-t', '1', '--factory-startup', '--python-exit-code', '1',
               "`"$blendPath`"", '--python', "`"$scriptPath`"")
if ($Mode) { $arguments += @('--', $Mode) }
if ($Extra) { $arguments += $Extra }
$outLog = Join-Path $logs "$Name.log"
$errLog = Join-Path $logs "$Name.err"
$job = Start-Process -FilePath $blenderPath -ArgumentList $arguments -WindowStyle Hidden -PassThru `
    -RedirectStandardOutput $outLog -RedirectStandardError $errLog
$null = $job.Handle
$job.PriorityClass = 'BelowNormal'
$job.WaitForExit()
if ($job.ExitCode -ne 0) {
    throw "Blender proof failed (exit $($job.ExitCode)); see $outLog and $errLog"
}
Write-Output $outLog
