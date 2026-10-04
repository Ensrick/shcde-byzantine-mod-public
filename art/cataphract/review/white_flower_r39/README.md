# R39 — white flower and approved crescent

**Accepted 2026-10-04:** author says "Great, we'll use those" and requests the round shield too. White flower and crescent appearances accepted; all nine selected teardrop designs remain available. See R40 for the round alternatives. Complete-action and in-game acceptance remain separate.

2026-10-04 author verdict: reject R38 scalloped star and plain; accept crescent/star; use flower/border in white. These decisions apply to this Cataphract teardrop catalog, not to the original Hoplite designs. Historical R38 files remain for provenance only.

Only the R38 flower's fixed paint color changes to warm white `#ecebdc`, matching the crescent/star's paint. Flower outlines stay dark. Its border becomes white too. Shapes, scale, transparent alpha, UVs, native grain, normals, roughness, shield carry, rider/horse geometry and deeper team field remain unchanged.

The saved candidate is a full mounted assembly from the R38 flower scene. `manifest.json` records exact mesh/UV/weight/normal preservation, rig/equipment states and unaffected material checks after reloading. The source paint material is unchanged in memory before saving; its now-unused copy is removed by Blender on reload, so the reload comparison excludes only that replaced material. Actual production-lit Cycles renders show red/blue team fields and a model-generated alpha-preserving identity mask. `review.png` shows both remaining Hoplite options, `comparison.png` shows the exact before/after camera. White flower appearance accepted 2026-10-04. No atlas export or installation.

From repository root, with Blender 4.4 and Python/Pillow/numpy:

```powershell
python art/cataphract/candidates/white_flower_r39/prepare.py
& art/varangian/gear/run_blender.ps1 -Script art/cataphract/candidates/white_flower_r39/build.py -Tag cat_white_flower_r39 -TimeoutSec 600
python art/cataphract/candidates/white_flower_r39/compose.py
```

Preparation extracts only pure geometry functions from existing vector recipes; it does not execute their generation scripts or overwrite prior review files. Future sprite exports must use `art/cataphract/shields/team_mask.py` to preserve paint transparency. The current review catalog has nine options: seven R37 designs, accepted crescent/star, and accepted white flower. Rejected star and blank must not enter spawn bags.
