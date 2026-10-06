# R91 / R91b - larger teardrop shield sizes for the Border Rider

> **Rejected by the author 2026-10-05: "I changed my mind on that shield, keep him with a round shield. This one clips too much." The Border Rider keeps the round Chi-Rho shield; R90/R91 stay as history only.**

Author, 2026-10-05: "That teardrop shield is too small" (R90, 70 cm face height).
R90's search only covered 67-70 cm, so 70 cm was the largest size tried, not a
chosen look. Same donor (`almond_kite/chi_rho_gold`), forearm carrier and anchor
as R90; the approved rider pose, fists, bow, horse and materials are protected
(geometry and material signature guards pass in both runs).

- `measure_teardrop_r91.py`: the Cataphract carries this shield at **1.17 m x
  0.53 m** in its donor scene (`cataphract_teardrop_measure.json`). Its Kenchoo
  horse is 1.909 m tall against 1.792 m here, so the scales are close, not equal.
- `teardrop_size_r91.py`: 0.85 / 1.00 / 1.17 m, tip-out pitch 0-18 deg, face
  clearance 4-12 cm. 64 samples per candidate (eight stationary aims x eight
  phases); zero contact required against bow, string, arrow, horse, torso and
  **legs/skirts** (new; R90 did not test legs). 70 cm still passes under this rule.
  Every larger size failed only in the **forward** aim: the shield tip enters
  the horse's neck at the draw (t = 1.83-2.33 s). `size_options_r91.jpg`.
- `teardrop_clear_r91b.py`: adds a grip slide (the board moves toward its own
  top along the forearm; rest-pose tip rise verified). Results
  (`clear_sweep_r91b.json`, `size_options_r91b.jpg`):

| Size | Result | Fit |
|---|---|---|
| 0.85 m | passes, 24 passing fits | slide 4 cm, pitch 0, clearance 4 cm |
| 1.00 m | passes, 1 passing fit (edge of grid) | slide 20 cm, pitch 0, clearance 8 cm; top covers the face from the side |
| 1.17 m | fails | best: 3 forward samples, horse 284-290 triangle pairs |

Coverage is stationary shooting only: riding aims, gaits, lance attacks, deaths,
and the R89 cape (baked with the 70 cm board) are not checked at these sizes.
State: PROPOSED, author size choice pending, not installed.
