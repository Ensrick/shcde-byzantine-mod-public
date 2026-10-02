# Border Rider R36 — eight standing-shot directions

**Scope correction, 2026-10-01:** the author meant independent horse heading
and rider aim: 64 combinations standing and 64 riding. R36 covers only eight
aligned standing combinations and is incomplete for that request. See
[independent shooting coverage](../../SHOOTING_COVERAGE.md) for the verified
native layer mechanism and required next review.

2026-10-01. Author requests eight shooting directions on the current shared
mount and fitted Border Rider. This round is a 3D review candidate, not approval,
sprite packing or installation. Retain the R28 relaxed idle, R34 attentive
candidate and R35 movement as separate, unchanged files.

## Scope and source

Assemble the uniform-scale humanoid source scene, the R34 frozen dependencies,
current Warrior PBR outfit, original baked mitten hands, R29 team textiles,
updated right riding quiver and R31/R32 saddle/harness/reins. Actual input hashes
are recorded by `shoot_directions_r36.py` in the output manifest. Do not save or
redistribute an assembled private-model blend. See the existing source/license
records in `art/border_rider_warrior/` and `art/horse/SOURCES.md`.

The starting shot is the older keyed draft in `build_actions.py` and
`data/actions.json`. It is a preservation baseline, not a human-authored motion
reference or evidence that the animation is convincing. It already supplies a
coordinated seat/chest/head plan and both-arm target solving. This adaptation
retains that structure, adapting the hold/quiver to the current kit, removing
the old experimental digit wrap and smoothing the complete bow-arm chain during
the lift and return. Original finger local transforms remain neutral on this
specific baked source rig; this operation is not appropriate on an arbitrary rig.

The bow's round grip stays at the current palm center. An action-specific grip
roll allows the hand/forearm to turn during the lift without changing the mitten
mesh. A limited full-draw search evaluated wrist/reach and actual outfit/string
contacts; it supplied candidate parameters, not a general anatomical solver.
Nocking is lifted 12 cm; the arrow rest is 3.5 cm above the bow grip. The existing
arrow model is retained. Reins remain saddle-side while the draw hand is free,
as the author allowed. The shield remains hidden pending its own fit; this round
does not imply that shooting with the shield has been completed.

## Directions and timing

Render all 32 upper-body phases in all eight aligned horse/aim facings, 256
actual Cycles PNGs. Native facing `0` is right-back, `3` is front and `7` is back;
the review labels are one-based Facing 1–8. Use the native `facing_turn` transform,
the actual sprite camera (30 degree elevation) and sprite-config lighting.
The fixed 4.10 m orthographic field includes the horse, hooves, tail and spear.
Each individual view is 432 pixels square; the montage is a reduced review copy.

Use the Horse Archer's 39-entry shot table at 50 ms/entry: 1.95 s per cycle.
Release is phase 22; hide the held arrow then, because the engine creates the
flying projectile. See `art/hoplite/CARRIER_HORSE_ARCHER.md` for the measured
carrier tables. No new live-game timing trace is claimed.

**This is eight aligned standing-shot facings.** It is not a certification of
the native 8 horse directions × 8 independent aim directions, moving shots,
arbitrary relative torso turns, or the game's asynchronous upper/lower horse
clock. Those remain separate work and review. No moving-shot result is implied
by R35's accepted-looking movement or by rotating the combined standing actor.

## Checks and remaining issues

The full manifest records 32 sampled poses, nonempty original left fist core
comparison (3 micrometre tolerance), all original digit local matrices, evaluated
saddle alignment, forearm/body contacts, wood-bow contacts, actual drawn-string
contacts, arrow/outfit/horse contacts and R32 rein clearance. Mesh topology,
coordinates, UVs, weights and node-material signatures are compared after
returning the re-draped garment to the same relaxed neutral. These are local
measurements, not proof of continuous collision freedom or human motion quality.

Contact failures are **recorded, not passed**. The arrow/string transition and
some draw/release contacts remain unresolved; inspect the loop and decide the
next pose correction before export. The older `contacts.bow_string_*` fields
refer to a hidden legacy brace string and cannot certify the visible drawn
string. Use `drawn_string_body_horse_pairs` and `drawn_string_other_pairs` for
the visible string. String/draw-hand contact can be intentional; body, bracer
and equipment contacts still require inspection. The original left fist core
is checked geometrically; the right digit transforms are protected, but the
right source mesh core/socket fit is not separately certified. A passing left
fist preservation check does not certify the right draw grip.

Author review pending. This candidate must not become FINAL or be installed
merely because it has eight directions or a source-preservation receipt.

## Reproduce locally

From the repository root, use the existing headless runner:

```powershell
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 `
  -Blend art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend `
  -Script art/border_rider/candidates/shared_mount/shoot_directions_r36.py `
  -Tag br_r36_eight_facings
python art/border_rider/candidates/shared_mount/compose_shoot_directions_r36.py
```

Composition requires Pillow. For diagnostics, pass `-ScriptArgs --probe,--check-all`
to check all phases without renders, `--probe` for close key-pose views or
`--probe,--diagnose` for actual material/arm-side collision diagnostics at three
key phases. `--search-grip` and `--search-clear` are bounded diagnostic searches;
they do not save models or auto-approve a pose. The final manifest records actual
parameter values and source hashes so a probe cannot be confused with a full run.

Outputs live in `art/border_rider/review/shoot_directions_r36/`: one eight-facing
GIF, eight individual GIFs, nock/full-draw/release sheets and a full manifest.
Raw intermediate probes are local scratch and should not be used as the final
source of the review. No atlas, installed file, runtime or game process is touched.

## Process lesson

When equipment/fist geometry changes, recheck the old shot against the actual
new outfit. Preserve fingers, locate the real palm center, consider the whole
shoulder/elbow/wrist chain and include the real string rather than an invisible
brace proxy. Key-pose clearance does not imply transition clearance: the full
32-phase diagnostic found contacts the initial key-pose probe missed. Keep these
failures visible in the handoff and separate a directional review from an
approved shot ready for the native split-layer atlas.
