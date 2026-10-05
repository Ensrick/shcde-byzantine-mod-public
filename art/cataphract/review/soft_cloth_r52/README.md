# R52: flexible, slower flowing cape and plume

Author direction: the plume looked stuck; show more of the cape; slow/smooth
cloth physics rather than making either garment stiff. The previous R51 is
preserved as a checkpoint, not treated as approval of those cloth settings.

Source assembly is R51's verified animated preview, hashed in `case.json`.
Its armor, horse/rider gait, original guarded grips, texture/UV/color branches
and all equipment remain protected. Only cape/plume secondary motion changes.

The plume's distributed guidance falls from 0.35 to 0.04, internal springs
are disabled, and bending stiffness falls from 0.22 to 0.055. Its 11 actual
root vertices remain attached. Drag and inertia are tested separately from
bending stiffness: the current plume trial uses 0.12 kg nominal mass, air drag
2.0, structural damping 18 and shear/bending damping 12. These are local Blender
solver values, not a general plume recipe. The cape returns to a flexible native simulation
(bending 0.055, guidance 0.16, 15 sewn roots), rather than R51's 45% excursion.
Native secondary motion is evaluated with actual Blender 4.4 Cloth, with helmet, body, saddle, horse and
the protected animated barding collision surfaces enabled as appropriate.

A smooth 3.2-second headwind variation supplies slow changing pressure instead
of random noise/turbulence. This spans four unchanged native horse strides.
Solver time scale remains 1.0; slowing a timestep is not itself proof of visibly
slower cloth. Final sampled native motion is closed explicitly and temporally
smoothed relative to the original carry targets with unit gain: 12 cyclic
binomial passes for the cape and 6 for the plume remove rapid variations while
leaving the mean drape and slower motion intact. Smoothing does
not apply R51's amplitude multiplier. Raw and final data stay separate.

The initial flexible trial was rejected for 248 mm cape and 85 mm plume seam
drift. It is retained under `first_flexible_trial` on D:. The second trial uses
six full settling wind cycles and lower wind peaks: its cape seam is 83.63 mm,
but its plume seam is 104.02 mm, so only that cape is retained. A third plume-only
trial (0.055 kg, goal 0.04, bending 0.055) still has a 125.46 mm seam and is rejected.
Raw data and settings remain under `second_flexible_trial` and
`third_flexible_trial` on D:. The fourth plume-only trial increases drag and
inertia without reinstating the stiff distributed supports or internal springs.
Its native seam is 64.89 mm and passes the unchanged plume limit. Native pinned
root errors are below 0.00001 mm for both garments; final loops close exactly.
The final residual ranges are 231.16 mm cape and 294.58 mm plume; residual RMS
second differences fall from 23.79 to 1.00 mm for cape and 15.76 to 1.13 mm for
plume. These measurements describe this candidate and do not establish visual
quality or author approval. Temporal filtering necessarily removes high-frequency
excursion: unit gain means no separate amplitude multiplier, not identical
maxima before and after filtering. Loop-closure limits remain
150 mm cape / 80 mm plume; exceeding them is not hidden by threshold changes.

Keep the saved wind's original orientation as the basis before applying a small
world-axis yaw. Replacing only one Euler component can reverse a field that was
aligned with a track quaternion. The candidate asserts the starting headwind
direction before simulation. An early simulation was stopped before output to
correct this basis; it is not a review candidate.

Headless reproduction from the repository root:

```powershell
$taskPython='C:/Users/danjo/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe'
& art/varangian/gear/run_blender.ps1 -Script art/cataphract/review/soft_cloth_r52/simulate.py -Tag cat_r52_soft -TimeoutSec 1200
& $taskPython art/cataphract/review/soft_cloth_r52/prepare_cache.py
& art/varangian/gear/run_blender.ps1 -Script art/cataphract/review/soft_cloth_r52/render.py -Tag cat_r52_render -TimeoutSec 1800
& art/varangian/gear/run_blender.ps1 -Script art/cataphract/review/soft_cloth_r52/render.py -Tag cat_r52_baseline -TimeoutSec 1200 -ScriptArgs @('--baseline')
& art/varangian/gear/run_blender.ps1 -Script art/cataphract/review/soft_cloth_r52/render_quarter.py -Tag cat_r52_quarter -TimeoutSec 1200
& $taskPython art/cataphract/review/soft_cloth_r52/compose.py
& art/varangian/gear/run_blender.ps1 -Script art/cataphract/review/soft_cloth_r52/verify.py -Tag cat_r52_reopen -TimeoutSec 240
```

Output root: `D:/CodexScratch/shcde-byzantine-mod/cataphract/soft_cloth_r52`.
Fixed production cameras show the complete cape from behind and the
helmet plume in profile. A third close rear-quarter camera reveals the plume
sideways flex hidden in side profile; it reopens the saved actual assembly. Previews sample the 40 FPS source at 20 FPS and retain
the actual 3.2-second duration. Native geometry/guard checks cover every source
frame; output sampling does not change the saved action's timing.

The selected capture combines the exact cape array from the second trial with
the fourth trial plume. `physics_settings.json` records the selection, and the
cape was checked with `numpy.array_equal` against the retained raw second trial.
Both use the same wind, collision geometry and six-cycle settling period. The
full `simulate.py` command uses the selected parameters for both. `--plume-only`
is an optimization requiring the existing cape capture, not the first-run command.

## Local process finding

For a request to slow/smooth cloth, first separate flexibility, damping and
timing. Raising bending stiffness, distributed goal weights or internal spring
support can suppress visible motion over the entire free span. Keep genuine sewn
roots, verify their locations, and test drag/inertia separately. Retain the raw
physical trajectory beside any filtered display cache, report filter and seam
corrections explicitly, and inspect complete fixed-camera timelines. Render all
of the requested garment; a side view that hides the cape cannot answer cape
feedback. This is a local candidate procedure, not a universal cloth recipe.

The 128-frame secondary loop repeats the protected 32-frame gait four times.
Sprite/carrier timing for this longer loop must be implemented and reviewed
separately before any export; the preview does not establish runtime support.

Status: complete local 3.2-second production preview inspected; author review
pending. The saved actual animation is reopened and checked at all 129 source
samples. Coverage: 128 main renders, 64 close rear-quarter plume renders, 97
other mesh signatures retained; cloth UV/topology/material signatures preserved.
Render-time pose drift is zero. Exact counts and media hashes are in
`review_receipt.json`; local visual observations and limits are in `changes.md`.

- [Complete rear cape loop](D:/CodexScratch/shcde-byzantine-mod/cataphract/soft_cloth_r52/review/cape_soft_r52.gif)
- [Plume rear-quarter loop](D:/CodexScratch/shcde-byzantine-mod/cataphract/soft_cloth_r52/review/plume_quarter_soft_r52.gif)
- [Plume side profile](D:/CodexScratch/shcde-byzantine-mod/cataphract/soft_cloth_r52/review/plume_soft_r52.gif)
- [Cape before/after](D:/CodexScratch/shcde-byzantine-mod/cataphract/soft_cloth_r52/review/comparison_cape.gif)
- [Plume before/after](D:/CodexScratch/shcde-byzantine-mod/cataphract/soft_cloth_r52/review/comparison_plume.gif)
- [Saved animated scene](D:/CodexScratch/shcde-byzantine-mod/cataphract/soft_cloth_r52/Cataphract_Soft_Cloth_R52_Preview.blend)

Preview GIFs are reduced to 480 px for sharing; original production frames are
640 px for the two main cameras and 480 px for rear-quarter plume. The fixed
baseline cameras render R51's original 32-frame loop and repeat it four times
for a same-duration comparison, with unchanged horse/body clocks. No sprites exported or game changes.


## Author verdict — 2026-10-04

“Excellent, next!” accepts the shown R52 walking cape/plume review.
See `author_approval.json` for the exact shown assembly and deferred integration.
The receipts above retain their pre-verdict PROPOSED status as historical evidence;
this verdict does not approve unrelated actions or loadouts.
