# R58 — softer cape on the approved two-blow mace attack

Author 2026-10-07: “The cap looks stiff” (corrected to “cape”).
Scope: cape simulation only on protected R55b attack. Preserve its rider/horse
motion, original fists/grips, mace, shield, helmet/plume, colors, UVs and roots.
Approved motion inputs: `../mace_swing_r55/keys.json` and the original current
appearance recorded by `art/horse/kenchoo_coats/darker_black_r43/receipt.json`.

R55c's fixed-drape pull was already set aside. A fresh separate cloth solve
tests softer bending and reduced velocity/contact damping, rather than an
amplitude edit of its existing cache. Record raw settling and loop behavior;
do not declare numerical clearance proof of natural cape movement.

Inputs and original solver remain unchanged. `solve.py` executes the R55
solver with isolated output and lossless collider-field caching bound to its
source/capture hashes. Scratch output: the D: Cataphract root's
`soft_melee_cape_r58/`. Run headless Blender through the shared wrapper.

Status: **3D-APPROVED R58**, 2026-10-07: author “It's good, next?”
Shown cape on the protected two-blow attack only; see `author_approval.json`.
No sprite export or game installation. R55b's approved attack and all other
approved actions remain protected; R58 has not replaced their production inputs.

## Exact candidate and preview

Scratch directory: `D:/CodexScratch/shcde-byzantine-mod/cataphract/soft_melee_cape_r58`.

Scene: `Cataphract_Soft_Melee_Cape_R58.blend`.
SHA-256: `ec351369d7d66754461a02df4f4ba2e8f58864b2bb8c91f2e365f0322f70322b`.
It contains keyed native rider/horse/prop motion and frozen cloth trajectories,
72 frames at 40 fps with exact endpoint 72. The original meshes, UVs and
materials remain; 15 original cape roots are sewn to the protected capture.

Review files in scratch `review/`:

- `cape_rear_soft.gif`: rear-quarter cape close-up.
- `cape_side_soft.gif`: side cape close-up.
- `right_soft.gif`: full horse and rider.
- `timeline_*_soft.jpg`: all 36 displayed phases per view.

Each GIF is 600 × 600, 36 phases at 20 fps, 1.8 seconds. Codex inspected all
three complete sheets and full-resolution impact/backswing/recovery views.
Interactive animated playback was not observed by the agent; supplied GIFs
are for the author's movement/style verdict.

## What changed

This is a fresh custom position-based cloth solve, using the existing cape's
19 × 15 grid and actual phase-captured equipment collision fields. It is
not a live Blender Cloth modifier. The final scene freezes the solved vertices
into shape keys; enabling the old Cloth modifier would double-simulate them.

Relative to R55b, bend stiffness .15 → .001 with softer compression, shear
.6 → .5, and contact friction .6 → .2 allow folding/sliding. The rest-drape
guide is .0003 per substep instead of .003 and follows the moving source;
it does not fix the hem in world space as R55c did. Air drag 5, pressure 1,
velocity damping .1, a 1.5 m/s breeze and slower 36-frame wind flutter retain
follow-through without adding noise. 32 constraint iterations / 10 substeps,
18 settling cycles; original gravity and sewn anchors remain.

Collision clearance .055 m instead of .035 m accommodates the finished
subdivided/thickened geometry. This is an input solve parameter, not a
post-bake collision pushout. Rider, horse, mace, shield, helmet, plume cache,
materials, team regions and original native joint limits were not re-authored.

## Raw physics and explicit loop processing

The selected raw solve is `soft_clear_04/cape_pbd.npz`. Raw seam drift is
**25.3207 mm**; it did not converge to an exact physical single-cycle orbit.
The strict settled-loop branch (<5 mm) therefore does not pass.

`prepare.py --loop-fit` is a distinct processing branch: recorded half-cosine
drift closure, at most 25.3207 mm adjustment, unchanged roots and no amplitude
gain or temporal smoothing. This is a fitted animation loop, not an assertion
that the physical trajectory repeats exactly. Raw trajectory and metrics are
preserved separately. The resulting full loop was checked again for strain
and actual rendered-surface contact after processing.

Raw structural-edge ratios: 95th percentile 1.01264, maximum 1.07227.
Processed loop: 536 structural edges, 95th percentile 1.01763, maximum
1.13766, minimum .79137. These are local geometric measurements rather than
calibrated fabric properties. Endpoint error is exactly zero.

## Completed evidence and limits

- `clearance_gate_checks.json`: all 72 original equipped poses, no native
  guard faults or checked mace/hand/cape contacts. The protected plume's
  existing resting helmet contacts are recorded separately, not suppressed.
- 108 production review frames: 36 phases at each of the three fixed cameras.
- Saved-scene source pose comparison: all 73 integer samples, **zero** world
  matrix error for rider/horse bones, shield and clasp. Original modes/grips
  retained; no finger edits. Cape key maximum coordinate error 1.19e-7 m.
- `reopen_check.json`: saved scene reopened, all 73 samples rechecked; zero
  source pose error, no native guard failures, zero cape/lamellar triangle
  contacts on the actual equipped rendered surfaces.
- 91 other original mesh signatures are unchanged before save and after reopen.
- Original driver, keys and solver hashes still match [case.json](case.json).
  Protected R55b plume cache is copied exactly.

Check coverage is the shown steel/mace/small-round floral/Black assembly at
integer frames. This is not all cloth/body contact coverage, arbitrary subframe
clearance, other loadouts, source provenance approval or in-game acceptance.
R56f uppercut, R52 walk and R54 canter were not modified.

## Retained failed probes and repeatable lessons

- `free_soft_01`: no guide, very soft bending. Raw drift 44.73 mm and maximum
  edge ratio 1.322; not selected.
- `soft_follow_02`: reduced moving guide/softer bending. Raw drift 31.99 mm.
  Whole-action finished-surface audit found 28 cape/lamellar triangle pairs
  at **frame 46**, despite zero point-level collision-field violations.
- `soft_damped_03`: greater air damping, weaker pressure, softer shear/bend.
  Raw drift 22.04 mm. After explicitly recorded loop fitting, frame 46 still
  had 22 triangle pairs and visible armor protrusion; not selected.
- `soft_clear_04`: same soft treatment with clearance included during the
  solve; complete finished-surface and reopened checks pass as scoped above.

Collision-field point clearance does not certify interpolated, subdivided and
thickened render geometry. Check every phase: the bad frame was not an impact
or the four initially picked preview poses. Do not restore a fixed-world hem
goal merely to make a seam or contact test pass. Lower bending alone also does
not guarantee a natural-looking cape; the author judges the complete motion.

## Reproduction

[reproduce.ps1](reproduce.ps1) accepts the collaborator's `-PythonPath`; run
from the repository root with locally available source captures/assets.
Blender 4.4 runs headlessly through the shared wrapper, hidden, BelowNormal,
two threads, one owned Blender process at a time. Large outputs remain on D:.

Generation and verification ran as staged commands; the final helper was not
rerun from start to finish after final documentation/helper edits. The lossless
collision-field cache is bound to source/capture hashes. The scatter optimization
matches a deterministic 285-vertex fixture to 1e-12; it is accumulation
verification, not a physical cloth or garment-quality certificate.

Next: author feedback on these GIFs. Integrate only after approval; adapting
this treatment to the uppercut or other loadouts requires separate captures
and contact/style checks.
