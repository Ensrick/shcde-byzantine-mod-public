# Mameluke R14 — lower helmet and darker skin

Author: "Great, darker skin, and lower the helmet a bit more."
R13's outward nasal bend is accepted for this static view; do not rebuild it.
Use the frozen R13 scene/hash recorded in the manifest.

Copy its helmet object with the identical shared mesh, UVs and materials and
translate it 8 mm down the actual anatomical head axis. Retain its current
uniform size, crown proportions, complete nasal bend and rigid attachment.
Original head/finger/rig poses, beard, sword and all other equipment stay fixed.

Copy only the head's skin material. Update its existing original-texture tint
from linear RGB 0.72/0.68/0.65 to 0.46/0.40/0.36. This is a source-relative
replacement value, not another stacked tint. The original face atlas, UVs,
normal eye/brow textures and black beard remain unchanged.

Verify saved-scene geometry/UVs/weights, original transforms, both rig poses
and unrelated material bindings. The new helmet still shares the R13 mesh.
Recheck the complete nasal region against the face and signed front clearance
at the nose; require zero selected intersections and at least 6 mm sampled
clearance. Whole helmet/eye triangle overlap cannot increase from the source.
These are static checks requiring actual front/side/rear/quarter appearance
review; they do not establish head-turn or full-action fit.

Review cameras use Cycles and the sprite lighting. Before/after images use
identical cameras/lights; only helmet visibility/seat and copied skin tint vary.
The candidate is saved before setting up diagnostic review cameras. Exact
parameters/checks and saved-scene/media hashes are retained in the manifest
and review receipt. Source/candidate/recipes/reviews are in the Downloads zip.

```powershell
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/mameluke/design_r14/build_review.py -Tag mameluke_r14_lower_darker_checked
python art/mameluke/design_r14/compose.py
python art/mameluke/design_r14/backup.py
```

New look pending author review. No animations, sprites or game deployment;
other hand/shield/donor equipment work remains separately pending.
