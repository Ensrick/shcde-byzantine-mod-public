# Cataphract R71 — shield collision during death

Author approved the two shown R71 previews on 2026-10-08; see `author_approval.json`.
The production direction is **one shared shield-drop animation**, with the larger
teardrop candidate as the reference for compatibility checks. Existing round and
teardrop experiments remain preserved; they are not a requirement for separate
animations per shield.

The author reopened shield contact in the otherwise approved
R69 whole fall. Exact R69/R70 checkpoints remain intact. No sprites or game
installation have been changed. Shown native previews are approved; shared-bake compatibility, export and
in-game acceptance remain open.

`INCIDENT.md` records the rejected trials, actual contact measurements and
the limits of this method. Do not treat a rigid-body checkbox, a spot check
or this document as acceptance.

The current candidate lets the shield come loose at frame 15 (0.35 seconds). Native Bullet
simulates a centred rigid shield against the ground, horse armour and closed
anatomical collision hulls following the original rider. It uses actual shield
board geometry; straps are not filled into a solid arm-trapping convex hull.
The rendered body, original fists and all unrelated approved movement remain
protected. The release is approved in the shown previews; compatibility with unshown shields remains open.

## Reproduce headlessly

From the repository root, run one owned Blender job at a time:

```powershell
& art/varangian/gear/run_blender.ps1 -Script art/cataphract/review/shield_collision_r71/simulate_with_hands.py -Tag cat_r71_round_sim -ScriptArgs @('--free')
& art/varangian/gear/run_blender.ps1 -Script art/cataphract/review/shield_collision_r71/build_candidate.py -Tag cat_r71_round_build
& art/varangian/gear/run_blender.ps1 -Script art/cataphract/review/shield_collision_r71/check_candidate.py -Tag cat_r71_round_checks
```

For the white-chevron teardrop:

```powershell
& art/varangian/gear/run_blender.ps1 -Script art/cataphract/review/shield_collision_r71/simulate_compound.py -Tag cat_r71_teardrop_sim -ScriptArgs @('--free','--teardrop')
& art/varangian/gear/run_blender.ps1 -Script art/cataphract/review/shield_collision_r71/build_candidate.py -Tag cat_r71_teardrop_build -ScriptArgs @('--teardrop')
& art/varangian/gear/run_blender.ps1 -Script art/cataphract/review/shield_collision_r71/check_candidate.py -Tag cat_r71_teardrop_checks -ScriptArgs @('--teardrop')
```

It appends shield geometry/materials from the exact accepted library; it never
copies the old rider, armour or rig. Scripts and receipts record source hashes.

Only after saved checks pass, run the checked-in `render.py` and `compose.py`.
`prepare_media.py` generated these scripts; do not regenerate over later fixes.
The renderer covers every sampled phase, including late
shield settling; it must not copy an earlier held frame over that motion.
Inspect all decoded phases from fixed views and close-up contact angles.

```powershell
& art/varangian/gear/run_blender.ps1 -Script art/cataphract/review/shield_collision_r71/render.py -Tag cat_r71_round_render -TimeoutSec 3600
py -3 art/cataphract/review/shield_collision_r71/compose.py --shape round
& art/varangian/gear/run_blender.ps1 -Script art/cataphract/review/shield_collision_r71/render.py -Tag cat_r71_teardrop_render -ScriptArgs @('--teardrop') -TimeoutSec 3600
py -3 art/cataphract/review/shield_collision_r71/compose.py --shape teardrop
```

## Saved checks

Both saved candidates preserve all protected original geometry, materials,
evaluated body surfaces and local rig poses at 385 integer/half-frame phases.
No shield/body surface crossing was detected at those phases. The round
shield's lowest surface is 2.89 mm above the floor; the teardrop reaches
0.56 mm below it, within the declared 2 mm solver/check tolerance.
This is sampled evidence, not a claim of exact continuous nonpenetration.

The physics uses 40 substeps and 100 solver iterations. The round shield's
mass is approximated as 3.5 kg and the larger teardrop as 5 kg. Surface
friction is 0.65 and restitution 0.005. These are artistic assumptions,
not measured historical material properties. Tiny late solver drift is
retained in the preview; no early frozen pose hides it.

`round_saved_checks.json` and `teardrop_saved_checks.json` identify the exact
scenes. `physical_catalog.json` identifies the individual shield sources.
`visual_review.json` records inspection coverage once complete. The shown release has author approval. Unshown combinations and game behavior
remain separate gates.

## Scope and remaining gates

The active approved catalog has small round and teardrop families. Older
triangular/long-kite assets are historical; their current spawn eligibility
must be resolved before importing them into this scope. Design acceptance
does not certify death contact. Different physical geometry needs actual-surface checks against the same
shared bake; matching bounds alone does not certify compatibility. Resimulation
is only needed if that shared result fails, not automatically for each design. Current shield texture/material variants must also be
verified against their exact accepted sources before export.

| Measured surface group | Designs | R71 motion evidence |
| --- | --- | --- |
| Small round | All seven accepted round designs | Floral round simulated and fully rendered; appearance swaps still need source/material verification |
| Teardrop chevrons | White, gold | White chevrons simulated and fully rendered; gold appearance swap not yet reviewed |
| Teardrop diagonal stripes | White, gold | Pending compatibility check on the shared teardrop bake |
| Teardrop unraised motifs | Chi Rho, crescent-star, flower-border | Pending compatibility check on the shared teardrop bake |
| Teardrop B cross | Gold | Pending compatibility check on the shared teardrop bake |
| Teardrop four-disc cross | Gold | Pending compatibility check on the shared teardrop bake |

This table groups measured actual surfaces, not historical unit names or
paint colours. Next, swap each retained shape onto the shared teardrop bake
and verify actual contacts and preserved appearance. Keep one production
animation wherever those checks pass; correct only actual compatibility failures.

For another unit, such as the Mameluke, reuse the method in a new owned review,
not these raw shield matrices. Different equipment, body motion and attachment
positions require new source capture, fitted collision envelopes, simulation,
saved-file checks and complete native views. Preserve this exact R71 evidence.

The checker compares the original geometry/materials and evaluated body/rig
at 385 integer/half-frame phases. Actual visible shield parts are checked
against actual visible equipped bodies and floor. Segment-triangle tests are
sampled surface tests; they do not prove continuous collision, containment or
game integration. The original R70 horse arrow and rider blood are protected.
All source approvals remain historical and limited to what the author saw.

## Repeatable lessons from this correction

- Capture the original kinematic motion before building/enabling a physics
  world. Update mesh/depsgraph data before creating a rigid body.
- A locked driven anchor can conflict with body contact. A strapped result
  would need a coupled, anatomically valid arm correction; do not move the
  hand or distort fingers to hide the conflict. The present route releases
  the shield; the author approved the shown release on 2026-10-08.
- Remove an attachment driver's collider when releasing its joint. Leaving
  a small solid collider inside the board caused the rejected artificial launch.
- Keep grips hollow. The teardrop uses native Compound Parent with a board
  hull and small strap/pad cells, instead of filling a whole strap loop.
- MASK modifiers can change glove vertex counts. Fit closed hand envelopes
  from actual evaluated visible gloves, with nonempty-selection assertions.
- Keep quaternion keys on the same sign hemisphere. Test between rendered
  frames; valid integer poses alone missed a large interpolation error.
- Floor measurements use only evaluated vertices referenced by rendered
  triangles. This source's paint contains orphan vertices that do not render.
  Retain them; do not deform visible art to correct a false floor alarm.
- A closed collision envelope is an approximation, not a contact certificate.
  Validate the actual rendered parts against the actual equipped actor.
- `physical_catalog.json` measures all 16 accepted designs. Seven round styles
  share the same physical surfaces. The nine teardrop designs form five
  geometric groups. This review currently checks floral-round and teardrop
  white-chevron; remaining groups need compatibility checks on the common
  trajectory, not a separate animation by default. Matching only a rectangle or overall size is insufficient.

Primary solver reference: [Blender4.4 collision-shape documentation](https://docs.blender.org/manual/id/4.4/physics/rigid_body/properties/collisions.html).
This supports the shape definitions, not the success of our local animation.
