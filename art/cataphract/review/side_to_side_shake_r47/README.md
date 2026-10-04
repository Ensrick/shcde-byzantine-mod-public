# Cataphract: side-to-side rare head shake — R47

Author correction: R46 looks like one jerk to one side; make it more of a shake. **This replaces only the shake candidate.** The gentle head-turn idle remains R46, and the rare-idle selector remains one shake per eight choices with at least four gentle choices between. No runtime installation or sprite export.

## Motion correction

One brief burst, **0.70–1.65 seconds**, inside the existing 3.6-second resting clip:

| Time | Signed displacement |
|---|---:|
| 0.70 | Center, 0 |
| 0.90 | First side, +1 |
| 1.15 | Opposite side, −0.9 |
| 1.40 | Smaller settling pass, +0.3 |
| 1.65 | Center, 0 |

Cosine easing makes each turnaround and the final recovery smooth. Head/neck displacement is zero outside this burst; there is no second shake event or continuing head sway beneath it. The GIF loops for inspection, not to specify in-game frequency.

The source is the installed human-authored horse `Idle`, complete neck/head chain at native frame 20, on the protected R43 scene. R46 reused the source's one-sided out-and-back path, including considerable nodding. R47 transforms each joint's source-relative rotation vector into the measured neutral horse frame and removes its pitch component, leaving coordinated lateral yaw/roll. The signed burst drives those vectors to **both sides**, with the existing 2.65 gain. The local translations, scales and original rest skeleton remain unchanged. This is an author-directed adaptation of a native idle pose, not a claim of a mocap shake or independently proven equine anatomy. Candidate-specific bounds remain unchanged.

Protected rider motion, original fists, arms, shield and mace carry, saddle seat coupling, approved R43 appearance and deeper team materials are unchanged. Rider/inherited cloak stay on the 3.6-second clock; horse body/legs/tail retain the native 1.8-second clock. R46's render-time pose-freezing and post-render matrix guard remain active.

## Reproduce

The current source scene/hash comes from `art/horse/kenchoo_coats/darker_black_r43/receipt.json`. Source-relative rider samples and native cloak cache remain the inputs recorded in R46. Copy its ignored `_work/source_motion.json`, or regenerate it with R44's `extract_motion.py` as documented in R46.

```powershell
New-Item -ItemType Directory -Force art/cataphract/review/side_to_side_shake_r47/_work
Copy-Item art/cataphract/review/separate_head_idles_r46/_work/source_motion.json art/cataphract/review/side_to_side_shake_r47/_work/source_motion.json
python art/cataphract/review/side_to_side_shake_r47/check_policy.py
& art/varangian/gear/run_blender.ps1 -Script art/cataphract/review/side_to_side_shake_r47/render.py -ScriptArgs '--verify-only' -Tag cat_shake_r47_verify -TimeoutSec 600
& art/varangian/gear/run_blender.ps1 -Script art/cataphract/review/side_to_side_shake_r47/render.py -Tag cat_shake_r47_full -TimeoutSec 1800
python art/cataphract/review/side_to_side_shake_r47/compose.py
# Inspect all QA pages, including both extremes, settling and recovery.
python art/cataphract/review/side_to_side_shake_r47/finalize_review.py
```

Review uses native Cycles/hoplite-b materials/lighting: full-mount quarter view and opposite-side head close-up. Check all 72 times at 50 ms steps; render at 150 ms intervals with finer 50 ms samples throughout the burst. Both GIFs preserve the actual 3.6-second duration. Receipts identify the actual images, input hashes and preservation coverage. Local derived renders remain ignored under the existing horse-source policy.

The existing cloak bake is replayed, not newly simulated. Inherited cape/torso contacts, fresh physics, alternate weapons/shields and full appearance-combination clearance remain pending. R46 documents the eventual whole-clip Cataphract carrier/runtime integration: do not put this rare shake into the existing repeated/reversed twelve-phase idle table. Numerical checks do not grant author approval; this remains PROPOSED for visual review.

## Repeatable lesson

An out-and-back excursion is not a side-to-side shake. A signed timing curve also does not prove that the chosen rig axis produces lateral motion. Inspect the donor's rotation in the actual horse frame, measure the evaluated head direction at both extremes, and check the smaller settling pass and center recovery. The final receipt checks actual head yaw from the evaluated world matrices, alongside rendered-frame inspection and the existing post-render pose guard. These are checks of this fitted candidate, not universal equine limits.

## Completed review, author verdict pending

All four QA pages inspected across the complete 3.6-second loop in both cameras, including both extremes, smaller settling pass and return to center. **72 motion checks and 74 fresh image pose checks passed**, with zero protected rider-basis, non-head horse-basis and post-render pose drift. Actual head yaw reaches −16.86°, +15.19°, then −5.08°, and returns to center. Source appearance, geometry/UVs/weights, rest skeleton and materials restore unchanged. Both GIFs decode to exactly 3.6 seconds. Inherited cape/torso contacts reach 16 triangle pairs, with zero sampled cape/horse, cape/hind-barding and cape/shield pairs; this is not full collision certification. `review_receipt.json` records the recipe hashes, measured coverage and deferred work. Motion remains PROPOSED.
