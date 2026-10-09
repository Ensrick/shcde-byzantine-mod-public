# R37 arm-driven digging review

Author correction, 2026-10-08: "He needs to thrust the shovel in with his arms more. Use the arms."

The selected D scene is `out/hoplite_arm_thrust_r37_d.blend`, with immutable
`recipe_d.json`. Its SHA256 is
`5839770ac2f3922b09c6f91df553d9630171c0b7555226d7b8a65e6f8c3f3463`.
The complete native loop is 6.45 seconds, 60 fps, frames 1–388, 775 full/half keys.
Review: `../../review/dig_arm_thrust_r37/review_d/dig_arm_thrust_r37_4view.gif`.
Exact current evidence is pinned in `../DIG_CURRENT.json`.

The old axial shaft feed brought the right hand toward the shoulder and folded
the elbow. D changes the tool path around the fixed lower-hand grasp, then feeds
the blade diagonally forward/down. Actual contact→burial is 1.1333–2.3s: the
chest, pelvis and both shoulders remain steady, both hands descend 8cm, the
right elbow moves 10.56cm anatomically forward and 7.58cm down, and its flexion
falls 65.02→44.76°. The original blade reaches 8cm below the ground plane.
These are saved-scene measurements; author assessment of force and appearance
remains pending.

Both entire hand-to-shovel matrices, grip stations and fingers remain fixed.
No rest, mesh, weight, material, bone-length, wrist-offset or physical-cap edit
was made. The source-native helpers in `reference/` retain R36 byte identities.
All 775 independently reopened full/half mechanical samples pass. A complete
actual-surface check and production pixel review report equipment limitations
separately; a mechanical pass is not clothing acceptance.

The burial-only C test established the connected arm stroke. D retains it and
adds an explicit 0.55s tool/body rejoin 2.30–2.85s before the lower-hand lever,
lift, short dump and empty recovery. The immutable raw renderer uses a coarse
lever label; assembled caption bands identify the already declared rejoin.
Native pixels and recipe are unchanged. The original mechanical report's
coarse-phase refusal is preserved beside the corrected JSON classification.
The original 3mm lever-fulcrum gate and all physical gates remain intact.

Development failures are recorded in `FAILURE_REVIEW.md`; they are not current
motion candidates. R36 AO remains preserved and author rejected for insufficient
arm contribution. No accepted dig/fill shared bank or game change follows from
this review. The dense body-only stage is CANDIDATE_UNAPPROVED.

Rebuild with Blender 4.4 headlessly, from the repository root, using the saved
recipe and fresh output names:

```powershell
& 'C:/Program Files/Blender Foundation/Blender 4.4/blender.exe' -b -t 6 --python-exit-code 1 -P art/hoplite/actions/dig_arm_thrust_r37/build_cycle.py -- --recipe-json art/hoplite/actions/dig_arm_thrust_r37/recipe_d.json --out-scene art/hoplite/actions/dig_arm_thrust_r37/out/d_regenerated_FRESH.blend --out-report art/hoplite/actions/dig_arm_thrust_r37/out/d_regenerated_FRESH.json
```

The publication manifest records
the precise native render/assembly regeneration commands and cache prerequisites.
Use original upstream PBR cache restoration with pinned map hashes before
rendering in a clean checkout. Review media comprises 104 sampled times from
four fixed cameras; native mechanics cover 775 times and surface checks 388
integer frames. Skipped production pixels have not been inspected.
