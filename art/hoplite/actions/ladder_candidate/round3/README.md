# Hoplite ladder lean and within-cycle rise review

Author request: a ladder leaning about 30 degrees, no standing flash between
cycles, and visible ascent with each climb animation. Interpret the angle as
30 degrees from vertical for this review. This is a candidate, pending verdict.

Source scene: `art/hoplite/buckle_metal_candidate/hoplite_buckle_metal.blend`,
SHA-256 `F17D6E84B4CA11E3836CD70D8B1ED469CD8E38CCB559BC8D7493B867CC3BE132`.
Source motion: `../round2/climb.json`, action `Hoplite_Ladder_Climb_Phases`,
SHA-256 `FC258871D947423245D60F657287E907B7C8F07E8500915BF1E31B779948FB80`.
Neither file is changed or saved. Existing generated motion is a preservation
checkpoint, not a human-motion quality benchmark. Original native Archer climb
sprites from the installed game were inspected as a local diagnostic reference;
those licensed pixels stay in ignored scratch storage and are not distributed.

Allowed edits: whole equipped-rig rigid tilt around the ladder base, preview
guide transform, and retaining the source pelvis/root rise that the installed
export suppresses. No local joint rotations, finger pose, scale, weights, mesh,
material or grip edits. Shield retains the Round 2 back mount; spear remains in
the right hand. The preview ladder is never included in game export.

`render_review.py` wraps the Cycles atlas renderer, with the atlas lighting and
material overrides. It uses OptiX, 16 samples, fixed cameras, and 200 ms per pose
(eight native 25 ms updates). `--two-rungs` repeats the source cycle with 0.30 m
root progression. `--before` reproduces the flattened installed export plus the
native rung-boundary step; it is a diagnostic reconstruction, not game footage.
`--true-side` supplies the second camera. Raw output stays under ignored `_work/`.

Reproduce from the repo root (PowerShell, headless; no scene saves):

```powershell
$env:HOPLITE_HELMET='metal'
& 'C:/Program Files/Blender Foundation/Blender 4.4/blender.exe' --background --factory-startup -t 2 --python art/hoplite/actions/ladder_candidate/round3/render_review.py -- --out art/hoplite/actions/_work/ladder_r3/after --base art/hoplite/buckle_metal_candidate/hoplite_buckle_metal.blend --source ladder_candidate/round2/climb.json --action Hoplite_Ladder_Climb_Phases --facings 2 5 --samples 16 --zoom 2 --two-rungs
```

Repeat with `--before` into `before/`; repeat with `--true-side --facings 5`
into `true_side/`. Then run `package_review.py` with a Python that has Pillow and
numpy. It applies the red team tint and writes GIFs, decoded seam/all-phase sheets,
hash receipt and five-line change note to `review/ladder_lean_r3_2026-10-02/`.

Measured: 30-degree guide angle within 0.0001 degrees, saved finger quaternions
within 1e-7, maximum deform bone length error 1.183e-7 m. Local joint transforms
are inherited without alteration through a whole-rig isometry. Complete body,
gear and cycle seams were visually reviewed at two game angles and true side.
No full anatomy/collision clearance certification is claimed by these checks.

The four delivered clips show two ascending rungs, then restart intentionally.
This restart is not a simulated in-game pause. Descent is not shown. The precise
pixel rise, horizontal rung offsets and alignment to the existing game ladder
must be matched during sprite integration after author approval. Production
`game_ready_r1/render.py` and the installed atlases remain unchanged. Separate
runtime continuity fixes are recorded in `runtime/preview/hoplite_ladder_continuity_fix.json`.
