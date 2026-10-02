param([string[]]$Patterns=@('plain','chi_rho','flower_border','crescent_star','tetragrammatic_cross','four_discs_cross','scalloped_star'),[string[]]$Beards=@('clean','black'),[switch]$GeometryOnly)
$ErrorActionPreference='Stop'
$repo=(Resolve-Path (Join-Path $PSScriptRoot '../../..')).Path
$blocks=@('walk','walk_x','idle','sit','celebrate','dig','melee_level','melee_up','melee_down','death_back','death_back_arrow','death_forward','alert_private','rest_private','dig_private','run_private','ladder_private')
foreach($pattern in $Patterns){foreach($beard in $Beards){
    $folder=Join-Path $PSScriptRoot "out/$pattern/$beard";New-Item -ItemType Directory -Force -Path $folder | Out-Null
    $taskArgs=@('--background','-t','2','--factory-startup','--python-exit-code','1','--python','art/hoplite/game_ready_r1/render.py','--','--pattern',$pattern,'--beard',$beard,'--blocks')+$blocks
    $mode=if($GeometryOnly){'geometry'}else{'render'}
    $taskArgs+=if($GeometryOnly){'--geometry-only'}else{'--resume'}
    $p=Start-Process 'C:/Program Files/Blender Foundation/Blender 4.4/blender.exe' -ArgumentList $taskArgs -WorkingDirectory $repo -WindowStyle Hidden -PassThru -RedirectStandardOutput "$folder/$mode.log" -RedirectStandardError "$folder/$mode.err"
    $null=$p.Handle;$p.PriorityClass='BelowNormal';$p.WaitForExit()
    if($p.ExitCode -ne 0){Get-Content "$folder/$mode.err" -Tail 24;Get-Content "$folder/$mode.log" -Tail 4;throw "Hoplite $pattern/$beard $mode failed"}
    Get-Content "$folder/$mode.log" -Tail 3
}}
