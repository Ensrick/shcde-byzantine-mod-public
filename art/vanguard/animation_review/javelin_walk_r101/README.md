# Vanguard R101 — equipped javelin walking review

The author approved the blood-free sword disease death and asked to complete the easy
follow-up and another task in the same turn. The next unresolved current-model item
is javelin movement/idle equipment coverage. This round starts with **walking**.

Preserve the full approved R90 walk and current appearance. No new body motion,
finger deformation or joint edits. Use the approved R85 original-fist channel orientations
for rigid mounts; reverse shafts about their grasp points to point upward and slide
only along the haft when needed to clear the ground. The sword stays in its original sheath.
Prepare 3-, 2-, and 1-javelin copies; inspect the worst-case 3-javelin complete loop first.

Human clip provenance is inherited from the R90 Quaternius CC0 complete walk,
with its original source comparisons in `../walk_r90/`. R85 is an approved equipment
checkpoint, not a universal anatomical proof. Current saved contact checks and complete
four-angle material renders are required before presenting this new combination.

Use the hidden headless Blender 4.4 runner in `../victory_dig_r70/run.ps1`.
Scripts save heavy scenes/frames under `BYZANTINE_ART_WORK` or the existing art-work drive.
No sprite export, installation, game launch or desktop interaction.

State: **3D-APPROVED** for the displayed three-javelin complete walk, author
2026-10-07: "Good, next?". Reduced-count copies were not separately shown or approved.
No installation. See `approval.json`, `saved_checks.json`,
`media_review.json` and `changes.md`.

The independently reopened three-javelin scene preserves all R90 walking curves
and handles and 79 source mesh hashes. Across 161 half-frame samples the original
finger rotations stay exact, the rigid mount matrix error is below 0.00000024,
the shafts clear the floor by at least 0.06494 m, and the checked surfaces have
no detected intersections. Intentional gripping hand/finger triangles are excluded
from the bare-arm target; these are sampled surface checks, not continuous contact
or universal anatomy certification.

All 40 phases in each of four views were inspected using the 20 phase sheets
(160 rendered poses). GIF pixels and timings are independently decoded and
compared by the compositor. The loop is 1,330 ms at the inherited review cadence.
The two- and one-javelin scenes have fewer visible spares; they are prepared copies
without separate complete visual reviews or author approval.

Reproduction: run `build.py` in headless Blender against approved R90, then reopen
the saved three-javelin scene with `verify.py`. Run `render.py` with one of
`front_quarter`, `side`, `rear_quarter`, `sword_side` as its script argument, then
run `compose.py` using ordinary Python with Pillow. Set `BYZANTINE_ART_WORK` to a
fresh output workspace when reproducing; the builder refuses to overwrite a scene.
The initial unreviewed draft used an absent drawn-sword object name. All delivered
hashes, checks and renders refer to the corrected `equipped` scenes.
