param(
  [Parameter(Mandatory)][string]$Script,
  [string]$Blend = '',
  [Parameter(Mandatory)][string]$Log,
  [string[]]$ScriptArgs = @()
)
# Headless Blender 4.4 at below-normal priority, two threads, factory settings.
$exe = 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe'
$argv = @('--background', '--factory-startup', '-t', '2')
if ($Blend) { $argv += ('"' + $Blend + '"') }
$argv += @('--python', ('"' + $Script + '"'))
if ($ScriptArgs.Count) { $argv += '--'; $argv += $ScriptArgs }
$p = Start-Process -FilePath $exe -ArgumentList $argv -RedirectStandardOutput $Log -RedirectStandardError ($Log + '.err') -NoNewWindow -PassThru
try { $p.PriorityClass = 'BelowNormal' } catch {}
$p.WaitForExit()
Write-Output ("EXIT " + $p.ExitCode)
