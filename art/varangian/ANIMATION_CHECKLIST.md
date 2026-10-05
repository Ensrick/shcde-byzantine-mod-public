# Varangian animation checklist (Danish greataxe loadout)

Started 2026-10-05 by Claude Code (Opus 5.5). This is the live review index for the
current-model Danish greataxe Varangian. Verdicts and hashes live in
[APPROVALS.md](APPROVALS.md) and [review/REVIEW_GATE.md](review/REVIEW_GATE.md); native slots
come from the Swordsman carrier mapping in
[../hoplite/CARRIER_SWORDSMAN.md](../hoplite/CARRIER_SWORDSMAN.md). A 3D approval is not an
export, an install or in-game acceptance.

## 1. Required animations (Swordsman carrier)

| Game use | Native slots | Current-model 3D review | State | Remaining |
|---|---|---|---|---|
| Walk | 0-127 (+ x alternates) | Walk R3 | 3D-APPROVED ("Good, next") | Garment fit, cadence, export, in-game |
| Idle | 128-223 | Alert idle R1, relaxed idle R3 | 3D-APPROVED both | Which loop fills the single native idle block is not recorded; transitions |
| Melee, two alternating blocks; building attack reuses the first | 224-319, 320-415 | Overhead chop R9, horizontal chop R21 | R21 3D-APPROVED; R9 accepted in principle, gear fidelity separate | Which swing fills which block is not recorded; export, in-game |
| Celebrate | 448-511 | Victory cheer R1 | 3D-APPROVED ("Ok, good! next!") | Transitions, export, in-game |
| Death A, backward (melee) | 512-703 | Ragdoll + cloth death R2 (646afdc4) | PROPOSED, author review pending | Clipping verdicts in section 2; timing (below) |
| Death C, forward | 704-895 | None yet (older B3 export installed) | not started | Author it on the current model |
| Death B, arrow | 896-1087 | None yet (older B3 export installed) | not started | Author it on the current model |
| Corpse fade | holds the last death image | Engine | n/a | None |

Also approved but outside the Swordsman table: sprint carry R8 (the carrier lists a walk only;
routing not recorded) and the deeper red cloak colour R1.

Death timing: the carrier plays death phases 1-23 once at 3 updates each (40 Hz), then holds
phase 24, so about 1.7 s of motion. R2 falls in about 1.4 s and then settles for 4 s; mapping
the 163 frames onto 24 phases is still open.

The sword-and-shield and one-hand-axe loadouts are still on the older installed art (9830db3);
the sword-and-shield one is blocked for tester builds by the sword licence (TRACKING.md item 2).

## 2. Death R2: clipping review for the author

Mark each item **benign** (leave it) or **fix**. Some contact is expected: seams sewn to armour,
a hand closed on a haft, cloth resting on the shield he lies on.

Sheets: `review/danish_death_physics_r2/clip_review/checklist_NN_*.jpg` (copies in the author's
Downloads, folder `Varangian_R2_Clipping_Checklist`). Each row shows the game camera (2x), a
close-up from the facing where the crossing is most exposed, and the same close-up marked.
Magenta dots: the crossing lies on the visible surface. Grey rings: it is buried under other
parts. Counts are crossing triangle pairs (a tessellation count, not a depth); "f0" is the
author-approved standing pose, so its count is the baseline that was already accepted.

| # | What crosses | When | Pairs: f0 / peak / end | At the game camera | Claude's read | Verdict |
|---|---|---|---|---|---|---|
| 1 | Shoulder wrap (cloak) into chest armour | whole action | 268 / 305 at f9 / 14 | Seam line on the shield-side shoulder, same place as f0 | Sewn seam, same as the approved pose | [ ] benign [ ] fix |
| 2 | Shoulder wrap into helmet mail | f27-117 (0.9-3.9 s) | 0 / 242 at f54 / 0 | 0 of 80 sampled on the surface | Buried under the helmet | [ ] benign [ ] fix |
| 3 | Back mantle into chest armour | whole action | 43 / 170 at f48 / 20 | 40 of 170 on the surface at f48, 0 at the end | Mantle edge under the quilted skirt by the thigh | [ ] benign [ ] fix |
| 4 | Back mantle into the back shield | f69-162 (2.3-5.4 s) | 0 / 16 at f87 / 8 | 0 on the surface | Cloak lying on the shield under him | [ ] benign [ ] fix |
| 5 | Closed fingers through the axe haft | f0-21 (to 0.7 s) | 227 / 1662 at f18 / 0 | Hands on the haft | Fists slide along the haft as he lets go; reads as gripping | [ ] benign [ ] fix |
| 6 | Right armoured sleeve into chest armour | whole action | 49 / 135 at f21 / 81 | 11 of 135 at f21, 19 of 81 at the end | Arm pressed to his side; stays in the corpse pose | [ ] benign [ ] fix |
| 7 | Left armoured sleeve into chest armour | whole action | 101 / 213 at f21 / 15 | 33 of 213 at f21, 0 at the end | Arm pressed to his side during impact | [ ] benign [ ] fix |
| 8 | Left arm hard kit into chest armour | f15-27 (0.5-0.9 s) | 0 / 269 at f24 / 0 | 38 of 269 at f24 | Brief, at the moment of impact | [ ] benign [ ] fix |
| 9 | Shield below the floor | f27 | 0.57 mm deep | Not visible | Sub-millimetre | [ ] benign [ ] fix |

Not a clip: the dark, smooth upper sleeve that shows on both arms during the fall is the
armour's own material (Varangian_Armour_Torso) and is already visible in the approved standing
pose; a probe comparing f0 and f24 found no bare arm skin there (the arm skin mesh has no
upper-arm vertices). Evidence: `review/danish_death_physics_r2/clip_arm_probe.json`.

Generated by `review/danish_death_physics_r2/clip_review.py` (read-only on 646afdc4) into
`clip_review.json`; sampled crossing points are capped at about 150 per view.
