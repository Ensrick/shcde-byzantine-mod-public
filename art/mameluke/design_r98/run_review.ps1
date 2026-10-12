param([ValidateSet('prepare','probes','loops')][string]$Stage='prepare')
$ErrorActionPreference='Stop'
$taskRoot=$PSScriptRoot
$blenderPath='C:/Program Files/Blender Foundation/Blender 4.4/blender.exe'
if ($Stage -eq 'prepare') {
    $regression=Get-Content -LiteralPath (Join-Path $taskRoot 'binding_receipt_failure/regression.json') -Raw | ConvertFrom-Json
    if (!$regression.approved_source_unchanged -or !$regression.rows[1].json_serializable) { throw 'Regression prerequisite did not pass' }
    $steps=@(
        @{ Key='contacts_idle_v2'; Script='contacts.py'; Params=@('kind=idle') },
        @{ Key='build_walk_v3'; Script='build.py'; Params=@('kind=walk','tag=v3') },
        @{ Key='contacts_walk'; Script='contacts.py'; Params=@('kind=walk') },
        @{ Key='appearance_bindings'; Script='verify_appearances.py'; Params=@() },
        @{ Key='probe_idle'; Script='render.py'; Params=@('kind=idle','stage=probe') },
        @{ Key='probe_walk'; Script='render.py'; Params=@('kind=walk','stage=probe') }
    )
} elseif ($Stage -eq 'probes') {
    $steps=@(
        @{ Key='probe_idle_v2'; Script='render.py'; Params=@('kind=idle','stage=probe','tag=v2') },
        @{ Key='probe_walk_v2'; Script='render.py'; Params=@('kind=walk','stage=probe','tag=v2') }
    )
} else {
    if (!(Test-Path -LiteralPath (Join-Path $taskRoot 'PROBE_SELF_REVIEW.json'))) { throw 'Inspect the actual native probes before full loops' }
    $steps=@(
        @{ Key='loop_idle'; Script='render.py'; Params=@('kind=idle','stage=loop') },
        @{ Key='loop_walk'; Script='render.py'; Params=@('kind=walk','stage=loop') }
    )
}
$receipt=Join-Path $taskRoot ('queue_'+$Stage+'.json')
if (Test-Path -LiteralPath $receipt) { throw 'Queue result already exists; preserve the previous run' }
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
    if ($job.ExitCode -ne 0) { throw ('Review job failed: '+$step.Key+'; preserve logs and inspect before restarting') }
}
@{ stage=$Stage; current='complete'; completed=$results } | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath $receipt
