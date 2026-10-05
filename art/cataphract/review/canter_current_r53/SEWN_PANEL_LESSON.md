# Canter attachment fitting

The first native bake was rejected: 323 rendered hind-armor/leg triangle pairs,
concentrated at phases 4ÃƒÂ¢Ã¢â€šÂ¬Ã¢â‚¬Å“9. Localization found every intersecting raw face was
fully sewn. An independent audit found 86 input sewn-face/leg pairs; denser sewn
crown topology and 55 mm target clearance alone still left 43 pairs.

Increasing solver settling cannot move a fully constrained panel out of a leg.
`fit_sewn_envelope.py` instead fits the genuine input sewn panel faces outside
the complete animated horse surface at each of the 32 phases. It moves only
vertices of intersecting fully sewn faces in small outward/upward increments,
with a 120 mm shift limit and a 20 mm subdivision/thickness margin. The
independent anatomical leg audit now reports zero input sewing contacts.

This is an attachment-fit correction before physics. It does not authorize
post-bake collision pushout or waive the rendered-surface contact review.
Unsewn lower armor still uses native collision physics. The full bake, seam
closure, rendered-surface checks and visual review remain separate requirements.
Preserve failed caches and receipts; do not treat input clearance alone as a
completed action. Other equipment and stronger gaits need their own checks.

A four-cut trial had 8 rendered contacts and 82.12 mm rear seam drift. It was
also rejected. Restore two cuts (the earlier review density), retain the face
envelope fit, and test higher heavy-armor damping/air drag. Those changes apply
to barding only; the accepted flexible cape/plume settings remain separate.

The stable two-cut bake passed the seam limit but still had 94 Catmull-Clark
render contacts (70 with SIMPLE subdivision). A deeper check found the base
render itself intersected upper rear sewn panels: Blender's dynamic quad split
differed from the input polygon BVH split. Actual horse coordinates matched the
capture exactly; native sewn targets matched within 0.0001 mm. This corrected the
earlier provisional hypothesis that smoothing alone caused every intersection.

The current recipe explicitly triangulates fully sewn panels before fitting and
physics, then uses SIMPLE subdivision on the physical metal surface. Original
smooth normals remain; no post-bake vertex displacement is applied. UV array
lengths can change for the recorded triangulation/refinement; compare UV-domain
bounds and per-material areas as well as effective shader hashes. Numeric zero
counts still require final rendered-surface and multi-angle visual checks.

The explicit sewn triangles reduced the remaining finished contacts to 8 at
phases 5 and 8. The native collision-tested surface is the inner armor shell;
its 4 mm render thickness must extend outward (`offset=1`) rather than inward.
With explicit triangles, SIMPLE subdivision and outward thickness, all 33
finished front/rear armor samples have zero selected horse-leg intersections
(4,482 anatomical vertices, 7,838 triangles). Raw seams are 23.96/25.63 mm and
are closed with the unchanged half-cosine method, below the 60 mm limit.
The saved connected rider animation passes the original anatomical guard and
matches captured world bone matrices within 2.99e-6. All 38 visible meshes match
R52 effective materials, static geometry and UV coverage under the documented
armor triangulation/refinement exception. These checks do not replace visual
review or approve other loadouts, physics actions, export or deployment.
