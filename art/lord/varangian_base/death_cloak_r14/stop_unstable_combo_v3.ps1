$ErrorActionPreference='Stop'
$lordStopBase=Join-Path $PSScriptRoot 'stop_unstable_combo_v2.ps1'
$lordStopCode=Get-Content -Raw -LiteralPath $lordStopBase
$lordStopCode=$lordStopCode.Replace('stopped_warmup_evidence_v2','stopped_warmup_evidence_v3')
$lordRootLiteral="'"+$PSScriptRoot.Replace("'","''")+"'"
$lordStopCode=$lordStopCode.Replace('$PSScriptRoot',$lordRootLiteral)
$lordStopCode=$lordStopCode.Replace('Invoke-Expression $lordCode',('$lordCode=$lordCode.Replace(''$PSScriptRoot'','+$lordRootLiteral+'); Invoke-Expression $lordCode'))
Invoke-Expression $lordStopCode
