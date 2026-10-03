# Rounded kite / almond shield R21

Source: accepted static R15 Cataphract and the verified mypPi kite shield already
prepared for Vanguard. Source paths/hashes and the original credit are in the
manifest. The original rider, hand pose, armor, horse and material state remain.

The donor's +Y outward face rotates 180 degrees about Z into the existing -Y
shield frame. Uniform scale is `1.0046 / 1.17`. Its arm-pad back plane lands on
`(.4332, -.0063, .2927)`, the original pad anchor, with no limb correction.
Length matches the old board; width is about 0.453 m locally, slightly narrower.

Six paint options are clipped/reprojected directly onto the donor front-face
triangles. Original UVs interpolate with the clipping; the exact Hoplite artwork
is reused. Source **corner normals** also interpolate into each new patch and
are saved as custom split normals. Merely setting smooth shading on disconnected
patches produced visibly faceted paint in the first local review and was rejected.

Emblem variants mask the boss plus all eight front rivets, identified as whole
steel components: 1,784 vertices. A preliminary origin-radius selector missed
the boss itself by 0.258 mm and removed only two rivets. `boss_inventory.json`
records the actual native bounds; the corrected test includes the complete boss
and all front rivets, while excluding every rear strap rivet and the steel rim.

The donor also left a brighter circular albedo mark under the removed fitting.
Emblem-only material copies sample unchanged adjoining leather inside a
72–85 mm smootherstep footprint. UV displacement is measured barycentrically
between physical face points 145 mm apart. No image pixels or original maps
are modified; the stripe versions keep their original boss and surface shader.

Run `build.py`, `verify.py`, `render.py` with the repository headless Blender
wrapper, then `compose.py` using bundled Python/Pillow. Review sheets are in
`art/cataphract/review/shield_almond_r21`. Checks cover static fitting, source
preservation and eight rigid shield facings only. Whole-action clearance, cloak
physics, native sprite export and runtime appearance selection are pending.

Prepared portable gear is catalogued under `art/cataphract/shields` once the
package script runs. Original downloaded/prepared files are never overwritten.
