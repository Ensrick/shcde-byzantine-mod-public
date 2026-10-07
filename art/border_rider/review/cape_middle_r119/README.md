# R119 cape + round shield — middle/low-target lance thrust

**PROPOSED, author review pending.** New continuation of the approved R117/R118
pair; those actions stay unchanged. No sprite export, staging, install or game launch.

[Complete seven-view loop](middle_low_seven_views.mp4) includes the native sprite
camera and six surrounding views. The two-second action repeats three times at
30 fps, without bitmap interpolation. [Matched R118 comparison](middle_low_vs_r118.jpg)
shows the shallower shaft and longer forward travel. Close anatomy proof with
shield hidden is in [the motion review](../middle_low_stab_r119/README.md).

## Actual checks

- Native motion: 97 half-frame equipped checks, 3,038 protected bone comparisons,
  original fists/seat/legs exact; fresh scene preserves 50 meshes/UVs/weights and
  65 used material networks. Two discarded donor materials have verified zero users.
- Cape:90 settling + six 60-frame cycles = 451 raw samples. Wind/noise/pressure off;
  inherited R92 settings and collision setup. Existing round Chi-Rho shield reused.
- Selected cycle 5 loop is an explicit adjacent-cycle 3D fit; raw physics retained.
  Pins unchanged, seam zero, maximum fit displacement 76.37 mm. This is not a pure
  raw physics loop and does not alter sprite images to hide intersections.
- Raw peak armor intersections 242, fitted loop 239 triangle pairs. Arms, horse,
  spear, quiver and shield zero. Armor residuals are **not** called clear; the
  approved R118 loop had 186 and R117 had 348. Author may judge the visible result.
- Reopened raw and loop cloth audits pass: 451 raw / 61 loop samples, 13 enabled
  colliders, 21 protected displays retain materials/UVs. Generated seven-view bank
  has 420 hash-verified native images. Decode checks pass.

## Reproduce, repository root, hidden headless Blender 4.4

1. Open `art/border_rider/review/body_jab_r46/_work/Border_Rider_Body_Second_Jab_R46.blend`
   using `art/varangian/gear/run_blender.ps1`, script
   `candidates/shared_mount/build_middle_low_stab_r119.py`, `-ScriptArgs --checks-only`.
   Script paths here are relative to `art/border_rider/`.
2. Use `shield_swap_r117.py` on the new native motion, output
   `review/middle_low_stab_r119/_work/Border_Rider_Middle_Low_Stab_R119_Round_Shield.blend`.
3. `run_cape_action.ps1 -Shot middle_shot -Folder cape_middle_r119 -Baked <round-shield scene> -SpearInHand -FitLimit 0.13`.
   This performs capture, native bake, cycle probe, loop fit, fresh-file audits and media.
4. Run `verify_middle_low_stab_r119.py` on the motion scene; run
   `render_middle_views_r119.py -ScriptArgs middle_loop,cape_middle_r119` on
   `_work/segmented/middle_loop_fit.blend`, then Python `compose_middle_views_r119.py`.
5. `render_arm_proof_r119.py` uses the native round-shield scene for close diagnostic
   views only; no pose edits or scene save. Cape intentionally absent in that source.

Large native scenes/caches remain ignored. On this host the cape `_work` junction
uses `D:/CodexArtReviews/border_rider_review_scratch/cape_middle_r119`; a clean clone
needs prior source scenes plus rebuilt/transferred scratch. Receipts are normalized
to repository-relative paths, with dependent metadata hashes recomputed; native
blend/NPZ/image bytes are unchanged. Existing shared scripts still emit local absolute
paths when rebuilding; normalize receipts before committing a new review.

Next: author review of this complete action; separate high/middle variants and
native 18-phase attack-pair/target-height routing decision. No change to attack rate,
unit stats, installed assets or the approved round shield/coat options.
