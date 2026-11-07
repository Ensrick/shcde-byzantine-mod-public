# Fast export measurements, 2026-11-02

**The under-45-minute complete export is not yet achieved.** No full-cosmetic
fast-export candidate has been installed. The stopped export and its233/1504 poses,
source scenes, approved actions and appearances are preserved.

## Current process and measured improvement — documented 2026-11-07

The 2026-11-06 matched qualification reduced the export phase from **53.719s to
33.812s: 37.1% less time**. This measures one `lance_walk` animation frame across
all eight directions and the complete cosmetic layer inventory. It is not a
measurement of the complete unit or the game's loading time.

The implementation is committed as
`9503da12024435e8665f4d08086d9527d7fa5ab8`. Its two changes are:

- **Keep each group together across directions.** The
  [original-film planner](original_facing_group.py) still prepares the same 24
  films: eight directions for each group of 14, 30 and 30 contexts. It traverses
  all directions of one group before changing groups, reducing cross-group
  binding transitions from 23 to 2. Each film retains its original dimensions,
  pixel positions, case order and depth offsets; no film is skipped or repacked.
- **Retain the exact owned draw set between films.** The
  [pool renderer](hybrid_batch.py) avoids hiding and revealing unchanged objects
  and lights. It hides unused owners and releases raster arrays between films.
  The final/error unwind hides every owned slot, including objects omitted by
  a partially failed rebuild, before the existing cleanup/restore path proceeds.
  The optimized visibility path is limited to the original-film mode.

The source models, approved animation data, shaders, 64 samples, 2x rendering,
float32-compatible depth encoding, compositor and quality thresholds remain
unchanged. This improvement removes setup work; it does not reduce animation
quality settings or omit cosmetic variants.

### Repeatable verification procedure

1. **Freeze the candidate and authority.** Use committed source and authenticate
   its executed files, frozen recipe, inputs and current resource-safety record.
   Read `RESOURCE_SAFETY_HOLD.json` and its linked incident first. An active hold
   blocks heavy work; an old released record or historical command is not fresh
   authorization. Use the existing reviewed controller/supervisor and owned Job.
2. **Preflight every film before staging pooled geometry.** Check all 24 complete films
   against the original-mode 2 Mi-pixel film limit. Preserve all eight facings,
   592 color layers and 48 shadow layers. Keep stream ordering canonical through
   the existing phase spool/writers even though film traversal changes.
3. **Check the focused regressions.** The qualified source passed 82 checks in
   eight fresh interpreters inside a 128 MiB Job. They cover original film
   identity, canonical writer output, unchanged default behavior, visibility,
   partial rebuilds, exceptions and cooperative cleanup. Test scaffolding models
   native boundaries; these checks alone do not establish native rendering.
4. **Measure an actual bounded export.** The matched runs used the same one-frame
   original-film qualification, optional constructor timing probe, 6 GiB Job
   commit limit, 4 GiB resident forecast, two Blender threads, BelowNormal CPU
   priority and quarter-state Cycles scheduling. Keep the fresh whole-host
   physical/commit checks, desktop reserves, GPU guard, timeout, STOP and
   watchdog. A resident forecast is an estimate, not measured RAM or a hard
   resident-memory cap. Refuse or yield when resources no longer fit; preserve
   user applications and record the precise reason.
5. **Close before granting progress.** Verify the worker's exit, owned Job
   closure, empty cleanup errors and unchanged source/input bookends. Restore
   the hold and preserve the closed checkpoint. A provisional phase file or
   process launch is not completed export credit.
6. **Run the complete numeric comparison.** Check all 640 layer pairs and 13,248
   production compositions using the unchanged decoder/compositor and quality
   gates. Preserve failures separately from successful process closure. Run
   subsequent installation and silent installed-game launch checks before any
   runtime handoff; this qualification did neither.

### Matched results and evidence

These are one matched pair of closed runs, not a statistical throughput claim.
Durations below are elapsed seconds; working set is the Blender parent process,
and available RAM is the whole-host minimum, not a Job or GPU measurement.

| Measurement | Baseline `163824` | Optimized `170012` |
| --- | ---: | ---: |
| One-frame export phase | 53.719 s | 33.812 s |
| Pool staging | 9.452 s | 1.683 s |
| Render and direct field readback | 23.640 s | 17.719 s |
| Supervised run, including preparation/verification/cleanup | 225.547 s | 198.520 s |
| Peak parent working set | 3.84 GiB | 3.71 GiB |
| Minimum available host RAM | 5.71 GiB | 5.97 GiB |

Exact source hashes and regression results are in the preserved local evidence
under `_work/cataphract-fast-export-20261102`:

- `root/ORIGINAL_SETUP_SOURCE_PUBLICATION.json` identifies the committed source,
  all seven source/test file hashes and the 82 passing checks.
- `original_setup_canonical_verified_source/GUARDED_RUN.json` records the bounded
  regression Job, source/authority/environment bookends and closure.
- `adaptive_export_original_20261106T163824Z` and
  `adaptive_export_original_20261106T170012Z` contain the matching `SUPERVISION.json`
  and `worker/PHASE_000000.json` beneath `queue/attempt_0001`, plus controller
  outcomes, source records and closed proofs.
- `composition_quality_20261106T170803Z/numeric/COMPARISON.json` records the full
  optimized comparison; SHA256
  `4996d3b4f8c4b801b2514cd9c99d1e51519411c9e0c6707cdba9eb2111a26394`.

The numeric comparison preserves exact origins/extents, opacity and shadows.
It still fails the existing depth/mask precision gate: 24 mask bytes differ
(maximum 62) and 972 RGB bytes differ (maximum 16). Independent identical-run
comparisons also show some depth-tie variation; they do not explain away every
historical-reference difference. The
[quality incident and investigation](incidents/20261105-full-color-quality/README.md)
remain open. The complete
17-action/1504-phase export under 45 minutes, installation and installed-game
verification remain outstanding. Pending streaming-hash, snapshot-control and
full-catalogue planning work is not part of this measured speedup.

The sections below are dated historical records; use the current authority and
closed evidence rather than treating an old status or resource limit as current.

## Desktop-safety interruption, 2026-11-04

The author reports a second desktop freeze and forced restart. Heavy launches
are on persistent hold; normal desktop use takes precedence over throughput.
CPU fanout224950 passed all three numeric96/97/96 rows but was interrupted
before final source/factory cleanup, so it is NOT a closed qualification.
Last preserved free RAM was5.04GiB (minimum4.74GiB), owned peakWS2.36GiB,
peakJob2.39GiB. Old4GiB reserves did not establish desktop safety. Root cause
remains unknown; unnecessary100msGPU polling on CPU-only paths was removed.
See [the open incident](incidents/20261104-desktop-freeze/README.md). No more
heavy tests follow merely from restored post-reboot free RAM.

Reviewed source440fe2e0 now enforces max8GiB/25%physical and max8GiB/20%commit
reserves, fresh coherent telemetry, independent2s progress cancellation, early
hold and directJob hold, and kill-before-log cleanup.73source/fake controls and
independent review pass; five baselineRED-to-candidateGREEN controls retained.
Root actualsixlauncher/directJob holds pass; pure actual-counter replay rejects
the initial/preSTART/lastsamples that the old policy admitted. No native Job,
render, driver recovery or pressure qualification follows. HOLD remains active;
legacy direct reserve loops need migration/retirement before reuse.

## Latest closed gates and remaining blockers, 2026-11-04

Full CPU reader212257(sourcec52858ae0e85ce4096116a48658028c3c3435002) now
passes all170sources/412materials/59images,592bounds/24original plans, eight
native facings/Vector translations, all88 executed source pins, seven original
input pins and complete pool/source/Main/context/library cleanup. No GPU query
or rendering. Worker148.438s/supervision154.992s; working-set1082839040bytes,
Job1088847872bytes under2GiB. Audit SHA256
`7af50f4a918f2ca69e9fb720ae5c2c34cc0c3f828232549d697126eb9779ce70`.
Its tiny whole-Snapshot precursor212123 has17exact code pins, all setup/facings/
copy/cleanup checks and5.820s supervision. Audit SHA256
`751fe892f8b53d54db20a15025460c93ac24dbaa6c987f73e222e85ad680513f`.

First full GPU213235 was refused at initial admission, BEFORE worker/assets/GPU,
because physical availability7246594048bytes was below3GiB+4GiB. The3GiB
estimate is source-backed:1082839040compactAPI +284999680oldfullprep +1535873024
oldGPUincrement =2903711744bytes, rounded up with317513728bytes headroom.
Do not describe this as a GPU allocation failure, successful render, or reason
to relax the reserve. Later host readings remained below the threshold; no
unused owned helper process was found. Ordinary/resident GPU children remain
queued separately under the same5.25GiB commit cap/600s timeout/64samples/2x.

Full CPU memory diagnostic220016(source94a577e537ca9874e2e58e22339b1e34f382bff6)
passes all85 code pins, original inputs, native/canonical and mutable working
state/IDs/users/context and full cleanup. Public pinned oneTBB command0/null
returned OK once. Immediateprivate/WS release51671040/37842944bytes was NOT
durable: pre-command950030336/943632384; immediately after898359296/905789440;
after canonical readback979976192/970223616; after all supporting bookends
967294976/961732608. Coarse reported command0s is not zero-latency evidence.
PeakWS1088782336/Job1100591104bytes; worker174.781s/supervision183.509s.
Audit SHA256`24e06fcc141415f2d4d406f8d775c6218942a96b6ca3dd6111670f9ed1fbca16`.

Pure bundled-Python witness222449(sourcef7727821864309b3a77dc7d440bab70cc722f6e6)
measures SELECTED reachable data only:69275114bundle bytes,116633297CPU1,
162456945GPU2. The additional role graph is45823648bytes. Counterfactual
sharing saves47356202CPU1/93175978GPU2 selected bytes; alias/seal/lifecycle and
actual OS savings remain unqualified. Do not attribute the whole native process
to these figures. All8 code/seven input pins and1GiBJob/4GiB floors pass;
worker25.859s/enclosing26.821s. Audit SHA256
`f2301b6f49ccd6d6cf7d43be2711db801a0070ce19b7ca2c578b436b9e4cd3ef`.

The separate shared decoded-layer cache retains the original9b6c8352 float
decoder/compositor and per-worker readers. Actual old/private versus shared
managed-source regression passes26496 real-phase96 compositions plus6other
synthetic phase controls; all final bytes/extents match. Two-reader retained
pixels398427072-to199213536bytes; peakWS652447744-to406048768bytes. Aggregate
reader elapsed53.99435-to46.14055s is one ordered observation, not CPU time or
statistical/in-game proof.324kernel,68007tiny integration and79lifecycle checks
pass; all sources/641original packets/fixtures and environment stable. Stop
return is explicitly distinct from actual last-worker/cache closure. Source
69186b004af9e9834e10208abb6acf5cbddec1c4, closureb9d9a2cb54fd7c961c16acbc8ecaca606ba6758b;
independent audit883c40529cce95977dfdd589c198656b0ad868be2bdea2c5d6fb2d0e0a49f49b.

Separate fallbackDDSsource5e13185b88f740fe70b4946faaf794c1ca1592ca reuses
the qualified0.1.1 root/loader/helpers in the full-pool candidate.278managed DDS
checks,294compiled wiring checks/eightnegative mutations, clean net481 builds,
current official SE2.14.3 gate and candidate ABI0errors/370native patterns pass.
The actual historical full-pool DLL fails specifically for missing CatDdsBank.
No game/Unity execution or installation; selectedart_dds Units-pin packaging
remains a future promotion gate. Closure751ec2dadd2993ca946cb20e8cb0f4470c97bec9.

Corrected full CPU producer201802 (sourceaf88f0278d4cb779b2d885ccfaeadf9fa82a00b0)
retains the pre-facing authority missing from194332:330374byte sealed JSON plus
19258698byte binary (10705512point bytes,8470884triangle bytes). Capturing it
took0.812s. Native catalogue99825945bytes, SHA256
`4e9d9196fb626fa5c23ab5523e950d7b258f3476f9fb913efcb38dca0a553e7f`.
All79 code pins,170sources/78tables/412materials/59images/22coordinates,
original-source guard(max0) and cleanup pass. Supervision232.756s; working-set
peak2300645376bytes; Job peak2331119616bytes under the same3.5GiB cap. Audit
`FULL_FRAME_201802_CLOSED_READBACK.json` SHA256
`f9196f81a9895d995f7c57afccad56c96140b993a64d03213cabdc833af88cf4`.

Reader gates remain incomplete.202840 refused before assets because the worker
lacked a Blender script module-path bootstrap;628b fixes this with a cold-entry
regression.203419 loaded the archive but refused the working Scene reference.
Native tiny204747 proves Scene.copy remaps a self-referencing RenderLayers node
to the copied Scene;6a7cdc implements that exact contract.205637 then refused
`NodeOutputFileSlotFile.name`, an invalid RNA property. It ran68.094s, no GPU
query/render, cleanup errors empty. The next gate exercises the whole actual
Snapshot.load on a tiny native bundle before any further full retry. Original
201802 input pins and all failed source/logs remain preserved. These failures
are not RAM exhaustion and establish no full GPU throughput or quality result.

The CPU1/CLI2 role pair202233/202517 passes: strict default rejects exactly
`policy.render.threads`1-to2, cleans up, then the explicit supervised role loads
the same file with all other fields exact and zero policy RNA writes. Original
manifest/file hashes remain unchanged. Pair audit SHA256
`a78696909dd2f03ea0ac504922052fcb4a04d1e43504153339373ddac7db8433`.

Native typed-Mesh fixture204417(sourcef121e94b6367a9eb90f5532d35b1ac86df783d7e)
passes62fields across four tiny meshes, source-defined B-to-A updates, byte-color
linear/sRGB values, packed/derived normals, UVs, both texspace modes and actual
foreign-borrower refusal.40native writes/4flushes,17full/106local guards; all
source/factory cleanup exact. Working set178708480bytes, Job196468736bytes.
Worker0.047s/supervision10.770s; coarse sub-span timers must not be called zero
cost. Audit SHA256
`bf9525adc84d96f101e9a670634924ed39a9de231346cf3c55a20512786dfd82`.
This is not the full170-source/237-cohort refresh or animation coverage.

Separate DDS batch pilot210453(sourcef384c42acc5347e6000d00073ee67ea14cbf3f3a)
preserves complete bytes for all four files versus both isolated single encodes
and old production DDS outputs. Both cohorts pass the same301frame gates.
Encoder wall2.963400-to1.924675s(35.05% shorter); validation5.0831/5.1147s.
Worker16.1577s/supervisor20.6623s; Job768876544bytes under3GiB. All source,
encoder, shader, input and output bookends pass. Fixed singles-then-batch order,
four textures only; no full-pipeline extrapolation or production change. Audit
SHA256`d6af94eb440499855d0c90e3a67f87cf2867a08d80be93737ce5af5140eda19a`.

The full cosmetic CATV1 path uses HDR half/depth/team CLY components and CPU
composition, unlike the installed whole-appearance DDS bank. Direct BC7 UNORM
conversion would lose its data. Retained233-phase census projects roughly41.2GB
of compressed CLY/CSH for1504phases, based mostly on walk phases; it is not a
measured full-bank bound. NativeLayer packed-storage experiments preserve all
49.8million raw values and13248composition outputs, but regress CPU and remain
unpromoted/uninstalled. A separate immutable shared-cache approach is pending.

## Earlier closed controls and full catalogue, 2026-11-04

The fresh-unit scope is17actions,1504phases,8facings and all approved cosmetics.
The full colour workload is74component cases/592views per phase,890368views
before shadows. No direction, phase, cosmetic or sample count has been removed.

The full CPU catalogue producer (`full_catalogue_20261104T194332Z`, source
`4fcb717886edf1384c0ef0f5d65befcab0761f51`) closed successfully:170source
objects,78binding tables,412materials,59images and22coordinate roots. The78
tables include74colour cases and4original shadow definitions, not78PBR jobs.
The native file is99829084bytes; SHA256
`581e75c196d4e05ce152520f36b9b2b52e46b24892a32e9c4ca8b201e20710bd`.
Supervised elapsed228.986s; working-set peak2297970688bytes; Job commit
peak2319233024bytes. Source guard maximum error0; source/builder cleanup passed.
The622785466byte conservative scene-allocation estimate is separate from the
512MiB serialized-file bound. Fresh reload/render and full-bank streaming remain
unverified; historical phase96 UV-repeat qualification limits remain open.

The small resident-pool integration control (`resident_pool_20261104T192038Z`)
observed native BLAS counts1,1,1,2,0,0 across baseline/resident A/B/A. All five
production-compositor comparisons were byte-exact. Source, normal cleanup,
injected partial-cleanup and double-release checks passed. Raw float differences
remain recorded separately; this is API/fixture coverage, not all animation
coverage. The first full592-view resident trial failed before sampling near its
5.25GiB commit cap, with physical VRAM still free, so no full throughput claim
can be made from it. Its failed cleanup/source/log evidence is preserved.

Asset-free CUDA controls (`cuda_low_20261104T195112Z`,
`cuda_high_20261104T195126Z`, source8c3ecd226f334b65e36bff26e54edc1202967093)
held allocation sizes and physical admission fixed while changing only the
whole-child commit cap from2GiB to4.5GiB. The low cap failed its ninth64MiB
device allocation with raw `CUDA_ERROR_OUT_OF_MEMORY` and11100225536bytes of
device memory free. The high cap accepted all16allocations/1GiB. Both released
all owned allocations and restored native state. This reproduces a commit/VRAM
failure distinction; it does not by itself establish the full renderer's exact
allocation failure or an acceptable production budget.

The accepted one-appearance DDS install is unchanged by these controls.

The initial four native runs used one hidden owned Blender4.4.0 child, GPU
Cycles64 unless explicitly marked Eevee, two CPU cores, and a6GiB Windows Job
commit cap installed before asset imports. Later trials record their smaller
individual caps below. Host physical/system commit floors were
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
components. The measured full baseline sampling projects about5.6hours.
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

## Bounded-pool and lossless follow-up

The first bounded-pool native trial7742192 completed all80 requested views,
source guards passed, and scratch contained no leftover EXRs. It used320
reusable objects in8 slots and114 mesh-cache entries, rather than staging
every facing. Peak observed resident2.286GiB/Job4.945GiB stayed below5.25GiB.
This is a memory/coverage result, not fidelity or45-minute qualification.
Stream time12.797s included11 render calls (9.062s total, first2.078s),
pool staging0.312s, field reads/crops0.562s, synchronous L6 encoding1.205s
and diagnostic sink0.578s. Actual control fields are not exact, including
opaque RGB. Fresh and pooled film coordinates differ; the cause is not proven
to be sampling alone. Evidence: bounded_pool_20261103T040103Z and
hybrid_batch_source/native8_audit/AUDIT.json.

The complete74-case/592-view32-slot trial failed before its first batch
completed, with Cycles GPU-allocation errors and native exit11. The attempted
film was1024x836 with11 resident slots; it had170 source objects. Observed
private5.242GiB/Job5.295GiB reached the5.25GiB hard allocation limit; resident
peak3.131GiB and host minimum free7.859GiB are distinct counters. After exit,
nvidia-smi reported8,606MiB free VRAM, which does not establish VRAM availability
at failure. A constructor-cache/Job-commit cause is being investigated; raising
the cap or declaring real VRAM exhaustion is not supported by this evidence.
Crash, logs and last stage are retained at full_pool32_20261103T042353Z.

The native float-coordinate bulk read0b2ee82 also passed its explicit trial.
All6,120 base-field receipts match the earlier float64 control exactly;
8,160 actual object/facing comparisons match with zero difference. Source
guards and41 committed-source checks pass. Bare snapshot mean0.651s versus
0.838s previously (22.3% lower; separate-run noise applies). Existing production
bulk cleanup measured0.031s; the earlier2.172s individual cleanup was a control,
not the already-optimized producer. Peak Job2.706GiB under4GiB. Default geometry
has not changed. Evidence: native_geometry_20261103T042011Z.

Lossless codec auditing used one complete preserved592-packet pose:99.61MB
decoded,27.59MB stored. Compression-only L6 measured2.333/2.487s; L1 measured
1.036s with6.33% more bytes, L3 measured1.220s with4.04% more. Every header and
decoded byte matches. A bounded two-thread L1 read/decode/recompress/verification
stream took0.916s, peak resident30.82MiB; this includes more than compression
and does not prove GPU overlap. New encoder aeafe5f13 supports explicit1/3/6,
default6 unchanged. New FIFO pipeline f40324f11 is source-reviewed, not integrated;
native bank slot order still requires a bounded phase assembler. Evidence:
codec_audit/{RESULT.json,SUPERVISION.json,REPORT.md,PEER_REVIEW.json}.

The new shadow service/client94db94b2 passed an actual owned1GiB Job trial.
Six CSH packets match the original Pillow byte-for-byte, including an observable
duplicate-membership control. RPC0.07174s versus original0.33240s; startup0.25033s
is separate. Peak whole-Job commit71.19MiB; EOF exit0 and an empty Job PID set
were verified before closing it. Two additional Job members were positively
identified as parent-linked System32 console hosts. Earlier gate failures were
the observer's incorrect exact-two-PID assumption, with production code unchanged.
Evidence: shadow_service_audit/run_20261103T042607Z. No installation occurred.

## Actual reuse lifecycle and allocation follow-up

The first multi-phase inactive-image trial exposed a real Blender API defect in
the pool: assigning None to a MESH object's data is ignored. The original fake
setter had hidden that behavior. An asset-free native probe663fd857 confirmed
all nine ownership checks, including valid empty-mesh parking, source protection
and refusal to delete a mesh with a non-pool owner. Correction93413c42 uses one
owned parking mesh and preflights all ownership before any removal.

The corrected actual96/97/96 trial completed240 views and9600 fresh-copy
comparisons. Each phase released114 cached meshes; final cleanup removed336
objects,115 meshes,16 lights and8 collections with zero owned IDs remaining.
Source/image bookends passed. The continuous resident peak was2.607GiB and
Job peak5.062GiB under5.25GiB. This establishes actual pool reuse and cleanup,
not image equivalence: repeated phase96 still differs at611 half-float RGB
values (maximum0.0009766) and5375 depth codes by1mm, while headers, alpha,
team and coverage match. Those strict failures remain recorded, independently
of upstream repeated-render noise. The stream's25-second timings contain about
10seconds of fresh-copy diagnostics and are not production timings.
Evidence: image_inactive8_fixed_20261103T053725Z and
pool_ownership_source/native_fixed_audit.

Inactive image-buffer release is not a demonstrated large memory improvement.
The selected trial cleared six buffers but showed no measurable private-memory
reduction. The full74-case/592-view trial still failed on its first11-slot
1024x836 render with native exit11 and Job peak5.273GiB at the5.25GiB cap.
During-run GPU telemetry showed at least6280MiB free VRAM; host minimum free
RAM was7.879GiB. Private allocations reached5.235GiB while peak resident use
was3.082GiB. The cap/allocation failure is observed; allocator-retained pages
are a hypothesis being tested through the installed allocator's public API.
No cap increase, full-bank success or production promotion is implied.
Evidence: full_inactive32_20261103T054459Z and its owned GPU telemetry.

The actual bounded packet queue now also passes the unchanged native C#
NativeLayer decoder:592 headers,99,606,768 decoded bytes and49,803,384 float
bits/bounds agree. Actual two-thread L1 queue time was1.511seconds versus a
3.794second serial L6 mean; input ownership peaked at11.52MB and returned to
zero with every worker joined. Output grew6.326%. A separate bounded phase
spool preserves required canonical bank slot order. These are codec/ordering
gates, not a complete-bank export or measured GPU overlap.
Evidence: packet_pipeline_audit/{RESULT.json,REPORT.md} and phase_spool_source.

The exact full constructor profile46985e5 completed with170 sources/78 cases,
prepared-cache HIT and original source guards intact. Constructor79.75seconds,
preparation9.032seconds, supervisor111.784seconds; Job peak2.539GiB under4GiB.
The principal measured costs are hashing/image reads/serialization, not the
78 selection calls (1.52seconds). Attribution is main-thread elapsed time;
profiler overhead is not isolated. Evidence: constructor_profile_20261103T055837Z.

The asset-free material-sharing API probebcabf16 failed safely at
branch_0.native_tree_copy: copying an embedded Material tree does not produce
an assignable standalone Main node group in installed Blender4.4. The exact
failed source and ownership evidence remain preserved; no source material was
deleted to force cleanup. Evidence: variant_api_20261103T055757Z.
The45-minute installed/launch-verified acceptance remains open.

## Native allocator, metadata and alternative-renderer evidence

The public oneTBB constructor-only trialfb8cbcd8 completed under a3GiB hard
Job cap, with all641 images/968,121,356 packed bytes/1761 node trees and original
source guards preserved. Image-buffer eviction alone reduced private bytes by
zero. One pinned CLEAN_ALL_BUFFERS call returned OK in0.016s and reduced private
memory by217,329,664bytes (207.262MiB) and resident memory by207,253,504bytes
(197.652MiB). This is a measured constructor-cache reduction, not a GPU fit
result. The first worker launch failed before imports and was corrected by the
actual repository-cwd entry regression; an intervening admission stop loaded no
actor. Evidence: allocator_cache_3g_20261103T061827Z and
allocator_cache_source/native_3g_audit/AUDIT.json. The explicit worker flagcb04d7b8
runs this at most once after the first inactive-image sweep; default remains off.

The native image-key oracle0e0f3f10 completed with every393 original seven-field
key and every170 source-image digest input/result matching encoded-header
predictions. Original761 key calls/492 image hashes, canonical bindings and
source guards pass. It added no decoded getters, fast substitutions or retained
encoded payloads. Observed constructor75.969s/whole process106.285s are not a
fast-path benchmark. This establishes the actual corpus's metadata, allowing a
separately verified lazy-metadata candidate; it does not yet change production.
Evidence: image_key_oracle_20261103T064321Z/{numeric/ORACLE.json,numeric/RESULT.json}.

The supported background-only node.group_make API now passes native6683f166.
Four moved nodes, internal/outward edges, standalone assignment, editor/context
restoration and source ownership all pass. All three synthetic materials and the
group are removed with protected Main IDs and true reference counts unchanged.
Two earlier native failures exposed editor restore ordering and Blender's public
extra-user lifecycle; their diagnostics remain preserved. No visible window,
asset, renderer or private ID flag was used. Real variant-material integration,
actor image references, shared geometry and field quality remain unqualified.
Evidence: native_group_fixed_20261103T064840Z.

The finite Eevee-only1886e2eb trial completed four renders and cleanup under a
3.5GiB configured Job cap (observed Job peak3.516GiB, recorded without rounding
away the overshoot). Cold render20.031s; three warm renders0.438/0.438/0.468s
for four contexts at1024x397. Whole process110.544s includes preparation and
construction. No Cycles render or matched Cycles quality/speed comparison ran.
Alpha, team, weight and occupancy repeat exactly, but sampled depth jumps by
0.015625m at one pixel in every hot repeat, confirming native scalar R16F AOV
precision loss. Built-in R32 Depth misses8205 covered pixels, so it cannot simply
replace the filtered native field. Eevee is parked as a production alternative;
its timing does not establish the45-minute target. Source/link/ownership guards
pass. GPU measurements are device-wide, and monitor argv column provenance is
retrospectively attested from the executed root command, not an original receipt.
Evidence: eevee_only_20261103T062339Z and eevee_success_audit.

The raw-field boundary3df8cf6e and PhaseExporter18ede567 now connect the actual
bounded queue and canonical80-bank spool, with explicit source-frame to export
index mapping and success-only external checkpoint responsibility. Original
packet behavior is preserved in controls. Native all-facing shadow and closed
phase-bank integration remain pending. The full592-view purge pilot initially
stopped at admission with8.312GiB available versus9.25GiB required and no START
issued; it was retried after memory recovered. This is not a failed render or
permission to restart the old233/1504 production job. No installation occurred.


## Native closure and remaining full-render limit (2026-11-03)

The qualified lazy image-metadata trial55d64bfe preserves all393 native keys,
170 source digests, canonical image/material bindings and source guards. It
uses1154 fast digests/393 new keys with zero fallback in this observed corpus;
unknown or already-loaded images retain the original getter. Constructor time
was55.297s versus the earlier75.969s oracle control, with separate-run noise.
Whole native trial96.767s, peak Job2.072GiB. The opt-in18ebc91b HBP integration
pins the original oracle and restores source functions on every exit. No image
pixels or properties change. Evidence: metadata_fast_20261103T073235Z.

PhaseReplay now closes80 isolated banks and80 indexes for one complete preserved
pose:592 CLY headers and raw decoded payloads match, and all48 CSH packets match
the frozen original Pillow implementation byte-for-byte. Existing103-bank prefix
(2,854,862,976bytes), source recipes, checkpoints and indexes remain unchanged.
Snapshot cleanup removes170 owned objects/meshes with original IDs protected.
Whole trial270.608s includes two prefix audits and source construction; this is
not new-render throughput. Peak Job2.543GiB under3.5GiB. This writes test banks,
not production banks; supervisor bankWriter:false is not a denial of those test
writes. Evidence: phase_replay_20261103T075940Z. No installation occurred.

Native standard-node variant API807875e5 passes with all temporary materials,
groups, source references and editor context restored. GPU field equivalence is
separate and still pending. Native public object.join controls preserve positive
translation, rotation and uniform scale (maximum position2.384e-7m; normal
1.314e-7). Nonuniform scaling fails the original-normal requirement (0.259893)
and remains unsupported/retained individually. The actual occluder planner's
first constructor trial fails before rendering on an RNA StringProperty
is_array query; source/cleanup evidence is preserved for a narrow correction.
Evidence: variant_standard_api_20261103T081402Z,
join_controls_20261103T071633Z, occluder_native_20261103T084923Z.

Full-inventory default-state trials still fail their first GPU render at5.25
and5.5GiB hard Job caps. Named allocation logging identifies1,966,080 concurrent
path slots:652.5MiB main/shadow state requests, separately from748MiB CUDA local
memory and host/driver allocations. The installed, source-qualified child-only
CYCLES_CONCURRENT_STATES_FACTOR changes work concurrency without reducing the
64 samples, resolution, shaders, bounces or exported phases. Factor0.25 completes
three render groups;0.0625 completes13, then exits11 near the same5.25GiB cap.
The latter last completed group has32 contexts at1024x446,64 samples,1.579s.
Before group14 private commit is5286.53MiB, about89.5MiB below cap; the last
named8MiB texture allocation explicitly succeeds, so the exact failing request
is unknown. Host free RAM remains above7.64GiB. Private commit and resident use
are distinct; neither generic GPU errors nor these logs establish exhausted VRAM.
Evidence: full_alloclog32_20261103T081448Z,
full_quarter_states_20261103T082325Z,
full_sixteenth_states_20261103T084213Z. Further cap increases are not the plan.

The45-minute complete installed/launch-verified target remains unmet. Next
experiments reduce repeated library residency and qualify geometry/material
sharing; bounded post-release allocator cleanup is a hypothesis, not a proven
fix. Original approved assets and the stopped233/1504 production bank remain
preserved. No complete new-render592-view pose, full export, install or launch
verification has been claimed.


## Closed material field proof and pressure follow-up

The corrected1df4eef4 material-union experiment completes five unchanged-film
PBR2x/64-sample renders. The36,670-vertex/72,728-triangle target shares one
DATA-bound mesh across two finishes instead of two; actual instance users,
source guards, image bindings, execution pins and full ownership cleanup pass.
Alpha, authored team and occupancy are exact. RGB/depth differences remain at
original-repeat scale; half-color changes are adjacent codes and depth changes
at most1mm at encoding boundaries. This is not bit equality, hardware BLAS
observation, a complete-bank quality verdict or a45-minute measurement.
Warm renders: reference0.547s, candidate0.531/0.531s, reference bookend0.562s.
Whole100.727s, peak Job4,379,316,224bytes under5.25GiB.
Evidence: variant_fields_fixed_20261103T090936Z. Earlier final JSON serialization
failure is preserved separately; it did not alter render math or source art.

The corrected9faa5d63 actual occluder constructor trial passes strict geometry,
source/image/Exec/pin and cleanup bookends, but joins zero cohorts:80→80meshes,
283,492vertices/538,398triangles unchanged. This is preservation proof with no
performance reduction. Grouping by exact existing source/material use membership
is now a separate candidate; unsupported shaders/transforms remain retained.
Evidence: occluder_fixed_20261103T090426Z; whole185.880s, Job2,733,113,344bytes.

The explicit finite0f5a6cd7 pressure-cleanup trial improves progress but still
fails:19 completed renders/448 of592 CLY views, then native exit11 during image
loading in render20. Nineteen TBBMALLOC_OK calls cost0.077s in total and reclaim
29.05–198.97MiB private commit immediately (median70.51MiB). These are transient
repeated savings; after-clean private grows5025.92→5260.13MiB. Parent private
peak5.24273GiB; resident peak3.35238GiB; host free minimum7.55254GiB. Configured
cap remains5.25GiB, while final Job high-water5.28950GiB is recorded explicitly.
The last named4MiB device allocation succeeds; exact failing allocation is
unidentified. No final MANIFEST/source/image/Exec/pool-close proof exists for
this failed run. No installation occurred. Live duplicated asset residency is
the next measured target; another cap increase is not planned.
Evidence: full_pressure32_20261103T091540Z.


## Full source-cache comparison and first complete rendered pose

The corrected source cache passes the tiny real-RNA history/ownership fixture
and three original-library smoke. The latter performs3loads/3hits, preserves all
six cases across master removal, removes every owned ID and preserves17 image
IDs/properties/payloads. The actual hidden Object.mat history was a real dormant
reference, now remapped only on owned copies; foreign-user refusal remains.
Evidence: shield_rna_hidden_20261103T101950Z,
shield_library_hidden_20261103T101950Z.

The full paired raw comparison preserves all78 case/material/AOV/coordinate
records and all but one of3682 raw fields. Only36 float32 UV values on
R50_Physics_Cataphract_R6_Front_Quarter_Armor at phase96 differ: maximum2ULP /
5.960464477539063e-8. Geometry, normals and all other arrays match. Strict
byte-equivalence remains FAILED; a dedicated fixed-film UV-effect test is
separate. All74 unique payloads/sizes and75 interpretation classes match.
Packed IDs641→362; encoded bytes968,121,356→448,216,458. Paired peak Job
2,734,841,856→2,268,200,960bytes saves445.023MiB. Constructor71.922→104.219s
is slower without the separately qualified metadata path. Source/image/Exec,
master removal and snapshot cleanup pass. Evidence:
shield_raw_baseline_20261103T094729Z, shield_cached_full_20261103T102235Z.

The experimental cached pool d5d346 finally renders every592 view at unchanged
PBR2x/64 samples and5.25GiB cap, with queuefactor0.25:24 batches,
snapshot+stream47.171s (stream46.453s), whole supervisor217.320s. Native sampling
13.709s, native sessions23.234s and render operators27.361s belong only to those
24 batches;12 additional direct controls are separate. Parent resident peak
3,441,246,208bytes; private peak5,632,217,088; Job high-water5,639,372,800 is
recorded explicitly against configured5,637,144,576. Host free minimum
7,901,847,552bytes. Pool1344objects/238meshes/64lights/32collections and source
masters close with zero owned IDs; source/Exec/metadata/pins pass.

Overall d5 qualification still FAILS its image-binding bookend: initial1961
shader trees, final incomplete inventory, packed IDs/bytes preserved. The old
2000-tree bound and new temporary materials are a reproduced capacity mechanism;
the historical observer omitted final overflow details, so no actual-binding
mutation or exact historical overflow category is inferred. Correction454b077a
keeps default2000, allows bounded4096 only for explicit pristine mode, retains
100000-node cap and all mutation/unknown guards, and reports missing versus
changed bindings plus before/after counts. Its native rerun is pending.
Evidence: full_cached_quarter_20261103T105454Z.

The separate source-only unchanged-RNA optimization0b175657 skips actual same-ID
mesh and same DATA-link setters; old code fails3 performance controls, candidate
and peer31 pass. Its first240-view native reuse run rendered all96/97/96 views,
fresh-copy checks and cleanup, but a concurrent HBP edit invalidated final source
pins. It is not a closed verification result. Root now records active source
freezes in root/NATIVE_FREEZE.json before native launches and releases afterward.
Evidence: pool_rna_native_20261103T104107Z. A small bank-aware1–4phase prototype
and source-qualified wrapper exist, but no production export or install ran.

The45-minute target is still unmet.47.171s for this pose is far above its required
amortized budget; a day-long full export has not been restarted. Final visual
quality, all-phase coverage, installation and silent launch remain pending.

## Closed full-pose memory gate and remaining speed problem

The454b077a rerun closes successfully: all592 unique phase96 packets,24 batches,
source/image/Exec/code bookends and complete owned cleanup pass. Final image
inventory2351 trees/21480 nodes has no overflow, unknown graph, missing binding
or changed binding; all362 packed image IDs and448,216,458 encoded bytes remain.
All1344 pool objects,238 meshes,64 lights,32 collections and468 source-master
IDs close. Stream46.032s; whole worker214.609s/supervisor219.027s includes source
construction and12 additional direct controls. Continuous2177-sample resident
peak3,444,944,896bytes; private peak5,632,745,472. Job high-water5,638,479,872
exceeds configured5,637,144,576 by1,335,296bytes; no strictly-under-cap claim.
Whole-device GPU peak7232MiB/minimum free4853MiB includes other applications.
Evidence: full_cached_bookend_20261103T112801Z and
image_residency_source/tree_budget_failure/native_rerun_audit.

The targeted five-pass UV test preserves source, material/non-UV fields,
restoration, image bindings, Exec/code pins and complete cleanup. Four facings
show raw RGB effect up to6.489e-6 beyond repeat noise7.153e-7; alpha, team and
weight are bit exact. A single-core diagnostic using the final RGB quantization
finds RGB8/alpha8/team8 exact across all five passes/four facings. This does not
establish strict raw equality or complete composed-sprite/runtime equivalence.
Evidence: uv_effect_20261103T111845Z; source454b077a.

The full component stream still projects about19.23hours across1504 poses before
other work. Source complexity is a measured target: evaluated Cataphract269199
triangles versus old SH2 Hobilar1843. Head armor alone72728tri has a largest
native projected box about22x28 pixels. Four armor/tack parts account for62.68%
of actor triangles;87.56% of logical triangle references are camera-hidden
secondary-ray geometry. Projection bounds do not prove visible coverage, and
triangle count alone does not prove a time multiplier. A derived-head experiment
will measure actual pixel/lighting effects and performance while preserving
editable originals and every approved animation/variant.

The common-frame occluder join remains unqualified: cohort9 preserves positions
but changes a plume corner normal by0.94486. Identity common/restore matrices are
exact, so the previous matrix-roundtrip fix does not explain this failure.
Cleanup reports no error. Unsupported pieces must be retained; normal tolerances
and original source remain unchanged. Evidence: occluder_common_20261103T113844Z.

The factory-only callback fixture9afb fails before rendering because factory
startup already contains a native RenderResult. Source and cleanup pass with
zero owned IDs. This optional API experiment has no production support claim;
its metadata/identity handling is being corrected before another tiny trial.
Evidence: callback_api_20261103T115537Z. No production bank, installation or game
launch occurred during these experiments.

## Actual API evidence before wider optimization

Saved-head eligibility0777ae8e passes without the full constructor or renderer:
raw4838 vertices/8820 triangles, ARMATURE then SIMPLE viewport/render1 then
centered5mm shell; no shape keys. Frozen scene/code hashes match,13 appended
IDs removed and factory IDs preserved. Whole11.321s, peak Job195330048bytes.
Evidence: head_stack_20261103T120757Z. Its subsequent full effect attempt fails
before rendering because unchanged owned evaluation does not match the broad
native snapshot receipt. The failed guard does not identify a changed geometric
field: paired raw diagnostics were missing. No LOD pixels or speed gain exist;
all owned evaluation/pool cleanup and original guards pass. Whole83.914s,
peak Job1571807232bytes. Evidence: head_effect_20261103T121322Z. A cheap actual
copy/evaluation fixture and retained paired fields must precede its correction.

The tiny75121d7d normal-domain fixture reproduces a separate real join mechanism:
POINT+FACE and POINT+CORNER produce CORNER output, unchanged positions and
normal error0.7071067811865475. Homogeneous POINT/FACE/CORNER controls preserve
both positions and normals exactly. All five source signatures, factory users
and owned-zero cleanup pass; whole2.092s, peak Job183533568bytes. Existing actor
raw arrays show both leather pieces entirely flat and plume entirely smooth,
but omitted native normal-domain/custom-state fields. Actual actor enum evidence
and complete corrected join remain pending; no normal repair or tolerance change
is authorized. Evidence: normal_api_20261103T121810Z.

Actual callback30ea/d270 fields separate the supported and unsupported paths:
three independent official-delegating jobs read four passes directly and match
stock Combined exactly for A/B/A. One callback's B keeps A RGB bit-identically
while its depth updates correctly. Its loop remains rejected. Native cleanup
diagnostics identify one owned Scene users1/extraTrue with no Main owners;
the other ten IDs match their owner counts. Public extra-user handling needs
a narrow qualified correction before direct-readback lifecycle can close.
Evidence: callback_api_20261103T120207Z, callback_api_20261103T121718Z.

The response audit confirms proper lobe reuse does not preserve the horse coat
pixels: actual Bay-to-White diffuse/glossy transport gives final RGB8 max20,
p99=9 despite exact same-source reconstruction. Even hypothetical all-paint
reuse only reduces74 contexts to at least19 response domains (2 core,2 horse,
at least15 shield), an optimistic count factor3.895, not a measured time gain.
Whole-outfit rendering would multiply combinations instead. No recolor cache,
Eevee replacement, bulk export or installation is promoted from these findings.

## Closed join correction, direct readback and historical workload

Actual actor d0e2340e closes all source/image/Exec/code/ownership gates. Native
features confirm the two leather-edge parts are FACE/no custom normals and the
plume is POINT/no custom normals. Separating those domains yields12 verified
cohorts and80→58 derived meshes, preserving283492 vertices/538398 triangles.
The adapter build costs4.359s; whole no-render verification185.654s, peak Job
2734108672bytes. This is fidelity proof, not an export-speed improvement: the
repeated build alone exceeds the per-pose budget. Typed descriptor exposure50433
and one shared, lazy source/catalog pool path4965/fe64 are source-qualified;
actual joined pool consumption, persistent pose updates and timing remain gates.
Evidence: occluder_domains_20261103T122533Z.

Direct four-pass API d1d37027 now closes its separate-job positive fixture:
all three actual stock Combined references are bit exact; Z/TEAM/WEIGHT analytic
interiors, repeat/change, original Main IDs/source/context and full owned cleanup
pass. Whole2.166s, peak Job313200640bytes. The default loop remains negative for
stale B RGB and now also cleans up completely, with no cleanup error. No runtime
pool uses this transport yet. Evidence: callback_api_20261103T123030Z,
callback_api_20261103T123049Z.

Cheap saved-head copy f403/a1d records exact geometry, normals, matrices and
110010 world-coordinate doubles. Repeated copies differ in the same UV layer by
16 then126 of290912 float32 values, each at most1ULP; six auto-texture-space
scalars also differ. Actual four-image graph proof uses explicit fitted UVs and
no Generated dependency. The first sample's count/absolute ceiling was overfit;
the next head-specific experiment uses per-value1ULP admission and still reports
copy bit identity and quality as false. This is an experiment threshold, not a
universal library error bound. Original-source guards remain exact, and no LOD
render or triangle reduction is yet qualified. Both cheap failed runs clean up
all16 appended IDs and preserve factory IDs. Evidence: head_copy_20261103T123627Z,
head_copy_20261103T125316Z.

Historical logs support the author's fast-workflow recollection. Initial Ranger
216 whole poses,192-square, script-policy16 Cycles samples, beauty+mask432 PNG
saves completes in77.297s. Later approved Ranger has1232 semantic records/1160
unique color paths,64 samples at256/384-square and776 mask/shadow reuse rows;
interrupted/resume process clocks total approximately11m51s, not a clean-bake
benchmark. Installed Hobilar v5 has1088 whole poses/2080 atlas aliases and reuses
800 poses when replacing its two attacks; those attack bakes total25.13m.
Current Cataphract has1504 phases×8 facings×74 layers=890368 color packets,
64 samples at2x before crop, three extra native fields and depth composition.
Packet-count ratios do not equal time ratios because batching and cropping
differ. Old exact pose aliases, partial-bank rebuilds and mask/shadow reuse are
valuable; their current applicability must be proved. No several-day export was
restarted, and the45-minute target remains unmet.

## Native lifecycle and final head experiment, 2026-11-03

The joined catalog now closes its actual tiny native lifecycle at516853:
two poses each retire exactly one consumed input Object registration, preserve
the surviving active identity, and match all eight original facing readbacks.
Both owner receipts, source geometry/tables, factory Main/users and intended
negative controls pass; errors and cleanup errors are empty. Worker5.594s,
supervisor10.173s, peak Job204996608bytes. This fixture performs no rendering
and establishes neither full actor fidelity nor export speed. Evidence:
joined_api_20261103T145315Z and client_admission_incident/POSTRETIREMENT_NATIVE_AUDIT.json.

The saved-head SIMPLE-level experiment completed all five controlled arms and
source/image/ownership cleanup. It removes74.23% of evaluated head triangles
but demonstrates no clear speed gain. Existing native C# composition compares
13248 final sprites: unchanged repeat is entirely exact; the candidate changes
1104 Bay appearances with maximum RGB-byte difference3. Alpha, team masks,
shadows and extents remain exact. Only four Bay facings contain candidate data.
The experiment stays unpromoted. Evidence: head_effect_20261103T134441Z and
native_composer_source/existing_head_inputs_20261103a/*_COMPOSITION.json.

Exact per-call projected bounds reuse is source-qualified at1ad987: four causal
controls and40 existing pool controls pass. Native timing is not yet measured.
The opt-in direct pool backend516853 uses the existing pool/crop/normalization
and packet encoder, with one official-Cycles delegate scope across all groups
of a pose. Source/lifecycle tests pass; real multi-group GPU fields, session
lifetime, full592-view speed and memory remain native gates. The first selected
attempt was correctly refused before START at9.164GiB available versus9.25GiB
required. A retry uses a stricter5GiB Job cap and the unchanged4GiB host reserve.
No production bank, installed runtime or approved source asset was changed.

## Full direct readback: bounded, little speed gain, final quality gate failed

Committed516853 full592 run direct_full_20261103T150218Z completes all24 groups
with source/image/Exec/ownership cleanup passing. Pure stream45.250s versus
46.032s original (1.70% reduction); render plus read26.499s, scope67.250s
including21.891s policy checks. Whole worker242.172s, supervisor247.000s,
resident peak3289800704bytes, Job5465243648bytes below its5.25GiB cap.
All79 executed source pins and592 packet extents/SHAs/ranges pass independently.
One outer render session is created and freed, with no live handles or errors.

All592 headers, alpha fields and coverage are exact against the closed454b
reference. Stored fields are entirely exact146/592; sparse differences include
1334 RGB half values, three TEAM half values and7275 depth codes (maximum1mm).
Component-only RGB8 diagnostics reach maximum1, but the actual existing C#
compositor rejects the candidate:12241/13248 complete sprites are exact,
1900 color bytes change (maximum12), and219 mask bytes change (maximum61).
Alpha, shadows and extents remain exact. The final-composition failure is
preserved; do not widen its tolerance or infer acceptance from raw-layer bounds.
Depth-order amplification is being investigated, not yet established as cause.
Both compared cached inputs retain the separate FAILED_STRICT_PHASE96_UV36
qualification limit. No rendering/quality/bank/install promotion follows.
Evidence: numeric/DIRECT_COMPARISON.json, pool_readback_integration_source/
FULL_NATIVE_AUDIT.json, native_composer_source/existing_direct_inputs_20261103a/
DIRECT_COMPOSITION.json. Source and prepared-payload bookends pass after C#.

These HBP qualification timings include synchronous L6 compression and per-packet
decode/verification. They are not production encoding floors: PhaseExporter
already uses bounded two-worker L1 encoding, a phase spool and the original bank
writer, retaining compressed CLY bytes without export-side DDS conversion.
The full-variant runtime currently decodes/depth-composes CLY/CSH and uploads
RGBA32 on a cache miss; it does not use the generic units' DDS atlas loader.
The actual complete PhaseExporter timing remains a required measurement.

The next action-lifetime API prerequisite d303a3fd passes actual three-job
Mesh/material/visible-shape A/B/A replacement with one live outer session,
bit-exact stock Combined references and protected Main/source/context cleanup.
Supervisor2.620s, Job312602624bytes. This asset-free fixture establishes only
the native lifetime mechanism; real actor persistence and quality are separate.
Evidence: pose_api_20261103T151914Z. The45-minute goal remains unmet.

## Accepted first-test DDS bank, 2026-11-03

The separate accepted first-test bank has completed conversion:17 motions,
12032 directional frames,106 paired atlases/212 BC7 pages. This is one approved
appearance with both weapons, not the outstanding full cosmetic expansion.
The supervised full conversion takes485.388s with peak Job743325696bytes;
all12032 frame gates pass the existing policy. Source PNGs, frame metadata,
shader/code bookends and original inventory remain unchanged. Closed output
has233 files/833275485bytes, inventory30fe2b135b8859ec3dd7418f3934b56378915ea1490ec662a4d2b8c7119e14cf.
Actual compressed texture payload is832569344bytes,75% below its RGBA32
equivalent; this is not a measured game-memory or startup improvement.
Evidence: _work/cataphract-dds-20261103/full_20261103T163805Z/numeric/RESULT.json
and native_composer_source/DDS_FULL_INDEPENDENT_AUDIT.json.

The managed loader fixture compiles but its initial execution rejects its own
dds-bank.tsv marker through SafeRelative. The214-check failure is preserved in
_work/cataphract-first-test-dds-20261103/managed_20261103T171312Z. A minimal
marker-path correction and actual fixture rerun precede the shipping build.
The maintained release route now supports the additive art_dds sibling bank,
fresh baseline/ABI/currency gates and the existing transaction/rollback.
Shipping qualification, installation, actual DDS activation and silent launch
time/RAM remain pending. Do not repeat the completed conversion for a loader fix.

## Persistent geometry and render reuse remain experiments

Action-level direct readback completes96/97/96 with one outer Cycles session,
source/image/Exec/ownership cleanup and bounded peak Job4796751872bytes. Repeat
96 has sparse RGB/depth differences; full cosmetic quality remains unqualified.
The heavy action-end qualification guard is not production per-pose overhead.
Evidence: action_reuse_20261103T154044Z and action_readback_source/NATIVE_REUSE_AUDIT.json.

The persistent arena's tiny native fixture preserves actual Object/Mesh IDs,
typed local fields, all8 facing assignments and complete cleanup. Full-actor
warm updates take about0.94s rather than the24.77s cold build, but its native
trial fails final protected material-user counts. The diagnostic retry170122
also fails persistent-versus-fresh attrs/UV for two Poll_Face_Armor descriptors.
No missing/new Main IDs are reported;347 material user-count changes require
incoming-reference provenance. Eight saved samples retain fake users and exact
identity. No fake-user exception, numeric tolerance or production promotion is
justified. Evidence: actor_warm_20261103T162833Z, actor_warm_20261103T170122Z,
native_composer_source/OWNER_170122_READONLY_AUDIT.json. A bounded causal probe
is being prepared; the old233/1504 bank remains preserved and stopped.

The shield-response API-only fixture165308 now preserves exact source/users,
context and complete Main cleanup. The actual five-render shield trial172354
is refused before START:7.63GiB physical available versus8.5GiB required by its
4.5GiB hard cap plus unchanged4GiB reserve. It has no native quality/timing
result. Neither API success nor workload-count estimates establish the required
under45-minute full export.

## Installed first-test DDS and actual launch attempt

Committed loader230102 passes278 managed checks and the real net481 shipping
build/ABI gate. Installation235files completes through the maintained locked
transaction; DLL e50623df2acd67edba180638e640d99d3e97785581bd0323919d66f1f4f0e4b0,
version0.1.1. The232 original PNG files,234configs and243 dependency DLL domain
are independently checked; only the intended Cat DLL changes. Both replaced
originals are retained for rollback. Whole-install ABI34/0errors/14existing
warnings passes. Current installation state is INSTALLED_NATIVE_QA_PENDING.
Evidence: runtime/cataphract-test/INSTALLED.json and install_20261103T180400Z.

Actual G0 reaches the menu30.082-30.345s after launch, then the physical-memory
watchdog ends the owned process123 when available RAM falls below4GiB. Peak
game WS4526837760bytes (4.216GiB), job commitment8872685568bytes. No driver END
or complete graphics gate, no Cat art-route-ready or DDS uploads are observed.
All6 restoration steps/32actions succeed;5490 hashes and5111 listing checks
match, the lock is released and ABI passes. Raw OVERALL FAIL is retained.
Fresh PNG baselines were not admitted, so these are partial startup observations,
not a measured PNG-to-DDS improvement or a ready-for-author-test result.
Evidence: benchmark_dds_g0_1/INDEPENDENT_CLOSED_READBACK.json.

The five captured Unity exception blocks are one known Border Rider refusal
and copies, not five distinct Cat failures. Animals independently refuses an
unreviewed SE contract. A separate native AV report matches an older normalized
Mono null-check instruction pattern but lacks method/disposition attribution;
neither harmlessness nor an unhandled coexistence fault is established. Menu
continuation and the later memory stop do not resolve it. Evidence:
benchmark_dds_g0_1/NATIVE_AV_READBACK.json. These startup limits remain open.

## Cleanup corrected; native source UV variation isolated

Actual incoming-reference diagnostics identify381 added snapshot-Mesh references
across347 original materials (319 nonfake and28 fake). Final persistent close
now reuses the existing guarded snapshot release before original ownership
verification, without changing Owner/fake-user rules. Tiny175503 and full
actor175758 both close with original IDs/users/incoming refs exact and zero
owned IDs remaining. Full actor peak Job2367545344bytes below3GiB; warm arena
updates1.079/1.047s. Overall actor quality still fails the separate UV repeat
condition. All85 worker/5 supervisor pins and cleanup are independently checked.

The target-only183045 native probe reproduces the same126-value/1ULP UV change
without Arena, join or refresh. The known96 payloads appear reversed (22cc to
67ef);97 yields a third payload. Positions, topology, tessellation, normals and
other mesh settings recover exactly. This disproves an arena-only cause and a
fixed cold/warm explanation. It does not identify the underlying modifier/copy
cause, prove pixel impact, alter UVs or relax the strict guard. Job254480384bytes,
15.578s supervisor, strict source/Main/users/refs/scene/context cleanup passes.
Evidence: source_uv_20261103T183045Z and actor_cleanup_incident audits.

## Export physical admission separated from commitment

Native supervisor previously required physical RAM to cover the entire commit
cap plus4GiB. acdfc093 adds an explicit measured resident estimate for physical
admission, retaining conservative defaults, hard Job cap, both commit checks,
START/ownership/timeout and all4GiB runtime floors. Root and independent24
controls pass, including the old false-refusal RED and preserved low-commit/
reserve refusals. This is a corrected admission model, not reduced safety floors.

The image-metadata shield trial181700 reaches the first original CUDA render
with actual pair/geometry/material preflight passing, then fails its allocation
under a3.25GiB Job cap. Parent WS peaks1.906GiB versus Job3.294GiB; minimum
physical free4.931GiB and whole-device GPU free5696MiB. No fields or response
result exist. All78 worker/5 supervisor pins and source/image/Main/Exec/metadata
cleanup pass. Exact allocation causality remains unproven. The metadata policy
avoids inactive decoding; its first residency sweep releases zero bytes and must
not be credited with the earlier1.64GiB saving from another run.

One identical shield retry is prepared with5GiB commit cap/3.25GiB resident
estimate: physical requirement7.25GiB, both commit requirements9GiB, unchanged
4GiB reserves.182824 correctly refuses before START at5.656GiB physical free
despite18.4GiB commitment headroom. Actual renderer/response verification awaits
headroom; no bulk export restart follows. The45-minute full goal remains unmet.
Evidence: memory_admission_audit and shield_memory_20261103T181700Z/182824Z.
## Queue scheduling measured; compact pose process still unqualified

The same original 13-node worn-helmet material and two exact source textures
were rendered in a finite fixed-camera 1024-square/64-sample fixture in three
fresh processes: quarter/default/quarter. All source, image, Main, context,
ownership and preference cleanup gates pass. Blender's default queue uses
1966080 path states versus491520. Measured warm render/read means are0.367s
default versus0.457s pooled quarter,19.7% shorter for this fixture. Default
adds roughly506MiB Job commitment; observed physical working set remains
about619MiB. Both fit the measured admission and4GiB reserve. These are
fixture measurements, not full actor speed or a universal memory reduction.

Alpha, team and normalized depth/mm arrays match exactly. Small raw RGB
differences include up to three diagnostic RGB8 pixels by one level, also
present between same-factor quarter repeats. Final C# actor composition is
unqualified. Persistent data isTrue in all cohorts; kernel, state, geometry
and light setup appear only before each first render. An inner device/session
pointer is not observed. No production factor or image-quality setting changes.
Evidence: renderer_cost_audit/gpu_queue_source/ABA_AUDIT.json and
ABA_NATIVE_LOG.json; native queue_quarter_194916/default_195117/quarter_195202.

The actual592-view phase96 renders13.404448s of production sampling across
24plans. Even hypothetical free shield and mixed groups leave5.536928s
sampling in unchanged core/horse groups, above the1.795213s per-pose whole
45-minute allowance before preparation, finishing, DDS, installation and launch.
This is one measured pose, not a full-bank projection guaranteed for all poses.
Shield reuse alone cannot achieve the target. Evidence:
shield_response_reuse_source/cost_scope_592/AUDIT.json.

An exact evaluated-geometry frozen-scene process split is implemented but not
promoted. Tiny API193316 fails before builder due String/Enum RNA metadata;
f2b344c4d8 corrects only that schema handling with causal regression coverage.
Retry193838 stops at the unchanged source-ID/field/user guard after source
construction. Final factory/source cleanup is exact, but copying/roundtrip and
pixel fidelity are unverified. Paired bounded diagnostics are required before
attributing or correcting that source-state difference. Original actor scenes
and appearance are unchanged. Full shield195808 again refuses before START
under the unchanged measured physical requirement; no render data is produced.
The full45-minute export and installed native graphics/benchmark gates remain open.
## Original UV variation traced before snapshot; one-thread ABA is stable

The bounded native source-only96/97/96 diagnostic now retains raw UVs, corner
vertices, face offsets and reproduced winding/groups, followed by direct
evaluated.data / new_from_object / new_from_object / evaluated.data reads.
The exact original source has60 of4755 reproduced groups containing unequal
input bits within Blender's UV grouping threshold. An independent literal
translation reproduces every group index; this is not native FVar introspection.

Fresh -t1/-t2/-t1 processes use the same frozen inputs and hard2GiB Job, with
no Arena, geometry helper or renderer. Both one-thread cohorts have all12
reads exactly22cc. The two-thread cohort produces22cc/9384/de7b/67ef, including
274 changed values at maximum1ULP within a single pose. Its evaluated field
remains stable around the two native copies, which can differ from each other.
All source, original Main identities/users/incoming refs, scene and context
cleanup gates pass. One-thread peaks are about218MiB physical and228MiB Job;
each job takes13s. This establishes upstream native evaluation variability and
strongly supports the audited parallel shared-UV-index writes as its cause;
the individual native winning write and pixel effect are not instrumented.
No source UV, original asset or equality tolerance changes.

Evidence: uv_race_t1_20261103T203245Z, uv_race_t2_20261103T203321Z,
uv_race_t1_20261103T203918Z; uv_race_causal_audit/INDEPENDENT_AUDIT.json
and ABA_RETURN_AUDIT.json. The full ActorWarm one-thread gate remains pending:
203905 refuses before START under the measured2.5GiB physical estimate+4GiB
reserve. Historical complete-test peak2.182GiB includes final verification;
warm-loop-only memory would underestimate it. Preserve the admission floors.

## Compact scene native integration remains an open diagnostic gate

Native source-observer201236 proves first RNA reads themselves create four
empty Cycles property groups; eacef captures raw storage after those reads,
retaining all keys and exact equality. The native library append mutates its
destination list to Material objects;8680 gives it a fresh list, preserving
the immutable receipt. Tiny tests now write a70KiB library and close the
source and builder exactly. Diagnostic output d7ee is bounded to2MiB actual
UTF8 and retains failure/cleanup diffs durably;204221 publishes1151735bytes.

The exact204221 roundtrip differs in21 derived matrix_world values before a
loaded view-layer update. A separate factory difference is one appended native
Library ID with extra user, omitted from the helper's former inventory scope.
Known Scene/object/material cleanup passes, but complete factory equality
fails. Neither matrix normalization nor ignoring the Library is permitted;
explicit update and exact append-Library ownership are pending causal fixes.
Official Cycles registration is identical throughout, disproving that hypothesis.

Actual38-mesh source extraction203423 stops before copying at the original
Scene library/animation/sequencer/layers condition. Which predicate failed
is not yet recorded; diagnostic replay is prepared. Peak Job1272147968bytes,
physical1260744704bytes,90.98s. All original source, observation, snapshot,
Main, images, metadata and execution-input cleanup passes. No compact actor
file, GPU response result, final pixel promotion or full export follows.
The installed0.1.1 DDS candidate and G0/S1/S2 native QA remain pending; the
complete45-minute scope is still unmet.
## Native frozen API passes; original phase reference is materialized

f651 native205310 completes copy/write/source close/append/A-B-A bindings/
close with exact initial/final A fields and original factory state. Precise
Library retirement reads users1/extraTrue to0/False then removes only that ID.
All65 code+5 supervisor+10 execution pins and the70503-byte file verify in two
independent audits. Native cost12.97s, physical200896512bytes, Job206966784bytes;
zero renders. Full B fields were not separately verified in this first fixture.

The lower-memory saved-scene probe211041 opens only the exact241560399-byte
lance-walk source, SHA653cdc44556a3973daefd007c9e67a0dcac923c23bba53503acedaa5fc3665cd.
Its sole unsupported saved predicate is an empty sequencer container: zero
strips, animation absent, one view layer and no library. Source bytes remain
exact;16.58s, physical676347904bytes/Job707018752bytes. This observes the saved
file, not the post-constructor Scene. The production call audit finds no direct
sequencer sanitation; disabling render.use_sequencer does not remove the container.

aae55 native211940 qualifies only an empty disabled editor. The source editor
remains exact, the copied editor has a different pointer and is cleared through
the public API, and the loaded editor remains absent. Source, native fields,
Library and complete factory cleanup all pass.11.50s, physical200273920bytes,
Job207106048bytes. Source/Exec/file pins independently verify. Actual actor
extraction still awaits this support plus texture/vertex-color qualification.

The preserved233-pose bank contains all80 streams at lance_walk96. Reviewed
614353 extracts its640 original packets using the existing reference.packet
path and exact retained e921 phase96 policy. The result is baseline-only:
27658306 encoded bytes,29712384 actual allocated bytes on C:,13.78s. Every
output hash matches its original index entry; all201 before/after proofs match.
Only the selected phase is copied. Source bank bytes and original recipe remain
unchanged. Manifest precedes the complete receipt. Evidence:
bank_reference_lance_walk96_20261103 and
shield_response_reuse_source/bank_reference_source/MATERIALIZED_REFERENCE_AUDIT.json.

Reuse the tracked low-memory comparison/Comparator.dll (qualified6d64b96e)
unchanged, not the abandoned untracked fast-export comparator. A later paired
640-packet dataset can explicitly reuse624 companions and supply16 measured
shield candidates; it must label that partial measurement coverage. It does
not become a fresh592-view capture by performing13248 compositions. Require
the existing exact alpha/mask/extents/shadow gates, RGBmax1, plus an external
raw-team zero-change check. These originals use packed1536-wide films, whereas
the current shield experiment uses a single768 canvas; their RNG/film basis
and missing float32/lobe fields prevent treating them as matched-film A/A proof.

Source audit identifies one actual VERTEX_COLOR node and two ColorRamps among
39 material copies. Native copy/writer remain unchanged; typed image-user,
packed-image, ramp and color-binding witnesses are now reviewed10641 source.
The tiny textured copy/write/load fixture and actor/GPU/complete-time gates
remain pending. No complete45-minute path or installed native QA is promoted.

## Late native verification: real pose, compact loader and original shield

The textured native214827 fixture passes all typed source/copy/load fields,
including packed PNG hash, ColorRamp/ImageUser/vertex-color bindings and exact
image borrowers2->4->4->2. Full ActorWarm215631 at-t1 passes three58-descriptor
96/97/96 comparisons and the return pose with exact geometry/UV/normal/material
fields and final ownership. Supervision262.97s, peak2.158GiB physical/2.188GiB
Job. Warm snapshots2.015/2.250s still exceed the entire1.795s/phase45-minute
allowance before rendering/conversion. These are geometry gates, not pixel proof.

Actual CPU extraction220509 finishes in103.23s, physical1.300GiB/Job1.334GiB,
with38 meshes,39 materials and29 packed images in a62.3MB native scene. Source
and factory cleanup pass, but independent inspection finds exactly seven inactive
B slot-link history leaves inconsistent with the saved-case witness. Original
file/receipts remain unchanged and unqualified. Reviewed e3a2 primes finite cases
and rejects saved-state mismatch before native write. Its first disjoint native
fixture223058 fails earlier at a fixture binding-transition assumption; cleanup
passes. Actor rewrite/render stays pending this causal fixture correction.

Optional13-output fixture222147 passes native pointer/link and strict roundtrip
checks. Fresh tiny renderer222224 completes five A/A/B/B/A jobs at unchanged
fixture settings, with exact A repeats/B repeats for all11 stored fields,13 EXRs
per render, verified NPZ archival before EXR deletion and exact Library/factory
cleanup. Worker10.968s, supervision22.714s, physical197.82MiB/Job394.83MiB.
Independent evidence: frozen_render_source/TINY_222224_NUMERIC_GATE.json.
This is a synthetic CPU API test, not actual actor GPU throughput.

Original shield222406 completes five64-sample PBR jobs with source/owner/image
bookends passing. Worker149.33s, supervision155.15s; physical2.008GiB,
Job3.889GiB. Rendered alpha and team fields are exact across the tested pair;
depth changes1942 float values, maximum1.335e-5m. Reused diffuse transport/base
glossy differs from actual target by maximum0.00211838 linear; using actual
target indirect transport reduces maximum to8.974e-5. Target diffuse color is
still obtained by a target render. Production encoded/composed quality and
cheap target-color extraction remain open; no transfer/full45-minute claim.

Installed DDS G0_3 reaches menu29.825–30.089s, clean exit0 and driver END,
68 Unity Updates/60 same-thread graphics callbacks over17.813s. Peak game
physical3.783GiB/Job commit7.960GiB. Full restoration and ABI34/0errors/14existing
warnings pass. Overall remains FAIL: Animals unreviewed-SE refusal and five
Border Rider exception blocks; Cat art context waits without uploads. This
after-only run cannot establish PNG/DDS savings. Ordinary S1_2 is a separate
pending placement/art-demand test with retained159501 harness and9.5GiB physical
admission. Evidence: native_dds_s1_2/run-20261103-163239. No handoff is marked ready.

## Visible paint rejects reuse; corrected CPU archive closes

Corrected disjoint fixture224326 passes real native first-B write/roundtrip and
exact A/B/A visibility/bindings, source/factory/Library cleanup. New face5 CPU
224733 is complete with zero errors/cleanup errors and saved fields exactly
equal to its active-case fields.100.969s; physical1394544640bytes/Job1406889984.
Native file62320870bytes, SHA5c6afd9f15fa9ee5ecfcfabd9d81593cb423c2506707b53c5b9f292fdb379b66.

Original face5 run224359 completes five unchanged two-thread64-sample OptiX
renders at73x153. Face5 is selected from original geometry normals and16
preserved packet hashes. Unlike face0, it shows2105 pixels with actual BaseColor
change>.01. Reference-source reconstruction remains at repeat noise, but simple
reused transport differs by maximum0.221734 linear. Native C# composition rejects
it:10149 changed color bytes, maximum47/255, zero alpha/mask changes,20 raw
covered depth-code differences. Only24 of13248 compositions use the one measured
replacement;639 companion packets per arm are identical historical originals.
This is not full-bank or matched-companion-film quality evidence. The formula
is excluded from production.

The finite face0 C# diagnostic has640 pairs/13248 exact compositions and no
output color/mask changes. Independent depth/alpha analysis finds its significant
139-half-ULP GI error pixel contributes zero in all24 affected compositions:
the common torso occludes it. This cannot qualify visible recoloring.

Actual compact GPU225018 refuses before any render on42 image metadata leaves:
native append clears fake-user flags and makes relative paths absolute, repeated
in image/shader witnesses. Other frozen fields and final factory cleanup pass;
no rendered-pixel claim. Reuse224733 after a qualified loader-only correction.
Two earlier attempts remain preserved:224002 refuses abbreviated source ref
before assets;224024-t1 refuses the original two-thread recipe before rendering.
The controller now rejects both wrong inputs before launch.

Installed DDS ordinary S1_2 closes cleanly and verifies212 headers,14 complete
uploaded color/mask pairs (96MiB), three exact Cat placements and four actions.
Game physical peak4.723GiB, Job commit10.110GiB; protected hashes and restoration
pass. Overall remains FAIL on Animals and four>100ms placement windows. Recorded
Cat DDS scopes overlap only15.13ms of one151.49ms interval and none of the
153.93/167.57ms intervals; remaining work is unattributed. No causal PNG/DDS
savings are claimed. Installed evidence is recorded in
runtime/cataphract-test/NATIVE_TEST_REPORT.md at565276339b.

## Actual compact GPU passes the finite final-pixel gate

Native metadata fixture230333 reproduces six old-Loader fake/path leaves with
exact final cleanup.64753 restores only declared new appended images after
checking every packed byte/interpretation field and all incoming owners. Public
filepath_raw avoids reload; actual flags are registered for unchanged cleanup.
Native231354 is complete, including exact A/B/A fields and factory/Library cleanup:
11.983s, physical208097280bytes/Job267001856. No original image edits.

Renderer817c separates historical original-shield producer proof from the current
Loader. All84 other producer files remain strict; the historical helper matches
its committed bytes, current helper matches the explicit consumer commit, and
module AST outside the inert Loader is exact. Tiny fixtures remain strict because
their producer executes Loader. Native input/blob/expected witnesses are unchanged.
This prevents loader-only fixes from requiring another CPU model export.

Actual GPU232015 consumes the unchanged224733 face5 archive and completes all
five original64-sample PBR jobs. Worker51.390s, supervision66.824s; physical
1286393856bytes (1.198GiB), Job3180134400bytes (2.962GiB). Original162.359s worker/
168.531s supervision includes source construction; CPU106.902s plus fresh GPU
66.824s is not an end-to-end speedup for this first trial. Do not compare an
isolated render operator with the original render+read span. Operators measure
1.266/.218/.312/.438/.313s; complete-path throughput remains unmeasured.

Independent source/closure audit verifies19 consumer/85 producer/10 execution/
5 supervisor pins, four immutable input bookends, six full native field checks,
all29 packed image payloads/metadata and precise18 changed-image restoration.
All41 objects/38 meshes/39 materials and appended Library retire exactly;65 EXRs
are removed only after verified archives, scratch is empty, factory RenderResult/
Viewer identities and all original Main/users/context restore. No warnings or
unfreed-block diagnostic in this run; this does not prove all native allocations.

All five original/compact pairs have exact alpha/team/coverage and matching
extent/occupancy. Five half-RGB components differ by one step total; native
repeats also show half-step/depth quantization changes. Cross depth differs14–22
stored mm codes, maximum1mm. The actual C# test replaces one face5 Yellow packet
per arm with original/compact actual fields and shares639 historical companions.
All24 affected composites are byte-exact (0 RGB/mask/alpha/extent/shadow changes);
13224 other composites are identical by construction.640 packet pairs/13248
compositions are coverage of the comparator, not592 fresh views or a full action.

Evidence: frozen_render_actor_20261103T232015Z;
shield_response_reuse_source/frozen_face5/peer_GPU_232015/CLOSURE_REVIEW.json
(3c28065195f2fcb0131e497068fc3c457e0f1686094e819a578c258e23f372a0);
shield_response_numeric_audit/COMPACT_ACTUAL_FRONT5_QUALITY_AUDIT.json;
actual_compact_packet_compare_face5_20261103_2. Current full45-minute goal remains
unachieved. The preserved233-pose controller stays stopped.

## Controlled installed PNG/DDS observations closed

The first coordinator stops before transaction/game on isolated-Python sibling
import. Existing233 DDS hashes are unchanged.7a9 changes only the two ABI child
invocations to-E -s -B; actual help controls prove old rollbackRED/newGREEN and
both install controlsGREEN. No installer code changes or relaxed checks.

Corrected paired_actual_20261103_2 completes exactly four private-desktop runs:
PNG G0/S1 then restored DDS G0/S1. All exit naturally0, keep their raw QA FAILs,
and complete all six restoration steps. Final independent readback verifies all
233 DDS files/833275485bytes, no extras, protected DLL/info/configs and lock free;
native ABI34assemblies/0errors/14existing warnings,370/370 patterns. Source/DLL/
settings are fixed, but random looks/actions and requested work differ.

| Observation | PNG | DDS |
|---|---:|---:|
| G0 menu polling interval, s |29.048–29.313|28.887–29.151|
| G0 peak game working set, bytes |4305199104|4204728320|
| S1 peak game working set, bytes |5005787136|4918636544|
| S1 peak Job commit, bytes |11086999552|10699530240|
| S1 placement windows over100ms |11|4|
| Maximum placement-window frame, ms |256.343|152.653|

The startup intervals overlap. G0 does not load Cat pages; no resolved startup
speedup or Cat compression causality follows. S1 physical difference83.113MiB
and commit difference369.520MiB are single paired observations. DDS S1 uploads
12 pairs/82MiB, while PNG's owner route lacks page/byte phase records; distinct
Cat actions and unrelated legacy coats/body work change. DDS also reads25952552
fewer unrelated Units bytes. Do not attribute the memory/stall difference solely
to Cat DDS. Raw Animals/PERF and G0 Border Rider/native reports remain open, with
the exact optional-skip differences retained. No author visual/feel verdict.

Environment fingerprints (User/Machine PATH and two DOTNET defaults, types/hash)
remain unchanged from23:36 to23:48UTC; the first withdrawal build predates that
snapshot. Child flags are process-local. Resource claims are retired. Evidence:
paired_actual_20261103_2/INDEPENDENT_PAIRED_CLOSED_READBACK.json (efcea083...);
INDEPENDENT_FINAL_STATE.json (febd0c4b...). Installed evidence atd6f7580e81
remains INSTALLED_NATIVE_QA_PENDING. The full45-minute export goal stays open.

## Matched shader execution screen: no qualified alternative

Both optional modes use the exact original13-node project material with zero
custom AOVs,1024square/64samples/seed0/quarter queue and the same stockRGBA32EXR
transport. The normal direct reader and shared export helpers are unchanged.
Initial SVM000810 catches stale identity camera/light matrices: the stock path
omitted the owned view-layer update already used by the direct path. a3f23 adds
that update before retaining the witness, raw before/after matrices and bounded
failure fields; all exact input/cleanup guards remain intact.40 controls pass.

Corrected SVM001340 completes five accepted jobs, source/factory/IO/shader/GPU
restoration passing. Render+write+read spans1.859/.500/.516/.547/.500s. These are
the matched stock baseline, not timings comparable to the old direct transport.

OSL001439 is not a speed or quality pass. Its first OptiX64-sample trace completes
after long cold kernel compilation (session228.488s; trace0.782025s), then the
beauty-support validator rejects the frame. The exact failed support subcondition
and RGBA are not retained. Zero accepted jobs/warm repeats; do not infer black
pixels, CPU fallback, relative warm speed or an export benefit. The supervisor
stops at240.094s. Peakphysical5957038080bytes/Job7228882944bytes, host minimum
about5.35GiB; hard8GiB Job and physical/commit floors remain intact. The initial
1.5GiB resident estimate underestimated OSL JIT; future optional OSL admission is
6GiB if explicitly reconsidered. This does not change production admission.

Worker IO/shader/GPU preference restoration reports true with cleanup_errors[],
but timeout interrupts later cleanup: no complete factory/Main or final execution
bookend receipt. All three owned process IDs are independently absent, current
eleven source pins/committed code and original241560399byte Scene SHA are exact.
Bounded compiled caches remain preserved with file hashes:46514432 allocated
bytes across SVM/OSL, avoiding loss of completed compilation work. No game/runtime
or original asset changes. Custom AOVs are unsupported by this OSL version; a
data companion pass is unqualified at full scope. Do not widen quality guards.

Evidence: renderer_cost_audit/osl_source/CLOSED_AUDIT.json,
SHAc56c7a10c71e3e2290cd99983ad4c2b95cad2cb8705395fc6fa4eabaa0775531.
The fresh full-bank45-minute goal is still unmet. On2026-11-04 the author
explicitly confirmed a FRESH unit including ALL animations and cosmetic
variations; updates should be much faster. Cached edits cannot satisfy the
fresh-export gate. No scope reduction is authorized.

## Fresh-export scope and next measured cost controls, 2026-11-04

The exact target retains17actions/1504phases/8facings and every approved cosmetic
choice. Current74color cases produce592component views per phase,890368 across
the bank, plus shadows. At13.404448s measured sampling per representative pose,
1504poses project20160.3s (5.6hours) of sampling, before other stages. This is a
one-pose extrapolation, not a fresh completed-bank benchmark or hard lower bound.
The entire45-minute pipeline allows1.7952s per pose before fixed costs.

Legacy approved Ranger/Hobilar exports also used64sample Cycles. Their much
smaller frame/appearance/geometry workloads explain why comparing job names or
GPU memory alone is insufficient. Existing failed head simplification,1x
rendering, EEVEE, pass recoloring and OSL trials are not being repeated.

Two bounded cost controls are being prepared: retain inactive derived geometry
through camera-only off-film owned instances to test repeated BLAS work; and
measure the isolated cost of procedural helmet shading using a deliberately
non-promotable neutralized-branch profiling arm. Any production optimization
still needs unchanged source ownership, final-pixel quality and full-path timing.
Neither control is an approved appearance change or proof of45-minute export.
Original233-pose bank and current installed DDS candidate remain preserved.

## Safe recovery and current quality block, 2026-11-05

Small owned-process cancellation, stale-telemetry, timeout, CPU API and GPU API
controls passed under the new desktop reserves. One ordinary complete color
phase then produced592 packets in24 original films:238.429s worker,
252.538s supervision,76.879s stream and8.938862s native sampling. Six canonical
checks consumed147.240s of fixed diagnostic verification. Peak working set
2666708992B/whole Job5015838720B and minimum free physical12430794752B stayed
within the admitted limits. These are single-phase observations, not a fresh
complete bank or proof of desktop responsiveness/freeze cause.

The complete13248 production compositions failed quality:276 changed mask
bytes/max61 and2745 changed RGB bytes/max12; alpha/origin/extents/shadows exact.
A depth-only counterfactual reproduces the largest overlap error. Upstream
depth differences remain unexplained; no rendering candidate is promoted.
See [the current incident](incidents/20261105-full-color-quality/README.md).

The OOP output-census replacement retains every full scan and fresh per-entry
stat.66 source controls and independent review passed. A read-only comparison
on the closed600-entry phase tree counted exactly61968384 bytes in both arms;
median193.746ms old versus65.355ms new over eight balanced pairs. This measures
warm metadata enumeration, not actual renderer callback cost or bank savings.

The corrected tiny public postprocess fixture completed three4x4 CPU renders
with exact scalar output for omitted/True and no file forFalse; all source,
registry, context, owned-ID and Job closure checks passed. Peak working set
151203840B/Job155975680B; native shutdown's3 allocator blocks/0.004005MB are
retained as an unresolved warning. This generic API qualification enables the
next separately admitted four-render raw/EXR diagnostic; it establishes no
actor transport, whole-phase quality, installation or under45-minute result.

## Same-render transport control, 2026-11-05

The bounded four-render control072104 completed. Direct readback and stock EXR
values were bit-identical within every render across18249728 float comparisons.
This is an observed source/API comparison; full raw arrays and EXRs were retired.
Repeating the films after restaging changed613 depth codes by at most1mm and
117 RGB half channels, with exact alpha, team and coverage in the64 packet pairs.
Two known horse pixels crossed millimeter rounding boundaries. Readback did not
cause those differences; repeated rendering or staging remains under investigation.

Supervisor182.035s, peak working set2380296192B/whole Job4508028928B,
minimum free physical15202553856B; all six guards, source pins and owned Job
closure passed. Native shutdown reported14 allocator blocks/0.018692MB.
Independent closed audit82e1b00662ee0f5db7642e605be3f3a08ae58b81369e200fcc7dfbc64399514f
records the exact limitations. No full-phase quality or45-minute claim follows.

## Exact-material phase and rejection, 2026-11-05

The opt-in084640 phase completed24 original films/592 color packets with all
six canonical checks and24 complete material-record proofs. Supervisor218.715s,
worker205.666s, peak working set2467864576B/whole Job4615553024B,
minimum free physical14936104960B; all owned processes closed cleanly.
Actual shader-registry counts were114 initially and424 finally, versus154/905
in the ordinary phase. Sampling was8.415518s versus8.938862s. The newer census
and other source changes confound attribution of whole-phase elapsed savings.
Independent closed audit772b45eaf8bdc9d8fe3e0a1b90fac5ac2744e7052446d8549ca7e7303698105d
records exact source, packet, resource and count coverage.

Direct ordinary-versus-optimized production comparison090029 REJECTED the
candidate across640 packet pairs/13248 compositions: raw alpha820 changes,
covered depth12032 changes/max0.073m, final RGB7464707 changed bytes/max91,
final alpha91527 and mask145458/max71. Shadows and extents stayed exact.
These exceed the earlier ordinary-reference variation. Material/cohort reuse
versus comparison packet mapping remains under investigation; do not attribute
the failure to renderer noise. Native/Job cleanup passed and all evidence is
preserved. The current HOLD is active. Nothing was installed or promoted.

Independent090029 raw decoding reproduced every count and verified actual
file identities: LEFT is the ordinary run, RIGHT the candidate, and shadows
are identical. The larger error is already in core packets, before composition.
Metadata audits refuted cross-object mesh aliasing and the proposed coordinate
attribute mix-up for these49 merged cohorts. Render-side cause remains open.

Corrected ordinary repeat091131 completed two jobs on one staged original
film8. All32 first-render packets, six guards and owned cleanup passed;
supervisor177.603s, peak working set2354507776B/Job4454014976B,
minimum free physical14909661184B. Passive metadata changed2988 scalar fields
after job1;64 retained examples are tiny matrix changes. Metadata then matched
exactly before/after job2. Raw RGBA maximum difference5.96046448e-7 and AOV
depth2.28881836e-5m still crossed one known millimeter boundary. Weight/team
were exact. This covers16 horse and16 shield views, zero core; it proves neither
intrinsic renderer nondeterminism nor the core failure's cause. Independent
closed audit28ef4f58b35555799553fa2650bda82f48083e7a7d8428be77f4d94fe4a34f8b.

## Preserved-geometry isolation, 2026-11-05

Trial094154 retained237 original geometry cohorts with145 shared materials.
All24 films/592 packets and source/ownership checks closed successfully:
worker212.166s, supervisor225.282s, sampling8.906655s,
peak working set2638942208B/Job4932628480B, minimum free physical14595563520B.
Actual shader registry114→455. Independent closed audit
bcafd085a76bc0af1e8cafa0bf61938f75ab95d7061a4e9c0c7178d28d19cbc4.

Direct comparison094825 still FAILED strict quality, but independent decoding
confirmed all592 color alpha/coverage arrays are exact again. Core RGB changes
fell from752769 half components/max0.4140625 to560/max0.0009765625; core depth
maximum fell from73mm to1mm. Keeping the original geometry cohorts removed the
large observed regression; the underlying native-sharing cause is not proven.
Final RGB2338 changed bytes/max12 and mask276/max61 remain, with exact final
alpha/shadows/extents. These remain a blocking depth-boundary failure, not a
quality pass. Audit0def21494cfcdc19de93b9de54930e7930963b525a2399c4b4b568af1393778f.

The next tiny CPU-only control observes a context-scope concern: final pooled
transforms use a bare current-view-layer update, whereas facing and actual
rendering explicitly select the owned Scene. Actual context identity and its
causal effect have not been measured. No normalization fix is applied yet.

## Scoped evaluation verified, 2026-11-05

The asset-free100249 CPU control closed in3.063s at149069824B working set /
155459584B Job peak, with17023037440B free physical minimum. A bare update of
the factory layer did not evaluate the three owned objects; selecting their
Scene/layer evaluated all three, and repeating it was stable. Source/factory/
context/ownership cleanup passed; audit29022b2a81419fdd2ea5b034a5dcc0f09798a64f647349b0e177c76636ebc750.

Correctionaa2b62 scopes the final pooled update to its owned Scene/layer and
restores the caller context.47 focused controls and independent47 controls pass,
including old-path RED/current-path GREEN. Actual actor repeat111300 then
closed successfully within the same caps:179.515s supervisor,
2351357952B working set/4439154688B Job peak, minimum free physical14523162624B.
Recorded effective IDs match the owned Scene/layer and before/after caller IDs
match. All passive matrix metadata is stable across both renders, eliminating
the previously observed first-render transition. Small raw Aid differences
(max2.0980835e-5m) remain; this still does not prove an intrinsic renderer cause.
Audit3d94307f299c9b770342bbf5f7a29f54eee63dd537ec732b9839d0ee97ab7d5e.

Its first launch101526 had refused before Blender on storage. Transparent NTFS
compression subsequently reclaimed236294144 allocated bytes from150 completed
generated text logs, preserving every SHA, length, path, fileID, link count and
mtime. No models, sprites, recipes or current inputs were deleted. Four bounded
file-maintenance jobs used CPU1/BelowNormal and at most35127296B Job memory;
independent4820-check audit85c0a1976e84fba0ad0a8d96295c4776549acb0538341afaa5477da58412c302.
The C:200GiB reserve stayed unchanged. Full-bank storage and45-minute timing are
still unqualified; cleanup headroom permits only the small staged controls.

## Tiny split-depth GPU qualification, 2026-11-05

Source6f5977c1 adds a diagnostic-only five-job32x32 stock OptiX64 fixture.
Nine focused controls and nine independent controls passed after correcting
initial evaluation ordering and inherited device metadata. The Root launcher
passed26 source/mock checks and an actual active-HOLD refusal in0.168s.

Actual run115746 completed in5.793448s, peak working set486903808B /
whole Job2398248960B, minimum free physical16289300480B. All five jobs executed
64samples; allocated numeric output245760B. Ownership, factory/Main/context,
stock registry, device restoration, source pins and Job/PID closure passed.
Independent retained-array checks verified all five NPZ archives and34payloads.
Constant repeats were bit identical. Gradient Aid changed at395values by at
most9.536743e-6; split high/low, weight/count/range fields and reconstructed
float64 means were bit identical. The bad-range job rejected all484covered
pixels and retained540zero-coverage pixels. The recorded native log prefix
matched exactly;209bytes of later OptiX close messages explain its longer
post-exit file. One allocator-block warning remains recorded.

This qualifies conditional arithmetic on the synthetic fixture, not actor
depth, old CLY identity, final sprite quality or a production codec change.
Independent audit89a08f661e77ac3bd89bf10c45479ea5ef02d749248cb144c3afa0f4608e5d63.
The full export remains held. Current representative native sampling8.906655s
alone exceeds the1.795213s total phase allowance for1504phases in45minutes.
Prepared quarter/half state scheduling is a bounded cost experiment; its
potential full-actor gain is unmeasured and no5x improvement is established.

## Matched scheduling baseline and safe refusal, 2026-11-05

Current-source quarter-state baseline121134 completed all24films/592colors,
145materials/237geometry cohorts,64samples/2x and all six canonical guards.
Independent audit0c6c6300a6f01efe926eddfe550f738814d6d47dfa1aeeff420444dd430896af
verified packet/HDR contents, contexts, source pins, ownership and process closure.
Supervisor225.489474s; worker212.392329s; six guards143.076973s;
native sampling9.174599s; peak working set2648911872B/Job4954984448B;
minimum free physical14147903488B. Actual path-state capacity491520 and final
shader count453 were observed. This is a cost baseline, not final quality.

The matched half-state controller passed15 focused controls and independent
source review. The same phase's conservative disk forecast was corrected from
384MiB to256MiB using its96MiB worker output census, bounded transients and
explicit supervisor/temp/cache allowances; the previous same-scope output was
60.81MiB. The C:200GiB reserve, output limits and all resource caps stayed fixed.

Attempt121842 then refused before Blender or a Job was created: C: had
214804066304B free against215016800256B required, a212733952B shortfall.
There is no half-state timing or speed result. The active hold is restored.
Preserve root/HALF_STORAGE_REFUSAL.json and do not treat a source-reviewed
controller as a completed experiment. Further work is source-only or separately
admitted byte-preserving maintenance of owned completed diagnostic data.

Storage follow-up measured the known OptiX cache at21757952 allocated bytes;
native logs report20.2MiB data at both open and close for this and two earlier
phases. It does not explain the remaining roughly240MB volume decrease beyond
retained output. Other allocations remain unattributed, so the256MiB estimate
is source-reviewed but not empirically validated. Evidence:
_work/cataphract-fast-export-20261102/phase_half_source/STORAGE_DELTA_FOLLOWUP.json.
Five owned closed HDR archives total only119869440 allocated bytes, insufficient
to cover the refusal even with complete reclaim. No compression or deletion
was performed. A reviewed fingerprint-only cost mode could reduce persistence,
but its176MiB estimate also exceeds current reserve headroom; it remains a design.

## Actor precision diagnostic source checkpoint

Commitcb59fef099badc5a3dc662af122c818dbe1ccd0c adds a default-OFF
`--split-aov-stock` mode to the existing repeat diagnostic, an owned
`ActorSplitAOVScope`, and the exact named capability consumer. Original Z/PBR
links, direct seven-channel readback, CLY encoding, geometry, samples and quality
gates remain unchanged. The mode requires explicit `splitAOVStock: true`, an
exact helper SHA and the existing closed capability proof before actor work.
No native authority was released.

Independent review and52 focused controls pass; the same52 pass from the normal
FAST location in1.340s on CPU1/BelowNormal. Review caught an unadmitted-Scene
rollback update; three causal regressions fail on the preserved candidate and
pass after exact owned Scene/tree/view/pass preflight was added. All six source
hashes and the active hold stayed unchanged during verification. Root also
exercised the actual published opt-in entrypoint: active-HOLD refusal in0.201s,
before output creation or native imports.

Source qualification:
_work/cataphract-fast-export-20261102/actor_split_source/SOURCE_QUALIFICATION.json,
SHA1c70b1496ab38e8e2516149938a3efaea58eec1d26d31813ee5c5e2e489b5bf1.
This is source/pure-test qualification only. Native actor EXRs, writer bounds,
RAM fit, repeated precision and final sprite quality remain unverified. Nothing
was installed. The full1504-phase/all-cosmetic45-minute target remains OPEN.

## Commit-helper resource hygiene

Source audit found that tools/git/rowcommit.py used mkdtemp without cleanup.
Commitfef98df94b30dc21759594d757f2e7c88483e8ec replaces that lifetime with a
TemporaryDirectory scope, preserving the Git transaction statements. Three
real-Git regressions fail on the preserved baseline and pass independently on
the correction: success, missing-anchor SystemExit and commit-tree failure.
Foreign staged/working bytes and failure-state HEAD/index are preserved. Its
own source commit also verified the private temporary directory was empty after
exit. Parent environment settings were unchanged.

This real helper defect is separate from the current free-space attribution.
The exact recent sandbox TEMP no longer exists on the host. Persisted user TEMP
contains12 old indexes totaling51212288 allocated bytes, insufficient for the
benchmark shortfall; no historical index was deleted or classified as completed
without proof. The storage delta remains unattributed and native work held.

## Author storage-policy change, 2026-11-05

The author replaced the C:200GiB reserve with100GiB. Root instructions, shared
maintenance policy/readme and maintained export checks now use100GiB plus
conservative peak allocation; other drives retain20GiB. Four focused policy
controls passed, including99/100/101GiB/fractional boundaries and other drives.
The actual shared FreeSpace check passed with212064628736B free, a100GiB
reserve and0.5GiB estimated output. No cleanup occurred.

The independent desktop-memory policy remains unchanged. A fresh full-host
sample reported7.26GiB available physical memory and returned memory-reserve;
no heavy process was launched. Historical receipts/frozen recipes retain their
original policy evidence. Auditable shared-code diff and policy receipt:
docs/storage-policy/20261105-100gib/receipt.json.
## Real adaptive control qualification, 2026-11-05

The old admission rule required the whole resident allowance plus an8GiB
reserve before launch. The new source policy admits incremental bounded growth,
requests cooperative exit below4GiB available physical/commit headroom, and
restarts only after global headroom reaches5.5GiB with projected post-growth
headroom at least4.25GiB stable for2seconds. Critical2GiB, STOP, stale telemetry
and watchdog failures cancel the owned Job. Waiting happens after process/Job
closure, with no renderer or buffer held. Existing legacy roles retain their
old policy until the new production role is separately verified.

A real128MiB-capped CPU control allocated only20MiB, checkpointed chunk1,
received a controlled logical pause, unwound and exited0. Parent verified Job
closure before minting its checkpoint proof. A fresh session inherited chunk1
and completed chunks2-3 without repeating it. Both Jobs closed; maximum measured
worker working set was45,293,568B and queue waiting totaled4.0149652s.
Independent audit passed86 checks with no errors. No artificial RAM pressure
was created; actual minimum free physical RAM was13,963,468,800B. Low-memory
trajectories are pure-test coverage, not a claim that this run had low RAM.

Evidence: _work/cataphract-fast-export-20261102/adaptive_safety_20261105T161129Z
Closed audit SHA256:005b702f00eb7cdb7fe9d400dd4a7dd6172e2037ef31498a268105e5dca660fa.

This proves the control mechanism only. Actual Blender action export, strict
sprite quality, the full17-action/1504-phase/all-cosmetic45-minute target and
installation remain OPEN. Next connect one durable complete phase to the same
policy with immutable parent-closed progress and authenticated native streams.
No original asset, animation, quality gate, installed game or ordinary app changed.

## First real action launch, 2026-11-05: dependency and partial-start failure

Run adaptive_export_20261105T165930Z used committed source360ff35f and the real
lance_walk actor. The worker exited1 after102.011s before any phase or GPU film
was credited. The owned Job closed, outer input hashes were unchanged and the
queue refused automatic retry/credit. Its maximum parent working set was
2,580,111,360B; whole-Job peak commit2,710,147,072B; minimum available physical
RAM12,047,159,296B. Desktop applications were not closed or controlled.

Primary failure is reproduced dependency drift: the frozen path now runs
Python3.12.14/Pillow13.0.0/NumPy2.3.5, while the native shadow quality contract
requires Pillow12.3.0. Native DLL/source verification itself passed. Restore a
project-owned compatible dependency route and check it before constructing the
actor; do not weaken the version gate or mutate the shared managed runtime.

The same real partial-start path exposed two source defects: cleanup reads
numeric snapshot attributes that do not exist before the first snapshot, and
final executed-helper equality misclassifies legitimate committed imports when
shadow construction fails before the after-construction witness. Both require
causal regression fixes preserving real source-byte checks and cleanup proof.

The active HOLD is restored. Preserved source/controller/launch/END/stderr and
SUPERVISION evidence remains under the run directory. This is a failed launch,
not a pause/resume, quality, throughput or installation qualification. The full
17-action1504-phase/all-cosmetic45-minute objective remains OPEN.

## Metadata-enabled bounded export, 2026-11-05 18:37 UTC

Run adaptive_export_20261105T183754Z used source ea14a282d5f4971b154da7c52ccd22637b20e4c2, metadata and direct native-pass readback, quarter Cycles state scheduling, unchanged 64 samples/2x, and the 5.25 GiB OS Job cap. It stopped after 130.023 seconds under adaptive-critical: critical-pressure-or-job-cap. Two films finished; no encoded packets or complete phases were credited. Maximum working set was 3422179328 bytes; minimum available physical memory was 10233712640 bytes. The triggering observation charged historical PeakJobMemoryUsed=5637492736 against cap=5637144576, a 348160-byte excess. Free host commit was 31642001408 bytes. This was not a host physical/commit shortage. Whether the peak also represents a current allocation constraint remains under investigation.

OUTCOME confirms process/Job closure and unchanged frozen inputs. Active HOLD was restored, preserving the released authority and raw evidence. Documented class13 JobMemory is a notification-time snapshot when its violation flag is present, so it is not accepted as a general current-use counter. Current exact-Job private accounting and forecast semantics are being qualified with tiny controlled allocation/release tests; no new actor run or hard-cap increase is authorized by this note. Full quality, full export and under45 minutes remain unverified.
## Qualified current-use correction and resident source, 2026-11-05

The documented current private-memory sampler enumerates exact owned Job members, validates identity/membership bookends and bounds queries to16 members/.5s. Its sequential sum is explicitly not an atomic kernel Job charge. A real fixed128MiB/CPU1 control allocated and freed20MiB: current private12562432→33579008→12562432 bytes, historical peak remained33579008. Exit0, actual Job closure, all observed PIDs absent, source/HOLD/environment unchanged; closed audit21b9c7489c52c556f80b91ffea035af853c58ee8ba3415647f4ddf94bead13b0. Class13 values with violation flags0 are not accepted as a documented current API.

Supervisor142a18a uses the qualified current estimate, retains historical peak separately and preserves normal exit races without assigning sample credit. Own and independent92 controls pass with exact sources, including all85 former supervisor controls. Peer2c6a8687. Root actual maintained policy/sampler29 controls pass. Queuecaa45ee7 treats3GiB as an admission estimate and uses full measured resident reload needs; reloadcommit is explicitly the configured5.25GiB NEW allocation forecast, not a clipped or reinterpreted historical peak. Physical/commit pressure, hard OS cap and lifecycle/source gates are unchanged.

Resident worker9693e6a0 and explicit typed window/closed-proof capabilityd6f84a14 are source qualified and defaultOFF. Real packet/writer tests preserve bytes across resident versus separate phase runs; only actual parent-closed END/streams/source/cleanup can credit progress. Four Root maintained-path checks pass. The current supervisor/queue still activate onephase only. These results are not actual actor fit, quality or under45-minute evidence.
## GPU admission audit and scheduling source, 2026-11-05

The cd5 export was refused before actor startup because the separate GPUutil<=15 predicate failed; freeVRAM was8614–9134MiB. NVIDIA readings25percent/465MHz/P5/49W and two Windowsengine readings0.62percent do not establish GPU saturation. Source audit dd583900 found15 was an uncalibrated early idle heuristic. No renderer or native Job started. Active HOLD was restored.

Optional child-only D3DKMT GPU scheduling is now source qualified: exact authority/helper bytes, GPU-scoped Blender role, below-normal1 set/readback beforeSTART and repeated live readback. DefaultOFF/ON selection is immutable within the session. Own93/default85+new8 and independent8 controls pass. CPU-only held-child test observed2→1, parent unchanged2→2, exit0 and Job closure. Its immediate PID-object check failed and remains historical; separate CLOSEDfe75 confirms later absence. This is API support evidence, not CUDA/OptiX scheduling-effect or desktop-latency verification.

The existing tiny OptiX worker now optionally reads process priority1 after actual render and before cleanup, with helper source/authority bookends. Default code/fixtures remain unchanged. Own/peer28 controls pass. Next run only this bounded4GiB/1.25GiB/45s/CPU2 asset-free control under fresh full-host admission. Actor export, full quality, throughput and installation remain unverified.
## Foreground GPU workload blocks runtime control, 2026-11-05

Wrapper25c for source8413543cdc was launched with fixed-I-B/nooptimization and exact externally pinnedHOLD. It refused at GPU preflight before a run directory, native Job or Blender process was created. The original assertion did not print its sample; a follow-up query reported2585MiB freeVRAM/96percent utilization, and the GPU process inventory included Spider-Man.exe. The existing native marker stayed CLOSED. No app was closed and no GPU priority was changed by this refused control.

Active HOLD was restored; actual OptiX after-context proof and the actual exporter remain pending GPU availability. CPU-only source qualifications remain valid. Neither the full export nor the45-minute target is complete.
## Standard GPU control and resident source, 2026-11-05

DefaultOFF OptiX control035301 completed six original64sample jobs in7.9544313s. Peak working set484659200B, Jobpeak2402377728B, minimum physicalheadroom12169809920B. All cleanup/preferences/source bookends pass; both PIDs absent. Independent30check audit5851910c6cb1d3521819d31641fa1ee603df1c7c947711be166b2056a8ddb356 and retained15array/6NPZ reread pass. Synthetic stock/direct Combined maximum delta7.153e-7; scalar fields exact. This is not actor-quality or throughput evidence.

Resident activation sup10e/capd391/workercbbb/queuedb321 is source-qualified; actual windows2→1 may run within immutable ceiling2. Root actual maintained21 controls pass using the frozen shadow Python; a preserved Python313-only test failure correctly enforced that interpreter contract. Phase0 QA now supports separate firstclosed0→1 and latest resumed1→3 proofs under ceiling2, without rerendering phase0 or loosening pixel gates. Root actual maintained14 QA controls pass; no native bank/C# comparison has run yet.
## Owned-child membership transition, 2026-11-05

Actual resident attempt042517 failed after5.811s: current-private census membership changed. START had been issued, but no phase/packet/provisional credit occurred; GPUmonitor had no errors and observed minimum9796MiB free. Jobclosed/cleanup[]/outerinputsunchanged; all5recordedPIDsabsent. Independent472check CLOSEDa5c28ecd47503752d129bea6d1318929e76206e3997ee49f4c84e53cec3408ef. The failed census did not retain its before/afterPIDlists, so which child changed is unknown.

The sampler now discards an unstable reading and permits atmost3freshcompletecensuses withinoneunchanged.5s budget. Rootidentity/live/exactJob is rechecked; onlybookendchurn or error87 for a provenvanishednonroot is retriable. Invalidaccess/identity/counters stayfatal; no historicalpeak fallback or partialcharge. Old7/new9 tests pass independently. This correction does not establish actorquality or runtimefit; retry the same bounded qualifier.
