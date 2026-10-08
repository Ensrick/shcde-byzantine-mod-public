# Border Rider directional export R138

Author: “Well lets begin then.” This is offline art consolidation and export;
the source approvals remain scoped and the shared game is untouched.

`inputs.json` freezes 29 exact equipped action copies and real source clocks:
R137 upright rest/lift, approved R136 attentive spear idle, spear and bow
locomotion, three height attacks, bow rest/selected, victory, both falls and
all eight relative bow aims while standing and riding. Round shield retained;
the teardrop is rejected history. Source gear, original fists, body/horse
motion, cape loops and residual contacts are preserved. No new joint edits.

The old Workbench exporter is not used. `render.py` opens each hash-checked
saved scene, samples its complete action, rotates an unsaved display root to
all eight horse facings and renders Cycles64/hoplite-b at57.37px/m. The384px
canvas has one fixed ground pivot; it does not resize/recenter the unit by pose.
Every bow aim records both horse and target facing, giving64 combinations per
standing/moving bank. Horse/tack/legs and upper rider are separate layers.
Camera-only holdouts retain lower-layer occlusion in the rider pass and preserve
the original surfaces for indirect rays. Export does not implement game routing.

Team masks come from original 3D shader controls, including the fractional
green-field mask on the patterned saddle blanket and the shield's fixed symbol.
Only tint nodes are neutralized in the unsaved render copy; texture/PBR detail
remains. `finish.py` adds the established geometric silhouette shadow below
the lower layer and creates native RG masks. Opaque beauty pixels must remain
exact. It never paints a team mask, generates art or adds an outline.

First validate a native eight-facing smoke export, then run complete blocks.
Scripts, sources, receipts and output images are bound by SHA256. A completed
base bank is not six-coat/all-shield coverage, a native action assignment, an
installation or in-game acceptance. Keep those delivery items open.

Commands from the repository root:

```powershell
& art/varangian/gear/run_blender.ps1 -Script art/border_rider/game_ready_r138/render.py -ScriptArgs spear_relaxed,smoke -Tag br_r138_smoke
python art/border_rider/game_ready_r138/finish.py spear_relaxed --smoke
```

Raw/finished images live in ignored `_work`, a local scratch junction. The
portable proof package contains reviewed smoke sheets, inputs and scripts;
the runtime installer is not part of this revision.
