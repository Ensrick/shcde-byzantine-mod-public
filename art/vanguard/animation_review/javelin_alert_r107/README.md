# R107 — equipped alert idle

**Author role correction, 2026-10-07:** "He doesn't need to have his javelin
raised that much, but that's a good combat stance for ranged attacks. The alert
stance is idle, but paying attention". Preserve this raised pose as a ranged
combat stance reference. It is not approved for the alert-idle slot. R108 is the
separate lowered attentive-idle correction. `role_verdict.json` records scope;
no full ranged action, transition, export or install approval is implied.

Author approved R105's corrected grip and equipped relaxed idle, then requested
the next review. The next unresolved native coverage item is alert idle with
javelins (see `../GAME_STATE_CHECKLIST.md`). No new invented animation slot.

Appearance, original fists, complete slow idle body/head movement, shield arm,
forearm-mounted shield and corrected spare mounts come from approved R105.
Its complete motion originates in Quaternius UAL1 `Idle_Loop` (CC0) through
approved R37. Right-arm ready hold comes from frame 17 of R85's complete
Quaternius UAL2 `OverhandThrow` adaptation (CC0), inspected/approved throwing
motion. Use that fitted whole right shoulder/upper arm/forearm/hand chain,
including the existing forearm bridge and the actual evaluated hand-relative
weapon matrix at the same frame; never reconstruct it with isolated
invented wrist/shoulder rotations. Do not use R85's defective spare mounts.

Allowed change: only the right carry-chain local pose channels, held at that
source pose through the loop, and the right weapon's fitted rigid mount from
that exact source frame. Original finger curves/mesh remain untouched.
Protect all other complete idle channels, gear, clothing, meshes, materials,
UVs, weights, native guarded rig and accepted left grip. Review the entire new
assembly: two individually accepted sources do not establish combined clearance
or approve this alert animation. No sprite export/install or game launch.

## Rejected local trial and repeatable fitting lesson

`manifest_unfitted.json` preserves the first frame-1 trial. Its numerical
preservation/contact checks passed, but inspection showed a lowered weapon.
It is not the alert candidate to review. `fit_ready_weapon.py` also rejected
the supposed upright source on its directional guard before saving anything.
`ready_frames_audit.json` records the actual throw phases: the action begins
with a lowered shaft, rises toward a near-horizontal throw-ready hold, and
releases later. Frame 17 supplies the current ready hold, not an upright spear.

Do not infer a prop's world direction from a bone name, its object origin,
an old close-up, or a source frame number. The throw prop has its own animation
and constraint. Evaluate both the complete body and prop at the same source
frame, capture the real hand-relative matrix, and transport the whole arm and
weapon together. Remove the throw's release animation/constraint only on the
new rigid idle copy. Inspect the combined result. This is a local assembly
procedure, not a universal anatomical certification.
