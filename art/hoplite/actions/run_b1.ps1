# Rebuild every Stage B1 state, its review sheet, and Hoplite_B1_Actions.blend, from the repository root.
#   pwsh -File art/hoplite/actions/run_b1.ps1 [-Base <base .blend>]
# Blender runs headless at below-normal priority (ANIMATION_PLAYBOOK.md appendix A). Idle runs first:
# the sit and celebrate builders read b1/idle.json. Sheets need Python 3 with Pillow (py -3).
param([string]$Base = "art/shared_humanoid/shared_humanoid.blend")
$ErrorActionPreference = "Stop"
$blender = 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe'
$here = "art/hoplite/actions"
$logs = Join-Path $here "_work/b1_logs"
New-Item -ItemType Directory -Force $logs | Out-Null

function Invoke-Blender([string]$script) {
    $name = [IO.Path]::GetFileNameWithoutExtension($script)
    $argList = @('--background', '-t', '2', '--factory-startup', '--python-exit-code', '1', "`"$Base`"",
                 '--python', "`"$script`"")
    $p = Start-Process -FilePath $blender -ArgumentList $argList -NoNewWindow -PassThru `
        -RedirectStandardOutput "$logs/$name.log" -RedirectStandardError "$logs/$name.err"
    $null = $p.Handle
    $p.PriorityClass = 'BelowNormal'
    $p.WaitForExit()
    if ($p.ExitCode -ne 0) { throw "$script failed (exit $($p.ExitCode)); see $logs/$name.log" }
}

foreach ($state in 'idle', 'walk', 'melee', 'death_back', 'death_forward', 'sit', 'dig', 'celebrate') {
    Invoke-Blender "$here/build_$state.py"
    py -3 "$here/b1_sheet.py" $state
    if ($LASTEXITCODE -ne 0) { throw "sheet for $state failed" }
}
Invoke-Blender "$here/assemble_b1.py"
"B1 rebuilt from $Base"
