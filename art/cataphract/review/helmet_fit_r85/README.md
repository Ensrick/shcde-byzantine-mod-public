# Shared helmet fit R85

Author, 2026-10-10: “The helmet in both versions is too big, and too high on his head.” The original helmet design remains; R81/R84 helmet proportions are REVISE. Prior equipment/body/pose evidence remains preserved.

The lamellar and full-original-scale body candidates receive identical helmet geometry. The selected R85D fit narrows the upper crown by 8%, blending from unchanged dimensions at world Z 2.29 m to the narrowed crown at 2.365 m. Crown height above Z 2.27 m is compressed to 55%, reducing its highest point from 2.48790 to 2.38984 m, about 98 mm lower. This is crown reshaping rather than a rigid translation of the whole helmet: the lower mail and collar seating are preserved. The head, body, fists, pose, equipment and original materials remain unchanged.

The original plume follows the crown reduction about its measured helmet frame. All 194 original shape-key coordinates are transformed from captured originals, including the active cached sample, not just mesh vertices/Basis. Topology, UVs, weights and material indices remain intact. This is a static fitting review; production action plume/cape fitting and exports remain open.

## Evidence and coverage

- `head_measurements.json`: evaluated head/helmet/plume; only vertices referenced by actual head triangles define the skull, excluding unused head-cut remnants.
- `fit_search.json`: 72 affine fit trials, none passed; `crown_fit_search.json`: 72 protected crown fit trials and feasible cases.
- `cavity_fit_probe.json`: historical filename, now records the selected **crown-only fit with no cavity projection**. The selected mapping is in `fit_cavity.py`.
- `scene_receipt.json`: source-pinned R81 lamellar and R84 full scale body, saved R85D scene hashes and original protected signatures/coordinates.
- `saved_checks.json`: reopened candidates; every unrelated mesh/material/object state/rig is unchanged. Only helmet/plume coordinates differ; original topology/UV/weights/material indices and exact baseline restoration are verified.
- `render_receipt.json`: ten actual native Cycles images, five per outfit, with matched before/after front/side and whole-mounted views. Comparison sheets add labels and a plain background only.

In the static reviewed phase, actual head/helmet surface crossing pairs stay zero on both bodies. Existing lower-mail/coat crossings remain exactly at source values: lamellar 186 before/after, scale 35 before/after. Those existing contacts are disclosed, not claimed repaired. Surface checks do not certify containment or full-motion clearance.

No sprite export, runtime change, game installation, desktop operation, complete-action acceptance or author approval is inferred.

## Reproduce

Headless Blender 4.4, one owned process at a time, from the repository root:

```powershell
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/cataphract/review/helmet_fit_r85/probe.py -Tag cat_r85_head_measurements -TimeoutSec 300
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/cataphract/review/helmet_fit_r85/search_crown.py -Tag cat_r85_crown_search -TimeoutSec 300
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/cataphract/review/helmet_fit_r85/cavity_probe.py -Tag cat_r85_crown_fit_d -TimeoutSec 300
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/cataphract/review/helmet_fit_r85/build.py -Tag cat_r85_crown_fit_both_d -TimeoutSec 300
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/cataphract/review/helmet_fit_r85/render.py -Tag cat_r85_native_review_d -TimeoutSec 600
py -3 art/cataphract/review/helmet_fit_r85/compose.py
```

## Failed trials preserved

A: 88% uniform scale / 50 mm lowering produced 561 head-crossing triangle pairs and increased coat crossings. Rejected before rendering/deployment. Original two A native files, `_work/build_trial_a.py`, `scene_receipt_trial_a.json` and `cat_r85_fit_both` log remain.

B: a 3D nearest-head-hull projection numerically cleared the head but folded mail rows, producing a dark rear opening in the actual side render. Transforming only mesh/Basis left the plume's active cached shape above the helmet. Rejected after native visual review. Both B native files, exact builder/fitter/renderer and receipt, points and all ten B views remain under `_work/`; logs `cat_r85_cavity_fit_both` and `cat_r85_native_review` remain.

C1/C2: horizontal-only radial projection prevented vertical row drift, but left 47/64 actual head crossings. More midpoint iterations overshot some crown vertices; no C candidate was promoted or rendered. Exact fitters and probe reports remain as `_work/fit_cavity_trial_c1.py`, `fit_cavity_trial_c2.py`, and matching `cavity_fit_probe_trial_c*.json`; corresponding logs retained.

D therefore uses a bounded source-preserving crown reshape, without projection. Hard gates require zero head crossings, no increased coat crossings, identical helmet fit on both bodies and all unrelated source signatures unchanged. Numeric gates are followed by native visual inspection, never treated as sufficient evidence alone. Existing complete action/cloth source approvals are not superseded by this static scene.
