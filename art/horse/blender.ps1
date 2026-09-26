# Run one headless Blender 4.4 job at below-normal priority (NIGHT_SHIFT.md rules), from the repository root:
#   pwsh -File art/horse/blender.ps1 <file.blend or ""> <script.py> <log name> [script args...]
# BLENDER_USER_RESOURCES points at $env:CAVALRY_SCRATCH\blender_user when that is set, otherwise at
# art/horse/_work/blender_user. Logs go to art/horse/_work/logs/<log name>.log and .err.
param([string]$Blend, [string]$Script, [string]$Log, [Parameter(ValueFromRemainingArguments = $true)][string[]]$ScriptArgs)
$ErrorActionPreference = "Stop"
$blender = 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe'
$work = "art/horse/_work"
$logs = Join-Path $work "logs"
$user = if ($env:CAVALRY_SCRATCH) { Join-Path $env:CAVALRY_SCRATCH "blender_user" } else { Join-Path $work "blender_user" }
New-Item -ItemType Directory -Force $logs, $user | Out-Null
$env:BLENDER_USER_RESOURCES = (Resolve-Path $user).Path
$argList = @('--background', '-t', '2', '--factory-startup', '--python-exit-code', '1')
if ($Blend) { $argList += "`"$Blend`"" }
$argList += @('--python', "`"$Script`"")
if ($ScriptArgs.Count -gt 0) { $argList += '--'; $argList += $ScriptArgs }
$p = Start-Process -FilePath $blender -ArgumentList $argList -NoNewWindow -PassThru `
    -RedirectStandardOutput "$logs/$Log.log" -RedirectStandardError "$logs/$Log.err"
$null = $p.Handle
$p.PriorityClass = 'BelowNormal'
$p.WaitForExit()
if ($p.ExitCode -ne 0) { throw "$Script $ScriptArgs failed (exit $($p.ExitCode)); see $logs/$Log.log" }
