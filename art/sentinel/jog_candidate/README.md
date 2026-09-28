# Sentinel grounded jog candidate (S-03)

The first grounded jog was installed for author QA at 20:26 on 2026-09-27,
as recorded in `runtime/units/ART_QA_INSTALL.md`. It is not yet accepted.
The second, double-cadence candidate described below remains **offline only**.
The game was not launched while either animation was authored.

The current `Sentinel_Run` action inherits Hoplite B3 `Jog_Fwd_Loop`. Its
soles reach 312 mm above the ground; the left foot plants only for frames
1–3 and the right for 18–21 of a 32-frame loop. Pelvis height spans 226 mm.
That makes the sprite look airborne for most of each stride, matching the
author's report that the Sentinels hop when jogging.

`build_grounded.py` makes an isolated Blender file from the current Sentinel
source. The approved `Sentinel_Walk` supplies the lower body and planted
footpath; the existing jog supplies its bow-carry arms and a 55% upper-body
motion layer. The result retains 32 phases and the same game-facing slot map.
It does not change unit travel speed or stock Archer sprites. Diagnostic
checks found a foot within 4 mm of the ground on every frame, minimum sole
height 1 mm, planted drift 0.1 mm, and pelvis height span 53 mm. See
`grounded_report.json` and `review/sentinel_jog_before_after.png` (game camera,
57.37 px/m, enlarged 2× for inspection).

The first candidate deliberately trades the springing run for a grounded
brisk stride. A later static carrier audit found a likely skating mismatch:
native Archer run covers four tile sub-steps per 16-phase cycle while walk
covers two; that candidate repeated only one 1.296 m walk pose-stride per run
cycle. Actual tile-to-metre scale remains unmeasured, but the two-to-one
relative movement ratio is measured in `art/hoplite/CARRIER_ARCHER.md`.

`build_long_grounded.py` tested retaining the original jog's longer leg path
while lowering its airborne pelvis. It reduced bounce but left the planted
foot almost stationary for several poses (contact speed median 0.026 m per
sample, range -0.020 to 0.069). This variant is rejected for likely skating.

`build_double_cadence.py` is the selected **offline** follow-up: two grounded
walk-derived strides during one native run cycle. That covers 2 × 1.296 =
2.592 m in pose-space over 32 render samples, matching the carrier's 2:1
run/walk ground-step ratio without stretching 0.8 m legs. All 32 frames keep
one foot within 10 mm of the ground; the sole minimum is 1 mm, planted drift
is 2.5 mm, pelvis height spans 53 mm and loop seam is 9.98°. The legs move
twice as quickly, so live timing QA remains essential. See
`review/sentinel_jog_three_way.png` and the 40 fps previews in the review
subfolders. If Sentinel look-2 equipment is finalized first, regenerate
against that art so every state has matching gear.

Rebuild source and review, headlessly from the repository root:

```powershell
& 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe' --background -t 2 --factory-startup --python-exit-code 1 'art/sentinel/Sentinel_Actions.blend' --python 'art/sentinel/jog_candidate/build_grounded.py'
& 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe' --background -t 2 --factory-startup --python-exit-code 1 'art/sentinel/jog_candidate/Sentinel_Actions_Grounded.blend' --python 'art/sentinel/jog_candidate/render_compare.py'
py -3.13 art/sentinel/jog_candidate/compose_compare.py
```

The full-quality sprite route uses
`runtime/preview/tools/unit_sentinel_grounded.py` and an absolute `--out`
path. Only block `run` is rendered. From the repository root:

```powershell
$out = (Join-Path (Get-Location).Path 'runtime/preview/out/sentinel_grounded_candidate')
& 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe' --background -t 2 --factory-startup --python-exit-code 1 --python 'runtime/preview/tools/render_unit_sprites.py' -- --unit sentinel_grounded --out $out --blocks run --samples 64
pwsh -NoProfile -File 'art/sentinel/jog_candidate/pack_candidate.ps1'
```

For the selected double-cadence prototype, rebuild and render headlessly with:

```powershell
& 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe' --background -t 2 --factory-startup --python-exit-code 1 'art/sentinel/Sentinel_Actions.blend' --python 'art/sentinel/jog_candidate/build_double_cadence.py'
$out = (Join-Path (Get-Location).Path 'runtime/preview/out/sentinel_double_candidate')
& 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe' --background -t 2 --factory-startup --python-exit-code 1 --python 'runtime/preview/tools/render_unit_sprites.py' -- --unit sentinel_double --out $out --blocks run --samples 64
pwsh -NoProfile -File 'art/sentinel/jog_candidate/pack_candidate.ps1' -Variant double
```

The packing script generates alpha masks, finishes all 256 frames, verifies
the receipted installed atlas without writing to it, then repacks 1,879
frames into
`runtime/preview/out/sentinel_double_candidate/packed/Sentinel/body_archer`.
`verify_candidate.py` confirms all 1,623 non-jog crops, masks, and pivots
remain byte-identical and all 256 jog slots were replaced. Against the first
grounded candidate, 248 run crops change; the eight phase-zero facings are
intentionally pixel-identical because both clips start from the same pose.
The 64-sample render,
native-size review, pack verification, and art-only installer dry run are
required before a deployment decision.

The separate `runtime/units/install_unit_art.ps1` supports a Sentinel-only
dry run, checks the installed receipt, and preserves rollback files on a real
install after the game is closed. This prototype must not be installed
automatically; the author is reviewing the first grounded candidate in game.
The generated Blender file, individual review frames, render log, and sprite
outputs are deliberately untracked; `build_double_cadence.py` reproduces the
new action from the tracked Sentinel source.
