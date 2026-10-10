# Resumed death-cloak repair

Author: **"ok, do it"** after the failed death-cloak checkpoint.

Scope: repair and review the death cloak; preserve the approved original death
body, fists, mace, armour, materials and action. Headless Blender only. No
sprites, game, desktop, export or installation. A complete action and its
multi-angle review are required before proposing a correction. Original R13
rest idle and prior approved attacks remain protected.

## Diagnostic correction, separate from garment performance

The retained BMesh head-envelope diagnostic fails an additional convexity test:
211 saved face planes exclude some of the envelope's own vertices by more than
2 micrometres. Flipping three inward planes does not correct the construction.
The largest self-containment residual is approximately0.154 local units after
that attempted orientation correction. This is a reproduced invalid proxy,
not evidence that the actual head or cloak has those dimensions of penetration.

`export_head_core_cloud_v2.py` gathers the unchanged actual used head surfaces,
Head-bone transforms and actual120 fixed targets at649 times. It retains the
failed script without executing its hull stage. `build_head_core_qhull_v2.py`
uses an isolated SciPy1.17.1 analysis dependency outside the shared runtime;
explicit index mapping, outward face orientation, closed-edge counts and a
complete all-source-point containment check. The new envelope has829 vertices,
1654 triangles and maximum containment error9.2723e-8 local units. This passes
the containment criterion, but `audit_head_core_qhull_v2.py` finds2654 unsafe
target samples under the unchanged5mm clearance/inside criterion. Therefore
this proxy is rejected before insertion or simulation. It does not fix cloth.

The independent audit's scopes are explicit: a mathematically valid envelope
does not imply compatible attachments or successful cloth collision. The new
three-stage helpers do not alter any original object or scene file. External
receipts remain under the private `head_core_qhull_v2` analysis directory.

## Controlled garment-mass trial

`native_garment_mass_v1.py` retains the rejected single-outward V2 recipe and
changes only `ClothSettings.mass`:0.05 to0.001kg per vertex, over2580 vertices
(129 to2.58kg total). This is an explicit lighter-garment hypothesis; calibrated
wool properties or a proven root cause are not claimed. Blender cloth mass is
per vertex; the original donor cloak builder also records it that way.

No collision response, padding, solver quality, self/object exclusion, goals,
rest geometry, body motion, wind, noise, smoothing or projection changes.
The already audited target fixture is exactly equivalent. Startup verifies
the actual mass and writes `mass_setup.json`. A fresh output directory and
45-minute, hidden two-thread runner preserve earlier trials and logs.

The first saved-setting audit fails before a result because string RNA
properties have no `is_array` field. Its bytes and log remain frozen.
`audit_garment_mass_setup_v2.py` fixes only that inspection API handling.
Reopened baseline and candidate agree on all writable cloth/contact/effector
and active private-collider properties except mass. Complete target shape-key
arrays and the rest rig are exact. This verifies the intended controlled
experiment, not actual garment quality.

**State at this record:** native solve in progress; no complete candidate or
author proposal. Full saved cloak/body/equipment/floor/structure/preservation
audits and actual complete two-angle visual review are still required. Safe
early standing frames do not establish a corrected fall or corpse hold.

### Mass-trial result: rejected

The native garment-mass trial regresses helmet contacts:46 pairs at130 and220
at140, versus the baseline's clear130 and34 pairs at140. It is stopped; raw
snapshots, actual setting audit, logs and failed setup remain. The authoring
agent inspected matched quarter-view140 pictures. Both contain raised folds
around the neck opening; neither is a complete or approved action. Correcting
an implausible numerical mass alone does not establish the clipping cause.

`inspect_failed_neck_contacts_v1.py` classifies the baseline140 raw contacts:
six cloth triangles, all with zero pinned vertices, none of their ten vertices
being a neck pin or one-edge neighbour of a neck pin. Thus a directly fixed
contact face is not reproduced; contact classification is not unique causation.
The independent read-only count is30 pairs, versus the live solver log's34;
this discrepancy remains disclosed rather than silently equating entry paths.

###43-support trial: in progress

`native_shoulder_only_v1.py` retains33 back-seam, six front-clasp and four actual
skin-shoulder supports. It frees77 neck-tracked points as physical cloth.
Every retained goal and the rest/world mesh match the already audited fixture
subset. All unchanged body/action and whole-cloth acceptance gates remain.
Baseline0.05 vertex mass and original single-outward collider recipe are
retained so support selection is the controlled change. No collision exception,
projection, smoothing, wind, noise, body/weapon/material or source-file edit.

The43-support recipe tests whether freeing the neck opening helps; it is not
a proven diagnosis or improvement. A new saved43-point audit preserves the
649-time actual body/gear/archived guard/floor distances and surface bindings.
A native solve, complete saved/displayed garment gate and whole-action visual
review are required independently. The head-envelope and mass trials stay
rejected. No sprites, export, installation, game or desktop.

The43-support trial also fails helmet contacts at140 (51 live pairs) and is
stopped/rejected. A subsequent actual43-goal/helmet clearance sweep finds the
six clasp supports too close for a10mm outer collision margin:165 unsafe
samples against the15mm aggregate criterion, minimum6.619194mm at192.5. No
thicker collider is inserted. A read-only head proximity/winding diagnostic
puts the actual140 helmet-contact vertices91-131mm from head skin, with near
zero generalized winding. Therefore expanding/rebuilding the skull is not
justified by those contact witnesses; the collision is with helmet geometry
well away from the actual skin. The cut head surface is not certified closed,
so winding is diagnostic, not a definitive interior test.

### Native resolution trial: in progress

Return to the exact120-support single-outward baseline. `native_resolution_v1.py`
changes only native cloth quality24 to96, retaining collider properties,
supports, mass, rest, source motion, materials and every body/contact gate.
This is a solver-resolution hypothesis, not an established cause. A failed
native body/gear contact at a review checkpoint stops the candidate immediately
with its raw snapshot and explicit rejection; no failed full-action movie.
Fresh60-minute hidden two-thread runner, frozen prior bytes/logs.

Resolution V1 was stopped incomplete during warmup, not certified as a full
fall failure: raw contacts grow to1559 at40. The saved actual settings confirm
quality is the only parameter changed. No complete replay/movie exists.

## Starting garment defect and separate3D rest correction

`audit_initial_garment_v1.py` reproduces an initial, unsimulated mid-surface
intersection before any fall:20 torso pairs and60 clasp pairs. This establishes
an invalid starting garment, not sole causation of every later helmet contact.
`audit_anchor_volume_v1.py` finds no inside anchor witnesses at120/140/192.5;
clasp/helmet are geometrically closed after1micrometre welding, torso is cut/open.
Thus no anchored interior point was reproduced at those three poses. The old
goal-distance audits alone did not inspect the complete starting surface.

Only free initial mantle geometry changes in the new fit; never project or
smooth raw solved trajectories. Original120 anchor positions and the lower
cape stay exact. Whole original model, body/action/materials remain read-only.

- Rest V1 clears the clasp but leaves11 torso pairs. Normals alone did not
  resolve the patch around the arm. V2 back-direction fit exceeds the3cm bound
  and is rejected; no bound is relaxed.
- V3 small continuous patch search clears raw mid-surface contacts, but a
  reopened actual2mm shell still has5 torso,10 clasp and6 helmet pairs. That
  shape is not promoted on a raw-only pass.
- V4 searches only permitted small free-mantle patch movements against the
  **actual2mm shell** and all displayed body/equipment. Each accepted step
  lowers total contacts. Reopened whole-shell contact count is0;120 anchors
  and lower cape exact; maximum source-rest displacement24.103951mm within
  the3cm bound. No source scene or body/weapon pose changed. Still no native
  fall/self-contact certification.

`audit_fitted_rest_v3.py` reopens the source independently of the fitter's live
state and verifies the V4 proposed shell. Its V3 failure remains retained.
The one initial quarter-view production-material preview is inspected by the
authoring agent. It preserves the overall mantle/clasp silhouette; this is
one still, not complete motion or independent review.

`native_fitted_rest_v1.py` now rebuilds the physical garment from V4 free-mantle
rest changes, preserving exact original source coordinates on120 anchors and
the entire lower cape. Actual444-frame goals remain bitwise identical to the
previously649-time audited fixture. It repeats the actual whole2mm initial
shell gate on its newly rebuilt garment before physics. Baseline solver24,
mass, collision settings and source body/action remain. All saved whole-cloak
contact/floor/structure/preservation and full visual gates still required.
Native contact checkpoints fail closed and preserve evidence. No post-solve
display correction, wind/noise, contact exception, sprites, export/install.

**Fitted-rest result:** REJECTED at140,102 actual helmet contacts. Starting
shell correction alone does not fix motion. Its inputs/logs remain frozen.

Process correction: inspect the entire proposed starting cloth **with its
actual shell**, not just goal distances or raw centre-surface intersections,
before a physical bake. Report initial-fit and full-motion results separately.
Safe anchors, a cleared starting shape or a diagnostic image do not certify
the complete animation.

## Elastic supports and exact deformed-face diagnostics

Blender4.4 cloth.cc raises group weights to the fourth power and classifies
values at SOFTGOALSNAP .999 as rigidly pinned. `native_soft_goals_v1.py` changes
only120 group weights1 to.999, retaining the fitted rest, nominal targets,
body, colliders, margins, solver quality and all source assets. Actual saved
weights imply elastic goal springs by source inspection; no direct C-memory
flag observation is claimed. Nominal input targets stay bitwise exact, but
physical fabric is allowed to drift. `audit_soft_native_setup_v1.py` reopens
and verifies all444 nominal targets/controller/rest and actual weights .999;
it never claims physical pin equality.

Initial raw contact checks are clear through130. At140 the trial fails with
8 actual helmet pairs and maximum clasp drift24.014379mm. It remains REJECTED,
not a complete fall. Quarter130 is an inspected diagnostic still only; the
shoulder fabric is angular and the clasp fit/full action remain unapproved.

The first retained contact locator finds0 because it uses resting triangle
indices for quads after deformation. `inspect_soft_contact_v2.py` re-tessellates
unchanged source faces using actual retained positions. It reproduces all8
native pairs, in2 triangles on vertices1162/1163/1211/1212; none are support
vertices or within one edge of neck supports. This is an implemented diagnostic
correction, not proof of the physical cause. Never certify a deformed quad mesh
using unexamined rest-pose triangulation. Saved evaluated-shell checks already
use evaluated tessellation.

`native_soft_resolution_v1.py` changes only quality24 to48 from that rejected
elastic trial. Same starting fabric, mass, nominal goals, actual .999 weights,
collision response/margins and no exclusions/wind/noise. Full complete-native
and saved whole-shell/visual requirements remain; finer resolution is a test,
not a proven fix. The private `soft_resolution_v1` run is currently underway.
No complete death candidate, author proposal, sprite export or installation.

Primary source for the classification (read against Blender4.4, not latest):
https://raw.githubusercontent.com/blender/blender/v4.4.0/source/blender/blenkernel/intern/cloth.cc
https://raw.githubusercontent.com/blender/blender/v4.4.0/source/blender/blenkernel/BKE_cloth.hh

## Rendered thickness regression and target-safe buffer trial

The48-step trial passes raw checkpoints through170, but does not pass the
whole action. Actual2mm shell at150 has8 helmet pairs. At180 raw cloth reaches
head10 and helmet4 pairs; the native gate exits nonzero and no full replay
exists. `soft_resolution_v1/rejection.json` and all samples/logs remain.

`audit_native_checkpoint_shell_v1.py` initially includes the editable simulated
cloth itself in the displayed protected list, producing false self-pairs.
V2 explicitly excludes both old and new garments, retaining every source
body/equipment part; it independently reproduces8 real helmet pairs at150.
The false-selection receipt is retained separately. Do not certify a starting
setup's visible-object list as the protected source list without exclusions.

`audit_head_goal_volume_v1.py` checks actual nominal targets against actual
head skin at649 times, rather than a rejected convex envelope. Minimum head
distance12.648842mm, no inside winding witnesses; welded head remains open
(128 boundary edges). Thus no closed-volume proof is claimed. This does not
prove attachment paths are safe inside an inferred head volume or cause the
cloth failure, but it supplies an actual surface-margin measurement.

`preflight_head_helmet_margin_v2.py` requires6.5mm on all120 nominal targets
against both actual sources at649 times:3mm proposed private outer margin,
2mm cloth distance,1mm half-shell,.5mm spare. Minimum head12.648842mm and
helmet6.619194mm; no unsafe samples. This strengthens the5mm baseline input
criterion. It does not certify actual elastic attachment drift or cloth faces.

`native_head_margin_v1.py` retains the fitted rest,120 .999 supports,48 steps,
all other solver/material/source/body/contact settings. Only private head and
helmet outer margins2 to3mm change. It also evaluates an actual2mm shell at
retained checkpoints, includes all protected source body/equipment/floor, and
fails closed if any contact or floor failure occurs. Diagnostic evaluation
must leave native points bitwise unchanged. Shell checks are sampled, not
continuous or half-frame coverage; complete saved audits/review remain required.
No cloth exclusion, scene/model hiding, projection, wind/noise or source edits.
This trial is now REJECTED at160: actual2mm shell has8 helmet contacts.
Source/logs/checkpoints retained; no author-ready death movie or installation.

## Sole thicker-helmet proxy, with valid starting fabric

The retained thicker proxy is not inserted alongside the thin source collider.
`preflight_guard_only_v1.py` verifies its closed positive-volume geometry and
all120 nominal goals against it at649 times. Minimum gap5.880908mm exceeds
5.5mm (2mm proxy outer,2mm cloth,1mm half-shell,.5mm spare). The nominal-goal
pass alone misses20 initial actual-shell/proxy pairs; those are separately
reproduced by `preflight_guard_initial_shell_v1.py`. No native bake is launched
on that invalid input.

`fit_guard_initial_shell_v5.py` starts from V4 and fits only permitted free
initial mantle points against every actual body/gear part plus the proxy.
`audit_guard_fitted_rest_v5.py` reopens the earlier unfitted source independently:
actual2mm shell/proxy/body contacts0,120 anchors/lower cape exact, maximum
cumulative source displacement still24.103951mm under the unchanged3cm bound.
Fit input SHA2560f535333660b4122dc4c5da722e60172317f94ad92b4fc4ea07745b80d67f1d5.
This is a new initial3D shape, never projection of a physical/display frame.

`native_guard_only_v1.py` jointly tests that corrected starting rest and using
only the thicker helmet proxy. The private thin-helmet collision modifier is
removed; its rendered original remains untouched and still participates in
every actual body/gear contact audit. Head remains3mm, other margins2mm,
120 .999 supports,48 steps; gravity only, no exclusions or raw/display edits.
Ownership checks before and every physical frame require26 original private
body/gear representations plus the one proxy, sole outward normal proxy and
separate source/private settings. Floor remains another active collision object.
`audit_guard_only_scene_v1.py` reopens the saved scene and confirms28 active
colliders including floor, original thin helmet inactive, proxy closed,
9 source/proxy parent matrices exactly equal. `audit_guard_only_targets_v1.py`
confirms all444 nominal targets/controller/world matrix equal the old audited
fixture; only permitted initial free rest uses V5. Physical attachments are
elastic, not exact pins. Both setup gates pass; complete physics/contact/floor/
structure/source-preservation/visual gates remain. This native run is REJECTED
at250:252 actual2mm shell/helmet pairs. Complete candidate not saved.
This is not a single-variable causal experiment or a completed proposal.

## Remove a redundant interior collision surface

`audit_helmet_world_orientation_v1.py` finds positive world volume on the
actual original helmet, so reversed original normals are not reproduced.
`inspect_helmet_components_v1.py` instead finds two closed disconnected
810-vertex/1616-face surfaces in the solidified private proxy. They have no
boundary crossings. `inspect_proxy_material_coverage_v1.py` samples990 source
vertices and1616 source triangle centroids: one positive closed component
covers all2606; the other covers1760. Positive net volume alone missed this.

`outer_guard_envelope.py` requires a unique full-coverage component, no
cross-component crossings and every removed vertex inside the retained one.
It copies the exact810 outer local coordinates/faces into a private collider,
without expanding them or changing visible source equipment.
`preflight_outer_guard_v1.py` checks120 actual nominal goals at649 times,
both nearest-surface distance and closed-envelope winding. All are outside
and at least5.880908mm away (required5.5mm). This is finite sample coverage,
not proof about arbitrary continuous surface points or physical attachment drift.

`native_outer_guard_v1.py` wraps the frozen sole-proxy route with only this
private collision geometry correction. V5 initial garment,120 elastic .999
goals,48 steps,all body/material/action inputs and complete original-visible
body/gear/shell/floor checks remain. Its native run is REJECTED180:12 actual
shell/helmet pairs. The redundant surface correction alone is insufficient.
No completed or author-approved death result, sprite export or installation.

## More collision samples in the actual failing collar patch

`inspect_outer_failure_v1.py` reproduces4 raw cloth/helmet and4 raw cloth/
outer-envelope pairs at180. The actual2mm shell has12 helmet pairs. All three
native vertices of that contact triangle (1413,1462,1463) remain outside the
closed envelope,5.135–23.701mm from it; the face between them crosses it.
Guard/source surface crossings0. This is sampled geometry evidence, not proof
of a unique solver cause or a licence to ignore the contact.
Blender4.4's official `blenkernel/intern/collision.cc` implements triangle
intersections, closest-point and closest-edge checks; this is not a claim
that native cloth only tests vertices. Local mesh refinement changes the
physical face size/flexibility and is a testable hypothesis for this case.
Source: https://raw.githubusercontent.com/blender/blender/v4.4.0/source/blender/blenkernel/intern/collision.cc

`refine_collar_patch.py` starts from that frozen seed and expands by two edge
rings.49 copied-cloth edges get two cuts, adding174 free simulation vertices.
All original2580 coordinates in the fixed-rest and444 target keys remain
bitwise exact. Original120 .999 goals remain; all added goal weights are zero.
`preflight_refined_patch_v1.py` confirms these and an actual2mm initial shell
clear of the original body/gear and sole outer helmet envelope. Source garment
and protected model/action remain archived untouched; copied-cloth UVs/materials
interpolate, so source face/UV-layout equality is superseded by exact new-input
layout checks, with unchanged donor material graphs and full seam gates.

`native_refined_patch_v1.py` adds only this initial physical sampling change
to the frozen outer-envelope route. It records exact physical input separately
from raw simulation/replay and retains complete actual body/gear/shell/floor
checks. New input is2754 vertices, not2580; reports/audits must use that count.
`audit_refined_targets_v1.py` reopens all original supports/controller/rest and
the complete new input face/UV/material layout. The refined native run is
REJECTED140:8 actual2mm helmet pairs. Full saved preservation/floor/structure
and multi-angle review remain;
no numerical setup pass establishes a complete action or author acceptance.

## Lower-mass test on the refined elastic construction

Blender4.4 `cloth.cc` assigns `sim_parms->mass` to each ClothVertex (initial
assignment around722 and later updates around261), rather than distributing
that setting across a garment. Source:
https://raw.githubusercontent.com/blender/blender/v4.4.0/source/blender/blenkernel/intern/cloth.cc
The refined mesh has2754 vertices, so .05 gives137.7 summed numeric mass,
versus129 before refinement. Adding free vertices also changes local mass and
spring discretization; it does not isolate collision sampling alone. These
are numerical sums, not a calibrated real garment-weight measurement.

`native_refined_light_v1.py` tests only mass .05 to.001 (sum2.754) against the
frozen refined route. That earlier mass-only trial used rigid goals and the
old invalid starting geometry/proxy, so it does not settle this corrected
elastic construction. All geometry, initial rest, supports, body/motion,
collisions, margins,48 steps and complete rendered contact gates remain.
`audit_refined_light_mass_v1.py` reopens both actual setups and requires only
the mass RNA setting to differ, with full shape-key arrays/rest rig exact.
`audit_refined_light_targets_v1.py` keeps the complete refined target/input
checks with the new expected mass. Native solve is STOPPED_INCOMPLETE at
warmup90:712 raw body/gear crossings, clasp drift109mm. No full fall/replay
judgement, and no raw full action was saved. The first owned stop wrapper
refuses on the active log's sharing lock before terminating anything; V2
reads with FileShare.ReadWrite, verifies the exact native child/waiting parent
commands, and stops only that owned child. Source/setup/progress/logs retained.
No raw/display projection, sprite export or installation.

## Controlled stronger elastic attachment springs

`audit_attachment_goal_volumes_v1.py` finds no static120-target winding
containment witnesses in visible body/gear; closed/open mesh metadata retained.
This is one pose, not a full volume certificate. Three target pairs are closer
than2mm, one lacks a shared mesh edge; not a self-collision causality claim.
`audit_evaluated_attachment_targets_v1.py` directly tests the cloth-disabled
evaluated mesh against nominal input (not just stored key/controller metadata).
V2 extends this to444 integer and324 half-frame poses,768 total; all below
1e-6m error. It certifies evaluated target motion only, never physical anchors.
The V2 scope sentence has a wording defect; these explicit limits govern its
interpretation. Complete source-body and physical-cloth checks stay separate.

`native_refined_spring_v1.py` uses the frozen refined input and stable .05 mass,
changing only elastic goal stiffness1 to50.120 original .999 supports remain
nonrigid; targets, body/action/gear, initial garment and collisions unchanged.
`audit_refined_spring_settings_v1.py` fails before inspection: multiline
injection leaves a leading semicolon in its parent checker. V2 constructs the
original checker directly and reaches the real comparison, which exposes both
`pin_stiffness` and `goal_spring` RNA names. Official `rna_cloth.cc` maps both to
the identical `goalspring` SDNA field:
https://raw.githubusercontent.com/blender/blender/v4.4.0/source/blender/makesrna/intern/rna_cloth.cc
V3 requires exactly those two aliases to differ, both1 to50, mass.05 unchanged,
all other actual settings/contacts/effectors/colliders equal and full shape-key
arrays/rest rig exact. It passes. Failed checkers/logs are preserved; the native
recipe did not change during these checker corrections.
This is a test of inadequate attachment response, not a proven root cause or
completed repair. Native run is REJECTED: actual2mm shell crosses the original
visible helmet22 times at frame130. No complete replay saved. The stronger
spring improves standing clasp drift to about2-3mm but does not repair the fall.
REJECTED_REFINED_SPRING_V1.json freezes that evidence. All complete contact/
floor/preservation/topology/visual and source-approval protection gates remain.

## Helmet-only solid-core input investigation

The existing closed outer helmet proxy still follows a concave helmet shape.
Whether its cavity permits the observed contact is a hypothesis, not a proven
cause. A new QHull over its actual810 vertices fills that concavity without
expanding extrema. This is not the earlier rejected Head hull. No visible
helmet/body, material or motion changes. Export/read-only preflight scripts
check all120 actual evaluated goals at649 half-frame times against5.5mm margin,
then the actual complete initial2mm garment shell against all body/gear and the
core, including contained shell points. Unsafe inputs must be rejected before
physics. Every previous failed source and output stays unchanged.

The helmet-only core is REJECTED_INPUT:921 unsafe goal samples (minimum gap
0.019mm), though its initial shell is clear. Extra rear-collar points1310,
1359,1360,1361,1408,1409 all have unsafe full-action neck/chest trajectories;
neither binding is used. The first binding checker hits an empty evaluated
triangle set; V2 skips only actual empty triangle sets and completes the unsafe
verdict. REJECTED_INPUT_STUDIES_V1.json retains the scripts/logs/receipts.

## Collision-solving iterations only

The first spring failure's deformed-quad contact audit locates four free faces,
six vertices, no original goal vertices or vertices one edge from the neck.
This motivates a contact-solver study rather than forcing more unsafe anchors.
`native_collision_quality_v1.py` retains the safe refined spring input and changes
only collision_quality12 to48. Saved RNA regression requires exactly this one
contact setting to differ; all settings, effectors, private collider settings,
target keys and rest rig equal. Original120 goals/controller, connected2754
input/seam and saved810-vertex envelope audits pass. Actual evaluated targets
at768 times also pass, maximum error0.146micrometres. This is still a native
trial, not a review-ready repair. Complete action/contact/floor and visual gates
remain mandatory, with a60-minute hidden/two-thread process limit.

The trial is now REJECTED at140:82 actual helmet intersections. It clears130
only; no complete repair. REJECTED_CONTACT_QUALITY_V1.json freezes final evidence
and the failed partial-phase collector (wrong JSON field, no receipt written).

## Feasible shoulder/back/clasp attachments

Rigidly fixing all120 old supports is unsafe. `preflight_fixed_collar_faces_v1.py`
finds49 unsafe poses, then V2 repeats using complete original polygons (avoiding
triangles whose fourth quad corner could remain free).39 wholly fixed polygons
still cross Lord_Helmet_Sphere.001 at49 poses, starting181.5. This is a reproduced
input overconstraint; it does not by itself prove the earlier140 failure's cause.
The point-only minimum-distance gate did not protect complete fixed surfaces.

`native_feasible_shoulders_v1.py` releases77 neck-bone supports and holds43
shoulder/back/clasp points exactly. Their original trajectories, all120 stored
target keys, V5 initial rest, refined layout, body/action/gear and collision
geometry/settings stay unchanged. The43-mask has no wholly pinned polygons;
that removes this particular rigid span, not a physical-clearance certificate.
New setup audits check both actual membership/weights and unchanged complete
input/controller/settings. Original body/shell/floor rejection gates remain.
All444 actual physical attachment positions are measured after a completed solve.

This differs from the earlier43-support probe: the older probe used the unfitted
start and old helmet response; it failed140 and remains rejected. Current input
has a separately verified complete2mm-shell-clear V5 rest, exact sole outer
helmet envelope, local physical refinement and actual-body collider audits.
No rejected core or extra six-point binding is used. It is still a private
trial, with no complete review candidate, sprite export or installation.

### Result and combined test

The43-support-only test is REJECTED130 with12 actual visible helmet contacts;
REJECTED_FEASIBLE_SHOULDERS_V1.json preserves the source/evidence. Combining
its feasible rigid supports with48 contact iterations is a separate controlled
test. Reopened actual settings match except collision_quality12->48; all120
stored targets/rest/controller and actual43 selected supports pass independently.
It remains incomplete. Its stationary settling phase has0/59/804/65 raw body
contacts at10/20/30/40; this is no guarantee of the displayed action's quality.

The attempted stop collector V1 fails because a live log disallows exclusive
hash reads; V2 fails because Invoke-Expression has no script-root binding.
V3 preserves both and substitutes an explicit root with shared read-only log
access. Its regression guard refuses to stop when the current contact count
has already fallen below800. No stop occurs. Failed sources/logs remain frozen;
do not treat these helpers as completed simulation receipts.

### Reproduced starting-cloth self-intersections

`audit_rest_self_contact_v1.py` inspects the actual evaluated starting garment,
with cloth disabled, rather than inferring validity from body clearance. It
finds9 nonadjacent triangle crossings; pairs sharing a vertex are excluded,
matching connected-face self-collision behavior.13 distinct non-edge point
pairs are under1mm, a diagnostic rather than an instruction to weld them.
This exposes a gap in earlier initial-rest checks. It does not prove unique
causation of every later failed helmet collision.

`fit_self_clear_rest_v1.py` explores at most10mm changes to initial free mantle
fabric, preserving all43 rigid positions, lower cape, topology, UVs/materials
and body/action/gear. Whole actual2mm shell is checked against all rendered
body/gear and the retained helmet envelope. A fit must remove every starting
self-intersection without adding body contacts. It does not alter simulated
frames. Any successful input still needs a fresh complete physics run, saved
contact/floor/structure/preservation audits and whole-action visual review.

### Initial fit result and fresh native rebuild

The fit removes all9 starting self-intersections in three bounded steps;
largest displacement6mm. Full actual2mm shell/body/gear/proxy contacts remain0.
The first native rebuild refuses bitwise equality between evaluated attachment
positions and stored rest before any solve. Those coordinates differ slightly
through evaluation. V2 applies only the measured free-fabric delta to the
original stored rest, leaving every fixed support and lower-cape point bitwise
unchanged. Actual reconstructed starting self/body/shell gates run again.

Fresh reopened setup checks pass43 selected weights/full444 target paths,
complete controller, actual unchanged cloth/contact/effector/collider settings,
rest rig, topology, UV/material indices and lower cape. A separate read-only
starting audit repeats0 nonadjacent crossings. All three approved source scenes
retain their hashes. Initial two-angle Cycles pictures preserve the Lord's
appearance; they are unsimulated input only, not action approval.

The separate collision48 trial grows to1645 raw body contacts at60. The retained
V3 stop collector now meets its guard, captures unchanged shared-read log
snapshots and stops only the exact matching native process. It remains
STOPPED_INCOMPLETE, never a completed or approved action.

`self_clear_rest_v2` is the current full native trial with the original43-support
settings (contact12). Warmup10..60 is body-clear. The input checkpoint freezes
the correction and failed evidence; it does not promote the death animation.

### Surface mismatch reproduced on the failed phase

Self-clear rest advances past130 but is REJECTED140 with4 raw helmet contacts.
Its2mm shell checkpoint is clear, which motivates comparing actual surfaces.
`audit_failed_tessellation_v1.py` compares initial and deformed triangulation
of the exact same retained raw positions. Initial triangles:0 helmet/proxy
contacts. Deformed quad triangles:4 helmet/12 proxy contacts.366 triangle
definitions change; both contacting triangles belong to original polygon705
and neither exists in the initial split. This is a reproduced geometry
representation defect, not evidence that the original physics can complete.

Blender4.4 `cloth_from_mesh` allocates cloth `vert_tris` from `mesh->corner_tris`
when building the cloth object (cloth.cc772-800):
https://raw.githubusercontent.com/blender/blender/v4.4.0/source/blender/blenkernel/intern/cloth.cc
The new physical input makes those initial triangles explicit, keeping the
simulation and rendered replay on one surface definition.2754 vertices,
all key coordinates,43 supports and source asset materials remain; triangle
corners map exact original UVs/material indices. New internal edges change
the spring graph, so this requires a new complete simulation, not replaying
the old solve as a successful result.

Mesh reconstruction V1 fails weight equality before physics. V2 explicitly
rebuilds all original groups; its standalone geometry check passes, but actual
motion fails by1.864m. Read-only action-slot inspection shows the action exists
while its slot is null, versus original KEKey.009. V3 restores the exact slot.
Both standalone and actual fresh native setup now pass all768 evaluated target
times (maximum0.146micrometres) and reopened complete keys/groups/controller,
world matrix and UV/material mapping. These new tests prevent metadata-only
controller preservation from being mistaken for active motion.

`replay_triangle_regression_v1.py` applies the new explicit surface to the old
failed raw140 points, moving no point. Actual full raw/body/gear and2mm shell
contacts are0: baseline4, candidate0. This is a single retained-frame geometry
regression only, not new physics or action completion. The full fresh native
case is `explicit_triangles_v3`; all saved and whole visual review gates remain.
