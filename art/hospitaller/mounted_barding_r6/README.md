# R6: Saddle Layering and Closer Rump Drape

**PROPOSED. Static fitting review, author verdict pending.** Corrects the two
issues in [DESIGN.md](DESIGN.md); not an animation, release or install approval.
R5 remains a protected checkpoint, not a quality benchmark.

## Protected Inputs

Baseline commit: `1603ee4dc3f6cfaac6f49f40a901b26ae4320216`.
Private scratch inputs are never overwritten or committed:

| Logical scratch source | SHA-256 |
|---|---|
| `hospitaller-mounted-barding-r5/templar-e/templar_close_clasped_barding_r5.blend` | `740ea61d224d70ebdc7cb826a4a3eadbb9846a54935079fb51c2b96e12af2a63` |
| `hospitaller-mounted-barding-r5/jerusalem-e/jerusalem_close_clasped_barding_r5.blend` | `337b7980049e87291e894ff746bca1f3c80f5da002bb0066734ad088b43063ac` |

Current candidates: logical scratch root
`hospitaller-mounted-barding-r6/{templar-j,jerusalem-j}/`.
Each contains the candidate Blend, build receipt, fresh-open verification and
eleven Cycles views. Hashes and review-sheet filenames are in `manifest.json`.
No source checkpoint mesh is removed. Copies replace only the visible forepart,
rear cloth/lining and saddle underside. The horse, rider, weapons, dye nodes,
head openings, plain hood, centre-front lips and clasps remain protected.

The human-authored horse/tack composite and purchased rider provenance remain
as documented in [R5](../mounted_barding_r5/README.md) and its linked R4 record.
The Kenchoo horse is restricted CC BY-NC-SA: this is a private composite, not an
all-CC0 or release-cleared assembly. The existing Templar costume photograph
was shape context only; no pixels, new generated images or Cataphract armor
were imported in this round.

## Fitting Changes

Metre frame: forward -Y, left +X, up Z. These are mesh edits, not global scales.

1. The forepart transitions into the actual body surface only behind Y -0.50 m;
   full tuck begins at -0.43 m. Its lower curtain narrows to the actual section
   width. The 5,470 front vertices at/before -0.50 m remain exact, protecting
   the longitudinal seam, clasps and free lower split. Maximum changed-point
   displacement is 129.38 mm. The narrow front mail follows the same displacement.
2. The original horse has separate torso and haunch/upper-leg mesh islands.
   Rear fitting includes the covered haunches, not merely the 1,352 torso points.
   Forty-nine sections span Y 0.08 to 0.57 m. An upper arc follows the back and
   rump; the sides reach the actual section width early, then hang vertically.
   Half-width is 282.77 mm instead of 386.92 mm, and maximum rear Y is 591.55 mm
   instead of 800.50 mm. No horse or rider shrink is used.
3. Rear crosses are remapped in world Y/Z at equal 0.43 m dimensions, so shortening
   the cloth does not squash the emblems. The original fabric UV/material remains;
   Jerusalem's quarters follow the refitted panel. No new colour correction.
4. The full rear mail copy intersected the haunches. Only its visible lower hem
   remains; covered lining above world Z 0.80 m is cut away. Concealed cloth relief
   removes 310 forepart faces at the covered rear edge and 528 rear faces beneath
   the pad. Cloth vertex indices/weights/UVs are retained, including unused
   checkpoint points. This is saved topology, not a live Boolean or paint-over.
5. The donor saddle already intersected the horse. A derived copy fits its
   penetrating underside to the actual radial body/forepart envelope plus 18 mm.
   Ninety-six of 1,839 vertices move, maximum 123.04 mm; placement, scale, parent,
   topology, UVs and skin weights do not change. The saddle is not moved wholesale.
   Its original mesh is retained hidden. The blanket remains unchanged.

## Actual Verification

Both styles are reopened from disk against their source. `verify.py` asserts the
scoped zero-crossing checks; accessory contacts are reported, not waived as passes.

| Check | Both styles |
|---|---|
| Original mesh coordinates/indices/UVs/weights exact | 54 |
| Original world-transform maximum delta | 0.0000001192 m, allowed <0.000001 m |
| Rig rest/pose/scale delta | 0 |
| Protected front points / coordinate delta | 5,470 / 0 |
| Fore/rear cloth and lining vs horse, blanket, fitted saddle | All 12 pair counts 0 |
| Front/rear cloth vs own lining | Both 0 |
| Fitted saddle and unchanged blanket vs horse | Both 0 |
| Used upper rear samples / median skin distance | 1,092 / 24.00 mm |
| Used upper rear minimum / maximum skin distance | 5.79 / 25.00 mm |
| Hood / forepart join | 649 retained overlaps, unresolved |
| Retained tack / forepart; tack / rear | 316; 348 overlaps, unresolved |
| Fitted saddle / blanket | 548 overlaps; donor baseline 524, not certified |

BVH triangle overlap is not full containment or physical contact validation.
The saddle/blanket and retained tack are not a complete layered-tack pass.
Rear cloth retains its original single Back-bone parent. No gait rebinding,
native cloth bake, run/walk/attack motion, atlas export or in-game check occurred.
No desktop or Steam actions were used. A static zero-crossing subset does not
certify motion or the entire composite.

## Review and Reproduction

Blender 5.2 headless; existing sprite lighting/materials and Standard/None colour
management, transparent PNG, Cycles CUDA 64 samples. Matching cameras are used
for R5 and R6. Rider/lance are hidden only in construction renders, not saved
scenes; mounted views show the full rider. Saddle close-ups expose the complaint
instead of relying on the rider to hide it.

```powershell
& $Blender --background --factory-startup -t 2 --python-exit-code 1 --python art/hospitaller/mounted_barding_r6/build.py -- $R5Source $NewOutput templar
& $Blender --background --factory-startup -t 2 --python-exit-code 1 --python art/hospitaller/mounted_barding_r6/verify.py -- $R5Source $Candidate $Report
& $Blender --background --factory-startup -t 2 --python-exit-code 1 --python art/hospitaller/mounted_barding_r6/render.py -- $Candidate $NewRenderOutput
& $Blender --background --factory-startup -t 2 --python-exit-code 1 --python art/hospitaller/mounted_barding_r6/render.py -- $R5Source $NewBaselineRender
& $Python art/hospitaller/mounted_barding_r6/compose.py $R6Scratch $BaselineRender $Downloads $Font
```

Use `jerusalem` with the corresponding source hash. Build/render directories must
be new. The composition script lays out native renders only, with no paint-over.
All four Downloads sheets were opened and visually inspected:
`Mounted_Crusader_Barding_R6_Fit.png`, `..._Comparison.png`, `..._Saddle.png`,
and `..._Mounted.png`. They show both styles, front/side/rear, matched before/after,
saddle quarter/side close-ups, and mounted quarters. Geometry verdict is pending.

## Failed Trials and Repeatable Lessons

- A sampled one fixed-height rump section and missed the taper. It stopped before
  saving; adaptive vertical width samples are used now.
- B fitted only connected torso islands; separate hind-leg muscles poked through.
  C included them but widened the falling curtain too slowly. Include the actual
  covered muscles and inspect front/side/rear, not only the torso's bounding box.
- D/E limited underside movement to 25 mm and nearest normals: 477 saddle/cloth
  pairs remained. E's rear radial pull under the pad introduced 132 body pairs;
  the final rear keeps its surface-normal arc and relieves covered faces instead.
- F/H cut cloth against blanket coverage. G achieved zero scoped intersections
  but exposed a jagged front edge in the oblique render. Numeric success was
  rejected; the final front relief is only at its concealed rear edge.
- I removed nearest-normal corrections but still left 163 forepart/body and 476
  saddle/forepart pairs. J's rear-edge relief and derived radial saddle underside
  resolve the scoped intersections while preserving the visible smooth front.

Lesson: fit actual surfaces and gear layers, include disconnected covered anatomy,
and review the cutout boundary from an oblique close-up. A collision-count pass
alone neither proves a natural drape nor excuses a visible hole. Keep static
fitting, derived donor repairs and later native simulation evidence separate.
