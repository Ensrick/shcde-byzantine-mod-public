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

## Dressed Native Output Review

The completed both-garment native candidate `dressed_native` SHA
`1cee73e1476a565a3e168c5f7ad2c2f49ca572d51667d4308091277d6bb23c27`
is preserved, including its compiled helper. Both481-frame native bakes finished.
Fresh-file readback checks241 integer and240 half frames with all physics
disabled: source-bone world error1.4305115e-6, mantle sample error5.9605e-8,
cloak1.1921e-7; half-frame linear interpolation error at most4.7684e-7.
This is an exact frozen-output check, not collision or appearance acceptance.
The future helper disables all physics immediately after capture, before the
original-action audit. That change did not generate this historical candidate.

Independent dressing preflight covers961 integer/half poses,3841 clock samples,
source-copy identity and disposable input-key-copy isolation. Sewn-edge actual
contacts are0, input clock is exactly1 from161 onward, and input coordinate error
is2.682e-7. Seam-vertex minimum sampled skin gap is.057744. These checks cover
attachment targets, not the simulated free cloth.

Independent final output review at1/61/121/151/186/211/241 finds0 actual skin,
arm and shield intersections for both rendered garments. The candidate still
FAILS the garment-layer/self checks: raw cloak disjoint self pairs120/60/21 at
186/211/241 and final cape-mantle pairs220/43/252/319 at1/151/211/241. Sparse
zero arm contacts do not certify the whole run. Localize native versus added
render-shell contacts and actual sewn/graded/free identities before correction.
Keep these failed output receipts and media; no installation or author acceptance.

All241 integer final-surface checks confirm mantle/skin0 and both garments'
arm/shield0. Cape/skin nevertheless fails26 frames, peak95 at129. Actual native
sheet already has22 pairs there; subdivision46 and inward thickness95 amplify
them. Contacted legs' actual faces are outward, source copies match actual
geometry, and changing the normal-direction flag is not a proven remedy.
The cape body contact buffer had been reduced from original.035 to.003; a
cloak-specific restoration is a candidate, not a verified correction.

Actual row1 INPUT goals intersect the skin and mantle at output1. Prescribing
those graded goals is invalid even while the41 hard line follows the torso
accurately. The next native candidate must not retain these penetrating targets.
Bounded translation screening rejects every34 registration-valid profile against
the dynamic mantle; two others exceed the unchanged1.25 ceiling. Pure chord
rotation preserves fixed endpoints whose minimum mantle gaps.003846/.012719
are below.023, so rotation alone cannot clear the layers. Do not enlarge the
registration allowance or report these geometry failures as successful fits.
Combined endpoint relocation and curve orientation are still under independent
diagnostic review; no corrected native output exists for those changes yet.

The four geometric fixtures pass in Blender. A standard-Python unittest
invocation failed import because this is a Blender CLI fixture, not a unittest
module; it provides no test result. Its correct Blender entry point was then
run successfully, with synthetic-only coverage explicitly retained.

## Primary References

Preparation `dressing_c` and `dressing_d` fail the new complete initial mantle
self-radius gate. The .009 radius of D rejects eight pairs, minimum gap
.0087495906. No prepared scene or new native bake exists for either attempt.
Both failure-policy files were reread before the next correction. A proposed
.004 native mantle self distance and .0035 visible thickness retain the initial
.008 detection radius below that measured gap, and the native response distance
2*.004*8/9 above two .0035 shells. This is a solver-sized input choice, not
a geometry guard expansion, output repair or accepted appearance.

The next bounded feedback experiment starts with cloak/body/gear only, then
lets the mantle react to an exact frozen full cloak surface, followed by another
cloak pass against the resulting mantle. Carriers must retain the original
render modifier stack and reproduce all481 actual native poses, including
pose-dependent tessellation. Invalid self/body/gear-contact carriers are refused.
Actual fixed/soft input targets against a new carrier are checked before baking;
numeric padding alone cannot establish feasibility. This is sequential frozen
feedback, not a simultaneous coupled native solve or guaranteed convergence.

[Blender collision setup](https://docs.blender.org/manual/en/5.0/physics/collision.html)
requires collision after deformation to expose the actual surface. The local
source-copy harness tests that rule at every sampled phase.
[Blender cloth examples](https://docs.blender.org/manual/en/3.6/physics/cloth/examples.html)
describe pinned targets, gradual initial posing and baking. Those instructions
support the proposed dressing method, not a claim that this candidate works.

## Required Review

### Independent Feedback Audit And Bootstrap

The authorized `run_cloth_review` agent's second read-only review found missing
C0 body/gear goal-radius checks, positive-face interior checks, and full-carrier
degeneracy/containment checks. These are implemented for future runs; synthetic
fixtures distinguish interior near contacts and enclosed gear from clear edges.
The older E diagnostic began before the C0 body/gear gate was added. Its separate
fresh-file input audit covers all17 actual fixtures at481 integer poses and passes;
the body margin is .055, vertex minimum .05774387, all40 sewn edges clear. That
does not retroactively make it a pre-bake check. Current F checks first.

E's complete native C0 bake is preserved with bank and working scene. Its exact
full display carrier is rejected at86 for16 disjoint shell self pairs, while all17
body/gear intersection counts remain0 up to that point. No M0 pass ran. Sparse
85/86/87/121/161/241/361/369/391/427/481 attribution finds raw native and Subsurf
self pairs0; the .008 inward extrusion adds up to100. Four-mm offset,1.5-mm
centered and angle-clamp probes also fail. The original has even-offset disabled;
no causal claim is made about that option. Both policies reread after rejection.

F removes only Solidify from the independent new R26 cloak, leaving the original
garments unchanged and preserving native sheet, Subsurf, UV/shader, rest shape,
mass, wind and body/gear action. Surface-only rendering is an explicit recipe,
not cached-coordinate projection or garment removal. The cloak collider is an
open two-sided padded sheet (normal/culling false); material two-sidedness and
complete actual-layer/native/appearance checks remain necessary. F is still
an experiment, not corrected/author-approved media. Each new bake snapshots
its actual helper bytes before execution; the older E run has no such automatic
helper snapshot and that provenance boundary is retained.

Valid initial cloak/mantle; collision-eligible moving regions and secured seams;
actual source following; complete fresh native run; raw/frozen identity; source
asset/body/gear/colour preservation; actual native AND final rendered garment
contacts; multi-angle appearance; loop/join limits; author's verdict.

Numerical/source checks do not close the issue. No failed trial is installed.
