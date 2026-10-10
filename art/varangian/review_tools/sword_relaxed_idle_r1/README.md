# Current sword/shield relaxed idle R1

Author: “Get started on it”. Work begins with relaxed breathing, then a separate
alert idle review. Old rejected underhand idle clips are not replayed. This is
an isolated 3D preview; no export/install/runtime/game changes.

Current appearance/carry source is the displayed, author-approved walk candidate
`art/varangian/review/sword_walk_carry_loop_r1/candidate.blend`, SHA256
`ab8377bc804c546ccedb4e750d7d2c6e73fa13355fcfb091bfe862cf56a9e4b0`.
Approval scope is in that action's `AUTHOR_APPROVAL_2026-10-10.json`; existing
pommel/shield fitting and old walk cloak defects remain separate open findings.

Original relaxed rest is
`composite_review/gold_trim_candidate/helmet_bright_r2/varangian_gold_trim_helmet_r2_rest_still.blend`,
SHA256 `f601c05eb9771b3084c712abb931a94a7984714fc44b391e792dc90e16944b8e`.
Its body stance and cloak snapshot supply this resting posture, with flat boots
at bind toe angles and7degree measured toe-out. Existing leg guard bounds and
rest hierarchy remain unchanged. A bounded whole-leg FK fit plants both feet
and aligns the knees with the hip/foot plane; it does not widen constraints.

Human-authored reference: Quaternius UAL1 `Idle_Loop`, CC0-1.0, original GLB SHA256
`69591853d817488edaa8fd9bf8fc1d821eaeaf789f8627b3cd23b41c4ed67997`.
The original complete five-view encoded reference was viewed in all31 decoded
samples across `review/danish_relaxed_idle_r1/donor_decoded_00..02.jpg`.
This shows quiet standing movement; it is not an equipped sword/shield reference.
Original sampled bone data is reused with its source hash locked. Torso variation
is scaled65percent and neck/head35percent, extended from75to90frames at30fps.
Pelvis/feet stay planted. Arms, hands, wrists and original fingers retain their
approved walk-frame15 local pose. Weapon and shield preserve those actual
hand/forearm-local mounts and follow the chest through the original chain.
No added wrist rotation or altered finger mesh is permitted.

The cloak uses the original fitted relaxed snapshot, transported with the
breathing chest on the existing visible display meshes. **This is kinematic
cloth, not a new native Cloth physics simulation.** The old walk cloak motion
is not played during the idle; previous source scenes and approvals stay intact.
The skirt's walk-only corrective phase tracks are disabled in this copy.

Output: `art/varangian/review/sword_relaxed_idle_r1`. `inventory.py` resolves the
source/rest; bundled Python `fit.py` fits guarded standing legs and body deltas;
headless Blender `build.py` saves the isolated native action; `check_r2.py` reopens
and checks181half-frame samples. `pose_review.py` renders8outfit angles before
the full90native frames in game/quarter/side views. Package/video receipts pin
all outputs and the exact saved candidate; actual inspection is recorded only
after opening the corresponding banks. Author review remains pending.

Check coverage includes actual evaluated hand/grip, boot soles, original mesh
coordinates/edges/UVs/weights/material slots, named triangle contacts, native
leg bounds/rest/modes and complete loop. Source hand topology is modifier-filtered;
use evaluated indices. See [INCIDENT.md](INCIDENT.md) for the initial validator
failure. Material names and image dimensions/packed sizes are inventoried;
shader payloads and image pixels are not independently hashed by this validator.
No clinical anatomy, containment, continuous collision or in-game result is implied.
