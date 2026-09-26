param(
    [Parameter(Mandatory=$true)][string]$Script,
    [string]$Blend = 'art/fire_siphoner/Fire_Siphoner_Actions.blend',
    [string]$Tag = 'core',
    [string[]]$ScriptArgs = @()
)
$ErrorActionPreference = 'Stop'
$repo = (Resolve-Path (Join-Path $PSScriptRoot '../..')).Path
$scratch = Join-Path $PSScriptRoot '_scratch'
New-Item -ItemType Directory -Force $scratch | Out-Null
$env:BLENDER_USER_RESOURCES = (Resolve-Path $scratch).Path
$blender = 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe'
$blenderArgs = @('--background', '-t', '2', '--factory-startup', '--python-exit-code', '1',
    "`"$Blend`"", '--python', "`"$Script`"")
if ($ScriptArgs.Count -gt 0) { $blenderArgs += '--'; $blenderArgs += $ScriptArgs }
$p = Start-Process -FilePath $blender -ArgumentList $blenderArgs -WorkingDirectory $repo -PassThru `
    -RedirectStandardOutput (Join-Path $scratch "$Tag.log") `
    -RedirectStandardError (Join-Path $scratch "$Tag.err") -WindowStyle Hidden
$null = $p.Handle
$p.PriorityClass = 'BelowNormal'
$p.WaitForExit()
Get-Content (Join-Path $scratch "$Tag.log")
if ($p.ExitCode -ne 0) {
    Get-Content (Join-Path $scratch "$Tag.err")
    throw "Blender failed with exit code $($p.ExitCode)"
}
