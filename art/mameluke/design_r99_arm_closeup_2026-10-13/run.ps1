$ErrorActionPreference='Stop'
$stdout=Join-Path $PSScriptRoot 'render.log'
$stderr=Join-Path $PSScriptRoot 'render.err'
if ((Test-Path -LiteralPath $stdout) -or (Test-Path -LiteralPath $stderr)) { throw 'Preserve existing logs; use a new render batch' }
$blender='C:/Program Files/Blender Foundation/Blender 4.4/blender.exe'
$script=Join-Path $PSScriptRoot 'render.py'
$job=Start-Process -FilePath $blender -ArgumentList @('-b','-t','2','--factory-startup','--python-exit-code','1','--python',$script) -WindowStyle Hidden -RedirectStandardOutput $stdout -RedirectStandardError $stderr -PassThru
$job.WaitForExit()
if ($job.ExitCode -ne 0) { throw ('Close-up failed; retain logs: '+$job.ExitCode) }
'Read-only close-up render complete.'
