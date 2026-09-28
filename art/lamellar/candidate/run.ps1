param()
$ErrorActionPreference = 'Stop'
$repo = (Resolve-Path (Join-Path $PSScriptRoot '../../..')).Path
$blend = Join-Path $repo 'art/vanguard/Vanguard_Actions.blend'
$render = Join-Path $PSScriptRoot 'render_model.py'
$work = Join-Path $PSScriptRoot '_work'
New-Item -ItemType Directory -Force $work | Out-Null
$blender = 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe'
$args = @('--background', '-t', '2', '--factory-startup', '--python-exit-code', '1',
          "`"$blend`"", '--python', "`"$render`"")
$p = Start-Process -FilePath $blender -ArgumentList $args -WorkingDirectory $repo -PassThru `
    -RedirectStandardOutput (Join-Path $work 'blender.log') `
    -RedirectStandardError (Join-Path $work 'blender.err') -WindowStyle Hidden
$null = $p.Handle
$p.PriorityClass = 'BelowNormal'
$p.WaitForExit()
Get-Content (Join-Path $work 'blender.log')
if ($p.ExitCode -ne 0) {
    Get-Content (Join-Path $work 'blender.err')
    throw "Headless Blender failed with exit code $($p.ExitCode)"
}
py -3 (Join-Path $PSScriptRoot 'finish_icon.py')
