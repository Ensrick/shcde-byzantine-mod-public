param([string]$Python='C:/Users/danjo/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe')
$ErrorActionPreference='Stop'
$queue=[Collections.Generic.List[object]]::new()
foreach($pattern in @('scalloped_star','plain','chi_rho','flower_border','crescent_star','tetragrammatic_cross','four_discs_cross')){
    foreach($beard in @('black','clean')){$queue.Add(@{Pattern=$pattern;Beard=$beard})}
}
$blocks=@('walk','walk_x','idle','sit','celebrate','dig','melee_level','melee_up','melee_down','death_back','death_back_arrow','death_forward','alert_private','rest_private','dig_private','run_private','ladder_private')
$deadline=(Get-Date).AddHours(4)
while($queue.Count){
    if((Get-Date) -gt $deadline){throw 'Remaining exports did not finish within four hours.'}
    $packed=$false
    for($i=0;$i -lt $queue.Count;$i++){
        $job=$queue[$i];$raw=Join-Path $PSScriptRoot "out/$($job.Pattern)/$($job.Beard)/raw"
        $target=Join-Path $PSScriptRoot "out/package/units/Hoplite/variants/$($job.Pattern)_$($job.Beard)"
        if(Test-Path -LiteralPath $target){$queue.RemoveAt($i);$packed=$true;break}
        if(($blocks | Where-Object {-not (Test-Path -LiteralPath "$raw/$_/frames.json")}).Count){continue}
        try{
            $ready=$true
            foreach($group in @('melee_level','melee_up','melee_down')){
                $doc=Get-Content -LiteralPath "$raw/$group/frames.json" -Raw | ConvertFrom-Json
                if($doc.frames[0].source.reach_recipe -cne 'B3-with-B4-phase4-only'){$ready=$false;break}
            }
        }catch{$ready=$false}
        if(-not $ready){continue}
        & $Python (Join-Path $PSScriptRoot 'package.py') --pattern $job.Pattern --beard $job.Beard
        if($LASTEXITCODE -ne 0){throw "Packing failed: $($job.Pattern)/$($job.Beard)"}
        $queue.RemoveAt($i);$packed=$true;break
    }
    if(-not $packed){Start-Sleep -Seconds 5}
}
Write-Output 'All fourteen appearances packed.'
