# Rack R3: mounting at the far end

Author accepts the R2 garment appearance: "Excellent. Let's use that." The
same message questions whether the outer garments are on the wooden post.
Follow-up explicitly limits approval: "We need to fix the other end of the
rack it's not approved for that part of the animatoin". The far end remains
unapproved; do not mark the entire sequence approved.

## Bounded correction

Source: `local_blends/medium_rack_r2.blend`, SHA-256
`2b4158b45f33457e6db7f0a2eebb12bf8cb186d6cbd23fab630a54606d80f7fb`.
Use its existing finished native prop without re-rendering or changing any
garment pixels. Preserve the existing clean native wooden rack/platform and
all first-eight R2 appearances exactly. Change only mounting/occlusion of the
eight far-row garments, which appear during stock stages 9-16.

The garment origins move down 5 native pixels, placing the internal shoulder
support at the existing peg height. A read-only render of a temporary support
rod through the approved mesh supplies a visibility mask. Only existing native
wood is shown; the diagnostic rod is never part of the final artwork. Wood
behind the armor is masked locally, with the main spine preserved in front.
This is a fitted 2D native-rack composite, not a complete 3D rack reconstruction.

Protected: armor length/shape/material/sharpness, front-row placements, native
source PNGs, R2 review, source blends, carried R3 and workbench. No runtime,
atlas installation or game launch. Far-row visual approval is still pending.

Provenance: [Viking lamellar armor by nordwar](https://sketchfab.com/3d-models/viking-lamellar-armor-297c2536534c4045aa0be028d10d39d4),
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Native wood/platform
are extracted game artwork; native-derived previews remain git-ignored.

## Checked result

`preview_rack_r3.py` produced all 16 stock-stage PNGs, a 16-frame, 9.15-second
before/after GIF (1,423,621 bytes), full-rack and first-far-garment comparisons,
an attachment inspection with foreground garments hidden, and a native-size strip.
All 16 stages were inspected in the contact sheet; the attachment comparison
and first far-side garment were also inspected at 4x. GIF frames decode fully.

The first eight appearances are pixel-identical to R2. Stages 9-16 change
233/407/581/749/924/1100/1368/1846 pixels, all within the union of old/new far
garment silhouettes. Every output fits the common canvas; all 16 are distinct.
Approved garment bitmap, native clean plate, R2 review PNGs, source blends and
all 16 native sprite hashes remain unchanged. Exact evidence:
`../../rack_r3_validation.json` and `../../rack_r3_support_receipt.json`.

Review: `../../_native/rack_r3/index.html`. Far-end mounting is a candidate,
still awaiting author approval. No in-game validation or quantity mapping.
Platform shading remains the earlier approximation at its original position.

Local lesson: drawing the whole wooden rack above a rear garment does not
establish a valid mount. Match the support height and mask individual peg
overlap, while protecting the spine and the accepted first section. A later
approval of garment clarity/length must not override a simultaneous objection
to mounting at the other end.

## Author rejection and superseding candidate

R3 mounting was rejected: "They look like they're below the rack, not on it,
the post has to be through the armor, not on top of it". Earlier claims of
correct seating are superseded by this verdict. R3 preservation/canvas checks
passed but did not establish valid post contact. Rack R4 restores the earlier
height and corrects the full-width peg occlusion; it is the current candidate.
