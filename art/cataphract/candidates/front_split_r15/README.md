# Cataphract R15 — actual leather-lined front opening

Author correction: the front horse skirt should sit mostly closed at rest but
part for its legs while galloping. R12 put leather trim over continuous armor;
that did not provide a physical opening. Preserve approved R13 horse contours,
upper tail closure, saddle gap and R11 rider fit. Source is R14's shield-pattern
candidate; this does not mark its appearance author-approved.

`manifest.json` hashes both scene inputs and records changed boundary indices.
This is the **structural/rest candidate**, not a baked heavy-cloth action.

## Bounded edit

- Duplicate 17 original front-center control vertices below row 15 of the
  existing 33 × 129 armor mesh, substitute the negative-side face boundary,
  and move each lower seam edge only 2.5 mm transversely. The 5 mm rest slit is
  deliberately small. The common upper anchor is retained.
- Keep all original per-loop UVs, weights and other controls. Original face
  layout is unchanged except for substituting the duplicated boundary indices.
  New controls inherit their original counterpart's exact horse weights.
- Preserve the old continuous R10 hem and R12 leather strip as hidden reference
  objects. Build two independent hem paths and two leather-lined slit edges.
  The worn brown material is unchanged. No lower face/spring joins the opening.
- Blender rejects Surface Deform binding to the new thick shell at the slit
  termination (`Target has edges with more than two polygons`). Do not suppress
  this failure. New trim binds to a separate **unthickened** native evaluated
  front driver, with actual successful saved binding. The visible thick armor
  retains its native horse modifier stack; this is not yet a cloth display layer.
- Named upper-attachment/free-edge groups identify future cloth regions. No
  Cloth modifier is added and no solver output is claimed. For future physics,
  explicitly connect the visible armor and trims to the same simulated driver,
  preserve independent slit lips, enable verified horse/leg collisions, and
  rebake dependent cloth/colliders for each full action. The existing cached
  cloak colliders are intentionally unchanged and do not certify the new seam.

## Saved rest verification

All 4,240 front controls outside the edited seam are exact. Original UVs and
weights are exact; duplicated seam weights are exact. Raw source topology has
zero edges incident on more than two faces. Center rays at Z .60/.75/.90/1.025 m
confirm an actual front opening beneath the leather. The new trims have zero
tested triangle crossings with the horse, front armor and rider torso.
Unrelated evaluated geometry has zero drift. The lower saddle gap remains
.241039753 m; all original rigs/material fingerprints are preserved.

This is not per-frame collision freedom, heavy-cloth validation or a gallop
demonstration. Inspect the actual rest closeups and full mounted views before
author approval. Further physics/color corrections remain pending; no sprites
or installation.

## Reproduce

Run headless Blender 4.4 from the repository root, one job at a time:

```powershell
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend art/cataphract/review/shield_chevrons_r14/_work/cataphract_shield_chevrons_r14.blend -Script art/cataphract/candidates/front_split_r15/build.py -Tag cat_r15_split_build
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/cataphract/candidates/front_split_r15/verify.py -Tag cat_r15_split_verify
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/cataphract/candidates/front_split_r15/render.py -Tag cat_r15_split_render
python art/cataphract/candidates/front_split_r15/compose.py
```

Local derived `.blend` and individual frames are ignored; tracked recipes and
receipts record hashes. Preserve old source snapshots; do not overwrite shared
runtime recipes while other chats render.
