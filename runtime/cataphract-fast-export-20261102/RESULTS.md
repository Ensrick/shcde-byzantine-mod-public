# Fast export measurements, 2026-11-02

**The under-45-minute complete export is not yet achieved.** No new candidate
has been installed. The stopped full export and its233/1504 completed poses,
source scenes, approved actions and appearances are preserved.

All native runs below used one hidden owned Blender4.4.0 child, GPU Cycles64
unless explicitly marked Eevee, two CPU cores, and a6GiB Windows Job commit
cap installed before asset imports. Host physical/system commit floors were
4GiB. GPU/driver allocations are outside the Job cap. Output verification is
separate from a successful child exit.

| Bounded native pilot | Elapsed seconds | Peak resident GiB | Peak Job commit GiB | Minimum host free GiB |
|---|---:|---:|---:|---:|
| Selected material inventory, no render | 105.45 | 2.348 | 2.467 | 10.908 |
| Measured PBR AOV calibration | 92.70 | 2.325 | 4.898 | 10.009 |
| Cycles/Eevee whole-actor comparison | 81.60 | 2.268 | 4.698 | 12.572 |
| Prepared references and case/facing batch | 123.74 | 2.184 | 4.589 | 9.111 |

The initial AOV worker failed before rendering on Blender's file-slot API;
its logs and source remain preserved. The corrected worker used explicit
socket names and passed the native run. None of these runs wrote a full bank.

## What is verified

- The view pilot wrote32CLY1 packets: lance_walk phases96/97, Bay and White,
  all eight directions, preserving the source scene/receipt/approval hashes.
  Source geometry/UVs/skin/material graphs/actions and original fists passed
  the native source guards; maximum snapshot error was0.
- The source preparation cache cold build took35.187s. Its second verified
  hit took9.594s, used exactly equal typed values/Matrix shapes and bits,
  did not rediscover scenes, and left Main scene identity unchanged.
- View-pilot construction took38.297s. End guards took16.421/17.235s.
  First pose snapshot/batch/write took0.391/2.547/0.031s; second took
  0.469/1.203/0.031s. Each batch rendered16case/facing views in one call,
  retaining the original64samples and2x intermediate resolution.
- Compact field reading retains28bytes/pixel instead of80 for the original
  expanded five-RGBA-array route. Real process/Job figures above include the
  renderer and other live allocations; array arithmetic alone is not a
  whole-process memory measurement.

## Quality and time gates still open

Actual measured diffuse/glossy passes reconstruct each original source image
within4.77e-7 scene-linear error. Reusing Bay lighting for White does not pass:
opaque native-body RGB differences reach20/255, p99=9. The conservative
classifier still refuses unsupported source closure graphs; no residual-based
shortcut has been promoted.

Default Eevee is also unqualified. Its one whole-actor cold render took16.125s
versus0.906s for Cycles, including shader compilation. Hot speed has not been
measured. Lighting, alpha and depth differ; matching sample counts do not prove
equivalent image quality.

The new view layout changes Monte Carlo film positions. Raw comparison of32
horse packets differs from the original in14fringe extents,2252occupied pixels,
and23958alpha values. The unchanged original's Bay/White tiles themselves
show1160occupancy and12022alpha differences over16pairs of identical horse
geometry in different film positions. This supports a sampling contribution,
but does not qualify the new layout. A matched-film control and original native
compositor comparisons remain required. The source guard proves snapshots
match the current prepared actor, not that every assembly matches the baseline.

The view worker's literal selected-case-linear full projection is not a useful
full-workload timing claim: horse components are much larger than most shield
components. The measured full baseline sampling still projects about4.4hours.
Batching, snapshot and buffer improvements alone have not established45minutes.
Native-scale/contact tests and exact shadow-union optimization are investigation
steps; no phases, directions, variants or approved source quality have been cut.

## Reproduction evidence

- `_work/cataphract-fast-export-20261102/inventory_20261102T235554Z`; launch source `664af8f35a`.
- `_work/cataphract-fast-export-20261102/aov_fixed_20261103T001657Z`; launch source `efcf0d14d40947a81289eeeeef4d353d187d4530`.
- `_work/cataphract-fast-export-20261102/eevee_20261103T002259Z`; launch source `ac83a76612656abf00309fd110d1393f40a6dcc7`.
- `_work/cataphract-fast-export-20261102/view_20261103T010707Z`; launch source `6008fbf3ae3aea3c9a8594cdd2d62a6348ca2f95`.
- `_work/cataphract-fast-export-20261102/root/results_record/VIEW1_PRESERVED.json`
  records stable SHA/lengths of the view run and initial comparison.
- `_work/cataphract-fast-export-20261102/view_fidelity_audit/` contains direct ZIP
  packet comparisons and original-repeat/cross-coat sampling diagnostics.

Installation remains pending full representation, precision, native team color,
complete coverage and time/RAM qualification. The installed game must then pass
its supported silent launch and scripted diagnostics before author GUI review.

## Additional measured gates

The first staged helper reported pre-RNA copy error0. That did not cover
Blender's object-matrix assignment/readback. Source fixes ee8200564 and
cd372d15ef now retain both original RNA roundtrips and guard actual clone world
geometry against original source geometry under the unchanged4e-6 limit.
The corrected same-film native control (d6e8d5f1) completed99.331s, peak resident
2.016GiB and Job commit4.385GiB under an actual5.25GiB cap. Its matrices, lights,
camera and settings match the frozen renderer exactly in both phases. Bounds,
alpha, team and coverage match exactly; RGB max4.18e-7; native depths differ by
at most1mm, consistent with float32 accumulation and existing millimetre encoding.

That does not imply full composition passed: the original strict gate finds
one contact pixel repeated across six appearance requests (18RGB bytes,
max11), with masks/alpha/extents/shadows exact. Diagnosis identifies an avoidable
float32 product in frozen depth encoding:29.682500839m becomes29682.5 in a
float32 multiplication and rounds down, although exact arithmetic rounds29683.
New encoder f1eaf12af uses float64 scaling before half-even rounding, retaining
CLY1 layout, bounds, half fields and uncovered sentinel. All125,452 actual values
match exact rational arithmetic. Both corrected horse arms produce identical
144 compositions. The old strict failure and changed reference pixel remain
recorded; whole-reference qualification and production integration are pending.

The no-render assembly control completed182.799s, peak resident2.500GiB and
Job commit2.625GiB. All40 shared objects, memberships and material graphs match.
Exact numeric bytes do not all match across separately initialized full and
selected scenes. Maximum field differences are:
- `points`: `9.83643588581e-07`.
- `clone_points`: `9.83643588581e-07`.
- `stored_matrix`: `2.98023223877e-07`.
- `clone_matrix`: `2.98023223877e-07`.
- `triangles`: `0`.
- `clone_triangles`: `0`.

The same-full-session170-object control now completed252.610s under a4GiB
Job cap, peak Job2.637GiB. Bare original snapshot10.125s versus staged0.860s
(11.77x); owned cleanup2.281s is separate. All1020 array shapes/dtypes, both
triangle fields, all78 context memberships and material receipts match.
Floating point bytes do not all match: maximum point delta9.836e-7m and matrix
delta2.980e-7. Stored arrays equal actual clone RNA within each inventory.
Both source guards pass. This measures one phase's assembly, without RGB or
complete-action qualification. Evidence: assembly_full_staged_20261103T031635Z.

Image-identity memoization passed every246 logical source checks but saved
76 of246 decode calls, leaving170 distinct Image decodes:18.391s to17.062s. This is1.078x,
not a large gain. A separate header oracle validates all170 original image sizes
and hashes before allowing any decode-free formatter. Actual170-image oracle
and246-check formatter gates pass: qualified12.688s versus bare original16.406s
(1.293x), with zero fallbacks. It does not remap original image nodes. Actual
qualified guard profiling now passes every246 check with all callables restored:
12.270s total, mesh hashing6.291s inclusive (4.002s nested JSON digest,2.289s
extraction), image hashing2.582s, action hashing1.240s, source-file SHA2.103s.
Constructor35.797s in this selected-case run was not internally profiled.
Exact bulk extraction alone cannot save more than its2.289s ceiling per guard;
that optimization is parked while phase/render costs are addressed. Evidence:
headers_profile_20261103T032559Z/packets/RESULT.json.

EXR ZIP-to-NONE was declined: warm0.2806s ZIP versus0.2899/0.2914s NONE,
with temporary file bytes0.313MB versus1.732MB. The codec test retained exact
alpha/team and only the same small RGB/depth roundoff seen in repeat controls;
no production codec changed.

Plain native1x component composition was declined: four opaque-reference
holes, alpha error up to50/255. The2x component control has no such holes in
this pose. A native-color/high-resolution-geometry experiment remains
unqualified. Its first emission geometry pass lost fixed black surfaces;
all original failed fields/source remain preserved. The corrected white-emission
control now has exact alpha bits and team-half fields for all three roles.
Disabling derived emission light sampling took0.187/0.172/0.172s versus
AUTO0.860/0.907/0.750s. Native depth still differs by up to15.26micrometres;
strict field equality fails and the new millimetre encoder does not eliminate
that separate difference. The actual compositor reports exact final native
RGBA/masks/extents when only these geometry fields replace the original fields
and PBR2x colors stay fixed, for AUTO/NONE and old/new depth encoders. This is
one pose/loadout, not a general precision qualification. Full hybrid1x-color
composition fails against2x-role color:6,161RGB pixels/17,339bytes differ,
maximum186, including opaque-data errors. Ordinary2x-role composition versus
whole2x also has an existing independent mismatch (144RGB pixels,max30,
29alpha bytes,60mask bytes). These failures remain separate; neither is passed
by timing or by the exact geometry-only composition. Native1x whole-reference
comparison and broader action/facing quality remain gates. Evidence:
view_fidelity_audit/hybrid_white_030504/SUMMARY.json.
No animation phase or appearance was cut. Evidence: hybrid_white_20261103T030504Z.

The actual one-facing six-case shadow test now uses a project-owned C batching
adapter with licensed Pillow12.3.0 raster routines. Root rebuilt committed
39c0478e and compared all six raw masks and CSH1 packets exactly:0.3237s original
versus0.0917s native (3.53x). Covered-bbox optimization9edff705 also passed all
six byte-exact,0.3491s original versus0.06236s native (5.60x), on separate low
priority CPU cores. Full-range fuzz and retained failure regressions accompany
the source. The original raster/projection/encoder remain untouched. These are
one-pose/facing measurements, not a full-pipeline45-minute result.

Native OR follow-up d9955cdb also passes every raw mask and CSH1 byte against
the pinned actual six-group input in both accumulation orders. Root's fresh
committed-source build measured0.33243s original versus0.04612s native (7.21x),
with61.22MiB peak resident memory for the whole comparison. Source, inputs and
persistent environment remained unchanged. Evidence:
ACTUAL_NATIVE_OR_ROOT_20261103T032208Z.json.

Capacity32 remains the default. The explicit unqualified63 option uses Blender's
separate64-slot receiver/blocker namespaces with ID0 reserved, and extends the
far clip beyond translated contexts. The actual80-view pilot failed under its
5.25GiB Job cap while writing EXR fields in the first32-context arm; no63-context
arm completed. Source pins were unchanged, the process exited1, and host memory
remained protected. This is a real memory qualification failure. Staging all
facing contexts eagerly is not a bounded full592-view strategy; a current-batch
resident pool and smaller actual film/field budget are required before retry.
Evidence: capacity_20261103T032317Z/{SUPERVISION.json,stderr.log,packets/FAILURE.json}.
Two earlier wrapper-only failures are retained separately; neither loaded the
source actor. No capacity timing or precision qualification is claimed.
