param([Parameter(Mandatory=$true)][string]$Scene,[Parameter(Mandatory=$true)][string]$Directory,[Parameter(Mandatory=$true)][string]$Tag)
$ErrorActionPreference='Stop'
$lordSource=Join-Path $PSScriptRoot 'run_self_clear_rest_v1.ps1'
$lordRunCode=Get-Content -Raw -LiteralPath $lordSource
$lordRunCode=$lordRunCode.Replace('native_self_clear_rest_v1.py','native_self_clear_rest_v2.py')
$lordRunCode=$lordRunCode.Replace('$PSScriptRoot',("'"+$PSScriptRoot.Replace("'","''")+"'"))
# Execute its parameter block with the already-bound values; source root is explicit.
& ([ScriptBlock]::Create($lordRunCode)) -Scene $Scene -Directory $Directory -Tag $Tag
