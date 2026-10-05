# Mameluke R26 — smaller helmet and clear sash

Author's added requests: make the helmet 10% smaller and remove the belt/buckle
showing through the waist sash. Builds on R25's narrower/taller team-colored
wrap, reviewed together against the R24 ivory-wrap checkpoint.

## Actual part identification

Rider waist belt components are already masked, including their buckle;
`build.py` checks their original keep-group membership. The visible narrow
vertical piece is the top of `Byzantine_Mail_Front_Slit_Liner`, not the belt.
`belt_proof.py` identifies the actual 24-vertex mesh in red without saving.
`mail_identification.png` shows that exact protruding strip. Only its upper
9 vertices, rows 5–7 covered by the sash, are excluded through a new Mask group.
Original coordinates, UVs, normals, skin weights and visible lower mail remain.
Do not remove unrelated armor or label the liner as an unmasked buckle.

## Bounded helmet and cloth edits

`Mameluke_Lower_Helmet_R14` gets an independent mesh copy, avoiding edits to
historical helmets sharing its mesh. It shrinks uniformly to 90% around the
head-local rim seat (0,0,0.140 m), preserving the proportions, original object
transform, gold/materials and nasal shape. The 52,992-vertex existing cloth wrap
is refitted radially to the smaller crown, preserving its R25 height (90 mm),
22 mm fullness, original folded surface and exact shared sash material.
Every old/new crown seating ray succeeds. No head/body/joint edits.

The first uniform shrink introduced 166 nasal/head triangle contacts and was
rejected. `helmet_clearance.py` auditions forward seating from 0 to 15 mm:
2 mm still has 24 contacts, 4 mm is the first zero. The final builder uses 5 mm
including a 1 mm margin, retaining exact uniform proportions. This is an added
mesh seat translation, not a warped nasal guard or a changed head. Reopened
final eye/nasal/wrap checks must pass; do not weaken them to accept the shrink.
The audition now reconstructs the unseated 90% helmet from frozen R25 on every
run, so rerunning it never compounds the existing seat offset.

Final reopened checks pass: 110 unrelated meshes/UVs/skin/normals preserved;
all original topology and UVs, skin weights, 127 object transforms, rig poses
and rests and 87 original shader graphs unchanged. Uniform helmet scale plus
seat matches its recorded equation exactly. Nasal/head, helmet/eyes and both
wrap/head and wrap/eyes triangle crossings are zero. Wrap shares the actual
sash material. Original liner coordinates/normals/skin are retained.

The first rear render exposed scalp through the shrunk metal shell even though
nasal/eye checks passed. `scalp_proof.py` identifies only the covered rear scalp
(158 vertices, anatomical Y>20 mm, Z>60 mm, |X|<115 mm) in red. A scoped Mask
keeps the original head coordinates/normals/skin while concealing that helmet-
covered skin; front face, lateral ears and lower neck stay. This is a visibility
solution, not proof that the full helmet surface clears the unmasked skull.
Always inspect the actual rear view; nasal-only measurements cannot catch this.
The proof disables its own mask only in an unsaved scene so it can be rerun.

Run with `art/varangian/gear/run_blender.ps1`, sequentially:
R25 `build.py`, `verify.py`; R26 `probe.py`, `belt_proof.py`, `build.py`,
`verify.py`, `render.py`. `compose.py` uses bundled Python/Pillow. All saves and
backups remain on D:; actual path/SHA are in manifests/receipts. Reproduction
preserves previous source scenes. R26 backup includes the R25 scene/recipes and
references the verified R24 archive containing the donor/source assets.

Review contains matched helmet and waist before/after, front/side/back,
full mounted view and blue team-color proof. These use actual Cycles production
lighting. Rejected shield is hidden only in unsaved review. Static appearance
awaits author review; full animation fit is not certified. No sprite rendering
or deployment. Donor provenance/license remains as recorded in R24.
