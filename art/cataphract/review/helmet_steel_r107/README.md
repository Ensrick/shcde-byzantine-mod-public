# R107 — slightly brighter helmet steel

**PROPOSED; author review pending.** The author found the helmet in both R106
armor comparisons a tad dark. This changes only the shell and hanging-scale
steel tone, on private copies of the actual helmet's two material slots.

The existing worn-steel ramp RGB is multiplied by 1.30 in linear color space;
no endpoint clips to white. Original albedo and normal textures, mottle, wear,
metallic and roughness inputs remain intact. This is an albedo adjustment, not
emission or a flat replacement shader. Both body-armor options use this same
helmet. The helmet geometry/seat, armor, cloth, team colors and R106 raised-thrust
motion remain unchanged.

`scene_receipt.json` pins the exact original and candidate. The saved candidate
was reread without rebuilding after the initial receipt-helper error documented
in `INCIDENT.md`. Ramp-aware graph comparisons permit only the intended RGB
change. `saved_checks.json` records unchanged raw meshes/UVs/weights/shape keys,
original image payloads and materials, all actions, object/attachment states and
11 native pose samples. Those preservation checks do not approve other anatomy,
equipment contacts, animations or the complete unit.

The review uses the same native pose, fixed cameras and sprite-path Cycles
lighting before/after. The two full armor options retain their original materials
and matching horse armor. `render_receipt.json` records original native images;
the native-density still is a diagnostic proof, not a sprite export. Presentation
helpers add labels and neutral background only; no repainting or generated art.

All 14 native views were manually inspected through the close before/after pairs,
front/full/side/rear armor comparisons and native-density pairs at 1x and 4x.
`self_review.json` records that self-review and whole-figure bright-pixel counts;
it is not independent review, a new full-motion verdict or author acceptance.

Reproduce with the existing Blender 4.4/Python tools: `prepare.py`, then
`run.ps1 -Script inventory.py -Tag inventory`, `build.py`, `render.py` with fresh
job tags, and `compose.py`. Repeated attempts must use a new output folder to
preserve earlier native/render/log files. `verify_saved.py` is a read-only
recovery verifier for this exact frozen candidate; it does not compound the edit.
After actual visual review, seal the review, verify the private backup, and use
the guarded private-index `record.py` to commit only owned art/evidence rows.

Original R106 motion evidence and prior sources remain intact. Author verdict,
propagation to other action sources, final sprites and in-game review remain open.
No runtime, installation, game launch or desktop use.
