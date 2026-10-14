param([Parameter(Mandatory=$true)][string]$Script,[Parameter(Mandatory=$true)][string]$Tag)
$ErrorActionPreference='Stop'
$stdout=Join-Path $PSScriptRoot ($Tag+'.log')
$stderr=Join-Path $PSScriptRoot ($Tag+'.err')
if ((Test-Path -LiteralPath $stdout) -or (Test-Path -LiteralPath $stderr)) { throw 'Keep previous logs; use a fresh run tag' }
$evidenceRoot='C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r107/run_inputs'
$snapshot=Join-Path $evidenceRoot $Tag
if (Test-Path -LiteralPath $snapshot) { throw 'Keep previous input snapshot; use a fresh run tag' }
New-Item -ItemType Directory -Path $snapshot -Force | Out-Null
$hashes=@()
foreach ($source in (Get-ChildItem -LiteralPath $PSScriptRoot -File -Filter '*.py')) {
    Copy-Item -LiteralPath $source.FullName -Destination (Join-Path $snapshot $source.Name)
    $hashes += [pscustomobject]@{path=$source.FullName; sha256=(Get-FileHash -LiteralPath $source.FullName -Algorithm SHA256).Hash.ToLower()}
}
$hashes | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $snapshot 'input_hashes.json') -Encoding utf8
$blender='C:/Program Files/Blender Foundation/Blender 4.4/blender.exe'
$job=Start-Process -FilePath $blender -ArgumentList @('-b','-t','2','--factory-startup','--python-exit-code','1','--python',(Join-Path $PSScriptRoot $Script)) -WindowStyle Hidden -RedirectStandardOutput $stdout -RedirectStandardError $stderr -PassThru
$job.WaitForExit()
if ($job.ExitCode -ne 0) { throw ('Native job failed; retain logs: '+$job.ExitCode) }
'Native job complete: '+$Tag
