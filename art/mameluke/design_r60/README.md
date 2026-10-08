# R60: bow case closer to the horse's flank

Author approves R59 and asks to reduce the bow-case/flank gap. Preserve the
approved case angle, dimensions and materials, body, hands, motion, horse/barding
and complete shooting lance-hide policy. Change only the rigid case/lip lateral
mount and the free ends of its two suspension straps. Original anchors stay fixed.
Keep all prior scenes/receipts untouched; no sprites/game/installation.

Observed history: R38/R39 placed the complete stored bow/case outwards to clear
the original outfit; R40 added another 20 mm while raising it to the approved
35-degree angle. The current shooting scene carries an empty case and rolled
lip. Inspect the actual equipped scene instead of reusing that old static offset
as a requirement. No anatomy or bow geometry change is authorized.

`probe.py` reuses the exact approved R59 setup and full-pose callbacks, then tries
bounded inward translations with actual horse/barding/outfit/sabre-case surfaces.
Compare the same native before/after cameras and record signed direction and
surface distance. Test all eight aims in both modes at eight phases; preserve
and disclose inherited contacts. These are finite fitting probes, not complete
continuous containment certification or a new motion approval.

Status: **native correction ready for author review**. Case/lip moved 60 mm
inward, suspension ends refitted; approved angle, shape and materials retained.
All 242 finite equipped pose samples have zero crossings against tested surfaces:
128 all-aim samples, all 32 native gallop phases, and 82 forward action samples.
At the initial full-draw fitting pose, moving another 10 mm intersects the sabre
scabbard; preserve the chosen modest move rather than changing other equipment.

Both complete four-second forward standing/riding shots are rendered from game
and side views (160 native animation frames). All 114 additional motion samples
confirm unchanged unrelated object transforms, case shape/materials/angle/scale,
and strap anchors; actual world translation is 60 mm. All 91 frozen source files
remain hash-identical. R56 underlap repeats within 0.000060 mm.

Self-review: common-crop native before/after front/side comparison; standing and
riding temporal phase sheets, with full figure visible. No new tested contacts
and no added pose/cloth changes. Corrected placement author verdict is pending;
no sprites, installation or complete-unit acceptance.

Outputs: `D:/CodexArt/shcde-mameluke-design/design_r60/`. Review backup:
`C:/Users/danjo/Downloads/Mameluke_R60_Bow_Case_Closer.zip` (CRC/SHA-verified by
`package.py`, result in `package_receipt.json`). It contains native media, the
initial-pose scene, recipes and pose inputs; reproduction still requires the
documented source repositories and their large dependencies.

Reproduction (shared repository as the working directory):

```powershell
$r60 = 'C:/Users/danjo/source/repos/shcde-mameluke-design/art/mameluke/design_r60'
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend -Script "$r60/probe.py" -Tag mameluke_r60_case_fit -TimeoutSec 1800
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend -Script "$r60/review.py" -Tag mameluke_r60_case_motion -TimeoutSec 1800
& 'C:/Users/danjo/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe' "$r60/compose.py"
& 'C:/Users/danjo/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe' "$r60/package.py"
```

Run only one owned Blender job at a time. The wrapper launches hidden at low
priority with two CPU threads. No desktop, game, sprites or texture edits.

Mounting process: identify actual object names and attachment parent frames;
derive the inward axis from the pelvis and horse surface, rather than guessing
the meaning of world axes. Translate case and lip in their attachment frame,
resetting from the original basis every time. Preserve spline anchor points,
move their free ends with the case and interpolate the intermediate points.
Never accumulate offsets or move unrelated equipment to pass clearance checks.

`review.py` additionally checks actual world displacement, unchanged case
geometry/material slots/rotation/scale, unchanged unrelated object transforms
and unchanged strap anchors. Its full-gallop check covers all 32 original gait
phases at full draw. Forward standing and riding shots cover windup, draw,
release and recovery; the ten-FPS GIFs each retain the normal four-second duration.
Native subject pixels are only composited on a plain background and identically
cropped for review. Case and lip must receive `shift(distance)` after equipment
updates before each export frame; the saved initial-pose scene alone is not a
complete baked action bank. Retain R59's final lance visibility callback too.

Scope limitation: these tests use the current empty case while shooting. When
the stored bow is restored for idle/melee, move it with the case and review the
complete stored-bow loadout. Do not infer that clearance from this shooting-only
receipt. Unsigned closest horse-surface distance is a proximity diagnostic, not
the visible air gap to barding, or proof against mesh containment. The finite
triangle-crossing probes cover the named equipped surfaces only.
