# R25 Run Mantle

X-ORDERS-03 remains OPEN. No sprites, runtime, installation or game changes.

Author2026-10-13: "The mangle is falling off and bunching up around the helmet.
It's turning into a loose scarf. It might need more weight."
This rejects R24H RUN appearance. The alert has not been reviewed.

## Contract

| Requirement | Evidence Required |
| --- | --- |
| Mantle remains a shoulder garment, not a scarf or cuffs | Complete equipped multi-angle motion and author verdict |
| Helmet, shoulder and shield fit | Actual rendered garment identity, scoped contact checks and unobstructed views |
| Original run, head, equipment, colours and frozen cape remain | Fractional source/world-geometry and semantic asset comparison |
| No surprise live physics | Exact raw native samples, saved playback and no enabled live physics |
| Weight is tested independently first | Exact native-stage recipe comparison |
| Starting cloth is valid | No collapsed edges, degenerate triangles or disjoint self-crossings before bake |
| No masked failures | Existing source-input/coverage, remaining contacts and loop debt explicitly retained |

## Preserved Baselines

R24H scene SHA45bc8a542cf0bd4342c97637c2a15127f0cc265e0a5dae0beb26e05e4067914c,
source checkpoint3164b30b29, is rejected for appearance despite sampled selected
crossing counts of zero. R23 raised-head body source and R16 colour approval,
R19 shown walk approval, all older scenes/media and the unreviewed alert remain.
Large local artifacts live in the owned D review folder, not Downloads scratch.

## Findings

1. Mass0.3 to0.6 alone fails appearance. Independent actual pre-bake comparison
   confirms only mass changed. Three matched native-material views at121/186/241
   still expose shoulders and show scarf/cuff bundling. Raw playback and
   protected motion pass their scoped checks; these do not certify drape.
2. Turning off mantle wind at original mass also leaves rolling at186. This
   diagnostic is not a proposed no-wind garment; final headwind remains required.
3. The inherited rest mesh is invalid. R21/E contain3zero-length edges and
   6degenerate triangles. Vertices200/229/741/798 coincide in an interior strip,
   with distinct UVs and graded sewing weights. Welding them would not restore
   the original cloth chart. E has78 disjoint rest-face crossings, including
   4fully hard pairs, with no self-collision exclusion group.
4. Preserved R12 native cloth has the same1425-vertex polygon topology and UVs,
   but0collapsed edges,0degenerate triangles and0self-crossings. Its attachment
   inverse differs from E. Literal local copying is invalid; map the chart
   through current inverse times source world matrix at the recorded pose.
5. Independent normal-projection fitting at the starting run pose cannot meet
   the unchanged0.2 displacement guard for this clean chart. Both E forearm
   hulls and D actual skin trials stop before baking. Their logs/helper versions
   remain preserved; no guard was widened.

Invalid rest geometry is a definite input defect, not by itself proof of the
sole cause of rolling. Zero target intersections missed the visible failure
because uncovered shoulders can be numerically clear.

## Initialization Candidate

Initialize clean R12 cloth on the preserved R16 relaxed pose, using current
sewing weights, UVs, materials and attachment. Transition to the run over the
first60 settling frames, then capture native241..481 against original run1..241.
Rebuild actual closed skin and equipment tracks on this warm-up, with exact
relative half-phase weights. Mass, headwind and final body motion are unchanged.

The first preparer is invalidated: it disabled Cloth too late and retained
inapplicable old warm-up metadata. It was stopped before promotion; its source
and log are preserved. Corrected startup2 disables all Cloth before pose sampling,
frees the cache, uses the actual241 endpoint and checks481 evaluated half phases.
Measured body/gear world drift1.549720764e-6 is below the unchanged2e-6 gate.
Starting raw cloth has0collapsed/degenerate/self-crossed faces, minimum edge
0.020661; actual body and board crossings are0. These initial contacts cover
body/board only, not every worn part or containment.

The preparer's `original_run_restored_for_output` field is recipe intent,
not proof from its native stage. Frozen-output preservation is established only
by the separate final source audit. Original pre-roll-repeat gates do not apply
to a deliberate relaxed startup; `input_capture.py` instead tests the actual
captured inputs against the restored original action.

## Review State

The clean-start full native bake completed and FAILED appearance in all three
matched multi-angle121/186/241 inspections. Shoulders remain exposed and the
mantle collapses into cuffs/scarf. This is not a pending bake or a corrected run.
Saved raw/frozen playback fidelity and source motion do not repair that failure.
The final captured input tracking passes2e-6, while selected skin envelope
coverage still fails the unchanged0.001 gate. No video was promoted.

## Short Contact Reproducer

The second reviewer found no stale native cache, rest-key, scale, gravity or
sampled collider orientation defect. The clean native stage has zero cached
frames. Do not reactivate the outdated frozen cache to infer past native physics.

A31-frame paired diagnostic fixes every rig bone, attachment matrix and collider
vertex at relaxed frame1, with mantle wind response0 only for load isolation.
Actual frame-by-frame freeze checks are exact. Contact-on immediately stretches
edges4.505x (33above2x), reaching9.717x/256edges at31. Contact-off is1.009x at2
and1.013x at31, with0edges above2x and0exact disjoint self-crossings. Both live
evaluated solvers report SUCCESS; that does not establish sound geometry.

The first contact-on self-crossing field originally used BVH candidates. Its
helper/report remain preserved; `static_comparison.py` recomputes exact segment
intersections from both raw recordings independently. Do not generalize box
overlaps as penetration tests.

Fresh one-step per-collider tests reproduce the full-contact result exactly.
Body, closed heater and several shield/support contacts cause extreme strain;
helmet and weapons do not in this fixed pose. The combined contact shells are
0.053 for most surfaces and0.098 for the heater. The actual body minimum free
cloth gap is0.0104803: no initial face crossing, but69 free vertices are inside
its outer contact envelope. Initial surface-crossing checks alone missed this.
Nearest-normal sign is local and does not prove closed-volume containment.

Two isolator helper failures were preserved before correction: Blender permits
one Cloth modifier per object; RNA StringProperty has no is_array attribute.
Fresh modifiers now use receipted writable-RNA snapshots and getattr for arrays.
All future producers use --python-exit-code1; Blender's default exit0 does not
establish script success after a traceback.

## Contact-Shell Trial

A separate trial reduces cloth distance and each obstacle outer thickness to
0.003 (combined0.006), retaining source geometry, mass, pins, wind, solver and
motion. The native before/after comparison proves exactly20 shell-only changes;
all other actual recipe categories are identical. This is a physical contact
recipe change, not a lowered intersection or source-preservation acceptance gate.

Static31 frames now retain0exact self-crossings, with one residual edge above2x
at31. A61-frame moving pre-roll with original headwind avoids the prior extreme
strain, but is not the complete captured run or visual acceptance.

Independent all1275 free/unexcluded starting-vertex containment then finds body
clear (6closed oriented components,0inside/ambiguous), but14confirmed free
vertices inside the closed heater proxy and37entirely-free surface crossings.
The proxy depth reaches0.0671447. The initial shell-only trial is RED for this
input defect: reduced margins cannot remove a pre-existing volume overlap.
Do not full-bake or call this stage clean. `build_shell.py` now requires a
same-source independent starting-contact receipt before any full native bake.
Actual rendered board clearance is not proof that its proxy shape is valid.

No mass-only, wind-off, clean-start or shell trial is author-approved.

Second review: /root/run_cloth_review. Configuration comparison, invalid-rest
findings and corrected preparation/readback semantics were reviewed independently;
rendered appearance remains parent self-review plus pending author verdict.

## Actual Equipment And Failed Fits

The independent actual-board test confirms that all14 vertices contained by the
convex proxy are outside the rendered concave board. Its closed1430-vertex
surface has0initial mantle crossings, but minimum gap0.001388854 is below the
proposed combined0.006 contact shell. Matching visible geometry therefore still
requires a proper initial garment fit, not just a different proxy.

The questioned R6 handle and R9 handle/strap are current, visible, opaque gear
attached to the left hand, not hidden remnants. They have57/30/28 initial cloth
crossings respectively. Real straps and their padded closed copies are both
in the contact collection; this redundancy is observed, not yet established as
the cause. Do not discard current equipment merely to obtain zero contacts.

Two actual-board/initial-fit trials stopped before simulation or saved-scene
promotion. The first reached vertex clearance but left thin straps crossing
cloth face interiors after80 iterations. The second, with explicit face
separation, reached the unchanged0.20 displacement guard at iteration29. Their
logs, reports, helper versions and intermediate coordinates are retained.
No arbitrary fitted surface was accepted. The current fit helper still lacks
a complete symmetric face-interior proximity gate; vertex-only clearance is
not sufficient even when no face crossings remain.

Read-only whole-arm lowering at0/10/20/30/40 degrees found no clean startup pose.
Actual hardware remains in the tests; body/board crossings increase as the
shield arm lowers. This is feasibility evidence, not a saved correction or a
physics bake. An earlier epsilon-BVH shell count was explicitly invalidated;
the geometric crossing and containment rejection remains valid.

The earlier R16 visible relaxed-idle mantle has identical topology and both UV
layers, and its relaxed body/gear match the current startup exactly. However,
that surface has2disjoint self-crossings and199entirely-free hardware crossings
(141R6 handle,32R9 handle,26R9 strap), plus1contained free vertex. It is invalid
as a new starting mesh. This does not revoke the earlier colour approval.

## Investigation Result

R25 is INCOMPLETE. Additional weight did not solve the reported run failure.
Initial collision-envelope overlap, invalid convex shield volume and actual
garment/hardware intersections are demonstrated; a sound dressed starting mesh
has not been produced. All parent/reviewer producers have finished. There is no
corrected GIF/video, no pending bake and no new installed version.

The next physical correction must preserve the hard attachments and source
body/gear, establish a valid initial garment fit against actual equipped
surfaces including face-interior proximity, and pass source-specific native
readback before a complete run bake. Complete multi-angle appearance, raw/frozen
fidelity, source preservation, contact/coverage and author verdict remain OPEN.
No numerical gate was waived. Existing motion, colours, frozen cape and the
unreviewed alert are unchanged.
