param([string]$Only='')
$ErrorActionPreference='Stop'
$python='C:/Users/danjo/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe'
foreach($style in @('scale','lamellar')) {
 foreach($kind in @('ordinary_saber','arrow_saber','ordinary_lance','arrow_lance','cheer_saber','cheer_lance')) {
  $case=$style+':'+$kind
  if ($Only -and $Only -ne $case) {continue}
  $delivery=Join-Path $PSScriptRoot ($style+'_'+$kind+'_delivery.json')
  if(Test-Path -LiteralPath $delivery){continue}
  & (Join-Path $PSScriptRoot 'run.ps1') -Script render.py -Tag ('full_'+$style+'_'+$kind+'1') -Case $case
  & $python -X utf8 (Join-Path $PSScriptRoot 'pack.py') $case
  if($LASTEXITCODE -ne 0){throw ('Lossless packing/verification failed: '+$case)}
  & (Join-Path $PSScriptRoot 'review_gate.ps1') -Mode Retention
 }
}
