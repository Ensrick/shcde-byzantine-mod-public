# Rebuild every Stage B2 state, its review sheet, Hoplite_B2_Actions.blend and its validation, from the
# repository root:
#   pwsh -File art/hoplite/actions/run_b2.ps1
# Blender runs headless at below-normal priority (ANIMATION_PLAYBOOK.md appendix A). The idle runs
# first: celebrate and sit start from b2/idle.json. Sheets need Python 3 with Pillow (py -3).
$ErrorActionPreference = "Stop"
$blender = 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe'
$base = "art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend"
$here = "art/hoplite/actions"
$logs = Join-Path $here "_work/b2_logs"
New-Item -ItemType Directory -Force $logs | Out-Null

function Invoke-Blender([string]$blend, [string]$script, [string]$log, [string[]]$scriptArgs = @()) {
    $argList = @('--background', '-t', '2', '--factory-startup', '--python-exit-code', '1', "`"$blend`"",
                 '--python', "`"$script`"")
    if ($scriptArgs.Count -gt 0) { $argList += '--'; $argList += $scriptArgs }
    $p = Start-Process -FilePath $blender -ArgumentList $argList -NoNewWindow -PassThru `
        -RedirectStandardOutput "$logs/$log.log" -RedirectStandardError "$logs/$log.err"
    $null = $p.Handle
    $p.PriorityClass = 'BelowNormal'
    $p.WaitForExit()
    if ($p.ExitCode -ne 0) { throw "$script $scriptArgs failed (exit $($p.ExitCode)); see $logs/$log.log" }
}

function Build([string]$builder, [string]$state, [string[]]$scriptArgs = @(), [switch]$Hands) {
    Invoke-Blender $base "$here/$builder.py" $state $scriptArgs
    py -3 "$here/b1_sheet.py" $state b2
    if ($LASTEXITCODE -ne 0) { throw "sheet for $state failed" }
    if ($Hands) {                               # the right fist's close-ups
        py -3 "$here/b1_sheet.py" $state b2 hands
        if ($LASTEXITCODE -ne 0) { throw "hand sheet for $state failed" }
    }
}

Build "b2_idle" "idle" -Hands
Build "b2_walk" "walk" -Hands
Build "b2_melee" "melee" @("level") -Hands
Build "b2_melee" "melee_up" @("up") -Hands
Build "b2_melee" "melee_down" @("down") -Hands
Build "b2_death" "death_back" @("back")
Build "b2_death" "death_back_arrow" @("back_arrow")
Build "b2_death" "death_forward" @("forward")
Build "b2_dig" "dig"
Build "b2_celebrate" "celebrate"
Build "b2_sit" "sit"
Invoke-Blender $base "$here/assemble_b2.py" "assemble_b2"
Invoke-Blender "$here/Hoplite_B2_Actions.blend" "$here/validate_b2_assembly.py" "validate_b2_assembly"
"B2 rebuilt and validated"
