# R56 — close the rear armor / saddle coverage gap

Author request, 2026-10-07: "The horse armor coverage has a gap between the rear and the saddle likely hidden back when the armor was created on the cataphract. Now we can fix that."

Baseline: `../CURRENT_BARDING.json`, R51j original horse-following barding with R52 tail-opening trim. R53–R55 modifications remain shelved.

Bounded operation: identify the visible rear leading edge and add matching armor coverage beneath the saddle. Preserve every existing rear/front vertex, original horse and rider motion, saddle, original hanging-cloth bake, tail trim, materials and equipment. Do not reweight the horse, flatten its haunch or simulate new cloth. No sprites or deployment before author review.

`capture.py` builds the selected R52 recipe once and captures the visible, evaluated assembly at 32 native phases and an endpoint into a local mesh cache. A separate inner-surface template retains rear topology/UVs for an additive patch. Subsequent iterations use this native mesh cache rather than repeating source imports or bakes. The cache preserves the original final rear-shell sample; the known 89.9 mm loop seam is outside this correction. Do not mistake the frozen assembly for a production rig.

Outputs: `D:/CodexArt/shcde-mameluke-design/design_r56/`.

Status: approved in native 3D review, 2026-10-07 (author: "Good, what's next?"). Live pose/render integration is next. Not deployed.

## What changed

The labeled selection proof resolves 84 upper-leading boundary edges on the actual visible rear armor. The gap is an exposed wedge between that ragged cut and the saddle blanket, not missing tail cloth. `inspection.json` records the identities and saddle bounding boxes; `inspection/selected_top.png` shows them.

`patch.py` adds a separate upper-back underlap, 2,009 vertices / 1,920 quads. It samples 49 angular positions (-0.86 to +0.86 radians) and 41 longitudinal positions (-0.155 to +0.340 m) in the original Torso2 frame. Outward rays locate the actual outer horse surface each phase; the new panel sits 32 mm outward with a 4 mm outward shell. Both ends overlap the existing blanket and rear armor. No existing vertices, weights, body movement or cloth bake change.

The panel shares the rear armor's effective material. Its `Fitted_armor_lamellae` UV field continues the source upper armor with a cylindrical fit after unwrapping the U seam. This is a local texture continuation, not a seamless re-UV of the entire barding. Other armor finishes can bind the matching rear material later.

Wide skin-anchored patches and a regular grid driven by mixed skin anchors were rejected for horse contact. Their audits remain `rejected_*`. The final trunk-frame outward-ray fit avoids their folded topology and needs no fresh simulation.

## Checks and visible review

`coverage_audit.json`: 64 sampled positions (32 native integers + 32 cached linear half-phases), evaluated shell versus cached original horse. Zero triangle crossing pairs, zero containment confirmed by nearest-normal plus three-axis ray parity; minimum sampled clearance 2.265 mm. Nearest-normal alone produced four false containment suspects in folded skin; parity rejected them. This does not certify unsampled continuous motion, rider/saddle contact, other actions or future runtime attachments.

Viewed before/after at phases 0, 8, 16 and 25 from the side and above, the opposite side at phase 0, and every two phases through the complete stride. The exposed wedge stays covered. The older ragged rear cut and natural haunch movement remain. `source_preservation.json` verifies all 11 protected hashes unchanged.

## Files and reproduction

Run from `C:/Users/danjo/source/repos/shcde-byzantine-mod`, one headless Blender job at a time:

```powershell
$r56 = 'C:/Users/danjo/source/repos/shcde-mameluke-design/art/mameluke/design_r56'
$out = 'D:/CodexArt/shcde-mameluke-design/design_r56'
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend -Script "$r56/capture.py" -Tag mameluke_r56_capture -TimeoutSec 900
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend "$out/Original_R52_Frozen_Assembly.blend" -Script "$r56/inspect.py" -Tag mameluke_r56_inspect
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend "$out/Original_R52_Frozen_Assembly.blend" -Script "$r56/patch.py" -Tag mameluke_r56_patch -TimeoutSec 600
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend "$out/Mameluke_R56_Saddle_Coverage_Review.blend" -Script "$r56/finish.py" -Tag mameluke_r56_package
& 'C:/Users/danjo/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe' "$r56/compose.py"
```

`saddle_gap_before_after.jpg`, `saddle_coverage_gallop.gif` (full 0.8-second cycle), `coverage_complete_stride.jpg`: native Cycles renders, layout only. No image generation or repainting.

`Saddle_Coverage_Underlap_R56.blend`: separate appendable native mesh, UVs, effective material and shell modifier at phase 0. `saddle_coverage.npz`: 33 mesh samples. `Mameluke_R56_Saddle_Coverage_Review.blend`: full frozen review assembly at phase 0; the GIF reconstructs movement from the cache, not its armature. The upstream R51/R52 rig remains the animation authority. Integrate this fitting recipe in its pose/export callback and review other actions after author approval; merely appending the static mesh will not make it follow a production horse.

Keep `CURRENT_BARDING.json` on the restored R51j/R52 baseline until author review. No game installation, new sprites or changes to the Cataphract repo were made.
