# R19: recover the source fist before fitting a weapon

Author correction: the pinky still looked mangled, and the original fist should
retain its shape through every action. This round restores and checks the hand
only. The bow mount needs a separate correction. Private candidate; not installed.

The author accepted this source fist for continuation on 2026-10-01 ("That'll
have to do") and requested the small inward wrist tilt recorded in R20.

## Root cause

`br_common.load_grip()` reads the unapproved Hoplite B3 power-grip preset.
`build_mounted.Rider.body()` applies its mirrored digit rotations by default.
Those rotations include about 52.7 degrees on the left pinky's first joint,
17.1 degrees on its third joint, and extra index/thumb curl. The shared standing
hand was already baked into the uniform-scale mesh/rig. The experimental wrap
was therefore an additional deformation, not the original source fist.

R18 preserved that inherited override. Its unchanged-hand comparison was against
the same B3 pose, so it could not detect that mistake. R18 is rejected for the
pinky complaint. Neither stored mesh corruption nor changed skin weights was
found in this comparison; the extra local finger pose was the identified cause.

## Actual reference and recovery

Reference: `art/shared_humanoid/candidates/uniform_scale/`
`Byzantine_Spearman_UniformScale_CANDIDATE.blend`.
This is the **source-derived baked standing hand**, not the raw glTF bind pose.
The Vanguard's R10 restoration independently used this same recovery approach.

Before assembly, read the reference's stored arm vertices, faces, deform weights,
hand-relative finger rest matrices, and evaluated fist. Validate them against
the assembled rider. Added visibility-mask groups are separate from deform
weights. Visibility masks are temporarily disabled for the source-coordinate
comparison, because they compact evaluated vertex indices.

`source_fist_r19.restore_pose()` clears the extra local transforms on all 20
left digit/leaf bones, in parent-first order. It preserves the shoulder, elbow,
wrist and every non-digit pose matrix. It changes no geometry, UVs, rest bones,
deform weights or materials. The bow must then be fitted to this fist; the old
B3 socket is not valid with the restored fingers.

## Fixed-hand rule for future actions

On this validated baked rig, the equipped left hand uses identity local digit
transforms throughout the action. Whole-arm motion carries the fist. Retarget
the body/arms first, restore this digit preset last, and mount the weapon from
a socket calibrated for **this exact hand pose**. Do not reapply `Rider.digits`
or reuse `right_palm_power_grip` afterward. The right hand can use the same
helper with `side='r'` only after its reference geometry/rest check.

For a genuine draw/release or another action requiring an open hand, record an
explicit exception and review a source-derived pose; do not silently inject
finger channels from a library with different rest frames. Neutral channels
on a different rig are not automatically a fist.

Verify the actual hand shape against the independent reference, not merely the
previous local checkpoint. Compare fist-core vertices fully weighted to the
hand/digits; wrist-seam vertices blend with the forearm and are checked separately.
Require nonempty selections, unchanged source deform data and fixed local digit
transforms at every exported sample. A preset helper is not proof that every
production action already uses it.

## Reproduce and review

Use headless `art/varangian/gear/run_blender.ps1` with the reference scene and
a unique tag for each run:

1. `source_fist_r19.py`: source comparison, inherited/restored isolated fist
   from two angles; writes `review/source_fist_r19/diagnosis.json`.
2. `source_fist_proof_r19.py`: verifies the fixed fist against the independent
   source through all 32 idle samples. Writes `source_fist_r19_receipt.json`
   and local `proof.json`. Optional `-ScriptArgs --fit-bow` reproduces the
   rejected bounded translation-only fitting probe; it fails deliberately
   when no mount meets contact/depth checks and writes `fit_failure.json`.
3. `compose_source_fist_r19.py`: matched labelled layouts from those real
   Cycles renders. No model pixels are synthesized or altered.

Outputs: `art/border_rider/review/source_fist_r19/`. The receipt records exact
source hashes and measured coverage. All meshes and the earlier candidates are
preserved. The independent source comparison and the isolated fist views are
the relevant evidence for this complaint. The finite cylinder/contact tests
help reject bad fitting; they do not certify anatomical naturalness or pressure.

Only the existing 32 mounted idle samples are covered by the full proof. Shooting,
attacks and riding gaits still need to adopt and validate the same fixed-hand
preset when their actions are reviewed. No sprite export, installed asset
replacement, private assembly save, desktop control or game launch.

The successful proof checks 1,018 fist-core vertices in every sample against the
independently read reference. Maximum coordinate difference is about 1.21
micrometres; maximum digit-local identity matrix error is 6.23e-7. Stored arm
vertices/faces, source deform weights and hand-relative rest matrices match
exactly. These numbers verify recovery and retention of that reference shape;
the author still decides whether its visible shape is suitable.

The old bow mount is explicitly **not** accepted after finger recovery. A small
translation-only search with its retained axis could not avoid penetration while
keeping all finger regions in contact. Preserve the fist and recalibrate the
mount's position/orientation from its actual cup; do not loosen the check or
reinstate B3 fingers to manufacture a fitting pass.
