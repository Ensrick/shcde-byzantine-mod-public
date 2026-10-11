# Sword And Shield Combat R17

X-ORDERS-03 OPEN. Work in progress; no author animation approval or installation.
Written acceptance checklist: CHECKLIST.md. Current source appearance is the
exact R16 scene SHA7c4efdd2... in common_r17.py, with its narrow colour approval
retained in cloth_colour_r16/author_verdict_r16.json. Source is never overwritten.

## Edit Contract
New relaxed-to-alert entry, subtle guard and one complete cut/recovery on the
selected Heater1. Body/hips/shoulders/arms/legs and constant native socket bases are
allowed; pelvis travel is bounded. Original fist/wrist/finger local poses,
physical hand-to-equipment transforms, weapon/shield shape and proportions,
all old meshes/UVs/weights/raw keys/shaders/packed images/actions/rest bones and
native constraints are protected. Cloth is separately rebuilt and frozen in
new copies, with old quiet cloth kept intact. R16 dye1.40, outer balance1.12 and
native red RGB remain; charcoal is background compositing only.

## Human Source
Quaternius UAL1, CC0, installed original UAL1_Standard.glb SHA69591853...
and LICENSE_AnimationLibrary.txt. Exact source names Sword_Idle and Sword_Attack.
The latter includes preparation, drive, step, follow-through and recovery in
46 frames at30fps. Original five-angle phase sheets actually opened; diagnostic
receipt at art/reference_workflow/cases/hospitaller_r17_donor/receipt.json.
No modelled source sword/shield: reference establishes body coordination,
not physical weapon grips. The fitted strapped left shield retains its original
local support instead of copying the source's free off-hand. Whole-body drive
and cut are adapted to adult proportions; this is not a direct donor transfer
or automatic human-anatomy guarantee.

Private candidates/logs: C:/Users/danjo/AppData/Local/Temp/hospitaller-combat-r17-20261010.
No sprites, runtime changes, game writes, launch or desktop input.

## Reproduction And Gates
Use native Blender5.2 headlessly with build_r17.py, then
repair_between_frames.py on that saved copied action. The latter adds only
planted half-frame leg keys; actual integer native transforms must stay exact.
Run audit_r17.py with full asset coverage and inspect_feet.py --dense before
cloth. No --skip-assets diagnostic is promoted as source preservation.

cloth_r17.py wraps the existing native recipe with uniquely checked substitutions.
It creates new garment copies, applies approved R16 shaders, fits only the initial
cape drape to the actual body, narrows sewn shoulder pins and bakes actual samples.
The structural F trial subdivides only those new copies before cloth, removes
their post-cloth smoothing/subdivision and uses native quality12/contact12.
Smooth headwind3/no noise; no post-bake projection or fake cloth. Private memory
cache prevents another process from invalidating a shared live disk cache.
Never inspect a live candidate in another Blender process during its bake.
repair_cloth_clock.py copies the freeze and keys eval_time to the actual saved
absolute-key timestamps without changing raw samples. verify_frozen.py reopens
all raw keys and the actual clock/settings; final live physics must be disabled.
audit_r17.py --frozen
records garment/arms/body/weapons contacts separately, including failures.

Current review authority is frozen G (manifest records its actual hash), created
by the F recipe before the setup corrections. Its contacts FAIL. Diagnostic
isolates a sequential cape-setup pose mismatch and initial hardware contacts.
The current rest helper asserts start pose1 and tests every collider. Its H/I
setup-only trials refuse unresolved contacts and are not ready to bake. Do not
describe the latest helper as a verified reproduction or correction of G.
Saved G/raw samples remain independently reviewable; original R16 is untouched.

render_r17.py uses the native Cycles/atlas preset; --gpu --trim --persistent
changes only the disposable rendering session, not the source or Blender preferences.
compose_r17.py verifies native RGB masks/alpha/crop, decoded GIF pixels/timing and
Downloads hashes. Final receipts/visual review are bound in manifest.json when
created. These are review candidates, not author approval, game cadence or a
completed action bank. Failed trials and missing evidence remain explicit.

A successful body/source audit does not establish garment clearance. The audit
records garment intersections separately; any nonzero result remains a failed
cloth gate in the delivery manifest and checklist.

## Named Anatomy And Dependencies
Rig: Templar,78 native bones. Deforming body: Foot R1 | body. Names below use
the exact mixamorig: prefix; source aliases are the real UAL1 inventory.

| Anatomy | Native Part | Source Part | Dependency |
|---|---|---|---|
| Pelvis | Hips | pelvis | Rest/parent-frame translation, fixed leg lengths |
| Torso | Spine, Spine1, Spine2 | spine_01/02/03 | Coupled rotation and sewn garment frame |
| Shoulder girdle | Right/LeftShoulder | clavicle_r/l | Connected collar/upper-arm chain |
| Upper arm/biceps | Right/LeftArm | upperarm_r/l | Moves with shoulder, not elbow-only deformation |
| Forearm/elbow | Right/LeftForeArm | lowerarm_r/l | Right calibrated hinge; left local support preserved |
| Wrist/fist | Right/LeftHand | hand_r/l | Original local grasp, unchanged fingers |
| Hip/thigh | Right/LeftUpLeg | thigh_r/l | Fixed-length supported step |
| Knee/shin | Right/LeftLeg | calf_r/l | Common geometric hinge frame |
| Ankle/foot | Right/LeftFoot | foot_r/l | Ankle goals and source-relative foot orientation |
| Toe | Right/LeftToeBase | ball_r/l | Original local bone shape/binding |

The existing CHILD_OF on each selected equipment part follows its native hand
once. New world-space animation must not be layered on top of that socket.
Authored quaternion keys use the preceding hemisphere; fixed grasp keys are
never normalized, reposed or sign-flipped. Actual saved half-frame evaluation
is the test, not only per-key pose data. See FAILURE_REVIEW.md for reproductions.
