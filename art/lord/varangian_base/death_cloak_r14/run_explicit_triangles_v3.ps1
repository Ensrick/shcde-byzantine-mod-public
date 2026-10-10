param([Parameter(Mandatory=$true)][string]$Scene,[Parameter(Mandatory=$true)][string]$Directory,[Parameter(Mandatory=$true)][string]$Tag)
$ErrorActionPreference='Stop'
$lordRunCode=Get-Content -Raw -LiteralPath (Join-Path $PSScriptRoot 'run_self_clear_rest_v1.ps1')
$lordRunCode=$lordRunCode.Replace('native_self_clear_rest_v1.py','native_explicit_triangles_v3.py').Replace('^lord_death_r14_self_clear_','^lord_death_r14_triangles_')
$lordRunCode=$lordRunCode.Replace('$PSScriptRoot',("'"+$PSScriptRoot.Replace("'","''")+"'"))
& ([ScriptBlock]::Create($lordRunCode)) -Scene $Scene -Directory $Directory -Tag $Tag
