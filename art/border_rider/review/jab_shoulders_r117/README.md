# R117 - low jab with deeper recoil and a shoulder turn

Author, 2026-10-06, on the R113 six-angle melee video: "He needs to recoil the
weapon back more and turn his shoulders out and in to make the strike more
convincing." R47 already drew the hand to the native shoulder limit (-60 deg),
so the extra recoil comes from the torso.

`candidates/shared_mount/straight_jab_r117.py` + `build_straight_jab_r117.py`,
run on the R46 source scene (`review/body_jab_r46/_work/...R46.blend`), the same
procedure as R47: per-frame R46 spine restore, body overlay, bounded native
right-arm solve along the straight spear line, linear keys. Changes from R47:

- Draw point 10 cm further back (a first trial at 18 cm stopped 16 cm short at
  the shoulder limit and bent the stroke).
- Shoulder turn over the three spine joints: -24 deg out on the wind-up, +14 deg
  in through the strike, back to 0 on the recovery (with R47's -12/+4 deg lean).

Result (`build_receipt.json`): recoil 11.5 cm deeper than R47; forward stroke
73 cm (33% longer than R46); spear pitch -8.2 to
-7.8 deg, no sideways sweep; spine overlay up to 9.4 deg per joint
(limit 11; R47's was 4.5); every protected bone unchanged (3038 comparisons).
The turn bows the hand path 6.7 cm off the straight line mid-stroke
(tip 7.0 cm); R47's 6/7 cm limits are 7.5/8.5 cm here, judged by eye.

`shield_swap_r117.py` mounts the approved round Chi-Rho shield as R51 did
(`_work/...R117_Round_Shield.blend`). Cape: `review/cape_jab_r117/`, six angles:
[jab_loop_six_views.mp4](../cape_jab_r117/jab_loop_six_views.mp4).
**3D-APPROVED, author 2026-10-07: "Great!"** Not exported or installed.
