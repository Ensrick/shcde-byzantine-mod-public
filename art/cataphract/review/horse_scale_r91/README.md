# Matching scale horse armor R91

Author2026-10-10: “Can you make the horse have scale mail matching the armor instead of lamellar too? I want the scale mail variant to have matching horse armor.” R90 shown cape/clasp restoration is separately3D-APPROVED (“Much better, that's fixed”), exact verdict/hash at ../cape_restore_r90/author_approval.json. That approval is not transferred to unrelated appearances/actions.

This isolated static variant replaces only the five active horse metal-material assignments: front quarters, hindquarters, throat/neck, joined head armor and upper-tail closure. The body shape, saddle gap, front opening, tail parting, ear/eye openings and existing leather edging remain identical. All meshes, weights, UVs, shape/cloth caches, riders/fists/poses/rigs/attachments, approved cape/clasp, saddle blanket/harness team materials and original shaders are preserved. The original lamellar outfit scene remains untouched.

The four PBR maps are identical-coordinate untouched crops of the original human-authored Nordwar fantasy scale-armor maps already used by the rider (albedo, metallic, roughness, normal). Source hashes and crop bounds are in texture_receipt.json. No generated/repainted plates or invented armor motif. The cropped roughly four-scale/two-row tile retains worn finish and scalloped plate edges. Its scale is measured by129 sample points in both directions, mapped barycentrically through the current evaluated rider torso's original UV triangles:156.97mm wide by53.51mm high. Original horse UVs and their existing metric repeat calibration are reused, adjusted by the old/new physical tile ratio. This is a constant shader scale over each existing curved UV patch, not a claim of perfectly uniform millimeter density everywhere.

Three separate horse body/neck/head shaders clone the exact R88 rider steel graph (metal-only saturation0.12,value0.62,worn roughness0.35–0.58), replace only correlated image/vector inputs, and use the existing horse UV map for normal evaluation. Original shaders and packed images remain intact. Cloth/shell geometry and native collision output do not change; no new cloth simulation or action replacement.

Reproduce from repository root, headlessly:

```powershell
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/cataphract/review/horse_scale_r91/build.py -Tag cat_r91_matching_scale_build -TimeoutSec 300
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/cataphract/review/horse_scale_r91/render.py -Tag cat_r91_matching_scale_review -TimeoutSec 600
py -3 art/cataphract/review/horse_scale_r91/compose.py
```

First verify the four cropped maps against texture_receipt.json. They can be reproduced by cropping each listed original image at crop_pixels_top_left, without resizing or retouching. Native build/receipt guard source hashes. Reopened checks compare all original geometry/UVs/shape keys/weights, material graphs, rigs and object states; only the five material slots are allowed to differ. Fixed native Cycles before/after and front/side/rear/detail images are reviewed separately from those numerical checks.

3D-APPROVED shown static matching scale-barding appearance,2026-10-10: author “Excellent, we'll need to preview that with walking and galloping animations, etc.” Exact source/hash and limited scope are recorded in `author_approval.json`. Full-action appearance combinations, gold/variant selection/runtime wiring, sprites/export/game remain open. No desktop/game operations.
