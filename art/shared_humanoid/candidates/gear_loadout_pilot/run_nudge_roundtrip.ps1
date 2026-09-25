# Adjust-in-Blender round trip as separate headless processes: build -> simulated drag -> writeback -> rebuild.
# Run from anywhere; outputs go to out\nudge next to this script. Blender runs at low priority on 2 threads.
$here = $PSScriptRoot
$repo = (Resolve-Path "$here\..\..\..\..").Path
$exe = 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe'
$approved = "$repo\art\hoplite\shared_spearman\shared_spearman.blend"
$out = "$here\out\nudge"; $logs = "$here\out\logs"
New-Item -ItemType Directory -Force $out, $logs | Out-Null
$steps = @(
    @($approved, @('build'), 'rt_build'),
    @("$out\adjust_me.blend", @('drag'), 'rt_drag'),
    @("$out\adjust_me_marker_moved.blend", @('writeback', 'marker'), 'rt_wb_marker'),
    @("$out\adjust_me_prop_moved.blend", @('writeback', 'prop'), 'rt_wb_prop'),
    @($approved, @('rebuild', 'marker'), 'rt_rebuild_marker'),
    @($approved, @('rebuild', 'prop'), 'rt_rebuild_prop')
)
foreach ($st in $steps) {
    $log = "$logs\$($st[2]).log"
    $args = @('--background', '-t', '2', '--factory-startup', '--python-exit-code', '1', "`"$($st[0])`"", '--python', "`"$here\nudge_roundtrip.py`"", '--') + $st[1]
    $p = Start-Process -FilePath $exe -ArgumentList $args -NoNewWindow -PassThru -RedirectStandardOutput $log -RedirectStandardError "$log.err"
    try { $p.PriorityClass = 'BelowNormal' } catch {}
    $p.WaitForExit()
    Get-Content $log | Select-String -Pattern '^##'
    if ($p.ExitCode -ne 0) { "FAILED step $($st[2]) (exit $($p.ExitCode))"; Get-Content "$log.err" -Tail 12; break }
}