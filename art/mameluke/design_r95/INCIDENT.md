# R95 armor color effect and shield attitude

Author report, 2026-10-11: “The color of the armor hasn't been updated at all.
His shield is now tilted inward.” R94 color review is rejected; earlier numerical
binding and peer checks did not establish the requested visible color coverage.
The accepted R93 head/neck repair remains accepted within its original scope.

Frozen rejected source: R94 native and original/dark gallery, receipts and
commit `aa4a146c` plus the dark presentation follow-up. No file from that review
will be replaced. This is static art review, never an installed/live-game failure.

Requirements: clearly visible established five armor finishes with gold/silver
trim on the actual complete scale outfit; retain its engraved/worn detail and
source leather. Investigate the shield's actual surface attitude against R93 and
pre-carrier R89, then correct its inward lean without changing anatomy, fists or
the accepted head/neck. Protect all unrelated geometry, pose/actions, cloth,
team assignments and source textures. Show same-camera before/after on dark grey.

## Findings and actual production-path evidence

1. **Visible finish coverage defect, high confidence.** R94's actual effective
   scale materials still blended their original silver color according to the
   source metallic reflectance value. Their graph and map pixels are recorded
   in `diagnosis.json`; R95's actual source-image regression is in
   `coverage_receipt.json`. The old metal pixels retained a mean 17–30% original
   color in the tested maps. The corrected derived color factor removes that
   old color above reflectance 0.28, preserving low-metal leather and every other
   graph edge. All original shaders, image bytes and source wear remain intact.
   Prior binding tests checked assignment, not requested visible color strength.

2. **Shield transfer attitude, high confidence.** R94 and R93 have the exact
   same shield world transform. The earlier R92 transfer remounted it under a
   different donor forearm pose. Actual shield plane-normal elevation is 13.49°
   in R89, versus 46.63° in R93/R94. `model.fix_shield` restores the former normal
   about the actual current grip socket without touching arm or hand anatomy.
   `shield_contact_check.json` records baseline and candidate static triangle
   crossings, with no new intersections. Matched front/side/quarter renders
   supply the appearance check; this is not a full-motion contact verdict.

3. **Render cleanup lifecycle defect, high confidence.** The first matched
   proof rendered its four baseline PNGs, then R94's prior bow-cleanup helper
   incorrectly included Cycles' unrelated new `Render Result` in its inferred
   import set. It asserted on that image's live reference. Exact failed script:
   `failure/preview_v1.py`; logs: `logs/native_before_after_color_shield_v1.*`;
   completed images: the local R95 `proof/` directory and `proof_progress.json`.
   No source or candidate native was saved by that failed render job. R95
   freezes the bow import ownership immediately after import. It removes only
   those recorded blocks, preserves baseline data and unrelated render images,
   and clears bow helper caches. The entire corrected 11-image proof completed
   that real-render lifecycle; its fresh namespace is `proof_v2/`.

## Acceptance matrix

| Requirement | Evidence | State |
| --- | --- | --- |
| Requested finish visible on full rider/horse scale metal | Actual source-map baseline/candidate regression; matched native proof; ten-set native gallery | Candidate reviewed by authoring agent; author pending |
| Texture wear/leather and original PBR response retained | Exact original materials/images; all non-color graph edges; zero/low-metal map region | Offline check passes |
| Earlier shield attitude restored without anatomy changes | Actual normal/palm pivot; saved preservation; native front/side/quarter proof | Static check passes; author pending |
| Accepted R93 head/neck unchanged | Saved/reopened full geometry, rig/pose and head-normal signatures | Offline check passes |
| No new static shield/equipment crossing | Actual triangle narrow-phase on nearby surfaces | Static check passes; containment and motion not covered |
| Entire native action bank and unrelated details retained | Exact 24 actions, rigs, meshes, textures and declared mount/binding exceptions | Preservation passes; carrier motion is not connected/revalidated |
| Source/rejected checkpoints remain recoverable | Old files/receipts unchanged; new native and private verified ZIP | Backup recorded by finish receipt |
| No install, desktop or shared Cataphract edit | Scoped private candidate only | Not installed |

Self-review is by the authoring agent, not an independent review. Exact checked
images, hashes, protected scope and limitations are in `review_receipt.json`.
R94's historical independent check remains historical; it does not approve R95.
Author correction approval remains pending. No runtime, atlas, game installation,
Steam/desktop control or shared Cataphract edit. Do not close the delivery item.
