# Vanguard shield wrist correction R85

The author accepts the R84 throw and rejects the bent shield wrist. Preserve
the complete throwing motion and timing, shield position and angle, native bind,
all meshes, UVs, weights, materials, and original finger local poses. Allowed:
correct only the left hand orientation and translate the dependent spare pair
to seat it in that fist. No game launch, sprite export or installation.

Authority is the author's current verdict and `javelin_release_peak_r84/manifest.json`,
not the older R68 route snapshot. Its saved scene is protected by SHA-256
`0f674a2e6e5fbac6d50f2e52f1c45ab2e0f7cd05af054de430d836f9e6294d86`.
Human motion provenance remains the Quaternius CC0 UAL2 OverhandThrow already
inspected in the earlier donor case; no donor replacement or new body gesture.

## Why the old checks missed it

`probe.py` observes the exact saved R84. Native hand-versus-forearm bind deviation
is only roughly 0–5 degrees, yet the actual wrist-to-middle-knuckle direction
points 113–122 degrees back across the forearm. The original bind is an unsuitable
definition of a straight wrist for this current fitted hand. A zero native
rotation or unchanged mesh is not proof of correct anatomy.

Identify `hand_l` at the wrist, `lowerarm_l` at the elbow, and `middle_01_l` at
the actual hand knuckle. The visible hand is `Male_Peasant_Arms`, with 141 triangles
weighted over 70% to `hand_l`. The shield is bone-parented to `lowerarm_l`; both
spares are bone-parented to `hand_l`. Original fingers remain entirely unchanged.

The candidate transports the whole hand rigidly at its unchanged wrist until
wrist-to-knuckle follows elbow-to-wrist. Shoulder and forearm are unchanged;
the shield retains its exact world transform through the action. This fixes
the local anatomical relationship, rather than redefining a broken pose as
neutral. It is a specific fitted-hand correction, not universal clinical limits.

## Dependent spare grip and rejected trials

An early preserved-offset spare mount passed matrix/contact checks but was
visibly detached. `rejected_offset_mount_checks.json` is that trial, not acceptance
for the final scene. Actual shaft-line observation in `grip_probe.json` found
roughly 91–92mm of separation from the fist. Checking a stale mount offset alone
cannot certify grip. The earliest bake also used quaternion values on props
still in Euler mode; that was corrected before any final acceptance.

The actual fist center is the mean of four current finger chains, calculated
from their current joint heads and final tails. Its hand-local coordinate agrees
with the cached old grip file, so the cached center itself was not the problem.
The source's dependent object mount offsets were wrong. Preserve each spare's
source world orientation and along-shaft grip height, remove the perpendicular
shaft-line miss, and separate their centers +/-12.7mm across the corrected fist.
Do not compensate by bending fingers, moving the shield or changing the throw.

## Reproduce and inspect

Run `trial.py` on the protected R84 scene using `../victory_dig_r70/run.ps1`.
This is the deterministic candidate builder despite its retained trial filename.
Heavy output stays on D: under `vanguard-shield-wrist-r85`; no large scene goes
into the checkout. Reopen the saved scene for `verify.py`, `audit.py`,
`arm_contact_check.py`, and `held_contacts.py` (default check mode).

The verifier samples 241 integer/midpoint poses, checking actual wrist-to-knuckle
alignment, protected body matrices, shield and throwing-javelin transforms,
original fingers, spare source angles and corrected translation. It checks
nonempty actual left-hand triangles vs named torso/helmet/feet/shield board,
and spare shafts vs those surfaces plus the left sleeve. Other scoped audits
cover the original appearance/native bind, right hand/forearm, held throwing
shaft, shield/spares, and loop. They exclude intentional hand/spare and strap
contacts; triangle overlap is not containment or continuous collision proof.

`inspect_render.py` renders matched front, true side, quarter and shield-back
views. Shield and spares are hidden only in the three anatomical diagnostics;
the equipped contact view retains them. `compose.py proof` produces matched
before/after images. Render `render_motion.py -- shield_grip` and `-- throw_side`
for complete equipped action views, then `compose.py gif shield_grip throw_side`.
These use production materials, sprite-config lighting and Cycles; each GIF
is a full 3.0-second cycle (60 samples, 50ms each). Inspect every sheet, not a
GIF's first frame. Numerical checks do not approve the art. R85 author wrist
review remains pending; the separate R84 throwing motion is approved.

Final saved scene SHA-256:
`c67253e0ded8df6b4fefa69b5d0f937e6fef0d62aec618d36ad9827f93995ab0`.
All 16 complete-motion sheets and four matched anatomical/equipped views were
inspected. Saved checks found zero protected body/shield transform change,
zero sampled named intersections, and both spare axes 12.7mm from the actual
fist center. Original 79 meshes and 85 materials remain exact. The native
70-bone checkpoint/guard is preserved; that is not proof of new wrist anatomy.

One extra verifier run exhausted process memory while several review jobs were
active. It produced no acceptance receipt. The retry runs alone, clears the
previous scene between opens and removes inactive historical action copies from
RAM after selecting the active object/NLA actions. It never saves those
inspection-only changes. The full 241-pose/actual-shaft check then passed; no
limits or sample counts were reduced.

Process lesson: inspect the real wrist-to-hand axis in addition to native bind
deviation, and check actual weapon lines against the actual fist. A preserved
attachment can preserve a bad grip. Keep the untouched approved motion as a
separate source so dependent fitting cannot alter its timing or body drive.

## Author verdict, 2026-10-04

"Good, next animation" approves the R85 shield wrist and dependent spare fitting.
The previously approved throw remains protected. Native rig migration, sprite
export and game installation have not been approved or performed.
