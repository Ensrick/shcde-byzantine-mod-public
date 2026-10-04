# Border Rider R69 — upward shield fitting

Author request: “Can you tilt the shield up on his forearm a bit more?”
Separate fitting over the shown R68 directional audition. No game deployment;
author review remains pending. Preserve the accepted R67 cycle and R68 files.

Selected fitting: **8° upward**, with zero sampled shield crossings in all 256
aim/phase slots. The 12° probe was clear at full draw but failed against the upper
garment during rest/entry (1–4, 32), and had four horse surface pairs at forward
phase 19. The larger angle was rejected rather than changing the protected arm.
`shield_tilt_r69.DEGREES` is the exploratory 12° probe label, not the selected
recipe: replay with the explicit 8° result in the receipt and current-art record.

Only the rigid Sentinel shield assembly's mounting angle changes. The board,
rim and rear handle remain the three original native meshes. Their geometry,
UVs, surface textures, material assignments and team tint are protected. The
left forearm, hand, fingers, bow grip and entire rider/horse action stay unchanged.

The measured attachment is on `lowerarm_l`. Its local +Y is the physical shaft
from elbow to wrist. The fitting applies a small rigid roll around that shaft,
before the existing mount matrix. This preserves the forearm-axis attachment
and its radial distance; it is not a translation away from the arm. Native
painted face is shield-local +Z. The full-draw probe distinguishes upward (+12)
from downward (-12): positive rotation increases the painted-face world-up
component by approximately 0.16 for the shown forward shot. Inspect both views,
because apparent pattern rotation from one camera does not establish inclination.

Do not change `s['mount']` before evaluating R68. R63's outward-forearm solver
uses that matrix as its anatomical orientation proxy and would cancel the tilt
by rolling the arm. Apply the rigid display fitting only after the existing full
pose, bow and arrow are evaluated. Protected body mesh digests and every rig
basis matrix are compared before/after the fitting. No finger, wrist, elbow or
shoulder edits are allowed for this change.

## Evidence

`contact_sweep.json` and `review_receipt.json` record three small angle candidates
(12°, 8°, 4°), each checked across 32 phases × 8 aims. The renderer selects the
largest of these with no sampled shield intersections against bow, string,
held arrow, upper garment or horse. Read `chosen_tilt_deg` for the actual shown
angle; do not infer it from the probe's default. Exact-zero-turn poses are
identical across all aims and reuse the same measured geometry with an explicit
marker. This is coverage of the 256 slots, not 256 distinct poses.

The full chosen forward cycle is rendered from two close cameras. Additional
matched before/after front, front-left and rear-left full-draw samples and eight
aim stills expose orientation and attachment. Complete phase sheets allow review
when a GIF tool shows only the first frame. All images come from native Blender
renders, with no AI image editing or generated intermediate frames.

`verification_metrics.json` records the chosen angle, contacts and face-up gain.
Geometry/material and dependency hashes are frozen in `review_receipt.json`.
Private licensed source meshes/textures are retained locally and are not included
in this public review. Their provenance is inherited explicitly through R67/R68
and the Sentinel shield adapter. This is a local fitting test, not evidence that
the whole mounted model or all motion is finished. R68 directional turn/recovery
timing remains unresolved; moving shooting, mantle integration and sprite export
are separate work.

## Reproduce

From the repository root:

```powershell
& art/varangian/gear/run_blender.ps1 `
  -Blend art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend `
  -Script art/border_rider/candidates/shared_mount/render_shield_tilt_r69.py `
  -Tag br_r69_shield_review_final -TimeoutSec 1800

& 'C:\Users\danjo\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe' `
  art/border_rider/candidates/shared_mount/compose_shield_tilt_r69.py
```

Use `shield_tilt_r69.apply(s, frame, receipt['chosen_tilt_deg'])` after the
unchanged R68 evaluation when replaying this fitting. Always derive the rotation
from the original mount; successive runs must not accumulate additional tilt.
This review uses one hidden two-thread Blender job. It was raised from the
wrapper's BelowNormal priority to Normal under shared render load; no other
process or desktop/game surface was changed. Native frames/probes are ignored
and retained locally. No large duplicate `.blend` is needed for a rigid mount delta.
