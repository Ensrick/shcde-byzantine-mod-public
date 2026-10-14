param([Parameter(Mandatory=$true)][string]$Script,[Parameter(Mandatory=$true)][string]$Tag)
$ErrorActionPreference='Stop'
$stdout=Join-Path $PSScriptRoot ($Tag+'.log')
$stderr=Join-Path $PSScriptRoot ($Tag+'.err')
if ((Test-Path -LiteralPath $stdout) -or (Test-Path -LiteralPath $stderr)) { throw 'Keep previous logs; use a fresh run tag' }
$blender='C:/Program Files/Blender Foundation/Blender 4.4/blender.exe'
$job=Start-Process -FilePath $blender -ArgumentList @('-b','-t','2','--factory-startup','--python-exit-code','1','--python',(Join-Path $PSScriptRoot $Script)) -WindowStyle Hidden -RedirectStandardOutput $stdout -RedirectStandardError $stderr -PassThru
$job.WaitForExit()
if ($job.ExitCode -ne 0) { throw ('Native job failed; retain logs: '+$job.ExitCode) }
'Native job complete: '+$Tag
