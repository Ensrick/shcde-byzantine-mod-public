# Border Rider R71 — upper rim inward

**Author accepted the shown fitting on 2026-10-04:** “Ok good! I think that will do.”
This approval is tied to commit `f96f3c5a` and its native review media. It covers
the shield fitting and shown stationary forward loop, not all directional motion
or cape integration. The original numeric/media receipts remain the pre-review
snapshots. No sprite export or installation has occurred.

Author clarification: “You need to tilt the top side of the shield in a bit more.”
R70 rotated the board's face about its local vertical axis. That did not provide
the requested additional upper-edge pitch. R71 corrects the axis explicitly.

Selected preview: **4 degrees additional upper-edge pitch**, retaining the
five-degree face cant. The distal mount is **12 mm**, compared with R70's 15 mm:
only a 3 mm adjustment toward the elbow. The local upper-edge witness moves
approximately **17.8 mm inward relative to the board centre**. All 256 sampled
aim/phase slots have zero shield crossings. Shown fitting accepted as recorded above; remaining integration is pending.

The change adds positive roll about the physical elbow-to-wrist axis before the
original shield mount. That corresponds to the shield's horizontal pitch axis:
the upper rim goes toward the back/forearm, the lower rim goes the opposite way.
R70's five-degree face cant stays fixed. Bounded distal mounting positions are
tested to retain clearance without changing any arm, wrist, fist or bow pose.
Every fitting starts from the original mount; it never accumulates rotations.
Do not modify `s['mount']`: it remains the original outward-arm solver proxy.

`verification.json` records the selected additional top pitch and distal slide.
The receipt's legacy key `chosen_tilt_deg` stores `[top_pitch_degrees, distal_m]`.
“Before” is R70's shown five-degree face cant and 1.5 cm distal slide, with zero
additional top pitch. The same native pose, lighting and cameras are used on both
sides of the comparison. The shown fitting is accepted; not exported or installed.

## Check coverage

Thirty bounded pitch/slide combinations are first pruned at known tight poses:
rest, forward draw, rear full draw/release and forward full draw. Slides are
sampled in 1 mm steps from 6–15 mm, with additional top pitches of 8/6/4 degrees.
`preflight.json` records every tested fit. Surviving fittings are then tested
over 32 phases × eight relative aims with
one stationary horse facing. Zero-turn poses identical across aims reuse measured
geometry and are marked explicitly. A candidate must have zero sampled shield
surface crossings against the bow, string, visible arrow, upper garment and horse.
Rejected fits remain in `contact_sweep.json`. Each fitted rig basis and posed body
digest is identical to its original R68 pose. Source meshes, UVs, materials, bow
grip/flex, fists, horse and action timing are protected.

An upper-edge witness is measured relative to the board centre against the
baseline painted-face normal. Positive `upper_edge_inward_m` means the top moved
behind the old face plane toward the arm. This distinguishes actual upper-edge
pitch from sideways pattern/face rotation. It does not certify all anatomy or
strap fit; inspect the native front/rear comparison and complete forward loop.
The six earlier larger-slide tests remain in `rejected_distal_sweep.json`: the
8-degree, 1.5 cm fit cleared every phase except four rear-aim bow-contact samples.
The 12-degree fit also crossed the resting garment. These were rejected.
`rejected_small_slide_sweep.json` keeps the second rejected sweep. Moving the
board too far toward the elbow reintroduced horse/garment contacts; moving it
too far toward the wrist caught the rearward bow. Neither failed fit is a pass.

`profile_comparison.jpg` uses a fixed close camera aligned with the baseline
board's horizontal axis. It shows the upper-edge pitch in profile instead of
inferring it from the painted pattern's apparent angle. Both images use the same
camera, centred on the R70 board; no perspective or image-editing difference is
used to make the new angle appear greater.

Target BVHs are cached only within one unchanged pose, using R70's helper whose
nonzero collision count was compared with the legacy implementation. Fresh shield
trees are constructed for every fit. The full chosen forward action is rendered
from two close cameras; all eight headings also have full-draw stills. Full phase
sheets and an original-speed 1.95-second GIF include retrieval and recovery with
no generated intermediate frames. R68's directional timing remains a separate
draft; other actions, moving shooting, mantle integration, equipment variants,
all horse facings and sprite installation remain pending.

## Reproduce

```powershell
& art/varangian/gear/run_blender.ps1 `
  -Blend art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend `
  -Script art/border_rider/candidates/shared_mount/render_shield_top_r71.py `
  -Tag br_r71_top_review -TimeoutSec 1800

& 'C:\Users\danjo\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe' `
  art/border_rider/candidates/shared_mount/compose_shield_top_r71.py
& 'C:\Users\danjo\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe' `
  art/border_rider/candidates/shared_mount/verify_shield_top_r71.py
```

Apply `shield_top_r71.apply(s, frame, top_pitch_degrees, distal_m)` after the
unchanged R68 action evaluation. Human-authored rider/horse/Sentinel shield
provenance is inherited through R67–R70. Private source assets stay local; no
large duplicate scene is saved. Source verification guards concern the recorded
dependencies and native geometry, not proof that every part of the unit is final.

Process correction: identify which edge should move and in which direction before
choosing an axis. A local-Y face cant is not an upper-edge tip. Preserve centre,
upper-edge and face-normal witnesses so a numeric check cannot pass the wrong
visible operation merely because it avoids collisions.
Also prune fittings at measured tight poses before rebuilding the full action
bank. A fit that passes preflight still needs the complete sweep and visual
review; those few probe poses alone do not establish clearance or approval.
