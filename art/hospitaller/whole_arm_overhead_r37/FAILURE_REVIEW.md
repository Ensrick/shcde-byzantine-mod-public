# R36 Elbow-Driven Cut

2026-10-16 X-ORDERS-03, single-agent self-review. No independent review claimed.

Author: "Not quite he's swinging strangely by rotating the elbow joint have
him use the full arm swinging from the elbow brachiation".

Failed baseline: R36 scene d21e789dd89a21903bf5c61db18abca4d7baf968f162e4043c03dc1b7f68cf0b,
GIF4c4292fe87a271f36c2ed76dc66f2b23552e36354e26ad1f67f77f73c9d49c7d,
source commit a24e7e795a. Exact scene, recipes and audits remain in
D:/CodexArtProjects/hospitaller-overhead-r36/body_c; rejected GIF copied there
with SHA256 readback. No new game installation/log session exists to collect.

## Contract

| Area | Required | Verification |
|---|---|---|
| Whole arm | Upper arm sweeps from raised guard through descending cut; elbow follows instead of swivelling the blade | Actual saved humerus direction/relative elbow height, complete native multi-angle pixels and author verdict |
| Equipment | Preserve original right grasp/fingers, sword proportions, shield and native bounds | Source hashes/raw controls, attachments, physical metal/glove and equipped contacts |
| Coordination | Keep body step/shield guard and complete ready return | Explicit R35 source clock and body/foot equality, endpoint world matrices |
| Intermediates | No inverted joints, sudden changes, disconnected upper arm or head/chest collision | Native quarter/fractional motion, actual upper/forearm surfaces, full sequence |
| Scope | Body-only local correction, not fresh cloth/export/game | No gameplay/install writes; author body verdict remains open |

## Observed Cause And Prior Test Gap

R36 actual upper-arm endpoint sweep61.492961deg versus blade165.000009deg;
shoulder-relative elbow drop0.484807 and finish only0.283749 below shoulder.
Its independent wrist/endpoint arc let the hand/blade outpace the humerus.
Guard/contact tests passed their narrow limits, but the old classifier only
required weapon arc and hand descent. It did not establish whole-arm mechanics.
`baseline_r36.json` reproduces RED using actual saved R36 samples, not a stub.

## Local Bounded Trials

- Rigid full-arm rotation probes A/B: natural raised humerus desired, but a
  fixed elbow/wrist relationship across the full165deg arc violates original
  upper axial limits. Bounded original clavicle support still fails. Exact
  controller/driver versions, target counts and native errors frozen locally.
  Do not widen the guard or claim a rigid arm is necessary for the request.
- Drive A: prescribed humerus arc with fixed rigid-style end direction also
  has no guarded late-cut poses. Retain native pose-bank RED.
- Drive B: shoulder-led curved elbow path and anatomically bounded forearm/wrist
  accommodation admit every tested phase. This is pose feasibility, not an action.
- Build A: top512 score pruning discarded the original-ready branch. Actual
  first-frame probe finds valid3.29deg continuation at rank803. Freeze failed
  recipe/banks/log; remove the score-only cap, not the native speed limit.

Candidate uses `arm_drive.py`, not the rejected rigid `cut_pose` prototype.
It prescribes the humerus direction and solves reachable forearm/wrist placement
within unchanged native constraints. The curved elbow corridor lets it complete
the swing without forcing the wrist against a straight-arm geometric target.
Thresholds in `measure.py` distinguish this author's reported failure only;
they are not published biomechanical or universal human-motion limits.

## Open Gates

Complete saved native equipped/guard/continuous path, source protection, actual
R36 RED/current GREEN regression, all native RGB views, media readback and author
verdict. Fresh garments, other variants, joins/export/game remain open separately.

Body B completes the machine/source/native media gates above:305 equipped
quarter-frame samples/contact0,609 eighth-frame native joint samples; whole-arm
endpoint131deg, relative elbow descent1.119644, exact ready return and source-foot
equality. All six chronological sheets and selected equipped phases inspected.
Author motion verdict is still OPEN. No install/game/runtime work occurred.
