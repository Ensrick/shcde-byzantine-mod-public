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
`render.py` renders the sword-kit `manifest.json`; `compose.py` creates three GIFs and nine phase sheets
from actual Blender frames and verifies decoded GIF phase pixels and durations.
The native phase cadence and final hold match the source review; a one-second hold is added for review.
The corpse-to-standing jump is the GIF loop, not an authored transition.

State: **PROPOSED**, author review pending. Review the blood-free sword kit first.
The javelin-kit builder is supported, but that copy has not been built or shown in this round.

The initial per-key/full-object audit timed out after saving the sword candidate.
The independent verifier uses bulk RNA array reads instead, including exact handles and interpolation.
This avoids repeating the slow audit; it does not certify anatomy or continuous contacts.

Delivered sword-kit scene SHA-256: `3ea9f43f57b34018f0b97debcd0daf7cd61e3b8a30a0d9fe2b82fe2c1b316836`. All nine sheets (72 native phase images) inspected; GIF pixels/durations verified. See `media_review.json`.
For a fresh reproduction set `BYZANTINE_ART_WORK` to a new output workspace; the builder refuses to overwrite an existing review scene.
