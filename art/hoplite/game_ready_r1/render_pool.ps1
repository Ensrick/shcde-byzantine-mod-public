param([int]$Parallel=3,[int]$ExistingPlainProcess=0,[int[]]$ExistingProcessIds=@(),[switch]$HoldCrosses,[string[]]$Patterns=@('scalloped_star','plain','chi_rho','flower_border','crescent_star','tetragrammatic_cross','four_discs_cross'))
$ErrorActionPreference='Stop'
$repo=(Resolve-Path (Join-Path $PSScriptRoot '../../..')).Path
$blocks=@('walk','walk_x','idle','sit','celebrate','dig','melee_level','melee_up','melee_down','death_back','death_back_arrow','death_forward','alert_private','rest_private','dig_private','run_private','ladder_private')
$queue=[Collections.Generic.Queue[object]]::new()
foreach($pattern in $Patterns){
    if($HoldCrosses -and $pattern -in @('tetragrammatic_cross','four_discs_cross')){continue}
    foreach($beard in @('black','clean')){$queue.Enqueue(@{Pattern=$pattern;Beard=$beard})}
}
$active=[Collections.Generic.List[object]]::new()
foreach($pidValue in $ExistingProcessIds){
    $info=Get-CimInstance Win32_Process -Filter "ProcessId=$pidValue"
    if(-not $info -or $info.CommandLine -notmatch '--pattern (\S+) --beard (\S+)'){continue}
    $pattern=$Matches[1];$beard=$Matches[2];$process=Get-Process -Id $pidValue -ErrorAction SilentlyContinue
    if($process){
        $active.Add(@{Process=$process;Pattern=$pattern;Beard=$beard;Inherited=$true})
        $waiting=@($queue.ToArray() | Where-Object {$_.Pattern -ne $pattern -or $_.Beard -ne $beard});$queue.Clear()
        foreach($entry in $waiting){$queue.Enqueue($entry)}
    }
}
if($ExistingPlainProcess){
    $old=Get-Process -Id $ExistingPlainProcess -ErrorAction SilentlyContinue
    if($old){$active.Add(@{Process=$old;Pattern='plain';Beard='black';Inherited=$true});$null=$queue.Dequeue()}
}
while($queue.Count -or $active.Count){
    for($i=$active.Count-1;$i -ge 0;$i--){
        $job=$active[$i]
        if(-not $job.Process.HasExited){continue}
        $job.Process.WaitForExit()
        $folder=Join-Path $PSScriptRoot "out/$($job.Pattern)/$($job.Beard)"
        $complete=($blocks | Where-Object {-not (Test-Path -LiteralPath "$folder/raw/$_/frames.json")}).Count -eq 0
        if(($job.Inherited -and -not $complete) -or (-not $job.Inherited -and $job.Process.ExitCode -ne 0)){
            Get-Content "$folder/render.err" -Tail 18
            throw "Appearance render failed: $($job.Pattern)/$($job.Beard)"
        }
        Write-Output "Rendered $($job.Pattern)/$($job.Beard)"
        $active.RemoveAt($i)
    }
    while($queue.Count -and $active.Count -lt $Parallel){
        $job=$queue.Dequeue();$folder=Join-Path $PSScriptRoot "out/$($job.Pattern)/$($job.Beard)"
        New-Item -ItemType Directory -Force -Path $folder | Out-Null
        $taskArgs=@('--background','-t','2','--factory-startup','--python-exit-code','1','--python','art/hoplite/game_ready_r1/render.py','--','--pattern',$job.Pattern,'--beard',$job.Beard,'--blocks')+$blocks+@('--resume')
        $p=Start-Process 'C:/Program Files/Blender Foundation/Blender 4.4/blender.exe' -ArgumentList $taskArgs -WorkingDirectory $repo -WindowStyle Hidden -PassThru -RedirectStandardOutput "$folder/render.log" -RedirectStandardError "$folder/render.err"
        $null=$p.Handle;$p.PriorityClass='BelowNormal';$job.Process=$p;$job.Inherited=$false;$active.Add($job)
        Write-Output "Rendering $($job.Pattern)/$($job.Beard)"
    }
    if($active.Count){Start-Sleep -Seconds 3}
}
