# Helmet/plume proportions R85 rejected

Author2026-10-10: “Something strange has happened, the plume is deformed, and the helmet is misshapen”. R85D at commit ce6761842cf178480327e82b9a758301beea0f62 is REVISE by visual review. Its two native files, complete recipes, receipts, ten source renders and sheets remain unchanged in ../helmet_fit_r85/. No deployment or game logs exist for this art-only change.

Observed: the crown appears flattened and the plume compressed in the native matched views. Reproduced code defect: R85 applies 55% vertical scale versus92% horizontal scale above a fixed height, distorting the crown's original profile and its crest. The same anisotropic affine transforms all194 plume shape keys. Zero head crossings and protected body hashes passed but did not constrain relative proportions of the changed gear. The author's rejection supersedes the earlier self-review's favorable appearance judgment.

Contract: original helmet design/profile and plume must stay intact; helmet is to be smaller and lower on both lamellar and full scale body outfits. No deformation of original body/head/fists/pose/materials/horse/shield/weapons; no game/desktop operation. Start from original R81/R84, not R85. Test similarity transforms (uniform scale, rigid placement) and actual surface contacts. Verify pairwise-distance proportionality for every helmet and plume shape key; the rejected R85 must fail that diagnostic. Render native matched front, side, rear and mounted views. Numeric success remains distinct from author acceptance and complete-action fit.

Status: OPEN, correction in progress. Sol self-audit; no independent reviewer implied. Existing source mail/coat contacts and complete action/cloth checks remain disclosed. Original sources/failed scenes are the rollback checkpoints. These static previews never supersede approved production motion/cloth.

Latest author instruction: “Don't worry about clipping, we'll use the helmet as the head.” This supersedes the former actual-head crossing gate. Hide CC0_Head_Only in the candidate rather than distorting gear to clear the covered head. Preserve its actual geometry. Original-profile helmet/plume similarity checks and visual review remain required; body/mail surface contacts are reported separately. Source fitting search preserved as historical diagnostics, not a constraint on this new author-approved route.

## Correction and self-audit

R86 uses original R81/R84 inputs, a uniform90% gear scale and25mm downward placement. The original head is hidden; its geometry is unchanged. Source body/horse/pose/fists/cape/attachments/materials are unchanged. All194 plume shape keys follow the same similarity, with original key values retained. Source receipts and exact protected signatures are stored with the native candidates.

The saved-native regression returns expected RED on both R85 bodies for helmet and plume (and cached keys), expected GREEN on both R86 bodies. Float32 distance tolerance is2micrometers; the strict initial relative-ratio probe/log is retained and its rounding-sensitive near-zero-distance failure disclosed in README.md. This diagnostic prevents the specific anisotropic distortion, not every possible ugly or poorly fitting model.

| Requirement | Evidence / remaining review |
| --- | --- |
| Original crown/crest and plume proportions | similarity_regression.json, both source-pinned native bodies; native multi-angle author verdict pending |
| Smaller and lower on both outfits | Uniform90% scale/25mm placement, scene_receipt.json; matched same-camera previews |
| Helmet serves as visible head | Original head hide_render true; mesh hash unchanged, reopened checks |
| Protected body/head geometry/armor/pose/equipment | Original scene signature gates and saved_checks.json; full-motion contact/cloth fitting remains open |
| No stacking onto rejected deformation | Inputs pinned directly to R81/R84; rejected R85 files unchanged |
| Desktop/install/shared environment unaffected | No game/runtime/desktop writes; no installed/session evidence applicable |

Reviewer: Sol, self-audit only. Issue remains OPEN for the author's visual verdict; a numerical pass or the proposed preview does not close it. Full-action plume root fitting/rebakes are required before production export, because this is a frozen static source phase. No installation occurred.
