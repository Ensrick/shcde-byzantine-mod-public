# Varangian, Danish greataxe: animation checklist

Two-handed Danish axe, round shield strapped on the back, deeper red cloak. Required set and
column meanings: [ANIMATION_CHECKLIST.md](ANIMATION_CHECKLIST.md). Verdicts and hashes:
[APPROVALS.md](APPROVALS.md), [review/REVIEW_GATE.md](review/REVIEW_GATE.md). Updated 2026-10-07.

| # | Animation | In game now | Current-model 3D review | State | Next | Verified in game |
|---|---|---|---|---|---|---|
| 1 | Walk | B3 placeholder walk | Walk R3, upright (3aa4a532) | 3D-APPROVED: "Good, next" | Garment fit, then render and install | [ ] |
| 2 | Idle | B3 guard with breathing | Alert idle R1 (d804d1a9); relaxed idle R3 with the 70 degree axe turn (acd5f409) | 3D-APPROVED both: "Ok good, next!", "Good, next!" | Choose which loop fills the single native idle block (or build the rest/alert route, runtime/units/VARANGIAN_IDLE_ROUTE.md) | [ ] |
| 3 | Melee 1, overhead chop | B3 Danish chop | Overhead R9 (eb8ed8de) | 3D-APPROVED: "That should work"; author 2026-10-05: the two swings are enough | Render and install (R9's 4.21 mm recovery grip error and haft/armour contacts noted, not blocking) | [ ] |
| 4 | Melee 2 | B3 Danish cut | Horizontal chop R21 (9186157b) | 3D-APPROVED: "Good! Next" | Render and install | [ ] |
| 5 | Celebrate | B3 cheer | Victory cheer R1 (0f5d2d9f) | 3D-APPROVED: "Ok, good! next!" | Garment fit, then render | [ ] |
| 6 | Death A (disease) | B3 backward fall | Melee death R4 (fd93c652) without the blood splatter | Decided by the author 2026-10-06 | Render from R4 without blood | [ ] |
| 7 | Death C (melee) | B3 forward fall | Forward melee death R4 (fd93c652): eased chest-blow recoil, hang, slump, ragdoll fall; axe knocked loose | 3D-APPROVED 2026-10-06: "Excellent!" | Blood version R1 (96f7030a) awaiting verdict; phase mapping, render and install | [ ] |
| 8 | Death B (arrow) | B3 arrow death | Arrow death R2 (65680f6e): limp the instant the arrow hits, axe falls from his hands, back onto the shield | 3D-APPROVED 2026-10-06: "Excellent." | Render and install | [ ] |
| 9 | Ladder climb | none | [Full R3 climb with tucked axe](review_tools/danish_held_climb_r3/README.md). Right hand grips just below the head, 14 cm closer to the body than the prior wide trial. Left hand and both feet climb the two rungs. | PROPOSED 2026-12-08, author review pending. 289 sampled axe surface checks clear. The retained cloth and arm armor have some overlap. | Review the full ascent and carry. Final fitting and runtime ladder routing remain open. | [ ] |

Native coverage in game: 8 of 8 blocks (placeholder art), 0 of 1 ladder block. Current-model
approvals: 8 of 9 (walk, idle, both swings, celebrate, melee death, disease death = melee without blood).

## What is left (2026-10-05)

2. Melee death: blood version R1 for your verdict (the disease death is R4 without it).
3. Ladder climb: axe in the right hand just under its head, climbing with the left hand and both feet;
   bring the axe in close to the body (author 2026-10-07), then build the full climb.
   Stance R3 feet accepted 2026-10-07 ("The feet appear fixed!"); redo movements on it as directed.
4. Production, after the animations: choose which approved idle fills the native idle block,
   render the atlas from the approved scenes, install, then verify in game. Ladder climbing also
   needs its runtime route.

Also approved, outside the required set: sprint carry R8 (37bfc92b, "Ah, finally, good. Next
animation!"; the Swordsman has no run block, routing not recorded) and the deeper red cloak
colour R1 (f4a0a2b7).

## Arrow death (R2 motion): clipping review for the author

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

Death timing: the carrier plays phases 1-23 once at 3 updates each (40 Hz), then holds 24, so
about 1.7 s of motion. R2 falls in about 1.4 s and then settles for 4 s.

Generated by `review/danish_death_physics_r2/clip_review.py` (read-only on 646afdc4) into
`clip_review.json`; sampled crossing points are capped at about 150 per view.
