# R6 — smaller Seljuk eagle helmet

Author request: “The helmet is huge.” This is an isolated static helmet fit on
the R5 belt-removal checkpoint. All other pending equipment corrections remain
pending. No sprites or game files were changed; author review is still required.

## Reproduce

From this private checkout, run `probe.py` then `build_review.py` through
`art/varangian/gear/run_blender.ps1` using headless Blender 4.4. Run `compose.py`
with Python/Pillow afterward. The scripts use the frozen R5 source hash and
write the editable result to `_work/Mameluke_Snug_Helmet_R6.blend`.
`backup.py` creates a new Downloads archive and verifies every entry's CRC.

`measurements.json` records the actual Head bone frame and a 1,003-vertex
scalp/upper-face subset. The mesh named `CC0_Head_Only` also contains neck and
shoulder geometry; its full bounds are unsuitable for helmet sizing.
Likewise, the full helmet width includes its flared mail skirt. Size the cap
against the 23,115-vertex source brow/crown band, not that skirt.

## Fit and validation

The helmet is 35% shorter in its vertical axis. Its brow/crown width is fitted
to the measured scalp width plus 32 mm total clearance (about 10% narrower than
the source). Depth is 4% greater to maintain face/back clearance. It follows the
existing Head bone orientation; the manually chosen source brow anchor seats
against the measured eye height with a 14 mm forward adjustment.

A first whole-helmet-bounds fit was rejected locally because the face poked
through the mail. The cap-based fit replaces that trial. Production-light
Cycles renders were inspected from front, side, rear and quarter views. The
shorter crown and nasal guard are visible in the comparisons. Static rendering
does not certify future animation clearance.

The candidate shares the original helmet mesh, UVs and materials, retaining
the downloaded texture detail and source licence records. The old helmet is
hidden, preserved for comparison. All 113 original object transforms and both
rig poses pass the save/reopen preservation checks. Head/helmet triangle-pair
counts are 2,624 before and 2,962 after; they include neck/mail and do not
establish a collision-free fit. See `manifest.json` and the media receipt for
exact scene and render hashes.

Review files: `review/helmet_comparison_front.jpg`,
`review/helmet_comparison_side.jpg`, and `review/helmet_other_views.jpg`.
