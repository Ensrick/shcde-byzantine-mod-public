# R115 forward-thrust shoulder follow, 2026-10-14

Author report: “Something on the shoulder remains static or seems to deform as he moves”.

The reported review is `forward_cuffs_D_front_arms.mp4`, from native D
`1e99f7be4692cb29c36b94bd4cdb589e9a3a0c801c3f848af2cd485ea07140c6`.
The source-specific cuff fit is not author-approved. Preserve this exact scene,
media and receipts; no game package was installed. This is a 3D review failure,
not an observed live-game failure. Original R114 approval remains scoped.

Investigate the visible shoulder armor, chest strap/clasp and sewn cloak edge
through the complete native forward thrust, including recovery. Distinguish
actual skinned geometry from independently attached props and frozen caches.
Reproduce the defect on the unchanged D/native action before making a separate
candidate. The intended shoulder parts should follow the rider's shoulder/chest
without stationary stray pieces or unintended flattening/stretching.

Protect original hand coordinates/finger poses, action curves, rig rest and
controls, cuff geometry, textures/UVs/materials, horse, weapons/shield and native
cloth/plume motion. If the cloak attachment itself is faulty, diagnose its root
separately before changing a complete cloth cache. No source overwrite, sprite
export, game/runtime/dependency write or desktop control.

Initial status: INVESTIGATING. Visible symptom reported by author; cause unknown.
Full action, multi-angle production-material self-review and author verdict are
required before propagation. Numeric motion/attachment measurements alone do
not certify a natural fit.
