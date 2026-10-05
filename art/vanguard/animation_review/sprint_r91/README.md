# Vanguard equipped sprint R91

The author accepted R90's complete walking cycle with "Good! Next!" The next
requested running action is **sprint, not jog**. This folder builds a separate
review action; it does not change any installed sprites or the accepted walk.

The full-body motion comes from Quaternius UAL1 `Sprint_Loop`, CC0, in
`art/shared_humanoid/assets/UAL1_Standard.glb` (source hash and skeleton audit in
`donor_capture.json`). The complete original 21-frame cycle was inspected from
five angles before adapting it. It is an unarmed source, not an exact shield
and sword equipment match.

`prepare.py` copies the existing original-deformation review rig into a
disposable transfer rig. Only that disposable rig has constraints cleared.
All 65 source bone names and parents match; the extra target twist helper is
not a source bone. Only pelvis translation varies in the donor clip. The
rest-aware transfer is sampled at 129 points and saved as JSON. Source files
are never saved. `build.py` then starts afresh from the accepted R90 scene.

The full donor legs/core/head are retained. A single constant root offset
places the lowest boot at ground level; there is no per-frame grounding that
would erase the authored flight phase or exaggerate bounce. Mean-centred
source shoulder/elbow motion drives a restrained sword-arm swing, leaving
original fist rotations, grip and equipment sockets intact. A ten-degree
outward rotation of the whole sword-arm chain clears a brief sleeve/armor
contact found by the full half-frame checks; no hand or weapon is translated.
The right elbow has an additional 35-degree bend for sprint carrying. The
earlier straight-arm carry dipped the blade into the floor, despite passing
body-contact checks. `ground_clearance.py` is now a separate required gate for
all sampled equipped props; a body-contact pass alone is insufficient.

The long shield requires an adapted sprint carry. Holding the walking arm
pose under the source's forward lean intersected the raised boot; raising the
hand alone tilted the shield into the armor and boot. Those trials are
rejected and their contact reports retained. The current carry positions the
whole upper arm with an elbow below the shoulder, preserving the standing
forearm orientation with a 45-degree sideward yaw. The shield stays rigidly
attached to its original socket, with the original fist and straight wrist.
Review the new sprint carry separately from the accepted walk.

## Reproduce

Use sequential **headless** Blender jobs from the repository root:

```powershell
$runner='./art/vanguard/animation_review/victory_dig_r70/run.ps1'
$walk='D:/Codex-art-work/shcde-byzantine-mod/vanguard-walk-r90/vanguard_walk_r90.blend'
$sprint='D:/Codex-art-work/shcde-byzantine-mod/vanguard-sprint-r91/clearance_r3/vanguard_sprint_r91.blend'
& $runner -Script ../sprint_r91/prepare.py -Blend $walk -Tag r91_prepare
& $runner -Script ../sprint_r91/build.py -Blend $walk -Tag r91_build
& $runner -Script ../sprint_r91/finish_all.py -Blend $sprint -Tag r91_verify -TimeoutSec 1800
& $runner -Script ../sprint_r91/render.py -Blend $sprint -Tag r91_render -TimeoutSec 1800
& 'C:/Users/danjo/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe' art/vanguard/animation_review/sprint_r91/compose.py
```

The review action is on `Vanguard_R73_Original_Motion_Review_Rig`, not the
different protected native control rig. The scene spans frames 1–41 at 60 fps,
with a 0.667-second loop, preserving the donor cadence. Cycles previews use
20 frames per view at 30 fps (all original donor phases, excluding the duplicate
end), 512 square, original materials, four fixed angles. GIF timing is
distributed in 30/40 ms steps and decoded pixels checked
against the input sequence. Heavy scenes/frames/GIFs stay on D:.

The checks cover sampled visible hand/clothed forearm surfaces and props
against torso/helmet/feet/pants, original finger locals and equipment sockets,
loop continuity, core/leg donor matrices and semantic hashes of all protected
authored meshes/materials/images/native bones. They do not certify continuous
collision, arbitrary human anatomy or native game timing. Full phase sheets
must be inspected before the media review is recorded. Author review remains
required before export or installation.

Core/leg matrix checks explicitly reconstruct the donor quaternion and
translation channels with the tiny pre-existing accepted-walk bone scales
(maximum deviation approximately 0.022%). Normalize interpolated quaternions
before constructing comparison matrices: Blender pose evaluation normalizes
them, while `Matrix.LocRotScale` assumes they are already normalized. Report
the direct disposable-proxy discrepancy separately; do not silently widen
the saved-motion check tolerance.
