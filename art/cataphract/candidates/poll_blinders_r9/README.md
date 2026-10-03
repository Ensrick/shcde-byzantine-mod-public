# Cataphract eye blinders and fitted ear openings R9

The author requested blinders over the horse's eyes, ear holes and more armor
between the ears. This is a static 3D review candidate based on R8, not a sprite
export. The R8 source hash and allowed/protected changes are in `contract.json`.
The author has not yet approved the result.

## Geometry and attachment

The human-authored Kenchoo horse is the actual fitting surface. Its `Head` frame
defines axial Y, transverse X and outward Z. `probe.py` records the source head
component and `Ear1` through `Ear4` groups. The `Ear4` tip regions are reliable
ear landmarks; `Ear1` weights extend into the skull, so treating that whole
group as a hole would remove unrelated forehead coverage.

The new cap uses 41 axial rows and 73 angular samples from Head-local Y -125mm
to +64.0625mm. The fitted backing excludes elevated ear triangles instead of
letting a generic Shrinkwrap pull the armor up onto ear tips. Two smooth oval
holes are centered at Y -57mm, polar angle +/-0.86 radians, with axial radius
47mm and angular radius 0.51 radians. Extending the cap behind those openings
closes the earlier rear gap and keeps both holes separate from the outer rim.

The original R8 lower face guard is retained in a new combined mesh. The cap
uses the exact 73 source seam positions and their bone weights; the seam is
welded before the shared Simple subdivision and 5mm Solidify shell. This avoids
two coincident sheets at the forehead. The cap is otherwise rigidly Head-bound,
leaving the actual ears exposed. R8 neck armor stays byte-for-byte unchanged.
Its evaluated surface guides the cap's outer clearance, with a smooth raised
side skirt around the neck's thin edge. This only fits the saved rest pose.

The curved left/right blinders use the actual eye centers and the same Head
binding. Their lateral cover is intentional, with a small forward opening;
each backing has 19 by 41 samples and a 3.5mm Solidify shell. Side fitting rays
keep the curved rims 12mm outside the actual horse surface. All new pieces
reuse the existing lamellar shader and its physical UV plate scale. No texture,
original mesh, shader, rider joint, fist, saddle or team blanket edits are made.
Existing horse and Nordwar provenance/licences remain those documented for R4/R8.
No newly downloaded asset or generated bitmap is included.

## Reproduce

Run these sequentially from the repository root, using Blender 4.4 and Python
with Pillow. The runner uses hidden background Blender, two threads and
BelowNormal priority. Saved scenes and individual frames are locally retained
under ignored `_work/` and `frames/`; obtain the source scene from this checkout.

```powershell
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend art/cataphract/review/head_coverage_r8/_work/cataphract_poll_cheek_throat_r8.blend -Script art/cataphract/candidates/poll_blinders_r9/build.py -Tag cat_poll_r9_build
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend art/cataphract/review/poll_blinders_r9/_work/cataphract_poll_blinders_r9.blend -Script art/cataphract/candidates/poll_blinders_r9/verify.py -Tag cat_poll_r9_verify
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend art/cataphract/review/poll_blinders_r9/_work/cataphract_poll_blinders_r9.blend -Script art/cataphract/candidates/poll_blinders_r9/render.py -Tag cat_poll_r9_render
python art/cataphract/candidates/poll_blinders_r9/compose.py
```

## Verified scope and limits

Fresh saved-scene checks preserve 64 source meshes, source rigs/materials and
assignments. All 28 unchanged visible meshes, including R8 neck armor, have zero
evaluated coordinate drift. The approved R7 body gap remains 241.040mm. The
combined head has five boundary loops: its outline, two ear holes and two eye
openings; 3,994 used evaluated vertices fill the central poll region.

New armor has no triangle intersections with the horse, eyeballs, neck armor,
front/hind barding, saddle blanket or rider torso in this saved rest. The three
new pieces also do not intersect each other. Five lateral rays per eye hit the
appropriate blinder. Five rays per eye at approximately 24 degrees forward of
the lateral axis clear the forward opening. This is a small aperture check,
not proof of a complete field of vision. More forward rays can encounter the
preserved face guard. The hole and contact checks do not replace author review.

Matched front, side, three-quarter and overhead close-ups plus a complete
mounted view are rendered using production `hoplite-b` lights. Head/ear motion,
all gaits, combat, deaths, inherited saddle/neck and rider contacts, the cloak
collider and cloth rebake remain unvalidated. No game launch or installation.

## Repeatable lessons

The first cap apertures touched the ear roots and opened into its rear edge.
Actual ear landmarks, a wider footprint and a cap extending behind the holes
fixed those static defects. Joining the identical source seam removed duplicate
head sheets. Directly tapering blinder rims inward intersected the cheek; fitting
those rims to the actual side surface corrected it. Keep required anatomical
selections nonempty, check the saved evaluated result, and compare protected
parts against the actively visible source rather than viewport-disabled copies.
