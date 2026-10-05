# Lord attack — complete motion for review

Scene:
`D:/CodexArtBackups/lord-attack-r18/complete_diagonal/Lord_R18_Continuous_Attack_REVIEW.blend`

Action: `Lord_R18_Complete_Overhead_Mace_Attack_and_Recovery`, frames 0–108,
30 fps (3.6 seconds). Preparation, forward diagonal downstroke, a 12 cm backward
right-foot step, 10 degrees of body turn, follow-through and return to ready.
Both original fists remain intact. The mace head drops about 92 cm from the
raised position to impact. This is a complete review candidate, not author
approval or a game deployment.

The source is the protected R13 scene with SHA256
`a7f336b6be788820a598e0315931a85527bd49c6645b90b2b79ac5df18dc7511`.
All 84 mesh data sets, UV/weights, materials, images and 83 rest bones match the
source. All 27 original actions remain unchanged. R16's original native ranges,
controller locations/scales, rest skeleton and 40 finger poses stay sealed.

`verification.json` records 865 reopened eighth-frame evaluations. Required
native, hinge, wrist, grip/channel/roll, arm/torso, mace/torso, ground and
clavicle-cadence checks pass. At 109 integer poses the mace also misses all
eight helmet objects. The action's start/end matrix difference is 0.00448 or
less, with mace-head position difference below 0.1 mm; no exact loop identity
is claimed. The preview runs at actual 1× speed without added endpoint holds.

Two rear-waist skirt triangles contact the hidden trouser seat during 73
integer poses. The aggregate outfit report is deliberately still failed;
`review_readiness.json` distinguishes that finding from the passing core motion
checks. A ±8-degree knee-plane probe did not clear it, so that trial was not
integrated. These small upper-waist contacts need separate outfit cleanup before
claiming complete costume clearance. The cape uses its preserved settled shape
with rigid chest transport, not a new cloth simulation.

The shared raw preservation comparator reports 14 expected differences for the
two now-animated weapon/cape object transforms. Its raw failed report is kept.
`preservation_scope.json` accepts only those exact authorized paths and requires
all original mesh/material/image/rest category hashes to match. No shared
comparator or original guard limit was weakened.

## Repeatable improvements

- Fit complete arm chains and body targets, preserving the calibrated hand
  sockets and original fists. Palm closure alone does not prove a correct swing.
- Check actual weapon inclination and forward/downward head travel, and render
  the attained pose. The earlier numerically safe upright shove was rejected.
- Record absolute clavicle bases for the selected poses. Incremental girdle
  fitting had used the previously fitted parent during a diagnostic search;
  its parameter bounds were not absolute motion limits. The final action
  interpolates recorded absolute bases and independently checks actual cadence;
  it does not accumulate trial rotations on each frame.
- Rotate a root pose using its rig-space `matrix`. `matrix_basis` uses the bone's
  rest axes, so local Z must not be assumed to mean world vertical.
- Use fixed-length two-link leg geometry with planted ankle targets and a small
  hip lowering for the step. Reject unreachable targets instead of stretching.
- Restore exact authored channels after rejected fits. Repeated float32 matrix
  decomposition had caused spurious scale drift; a 128-rejection test now checks
  exact channel preservation. The 22 guard regression tests pass.
- Reopen the saved action and inspect intermediate poses. Keep mechanical,
  asset, outfit and author-review status separate; no single numerical pass
  certifies all human movement or costume contacts.

## Rebuild and review

Use headless Blender 4.4, `run_review.ps1`, and the protected R13 scene.
Set `OPENBLAS_NUM_THREADS=1` and `OMP_NUM_THREADS=2`. The runner stays hidden,
limited to two threads and 900 seconds. The private JSON key checkpoint can
resume the same hashed builder without publishing an incomplete scene.

Selected route: `diagonal_clear_cut.py` (mode `diagonal_recorded`) →
`fixed_girdle.py` → `build_diagonal.py` → `continuous_keys.py` →
`verify_girdle.py` / `preservation.py` → `scope_reports.py` →
`render_complete.py` → `package_complete.py`.
The raw outfit/preservation reports intentionally fail as explained above;
inspect them instead of suppressing their exit codes. `scope_reports.py` is
standard Python; packaging uses Pillow in the configured workspace runtime.
Inputs include the unchanged R18 initial/raised landmark receipt and the R17
body-prior data. SciPy 1.15.3 is isolated under `D:/CodexArtDeps/scipy-1.15.3`;
Blender's bundled dependencies were not replaced. This folder's earlier probes
are diagnostics, not alternate approved animations.

Human-authored source reference remains the installed CC0 KayKit Knight
`2H_Melee_Attack_Chop`, inspected as original frames. The local body adaptation
is not an exact motion transplant. Lord proportions, lead hand and weapon differ.
Full five-camera production-material playback must be reviewed before sprites
or installation. No desktop control or game launch was used.

## Finished playback review

The front, quarter, side, opposite quarter and rear contact sheets were inspected
through preparation, downstroke, follow-through and recovery. Side frames
30/36/39/42 were additionally inspected through the fastest part of the cut.
The hands remain closed around the haft in these rendered views, with no visible
grip reversal. The backward step and body turn accompany the downstroke. The
complete mace stays in frame. This is assistant review of sampled images, not
author approval or proof of every possible intersection.

Playback files, running at actual 1x speed:

- `D:/CodexArtBackups/lord-attack-r18/complete_diagonal/review/attack_front_quarter_side.gif`
- `D:/CodexArtBackups/lord-attack-r18/complete_diagonal/review/attack_opposite_rear.gif`

Both GIFs contain 36 frames at 100 ms each (3.6 seconds), sampled every third
source frame. The duplicate final pose is excluded and no artificial pause is
added. The five whole-action contact sheets and `receipt.json` are alongside
them. `final_manifest.json` freezes the candidate, media, reports and selected
script hashes. The complete action is ready for the author's motion review;
covered waist clearance and cape simulation remain separate cleanup tasks.
