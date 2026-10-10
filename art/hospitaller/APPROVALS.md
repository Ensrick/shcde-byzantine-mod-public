# Hospitaller Approvals

This ledger starts with the current material decision; it is not a replacement
for the historical per-action approvals in ANIMATION.md and their round folders.

## Unified Cloth R4, 2026-10-05

State: 3D-APPROVED, shown starting-ready appearance only.
Author: "That's good." Candidate: 1f32c3b07536adb8411968354b5f4021449a12e1.
Matched close red/black/original views and all eight native RGB/facings were shown.
Files remain privately preserved in Downloads and the R4 scratch output.

| Reviewed File | SHA256 |
|---|---|
| Hospitaller_Unified_Cloth_Teams_Original_R4.png | 31b3f4c1240fe647de3f70dbe05830ef273c8dc7ee64a457e199a5cc8c8ae547 |
| Hospitaller_Unified_Cloth_Teams_Original_R4_Close.png | 08c83c60edc78ddcffb8975906e4d2452bc74e4dadc4e7d950b6822fc4e2187f |

No full-action R4 atlas, new-menu acceptance, installation or live colour
acceptance is implied. Installed 0.1.3 retains the original kit.

## Mounted Barding R10, 2026-10-06

State: 3D-APPROVED, shown static Templar/Jerusalem barding and equal larger
print layout only. Author: "That seems very good. Where's the hospitaller colors?"
Candidate: 95c360255ef63ed45c67cab1a71498634e5d2d82.
See mounted_barding_r10/manifest.json for the exact saved scene/media hashes.
Both sides, front/rear/quarter and full mounted stills were inspected and shared.
The missing Hospitaller appearance is handled as a separate R11 proposal.
Riding anatomy, boot/tack fit, cloth motion, sprites and installation remain pending.

## Templar Outfit R1, 2026-10-05

State: 3D-APPROVED, shown starting-ready appearance only.
Author: "Excellent". Candidate: 9e1e1f76cdcedc0614a78b1533be1154762ddfda.
See templar_variant_r1/manifest.json and its matched Cycles/native-RGB previews.
Complete animation-bank render, receipted deployment and live QA are pending.
This verdict does not approve the new mounted/Jerusalem proposal or riding motion.

## Donor Cross Cleanup R16, 2026-10-06

State: 3D-APPROVED, shown static cloth material cleanup only.
Author: "Ok good, another little issue, the Knight is too big on horseback. I
think we should increase the size of the horse to fit him on it."
Candidate: `9d138d8bd92930fd0dfaeb7fa3ed68a4beb30277`.
See cross_cleanup_r16/manifest.json for the packed scene and reviewed media hashes.
The verdict preserves the colour/normal cleanup, not mounted proportions,
garment contact quality, gait, sprites or installation. R17 addresses horse size
as a separate static proposal.

## Larger Horse R17, 2026-10-06

State: 3D-APPROVED, shown static horse/rider proportions only.
Author: "Ah, that's much better."
Candidate: `39ad4eb5b43244bd1f05df647fda21ccdbad41b5`, trial E.
Packed scene SHA-256: `15b45ba3b2473ba5770adbc5284788b2625399f2a112e16ce2224ce2b91d8804`.
See horse_scale_r17/manifest.json for the fixed-camera reviewed media.
The verdict does not clear mount/saddle/barding contacts, riding motion,
sprite export or installation. R18 keeps these proportions while revising
shield/pennant attachments and adding the shared horse-coat review options.

## Larger Kite Shields R20, 2026-10-06

State: 3D-APPROVED, shown static enlarged kite and triangular kite size only.
Author: "Excellent. Now let's begin animation. Start with mounting and dismounting"
Candidate: `239ae098298d9676c792b18b07038159eee8f26a`.
Packed scene SHA-256: `e7a82193ef3f1b672d7eb912bbe6211fdd5f874dfb33cee06212c5700e830f9e`.
See kite_scale_r20/manifest.json for the exact fixed-camera review evidence.
This does not clear inherited saddle/garment contacts, mounted motion, sprites
or installation. R21 starts mounting/dismounting as a separate proposed action.

## Shield Resting Fit R28, 2026-10-07

State: 3D-APPROVED, shown front-left horse resting fit only.
Author: "Ok, good, what's next? Cloak physics".
Candidate commit: `4586d73e`, R28 C packed scene SHA256
`0e4ced71adf2b8018adc267924f518dc79adedf33444019f7883c22ea413384d`.
See shield_stow_r28/manifest.json for the full four-angle review and matched
resting-fit still. This verdict does not clear the pickup's mantle/body contacts,
approve the complete mount/dismount, or authorize sprites or installation.
R29 preserves this resting fit while re-baking the mounting garments.

## Mounting Cloth R29 Rejection, 2026-10-07

State: 3D-REJECTED, not installed. Author: "The cape looks like a potato chip.
It's not moving. What are you talking about?"
Candidate commit `59d2e51f`, scene SHA256
`e36a6592d52b28a6da118bdcc3aff485fb05e1dca75b6924cd635f880376237c`.
Preserve mount_cloth_r29/manifest.json and the private failed scene/native samples
and Downloads GIFs without rewriting their historical receipts. The previous
visual self-review did not establish cloth-like motion. X-ORDERS-01 stays open;
mount_cloth_r30/FAILURE_REVIEW.md owns the investigation. R28 shield resting fit
and R26 sword angle are unaffected. No dismount/export/install progression.

R30 F is a cape-only PROPOSED correction, not an approval. Original material,
collision and headwind settings remain; 1,271 lower points are freed from the
old shape's targets. See mount_cloth_r30/manifest.json for exact candidate and
review hashes. Complete four-view agent review found visible hanging/deformation,
with remaining folds and cloth-layer intersections. R29 mantle is unchanged.
The author's verdict and cleanup remain pending; X-ORDERS-01 stays open.

## Mounting Cape R30 Rejection, 2026-10-07

State: 3D-REJECTED, not installed. Author: "From the moment he starts getting
up his cape is messed up". Candidate commit `fb6bd9e0`, R30 F scene SHA256
`14e32d1b8bcd6ca85cf1db452f0d7b1a79cc8b83e8668bd9f283894c336d8234`.
Preserve mount_cloth_r30/manifest.json, failed scene/native samples and review
media. X-ORDERS-01 remains open; mount_cloth_r31/FAILURE_REVIEW.md owns renewed
inspection. Original R28/R26 scoped approvals remain; no progression.

## Mounting Cape R31 Proposal, 2026-10-07

State: PROPOSED, not installed. D scene SHA256
`736fccd430a4316f89f9279d0946f4064371464e36e54816cf23fb5d33a858f2`.
Starting sewn overlap and equipped collision response corrected; complete
mounting review in four angles improves the early hanging shape. All49 GIF
frames/four views opened, including pickup and final holds. Native/frozen
playback and original rider/equipment/materials preserved. Failed R30/A/B
evidence retained. See mount_cloth_r31/manifest.json and review_coverage.json.
Residual folds/angular edges/native-detail intersections and unchanged R29
mantle contacts remain disclosed; not a finished or collision-free result.
Author verdict pending, X-ORDERS-01 open. R28 resting shield/R26 sword approvals
remain scoped; no dismount/game/export/install progression.

## Mounting Cape R31 Entry Rejection, 2026-10-07

State: 3D-REJECTED, not installed. Author: "From the get go the cloak is doing
something strange, it's caught, bunched up around the mantle. It's not like
that when he's normally standing". Failed candidate commit53d8feb6, scene SHA256
`736fccd430a4316f89f9279d0946f4064371464e36e54816cf23fb5d33a858f2`.
R31 native samples/media/manifest remain unchanged. The prior comparison against
another rejected mounting cape did not test the accepted standing drape.
R32 investigates entry/rest geometry first; X-ORDERS-01 remains open. No earlier
scoped shield/sword approval is revoked or expanded by this garment rejection.

R32 investigation remains OPEN, not a corrected action or approval. The actual
standing shape reproduces a normal hanging start, but C/D/F native bakes fail
the later climb; G/H bounded initial fits also stop. No action is selected.
The delivered four-view PNG is explicitly a frame1 diagnostic only. See
mount_cloth_r32/manifest.json and FAILURE_REVIEW.md. Failed native/source/media
preserved, current preview/installation unchanged; X-ORDERS-01 still open.

## Mounting Cape R33 Proposal, 2026-10-08

State: PROPOSED complete mounting candidate C, not installed/author-approved.
Fresh144-frame native bake attaches cape to actual moving mantle hem with fixed
material correspondence; normal hanging entry and complete climb/seating/pickup
reviewed without failed F collapse. C scene SHA256
`a156275612588e9cbfc9fae68f7bca513c897df565ec240e9acce44cc89b2fcf`.
All35 actual contacts/self collision retained; no post-bake projection. Original
316 meshes/109 actions/three rigs/209 materials/47 images and287 half-frame
body/equipment poses preserved;144 reopened samples replay within1.1 micrometers.
All54 encoded phases/four views opened on12 pages; fresh verified GIFs in Downloads.
NOT collision-free:30 native self-contact frames, peak14 pairs; brief seam/leg
folds/stretch and sampled entry sheathed/frame61 body/mantle contacts remain.
See mount_cloth_r33/manifest.json, evidence and review_coverage.json. Failed F,
all rejected trials and R32 GIFs retained. R28/R26 approvals remain scoped;
X-ORDERS-01 open, author verdict pending. No accepted pointer/dismount/game/export/
install progression. Self-audit, not independent review.

## Mounting R33 Author Approval, 2026-10-08

State: 3D-APPROVED shown complete mounting motion/cloth, source515bd553,
scene SHA256 `a156275612588e9cbfc9fae68f7bca513c897df565ec240e9acce44cc89b2fcf`.
Author: "Excellent! The frame rate was low, but the motion was good. Now, de we
have dismount? I take it we can use this in reverse?"
Both shown R33 four-angle GIF hashes are frozen in
mount_cloth_r33/AUTHOR_APPROVAL_2026-10-08.json. Disclosed minor contacts remain;
approval does not manufacture a collision-free measurement. R34 derives
dismount body/equipment from this actual current source with fresh forward-time
cloth and a full-rate review. Dismount/other variants/actions/export/runtime/game
acceptance remain open. No accepted input overwritten or installation performed.

## Dismount R34 Proposal, 2026-10-08

State: PROPOSED separate complete dismount, author verdict pending. Exact reverse
of approved R33 body/equipment (287 half-frame pose/root comparisons), with a fresh
forward-time softly guided cape bake. All 35 contacts/self collision retained.
353 original meshes/110 actions/three rigs/209 materials/47 images preserved;
144 frozen playback samples match within 0.9 micrometers, mounted join exact.
All 144 frames at 24 fps/four views opened on 32 decoded pages. New GIF copies
verified in Downloads. Guided cloth and remaining folds/self/sewn-layer/body
contacts are disclosed, not collision-free or physically calibrated. Native A
failed catch and its scene/cache/recipe retained. See dismount_r34/evidence/
manifest.json, review_coverage.json and FAILURE_REVIEW.md. R33 3D approval stays
scoped and immutable; X-ORDERS-01 open, no other actions/variants/export/install.

## Dismount R34 Author Approval and Variant Scope, 2026-10-08

Author: "Ok, good enough!" State: 3D-APPROVED shown complete R34 dismount at
source40d327f0. Exact scene and two four-angle GIF hashes are frozen in
dismount_r34/AUTHOR_APPROVAL_2026-10-08.json. Residual contacts/folds remain disclosed;
approval covers the shown lance/shield loadout only, not alternate transfers or
new mounted combat, sprites/runtime/game acceptance.

The author confirms two random military-order roles: longsword on foot with
mounted lance/shield, and sword/shield on foot and mounted. Foot-only melee bonus
for longsword; foot-only defense (especially ranged) for shield role. Mounted
damage/durability identical, neither foot bonus active, full Knight speed.
Regular Swordsman/Knight replacements reuse this model without cloak/mantle,
retain native stats; regular Knight has 50/50 mounted lance/shield or sword/shield
and needs no transfer animations. See variant_plan_2026_10_08/DESIGN.md for the
confirmed scope, pending work items and recommendation. No new actions or install.
## R8B Wrist And Sword-Down Rest (2026-10-09)
Author: "Good, let's see the clothed variant, with the other shields, and try to fix clipping with the mantle. The arms in the clothed variants are going through mantle."
Credit is limited to the shown R8B body/wrist/sword rest in commit5af721e97f, scene 2abc5d3d38818ac426a5468c1a38800726245a2eb4f4829230f9b0f5be32c950. The same message rejects inherited mantle clipping and requests the four shield review. R9 garment/alternate shields and full one-handed motion are proposed, not approved. Evidence: rest_wrist_r8/manifest.json and rest_cloth_shields_r9/manifest.json.
## On-Foot Equipment And Rest R11, 2026-10-09

State: 3D-APPROVED, shown R11 static equipment/rest appearance only.
Author: "Very good, I like it. Looks good from all angles".
Source commit: `020016f1432bf2c4164deab5cd89d8cac42bccb4`.
Exact scene SHA256: `6ae120ab3c9a7a17e839768c29eb8d4a62fa1b99e1c2c8c0cf9d4860882a86d1`.
Exact shown-file hashes and words: sword_inspection_idle_r12/author_verdict_r11.json.
No completed extra R11 arm tuck is claimed; this actual source retains R10 pose/cloth.
The new paired ON/OFF inspection idle is a separate PROPOSED R12 action; its motion,
fresh garment contacts, full action bank, rights and game are not approved here.
## Sword Inspection Wrist R13, 2026-10-09

State: PROPOSED; complete idle approval pending.
Author on R12: "Not bad, but he needs to turn his wrist inward, so he can see the flat of the blade".
Not bad is partial feedback, not full action/cloth acceptance. R11 shown static appearance approval remains unchanged. New native hand/gaze correction, paired full-action publications and open cloth debt: sword_inspection_wrist_r13/manifest.json. No export or installation.
## Inspection Motion Feedback And Quiet Idle R14, 2026-10-10

Author: "Great, next let's see a standard idle animation, very slow head turn, little body movement. Oh, one issue, with cloak, his cloak somehow snags and gets caught on his hand or the sword or something".

Great credits the shown R13 inspection motion at commit71e91cded5, frozen scene aa073fa92acb13486d0117bbb9c0235937bca545d3d2d032e6a553ed7841e99f, except the explicitly rejected cloth catch. R11 appearance/rest approval remains unchanged. No full cloth/action-bank or game approval is inferred. R14 preserves those exact inspection curves while correcting cloth and adds a separate quiet idle. New paired complete ON/OFF previews and native evidence: quiet_idle_cloth_r14/manifest.json. New quiet motion/cloth and correction appearance remain PROPOSED for author review; body/cloth/loop/other-shield/full-bank/game work OPEN. No installation.
## Cloth Colour Feedback And R15, 2026-10-10

Author: "I've noticed the Red colors look a bit dark on the model, and the cloak/mantle still are slightly darker than his coat". This is colour correction feedback, not approval of the new R14 quiet motion or all cloth contacts. Existing scoped R4/R11 appearance and R13 shown-inspection motion approvals remain historical; current colour and cloth review remain pending.

R15 copies the exact R14 quiet/inspection scenes with removable native-team-mask dye layers only. Red is lightly lifted and cloak/mantle balanced toward the coat; original material/texture data and animation are preserved. Native RGB and deep-black dye policy unchanged. Five matched still sheets in Downloads; source/candidate hashes and native evidence: cloth_colour_r15/manifest.json. PROPOSED, not 3D-approved/exported/installed; X-ORDERS-03 remains OPEN.
## Dark Background And Colour R16, 2026-10-10

Author: "Put them on a darker background, I think it needs to be slightly brighter". R15 colour remains unapproved; this requests another comparison, not motion/cloth/game acceptance. R16 keeps the current native lighting and outer-cloth balance, adds a small red-only material increase and composites the transparent native renders onto charcoal. Paired ON/OFF and eight-team sheets in Downloads; actual source/candidate hashes and checks: cloth_colour_r16/manifest.json. PROPOSED, X-ORDERS-03 OPEN. R15 source/media and inspection scene remain unchanged; no install.
## R16 Colour Author Verdict, 2026-10-10

Author: "Ok, that's good. What's next?" Shown R16 colour/material appearance at commit `58e3e79d7cf93ffa703974e2203f069186e38642` is 3D-APPROVED: small red lift and cloak/coat colour balance shown on charcoal. Exact scene and verified shown-media hashes: cloth_colour_r16/author_verdict_r16.json. Approval does not extend to new quiet motion, all cloth contacts, alternate combinations, the full one-handed action bank or game integration. X-ORDERS-03 OPEN; original proposal receipts retained. No source/media or installation changes.
