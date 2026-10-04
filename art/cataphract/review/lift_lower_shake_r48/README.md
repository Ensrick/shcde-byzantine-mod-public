# Cataphract: lift and lower through the rare head shake — R48

Author direction: lift the head and bring it down while shaking. Separate motion candidate; no sprite export or game installation. R47's lateral shake, R46's gentle-turn idle and rare selector remain separate. Protected R43 appearance, rider pose/fists/equipment, 3.6-second rider clock and 1.8-second horse body clock are retained.

## Added motion

The shake still crosses to both sides at 0.90 and 1.15 seconds, makes a smaller settling pass at 1.40, and centers laterally at 1.65. Add a separate coordinated lift/lower envelope:

| Time | Lift amount |
|---|---:|
| 0.50 seconds | Neutral, 0 |
| 0.85 | Lifted, +1 |
| 1.20 | Lowered through the shake, −0.65 |
| 1.50 | Recovering, −0.20 |
| 1.80 | Neutral, 0 |

Cosine easing preserves smooth turnarounds. The pitch direction and amount come from the native horse `Idle` frame-20 neck/head rotation vectors, transformed into the measured neutral horse frame. Sum their pitch components, multiply by 2.2, and distribute this total across Neck1/Neck2/Neck3/Head at .28/.20/.12/.40. This lifts the head through the full fixed-length neck chain rather than translating a detached head or rotating only the poll. Add the distributed pitch vector to R47's lateral vector before converting to each joint's local quaternion. All local translations/scales and the original conservative candidate bounds remain intact. This is an author-directed adaptation of the human-authored native idle, not a claim of filmed/mocap motion or universal equine anatomy.

The body keeps its previous tempo. Original fingers, rider arms, seated root coupling, mace, shield, materials, mesh/UV/weights and skeleton are protected. Existing native cloak bake is replayed; new physics is not part of this correction. Inherited cape/torso contacts, barding/plume physics, alternate equipment clearance and eventual sprite/carrier/runtime integration remain pending.

## Reproduce and inspect

The protected R43 scene/hash is resolved through `art/horse/kenchoo_coats/darker_black_r43/receipt.json`. Rider samples and cloak cache are the same verified inputs as R47. Regenerate missing rider samples with R44's extractor as documented in R46. The final height comparison also uses R47's local `_work/observations.json`, validated against its public manifest hash; reproduce the complete R47 review if those local observations are absent.

```powershell
New-Item -ItemType Directory -Force art/cataphract/review/lift_lower_shake_r48/_work
Copy-Item art/cataphract/review/side_to_side_shake_r47/_work/source_motion.json art/cataphract/review/lift_lower_shake_r48/_work/source_motion.json
python art/cataphract/review/lift_lower_shake_r48/check_policy.py
& art/varangian/gear/run_blender.ps1 -Script art/cataphract/review/lift_lower_shake_r48/render.py -Tag cat_lift_shake_r48_full -TimeoutSec 1800
python art/cataphract/review/lift_lower_shake_r48/compose.py
# Inspect all four QA pages: lift, both sides, lowering, settling and recovery.
python art/cataphract/review/lift_lower_shake_r48/finalize_review.py
```

Checks cover all 72 times at 50 ms steps, including protected rider bases, non-head horse body bases, the native arm guard and existing cape-contact reports. Render 39 phases from two fixed cameras (full mount and opposite-side horse-head close-up), with 50 ms samples through the shake and additional lift/recovery phases. All 78 fresh images must pass R47's actual post-render matrix guard, preventing Blender action reevaluation from erasing the correction. GIF durations preserve the 3.6-second loop. Native Cycles/hoplite-b lighting is unchanged; derived media stay local/ignored under the existing source policy.

The final receipt checks actual evaluated head direction on both sides, plus head-joint height against R47 at matching horse/rider phases. This distinguishes a real lift/lower correction from ordinary horse body bobbing or a signed timing curve with no actual visible motion. Check rendered geometry and full recovery too; numerical passes do not replace the author's visual verdict. Rare selection remains the prepared offline policy: one shake per eight choices, at least four gentle choices between. It is not yet installed in the actual game runtime.

## Author approved the shown clip, 2026-10-04

Author: “Ok, good. Next animation”. See `author_approval.json` for the exact shown-assembly scope and outstanding work. The following numeric receipt was recorded before that verdict.

## Completed review evidence

All four QA pages inspected through the complete 3.6-second clip in both cameras. **72 motion checks and 78 fresh post-render pose checks passed**, with zero protected rider-basis, non-head horse-basis or render-time pose drift. Compared with R47 at the same horse/rider phases, the head joint rises 4.36 cm at 0.85 seconds, lowers 3.23 cm below the old pose at 1.20, and returns exactly to the prior pose at 1.80. Both lateral extremes and the smaller settling pass remain visible and measured. Geometry/UVs/weights, rest frames, materials and source hash restore unchanged; both GIFs decode to exactly 3.6 seconds. Inherited cape/torso contacts still reach 16 triangle pairs; sampled cape/horse, cape/hind-barding and cape/shield contacts remain zero, without claiming complete collision freedom. Recipe hashes and pending work are in `review_receipt.json`. Motion remains PROPOSED.
