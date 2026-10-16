param([string]$Script,[string]$Tag,[string]$Case='')
$ErrorActionPreference='Stop'
if ($Script -in @('render_clocks.py','render_layers.py')) {
 & (Join-Path $PSScriptRoot 'review_gate.ps1') -Mode Retention
 & (Join-Path $PSScriptRoot 'review_gate.ps1') -Mode Check -RequiredGiB 0.20
}
$stdout=Join-Path $PSScriptRoot ($Tag+'.log');$stderr=Join-Path $PSScriptRoot ($Tag+'.err')
if ((Test-Path -LiteralPath $stdout) -or (Test-Path -LiteralPath $stderr)) {throw 'Fresh log tag required'}
$snapshot=Join-Path 'C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r116/run_inputs' $Tag
if(Test-Path -LiteralPath $snapshot){throw 'Preserve prior inputs'}
New-Item -ItemType Directory -Path $snapshot -Force | Out-Null
$hashes=@()
foreach($source in (Get-ChildItem -LiteralPath $PSScriptRoot -File -Filter '*.py')){
 Copy-Item -LiteralPath $source.FullName -Destination (Join-Path $snapshot $source.Name)
 $hashes += [pscustomobject]@{path=$source.FullName;sha256=(Get-FileHash -LiteralPath $source.FullName -Algorithm SHA256).Hash.ToLower()}
}
$hashes | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $snapshot 'input_hashes.json') -Encoding utf8
$arguments=@('-b','-t','2','--factory-startup','--python-exit-code','1','--python',(Join-Path $PSScriptRoot $Script))
if($Case){$arguments+=@('--',$Case)}
$job=Start-Process -FilePath 'C:/Program Files/Blender Foundation/Blender 4.4/blender.exe' -ArgumentList $arguments -WindowStyle Hidden -RedirectStandardOutput $stdout -RedirectStandardError $stderr -Wait -PassThru
if($job.ExitCode -ne 0){throw ('Native job failed; preserve logs: '+$job.ExitCode)}
'Native job complete: '+$Tag

