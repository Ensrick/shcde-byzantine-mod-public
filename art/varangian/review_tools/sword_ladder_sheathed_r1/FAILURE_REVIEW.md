# Isolated fitting failure review, October 9

Self-audit by Sol. No independent reviewer or author verdict is claimed. Native source and frames only; nothing installed, no game log needed or overwritten.

## Contract

| Requirement | Evidence / state |
|---|---|
| Sword in an actual sheath at his side | R1/R2 use unchanged original sword and fitted donor scabbard. R1 torso contact is reproduced; R2 exact clearances await complete actual-surface checks and native visual inspection. |
| Both hands and both feet climb | R1 all145 direct donor right-chain head positions match within0.1mm; original left-arm/legs/root matrices preserved. R2 fitting changes gear mounts only. Source motion checkpoint approval is not new author approval. |
| Retain look, skeleton, fingers, shield mount | R1/R2 original mesh topology/bind, material graph, decoded images and rig-rest/modes comparisons passed against SHA-pinned R3. Original40 finger bases and other body matrix samples measured on R1. |
| Lean/ascent/shadow | Existing30-degree lean,0.519615m world ascent and hidden ground receiver retained. Full final frame inspection pending. |
| Complete review and honest limits | New clips require all145 samples in each of3 views, container timing/hash checks, complete visual review. Current cloak defects remain open; no new physics solve. |

## Failures and preservation

1. Checker exited on the intentionally fully masked `Male_Peasant_Feet`. Preserved checker source, log, progress, manifest and asset report in `review/sword_ladder_sheathed_r1/failures/checker_masked_feet_r1`. Corrected checker opens the immutable source, verifies empty evaluated feet and exact mesh/weight/group/Mask settings against candidate, and uses actual `Varangian_Armour_BG` clothing/boot surface. Empty anatomy is not an unconditional pass.
2. R1 exact full-frame gear tests reproduced435 torso-contact rows: each sword/scabbard/suspension intersects the torso on every frame. Logs, reports, source helper and manifest preserved in `failures/sheath_torso_fit_r1`, with complete R1 native candidate retained in the parent folder under its unchanged hash. The donor's pelvis-local attachment is too close to this outfit. This is a reproduced fitting defect, not a game inference.

The R1 owned worker/child command lines were verified before stopping only those processes. R2 uses a new folder/hash; none of its frames can be mixed with R1. Search tests25 native phases against the actual torso using a conservative whole-gear convex envelope. The selected shift is4cm outward in the actor's upright left direction. Other props/outfit/actions stay unchanged. Search clearance alone is insufficient: full145 actual triangles, cloth, floor, ladder and native game/quarter/side inspection remain required.

## Unresolved boundaries

R3 frozen cloak carries prior torso/shield overlaps and a pinned velocity residual. Actual new contacts are reported without waiver. BVH triangle intersection does not detect complete containment or measure penetration depth. Nearest wrist/head distances to ladder do not establish palm/rung grip; inspect visible hands. No runtime route, sprites, game geometry, live ladder centering or installation is being tested. Author review remains pending. R2 results and review coverage belong in REVIEW.md once complete.
