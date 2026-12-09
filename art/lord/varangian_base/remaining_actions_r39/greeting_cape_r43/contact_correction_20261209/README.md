# Lord greeting cape contact correction

The author approved the three-angle R43 greeting and then asked to fix the
remaining cape intersections. The [exact approved motion](../approved_motion_preview/AUTHOR_APPROVAL.json)
is the reference for the fit, gestures, and recovery. The original saved cape
and its [failed contact audit](../preview_setup_20261208/CONTACT_FAILURE_20261208.md)
are preserved. This trial changes cape physics only and saves a separate scene.

The rejected audit counted 294 shell and helmet crossing pairs, all during
frames 42–57, plus 1,229 self pairs. Most self pairs involve the rendered rim
and the adjacent fold near the shortened front gore. The clasp attachment
point clears the helmet even while the adjoining triangles cross it. The
trial preserves both clasp pins, the tailored pattern, material, original
2 mm display shell, and the complete body animation. It increases the cloth
self-distance setting from 2 to 3 mm and the hidden helmet collider margin
from 3 to 6 mm. Only that collider uses face normals for its cloth impulses.
These are physical inputs to the fresh solve. The saved replay remains raw.

The [Blender 4.4 collision documentation](https://docs.blender.org/api/4.4/bpy.types.CollisionSettings.html)
defines the face-normal response. A larger self distance may unfold the dense
hem, but the self solver skips triangles that share a vertex. If the same
near-neighbor crossings persist, the next candidate should target the
measured folding hinges and preserve the lower cape's flexibility.

`trial.py --stage solve` freezes the input plan and separate case. The
guarded `native_worker.py` runs the existing complete preparation and native
solve, checks their receipts, and verifies the actual collision settings.
`trial.py --stage audit` prepares the original full saved-scene audit against
the new candidate and raw replay. The audit still requires zero measured
crossings for a pass. Body and cloth contact checks cover all 433 integer
phases, with 865 integer and linear half-frame replay checks. This is the
existing audit scope, rather than a continuous collision certificate.

`transport.py` adapts the maintained finite CPU Job launcher for this exact
trial. The previous launcher and receipts stay immutable. Each stage uses a
frozen scene and plan, the existing whole-host admission and runtime reserve,
two CPU threads, and a 1,500-second native wall cap. That first transport waited
for other Blender processes. Its first two 90-second admission windows and
seven-minute checked queue closed before Blender started.
At the final sample two unrelated Blender jobs were running and 8.73 GiB RAM
was available, below the 9 GiB entry requirement. The trial plan and 156 verified
launch input hashes were frozen for reuse.

`preview.py` uses the original three cameras from the approved movie. The
proposed review samples the complete action at 15 fps, including the final
pose. Any fully measured rejected result shown for diagnosis remains visibly
labelled. Perform the required retention and storage checks before review,
then inspect the movie and remove its reproducible PNG intermediates.

## Shared capacity and faster iterations

The first native attempt completed entry preparation in 139.968 seconds.
Its four prepared data files match the older measured entry byte for byte.
The outer controller stopped on a 250 ms JSON I/O timeout, with 11.95 GiB
RAM and 36.36 GiB of system commit available. Its original Guardian verified
that the owned host exited. No simulation save came from that attempt.

The separate fast trial reuses those measured inputs. `REUSE.json` identifies
the archived source and the new parent freeze. The original native receipt
keeps its original provenance. The faster trial preserves full source body
proof and the same saved audit. The temporary binding clock keeps the same
piecewise-linear values with 1,298 keys instead of 291,409. The native cloth
trial also adds bending resistance on 59 vertices around the measured folding
hinges. The lower drape and clasp attachments keep their original settings.

`fast_transport.py` pins the fast trial and uses measured host capacity instead
of treating another Blender process as an automatic stop. It allows up to two
existing Blender processes. The exercised retry profile uses 8 GiB of startup
RAM for a 3 GiB Job cap, a 4 GiB live RAM floor and 1 GiB of extra allowance.
It retains 16 GiB of entry commit headroom in both counters. The final grant
is checked again immediately before launch. The existing runtime reserves and
independent watchdog remain active. One other Blender process was present at
the actual fast solve launch. The host only controls its own Job.

The new controller checks the immutable admission request once and writes
rolling heartbeats every 500 ms. A transient read or sharing timeout can retry
while the last verified same-run heartbeat is fresh. Persistent or unknown
failures remain fatal. Final stage receipts remain durable and exact.

The fast solve ran alongside another Blender instance and reached native
frame 300, or greeting phase 60. Its Job peaked at 1.52 GiB of committed
memory. A different workload grew during the solve, and the whole-host
watchdog stopped the owned Job after available physical RAM fell below
4 GiB. The controller and guardian receipts show clean closure. There was
no saved candidate.

The [checkpoint analysis](FAST_TRIAL_EVIDENCE.json) reconstructed the original
2 mm display shell and reproduced all 294 helmet crossing pairs across
phases 0–60. The new checkpoint removed those pairs but introduced 682
cape self-crossing pairs in the same interval. It also changed the opening
drape substantially. That first combined change is rejected.

## Narrow trial

The third trial restores the original 2 mm cloth self-distance. The hidden
helmet collider keeps its 6 mm margin and face-normal response. The
[bending map](HEM_BENDING_NARROW_PROPOSAL.json) limits the local increase to
39 vertices around four measured rim hinges, with a maximum of 0.024.
The left opening fold and both clasp attachments stay outside the adjustment.

The expensive baseline is several separate jobs. It logged 267 seconds for
preparation, 563 seconds in the native solve script, 415 seconds for the
saved audit and 1,105 seconds for 651 review frames. The Lord rig contains
40 visible meshes, four armatures and 194 actions, with 34 simulation
colliders. The original solve also repeated the full actor traversal before
retiming, inside the temporary clock, during simulation, and after reopening.
The SHC2 Ranger reused a much smaller source scene with authored donor
motion. Those workflows have different costs.

The narrow solve preserves both exact static checks and all 673 per-step
actor and spine checks. Three redundant passes now probe the opening,
helmet-contact window, midpoint and ending. That removes 1,287 repeated
actor traversals. The separate saved audit still covers all 433 authored
phases and all 865 integer and half-frame replays. The solve records measured
timings by phase so subsequent optimization can target the actual cost.

The narrow solve completed with two other Blender processes present at its
final admission check. The owned child ran for 606.64 seconds, peaked at
1.994 GiB committed memory, and closed cleanly. The in-script time was 533.89
seconds: 107.08 seconds through entry and initial static checks, 2.69 seconds
for retiming and associated actor probes, 339.86 seconds for 673 actual steps,
and 52.24 seconds through reopening and repeating static verification. The
remaining time covered archive, replay construction, save and input checks.
The saved candidate contains all 433 authored cape poses.

The [early native checkpoint](NARROW_TRIAL_CHECKPOINT_EVIDENCE.json)
preserved both clasps exactly and moved the opening drape by a median
15.49 mm instead of the earlier 54.54 mm. The first turn cleared the
original helmet region in the reconstructed shell, but the hem folded onto
itself. The independent [saved-scene audit](NARROW_TRIAL_AUDIT.json)
verified all 433 authored frames and 865 integer/half-frame replay samples,
with zero body crossings and 9,607 self crossings. The reference counts
were 294 and 1,229. This candidate is rejected.
The isolated 3 mm helmet-margin probe keeps the new face-normal response,
all 39 bending weights and the original 2 mm self distance. It ends at
native frame 300 with the measured checkpoint, without saving a scene.
The [probe](MARGIN_PROBE_EVIDENCE.json) restored part of the first-turn
drape and reduced reconstructed first-second self crossings from 510 to
298, but reintroduced 24 helmet crossings. The native saved audit of the
6 mm version measured 447 first-second self crossings. Neither margin gave clean cloth and
helmet clearance. In the older R42 cape, the same actor and greeting
passed the complete saved audit with zero crossings. Its raised shoulders
remain unsuitable for the approved look. Local textile spacing near the
compressed front folds is the next variable to test.

The [two-point spacing experiment](HEM_SPACING_PROBE_EVIDENCE.json)
changed the temporary rest-key coordinates of vertices 210 and 223.
All 11 affected rest triangles kept their orientation. Nevertheless,
all 301 simulated poses matched the previous 6 mm trial exactly. This
shows the current recipe did not transmit the intended change into
the observed cloth motion. The probe closed cleanly without a scene save.
The subsequent [Blender 4.4 witness](REST_KEY_WITNESS.json) also measured
exactly zero effect from a 60% longer rest key on a simple pinned cloth.
The cloth moved in every case. Tests with and without a leading Triangulate
modifier both produced the same poses. Blender's documentation describes
a rest-key override. The installed build did not exhibit that behavior in
these tests. [Blender 4.4 Cloth Shape documentation](https://docs.blender.org/manual/en/4.4/physics/cloth/settings/shape.html)

The [spring-length witness](SPRING_LENGTH_WITNESS.json) started from the
same exact mesh and changed its later motion by up to 199 mm on the
0.6 m test patch. It confirmed the direct spring-length input works in
this build. The Lord probe uses the same control at only four interior
points in the affected fan. All other vertices get weight 1 and retain
their existing spring-length factor. The helmet and the rest of its
settings match the 6 mm candidate.

The [Lord spring-length probe](SPRING_LENGTH_PROBE_EVIDENCE.json)
confirmed the change reached the solver and preserved the exact starting
mesh. It affected 20 edges and changed their effective lengths by up to
5.61%. The first second measured 144 helmet crossings and 1,165 self
crossings with the same reconstructed shell method used for the earlier
probes. Both counts are worse than the 6 mm comparison. The process
closed cleanly without a scene save. This rules out promoting the local
spring-length variant.

The tested margins, stiffness map and spring-length change all moved the
problem among the shortened fabric folds. The next geometry experiment
should re-space the compressed panels in the simulation mesh itself while
matching the approved exterior seam. The original pattern code compressed
the front depth toward 15%. The measured left fold includes four faces at
15.5–15.8% of their pre-tailoring areas. Keep the proven zero-contact R42
drape as a structural comparison, and keep the R43 fit as the appearance
reference. Any revised mesh needs an actual 2 mm entry check, short
native probe, and full saved audit before the three-angle review.

The [five-vertex mesh probe](HEM_MESH_PROBE_EVIDENCE.json) shifts interior
samples by up to 3.25 mm while retaining the entire 195-vertex boundary
and all attachment points. Its fitted entry shell passed all 34 actual
colliders. It reduced first-second cape self crossings to 85, down from
510 with the same reconstructed-shell method. It also reopened 254 helmet
crossings, all on the same two cloth faces and their rims as the original
problem. All four of those faces' original vertices were outside the
helmet, so the triangle interiors are where they span the curved rim.
The five-vertex variant remains a diagnostic. A localized clearance
change needs to address the intervening surface and retain the two exact
clasp points.

## Helmet rim guide and additional cloth samples

The [rim guide](helmet_rim_probe.py) adds one small hidden collider fitted
to the affected helmet lip and bone-parented to the animated head. The
original helmet and its 6 mm collider remain in place. The guide has a
2 mm outer margin. Native readback recorded an intersection-free shell
at entry and a maximum attachment coordinate error below 0.1 micrometre
at phase 48. The [checkpoint](RIM_GUIDE_CHECKPOINT.json) matches all 241
native settle and opening samples of the five-vertex trial bit for bit.
The RAM watchdog closed the owned Blender job before the first recorded
pose of the turn. This run does not measure an effect on the crossing.

The [refined collar trial](refined_rim_probe.py) is an alternative
response to the sparse triangle interiors. It places three free samples
on the original textile using measured edge and face coordinates. The
[mesh refinement](rim_refinement.py) keeps the original 1,413 vertices,
the exact clasp positions and every unrelated face and UV. The transition
adds one point along the existing boundary, leaving its curve unchanged.
Offline checks cover child triangle orientation, coverage, manifold
edges and UV inheritance. The candidate records Blender's actual revised
2 mm entry surface before sampling the motion. A normal saved audit still
has the original mesh-count contract. A successful refined probe needs
a separately verified refined save and audit before visual review.
The guarded refinement plan is frozen. Its first admission window
expired without starting Blender. The fresh verified host snapshot
showed 6.27 GiB of physical RAM available against the 8 GiB entry
requirement, with one other Blender job present. The 4 GiB live floor
and original scene authority remain in place.

## Why the Lord job takes longer

The concurrent bake used two CPU threads and a 3 GiB owned Job. Admission
uses measured RAM and commit headroom. Its runtime reserves remain active
while other Blender work proceeds.

The measured bottlenecks are native simulation, repeated static signature
collection, and three-view rendering. Rebuilding the temporary body clock
is 2.69 seconds of the measured solve. An isolated read-only test of the
existing dependency validators took roughly 1.9 seconds per call under the
observed cache conditions, so repeated file hashes alone do not explain
the 107-second entry group. The existing streaming signature saves
temporary allocation in synthetic tests, but did not make them faster.
The next performance test should time opening, collider checks, and static
signature collection separately on the exact greeting scene. Blender can
read keyframe coordinates and handles in bulk. Compare all five signature
categories, all 194 action digests, and intentional changes to keys and
handles before adopting a faster collector.

The [native benchmark](SIGNATURE_BENCHMARK.json) now establishes parity on
the exact greeting scene. Both collectors matched the archived results
in all five categories, including 194 actions with 70,322 curves and
5,127,854 keys. The bulk collector took 42.33 seconds against 53.94
seconds for the original, a 21.5% reduction in this run. JSON encoding and
hashing still consumed 31.97 seconds. It was a single original-then-bulk
run alongside another Blender instance. The production path still uses
the original collector pending broader verification.
