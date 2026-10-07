# Vanguard R100 disease death — blood-free approved fall

Author direction recorded by Claude: disease death uses the melee death without blood.
After approving corrected R98, the author approved R99: “That's good. Next?” (2026-10-07).

This round changes only blood visibility in a separate copy of the approved scene.
The body, equipment drops, original fingers, boots, armor, materials and timing remain unchanged.
No new simulation, motion, sound, sprite export or installation.

`build.py -- sword` derives the first review from R98; `build.py -- javelin3`
derives the corresponding approved R99 kit. Each verifies the actual source hash against its
manifest and approval and saves to a new output on the art-work drive. Run `verify.py -- sword`
(or `-- javelin3`) separately to reopen source and candidate and compare exact curves/handles,
mesh/UV/weights, material-node inputs/links, hierarchy/rest bones, and visible-object/review-bone
matrices at six frames (0, 7, 15, 27, 60, 82). Blood is hidden; its source mesh and keys remain intact.
Detailed scope and source hashes are in `manifest_sword.json` / `manifest_javelin3.json`.
These preservation checks do not independently certify anatomy or continuous contacts.

Use headless Blender with the existing `../victory_dig_r70/run.ps1` runner.
`render.py` reads `manifest_sword.json` by default; add `javelin3` to its script arguments
for `manifest_javelin3.json`. Likewise run `compose.py javelin3` for the equipped copy.
Javelin receipts have a separate prefix, preserving all approved sword-kit receipts.
The compositor creates three GIFs and nine phase sheets
from actual Blender frames and verifies decoded GIF phase pixels and durations.
The native phase cadence and final hold match the source review; a one-second hold is added for review.
The corpse-to-standing jump is the GIF loop, not an authored transition.

Sword kit: **3D-APPROVED**, author 2026-10-07: “Ok, continue”; see `approval_sword.json`.
Three-javelin kit: **PROPOSED**, independent preservation checks passed; author review pending.
No export or installation for either kit.

The initial per-key/full-object audit timed out after saving the sword candidate.
The independent verifier uses bulk RNA array reads instead, including exact handles and interpolation.
This avoids repeating the slow audit; it does not certify anatomy or continuous contacts.

Delivered sword-kit scene SHA-256: `3ea9f43f57b34018f0b97debcd0daf7cd61e3b8a30a0d9fe2b82fe2c1b316836`. All nine sheets (72 native phase images) inspected; GIF pixels/durations verified. See `media_review.json`.
For a fresh reproduction set `BYZANTINE_ART_WORK` to a new output workspace; the builder refuses to overwrite an existing review scene.

The javelin preservation audit initially found one fewer image datablock after saving.
The only omission was `Magpie_Base_Colour.001`, with zero users and no fake user.
Blender drops such orphan datablocks on normal save. Every used image reference,
material node/link, mesh and action remains in the comparison. Unused images are
logged separately; they are not appearance assets of the approved model.
See `manifest_javelin3.json` for both unused-image lists and matching preservation digests.

Delivered javelin-kit scene SHA-256:
`84f43e37088394194bf113e10e4ba8e873324368d11e34fe91b6cb336f7bd05e`.
The source is the approved R99 scene at `0a475ee59df766c699075fee0702728c9cfde0ff03963d8ab6c64a88c23bca10`.

All nine javelin phase sheets (72 rendered poses) were inspected; decoded GIF pixels and durations verified. See `media_review_javelin3.json`. The approved sword media/receipts remain unchanged.
