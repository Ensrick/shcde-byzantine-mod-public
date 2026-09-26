param(
    [Parameter(Mandatory=$true)][string]$Script,
    [string]$Blend = 'art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend',
    [string]$Tag = 'build',
    [string[]]$ScriptArgs = @()
)
$ErrorActionPreference = 'Stop'
$repo = (Resolve-Path (Join-Path $PSScriptRoot '../..')).Path
$scratch = Join-Path $PSScriptRoot '_scratch'
New-Item -ItemType Directory -Force $scratch | Out-Null
$env:BLENDER_USER_RESOURCES = (Resolve-Path $scratch).Path
$blender = 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe'
$argList = @('--background', '-t', '2', '--factory-startup', '--python-exit-code', '1',
    "`"$Blend`"", '--python', "`"$Script`"")
if ($ScriptArgs.Count -gt 0) { $argList += '--'; $argList += $ScriptArgs }
$p = Start-Process -FilePath $blender -ArgumentList $argList -WorkingDirectory $repo -PassThru -NoNewWindow `
    -RedirectStandardOutput (Join-Path $scratch "$Tag.log") `
    -RedirectStandardError (Join-Path $scratch "$Tag.err")
$null = $p.Handle
$p.PriorityClass = 'BelowNormal'
$p.WaitForExit()
Get-Content (Join-Path $scratch "$Tag.log")
if ($p.ExitCode -ne 0) {
    Get-Content (Join-Path $scratch "$Tag.err")
    throw "Blender failed with exit code $($p.ExitCode)"
}
