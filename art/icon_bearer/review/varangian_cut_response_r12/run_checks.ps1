param([Parameter(Mandatory=$true)][string]$Blend)
$ErrorActionPreference='Stop'
$repo=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../../../..'))
$runner=Join-Path $repo 'art/varangian/gear/run_blender.ps1'
$folder=Split-Path -Parent ([IO.Path]::GetFullPath($Blend))
Push-Location -LiteralPath $repo
try {
    # One owned Blender process at a time. Stop at the first failed gate;
    # do not render, publish or infer acceptance from a partial pass.
    foreach ($name in @('check_hotspot','check_equipment_hotspot','audit_native_inputs','verify_banner_timing','inspect_response','measure_settle','audit')) {
        $arguments=@{Script=(Join-Path $PSScriptRoot ($name+'.py'));Blend=$Blend;Tag=('ib_response_r17_'+$name);TimeoutSec=3600}
        if ($name -eq 'measure_settle') { $arguments.ScriptArgs=@('--folder='+$folder) }
        & $runner @arguments
    }
    Write-Output 'Source checks completed. Inspect recorded settling result; source author review and installation are separate.'
} finally { Pop-Location }
