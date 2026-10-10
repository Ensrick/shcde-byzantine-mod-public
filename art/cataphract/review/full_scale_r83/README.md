# Complete original scale armor R83

Author correction, 2026-10-10: “I said the FULL scale model, not a copy of the Vanguard's variant.” R82 is rejected for that specification. Its native scene, recipes, receipts and previews remain preserved; no R82 armor approval is inferred from the earlier shield approval.

The original asset is **Fantasy scaled armor by nordwar**, [source](https://sketchfab.com/3d-models/fantasy-scaled-armor-c592ef6e41b346bca2e7de9109388276), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Original archived metadata is `art/fire_siphoner/_source/fantasy_scaled_armor/sketchfab_metadata.json`. Attribution applies to this modified fitting too. Its full source DAE SHA-256 is `06536b6e720813767393fde84b096718cf3a69cfd976cb71126e0d7bc128dc5f`.

`_work/Nordwar_Full_Original_Scale_Armor.blend` is the **entire original set**, preserving Torso (5,994 vertices / 149 components), boots (5,686 / 197), and Helm (1,935 / 48). All 13,615 vertices, 18,285 faces and 394 components are retained. This includes the coat/skirt and trousers, shoulder and arm armor, gloves, greaves, boots and original helmet. Original color, metallic, roughness and normal maps are packed. Unit scale, orientation and PBR wiring are normalized; no geometry was trimmed or copied from the Vanguard. Original-front/back/side/three-quarter images show this actual set, without a body inside it.

`_work/Cataphract_Full_Original_Scale_R83_Static.blend` is a separate **mounted fitting prototype** receiving the exact R81 approved static Cataphract pose. The complete source topology and UVs remain one-to-one. Native bind-space body references guide torso, limb and helmet fitting; new weights follow the current shared skeleton. Original open donor gloves remain in the mesh but are hidden by a recorded mask in this mounted review, using the approved Cataphract gripping fists instead. This explicit grip substitution does not trim the original source file or change existing fingers/joints. No original Cataphract geometry/materials/weights/pose is overwritten; superseded outfit/helmet/plume visibility changes only in this separate candidate.

The mounted candidate is a static appearance review. The inherited cloak opening sample is retained, not re-solved around the changed coat; motion, garment containment, skirt behavior, all action/loadout combinations and team tint adaptation require further review. It has no exported sprites, runtime appearance wiring, installation or in-game acceptance.

## Reproduce

Use headless Blender 4.4 from the repository root, one owned job at a time:

```powershell
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/cataphract/review/full_scale_r83/original.py -Tag cat_r83_original -TimeoutSec 300
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/cataphract/review/full_scale_r83/probe.py -Tag cat_r83_anatomy -TimeoutSec 300
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/cataphract/review/full_scale_r83/build.py -Tag cat_r83_fit -TimeoutSec 300
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/cataphract/review/full_scale_r83/render.py -Tag cat_r83_native_review -TimeoutSec 300
py -3 art/cataphract/review/full_scale_r83/compose.py
```

Native files remain local/ignored; committed recipes, source hashes, packed-image provenance, topology checks and native review images make the fit reproducible. `saved_checks.json` checks the reopened candidate and every original actor mesh/material/rig state, plus exact source armor edges/faces/UVs/materials. Preservation checks do not certify animation or human anatomy. Author verdict is pending.

## Preserved failed trials and process correction

The first prototype mistakenly multiplied already scaled local vertex coordinates by 100, ignoring the DAE object's axis/unit transform. It saved an implausibly large local trial, never rendered or deployed. The exact failed recipe, receipt and native file remain under `_work`; log `cat_r83_fit` remains in `art/varangian/_scratch/logs`. Source and candidate bounds now have explicit physical-range guards before save. A second attempt correctly used object transforms but encountered a stale matrix immediately after library linking; its source-range guard rejected it before save (`cat_r83_fit_units_fixed`). The final recipe uses the captured original source matrix from `original_receipt.json`, including its axis conversion, rather than relying on deferred dependency evaluation. Neither gate was weakened. Both original source files remain untouched.

The initial saved renderer's comparison treated Blender's duplicate image datablock names as texture identity and rejected the library re-import before rendering (`cat_r83_native_review`). Its exact recipe remains under `_work`. The corrected check first compares actual packed texture bytes and color-space settings, then compares exact shader nodes/defaults/links with the verified image IDs aligned temporarily on the disposable source copy. Actor preservation hashes are unchanged, and no texture/material differences are waived.
