$ErrorActionPreference='Stop'
foreach($style in @('scale','lamellar')) {
 $receipt=Join-Path (Split-Path $PSScriptRoot -Parent) ('design_r116/'+$style+'_layer_delivery.json')
 while(-not (Test-Path -LiteralPath $receipt)){Start-Sleep -Seconds 20}
 $result=Get-Content -LiteralPath $receipt -Raw | ConvertFrom-Json
 if(-not $result.all_numeric_pass){throw 'Layer checks need review; do not advance gallery queue'}
}
& 'C:/Users/danjo/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe' -X utf8 (Join-Path $PSScriptRoot 'queue_coverage.py')
if($LASTEXITCODE -ne 0){throw 'Gallery coverage queue failed'}
