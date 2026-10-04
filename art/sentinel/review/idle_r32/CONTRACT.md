# Sentinel ready idle R32

The author approved both R31 direct-aim shots and asked for the next animation.
This is the separate standing ready-idle review, not sprite export.

Frozen source: direct_up_r31/Sentinel_Direct_Up_Bow_R31.blend,
SHA256 0c4e6a2729a5a8f7321d1deaccc6cf5cfd0e5bd2689552f1648c63810b836beb.
Preserve all 173 existing actions, body/rest rig, UVs, weights, materials, original
finger poses and equipment sources. R31 ready endpoint provides the upright
equipped starting stance, historically approved within shooting.

Human motion reference: original Quaternius UAL1 Idle_Loop, CC0,
SHA256 69591853d817488edaa8fd9bf8fc1d821eaeaf789f8627b3cd23b41c4ed67997.
The original full 2.5s movement is rendered separately in
art/reference_workflow/cases/sentinel-idle-r32-donor. Its forward-leaning stance
is unsuitable for the author's prior upright stance request. Transfer its cyclic
spine, neck and head rotation deltas onto the ready endpoint. The arm assemblies
move with that breathing torso while retaining their accepted local holds;
retain supported pelvis and legs, original fingers and bow hand-local mount.
This is an equipped stationary adaptation, not an unchanged whole-body retarget.

The initial transfer of donor clavicle and arm deltas caused up to 13 sampled
skin/body triangle crossings. Its native checkpoint and failed audit are retained.
Separate full-chain, torso-only and torso-plus-clavicle probes selected the
torso-only adaptation; it cleared the seven probe phases without exclusions or
tolerance changes. Final dense saved-native checks remain required.

The next candidate retained the original donor's small endpoint discrepancy:
0.00584765 maximum world-matrix element difference. Its frozen scene, recipe and
failed continuity report are retained. Final closure applies the measured inverse
local quaternion residual across the complete cycle using a quintic weight with
zero endpoint slope. This is a documented cyclic adaptation, not a claimed exact
unchanged donor transfer. Equipment/contact checks must be rerun on the final scene.

Allowed changes: add one complete idle action and its dependent RAM braced bow
adapter. Do not change shots, equipment geometry, finger curls or shared recipes.
The accepted R29 bow law remains unchanged; vendor meshes are dressed only in RAM.

Review: original donor pixels, native preservation/fresh reopen, evaluated equipped
arm/body surface and containment checks with existing seam permissions, bow/string
contacts, actual selected sole geometry, fixed fingers, loop endpoint and complete
fixed front/left/right/rear/quarter/game-camera samples. Declare uncovered checks.
Author approval of this new idle remains pending until this candidate is shown.
