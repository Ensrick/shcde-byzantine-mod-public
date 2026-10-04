# Mameluke R12 — helmet fit and darker skin

Author direction: adjust the nasal guard, make the helmet slightly bigger and
use a slightly darker skin tone. Source: frozen R11 scene/hash in the manifest.
This is a static review candidate; no actions, sprite export or game deployment.

Uniformly enlarge the helmet 6% relative to R11 around the anatomical brow/seat
anchor. Original crown proportions and decorative features remain. R11 was 88%
of the imported source scale; R12 is 93.28%. Protect the current head, beard,
body pose, sword rotation, other gear and other units.

`probe.py` identifies two separate connected front components: the main nasal
plate/strip (474 vertices) and its 138-vertex bar/hardware. Inspect the red
identification proof in `review/selection_front.png` and `selection_side.png`
before using that selection. The region contains 612 vertices; an empty or
unexpected region fails instead of counting as a pass.

After the uniform rigid enlargement, only the nasal region gets a forward
clearance bend in the anatomical head frame. A ray-cast profile of the actual
face supplies the nose envelope; clearance is blended toward the fixed top
anchor. Crown/mail coordinates and all UVs are unchanged by that local bend.
The manifest records the profile, maximum movement and before/after nasal-to-
head triangle overlaps. These are static diagnostic checks, not animation proof.

Skin uses the original Quaternius texture with a linear RGB multiply of
0.72/0.68/0.65, preserving facial detail and warming the darker tone slightly.
Only the copied head material changes; eyes, brows, beard and coif stay intact.

Before and after saving/reopening: verify all original mesh geometry/UVs/weights,
world transforms, both rig poses and unrelated material bindings. Check uniform
scale singular values and zero nasal/head triangle overlaps. Inspect actual
front/side/rear/quarter Cycles renders under the same sprite lighting.

```powershell
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/mameluke/design_r12/probe.py -Tag mameluke_r12_nasal_selection
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/mameluke/design_r12/build_review.py -Tag mameluke_r12_helmet_skin
python art/mameluke/design_r12/compose.py
python art/mameluke/design_r12/backup.py
```

Saved scene, source scene, recipes, numerical/appearance receipts and review
images are retained in the CRC-verified Downloads archive. Pending author review;
inherited hand repair and final shield/donor armor fitting remain separate tasks.

Process refinement: use disconnected components plus verified anatomical bounds
to label a nasal region, tied to a frozen source hash; do not widen the whole
helmet to clear a nose. Identify the guard from front and side before moving it.
Zero static triangle overlaps does not certify fit through head-turn animation.
For matched before/after renders, `render_review.py` explicitly loads the old
skin material from the source scene: Blender discards unused material datablocks
on save. This fixes comparison setup without altering the saved candidate.
