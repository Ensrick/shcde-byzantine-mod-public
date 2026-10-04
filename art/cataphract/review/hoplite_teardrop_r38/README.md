# R38 — additional Hoplite designs on the cavalry teardrop

**Author verdict, 2026-10-04:** crescent/star accepted. Plain and scalloped star rejected for this cavalry shield. Flower/border accepted in principle only with white paint; R39 replaces its gold paint. This four-option review is historical, not the current spawn catalog. Use `../white_flower_r39/README.md` and `../../shields/teardrop_review_catalog.json` for current choices. Rerunning this historical round's compose script preserves the later catalog's exclusions and writes its old eleven-option list here as `historical_review_catalog.json` instead.

Author accepted the seven R37 designs and requests this shield shape also have the other Hoplite designs. Add flower/border, crescent/star, scalloped eight-point star and a plain option. Existing Chi Rho, B cross and disc cross already cover the other Hoplite motifs; all seven R37 designs remain available.

Source: the R37 Chi Rho mounted candidate, which already includes the accepted R35 carry, corrected fist, R33 neck/helmet finish and R36 deeper team colors. Do not import a rider from a Hoplite or old Cataphract pattern scene.

## Artwork and model

Reuse the approved Hoplite's locally authored vector recipes from `patterns_round1/prepare.py` and `star_pattern_round2/prepare.py`. Record their hashes in `artwork_receipt.json`. Original Hoplite SVG/PNG/model files and source photos stay unchanged. No source photos are packed into this model.

Adapt border contours by intersecting their original normalized radial directions with the measured teardrop hull. Scale central symbols uniformly by 0.64 and place them at the upper-middle of the tapered face; do not stretch the symbols to fill the lower tip. Retain source palette and outlines, including the lighter blue-gray faceted star and its gold scallops. The scalloped design retains a darker team-colored border band.

`artwork/` contains editable new SVGs and textures rasterized from those vectors. Painting is a 3D material on the existing face mesh, with an additional planar `R38_ArtworkUV`; original UV layers, surface geometry, normals and existing materials remain unchanged. Preserve source leather-grain/normal/roughness branches. Fixed paint is non-team and alpha keyed; the board remains team-colored at R36 depth. The plain option hides only the paint overlay.

The isolated `art/cataphract/shields/team_mask.py` adapter preserves transparent paint areas in the identity render: black marks fixed paint, red marks exposed team field. This is a rendered 3D mask, not manual sprite masking. Future atlas jobs must use the adapter; do not let an opaque material replacement black out the whole board. No shared sprite/runtime recipe changes in this review.

## Review/checks

`new_designs.png` shows the four added options. `new_designs_mounted.png` shows them on the current rider. Individual red/blue proofs and alpha-preserving team-mask images are in this folder. The renderer is Cycles with production hoplite-b lighting, fixed cameras and current static carry.

`manifest.json` records source/candidate/render hashes and before-save preservation checks. `verified.json` reloads the four assemblies, checks protected meshes/rigs/equipment, original materials/UVs and packed alpha artwork, and produces blue-team proofs. Static visual review and complete-action/game acceptance are separate; no sprites or game deployment here.

`team_pixel_checks.json` compares opaque model-rendered mask regions in matching red/blue proofs. Exposed team regions change by roughly 21–22 RGB levels on average; fixed symbols/rims change by less than 0.001. This checks this static camera, not every action or future atlas pipeline. The combined review catalog contains eleven options: seven accepted R37 designs and these four awaiting author review.

## Reproduce, headless

```powershell
& art/varangian/gear/run_blender.ps1 -Script art/cataphract/candidates/hoplite_teardrop_r38/probe.py -Tag cat_hoplite_patterns_r38_probe
python art/cataphract/candidates/hoplite_teardrop_r38/prepare.py
& art/varangian/gear/run_blender.ps1 -Script art/cataphract/candidates/hoplite_teardrop_r38/build.py -Tag cat_hoplite_patterns_r38
& art/varangian/gear/run_blender.ps1 -Script art/cataphract/candidates/hoplite_teardrop_r38/verify.py -Tag cat_hoplite_patterns_r38_verify
python art/cataphract/candidates/hoplite_teardrop_r38/compose.py
```

Blender 4.4, Python/Pillow, from repository root. Do not execute the original Hoplite preparation files: R38 extracts their pure geometry functions to avoid modifying their outputs. Ignored `_work/<pattern>.blend` files are full mounted assemblies; hashes are recorded. Review catalog combines R37 and R38 without changing production's older catalog.
