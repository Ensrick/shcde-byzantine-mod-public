# R26 Physical Run Cloth Correction

X-ORDERS-03 OPEN. No runtime, sprites, installation or desktop actions.

Author: "The cloak also gets caught and clips on the arm. Please continue fixing!"
R25 failed mantle trials remain preserved. R23 body/raised head, gear/grips and
R16 materials stay protected; garment initial fit/contact inputs may change.

## Reproduced Findings

- R25 clean startup still intersects actual shield supports. Simple front hem
  shortening by .30 world units clears two handle intersections but leaves28
  strap pairs. Broader side hem/width profiles introduce body/board contacts
  or self-crossings; those profiles are rejected before simulation.
- A localized .08 hem notch clears those strap crossings without self-crossing.
  Complete triangle-AABB shell checks still find3strap/7board proximity pairs.
  Two small initial clearance iterations move9then6 free vertices, maximum
  .0051112 world units, below a .025 rest-fit guard. No new surface crossing,
  containment or self-crossing. This is pre-physics garment fitting, not an
  animation output projection or an approved geometry change.
- A31-frame stationary native test retains original headwind and all actual
  equipped contacts with .006 combined shell. First-step edge ratio1.009;
  final1.0176, no edge above2. Its full action, rendered thickness and appearance
  remain unproved. Old body/head/gear are unchanged in this diagnostic.
- Independent cloak review confirms right-arm crossings in the saved native
  sheet, before subdivision/thickness. Its collision exclusion includes228
  non-hard-pinned vertices. Detailed overlap classification is pending.

## Contact Input Harness Failure

The first Geometry Nodes input prototype transferred world vertices correctly
but changed the short sheath's evaluated triangle tessellation. The guard
stopped on29matching vertices and mismatching triangle indices; no input scene
was saved or physics started. Original helpers are preserved in the failed
gn_inputs folder. Read the failed-change protocol before correcting the harness.

The revised carrier also failed: two body quad diagonals change at sourceframe7
despite exact vertex positions. Both carrier attempts remain rejected. The
replacement copies each actual source object, retaining its mesh, modifier,
binding and evaluated triangulation.961 integer/half phases have zero point
drift and exact evaluated triangle lists for all17 actual surfaces. This proves
input following, not valid cloth or closed-body containment.

## Full Mantle And Cloak Findings

- Same-topology R12 mantle and local hem notch pass an independently repeated
  initial actual-triangle gate. Its full481-frame native bake preserves all241
  body/gear source poses and original assets. Rendered result still fails.
- Independent saved-surface review reproduces raw mantle/body pairs0/4/0 at
  frames121/186/241 versus final739/424/76. The only final modifier is inward
  Solidify .012, greater than the .006 combined native collision shell. Four
  native crossings at186 are free face-interior contacts on the shield-side
  panel, not detached pins. Thickness direction alone is not a proven fix.
- All17 actual collision copies have `collision.use` enabled. No missing
  collider-use flag explains this full bake. .016 native-distance trial fails
  starting-fit iteration8 after .0217 maximum shift, before bake or save.
  Smaller .006 distance/quality24/outward thickness passes initial gate with
  .00905 maximum initial shift; full motion and final contacts pending.
- Independent cloak audit finds every current right-arm crossing triangle
  inside the inherited328-vertex exclusion;228 excluded vertices are not hard
  pinned. R19 changed the pin group without rebuilding this object-collision
  mask. Current hard seam is100, not328. This is a reproduced recipe defect.
- Neither stored cloak nor earlier R16 visible cloak is a clean starting fit.
  Actual per-phase triangles must be refreshed after coordinate edits; old
  static face caches can miscount deformed quads. Parent profile/fit helpers now
  refresh those lists, and the chosen saved mantle was independently verified.
- Broad rear-envelope fitting is rejected: it moves the sewn seam and produces
  8.161x edge stretch from projected-AABB overpush. Exact projected intersections
  reduce overpush but still exceed the unchanged1.0 trial allowance at a calf
  return (1.11015 maximum); no cloak bake or scene saved. Original raw-pattern
  feasibility is under independent read-only review. Do not widen the guard or
  delete panels to manufacture a pass.

All failed helpers/receipts/NPZs are preserved in dated R26 derived folders.
No complete corrected run preview exists yet. No author or game acceptance.

## Physical Candidate Checkpoint

The independent review confirms that both old attachment polylines cross the
actual body. Current seam edges4-5/33-34/34-35 cross; its40 edge lengths include
6.7686x original stretch. An unchanged fixed seam is not feasible. A41-only
exclusion contains no complete cloth triangle; zero full-seam face contacts
would be empty coverage, not a successful seam check.

Same-topology original back cape has zero rest self-crossings, but its old
dressed placement is invalid. Local bounded fitting fails699to508 contacts;
active rest/contact constraints improve498to90 but violate1.20 rest-edge bound.
These results are rejected before physics. Moving old seam alone exceeds.12
bound. New sewn arc preserves all40 original material edge lengths exactly;
actual .50-radius curve crosses skin, .65 clears body/gear but crosses one
mantle segment. .675 clears all17 actual inputs and the current native mantle.
No fixed-fixed rest audit is silently waived in this new curve.

The new physical preparation rigidly registers the self-clean pattern, bends
its upper attachment into that curve, and checks all structural/diagonal rest
edges: ratios.8954to1.1486, within unchanged.80to1.20 bounds. Explicit native
triangles retain original points/weights/UV values. The entire unseen initial
sheet is translated1.57832 along +Y so its minimum Y is.10 beyond every actual
body/gear/mantle maximum Y. Initial self/degenerate/zero/contact/containment
checks pass; separation also proves it cannot start buried in the open body.

An input-only shape key gradually lowers the sewn targets into their correct
position byframe161. Only41 sewn points and82 graded support points follow
targets;1230 points are truly free. Native mass/headwind are unchanged. This
is native physical dressing before capture241to481, not cached-output fitting,
projection, filtering or a physics replacement. The complete bake must still
prove drape, actual contacts, source preservation and appearance.

Mantle .012 inward/outward shell trials are preserved. A seven-phase actual
shell test on the fresh .006-distance bake shows .006 positive offset0 body
pairs; its old .012 positive shell still has47. This motivates a matched .006
cloth thickness, but sparse numerical clearance is not whole-run acceptance.
Stable triangles are applied BEFORE a fresh native bake; choosing another
output diagonal after simulation is not the correction.

New input keys are copied/removed only from independent frozen display data;
native/source keys must retain identity. Final output uses exact native samples
and no live solver. That input-to-output boundary remains under independent
read-only review. No complete corrected media has been presented yet.

## Primary References

[Blender collision setup](https://docs.blender.org/manual/en/5.0/physics/collision.html)
requires collision after deformation to expose the actual surface. The local
source-copy harness tests that rule at every sampled phase.
[Blender cloth examples](https://docs.blender.org/manual/en/3.6/physics/cloth/examples.html)
describe pinned targets, gradual initial posing and baking. Those instructions
support the proposed dressing method, not a claim that this candidate works.

## Required Review

Valid initial cloak/mantle; collision-eligible moving regions and secured seams;
actual source following; complete fresh native run; raw/frozen identity; source
asset/body/gear/colour preservation; actual native AND final rendered garment
contacts; multi-angle appearance; loop/join limits; author's verdict.

Numerical/source checks do not close the issue. No failed trial is installed.
