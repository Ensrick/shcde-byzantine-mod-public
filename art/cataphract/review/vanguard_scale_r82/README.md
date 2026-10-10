# R82 — Vanguard scale-outfit Cataphract variant

**PROPOSED static variant; no animation transfer, export or installation.**
Author: "Looks good, what's the next thing we need to do? Before I forget, I wanted to do a variant where he wars the scale armor that the Vanguard has, if you could get that full model."

The receiving model is the exact R81 static pose with the approved shield elbow. The equipped shield arrangement was accepted in the latest author reply; its recorded hidden handle offset is retained, not represented as measured positive grip contact. Original lamellar outfit remains intact in its source and is hidden only in this separate candidate.

Eight current Vanguard outfit meshes are reused: the original scale coat/skirt, both leather scale shoulder/upper-arm pieces, both padded forearm sleeves, closed brown torso lining, trousers and boots. All come from the approved complete R136 receiving scene, including prepared R125 steel and R134 team shaders. The Cataphract keeps its own helmet, original gloved fists, weapon, shield, horse armor/tack and source opening cloak/plume. No original body coordinates, skin weights, joints, materials or equipment transforms change.

The native body deformation bind frames agree between the rigs. The Vanguard's private right-arm twist group on the new sleeve is mapped to the receiving native lowerarm_r (96 donor vertices); no finger or Cataphract weights are edited. This local binding is a static fitting choice, requiring complete-action inspection later. The source scale garment already has pelvis/spine/thigh weighting. No new cloth/physics or all-motion collision claim is made.

The donor export stores neutral sleeve palettes. The existing R125 tint control on imported materials gets a red sample, retaining its .94 mask strength, original texture detail and .80 R134 region brightness. `sleeves_blue.png` is an outfit-only blue palette diagnostic; other source-red model elements stay red in that diagnostic. All team regions are assigned on the 3D materials. No sprite masking or image-generation edits were used.

`source_probe.json` pins both complete sources and actual mesh/bind inventories. `scene_receipt.json` pins the saved variant and protected source data. `saved_checks.json` verifies reopened original mesh/material/pose/object states, new rig bindings and packed textures. These are static preservation checks, not full equipped surface/containment or motion certification. `render_receipt.json` pins six actual Cycles images using sprite lighting. `outfit_review.jpg` shows four close angles, and `outfit_comparison.jpg` compares whole mounted models at the same camera and phase.

Armor attribution: [Fantasy scaled armor by nordwar](https://sketchfab.com/3d-models/fantasy-scaled-armor-c592ef6e41b346bca2e7de9109388276), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Original color, metallic, roughness and normal maps are retained; the existing Vanguard fit and steel shader are reused. The archived source/license metadata and full original DAE remain under `art/fire_siphoner/_source/fantasy_scaled_armor`; existing project CREDITS.md includes the attribution. The underlying body/trousers/boots are the existing Quaternius CC0 source. All other Cataphract source attributions remain applicable.

## Reproduce and continue

Headless, one owned Blender job at a time, from the repository root:

```powershell
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/cataphract/review/vanguard_scale_r82/probe.py -Tag cat_r82_probe
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/cataphract/review/vanguard_scale_r82/build.py -Tag cat_r82_build
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/cataphract/review/vanguard_scale_r82/render.py -Tag cat_r82_render
py -3 art/cataphract/review/vanguard_scale_r82/compose.py
```

`palette.py` applies that same red-sample recipe to an already saved neutral fitting candidate; the original neutral checkpoint is preserved locally. After appearance review, carry the approved arm calibration and selected outfit into complete current idles/movement/combat/deaths, preserving their motion and cloth and checking the new seated skirt/cuffs. Restore the triangular shield catalog before final export. Runtime appearance-axis/frequency and sprite banks remain unimplemented; no stats or existing variant rules change here.

Failed helper evidence: initial probe had a print-only NameError after writing the inventory; rerun completed. Initial builder let Blender replace its requested-name list with objects; a copied list corrected that before any candidate save. First saved-state check compared JSON lists to Python tuples; canonical JSON normalization retains the exact state guard. Scripts/logs and first saved checkpoint are preserved under `_work`. No game or desktop operation took place.

The private-index commit guard refused four author-local absolute source paths before any commit. Those exact metadata files remain under `_work`; source fields and their producers now use repository-relative paths. Source/candidate hashes, measurements, scene and media bytes are unchanged.
