# Rebuild and re-validate the skirt-fix candidate headless (Blender 4.4, below-normal priority).
# Run from anywhere; about 8 minutes. Inputs are only read: the uniform-scale base, shared_humanoid.blend
# (for the B1 poses) and art/hoplite/actions/b1/*.json.
$ErrorActionPreference = 'Stop'
$here = $PSScriptRoot
$art = (Resolve-Path "$here\..\..\..").Path
$blender = 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe'
$base = "$art\shared_humanoid\candidates\uniform_scale\Byzantine_Spearman_UniformScale_CANDIDATE.blend"
$candidate = "$here\Byzantine_Spearman_SkirtFix_CANDIDATE.blend"
$logs = "$here\out\logs"
New-Item -ItemType Directory -Force $logs | Out-Null

function Invoke-Blender([string]$blend, [string]$script, [string]$log, [string[]]$scriptArgs = @()) {
    $argList = @('--background', '-t', '2', '--factory-startup', '--python-exit-code', '1', ('"' + $blend + '"'),
                 '--python', ('"' + "$here\$script" + '"'))
    if ($scriptArgs.Count) { $argList += '--'; $argList += $scriptArgs }
    $p = Start-Process -FilePath $blender -ArgumentList $argList -NoNewWindow -PassThru `
        -RedirectStandardOutput "$logs\$log.out.txt" -RedirectStandardError "$logs\$log.err.txt"
    try { $p.PriorityClass = 'BelowNormal' } catch {}
    $p.WaitForExit()
    if ($p.ExitCode -ne 0) { throw "$script ($log) failed: see $logs\$log.out.txt" }
    Write-Output "ok  $log"
}

Invoke-Blender "$art\shared_humanoid\shared_humanoid.blend" 'record_b1_world.py' 'record_b1_world'
Invoke-Blender $base 'build_poses.py' 'build_poses'
Invoke-Blender $base 'build_candidate.py' 'build_candidate'
Invoke-Blender $base 'evaluate.py' 'eval_before' @('--tag', 'before')
Invoke-Blender $candidate 'evaluate.py' 'eval_after' @('--tag', 'after')
Invoke-Blender $base 'evaluate.py' 'eval_thigh_follow' @('--tag', 'thigh_follow', '--install', '--variant', 'thigh_follow')
Invoke-Blender $base 'cloth_trial.py' 'cloth_a' @('--config', 'a')
Invoke-Blender $base 'cloth_trial.py' 'cloth_b' @('--config', 'b')
Invoke-Blender $candidate 'shapekey_evidence.py' 'shapekey_evidence'
Invoke-Blender $base 'render_review.py' 'render_before' @('--tag', 'before')
Invoke-Blender $candidate 'render_review.py' 'render_after' @('--tag', 'after')
py -3 "$here\compose_review.py"
py -3 "$here\summarize.py"
