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

## Cape Bootstrap J And Mantle Conflict

F's full C0 carrier fails at128, including native body contact. Independent
saved-file collision-prefix inspection confirms all17 colliders expose their
exact deformed surfaces, without post-Collision drift. The original body used
two-sided response and inner thickness.006, while the cloak-specific clone
used normal response and.003. G restores those two fields on the clone only;
native body clearance improves, but the full Subsurf carrier fails self-contact
at134. SIMPLE subdivision also fails, and removing subdivision on the exact G
native bank exposes a native self-crossing at137. These trials remain rejected.

J removes display extrusion/subdivision only from the independent new cape and
raises native quality32/contact iterations24. Its complete481-pose native cape
and exact immutable carrier pass disjoint self, actual body/gear intersections,
degenerate/zero edges, closed-gear containment and ambiguity gates. World-bank
match maximum4.768e-7. The original opaque double-sided R16 shader is retained;
mass, wind, topology/UVs and protected R23 action/equipment are unchanged. This
is a cape-only bootstrap, not corrected two-garment appearance acceptance.

M0 input target check against J rejects8,395 vertex deficits/8,419 edge
crossings at the.031 combined contact radius before any mantle bake. Its stored
first100 vertex examples are graded goals; the aggregate alone does not locate
hard anchor conflicts. Independent all481-phase classification confirms all150
hard vertices,311 fully-hard edges and162 fully-hard triangles clear; minimum
hard-vertex gap.0522781. Every vertex deficit belongs to graded targets; crossed
edges have zero hard corners. Soft spring targets are not immovable anchors, so
this conservative input failure must not be called a fixed-seam conflict.
Both failure-policy files were reread. A separate secured-mantle trial will
retain every150 hard collar/front-fastening anchor, release339 soft rest goals,
and run unchanged hard-target and complete native/rendered gates. It changes
no original source garment, body/head, gear/grips, mass, wind or R16 colour.

An explicitly uncoupled diagnostic combines the exact J cape with the prior
mantle-thin bank. It preserves a complete three-view ON/OFF run for diagnosis;
the visible upper mantle still bunches. It is not the corrected layer result.
The eight geometric fixtures pass after the carrier/ambiguity/resume changes.
Two command-line harness mistakes (premature media read and missing fixture
arguments) produced no physics evidence. Media now validates inputs before
creating output and permits only an existing empty output folder on retry;
existing media is never overwritten. No author/game acceptance or installation.

K completes all481 native mantle poses, retaining150 exact1.0 anchors while
isolating all339 graded supports and raising accuracy24/12 to32/24. Saved-file
readback verifies Spine2 sewing, original native Cloth RNA/meshes/UVs/key data,
and the unchanged exact J cape. Improvement cannot be attributed to support
release alone. Full display carrier is rejected at1 for28 self intersections
and4 helmet contacts; no C1 pass ran. Sparse native/display attribution at10
phases finds the native sheet self0, but native helmet14 at161 in the unseen
settling period. Added .0035 positive Solidify produces28-229 self contacts.
Removing only render thickness would not cure that native settling contact.

L therefore tests selective original graded support: record every conflicting
positive vertex/edge/triangle ID across all481 exact J carrier poses, release
only graded corners involved in those deficits, and rerun the unchanged full
target gate before native simulation. Every150 hard anchor remains1.0. New
mantle rendering uses the actual opaque two-sided native sheet, without
Solidify; original source objects and native mass/wind stay unchanged. L's
native, actual surfaces and complete appearance are still pending.

The independent performance review measures redundant per-pose target reads
and component construction. Current frozen QA shares evaluated target geometry
and component BVHs/bounds only within each phase, discarding them before the
next frame. Its synthetic closed-gear result equals the uncached path. No
cross-pose geometry cache or reduced contact coverage is used.

## Fixed Collar Conflict And Sewing Scope

L passes all481 cape-target checks with150 hard anchors and172 retained graded
supports (167 released); no L native bake ran. Independent K161/401 readback
then reproduces the same14 native/input Helmet contacts INSIDE the captured run
(original161), not just unseen settling. Nine involved vertices are fully pinned
and object-collision-excluded. Hard goal drift is below1e-6. This corrects the
earlier incomplete assumption that working161 was an unseen-only defect.

The actual Helmet's216 vertices are Head-weighted; its transformed surface
matches rigid Head transport within1.06e-6. Head rotation relative Spine2 is
18.89deg in the failed pose. Neither collider timing, double binding, shader
transparency nor graded support explains these fixed contacts. Original body,
head, Helmet and motion remain protected. Bounded M/N rest translations fail
the.009 hard Helmet radius within unchanged.025 fitting allowance. Tested
Neck/Head transports also fail clearance or unchanged.8..1.2 edge bounds; no
such bind or widened guard is used.

O is a separate localized sewing feasibility trial. It audits all481 exact
poses against all17 actual body/gear fixtures, identifies only infeasible hard
vertex/edge/face goals, and lets those cloth points become flexible. It must
retain substantial collar coverage and both front fastening patches, rebuild
the object-collision mask from the ACTUAL retained hard pins, pass initial
self-radius and all retained hard body/gear targets, and leave rest positions,
UVs/materials, body/equipment and native wind/mass unchanged. Native output,
two-layer interaction and complete ON/OFF appearance remain pending. This
supersedes retaining every150 anchor: the original source is preserved, but
its conflicting sewing cannot be copied unchanged into a corrected garment.

O's complete audit found28 infeasible hard IDs, all Helmet-only. It stopped
before saving a scene because releasing them left only two original right-front
fasteners; the guard was not reduced. Independent read-only review selected
retained graded vertex1145, adjacent to58, as a compact noncollinear replacement
with58/462 (area.00181628, altitude.0623784). This is a physical attachment
proposal, not a clearance or appearance pass by itself.

P releases those28, promotes only1145 from.53187883 to1.0, and rebuilds the
object-collision exclusion from exactly123 real hard anchors. The right front
retains58/462/1145 and the left retains20 original front anchors. Initial
self-radius.008 passes. A fresh complete481-pose check of ALL retained hard
vertices, edges and faces against all17 body/gear fixtures passes; no subset
shortcut is used for the corrected gate. Rest geometry/UV/materials, protected
R23 motion/body/gear, native mass and headwind are unchanged. The exact J cape
bank is reused. P sceneSHA is
`a2c6059014c4a7a9dd07fe483461aa6a31aa0facf224e1898b458bbc6af31ec5`;
corrected hard-target receiptSHA is
`55299baec43e4eec74f35a8c4f686308763dffdd4db005708365f6041756c63e`.

Native M0 against J C0, then C1 against the resulting actual mantle, is now
running. Fixed-target feasibility does not certify free-cloth contacts,
drape, garment interaction or completed appearance. Independent saved-scope
readback, final native/frozen checks and complete ON/OFF visual review remain
pending. No sprites, runtime, installation, game or desktop changes.

## P Native Failure And Q Body Response Trial

The preceding running status is historical. P completed its native M0 bake,
but no valid M0 carrier or C1 result was promoted. Its first rejection at20
was a containment-classifier defect: a grazing BVH ray counted the same shield
face twice. Independent float64 rays and oriented winding place the actual
native vertex outside the closed, consistently oriented shield. Original
failure evidence remains intact. The R26-only classifier now uses float64
generalized winding on oriented closed components and fails closed for boundary
or nonunit/invalid-orientation results. Twelve fixtures pass, including the
actual old-ray RED/new-classifier GREEN shield case. Crossing, proximity,
self-contact and physics checks are unchanged. Implementation references:
[libigl winding tutorial](https://libigl.github.io/tutorial/#generalized-winding-number),
[solid-angle implementation](https://raw.githubusercontent.com/libigl/libigl/main/include/igl/solid_angle.cpp),
[Jacobson et al. paper](https://users.cs.utah.edu/~ladislav/jacobson13robust/jacobson13robust.pdf).

Rechecking the same complete cached P native bank then fails at194: nine self
crossings, six actual Body crossings and15 C0-layer crossings, with no
containment ambiguity. Independent attribution locates the Body contact at the
moving right arm; every involved mantle corner is previously free, not hard,
graded or one of the28 newly released collar pins. All123 hard anchors remain
exact to below1e-6. Additional full positive-goal vertex/edge/face checks against
Body pass at193/194/434. P193 and434 have no crossings;194 and434 have equivalent
body and sewing poses but different free cloth state. This supports a transient
free fold, not a wrong bind or physically impossible sewing target. The complete
P M0/C0 ON/OFF three-view GIF is diagnostic only: its upper mantle visibly
bunches, and the pair has not passed C1/final contacts or appearance.

Q tests only the new mantle Body collision copy's `use_normal` flag from True
to False, matching the canonical Body's direction-response setting. Both
thickness values stay.003; mass, wind, accuracy, pins, rest geometry, original
motion, gear, UVs and materials stay unchanged. `thickness_inner` is documented
for soft bodies and is not claimed as an effective Cloth correction. `use_normal`
is a cloth impulse-direction override, not vertex-normal interpolation:
[CollisionSettings API](https://docs.blender.org/api/5.3/bpy.types.CollisionSettings.html),
[RNA declaration](https://raw.githubusercontent.com/blender/blender/main/source/blender/makesrna/intern/rna_object_force.cc),
[collision implementation](https://raw.githubusercontent.com/blender/blender/main/source/blender/blenkernel/intern/collision.cc).

Q's exact P source and unchanged geometric margins explicitly inherit the
complete hard-target and cape-input proofs. Its geometry probes and independent
read-only code review confirm the one-flag scope; this is not a native-output
pass. A fresh481-phase M0 simulation has completed, and full actual carrier
validation is running. Only a valid M0 can feed C1. Corrected final frozen
readback, actual integer/half-playback contacts, complete multi-angle ON/OFF
appearance and author verdict remain pending. Both failure-policy documents
were reread before this trial. No install, runtime, sprites, game or desktop.

## Q Fold Attribution And R Bending Isolation

Q completes the full native bake, clears all checks through436, then fails437
with four mantle self crossings only; actual Body/gear/C0 crossings,
containment/ambiguity and degeneracy are zero at that failed phase. Native
bankSHA is `55e6a38b0947b39f53ea9b3af9c2e8a3b1b27fd80f19caec6fe6ded7b3ce5d60`;
failed carrier receiptSHA is
`c8b1908b9f64a54c06e9556cea8ebd2bfed342fc45e816db2ef5904e438301b6`.
No valid carrier, resume receipt or C1 result was emitted.

Independent exact cached437/438 attribution reproduces four crossings between
free band67/480/536/1125/1153 and hard collar37/400/404. Original197 and working436
have none. Native-bank world equality is exact; there is no display shell.
All123 hard anchors remain stable below7.24e-7. Sewing springs are off, the
self-exclusion group is empty, and these pairs are disjoint and not both hard:
they are eligible for Blender's self-contact processing. This is an actual
local free fold through the sewn collar, not pin detachment. Q's focused
production-material right/rear chronology193..201 visibly retains shoulder
bunching. The second reviewer recommends isolating curvature resistance before
assuming temporal undersampling. Reviewer receiptSHA:
`e0810f213266b43021be63ed9bcc065d5a9b40ff0ccc58691c6e182277494c9f`.

R starts from Q's exact prepared scene and changes effective angular bending
stiffness.5 to2. Blender also raises the unused bending maximum1.5 to2; the
per-vertex bending group is empty. Both RNA differences are explicitly guarded,
not described as a one-field edit. Physics scalar/array snapshots and contact
settings must otherwise match exactly. No mass, wind, accuracy, seam, geometry,
UV, material, body or equipment changes. Complete P geometric target proofs
remain inherited because input geometry and required margins are unchanged.
The actual native bake, exact carrier contacts, C1 and final appearance still
have to pass. This is a test of visible folding, not a promised cure.
[Blender's bending setter](https://raw.githubusercontent.com/blender/blender/main/source/blender/makesrna/intern/rna_cloth.cc)
documents the coupled maximum update. Fifteen geometry fixtures now pass,
including both sides of the boundary guard and explicit nonunit winding
failure injection. Original failed outputs and logs are unchanged.

The first R launch stopped before mutation/bake because the RNA snapshot
assumed StringProperty exposes `is_array`. Its log and copied helper remain
preserved; it is a harness failure, not physics evidence. Array detection now
uses the property's available attribute and physics differences are sorted
by name. A native synthetic Cloth snapshot regression passes the exact two
coupled bending differences and unchanged contact RNA. R2 retries the same
isolated trial in a separate output directory; no failed artifact is overwritten.

## R2 Rejection And S Resolution Diagnostic

R2 completes its full native bake but fails the actual carrier gate at166 for
four self crossings only. The independent cached165/166/167/406 comparison
counts0/4/7/0, with Body/C0 crossings0 and exact bank/cache equality. Hard anchors
drift below5.631e-7. This is the same collar neighborhood: hard37/401 against
free66/477/478/480/534/1124/1153, spreading into nearby36/1096 at167. Both policy
documents were reread. The exact source/bank/cache hashes and completed three-view
ON/OFF diagnostic are preserved; the shown right/rear chronology still bunches
the upper mantle. It is not a corrected result, even though406 is clear. An
invalid warm-up surface cannot silently become a valid C1 collision input.
Independent attribution receiptSHA:
`a01049c1e1ffeba35a217a6520d13b1f4c4bfaba8751009332cdf71f5200c524`.

The implicated triangles have one/two-edge separation but disjoint corners.
Blender's native self filter excludes shared vertices, both-fully-pinned pairs,
self-exclusions and enabled sewing-edge connections, not one/two-edge adjacency.
This establishes eligibility, not why native response missed these contacts.
S tests only integration quality32 to64 on exact R2, keeping bending2, contact
iterations24, all targets/radii/sewing/rest, mass, wind and protected motion.
Full Cloth/contact RNA difference guards and unchanged geometric-target proofs
remain mandatory. Temporal undersampling is a hypothesis, not an established
cause; a completed native bake and full actual gates still decide the result.

Independent synthetic review also found two classifier limits: float32 BVH
distance crosses the1e-6 boundary threshold on a rotated actual-scale fixture;
closed edge-oriented nested shells joined at one vertex can cancel winding
despite an invalid vertex link. Both exact fixtures are preserved. The R26
classifier now recomputes nearby point/triangle distances in float64 and requires
single-cycle closed vertex links before volume classification. Eighteen fixtures
pass independently, including all prior cases. Contacts, proximity and collision
exemptions are unchanged. Manifold/oriented topology alone still does not prove
an embedded closed solid; that remains a separate asset-validity limitation.

All17 actual Q targets were audited with Cloth disabled at1/437:27 closed
components are oriented with valid vertex links; ten open components, including
Body's six, retain no volume authority. This is two-pose asset coverage, not all
native/final playback. ReceiptSHA:
`a7d135534ef57a145d32731300f05462dbd3112ccf57776b72dd1ba2bd46f688`.
The effector inventory confirms both garments use the isolated collection's
single strength6/noise0 headwind; archived strength50/3/1 fields are not included.
No incidental wind stacking was found or changed.

## S Rejection And Fractional Cape Input

S's full481-frame native bake completes but the actual carrier fails194 with
one self crossing and18 C0 layer crossings. Body/gear crossings, containment,
ambiguity and degeneracy are zero at that failed phase. Prepared scene SHA:
`0c87330adf1498434e5d197023f6ade030817ff19cec18f45e98d5fe8a51dcd1`;
native bank SHA:
`96ac0f45524a626fbf58ae9bf5eabbab6e3e076d4e283f9c77fa6b070a947db0`;
cached scene SHA:
`bd53f6cf7e1f5605708e3d259440aeaaea020f34a43eb3a923f770254081bb0f`;
failed gate SHA:
`b0f33af023d27cc56121917f3dbf607c0b2f56bec110db7c7eb258d5bb9a4a3d`.
No C1 or corrected result. Increasing bending/quality has not cured this defect.

Independent actual target-space probes do not show a local collar squeeze:
Q437 Body gap.09675 versus required.009, cape gap.14365 versus.031;
R2-166 Body.08534 and cape.08721. Mantle rest topology has consistent interior
winding and valid vertex links:1425 vertices/2688 triangles, one open disk,
zero invalid/duplicate/degenerate topology. These results do not establish
native dynamic contact, but do not justify reducing padding or changing winding.
Reviewer receipts: `reviewer/collar_room_v1/receipt.json` and
`reviewer/mantle_rest_topology_v1/receipt.json` in the owned R26 work root.

The author's latest report also identifies cloak/arm catching. J's old cape
is valid at481 integers only, not a safe all-time carrier: independent cached
native playback at368.5 intersects Body twice, and the linear frozen carrier
intersects four times. Both368/369 integer endpoints are clear. The crossings
are at the lower hem/calf, not collar, so this does not prove the mantle cause.
Visible Body versus actual copy, bones and object attachments match; no body
clock mismatch was reproduced. The native fractional cache uses velocity-aware
interpolation rather than our linear carrier. Both are rejected at that phase.
Independent receipt SHA:
`c2473891226219030aad8f1135b7cc6ee24f5891ef447550f7ffa646465f4082`.
[Blender5.2 point-cache interpolation](https://raw.githubusercontent.com/blender/blender/blender-v5.2-release/source/blender/blenkernel/intern/pointcache.cc)
is the implementation reference, not evidence of freshly simulated half steps.

## T Sampling Preparation, Not A Corrected Bake

T isolates native time sampling: FPS30 to60 and961 native samples over the same
16-second physical duration. Capture source integer p maps to481+2*(p-1),
source half maps to native integer, and source quarter maps to native half.
Approved R23 poses, equipment, R16 appearance and Q physics remain protected.
Old J C0 is preserved but disabled, never reused as the denser collision input.
Fresh C0/M0/C1 and all final contact/appearance checks remain mandatory.

T preparation first stops before mutation/physics because thirteen actual
source objects have active socket actions. Independent inventory finds all
their481-key channels exactly constant, LINEAR with CONSTANT extrapolation,
no modifiers/drivers/NLA. Motion comes from hand attachments. The corrected
structural gate preserves these original actions unchanged, rather than retiming
or discarding them. Four other sources have no active action; no source fixture
has active shape animation. Inventory receipt SHA:
`3014577d3ad596f82330dcf9f5efb5a05392e38f15314678bc16c7aeb1199684`.

T2's1921-phase pose/surface preparation fails the unchanged2e-6 preservation
threshold: maximum bone error2.02656e-6 and visible surface error2.86103e-6;
fixture copy error0. Its copied helper/log are preserved. No native bake or
accepted scene is produced. Quaternion copy exactness is under independent
review; the tolerance is not widened. Additional dressing/full garment input
and cape-private Body scope checks must pass before any dense native bake.

The actual production carrier/check APIs now accept explicit sample grids while
retaining old defaults. Three native five-frame synthetic regression cases
pass: clear dense carrier, integer-only blind spot, and rejection of its actual
half-frame crossing. Eighteen containment fixtures also pass. These are helper
regressions, not proof of a fixed garment. The incident remains OPEN; alert,
source scenes, game install/runtime/export and Downloads remain untouched.

## T3 Exact Motion And Batched Input Checks

The independent15-pose calibration identifies `Quaternion.make_compatible`
as a raw-component re-encoding operation, not sign-only copying. Component-
preserving sign reversal instead has exact0 local/bone/full17 surface error in
that study. T3 uses the raw source components, optionally negating all four
after a float64 dot test; it never normalizes. All1921 complete preparation
references then pass with exact0 bone, canonical surface and fixture-copy
error. Prepared saved scene SHA:
`d58a80b4d7387f200dc80d004ff7ce2063a1115b948b6099274c9f8393ba2e2a`.
No motion tolerance was loosened. Original action data/rest/material/UV
fingerprints pass the in-memory preparation guard. This is preparation, not
native cloth or saved-file scope acceptance.

The reviewer independently samples actual R23 at961 quarters and Q inputs
at1921 old/new mapped times. Q capture bones and canonical/private Body match
the actual R23 authority exactly, and active wind6/noise0 is matrix-constant
and isolated. The first reviewer reference harness stops on an unavailable
PointCache `compression` attribute before sampling; its source/log remain.
The new reference enumerates actual writable RNA. Fresh T3 verification still
must confirm all full garment inputs/sewn goals, copied key-slot/dressing
timing, saved original action survival and protected data/physics. An interrupted
empty reviewer directory is not a PASS; only the completed receipt counts.

The first T3 cape-goal job is interrupted after its full private-Body report
and partial Belt check; no native physics has run. Its report/helper/log remain.
It repeated the entire actor timeline for each fixture. `check_goals_many`
now follows the existing hard-target audit's phase-first pattern: one actual
input evaluation per phase, with the same vertex/edge/face algorithm and a
separate full report for every target. Singleton API/defaults remain available.
Seven actual native synthetic regression cases pass, including exact report
equivalence to the preserved pre-batch checker for two different margins and
for mixed FAIL/PASS targets. The old integer carrier blind spot remains RED
under the new half-phase gate. Full real cape goals are now batched over all
1921 phases and17 targets; no coverage, margin or contact exemption was reduced.

Dense C0, M0 and C1 have separate saved native banks/cache scenes and fail-closed
carrier receipts. Their new object prefix cannot alias the preserved old J
carrier. The final freeze helper maps961 native samples to481 original half
samples, restores the original30fps actor action, and disables live physics.
Those native/final entry points have not yet produced a corrected real result.
Final quarter playback contacts, complete ON/OFF material views and author
acceptance remain OPEN. Original alerts and the game installation are unchanged.

T3 fresh saved-input scope now completes PASS independently at all1921 poses.
Full mantle/cloak/sewn/dressing/private Body/headwind errors are exactly0;
old assets/actions survive saved readback, including the original dressing.
Only both cache ends481 to961 differ; step1 is intact. Receipt SHA:
`4f0c7a170c946ca7305202375358e906a5fa307f758956efdfa6e658d42a3b91`.
All17 actual cape positive-target reports pass1921 samples. The real private-
Body report is byte-identical to the pre-batch full report, in addition to
synthetic equivalence. Native entry checks complete report-name coverage,
labels/counts/domains/margins/hashes; an empty cached report set cannot pass.
The headless durable runner writes a process/exit receipt so an ordinary chat
interruption does not orphan bake status. These facts authorize the fresh C0
test, not native/visual acceptance. No new native output is claimed here.

## T3 Cape Pass And Preflight Gaps

The durable C0 job finishes native exit0 at17:38:40UTC2026-10-14. All961
integer samples and1921 integer/half carrier poses pass actual self, body/gear,
closed containment/ambiguity and degeneracy gates. Maximum world readback
error4.76837158203125e-7. The16-second native timeline and original assets
remain intact. Carrier scene SHA:
`61bb02241ad37381ed97a4ba1cbddc3545ff2386655f462f19ff463189527ef1`;
native bank SHA:
`cae9a89b9e5eeca056be8220b39be6c0d1ec242dccb2e4b59cf8047b396084fe`;
carrier gate SHA:
`6ffd474b4b12494fee34ac5ad9fc32f84fb07a97278cc94fa3c86575a9e0578c`.
This passes the previously rejected J fractional region; it does not yet
establish a two-garment appearance correction.

Independent reviewer `run_cloth_review` finds two preflight defects: positive
point containment was conditional on fully positive faces (cape has none),
and predecessor carrier JSON was not bound to its recorded digest. Actual
production RED tests reproduce a two-point seam wholly inside a closed box
passing with no vertex/edge/face deficits, malformed closed orientation also
passing, and a changed PASS gate accepted after its receipt. Preserved helpers
and RED receipts remain under owned `goal_containment_red` and
`dense_receipts_red` work areas. Before correction both mandatory review
policies were reread. No failed proof was edited into success.

The reviewer independently checks the actual saved T3 cape goals at all1921
poses against17 fixtures: 1,338,937 goal/fixture/time slots,3598 hardened
winding queries, zero contained or ambiguous points. Exact-topology partition
reuse retains current evaluated world coordinates each phase and passes68
comparisons against production components/inside. Protected assets unchanged.
Full receipt SHA:
`541943ca1051f6ca2596375495effd5055d0a2c172b5b4503239663c2dc29a6f`.
An interrupted partial run is separately preserved, never counted as PASS.
Body has six open components and no closed component; this is NOT solid-
interior authority for Body or other open fixtures. Surface gaps/crossings
remain independently necessary.

After both processes ended and the reviewer released the helper-hash hold,
the checker now always queries positive points against closed components,
fails closed on ambiguity and reports bounded examples. Dense native and
freeze entry points share exact scene/bank/gate digest validation. Old cached
zero-face reports lacking containment coverage are refused on new C0 runs.
Four goal cases and valid/original plus four receipt mutation cases pass GREEN;
seven actual native timing/batch regression cases also pass. All legacy report
fields remain exactly equivalent on the old open-fixture tests; newly added
containment fields are separately asserted. No physical parameter, margin,
source pose, material, pin or garment geometry changes accompany these fixes.

Fresh M0 starts17:43:06UTC against the passed dense C0, with unchanged Q
physics. Its full body/gear/sewn and cape-target input audit, native bake and
actual carrier gates are pending. C1, final frozen quarter-time contacts,
complete multi-angle ON/OFF appearance and author verdict remain OPEN.
Alert, source scenes, sprites, game/runtime/install and Downloads unchanged.

## Conservative Bounds, Same Full Clock

The first M0 remains input-only, with the last printed hard-target phase360
clear. Its17:43:06UTC process is explicitly root-interrupted17:59:33UTC for
performance investigation, not a physics rejection. Exact child39340,
parent30752, creation/script/output identity and absence of a native bank were
verified before stopping only that child. Its original helper copies, log,
exit-1 process receipt and separate interruption reason remain preserved.
No partial input run is promoted to PASS.

A low-memory profile opens no scene: archived Q start coordinates, P123 hard
topology and17 actual fixture snapshots.2.172s of checks include1.794s on
globally separated fixtures, notably the24640-triangle pommel. This is a
single archived diagnostic, not current T3 pose equality or production timing.

The new conservative broad phase evaluates actual geometry every pose. It
requires finite nonempty Nx3 arrays and finite nonnegative margin, and rejects
only strict axis separation beyond margin plus scale-aware numerical slack.
Hard-only input audit uses ALL hard corners: every tested hard edge/face lies
inside their box. Carrier checks use ALL actual garment and target points.
Any target triangle or closed interior lies within its whole point box.
Self checks, degeneracy, native integer equality and all non-separated target
checks remain unconditional/unchanged. No positions, topology, contact radius,
threshold, pin, physics, phase or fixture coverage is changed.

Eighteen bound cases pass, including exact original/new hard-audit results
over two actual five-frame native fixtures and nine phases each. Seven native
timing cases, four positive-containment cases and all eighteen hardened
geometry cases pass. The original broad-phase receipt's overly generic grid
label is retained; a fresh `bounds_regression_final` receipt correctly says
synthetic nine-phase equivalence. No production full-grid equivalence is
claimed from synthetic tests. Independent `run_cloth_review` reads the applied
code/results and approves the conservative geometry reasoning, with no new
physics or scene jobs.

Fresh full M0 restarts18:05:31UTC in `dense_t3_m0_bounds`, against the same
passed dense C0 and exact saved T3 scope, with unchanged Q physics. Every1921
input/contact phase and all17 actual fixtures remain required. Producer helper
bytes are held fixed during the job. Complete native output, C1, final frozen
contacts/appearance and author verdict remain OPEN.

## T3 M0 Pass, Diagnostic Pair Before C1

Fresh M0 finishes18:45:14UTC2026-10-14, native exit0. Full1921/17 hard
body/gear targets123 pass, and all294 positive cape targets pass1921 times.
The961-sample native bank and1921 actual carrier poses pass self, body/gear,
C0 layer, closed containment/ambiguity and degeneracy gates. Maximum integer
world error2.384185791015625e-7; original assets unchanged. Old Q's rejected
437/438 region is clear on this denser clock, without changing Q physics.
Carrier scene SHA:
`601147b066a7a82007ba210bfcaada14bbc8768be3e6441d4ead8728bd63f5d1`;
native bank SHA:
`daa95d3181205c40ab1a4eff41fb3c05271d771a124b343c1240c121ca4844f9`;
carrier gate SHA:
`a55ce98323a45d26be48067abc02dd55f28380b402783bada8d41f5f668dd827`.

Before more physics, inspect the actual M0 mantle with its already passed C0
cape: C1 can respond to M0 but cannot alter this frozen mantle. The explicit
diagnostic freeze forbids a C1 argument, validates both actual receipts and
their chain, and labels zero completed feedback cycles. Default final freeze
still requires passed C1. This is not a waiver or fake C1. Diagnostic scene SHA:
`30cc8067480ce5c9056df105889c471a8ea23485c64c4d077c3ad5706479f674`.
Original actor world error0 at481 captured half samples. Fresh readback passes
481 raw and480 intermediate samples, no live physics; maximum local raw
errors cape1.1921e-7/mantle2.9802e-8 and linear intermediate errors
cape3.5763e-7/mantle2.3842e-7. No filtering, projection or source rewrite.

The final displayed-surface auditor now uses the same reviewed conservative
all-point bounds, separately per garment. All17 visible source geometries
still evaluate each pose; shared components are omitted only when BOTH roles
are disjoint. Self, layer and degeneracy checks remain unconditional. The
independent reviewer reads both applied changes and finds no blocker; no extra
reviewer physics/scene jobs. Diagnostic actual961-quarter surfaces and complete
ON/OFF appearance are still pending. C1/final acceptance and author verdict
remain OPEN. No source, alert, sprite, runtime, installation or game changes.

## Actual C0/M0 Run Preview, C1 Started

The diagnostic pair passes fresh saved-scene readback481 raw plus480
intermediate samples, and all961 final displayed quarter-frame surfaces.
Six native views, ON/OFF, are rendered for source121..241 at step2.
`pair_t3_m0_proof` contains both61-frame GIFs, their native timing receipts,
and42 chronological sheets. The parent inspects all quarter/rear/game sheets;
the independent reviewer inspects all front/right/left sheets. Neither finds
a sampled helmet bunch-up, shoulder slip, shield puncture or arm/sword snag.
Large cape folds remain moving, not static. These are360px sampled visual
observations, not continuous contact proof or author acceptance.

The reviewer observes different right-view cape hem/back silhouettes at121
and241. Preserve that endpoint residual: this diagnostic does not establish
a seamless run loop. C1 changes the cape, so its final surfaces, complete
appearance and endpoint must be checked again. No smoothing or projection
has been applied to conceal the difference.

C1 starts19:18:22UTC2026-10-14, wrapper3232, against the passed M0 carrier,
with exactly the same protected T3 input and Q physics. Full1921 input/contact
phases,961 native samples, final frozen readback and quarter surfaces remain
required. The source and producer bytes are held fixed during the native job.
C1 and author verdict are still OPEN; nothing is exported or installed.

## Completed C1 Candidate, Loop Still Open

C1 finishes19:43:38UTC2026-10-14, native exit0:961 native samples and1921
carrier poses PASS, maximum world equality error4.76837158203125e-7.
Source assets unchanged; carrier SHA:
`7aa157752784ce6bbf7bf0d88bf4c0370189e94f5cbdef4b526de916040ddd83`;
bank SHA:
`6d95cc3ae633f1da96be66e5eeac2e492f6767e6dd5b15f54584982c8172cdba`;
gate SHA:
`507f24b819b012c3f372ac1a67613effb13fc4cbce156d6692bc6e64cb20d2b8`.

Default final freeze validates the complete C0/M0/C1 chain and records one
completed sequential feedback pass, not simultaneous coupling. Final scene SHA:
`71539a506f7b3e8b2fcb89715976cd24ddf63d3a58099e244c4d22723f765a3e`.
Fresh readback passes481 raw plus480 intermediate samples, source world error0,
no live physics. All961 actual final quarter-frame surfaces pass self, layer,
17 visible body/gear, closed-containment/ambiguity and degeneracy checks.
Body remains an open surface, not a certified solid; continuous sub-grid
collision is not claimed.

`final_t3_proof` contains the completed native six-angle ON/OFF render,
61-frame GIFs and42 chronological sheets covering source121..241 step2.
Parent reviews all quarter/rear/game sheets and sees no sampled shoulder slip,
helmet bunching, arm/sword snag or equipment puncture. The mantle stays broad
on the shoulders; large cape folds still move. Complementary independent
front/right/left review is recorded separately. Neither numerical checks nor
sampled appearance establish the author's acceptance.

Loop closure is explicitly OPEN. Raw endpoint comparison121/index240 against
241/index480 shows cape local-coordinate maximum distance1.304621934890747,
RMS0.4500044286251068; mantle maximum0.24083812534809113,
RMS0.06828322261571884. Original actor world matrix maximum component
difference is6.407499313354492e-7. These are raw local-coordinate diagnostics,
not normalized thresholds. The garment endpoints do not match; no filtering,
projection or seam patch conceals that. This is a clipping-review candidate,
not a finished seamless gameplay run, another shield combination, an alert
correction or a sprite/runtime installation. Source R23/R16 remain protected.

## Author Preview Verdict

2026-10-14 author: "That's good enough for now. Let's see what's next?"
`author_verdict_20261014.json` binds the exact final scene and the two shown
ON/OFF GIF hashes. Credit these source previews as accepted for now and move
on; the disclosed loop cleanup is deferred, not waived, patched or verified.
This verdict does not approve alert, all shield/cosmetic combinations, the
whole action bank or gameplay. X-ORDERS-03 remains OPEN. Earlier immutable
numeric/media receipts correctly describe the pending verdict when produced;
the separate author record supplies the later limited approval.
