param([ValidateSet('fit_v3','proofs','loops')][string]$Stage='fit_v3')
$ErrorActionPreference='Stop'
$taskRoot=$PSScriptRoot
$blenderPath='C:/Program Files/Blender Foundation/Blender 4.4/blender.exe'
if ($Stage -eq 'fit_v3') {
    if (!(Test-Path -LiteralPath (Join-Path $taskRoot 'capture_receipt.json'))) { throw 'Complete source capture required' }
    $steps=@(
        @{ Key='control_regression_v2'; Script='control_regression.py'; Params=@() },
        @{ Key='build_v2'; Script='build.py'; Params=@('kind=idle','tag=v2') },
        @{ Key='contacts_v2'; Script='contacts.py'; Params=@('kind=idle') },
        @{ Key='appearance_bindings'; Script='verify_appearances.py'; Params=@() },
        @{ Key='native_dependencies'; Script='native_dependencies.py'; Params=@() },
        @{ Key='probe_v2'; Script='render.py'; Params=@('kind=idle','stage=probe','tag=v2') }
    )
} elseif ($Stage -eq 'proofs') {
    if (!(Test-Path -LiteralPath (Join-Path $taskRoot 'idle_probe_v2_render_receipt.json'))) { throw 'Complete fitted native probes required' }
    $steps=@(
        @{ Key='arm_contacts'; Script='arm_contacts.py'; Params=@() },
        @{ Key='probe_before'; Script='render.py'; Params=@('kind=idle','stage=probe','tag=before','aux=before') },
        @{ Key='probe_arms'; Script='render.py'; Params=@('kind=idle','stage=probe','tag=arms','aux=arms') }
    )
} else {
    if (!(Test-Path -LiteralPath (Join-Path $taskRoot 'PROBE_SELF_REVIEW.json'))) { throw 'Inspect the actual native probes before full loops' }
    $steps=@(@{ Key='loop_idle'; Script='render.py'; Params=@('kind=idle','stage=loop') })
}
$receipt=Join-Path $taskRoot ('queue_'+$Stage+'.json')
if (Test-Path -LiteralPath $receipt) { throw 'Existing queue receipt; preserve before correction' }
$results=@()
foreach ($step in $steps) {
    $stdout=Join-Path $taskRoot ($step.Key+'.log')
    $stderr=Join-Path $taskRoot ($step.Key+'.err')
    if ((Test-Path -LiteralPath $stdout) -or (Test-Path -LiteralPath $stderr)) { throw ('Existing log: '+$step.Key) }
    $args=@('-b','-t','1','--factory-startup','--python-exit-code','1','--python',(Join-Path $taskRoot $step.Script),'--')+$step.Params
    $began=(Get-Date).ToUniversalTime().ToString('o')
    @{ stage=$Stage; current=$step.Key; completed=$results; began=$began } | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath $receipt
    $job=Start-Process -FilePath $blenderPath -ArgumentList $args -WindowStyle Hidden -RedirectStandardOutput $stdout -RedirectStandardError $stderr -PassThru
    $job.WaitForExit()
    $results+=@{ step=$step.Key; exit_code=$job.ExitCode; began=$began; ended=(Get-Date).ToUniversalTime().ToString('o'); log=$stdout; error=$stderr }
    @{ stage=$Stage; current=$step.Key; completed=$results } | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath $receipt
    if ($job.ExitCode -ne 0) { throw ('Review job failed: '+$step.Key+'; preserve logs before correction') }
}
@{ stage=$Stage; current='complete'; completed=$results } | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath $receipt
