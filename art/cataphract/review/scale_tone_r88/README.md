# Full scale armor tone R88

Author2026-10-10: match the scale armor color/tone more closely to the lamellar and helmet. Source: preserved R87 full scale scene (hash in scene_receipt.json), same seated original helmet and original full scale body. This is a material-only proposal; helmet fitting review remains separate and pending.

The torso and original boots get isolated copies of their existing PBR materials. Original metallic maps blend a desaturated (saturation0.12), darker (linear value0.62) base into metal regions only; zero-metal leather retains the original color. Metal roughness is mapped into0.35–0.58 through that same metallic mask. Packed albedo/normal/metallic/roughness image pixels and normal wiring remain intact; no painted sprite masks or new noise. Existing wear, engravings and leather seams retained.

All geometry including helmet/plume shape keys, fists, UVs/weights, rig/pose, attachments and original materials/textures are verified unchanged in the reopened native. Five new native views cover matched close front/side/rear, whole mount and full rider body/boots. Review sheets use exact R87 reference pixels under identical lighting. Numeric preservation alone does not establish a successful visual tone match.

Reproduce headlessly from repository root:

```powershell
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/cataphract/review/scale_tone_r88/build_render.py -Tag cat_r88_scale_tone -TimeoutSec 600
py -3 art/cataphract/review/scale_tone_r88/compose.py
```

PROPOSED static author review; no motion/cloth changes, production source replacement, sprites/export or installation. Original donor attribution remains in full_scale_r83/README.md and CREDITS.md. Original files are preserved.
