# R71: Mameluke arrow death

The author approved the shown R70 ordinary saber/Seljuk-shield death on
2026-10-09: "Excellent! Next arrow!" The exact approved scene and preview are
bound in `../design_r70/AUTHOR_APPROVAL_2026-10-09.json`; historical pending
stage receipts remain unchanged.

This separate candidate adds the existing Border Rider horse arrow at its
original size to that exact fall. Like the approved Cataphract arrow death, it
starts just after impact, with the arrow already embedded in the horse's front
flank armor. There is no incoming projectile or new rider chest arrow. The
original rider blood, native body motion, horse, dropped shield/saber, equipment,
cloth, fists, materials, timing and one-second final corpse hold are protected.
Ordinary lance-loadout death remains a separate coverage item.

The arrow is a rigid mesh with its existing materials. Its entry follows an
actual evaluated triangle on the visible front barding using barycentric
coordinates and a local surface direction, baked at quarter frames. A bone
origin or copied donor world transform would not prove attachment to this armor.

Run headless from the shared `shcde-byzantine-mod` repository with
`art/varangian/gear/run_blender.ps1 -Script <absolute script> -Tag mam_r71_<stage>`:

1. `intake.py`: freeze exact approved ordinary scene and existing arrow donor.
2. `build.py`: derive a separately named arrow scene without touching R70.
3. `verify.py -- probe`: reopen both, compare protected assets/action, test the
   new arrow's actual surfaces at several entry/fall/ground/hold phases.
4. `check_render_bow.py`: actual local licensed render bow vs released props,
   the new arrow and floor. This never saves or redistributes that bow model.
5. `render.py -- probe`: native production-material fitting views.
6. `verify.py`: complete half-frame source/candidate preservation and
   quarter-frame attachment/floor/arrow-vs-equipped-actor surface checks.
   `check_whole_arrow_floor.py` additionally covers every rigid arrow endpoint,
   including faces spanning the buried entry:929 quarter phases with actual
   reopened native geometry/independence proofs, nothing saved.
7. `render.py`, then `compose.py`: complete timed three-view native review,
   with a one-second held corpse and timestamped inspection sheets.
8. Read/inspect all receipts and sheets; record actual visual coverage; commit
   owned paths and make the verified local Downloads checkpoint.

`setup_media.py` derives isolated rendering/media/local-bow checks from R70;
it does not edit the approved recipes. `record_approval.py` records the existing
human verdict and intentionally refuses to overwrite that record.

Intentional penetration is localized: the head/shaft may enter the host front
shell and horse near the entry. Actual intersection points at least25mm
outward must clear those surfaces; a long shaft face spanning both regions is
not itself an exposed intersection. Other actor/equipment crossings
are rejected for the entire arrow. Floor is checked on the exposed mesh.

Discrete contact checks do not establish continuous collision, invisible
containment, physics causality or realistic motion. Numeric readiness, the
author's native 3D verdict and game acceptance are separate states. This case
does not alter/re-simulate the fall or certify other loadouts/palettes. The
underlying horse Death is human-authored Quaternius CC0; the existing mounted
rider fall/prop physics are local adaptations, not human mounted-death mocap.

All new large outputs live on C: under the path recorded by `intake.json`; D:
source artifacts are preserved. A Downloads archive is a local checkpoint,
not standalone redistribution: original source textures/helpers remain needed.
No sprites, runtime changes, deployment, game launch or desktop control.

## Repeatable fitting lessons

- Freeze source appearance and action separately; this case needs only one
  new arrow. A new death name does not justify rebuilding an approved fall.
- Identify the actual exterior from anatomy and the incoming ray; record the
  triangle normal rather than assuming its winding. Here the normal was already
  outward: changing the lean, not reversing the direction, cleared the reins.
- A long mesh face can span a deliberate buried tip and a clear exposed shaft.
  Classify actual crossing coordinates in the arrow's frame. Preserve a failed
  real equipment contact as the negative fixture when correcting that checker.
- Before using evaluated bounds to skip narrow-phase contact tests, compare
  them against the actual evaluated surface through the preservation samples.
  Empty, stale or non-finite anatomical/contact coverage is not a pass.
- The model and native source action, not painted sprite fixes, own the
  attachment. The ordinary action remains a byte-identical separate checkpoint.

## Completed review candidate

The saved arrow scene is hash-bound in `scene_receipt.json`. All 465 source/candidate half-phases preserve the original visible surfaces and native rigs; all original raw meshes/UVs/weights/shape keys, rest rigs, materials/bindings and existing action keys compare equal. The arrow passes 929 quarter-phase attachment, actual-crossing-position, exposed-floor and corpse-hold checks. The actual local render-only bow passes 465 arrow/released-prop/floor phases. Full native three-view review contains97 newly rendered fall/settle phases per view and the one-second fixed corpse hold. Exact visual coverage/limitations are in `visual_review.json`; author arrow approval remains pending. No deployment.
