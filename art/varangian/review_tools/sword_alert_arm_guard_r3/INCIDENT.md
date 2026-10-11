# R3 elbow protection incident — correction proposed

Author rejected R2 A for a warped elbow/arm inside the model and requested proper
joint limits/control curves. Exact source/media/log/receipt remain frozen in
FAILED_R2_A.json. Source preview only; no installed game bytes/log applicable.

The actual saved six arm/wrist bones had zero constraints, no custom shapes and
no enabled IK limits. The builder rotated the deform upper arm directly. Its
checks selected forearm-dominant skin, preserving fist/bend but missing shoulder
swing/twist, outward elbow and mixed elbow/upper-arm sleeve skin. The passing
report did not establish the joint shape; visual self-review missed the defect.
Elbow12mm inward/flex115deg is independently reproduced in the actual source.
Initial shared-triangle intersections were self-overlap and are not penetration
evidence; the new disjoint mixed-skin checks correct that audit limitation.

Corrected B implements native constrained sword-arm controls, shoulder combined
swing/twist cone, single elbow hinge, fixed calibrated source anchors/unit scale,
unchanged wrists/fingers/palm mount, exact signature and pre-key gates. All13
actual saved-rig regression tests pass, including refusal without partial write,
native bypass attempts and deliberately disabled/widened/changed guards. Native
source/hand/body/left-arm and actual evaluated mixed elbow/body/prop/floor/seam
checks pass181 saved half-frame times. Driver truncation, anchor assumption and
candidate A shoulder-wrap failures remain frozen before their repairs.

B's bounded12mm right shoulder-wrap fitting key resolves A's named torso surface
crossings at sampled times while retaining source collar/back seam/base/oldkeys,
UVs and weights. This is inherited kinematic cloth, not a new cloth simulation.
All270 actual native game/quarter/side frames/24 chronological banks and16 phase
images are self-inspected; source-input/inspection/video hashes are packaged.
Original scoped approvals and old R2/G106/214 receipt entries remain unchanged.

The outward elbow/open bend and original fist now look coherent in the opened
views. Corrected quality remains PROPOSED pending the author's verdict. Rig
ranges are local production bounds, not clinical ROM; sampled triangle surfaces
do not certify continuous collision/containment. Left arm unchanged/source-
checked, not newly constrained. No sprite export/install/runtime/game/desktop.
Durable unit AGENTS.md/POSE_CONTROLS.md require calibrated tested control paths
before any future changed unprotected limb; no direct deform-arm pose edits.
