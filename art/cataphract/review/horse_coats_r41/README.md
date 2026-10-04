# R41 — Cataphract horse-color comparison

Author review, 2026-10-04: Bay, IronGrey, Chestnut, Palomino and White accepted. Black looked too grey. The shared darker-Black correction for both mounted units is reviewed separately in `art/horse/kenchoo_coats/darker_black_r42/README.md`; retain these R41 images as the before reference.

Author accepted the R40 round shields and requests different horse colors (2026-10-04). Use the accepted R40 white-flower round-shield assembly, which already contains the corrected R35/R36 rider. Keep shield, steel armor, mace, rider, horse geometry, rigs, poses, barding and camera fixed. Reuse the shared horse material selector, never the older Cataphract outfit or Border Rider rig.

Preview the existing Bay, Black, IronGrey and Chestnut textures plus Palomino/White from the shared horse's R49 work. Those extra coats were accepted on the shown Border Rider; their appearance on this armored Cataphract awaits review. This does not change the existing four-coat runtime or 56-card Cataphract distribution. The coat name is an independent appearance choice, separate from shield, mace/lance and steel/gold armor. Exclude the actual Hoplite shield shape, not the accepted Hoplite-derived motifs painted on Cataphract shapes.

`build.py` starts each coat from the same frozen scene and source horse material. The old four use the existing albedo helper unchanged; new coats use R49's native shaders and semantic hair/muzzle/hoof attributes. No generated detail, sprite masking or image paint-over. Normal/specular/roughness/metallic branches, eye objects, geometry/UVs/weights/normals, rig poses and all other equipment remain exact. Saved candidates are reloaded for verification. All unaffected live materials must still exist and match. Blender may discard unused historical materials and the replaced body material when saving a second generation of a scene; verify original zero-user status before permitting that cleanup, and record those names in the receipt. Do not treat a missing live material as an acceptable orphan.

All six candidates render through Cycles with hoplite-b production lighting at the same frame, quarter and side cameras. Review images and scenes stay local/ignored in accordance with `art/horse/kenchoo_coats/README.md` source handling. `manifest.json` records source/input hashes, candidate hashes and actual check coverage. Numerical preservation does not certify complete animations or deployment.

```powershell
& art/varangian/gear/run_blender.ps1 -Script art/cataphract/candidates/horse_coats_r41/build.py -Tag cat_horse_coats_r41 -TimeoutSec 1200
python art/cataphract/candidates/horse_coats_r41/compose.py
```

Two sheets: `six_coats_quarter.jpg`, `six_coats_side.jpg`. Most of the coat is covered by barding; inspect the exposed face and lower legs. Keep the current shared horse's texture/shading, source hair conventions and material parameters unchanged during this first comparison.
