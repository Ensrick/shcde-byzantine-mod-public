# Death correction R2 — 2026-10-02

Author: "The ranged one needs a redo, I like the melee one, we need the siphon to
fall more naturally instead of leaving his hands so abruptly and popping out to
the side."

Preserve R1 files. The forward/melee **body** is accepted, with weapon release
still requiring correction. R1 ranged body is rejected. No full action approval
or sprite export is implied. Model, materials, fingers and previous actions are
protected. Work headlessly; no game launch.

R2 removes the rejected 650 mm/six-frame clearance offset. Test a released weapon
from the evaluated grip with actual collisions rather than an arbitrary lateral
translation. Ranged: test the full human UAL1 Death01 backward-fall coordination,
keeping a short hit reaction and a later ragdoll settling handoff. These are
proposals until inspected and checked; numerical scores do not prove quality.

## Implemented correction

- Forward/melee body: exact `poses` copied from R1 `forward_bake.json`;
  no new root correction, joint edit, or finger edit. The fresh-file audit checks
  that equality as well as original asset/action preservation.
- Ranged body: full UAL1 `Death01` coordination rather than the truncated R1
  crouch. A short hit reaction leads into the backward fall; donor arm recovery
  fades in after weapon release. Body ragdoll begins at frame 57 and settles at
  90. The accepted Knight arrow's procedural mesh and chest attachment remain.
- Siphon: evaluate its genuine mounted transform from the immutable source,
  then release at frame 29 (melee) or 4 (ranged). Seventeen connected-part
  convex hulls form a compound Bullet collider, preserving space between the
  cylinder and handles. Gravity, the floor, and animated smooth body capsules
  produce the drop. Ranged also uses fitted boot hulls. Its simulation origin is recentered at the
  weapon mesh volume centroid, then the baked matrices are converted back to the
  unchanged visible prop origin. This prevents rear-grip pivoting; uniform mesh
  density is an approximation, not a measured mass distribution. There is **no authored
  horizontal offset or sideways impulse**.
- Quarter-frame floor polish is upward-only, maximum about 3 mm on the siphon.
  Ranged also receives an upward-only root correction under 4 mm for interpolated
  foot clearance. Melee body is exempt. No limb scale or original finger changes.
- Blood stays in world space on the ground, visible from frame 90. Body and
  weapon hold the final pose through 120. Blood is a contour mesh, not fluid.

## Reproduce with headless Blender 4.4

Use `art/fire_siphoner/run_blender.ps1`; immutable source for assembly/physics is
`art/fire_siphoner/idle_candidate/r1/fire_siphoner_idles_r1.blend` (SHA above in
receipts). Scripts take `arrow` or `forward` after Blender's `--`.

1. For ranged body, run `simulate_ranged_r2.py arrow`. For melee, copy the exact
   R1 `forward_bake.json` into R2; do not rerun or adjust its body solver.
2. Run `drop_r2.py <kind>` against the source. It asserts source/bake provenance,
   captures mounted transforms, and refuses a launched weapon beyond 2.5 m.
3. Run `build_r2.py <kind>` against the source. It refuses a stale weapon bake,
   builds separate review scenes, and records all hashes.
4. Reopen each generated R2 scene and run `audit_r2.py <kind>`.
5. Run `render_r2.py <kind> --release-proof` for release poses, then without that
   switch for the three complete views. Run `compose_r2.py` with Python/Pillow.
   Those scripts arrange actual Cycles images; they do not invent motion frames.
6. Author review remains required before any sprite export or runtime install.

All source meshes/materials/packed textures/prior actions and bind data are
preserved. Numeric checks cover 477 quarter frames, hand sockets, bone lengths,
visibility, floor clearance, fixed corpse hold, chest arrow and ground blood.
Actual released-siphon/body triangle crossings are sampled at integer frames
against torso, legs, boots, head and helmet. This is not continuous collision or
containment proof. Arms/hands are excluded from weapon physics to retain the
original overlapping grip; arm clearance is reviewed visually. Garment
self-contact, cloth physics, and calibrated anatomical ranges are not certified.

## Lessons from rejected probes

The old 650 mm lateral correction passed numerical geometry checks but the author
rejected its visible pop. A whole-weapon hull filled the empty grip space and
launched the prop when crushed by the falling body. Deforming mesh colliders
also produced bad impulses. Per-part hulls with smooth animated body capsules
were more stable in this scene. Ranged release at 25 was too late: the prop
crossed the torso/legs during the crouch. Earlier release at 12 removed torso crossings but still gave toe contact.
A padded boot hull trapped the prop and was rejected. The current candidate
releases at the initial hit (4), before backward hand velocity builds, and uses a
volume-centered weapon pivot. Fitted boot hulls retain their small 1 mm margin. These are local observations, not general
claims about animation quality. Rejected probes stay in local `history/`, excluded
from the current review and Git. One-time scaffold generators were archived there
because rerunning them would overwrite the subsequent corrections.

## Fresh saved-scene results

| Action | Quarter-frame samples | Minimum floor gap (mm) | Release grip error (mm) | Integer body crossing samples | First released step (mm) |
|---|---:|---:|---:|---:|---:|
| forward | 477 | 0.507 | 0.000606 | 0 | 7.249 |
| arrow | 477 | 2.992 | 0.000447 | 0 | 4.015 |

Both preserve 51 original meshes, 347 original actions, 75 original materials,
40 packed images, bind data, modifier/parent state, pose scales and finger poses.
The maximum posed-bone length error remains under the 0.1 mm tolerance.
This is measured preservation/contact coverage, **not author approval**.
Three Cycles views per action are supplied as four-second GIFs with a final
corpse/blood hold. R2 remains a review candidate; no atlas or game install.
The melee physics engine description was corrected in metadata to match its
recorded capsule colliders; neither its baked transforms nor scene changed.
