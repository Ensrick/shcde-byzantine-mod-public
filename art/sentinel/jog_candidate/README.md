# Sentinel grounded jog candidate (S-03)

This is **not installed**. The user's currently installed Sentinel atlas is the
ByzantineUnits 0.1.23 `body_archer` atlas in `runtime/units/installed.json`.
The game was not launched or modified while this candidate was made.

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

This deliberately trades the springing run for a grounded brisk stride. It
needs in-game visual QA for stride length against the Sentinel's actual travel
speed. If the other chat finishes Sentinel look-2 equipment first, rebuild the
jog from that final source so run and non-run gear match before installation.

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

The packing script generates alpha masks, finishes all 256 frames, verifies
the receipted installed atlas without writing to it, then repacks 1,879
frames into
`runtime/preview/out/sentinel_grounded_candidate/packed/Sentinel/body_archer`.
`verify_candidate.py` confirms all 1,623 non-jog crops, masks, and pivots
remain byte-identical. The 2026-09-27 render passed at 64 samples: all 256
jog slots changed, no frame touched a canvas edge, and no other slot changed.

No art-only Sentinel installer exists yet: deployment must either add a
scoped atomic installer with a receipt update, or be part of a reviewed full
ByzantineUnits install after the game is closed. The generated Blender file,
individual review frames, render log, and sprite outputs are deliberately
untracked; `build_grounded.py` reproduces the action from the tracked source.
