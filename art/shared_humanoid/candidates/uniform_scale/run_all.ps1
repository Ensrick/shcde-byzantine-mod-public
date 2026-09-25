# Uniform-scale candidate, end to end, as separate headless Blender 4.4 processes (low priority, 2 threads):
# measure the approved file -> build + validate the candidate -> build + validate the literal reference
# -> render review panels (approved, candidate, literal) -> compose the sheets (system Python + Pillow).
# The approved files are only read. Outputs: this folder (reports, manifests, candidate blend, review/)
# and out\ (raw arrays, literal blend, logs; git-ignored).
$here = $PSScriptRoot
$repo = (Resolve-Path "$here\..\..\..\..").Path
$exe = 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe'
$approved = "$repo\art\hoplite\shared_spearman\shared_spearman.blend"
$candidate = "$here\Byzantine_Spearman_UniformScale_CANDIDATE.blend"
$literal = "$here\out\Byzantine_Spearman_UniformScale_LITERAL.blend"
$logs = "$here\out\logs"
New-Item -ItemType Directory -Force $logs | Out-Null
$steps = @(
    @($approved, 'measure_approved.py', @(), 'measure_approved'),
    @($approved, 'build_candidate.py', @(), 'build_contact'),
    @($candidate, 'validate_candidate.py', @(), 'validate_contact'),
    @($approved, 'build_candidate.py', @('--variant', 'literal'), 'build_literal'),
    @($literal, 'validate_candidate.py', @('--variant', 'literal'), 'validate_literal'),
    @($approved, 'render_review.py', @('--tag', 'old'), 'render_old'),
    @($candidate, 'render_review.py', @('--tag', 'new'), 'render_new'),
    @($literal, 'render_review.py', @('--tag', 'literal'), 'render_literal')
)
foreach ($st in $steps) {
    $log = "$logs\$($st[3]).log"
    $argv = @('--background', '-t', '2', '--factory-startup', '--python-exit-code', '1', "`"$($st[0])`"",
              '--python', "`"$here\$($st[1])`"", '--') + $st[2]
    $p = Start-Process -FilePath $exe -ArgumentList $argv -NoNewWindow -PassThru -RedirectStandardOutput $log -RedirectStandardError "$log.err"
    try { $p.PriorityClass = 'BelowNormal' } catch {}
    $p.WaitForExit()
    Get-Content $log | Select-String -Pattern '^##'
    if ($p.ExitCode -ne 0) { "FAILED step $($st[3]) (exit $($p.ExitCode))"; Get-Content "$log.err" -Tail 12; exit 1 }
}
py -3 "$here\compose_review.py"
