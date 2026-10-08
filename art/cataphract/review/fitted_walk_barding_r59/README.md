# R59: fitted walking horse armor, separate candidate

Status: **PROPOSED**, complete walking review and stated contact checks;
author movement/appearance verdict pending. No sprites, install or game launch.
Current user direction: next review after approving the R58 two-blow mace cape.
The handoff lists the fastened-top/hanging-cloth armor transfer before lance combat.
This correction covers walking only, using the protected approved R52 assembly.
R58 mace cape and all other approved actions remain untouched.

## Source and allowed changes

`case.json` freezes the inherited R57 recipe and exact inputs. R57 is an unfinished
trial, not an approval. The scene authority is the R52 walking receipt and its
recorded SHA-256 in `common_r57.py`. Preserve rider/horse poses, hands/grips,
materials, meshes/UVs outside the two armor panels and cape, head armor and plume.
The body uses the approved original human-authored Quaternius horse gait; this
round changes garments, not anatomy or an attack. No new donor retarget is claimed.

R57 carries the original Mameluke rigid-partition rule into the Cataphract's
refined simulation meshes. The top stays on its recorded horse-surface anchors;
the hanging panels use actual Blender 4.4 Cloth. This is not a verbatim transplant
of the Mameluke's later R51j native cache: its action and topology differ.

## Native armor trials and archive audit

Before the first simulation, the archive guard stopped because the inherited
`targets_walk.npz` lacked its rigid-target metadata. The preserved rerun-check
archive restores that metadata and exactly matches every coordinate of the
original baked target archive. See `target_input_audit.json`; no guard weakened.

The first .026 m collision-gap trial is rejected and retained on D: under
`trial_gap_026`: cycles 4/5/6 had worst seams 133.03/82.70/73.31 mm, all beyond
our unchanged 60 mm processing limit. This is not an accepted animation.

The second .022 m gap trial keeps mass, stiffness, damping, wind, pins and all
input target positions unchanged. The selected fourth-cycle window has front
16.225 mm / hind 19.984 mm raw drift. Full raw cycles remain separate. Selection
is the smallest maximum seam among cycles 4..6, measured before final render
geometry checks; a low seam does not establish motion quality or clearance.

`close_loop.py` explicitly fits that measured drift with the inherited half-cosine
start-anchored closure. Sewn top positions remain unchanged. No post-bake collision
pushout and no claim that the physical solve naturally repeats exactly.

## Cape on the changed armor

`simulate_cape.py` derives from the approved R52 native solver. The new armor loop
is a real enabled cape collider. Only the cape is re-simulated; the approved plume
cache is copied exactly unchanged. Cape gap .040 m, all R52 flexibility/drag/wind
settings retained, six 128-frame settling cycles. `prepare_cape.py` retains the
unchanged 150 mm native cape seam gate, explicit half-cosine fitting and the
twelve cyclic binomial smoothing passes on the deviations from the 32-frame
stride-phase mean. That mean is preserved, allowing the cape to follow gait-driven
armor movement without filtering away its clearance. Raw, closed/filtered, and
saved results are separate. Finished triangle contact tests must follow that
processing: raw solver clearance alone is insufficient.

## Reproduction and output

Run from the repository root, one hidden headless Blender job at a time via
`art/varangian/gear/run_blender.ps1`. Original scenes are hash-checked and never
saved. Large files remain at
`D:/CodexScratch/shcde-byzantine-mod/cataphract/fitted_walk_barding_r59`.
Inherited helper/module names retain R57 identifiers for traceability; they write
only this R59 output directory. Final actual scene will be
`Cataphract_Walk_R59_Preview.blend`.

Steps: bake.py (`gait=walk,extra_cycles=2`), select_window.py,
close_loop.py (`gait=walk,anchor=start`), simulate_cape.py, prepare_cape.py,
build.py (`gait=walk`), verify.py (`gait=walk`), analyze.py (`gait=walk`),
render.py (`gait=walk,mode=gif,views=quarter+flank`), compose.py.
Use plain Python for non-Blender scripts. Required dependencies are NumPy, SciPy
and Pillow. The bundled interpreter used here has NumPy/Pillow but lacks SciPy;
full armor analysis used the installed Python 3.13 launcher (SciPy 1.18.0, NumPy
2.5.1). `reproduce.ps1` accepts an interpreter and checks imports before a bake.
It was prepared from the stages actually exercised; the final wrapper has not
been run again end to end.

Do not export on a numerical pass. Author must review the whole-horse and flank
loops at actual timing. Other loadouts/actions and subframe or general anatomy
coverage remain outside this candidate.

## Finished-contact checks and smoothing failure

The original R52-style whole-residual smoothing was rejected for cape/armor
crossings at frames 67, 98 and 99 (514 triangle pairs; maximum depth 7.895 mm).
That scene, cache, measurements and incomplete renders are retained separately
on D: under `rejected_cape_filter`; they are not the shown final candidate.

The correction keeps the phase-averaged response over the four repeated native
strides, and smooths only its remaining residual. This changes the filtering
coordinate basis; it does not project vertices out of armor, apply an amplitude
multiplier, increase pin stiffness or change the simulation's collision setup.
The finished candidate is re-opened and tested again. `gate_receipt.json`:

- 33 actual finished armor samples: zero horse-leg triangle contacts and no
  tested armor/edge points inside the horse; original anatomy selection nonempty.
- 128 cape samples: zero armor/edge triangle contacts and no cape vertices below
  the checked armor top; this includes the failed original neighborhoods.
- 129 native arm-guard samples: zero faults; 33 protected visible objects and
  both source armatures compared at 129 frames without any geometry/pose change.
- Reopened cape matches the chosen filtered cache within 0.00012 mm; the original
  plume matches its approved saved cache to the same float precision, and its
  cached array is copied bit for bit. Head armor remains unchanged.
- The retained fit-distance heuristic passes without changing its 46 mm limit:
  front max 34.353 mm, hind max 44.099 mm.

After only the cape filter changed, every saved horse/armor/head/edge/triangle
array was exactly equal to the independently analyzed first assembly (17 arrays).
The full horse-surface measurements were reused only after that equality check;
new cape and guard results come from the fresh reopened scene. Details are in
`verify_walk_candidate.json` and `unchanged_barding_reference.json`.

## Strain measurements and review limits

The native/processed armor is not a calibrated physical lamellar material.
`short_edge_audit.json` keeps the extreme edge ratios: front 1.801 -> 8.562 mm,
hind .706 -> 9.744 mm. On edges originally over 10 mm the 95th-percentile ratios
are 1.031 front / 1.138 hind. Largest absolute changes are 20.030 / 52.451 mm.
These do not certify shape quality; inspect for visible stretching/folding in
all rendered phases. No threshold was relaxed to label those values acceptable.

Checks cover the listed integer phases, surfaces and protected assemblies only.
They are not arbitrary-subframe or all-body cloth contact proof, all shield/coat/
gilded/lance variants, canter/melee validation or game acceptance. Author review
is required before considering this walking transfer approved.

Local process lesson: whole-residual cloth smoothing can erase the short gait
response that keeps a garment above its collider. Preserve that component,
then test the fully subdivided/thickened mesh, including intermediate phases;
a raw cloth clearance check or a few displayed impact frames cannot replace it.
This is a verified local candidate, not a universal filter guarantee.

## Shown review

`review/walk_quarter_r59.gif` and `review/walk_flank_r59.gif` on D: are each
600 x 600, 64 displayed phases at 20 fps, exactly 3.2 seconds. There are 128
production frames across these two fixed cameras; their complete timestamped
sheets were inspected, along with full-size initial/mid-stride images and the
former contact neighborhood (67, 98, 99, 100). Interactive animated playback
was not observed by the agent; the GIFs are for the author's movement verdict.
No obvious visual panel rupture or leg penetration was found in those views;
this is limited inspection, not a claim that all anatomy/materials are correct.

After the author reviews this walking candidate, continue the canter transfer
separately. The R57 canter inherited-trial gates failed; do not quietly promote
that scene or extrapolate the R59 walk into a canter approval. Lance attacks,
other appearance combinations and remaining actions stay separate future work.

## Author clarification: rear-motion concern withdrawn, 2026-10-07
The author withdrew the earlier concern about rump lift: "There's no issue, it's just how the horse moves" and "From the beginning I was wrong." Retain the original R59 motion. The separate R60-R62 correction experiments are withdrawn and must not replace R59. The previous REVISE request is superseded for this concern; other action, variant, sprite and deployment review requirements remain unchanged.
