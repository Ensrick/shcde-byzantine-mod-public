# Icon Bearer R87: run on the current outfit

Author: "Excellent, next!" (2026-10-05, after the R86 walk). The Bedouin healer carrier RUNS on an
ordinary move (state 101) and walks only with a walk flag (`art/hoplite/CARRIER_BEDOUIN_HEALER.md`), so the
run is the gait seen most. Status: **R87 REJECTED by the author 2026-10-05; current candidate is R88 below.** No sprites or game files.

## Choices

- Donor: Quaternius UAL1 `Sprint_Loop` (CC0) at a 900 ms cycle (27 frames at 30 fps), the donor and
  cadence the author approved for the Hoplite run (`art/hoplite/APPROVALS.md`, run round 2, "that'll do";
  the B3 jog was rejected for bounce). Consistent gait between units that run together.
- Carry: identical to the accepted R86 walk (standard upright, fist at chest height, 32 cm lower on the pole
  than the idle grip, R64 palm mount turned about the pole).
- Torso: 8 deg forward lean (spine only, gaze held at the alert's); keep shares core/legs 1.0, spine .6,
  neck .4, right arm .4 of the donor swing.
- Sword: the alert's low carry put the tip 7 cm under the ground in the sprint (rejected body build
  `.bak.v1`). The run adds 5 deg shoulder lift and 35 deg elbow flexion on the right arm; lowest blade point
  now 0.32 m. Mount in the hand unchanged.
- Cloth: the R86 cloth stage unchanged (R85W cape solver and R84D banners copied verbatim).

Tools: the R86 scripts, generalised by spec (`build_walk_r86.py` SPECS `icon_bearer_run_r87`; the walk
spec reproduces R86 unchanged), `bake_walk_cloth_r86.py`, `render_walk_r86.py`, `audit_walk_r86.py`,
`compose_walk_r86.py`.

## Cape for the run (changed from R85W, author review pending)

The run cannot keep the R85W cape inputs unchanged: on the treadmill body the sprint's leg strikes made
the free hem fling and collapse differently every cycle, so no loop existed. Measured best loop seams
(cape RMS at the best 27-frame window vs its typical frame step), every variant on the same body:

| Variant | Cape inputs | Cycle-to-cycle RMS | Best seam | Verdict |
|---|---|---|---|---|
| A `icon_bearer_run_r87` | R85W verbatim (wind 5 / Flow 0, air 1) | 305-411 mm | 150 mm vs 43 | rejected: pops every loop |
| B `..._r87b` | banner headwind 65 / Flow 1 | 123-240 mm | 99 mm vs 34 | rejected (stopped after cape) |
| C `..._r87c` | headwind + air drag 5 | 164-189 mm | 115 mm vs 29 | rejected (stopped at frame 137) |
| D `..._r87d` | headwind + air drag 10 | 43-63 mm | 27 mm vs 26 | good seam; audit found the cape through the scabbard at 3/14 frames (up to 280 pairs) |
| **E `..._r87e`** | D + the actual scabbard surface as a cape collider | 31-45 mm | **23 mm vs 26** | **candidate** |

The headwind stands in for the air a runner meets (the treadmill body does not travel); it is the
same field the banners already use. Air drag is velocity damping only: no position goals, rest
blend or loop blending. Remaining Cotton settings, sewn neckline and the five body colliders are R85W's.
The scabbard collider lives in a new collection (`IB_R87_Run_Cape_Colliders`); R85W's is untouched.

## Results (E)

Candidate: `D:/CodexArtReviews/icon_bearer_run_r87e/icon_bearer_run_r87e_LOCAL.blend`, SHA-256
`27c7456c7f434e653863fba4a27f67c60bc21c5412be71656f7667682d1df476` (keep its `blendcache_` folder);
body `0d0dd42a...`. Review loop frames 99-126. Media: `run_review.gif` (real time, four views),
`run_sheet_{quarter,side,rear,game}.png` (all 27 decoded frames), receipts beside them.

| Check | Coverage | Result |
|---|---|---|
| Feet | 32 samples | drift 0.0 mm, pelvis drop 5.1 mm; stride 4.15 m a cycle (as the approved Hoplite sprint) |
| Torso | 32 samples | lean 6.1 deg after the 8 deg spine target with gaze held |
| Left grip | 32 samples | wrist 1.0-2.6 deg (kit measure) |
| Standard | 32 samples | butt 73-215 mm off the ground; pole grazes the left sleeve cuff at 6 samples (at most 12 triangle pairs) |
| Sword | 32 samples | lowest point 0.32 m; no contact with legs, feet, body or sleeve |
| Sewn edges | every run frame | cape .0006 mm, banners .0012 mm |
| Cape vs body and gear | 14 sampled frames | 0 pairs with body, lamellar, arms, sleeves, legs, boots, sword, scabbard, hanger, standard, helmet |
| Cape self-contact | same frames, raw | at most 96 pairs (sprint folds; walk 17, accepted R85W cut 57) |
| Loop seam | frame 99 vs 126 | cape 23 mm RMS / 78 mm max; banners 0.6-0.8 mm |

Visual review (agent): all 108 frames opened (four views x 27). The cape streams behind and swings with
the stride, the standard stays upright, the sword is carried forward (level at the forward swing, angled
down at the back swing), banners sway. Author review pending.

Open: the 4.15 m stride vs the game's travel per run cycle (runtime travel matching, open for the Hoplite
too); the carrier doc estimates ~1.2 s per healer run cycle, the art follows the Hoplite's approved 0.9 s.

## R88 (after the author's R87 rejection)

Author on R87, 2026-10-05: "Body upright and banner upright while running isn't working. Have him carry the
banner at an angle such that it wouldn't risk getting the butt of it stuck on the ground while he moves, and
lean forward while running. Use the sprint animations so it doesn't look like he's frolicking. The jog is
terrible." Status: **R88 ACCEPTED by the author 2026-10-05: "Excellent! Next?"** (3D motion and cloth; not a FINAL or sprite export).

Changes (spec `icon_bearer_run_r88` in `build_walk_r86.py`):
1. Sprint_Loop at its own 0.667 s (20 frames at 30 fps), not slowed to 0.9 s.
2. The donor's own sprint posture kept (it leans 41.49 deg; R87 straightened it to 6), eased
   to a 25 deg lean with the eyes up ahead (gaze -8 deg); spine and neck keep all of the donor's motion.
3. Standard tipped 30 deg top-forward; the butt trails behind and stays 95-289 mm
   off the ground. Fist 8 cm further out and 4 cm higher than the walk carry so the tipped pole clears the forearm.
4. Sword: the sprint's knee drive rises to hip height, through a low blade (rejected body builds `.bak.v1`-`.bak.v4`
   in `D:/CodexArtReviews/icon_bearer_run_r88/`). Right arm abducted 20 deg, shoulder 30 / elbow 60 deg flexion,
   15 percent of the donor's arm swing: carried out to his right side and forward, lowest point 0.74 m.
5. Cape: R87e's run inputs (banner headwind, air drag 10, scabbard collider).

Candidate `D:/CodexArtReviews/icon_bearer_run_r88/icon_bearer_run_r88_LOCAL.blend`, SHA-256 `fc83c15a1ceffdceb11d55a7408f71b8e5fe8262b6e80851c33241868ef0a1ab`;
loop frames 121-141; media `run_review.gif`, `run_sheet_*.png`.

| Check | Result |
|---|---|
| Feet | drift 0.0 mm, pelvis drop 5.1 mm, stride 4.147 m a cycle |
| Left grip | wrist 0.7-7.81 deg (kit measure) |
| Sword vs body, legs, feet, sleeve, head, helmet, beard, lamellar | 0 at all 32 samples |
| Pole vs left sleeve cuff | at most 36 triangle pairs, 12 of 32 samples (cuff beside the gripping fist) |
| Cape vs body and gear, 11 sampled frames | 0, except 18 pairs with the right sleeve at frame 141, the seam frame outside the shown loop |
| Cape self-contact | at most 52 raw pairs |
| Loop seam | cape 34.9 mm RMS vs 31.41 mm frame step; banners 2.3-3.6 mm |

Visual review (agent): all 80 frames opened (four views x 20). Author review pending.
