# Right Elbow Rest Correction R7

PROPOSED static review for X-ORDERS-03, not author approval or installation.
The author rejected R6's right elbow; the rest of the model was only "ok at
fist glance." R6 remains intact at commit `3d3cd48807`.

## Actual Cause

R6 has two old, muted arm IK grip constraints. Its arm IK locks/limits are off;
there is no active arm Limit Rotation. The external fitter writes native FK
quaternions, so inactive IK settings could not protect it. The existing Lord
R16 guard is a different rig/profile and was not called by this builder.

The old limb helper calibrated from an already posed bend and transported the
forearm with a minimal direction rotation. Endpoint/socket checks did not bound
bone roll. R6 measured right upper-arm twist -134.54 degrees and forearm twist
103.76 degrees. A connected chain and 15-degree wrist-axis angle concealed this
failure. It is a reproduced authoring-path defect, not a claim that Blender IK
itself failed or that a bone was disconnected.

## Correction

`guard.py` calibrates the right hinge from the pinned, untouched native rest
skeleton, not the rejected pose. `build.py` fits both arm segments in that
frame and fits the original closed hand plus all four rigid sword parts together.
The final right wrist shifts 0.10 scene units outward for metal/body clearance.
Only RightArm, RightForeArm and RightHand pose channels change. Source fingers,
body/rest geometry, torso, feet, left arm/shield, materials, UVs and sword size
remain protected. The R6 static mantle/cloak are retained, not rebaked.

Semantic controls on the actual `Templar` rig: `mixamorig:RightArm` carries
the upper-arm/biceps/triceps region; `RightForeArm` carries elbow-to-wrist skin;
`RightHand` carries the original closed palm and its unchanged finger chain.
These are aliases for existing anatomy, not renamed bones or remodeled fists.
The reopened forearm selector has55 vertices/87 triangles; the rigid right-hand
region has112 vertices/318 edges and0.00257percent maximum edge-length change
from R6. That last check is a preservation regression, not human-motion proof.

`seal.py` adds a native, active **local XYZ Limit Rotation** to RightForeArm:
X +/-8 degrees; Y pronation +/-70 degrees; Z range derived from the rest bend
for 5-140 degrees positive flexion. Native IK locks X and enables the matching
Y/Z limits, but does not activate the obsolete two-handed grip targets.
The guard additionally rejects signed reverse flexion, off-hinge bending,
excessive upper/forearm/wrist twist, wrist bend, stretching, translations and
protected-pose changes **before keying**. It checks authored FK values as well
as evaluated geometry; native display clamping cannot disguise invalid input.

These are conservative local **rest-authoring settings**, not clinical joint
ROM or a universal animation rig. The actual rest hinge is within .01 unit-vector
distance of local -Z; otherwise native-axis installation refuses the rig. Do
not loosen limits, recalibrate from a bad pose, or reuse this fixed-body guard
as a full-motion validator. An animation needs coordinated body motion,
phase-specific fitting, continuity, actual contacts and full author review.
Do not replace the unit master or play older actions in this limited candidate
without separately validating their native limits.

## Evidence

`manifest.json` binds the failed R6, successful saved scene, constraint inventory,
fresh-open preservation/surface checks and final rendered/publication hashes.
Actual native negative tests reject excessive pronation and reversed flexion,
repeat exact rollback eight times each, and refuse reinitialization after a
native limit is widened. The sealed pose differs from pre-limit evaluation by
less than 0.000001 scene units, so this is not a clamped bad pose.

The unchanged R6 renderer is reused with Cycles32, native sprite lighting and
native red coverage. Five equipped views and three unobstructed views are
rendered from the final saved hash. Downloads publication refuses overwrite and
checks readback, nonblank alpha, paired mask alpha and framing. Diagnostic
visibility changes apply only during rendering, not the saved scene.

Remaining: author elbow/hand verdict, wrist/upper-arm artistic refinement,
garment/body/helmet contacts, alternate shield fits, complete one-handed action
bank, fresh native cloth, sprites and game integration. No game or desktop use.

## Reproduce

Use Blender5.2 with `--background --python-exit-code 1 --python SCRIPT -- ARGS`.
Private model paths are supplied, not committed. Every output directory is new.

1. `probe.py --source R6 --out EMPTY_INVENTORY`
2. `build.py --source R6 --out EMPTY_FIT --guide -0.65 0.08 -0.5 --wrist-offset -0.1 0 0`
3. `seal.py --source FIT/rest_elbow_r7.blend --out EMPTY_SEALED`
4. `audit.py --baseline R6 --candidate SEALED/rest_guarded_r7.blend --out EMPTY_PRESERVATION`
5. `../rest_pose_r6/audit.py --baseline R5 --candidate SEALED/rest_guarded_r7.blend --out EMPTY_CONTACTS`
6. `../rest_pose_r6/render.py --source SEALED/rest_guarded_r7.blend --out EMPTY_VIEWS --samples 32`; repeat in a new directory with `--diagnostic`.
7. Run `compose.py` using the views, diagnostics, native palette, font and new output/Downloads paths.

Workbench doctor/source hashes pass. Hospitaller routes remain unregistered;
the actual R6/R5 receipt hashes were resolved manually. Discovery availability
does not approve this pose.
