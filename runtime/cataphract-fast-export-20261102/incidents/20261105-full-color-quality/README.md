# CAT-EXPORT-QUALITY-01: full-color compositor gate failed

Status: OPEN, diagnostic failure; no installation or author live rejection.
The under45-minute export goal remains open. Original art, animation approvals,
installed one-appearance assets and the unchanged historical C# comparator are
preserved. Performance promotion and heavy rendering are held pending causal
quality investigation; bounded source/read-only diagnostics may continue.

The author requires a fresh unit with all animations and cosmetic variants in
under45minutes, preserving quality and normal desktop function. Native color
qualification requires exact raw alpha/origins, exact final alpha/team masks/
extents/projected shadows, and final RGB difference at most1byte. No gate is
being relaxed to obtain a performance result.

## Preserved failed path

- Ordinary phase source401b5f35e05ed7805d43d3fd801ec1d82dd58891,
  worker4de66b9be04d6273dd105da9901b4bc5ead546aedbdc42adb2f6da50842dff2e,
  `_work/cataphract-fast-export-20261102/actor_phase_20261105T045009Z`.
- All24 original films/592 fresh colors, 64samples/2x; no exact-material opt-in.
  Phase source, owner, input and resource audits passed. This does not establish
  final compositor quality.
- CPU QA source523abc3bcea351594c9a21a1a8eb0a39ac3e660f,
  `_work/cataphract-fast-export-20261102/composition_quality_20261105T050628Z`.
  Frozen recipe f9d8a6ca42e74fac82d7731b2518321d440700c90de3ab3422c43a52ce23e732
  binds592 fresh colors/48 reused reference shadows, all13248 compositions.
- Unchanged Comparator.dll SHA6d64b96ecfd58b6e46ba0ecb18df580b78fa0f1a57a76d3048f403351949c562;
  the report records its historical production source hashes.

The comparator returns1 and records failed quality. Raw alpha/origin/extent
changes0; raw team changes1; covered depth changes7450, max0.001001358m.
Final color changes2745bytes/max12; mask changes276bytes/max61. Final alpha,
extent and shadow changes0.11999/13248 compositions are bit-exact. Earlier
11-color subset success was limited coverage; it did not cover this failure.

Resource and teardown gates passed: wholeJob351174656B under512MiB, no resource
stop, errors or cleanup failures, child exited1 and Job closed. Root source/
input bookends unchanged; freeze CLOSED. The earlier HOLD074066b6 is retained
in `_work/cataphract-fast-export-20261102/full_color_quality_failure_20261105`.
Current HOLD blocks heavy work. No game log/installation was overwritten.

## Investigation and acceptance

Facts above are separate from cause, which is UNKNOWN. Locate the one raw-team
pixel and per-part RGB/depth differences, bind final mask/color failures to
actual production composition and audit all640 provider mappings. Do not infer
that depth quantization, shader retention, direct readback or the material-reuse
candidate caused the failure. The candidate has never rendered.

Preserve failed receipts, logs, recipes, input hashes and source before any
correction. Reproduce the causal case with a bounded test of the existing
production algorithm; record baseline RED, minimal correction, same-case GREEN
and independent review. Corrected rendering needs a separately reviewed finite
authority and resource admission. Keep all quality gates and original source
approvals. Only a corrected full-domain C# pass can qualify the color phase;
fresh shadows, full animation bank, native install/launch and author live
acceptance remain later separate gates.

## Bounded causal findings, 2026-11-05

Independent packet and historical-production-code audits reproduce the largest
RGB12/mask61 change using only a horse depth-code change from29276 to29277mm,
with the old color, alpha, team and all other depths held fixed. Ten covered
core/horse order flips at three final pixels in facing5 account for all276
changed mask bytes. This establishes the composition mechanism; the upstream
source of those depth differences is still unknown. The sole raw-team change,
shield12/facing3, contributes zero final-mask changes in its24 actual uses.

Both old and new render paths used the same byte-identical native packet encoder,
including float64 millimeter rounding. An alternative float32 rounding diagnostic
does not recover the reference and introduces additional changes. The exact pinned
Blender FileOutput path preserves scalar float data rather than applying RGB
luminance weights. Neither finding identifies the upstream cause. Original packing,
all640 provider bindings, comparator binary and recipe were independently verified.

Evidence remains under `_work/cataphract-fast-export-20261102`: failed closed audit
e3bb2347e9554e3067d5b005470497681237b7aad8bc1980116008545fe38e86;
packet-diff6877c363248124f81c3bab7f28fca1998c7b829d5ea5948e0c97dba088be32d7;
depth-order e2b9badbe502f4b5149d154a938a6903186e4c13dea897ec80a482e52f998517.

The next separately admitted experiment compares direct native passes against
actual stock EXRs from the SAME render, then repeats original films8 and20.
Four renders only, with the existing64samples/2x,5.25GiB whole-Job cap,
3GiB resident forecast, two CPU threads,300s deadline and desktop reserves.
Its default-OFF compositor mode must first qualify the actual public stock flag;
missing or non-boolean behavior refuses before heavy inputs or GPU setup.
Source and peer review precede exact worker authority. Diagnostic completion
does not qualify color quality, a performance candidate, a bank or an install.

The actual capability-first attempt at061137UTC safely refused the missing
stock Python class attribute before actor loading, device selection or rendering.
Source1a78641d6f61882b0663ad3130e8772be26cd000; supervisor5.18877s,
peak worker working set176177152B/whole Job193609728B, minimum free physical
17672024064B. No watchdog stop, cleanup errors or changed Root pins; owned Job
closed, exit1 and native freeze CLOSED. Evidence:
`_work/cataphract-fast-export-20261102/transport_control_20261105T061137Z`;
preservation manifest and prior authority are under `paired_transport_source`.

This is a capability-query defect in the diagnostic, not another pixel result.
Pinned bpy_rna.cc shows that absent optional registration properties preserve
the native registration preset, without creating Python class attributes.
An actual public RNA observation and tiny native registration/FileOutput control
are required before correcting that query. Class absence is not evidence that
postprocessing is disabled. Current HOLD is active again; no render occurred.

The asset-free CPU fixture063101 observed an actual owned engine instance's
RNA flag as booleanTrue for the omitted declaration. It then stopped before
rendering because its RLayers node lacked the custom scalar socket. All owned
IDs/classes, source/context and stock registry were restored; Job closed with
exit1 in2.28427s, peak working set149237760B/Job155213824B. Its manifest, logs,
receipt and prior authority are preserved under `render_postprocess_source`.
This partial observation does not qualify all three cases or transport.

Pinned node_composite_image.cc explains the fixture defect: a new RLayers node
initially references the context Scene; its pass query must target the owned
Scene/view layer after node creation. A narrow explicit binding and reordered
pass query, plus guarded release of that owned reference at cleanup, is being
tested against the failed fixture. No actor, shader, quality threshold or
production renderer behavior is changed by this fixture correction.

The identity diagnostic064751 then isolated a separate fixture assumption:
looking up the same node returns a distinct Python wrapper. The native node
pointer and all other eight ownership/tree/Scene/view checks matched. Only
that named-node comparison was corrected to require the current nonzero native
pointer to match both the held node and its allocation pin.

Corrected source5f5b28cc7b5acbbcd6256bb813da5d7fd8b3083c completed065434:
all three4x4 CPU controls passed. Omitted andTrue declarations gave live RNA
True and exact FLOAT32/V/ZIP EXR pixels; False gave live RNAFalse and no output.
All owned IDs/classes, source/context and stock registration restored. Worker
0.187s, supervisor2.51169s, peak working set151203840B/Job155975680B,
minimum free physical17605939200B. Root pins unchanged, exit0, Job closed.
Native shutdown reported3 allocator blocks/0.004005MB; this remains disclosed,
with no claim of zero native allocator leakage. Both processes were absent.

Independent closed audit228ee1b9d6b3442fd5b5c955a32aa4a046448e122926af0b1efe014a06879e7a
binds the exact receipt/supervision/START/source and both decoded EXR payloads.
It qualifies generic registration and live instance RNA only; the stock Cycles
instance was not observed. Diagnostic-only consumption of this closed evidence
is being added. The full592-color quality failure and under45-minute goal stay open.

The corrected diagnostic072104 closed successfully. All direct/stock fields
matched bit-for-bit within each of four actual renders; restaged repeats still
changed depth codes. Its independent closed audit82e1b00662ee0f5db7642e605be3f3a08ae58b81369e200fcc7dfbc64399514f
exonerates the tested readback conversion, without proving an intrinsic renderer
cause. A two-job, one-staging control is the next bounded diagnostic. Quality
gates, original references, completed assets and the installation remain intact.

The first one-staging attempt083604 stopped after one native render: its passive
metadata witness changed from1268749 to1268807 serialized bytes. Population
counts were identical, but only hashes/counts had been retained, so the changed
field cannot be recovered. This diagnostic failure proves neither rendering
nondeterminism nor a geometry change. Preserve its original receipt and logs.
All six canonical checks and owned cleanup completed; supervisor175.830s,
peak working set2345594880B/Job4430696448B, minimum free physical14927634432B.
The narrow diagnostic correction records bounded actual metadata differences
and treats them as observations; it leaves the production quality guards intact.

The exact-material candidate084640 passed resource/source closure and produced
592 packets, but its direct ordinary-versus-optimized comparison090029 failed
640 pairs/13248 compositions: raw alpha820, depth12032/max0.073m, final RGB
7464707 bytes/max91, alpha91527, mask145458/max71; shadows/extents exact.
This is a separate, larger regression than the ordinary historical-reference
failure. The comparison mapping and material/cohort aliasing paths are being
audited independently. Cause remains unknown; the candidate is rejected and
the HOLD is active. Original receipts, tool/input hashes, logs and packet
payloads are preserved. No installation, reference rewrite or tolerance change.

Independent raw audit a8dfc8c536ff3e4ff147abc33aa5f6debca137d47e8163041677c131c4a62b99
verified actual provider file identities and reproduced every raw count, ruling
out comparison routing. Core packets contain all820 alpha changes and the73mm
maximum depth difference; horse/shield differences are much smaller. The depth
maximum does not itself establish a73mm geometry movement.

Two independent metadata audits also ruled out the proposed coordinate alias:
170 logical meshes have170 distinct native data identities, and all49 merged
geometry buckets stay within one logical source with identical coordinate/UV
recipes and zero explicit object-coordinate attributes. This does not establish
that native mesh sharing is pixel-equivalent. The next default-off control keeps
all237 original geometry cohorts while sharing145 materials, isolating the two
changes that the rejected candidate combined. Missing socket/link flags remain
a bounded observation proposal; no record or source-material change was made.

The094154/094825 factor isolation retained237 original geometry cohorts while
sharing145 materials. Independent raw decoding e5832e4d26cc2e05a74e7a987279608da39760bda8b43b6cd67ce79b12a29bfe
confirmed alpha/coverage exact across all592 colors and removal of the large
core discrepancy. Maximum core depth difference is now1mm, not73mm. This
supports retaining original native geometry identities; it does not prove the
underlying native-sharing defect or qualify the whole exporter. Strict final
quality still fails RGB2338/max12 and mask276/max61; alpha/shadows/extents exact.
All failed outputs and both source variants remain preserved.
## First closed phase0 and complete pixel comparison, 2026-11-06

Actor source7214172c18b23c223d485aae103e5274a5d38079, run
`_work/cataphract-fast-export-20261102/adaptive_export_20261106T073555Z`,
now has a genuine closed0-to1 checkpoint. The complete2,151-tree inventory,
packed image bytes, original node bindings, source, readback, pool cleanup,
ACK, process exit and Job retirement pass. All640 compressed records authenticate;
parent proof SHA256f3980ecdac0eb8e76ba735a7bf7ed25041025bb4678912893c4a6cfb77e3cfb9.
Independent CLOSED audit7b04170137b1454ba73b87a7c42e4e495e45174bb3d75b233da856aea16f8c2c.
The prior2,000-tree refusal was an incomplete census, not evidence of151deleted trees.
The second attempt stopped on an exited-child memory-sampler identity race;
no additional phase was credited. Its source-qualified ordering correction
remains separate from rendering quality.

Actual CPU comparison `_work/cataphract-fast-export-20261102/composition_quality_20261106T074612Z`
ran all640 packet pairs and13,248 production compositions under a512MiB Job.
QA source dfe70b162df0f78f82e40175a31a8bc89c76760c is separate from the actor producer;
all source/tool/provider bookends and teardown pass. Quality FAIL remains:
175 raw origin/extent pairs,138,809 raw alpha values and173,560 raw team values
change; zero final compositions are exact,1,932 have changed extents, and the
maximum final RGB/mask differences are255. All48 projected-shadow packets and
final shadows are exact. Nothing was installed and no quality gate was relaxed.

Independent metadata checks confirm both banks use the identical frozen recipe,
action/frame0 and correct80-by8 source slots; all1,280 staged packet pins match.
A separate256MiB/CPU1 read-only inspector completed in1.823seconds, peak32,178,176bytes,
with unchanged sources/HOLD and actual Job closure. Its aligned one-pair-at-a-time
analysis finds no integer shift or flip explanation. Coverage changes are about0.52%;
opaque color/team differences remain. Shield20 (Chi Rho transparent paint over a
team-colored board) has a systematic face5 opaque team increase of0.13048 and
roughly0.0907 scene-linear RGB increase. This is not explained by silhouette alone.
Raw pass Weight/Team and transparency/material evaluation require a controlled test.
Evidence is `_work/cataphract-fast-export-20261102/phase0_failure_source/`.

Concrete input differences remain to isolate: original24 fixed-group1536-wide films
versus75 globally packed1024-wide films, current owned engine/readback, coordinate
matrix RNA roundtrips and active metadata getter deferral. Pinned Blender source
05377985c527e36f04c241610e7332b7828e0cdf proves all sampler families use pixel x/y;
fixed seed and64samples alone do not establish equal samples after repacking.
This does not establish the observed cause or equivalent visual quality.
A same-film stock/direct/stock control with unchanged geometry and raw AOV witnesses
is being prepared; it requires its own exact source/resource authority.

Installed ActionClock/source/IL audit finds all1,504 planned phases statically
reachable. The retained103-phase reference has103 distinct complete/color/shadow
encoded fingerprints; neither finding permits dropping frames or poses.
The full17-action export,45-minute goal, installation, launch and author acceptance
remain OPEN. Original assets, approvals and installed first-test art are preserved.

## Same-film causal controls, 2026-11-06

The quality issue remains OPEN. No new bank or game installation is accepted.
The first closed phase0 and its failed640-pair/13,248-composition comparison remain unchanged.

The actual100002 control dispatched stock A, direct B and stock A2 on the same current8-context film. Across166,912 pixels, raw TEAM and WEIGHT are bit-identical in all three; maximum RGB drift8.34465e-7 also occurs between stock repeats. The retained-target CPU comparison completed in0.319s under256MiB/CPU1/BelowNormal: stock A versus the073555 candidate has exact header, coverage, alpha and team, while all three retain the large discrepancy against the frozen reference. Direct mode and preceding20-plan history are unnecessary to produce this case. This does not prove whole-bank equivalence or complete evaluated-input identity.

The102444 fixedRed-family control actually exercised24 fallback calls on9ImageIDs and6cache keys, restored the method, completed3renders and reported verified zero-owner source/model cleanup. Its team mean0.4059934256 is unchanged. The original getter bypass for this selected family is unnecessary for the gain; ScopedImageBuffers remains active, so full original-constructor restoration is not established. PeakJob5356634112B, minimum free physical6500552704B, duration196.749s; no resource guard tripped. Process exit1 came AFTER the complete numeric report from an invalid natural-completion pressure ACK. The committed6abce3288f correction preserves the existing protocol: natural/no-request sends noACK; requested cleanup retains checkpointNoneACK. ActualPressureGate/Supervisor tests and independent peer passed; native confirmation remains pending.

Evidence: `_work/cataphract-fast-export-20261102/phase0_failure_source/SAMEFILM_RETAINED_INTERPRETATION.json` SHA937e9b1be79aa770025635cef461d7c738fa8e148d88ecd4818c77698c9d3645; closed100002/102444 directories; current canonical51-test receipt under root. The image-cache witness selector incorrectly matched a node name against image.name, leaving its target arrays empty; no full cache-state claim is made.

Next isolated candidates remain inactive: retain decoded buffers for only the same bounded image family; or reproduce original per-context depth offsets without changing current XY packing. The original target offset is2100 versus current200. Exact old atlas placement is not recoverable from tight CLY headers; no guessed original-raster reconstruction is authorized. Full17-action1504-phase quality, under45minutes, installation and silent game launch remain pending.
## Original depth offsets and film layout, 2026-11-06

The111025 offset-only control retained current XY placement but restored the original
case depth offsets. All three renders completed with verified cleanup, exit and Job
closure. The target normalized opaque team mean changed from0.4059934256 to0.2755125178.
This establishes the offset treatment as a cause of the large discrepancy, without
isolating world-coordinate precision, instance/AOV or transparent-path mechanisms.
Against the frozen target, opaque RGB mean absolute error fell from about0.0917
to0.0181. The remaining outline and alpha errors still failed equivalence.

The114630 control additionally replayed the original shelf algorithm at1536x326,
using current authoritative pose inputs and the same eight staged contexts. Three
actual stock/direct/stock renders completed; source pins, packed images and cleanup
passed, supervisor exit0, Job closed. A256MiB/CPU1 read-only comparison finished
in0.319s and retained the original comparison arithmetic. Against the frozen target,
header302,313,74,143, coverage and every alpha value are exact. Opaque RGB absolute
sum0.832092285 across3x7131values gives mean0.0000389; maximum0.018798828.
Only49 team values differ (sum0.534240723, maximum0.031494141). Thirteen depth
codes differ by1mm; none differs by more than1mm. These are target observations,
not a full-bank quality pass. Original XY was reconstructed, not independently
recorded; the22 omitted contexts can still affect secondary rays.

The114630 resource audit records195.993s, whole-Job peak5405196288bytes within
6GiB, parent working-set peak3394150400bytes, and minimum free physical
6102417408bytes. The3GiB resident forecast was exceeded; the next larger-group
candidate needs an explicit forecast and separate source/resource review.
The natural-completion ACK correction and retained-exited-member sampler both
worked on this run. A separate tiny Windows probe also qualified the sampler's
stable retained-exited-member path without dropping its nonzero private bytes.

Evidence: actor_same_film_20261106T114630Z/RESOURCE_CLOSED_AUDIT.json
SHA5da411c53c7367fca46f5ec1a8c5a577b84cd1a9ba1e90c3eb2671e8032a4f6c;
phase0_failure_source/SAMEFILM_ORIGINAL_LAYOUT_RETAINED_COMPARISON.json
SHAfcf61a5c0b719ac480daccaf7f99846aa045bb34e664ac45dc8303b8f2c75f89.
HOLD is active before the next scoped source review. Full17-action quality,
under45minutes, installation and silent launch remain OPEN; no installed assets changed.
## Full original shield group and GPU entry recovery, 2026-11-06

Run122028 staged all30 original third-group contexts but stopped before its
first render at the inherited one-query GPU predicate. Cleanup, source pins,
process exit and Job closure passed. The child did not preserve the failing
sample; its exact trigger remains unknown. Parent free VRAM never fell below
10004MiB. A separate native observation with no Blender worker measured6,16,6
percent utilization over three seconds with10063,10069,10069MiB free. The
middle reading reproduces transient rejection by the existing15percent limit.

Source0e13114e67d2f5bfb01484d7bcb0d0a44ff53f2d preserves the default15percent,
8192MiB and3second query contract. The fixed full30 worker can wait at most20s,
with1Hz queries,1s query timeout, RAM/STOP checks before and after queries and
during waiting sleeps of at most0.25s, and two
passing readings after a recoverable defer. Invalid data, failed queries and
executable changes remain fatal. New and affected canonical controls total148
PASS; the independent focused10-control gate passed. The earlier failed run
and all historical receipts remain unchanged.

Run125029 then completed stock/direct/stock on the complete original30-case,
facing5 group, original unsorted depth offsets and1536x326 raster. Supervisor
exit0, unchanged source pins, empty cleanup errors and zero remaining owned
resources establish actual closure. It took209.236s, peaked at5752877056bytes
whole-Job commit (5.358GiB of6GiB) and3638321152bytes working set (3.388GiB
within the4GiB forecast). Minimum available physical RAM was5748133888bytes
(5.353GiB). GPU entry passed its first query at8percent and10025MiB free;
recovery waiting therefore remains tested through fake boundaries, rather
than claimed as exercised by this native run.

The256MiB retained-packet comparison completed in0.329s. Against the frozen
shield20/facing5 target, all three outputs have exact header302,313,74,143,
exact coverage and exact alpha. Only three team values differ, versus49 with
eight participants. StockA opaque RGB mean absolute difference is1.73465e-6,
maximum0.005615234; team maximum0.008056641. Six depth codes differ by1mm and
none by more. The other two arms have the same three team differences.
Stock/direct raw drift is no larger than stock/stock drift. These are target
observations, not a full640-packet or final-composition quality pass. Whether
the remaining raw pixels are visible after composition is unverified.

The pure original24-film planner and optional stream policy are independently
source-approved but remain inactive. A fresh complete phase and the unchanged
640-pair/13248-composition comparison are next, followed by warm timing. No
full17-action export, under45-minute result, installation or game launch is
credited. The held bank and current installed art remain unchanged.

Evidence: actor_same_film_20261106T125029Z/RESOURCE_CLOSED_AUDIT.json SHA
595cb02b62d8a606958bbe697f9a33c84b147ad0f4d80521275edf00b7d0c781;
phase0_failure_source/SAMEFILM_FULL30_RETAINED_COMPARISON.json SHA
387c66e8e0e8bcc3b0c3c1b43ac843d57b117de3e4bd247228f92f5222e48ef3.
Frozen geometry source audit2f56a2b6 confirms both exporters use local copied
meshes with full facing/translation matrices. No vertex-bake correction is
justified by the remaining target differences.

## Complete original-film phase and full comparison, 2026-11-06

The original-mode film bound initially stopped run134034 before staging or
rendering. Sourcec48d5bfb9bd798c1de399234cdd68d1b83a09394 raises only complete
original films and their direct reader to2Mi pixels, retaining the default
and individual-view1Mi limits, original8Mi packing,64SPP/2x and resource caps.
All275 affected canonical checks pass. No image quality is inferred from them.

Run141522 completed one phase0 with24 original films and592 color/48 shadow
packets. Worker supervision took222.515s; phase work took54.937s. Peak working
set was4102877184bytes and minimum free RAM4690042880bytes. Sampled current
Job-member private usage reached6404685824bytes,37.8MB below the6GiB cap.
The separate historical Job peak6448652288bytes exceeds its configured limit
by6201344bytes; it is recorded separately rather than treated as an atomic
current charge or proof of a limit violation. Sources, cleanup and owned Job
closure pass. CLOSED_AUDIT.json SHA
ff367de0b9068e9b2b74737572f3712a056be4b9cb1585a10ebf54de1eeae00e.

The unchanged production comparator actually tested all640 pairs and13248
compositions in run143005. It FAILED:1 raw origin/extent change,1301 alpha
and1221 team values differ;12625 covered depths differ with maximum0.10000038m.
Final output has177813 changed alpha bytes,272715 mask bytes, maximum RGB
difference216 and maximum mask difference62. All48 shadows remain exact.
This substantially improves the earlier75-film packing but does not pass the
quality contract. No revised tolerance, quality claim or installation follows.

The CPU run closed in52.427s with309673984bytes peak Job charge, exact source
bookends and empty cleanup errors. Its first admission was deferred by the
legacy8GiB-plus512MiB floor; it ran after physical headroom naturally recovered.
The scoped CPU guard still needs correction for ordinary available memory.

Evidence under composition_quality_20261106T143005Z/numeric:
COMPARISON.json SHA6e48f644395adda3e4162e00d630378d8de36ee0b0c8ead919d3d1a96cb2333e;
COMPOSITION_QUALITY.json SHAbeb84316cd75d8fdd2d995c3b9be194c06f786260c16f3fa60788221bd799d07.
HOLD is active. Per-packet attribution precedes another correction. Full action
coverage,45-minute delivery, installation and silent game verification remain open.

## Post-update snapshot correction, 2026-11-06

Source5aa01 restores the frozen float32 depth multiplication only for original
facing-group mode, including the actual queued encoder; ordinary float64 rounding
remains unchanged.53 affected checks pass. Native144728 and fullQA150350 closed,
but the original1301 alpha differences persisted. This was a real codec mismatch,
not the principal edge defect. A repeated pooled render has exact bounds,
coverage and alpha, with RGB mean difference1.79947e-8; the earlier edge defect
is systematic rather than ordinary repeat variation.

The frozen snapshot publishes clone transforms after dependency-graph evaluation.
The maintained staged snapshot published them immediately after assignment.
Source3cc1f071d1b90dfde361e46e34c2f1b15ee6a1a7 assigns all clones, refreshes the
owned view layer once, then applies the existing total geometry/ownership guards
and publishes the evaluated matrices/points.85 affected canonical checks and15
independent controls pass. This retains batched source evaluation and changes
neither samples, shaders, packing nor animation source.

Native152108 completed in208.777s, phase50.156s. Peak working set4111577088bytes;
minimum free RAM4913029120bytes. Process, owned Job, sources and cleanup close.
Full unchanged QA152802 tests640 pairs and13248 compositions: all592 color
origins/extents and alpha are now EXACT.12395 compositions are byte-identical;
only913 color bytes and30 mask bytes differ, with zero final alpha changes.
RGB mean difference2.08086e-8 is near the measured repeated-render range.
However, maximum final RGB16 and mask62 still fail the strict gates.7158 depths
differ by at most1mm. No tolerance is changed and quality is not promoted.

The sole raw team difference is shield12/facing6 at native pixel297,301:
half0x2e02 becomes0x2e03, with identical RGB, alpha1 and29361mm depth. Its
contribution to the final30 mask differences is not yet established. Selected
earlier actual C# tap experiments demonstrate that depth substitution did not
explain those selected cases; they are not evidence about every current pixel.

The fixed512MiB CPU QA policy now actually runs with6.25GiB fresh admission
headroom stable2s and4GiB cancellation reserve. Expensive Git source checks run
before that wait; each cached use still authenticates current bytes. Existing
supervisor, producer-proof and default8GiB policy files remain unchanged. No
native pressure/cancellation or user desktop responsiveness guarantee is inferred.

Evidence: current_pooled_repeat_source/POOLED_REPEAT_SUMMARY.json SHA
c7d710b26dd160498c72e12190cc93242f2021a502bda43b55d17ad126bb5718;
composition_quality_20261106T152802Z/numeric/COMPARISON.json SHA
d63d7d6c53b18c6f276e8f38030afd795b32aa0612bd27e5b5e81b7785a2b844;
post_dg_quality_failure_source/SOLE_TEAM_POINT.json SHA
2a03e666bbdca1fca1425565a741f3de556b55144ae1026afce045ab9202a491.
HOLD remains active. The group-major scheduling and constructor-timing candidates
are separate, inactive source work. Full-unit speed, installation and launch
remain unqualified.

## 2026-11-06 matched repeat and measured setup costs — OPEN

Native163824 repeated the post-DG/F32 producer with the rendering calculations
unchanged. It completed and closed in225.547s; phase53.719s, constructor62.593s,
peak working set4119498752bytes and minimum available RAM6127153152bytes.
The earlier162636 attempt yielded for memory, released its resources and earned
zero phase credit. Neither attempt installed assets or launched the game.

The optional constructor profile attributes64.188s of preparation: SHA256
23.155s, JSON serialization7.602s, evaluated mesh reads7.149s and library loading
6.589s exclusive time. These are measured cold preparation costs. They are not
per-warm-phase costs or proof of model-polygon cost. Saved-counter analysis does
not establish an owned0.5GiB release; final source guards contribute only94.3MiB
above the successful run's earlier working-set peak. Current-private Job usage
comes within5025792bytes of the6GiB limit, so raising GPU concurrency is not
qualified.

QA164442 retains zero origin/extent, alpha and shadow changes, but fails the
unchanged gates:7115 depth codes differ by at most1mm,1178 final RGB bytes differ
(maximum16) and24 mask bytes differ(maximum62). The previous152802 full C# cause
scan shows that its30 mask changes disappear when only the decoded candidate
depths are diagnostically replaced by reference depths. Replacing its sole TEAM
half-ULP changes no output byte. These substitutions are causal diagnostics,
not valid exports or quality passes. A proposed1mm stable depth-order rule was
rejected because it changed4098 historical reference mask bytes.

The independent stored-field repeat compares152802/RIGHT with164442/RIGHT,
both post-DG/F32 exports:7091 depth codes change by1mm, five TEAM half values
change, all coverage/alpha/extents and48 shadows stay exact. Unchanged production
C# composition of those two runs changes567/13248 compositions,687 RGB bytes
(maximum3) and six mask bytes(maximum52), with zero alpha changes. Thus the
current producer itself is not byte-repeatable at every depth tie. This does
not establish that all differences from the historical reference are noise;
strict quality remains open and no gate has been relaxed.

Source9503da1202 publishes only original-mode setup changes: traverse the same
24 complete films by group to reduce binding transitions23→2, and retain the
exact owned draw set between films. All failures still hide every owned object
and light before cleanup acknowledgement.82 focused canonical tests pass in a
128MiB Job(maximum90157056bytes). The canonical fixtures now use owned `_work`
spools and stable fake RNA identities. The actual speed/quality qualification is
pending; these changes do not skip films or alter shaders/samples/codec.

Evidence under `_work/cataphract-fast-export-20261102`:
`constructor_profile_analysis_162636/ANALYSIS.json` SHA0452807e4dda25f2a82fb49cac9d44c10a75439b595d82e2906347913ed559e9;
`memory_profile_162636_source/MEMORY_FINDINGS.json` SHAa699c6b069551cd7b83f7890b1e60baf1f689b919ad62258eb6a04399ea6d8c2;
`post_dg_rhs_repeat_164442_source/PER_PAIR.json` SHAaf47fa798635b7f51ca43bde88a2cb1139ff0945af12d2ff6ab5780abb74967b;
`post_dg_rhs_composition_repeat_164442_source/SUMMARY.json` SHAea1dc0ef157ebbd4d913f68aafe2feb452cf9c9101f356f084d523005b61dcbc;
`root/ORIGINAL_SETUP_SOURCE_PUBLICATION.json` records all committed source/test hashes.
Fresh17-action/1504-phase export under45minutes, installation and installed-game
launch remain unverified. No completed art or user application was removed.

### Setup qualification170012 and later resource refusal

Source9503 completed and closed: phase33.812s versus matched16382453.719s
(37.1% reduction); worker198.520s versus225.547s. Pool setup falls9.452→1.683s,
render/direct fields23.640→17.719s. Native64-sample timing changes only
9.491→9.075s, so the improvement does not establish the required full-unit speed.
Peak working set3982249984bytes; minimum available RAM6413361152bytes.

Full unchanged QA170803 checks640pairs/13248compositions: raw origins/alpha,
final alpha and shadows stay exact;24 mask bytes still differ(maximum62),
972RGBbytes differ(maximum16),7279depth codes differ by at most1mm. The previous
strict quality issue remains OPEN. Comparison SHA
4996d3b4f8c4b801b2514cd9c99d1e51519411c9e0c6707cdba9eb2111a26394.

After every render/QA process and Job had closed, whole-host headroom fell to
approximately1.7GiB physical/1.4GiB commit. The subsequent128MiB test guardians
refused before Job/child creation. No thresholds were lowered, applications
closed, or further native tests started. Detailed local process evidence remains
under ignored `root/MEMORY_CRITICAL_20261106.json`. Source-only streaming-file
hash and exact-snapshot controls are prepared but their corrected tests remain
pending admitted capacity. HOLD remains active; nothing new is installed.
