# R39 static arm-push review

The author rejects R38 X for excessive torso bend and insufficient arm movement.
This round reviews the starting position and one shove-end pose only. No
connecting motion, dirt cycle, accepted body bank, sprite export or game install.

The displayed body is the last corrected M36 starting stance, not the older
author-approved p14 body. Torso, hips, legs, head, fingers, feet and shoulders
stay fixed between the two saved poses. Original anatomy and limits initialize
on immutable p14 frame 16 before binding the candidate.

The proposed end lowers the right elbow 18.23 cm and its wrist 17.50 cm. The blade
ends 1.45 cm below the review ground. The shaft remains inclined 40 degrees.
The right elbow flexion remains about 76 degrees; this is predominantly a
shoulder swing, not a demonstrated large elbow-extension stroke. No intermediate
poses or dynamics have been validated.
The tool also yaws 25 degrees and becomes five degrees shallower. This is not
a pure vertical translation; the requested straight-down path and forward,
near-extended right elbow are not yet demonstrated.

The left end contact restores the original p14 orientation and radial location
by a 45-degree turn from the M36 contact. Its existing shaft station and fist
geometry remain unchanged. This deliberately changes the exact M36 hand/tool
matrix; it does not slide the hand. The author clarified that the grip must stay
underhand and that the wrist angle may adjust. This clarification authorizes the
role-preserving angle study, not acceptance of the shown pose or full animation.

Independent two-pose checks pass the unchanged native physical limits and the
declared preservation rules. The right wrist ellipse is near its existing
numeric boundary; left supination also has little reserve. Actual full arms and
sleeves are clear of the shield at both poses. Left arm/coat surface contacts
remain failed, including 27 new distal identities relative to p14 and 23 beyond
the M36 seed. Do not describe the equipped body geometry as clear.

Review `out/start_and_shove_4view.png`, `out/left_grip_4view.png`, and the shield-
hidden diagnostic `out/proposed_shove_unobstructed_4view.png`. All panels copy
native production-render pixels without resizing or warping. Their JSON files
pin source scenes, renders and image hashes.

Canonical end: `out/end_m36_proposed_left_restore.blend`, SHA256
`2ea141697f5c8c96736c8292a8cf2a07637e9464298f9188230e5801a2d90fe9`.
The exact starting alias is `out/start_m36_reference.blend`, SHA256
`a46cb7f3228d9d4c810eec999160b4e66754b072f1b6b4ed87cdc7eb0c9d2f5b`.
`out/independent_proposed_left_restore_summary.json` summarizes the two native
checks and retains all refusals. Author approval remains pending; U-HOP-02 stays
open.

Bounded unsuccessful studies are preserved locally: mixed p14 body/new grips,
literal p14 contacts, pure vertical press, closer/down press, tool-roll variants,
and small axial slides. Fine static elbow selection tested the fixed rejected
target at 0.25-degree spacing without weakening guards. Refusals of these targets
do not prove that every fixed-grip arm movement is impossible.
