# R71 shield/body penetration

Author: “The shield I now realize complicates things. He can have many different
shields, It can't clip with his body as he falls. It needs some realistic
collision and physics”. This is a native 3D review rejection/new requirement,
not an installed-game incident. No game bytes or live logs were changed.

Exact R69/R70 scenes/media remain intact. R69's fall and spear approval is
historical; shield contact is reopened. R70 remains unapproved. Source SHA and
quote are in `intake.json`; source commit is921479fd. U-CAT-02 stays open.

Observed source: shield follows a baked rigid transform derived from the
forearm, with no independent native rigid body. Original floor/pose checks
expressly did not certify general body contact. Baseline9phase surface-pair
audit reports0 at entry but468 board/torso and271 board/greave pairs at193.
These BVH overlap counts flag candidate triangle pairs; they require exact
crossing/depth checks and pixel inspection before being called penetration depth.

Prototype1: actual centered round assembly hull,3.5kg approximation, native
POINT tether at original grip center driven by original forearm,40substeps and
100solver iterations,400raw frames, animated deformed torso/legs/gloves and
horse/armor colliders. It fails the contact audit and jitters in the late hold.
Blender also emitted two empty-hull diagnostics during setup. Retained raw
`round_trial_raw.npz`, trial scene, recipe/contact JSON and
`art/varangian/_scratch/logs/cat_shield_r71_point_trial.log/.err` establish that
enabling physics alone was not a correction. Do not promote this trial.

Hypotheses to distinguish: inappropriate/blocked driven pivot; failed or
incomplete deforming collider registration; shell-versus-volume/contact
resolution. Rigid body rotation cannot compensate for an anchor pushed inside
the torso. The author's attachment choice (stay strapped versus released) is
requested while collider and source audits continue.

Further diagnosis (retained tests):

- The grip's nearest torso surface is about 5mm away at the final pose,
  rather than deep inside it. At frame49 its nearest-normal signed distance
  is -4.8mm. These are local open-surface measurements, not volume proofs.
  A driven attachment and broad shield extent can still be incompatible.
- V2 explicitly updates mesh/depsgraph data before adding rigid bodies,
  pre-samples the source motion and disables the world during setup. Its
  logs have no empty-hull messages. This resolves setup diagnostics, not
  the penetration itself. The new numerical helper tests actual triangle
  segment crossings after BVH broad phase; its synthetic regression checks
  establish the helper only, not animation quality.
- The released V2/V3/V4 tests kept the tiny forearm driver inside the board
  after removing the joint. That produced an artificial launch (final centre
  approximately 10.90,-4.48,0.028m). Removing that collider in V5 ends this
  launch: final centre approximately 2.06,-0.31,0.028m. Original source files
  remain intact; do not promote any earlier released trial.
- V5 actual animated MESH body colliders do not prevent actual rider/shield
  crossings in this setup. We do not attribute this to a proven Blender bug.
  V6 instead uses closed, source-weighted anatomical convex hulls, driven by
  captured original bone matrices. Its spot checks clear all but four rim/
  torso triangle crossings at frame21. It is still rejected.
- The candidate adds a bounded 15mm collision-only garment envelope to the
  anatomical hulls. The rendered anatomy is not inflated or changed. Actual
  original rendered surfaces must pass their own whole-action checks.
- For teardrop meshes, straps and inner pads must be excluded from a single
  board hull: filling their cavity traps the arm. Their visible geometry
  stays untouched and is included in actual-surface/floor checks. A compound
  strap collision shape may be needed if those checks show a contact gap.

The author has not chosen between staying strapped and coming loose. The
current loose-shield candidate is an alternative for native visual review,
not approval to silently change the attachment rule or install anything.

The V7 whole-action audit found nine failing integer/half-frame phases:
glove crossings at17..19 and33.5..34.5, plus a -53.7mm floor excursion at42.5.
Its exact raw samples, scene, receipt and checks are retained under `v7` names.
The body/material/geometry preservation checks passed; this does not excuse
the shield contact failures.

Two bounded corrections follow: closed hand collision hulls fitted from the
actual evaluated masked glove (1461 left/1089 right vertices in this source),
and quaternion sign continuity during baking. A quaternion and its negative
represent the same rotation, but interpolating their components uncorrected
can rotate the shield through the ground between two valid integer poses.
Bake neighbouring keys with nonnegative dot product; inspect subframes and
actual geometry. Original rendered hands and their finger poses are unchanged.

The teardrop's subsequent floor alarms were false positives from orphan paint
vertices: at frame28 the board rim is +4.00mm, while unused paint vertex1216
is -46.89mm. It belongs to no polygon. `teardrop_floor_probe.json` retains
the exact observations. Floor bounds must use evaluated vertices referenced
by rendered triangles, and empty surfaces must fail. Keep orphan source data
untouched; do not distort visible geometry to fix a non-rendering point.
Earlier "strap hits floor" diagnosis was unconfirmed and is withdrawn.
The compound grip test supplies a hollow physical grip but does not establish
that these false floor flags were a strap problem. Its full corrected surface
check and visual review remain mandatory.

Acceptance: complete fall, no actual shield board/rim/body or ground crossing,
credible attachment/release and weight, original fists and unrelated approved
motion/materials retained, representative current round/teardrop shape coverage
and per-appearance bounds before export, full multi-angle native review. No
numerical/solver-only pass, no hidden invalid collider, no freeze hiding an
unsettled shield, no runtime/install or game acceptance claimed.

Subsequent author verdict, 2026-10-08: "It's great, but I didn't necissarily
need different versions for every shield, just wanted to pick a shield that
works with all of them." Exact shown scene/media hashes are recorded in
`author_approval.json`. The two shown drops have 3D approval. Production scope
is one shared shield-drop animation; use the larger teardrop candidate as the
reference and check other retained shapes on the same baked path. Separate
simulations are not required by default. These compatibility checks remain
open; this verdict does not certify unshown combinations or in-game behavior.
