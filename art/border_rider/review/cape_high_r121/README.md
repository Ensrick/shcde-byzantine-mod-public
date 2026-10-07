# R121 high-target lance thrust: cape and round shield

PROPOSED, author review pending. R120 medium was approved: "Perfect! Next?".
This high attack raises the shaft to 13-14 degrees upward and retains recoil,
shoulder turn, lean and full recovery. No sprites, installation or game launch.

[Complete seven-view loop](high_seven_views.mp4), three repetitions at native
30 fps, includes the sprite camera and six surrounding views.
[Matched medium/high comparison](high_vs_r120.jpg) uses the same camera
and extension phase. [Motion proof](../high_stab_r121/README.md) includes
close arm-chain views; the shield is hidden only for those diagnostics.

## Scope and checks

- Fresh native motion: 97 half-frame equipped checks, 3,038 protected local
  bone comparisons; source meshes/UVs/weights/material slots (50) and all
  65 used material networks preserved. Original fists, seat and legs exact.
  Maximum joint speed 578.52 deg/s vs inherited
  700 fixture ceiling, not universal clinical ROM or smoothness certification.
- Scoped local cape input fitter replaces the original radial-union
  projection for this action only. Original trial requested 22.67 cm and
  was rejected. Local nearest-surface projection requests 9.86 cm, neckline
  3.43 cm, within unchanged 13-cm / 5-cm limits. All initial fitted points
  verified outside the body hulls. Pattern topology and UVs retained; all
  native cloth collision geometry and settings preserved.
- 90 settling frames plus six 60-frame native cycles = 451 raw samples.
  Wind/noise/pressure off. Selected cycle 5, explicit adjacent-
  cycle 3D fit, maximum 17.40 cm, pins and seam zero.
  Raw physics retained; no bitmap repainting/interpolation to hide overlaps.
- Raw last-cycle peak triangle contacts {'armor': 335, 'arms': 0, 'horse': 0, 'quiver': 0, 'spear': 0, 'shield': 0}; fitted
  loop {'armor': 366, 'arms': 0, 'horse': 0, 'spear': 0, 'quiver': 0, 'shield': 0}. Armor intersections are disclosed, not clear.
  Arms, horse, spear, quiver and shield have zero sampled contacts.
- Fresh raw/loop audits verify 451/61 cloth samples, 13 enabled colliders,
  and 21 protected display meshes with material slots and UVs preserved.

Native input fitting and looping are distinct measurements. Neither a
sampled pass nor a previous approved source proves animation quality.
The armor intersection gate remains failed in the manifest; the author
judges visible quality from the complete rendered action.

## Reproduce, repository root

1. Hidden headless Blender4.4 via art/varangian/gear/run_blender.ps1 on
   protected review/body_jab_r46/_work/Border_Rider_Body_Second_Jab_R46.blend,
   script build_high_stab_r121.py, --checks-only. Paths below are relative
   to art/border_rider/candidates/shared_mount unless stated otherwise.
2. shield_swap_r117.py on new native motion to create the round-shield scene;
   compact_receipt_r121.py keeps sampled proof ignored and hash-linked.
   verify_high_stab_r121.py freshly checks the saved scene/proof.
3. run_high_cape_r121.ps1 -Shot high_shot -Folder cape_high_r121
   -Baked <round-shield scene> -SpearInHand -FitLimit 0.13. Scoped wrapper
   mantle_local_r121.py uses refit_local_mantle_r121.py; other prior recipes
   are unchanged. Capture, bake, cycle selection, loop and audits included.
4. render_high_views_r121.py on high_loop_fit.blend, arguments
   high_loop,cape_high_r121; then compose_high_views_r121.py.
5. render_arm_proof_r121.py on native round-shield motion;
   compose_proof_r121.py rebuilds close diagnostic sheets and comparison.

Large scenes/caches/probes remain ignored. This host's cape _work junction
points to D:/CodexArtReviews/border_rider_review_scratch/cape_high_r121;
a clean clone requires source scenes and rebuilt/transferred scratch.
New metadata paths are normalized with dependency hashes recomputed;
native scene/cache/render bytes remain untouched.

Next: author high-target verdict, remaining action review, native attack-
pair/height routing, eight-facing sprite export and user in-game QA.
