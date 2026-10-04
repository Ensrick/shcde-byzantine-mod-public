# Mameluke R18 — yellow and white textile accents

Author: “Maybe we can inject more colors into it, yellow, and white?”

Frozen source: R17 saved scene/hash in `manifest.json`. Copy only the active
torso cloth material. Preserve the exact geometric textile, weave detail,
roughness image, quilt/yarn normal, 3D fabric selection, gold/metal shading,
UVs, body/hand geometry, weights, rig rest/poses and equipment transforms.
No new image generation or bitmap painting is needed: this is a 3D shader edit
using the original textile's actual white and yellow ornament color classes.

Smooth RGB ratios select white thread and yellow thread without recoloring
the red ground. Ground remains the existing `SHCDE_Team_Color` shading.
Warm ivory is linear RGBA (.72, .68, .58, 1), muted yellow (.52, .33, .07, 1).
The R17 fine-weave factor multiplies both, so they retain fabric grain; they
use the same matte nonmetal cloth BSDF and roughness/bump. R18 changes only
the cloth Base Color connection and adds the accent/mask nodes.

Original textile samples (excluding footer) show nonzero >.5 coverage:
14.25% white and 2.09% yellow. These are input texture proportions, not a
measurement of visible cloth pixels. Actual Cycles red/blue review determines
readability. `Verified team cloth mask R18` excludes both fixed-color accents
from `Verified padded fabric mask R17` for later team-color export; never
mask the complete combined material, which also contains armor and gold.

## New shield correction — not satisfied yet

Author also rejects the current wooden shield and its hold: use the downloaded
Seljuk/Turk shield. Do not infer approval from R16's previous source transfer.
Local name, archive-entry and art-ledger searches identify the Seljuk eagle
**helmet**, but no positively identified Seljuk shield. Known shield assets
are the S2 wooden Viking shield (current/rejected), S1 medieval shield set,
S3 Viking shield, and kite/European pack shields. The archive named Blend.zip
is S3's Viking `Shield.blend`, not identified as Seljuk.
Author asked for filename/download-link clarification, pending. Replacement
and grip correction require identifying the correct mesh and its actual rear
handle/straps, then fitting to a measured original palm channel without
warping fingers. Do not call the existing hold approved or solved.

The rejected shield is hidden only in the **unsaved cloth review**. The saved
scene deliberately remains R17 equipment until the correct asset is identified.
This material pass does not claim to fix the shield or grip. Keep the request
tracked in the design brief and contract; finish it once the asset is resolved.

## Reproduce

```powershell
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/mameluke/design_r18/build.py -Tag mameluke_r18_build
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/mameluke/design_r18/verify.py -Tag mameluke_r18_check
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/mameluke/design_r18/render.py -Tag mameluke_r18_review
python art/mameluke/design_r18/compose.py
python art/mameluke/design_r18/backup.py
```

Headless Blender only. Independent source/candidate reopening compares geometry,
UVs, skinning, poses/rest bones, visibility, transforms, unrelated material nodes
and every inherited internal material link except the allowed cloth Base Color
connection. Numerical preservation is not author approval. Static material
review only; no animations, sprite packing, game launch or deployment.
