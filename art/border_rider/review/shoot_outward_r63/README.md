# R63 — outward shooting forearm and shield

Author correction, 2026-10-03: “The forearm and the shield must stay facing
outward while he shoots.” R62's elbow-axis correction is a checkpoint, not
approval of its forearm/shield orientation. Work remains headless and separate
from game deployment.

Start from the complete R62 action, original baked Quaternius fists, current
Sentinel Chi-Rho shield and unchanged mounted equipment/materials. Permitted:
left arm/hand rotations and the dependent bow/shield mount needed to preserve
the actual grip and outward facing. Protect source mesh, fingers, segment
lengths/connections, horse, other body motion, source files and timing.

Inspect the native board's painted +Z face against the actual shoulder line and
the forearm, rather than assuming a global direction or turning just the shield.
Elbow flexion and forearm pronation must be measured separately. Preserve the
previous calibrated elbow hinge; an axial forearm roll is not an elbow bending
sideways. Numerical bounds are local safeguards, not an anatomical certificate.

Author accepted the shown outward arm/shield correction on 2026-10-03:
“That's good.” The next requested change concerns arrowhead shape and bow
flexion, tracked separately in `../bow_flex_r64/README.md`. No sprites installed.
“Final” below identifies this review's selected fitting; scoped acceptance does
not approve the unit or all mounted animation combinations.

## Fitting history and what changed

The first search added an outward board constraint while keeping every R62 bow
target. A stricter 45-degree wrist-roll bound had no entry fit; using the existing
R62 70-degree local bound still failed at phase 10. These are failed searches,
not reviewed candidates. `failed_fit_diagnosis.json` rechecks the original targets
and records each filtering stage. Phase 10 needed at least 94 degrees of distal
roll under the other local bounds; phase 12 needed about 104. The scoped distal
bound was kept at 85 instead of relaxing it to force those targets.

The successful fitting changes the entire lift (7–15) and return (25–31). It fits
the ready, draw/release and final anchors, keeps the original torso/draw-arm/horse
motion and timing, and joins those anchors with the connected left arm. Flexion
and pronation are separate channels. The wrist relationship is interpolated in
the forearm's frame; the bow follows the preserved palm socket. During the changed
lift/return, the held arrow is re-aimed from the original draw-hand origin to the
bow. Source bow targets remain in the fitted draw/release anchors (16–24).

The painted native Sentinel board is explicitly XY/+Z, confirmed in its source
adapter. Its unchanged measured lower-arm mount supplies an outward-surface
proxy; the new rotation moves the actual forearm mesh and its supported shield
together. This is not an independent animated turn of the shield or a finger edit.
“Outward” is taken from the current left-minus-right shoulder line, projected
normal to the actual forearm. It follows the rider's body during aiming, rather
than locking the board to the horse or world X. The local wrist and distal bounds
are source-frame safeguards, not clinical neutral-angle measurements.

The human-authored Quaternius body, rest hinge and original fists remain the
anatomical calibration source. R62 supplies the preservation checkpoint and a
known rejected direction fixture, not proof of successful human motion. No new
mounted-archery donor or matched filmed reference was acquired for this local
correction; the earlier R62 sporting references do not certify this shield loadout.

## Shield fitting

The first outward-facing board cleared the bow and string but intersected the
held arrow. Four critical poses suggested a 4 cm proximal shift. The subsequent
complete 32-phase review (`full_review_receipt.json`, cached `_frames/`) caught
arrow contacts at 14 and 15 (8/20 surface pairs); that fit is superseded.
`shield_fit_final_trials.json` explicitly tests those phases and the closest
horse neighborhoods. The selected 5.5 cm proximal shift retains the entire
board/handle geometry, materials, forearm support and outward orientation.
Larger first-trial shifts of 8 cm and above caught the horse and were rejected.

Current fitting is `shield_fit_final.json`. Final rendering uses a fresh source
load and separate `_frames_final/`, `final_review_receipt.json` and `final_*.gif`
media. Initial native frames/receipt remain as failed-fitting evidence; their
hashes refer to the earlier script versions, not the current final recipe.
Initial comparison images used its shifted mount with R62 arm motion; use only
the final comparisons for an exact R62 arm **and original mount** baseline.

## Final coverage and observed result

`final_review_receipt.json` records a fresh source load, 32 evaluated native poses,
31 halfway FK poses and 134 native Cycles images. The original body/hand/horse/bow
and all three shield mesh datasets and node-material signatures are unchanged.
The draw arm, torso/head and seated lower-body matrices are protected; maximum
non-left-arm matrix difference is 1.20e-6. Original rigid fist geometry maximum
difference is 2.48 micrometres; actual elbow/wrist connection gap is 0.39 micrometres.

Outward-surface error across the 63 poses is at most 0.25 degrees. Wrist bend is
at most 28.50 degrees; source-frame signed wrist roll magnitude at most 66.18;
distal axial roll magnitude at most 83.27. The proximal rest hinge remains
calibrated, with maximum intermediate bend-plane error 0.12 degrees. Distal
off-axis swing is separately checked. The actual rejected R62 full-draw face
produces 95.83 degrees of outward error, so the new direction detector catches
the known failure. Loop closure is zero measured rotation for all three arm bones.
Key-to-key physical steps are at most 15.35/20.19/17.76 degrees for upper arm,
forearm and hand; equivalent quaternion signs are handled correctly.

Shield surface-pair checks are zero against the actual bow, string, held arrow,
upper garment (including sleeve) and horse at **all 32 native poses**. These are
sampled surface checks, not proof against enclosed-volume collisions or every
continuous intermediate contact. The halfway sweep checks arm direction and
joint/wrist motion; it does not claim a halfway equipment/cloth sweep.

Opened and inspected all four `final_*_phases.jpg` sheets (every phase in front,
bow-arm side, quarter and game cameras), the exact R62 comparisons at 9/21/28,
`final_unobstructed_arm.jpg` and enlarged final lift views at 14/15. The arm extends
without the old inversion; its supported painted shield stays outward instead of
rolling flat/upward. Grip and original fist remain connected. The lift and return
retain the fixed horse and existing other-body motion. Image inspection of these
phase sequences is not claimed as real-time GIF playback.

`final_*.gif` are composed only from the hashed native images and use the actual
39-entry shot table at 50 ms per entry (1.95 seconds). No generated raster
inbetweens, image-generation edits, game launch or installation took place.
The action covers **one fixed horse/relative-aim cycle viewed from four cameras**,
not eight new independent aim actions or moving gait combinations. New mantle
cloth is not integrated. Shown arm/shield motion is accepted; those combinations,
new R64 equipment, sprite export and runtime installation remain pending.

## Reproduce

```powershell
& art/varangian/gear/run_blender.ps1 -Blend art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend -Script art/border_rider/candidates/shared_mount/shoot_outward_r63.py -Tag br_r63_fit -TimeoutSec 1600
& art/varangian/gear/run_blender.ps1 -Blend art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend -Script art/border_rider/candidates/shared_mount/fit_shield_outward_r63.py -Tag br_r63_shield_refine -TimeoutSec 900 -ScriptArgs '--refine'
& art/varangian/gear/run_blender.ps1 -Blend art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend -Script art/border_rider/candidates/shared_mount/render_shoot_outward_r63.py -Tag br_r63_final -TimeoutSec 1800 -ScriptArgs '--final'
```

Then use Python/Pillow to run `compose_shoot_outward_r63.py`. These scripts write
their own cached outputs; preserve an existing review before changing the fit.
`--inspect` and `--diagnose` on the fitter reproduce the baseline/failed-target
diagnostic reports. The source scenes, previous fitting and game are untouched.
