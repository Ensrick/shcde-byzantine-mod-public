# Rebuild every repaired Hoplite model file from its approved source, then fingerprint the sleeves.
# Master + the six installed shield-pattern scenes (combat_game_ready_r6/inputs.json) + the dig branch (R16).
# Headless Blender 4.4, below-normal priority, 3 at a time. Refuses to overwrite existing outputs.
$ErrorActionPreference = 'Stop'
$here = $PSScriptRoot
$hop = Split-Path $here
$exe = 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe'
$jobs = @(
  @('buckle_metal_candidate\hoplite_buckle_metal.blend', 'model\hoplite_sleeve_join.blend'),
  @('shield_icon_candidate\patterns_round1\crescent_star\hoplite_crescent_star.blend', 'out\patterns\patterns_round1\crescent_star\hoplite_crescent_star.blend'),
  @('shield_icon_candidate\patterns_round1\flower_border\hoplite_flower_border.blend', 'out\patterns\patterns_round1\flower_border\hoplite_flower_border.blend'),
  @('shield_icon_candidate\patterns_round3\four_discs_cross\hoplite_four_discs_cross.blend', 'out\patterns\patterns_round3\four_discs_cross\hoplite_four_discs_cross.blend'),
  @('shield_icon_candidate\patterns_round3\tetragrammatic_cross\hoplite_tetragrammatic_cross.blend', 'out\patterns\patterns_round3\tetragrammatic_cross\hoplite_tetragrammatic_cross.blend'),
  @('shield_icon_candidate\round2\hoplite_chi_rho.blend', 'out\patterns\round2\hoplite_chi_rho.blend'),
  @('shield_icon_candidate\star_pattern_round2\scalloped_star\hoplite_scalloped_star.blend', 'out\patterns\star_pattern_round2\scalloped_star\hoplite_scalloped_star.blend'),
  @('actions\dig_elbow_r16\out\hoplite_grip_locked_elbow_r16.blend', 'out\r16_sleeve_join.blend')
)
New-Item -ItemType Directory -Force "$here\out", "$here\diagnostics\out" | Out-Null
$running = @()
foreach ($j in $jobs) {
  $src = Join-Path $hop $j[0]; $dst = Join-Path $here $j[1]
  if (Test-Path $dst) { throw "Refusing to overwrite $dst" }
  New-Item -ItemType Directory -Force (Split-Path $dst) | Out-Null
  $n = [IO.Path]::GetFileNameWithoutExtension($dst)
  $p = Start-Process -FilePath $exe -ArgumentList @('--background', '--factory-startup', '-t', '2', "`"$src`"", '--python', "`"$here\apply_sleeve_join.py`"", '--', "`"$dst`"", "`"$here\out\apply_$n.json`"") -RedirectStandardOutput "$here\out\apply_$n.log" -RedirectStandardError "$here\out\apply_$n.err" -NoNewWindow -PassThru
  try { $p.PriorityClass = 'BelowNormal' } catch {}
  $running += $p
  if ($running.Count -ge 3) { $running | ForEach-Object { $_.WaitForExit() }; $running = @() }
}
$running | ForEach-Object { $_.WaitForExit() }
$prints = @{}
foreach ($j in $jobs) {
  $dst = Join-Path $here $j[1]; $n = [IO.Path]::GetFileNameWithoutExtension($dst)
  if (-not (Select-String -Path "$here\out\apply_$n.log" -Pattern 'SLEEVE_JOIN_APPLIED' -Quiet)) { throw "Repair failed for $n" }
  & $exe --background --factory-startup -t 1 "$dst" --python "$here\diagnostics\fingerprint_arm_meshes.py" -- "join_$n" *> "$here\out\fp_$n.log"
  $o = (Get-Content "$here\diagnostics\out\fingerprint_join_$n.json" -Raw | ConvertFrom-Json).objects
  $prints[$n] = '{0} {1}' -f $o.Byzantine_Padded_Sleeve_L.geometry_weights_sha256, $o.Byzantine_Padded_Sleeve_R.geometry_weights_sha256
  Write-Output ('{0,-36} {1}' -f $n, $prints[$n])
}
