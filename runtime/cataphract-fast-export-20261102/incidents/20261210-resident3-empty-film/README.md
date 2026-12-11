# Third walking frame lost raster coverage

2026-12-10. Cataphract full-variant export remains open under U-CAT-05. The
installed Cataphract build is still the single-appearance test with both weapons.

## Failed native attempt

The exact independent resident3 role ran source
`d50758ee502b7f876ae52a696a47d3c6c1bbe0b0`, using the approved `lance_walk`
frames 0–2 as source and a fresh isolated bank. It produced provisional frames 0
and 1 in 41.875 and 30.578 seconds. Each used 24 films for its 592 appearance
views and emitted 48 shadow packets. The construction profile took 70.531
seconds. The worker recorded 55 render and finish calls, with film 55 returning
direct fields for a 1536×1034 extent. The first omitted packet on the preserved
frame 2 spool was `core_lamellar_steel`, facing 6, in the 14-context core/horse
film. All 84 preceding records were checked against the exact catalog order,
extents and packet digests. Seven concurrent encoder failures report empty
coverage. The original packet for the first omitted component contains
24,150 pixels with positive alpha.

The worker exited 1 and failed the window. Supervision took 252.304 seconds
and closed its Job, with no cleanup errors or watchdog trip. Root closed its
owned Job and restored the restrictive HOLD to its exact prior SHA
`099d19840ebb5b6b6cd23980d218a231be1462db90b318dcc9773573b0b55381`.
The failure was raised by raster coverage validation. Reported peak inner Job
commit was 6,465,196,032 bytes and the minimum available host physical memory
was 9,055,911,936 bytes. These figures do not establish why coverage went
missing.

The exact attempt is retained at
`_work/cataphract-fast-export-20261102/ordinary_resident3_20261210_1`.

| Evidence | SHA-256 |
| --- | --- |
| Worker END | `d018c797fab221ad1be4d52298f5706b08745b0884331c466aecccef644b1371b` |
| Worker stderr | `b0656d102667b8e7f0161a0113b4ac12db39b5437d41edb8c1ae08df5086b661` |
| Failed phase 2 spool | `98e0965815472861420ece4b6561f9bbc8608791cdd5df4b9b6fd0a24583de55` |
| First omitted packet audit | `f9a99a5381eb9acddffda031c3236e81b8dc1d60ae67e8c3fa0d2d2133ed9273` |
| Outer owner result | `b4b8d6f85d0ac2bdad2542d559a60ff9fe20a2b7994eea096952b01af21048d4` |
| Root exact HOLD restoration | `70acc06a5f6e7bb8339436f97b26308eb72b41eaffa1560d3cebc750a5baa180` |

The audit is under `_work/cataphract-resident3-20261210`. The file-only
comparison oracle in the sibling framework project
`.local/autonomous-20261130/cpu-runs/cat-resident3-phase2-reference-20261210-1`
authenticated all 640 original same-frame packets, 27,639,017 encoded bytes.
The oracle SHA is `6fe9d5e9ba8db5c7bbae304c238d14ea03974cc21974702dc92cae99471163eb`.
No packets from the failed run receive closed-bank or installation credit.

## Correction and next test

The field reader now names the first unusable native PBR2x tile before sending
it to the packet encoder. Its report contains source frame, case and facing,
film and crop extents, full-film alpha peak, tile AOV weight peak and transport.
The shared encoder continues to reject empty components. The actual Python
field path with a native render API double proved that the old reader accepts
the blank tile. The regression then passed through the revised field boundary.
All 42 pool and 18 packet pipeline checks passed. That is failure containment
and diagnosis. It does not restore pixels.

The next native check should use the newly isolated frame 2, facing 6 core/horse
film, and record full-film and per-tile coverage. Use the same frozen case order,
camera, seed, 64 samples, meshes, physics and packing. Compare direct passes
against the original stock-render EXR path. Establish fresh direct coverage
first, then test a retained pose transition only if needed. A fresh direct pass
with complete coverage would narrow the failure to resident state or its warm
history. A repeatable direct-only loss would narrow it to direct transport or
its render-engine route. Loss in both routes would require comparing staged
viewport/render draw sets and their projected bounds with the untouched
original. Each check needs a fresh separately reviewed scope and positive
retirement. Preserve all prior data, strict depth/TEAM comparisons, approved
animations and in-game acceptance requirements.

The [affected-film observer](../../phase2_coverage.py) selects the existing
1536×1034 original-layout film, observes Combined alpha plus weight, depth
numerator and TEAM before cropping or normalization, and keeps detached counts
and checksums for all 14 contexts. It has explicit stock and current capture
adapters. Three offline tests passed field discrimination, extent rejection
and selection of the existing plan.

## Fresh native controls

Both independently reviewed arms completed on `9b26e14cf4`, retired their
owned processes and restored the exact original HOLD. The stock EXR render
and the fresh direct readback each returned 282,958 positive-alpha pixels
across the film. They matched per-tile coverage counts across all 14 contexts
and had bit-identical alpha, raw TEAM and weight in every tile. The target
`core_lamellar_steel` had 24,150 positive-alpha pixels in both arms, matching
the retained reference's count. Raw depth numerator hashes matched in four
tiles and differed in ten. This was a float field comparison. It grants no
encoded depth, overlap/compositor or full-frame quality credit.

| Film | GPU sampling | Supervised wall | Exact closed receipt SHA-256 |
| --- | ---: | ---: | --- |
| Stock EXR | 0.693 s | 172.459 s | `b8bb7e0d150433ac3dceab5738a7e22b95bd0c0d1b1c6d945ad2d7a686d00a3d` |
| Fresh direct | 0.663 s | 197.827 s | `fae64b1cfa4b07bf25007b706291298619689f6fcc97f2359757ae6ea649062a` |

Exact matched report `bd279a0368a3af3bc607929fbf16f6e1c19061631a6e1c2d5c8031d16906d825`
and control receipts are under `_work/cataphract-resident3-20261210`. These
results narrow the loss to the resident render sequence or another difference
between that sequence and the fresh control. A warm control should preserve
the native source frame progression while distinguishing pose transition,
prior film history and the protected input policy. Compare the same raw field
observations before promoting any session-reset or capture reuse correction.
The model and approved animations were preserved.

## Retained packet and compositor checks

The 84 completed color packets before the failed film decoded successfully.
All crop bounds and alpha matched their exact original counterparts. The
84 pairs differed at 641 RGB half words and 4,382 depth words, all within
1 mm. All stored TEAM words matched. The original C# compositor compared
13,248 appearances with those 84 actual packets substituted into the
original source frame. The other 556 color and shadow packets stayed
identical in both inputs. Final masks, alpha, shadows and bounds matched
throughout, with a maximum difference of one RGB byte. This qualifies the
observed prefix in that comparison. It leaves the missing film, the rest
of the frame and the all-appearance bank open.

The read-only packet audit is `FAILED_PREFIX_FIELDS.json`, SHA-256
`161febea05d4b24c1c5c2d9084940c8f845b7d5671670bcbf1951e5579a3c335`,
under `_work/cataphract-warm-prefix-20261210`. The bounded comparator run is
under the sibling framework's `.local/autonomous-20261130/cpu-runs/` at
`cat-failed-prefix-composition-20261210-3`. Its summary SHA-256 is
`9b0e0ea6a4dc18d3802772f78445d44d3990834c62e1a339df0b7be1f4dc7b47`.
Its owned Job closed in 56.985 seconds at 321,024,000 bytes of peak commit.
Two earlier local harness attempts are retained. The first failed isolated
module discovery and the second hit its process cap while importing
unnecessary Python dependencies. The passing runner uses only the
standard library for input preparation and the same committed C# binary.

## Warm prefix admission and throughput

Source `295e582df3df41fb60a6ee5d268b4c59652f0f99` fixes the scope to
11 films with both native pose transitions. On frames 0 and 1 it renders
the original facing-6 core/horse film and the original final 30-context
film. On frame 2 it renders original core/horse facings 0 through 6.
It keeps one action owner and directly observes the exact last film before
encoding. This samples a subset of the failed history. Passing it would
qualify the selected transitions and prefix while leaving the longer
history to be tested.

The 178-source file readiness and exact independent review passed.
Review `9f2da61116831e6ef5b136af41e3d107025d2eda2fef75a221fcd28a972cd065`
binds proposal `3c7872a78c7411c6c7109179b15a272407e7735ea6e86fc27d11d9ed345e8f9b`.
The first launch attempt stopped at the 11.75 GiB physical RAM admission
check. No Blender process started, no token or materialization was created
and the restrictive HOLD SHA and both CLOSED stage markers verified.
The attempt log SHA is
`b44e5f071f02973f1f09b97e0dbaa475f9dd54f1eab07f9c26f2ea15bf7cae80`.
The ten-minute headroom watch from 08:18 UTC never reached the same existing
startup floor. The next eligible launch at 09:05 UTC used the proposal once.
Blender PID 27696 (creation FILETIME 134413671279800888) sampled frame 0's
facing-6 core film and the final facing-7 group in 0.733 and 0.237 seconds.
The first render began about 129 seconds after the actor started. The two
calls took 7.734 and 1.953 seconds in the renderer and readback path. The
outer guard cancelled after 149.765 seconds because the Windows Job member
list failed to stabilize within three observations. It recorded incomplete
lists and two raced process opens. Frame 2 was never reached.

Root failure evidence SHA-256 is
`df1b9ebb31e20736db73cc43d58ed92932531fe92fe4bb5f351283efa138d9fa`.
All 58 held identities have terminal proof under cancellation, and 222
already retired identities have separate saved proof. The ordinary closure
check refused the incomplete census. Following independent review, a
restrictive-only recovery restored the prior exact HOLD bytes under the
shared lock. Receipt SHA-256 is
`32edb491a5bee916bff3841fc8da08cc38934b2ccf5aeda273f3f5e474f7dc4b`.
The stage initially remained `INTERRUPTED_CLOSURE_PENDING`. A separate
independent review established that all five named owners were absent under
four fresh census pairs, linked the saved terminal and Job-close proof,
and retired only the coordination slot with the original HOLD still active.
Receipt `bb0295d3aa40492d27661a9d928ef0aaa7fc34d20adbf70e8ed3abde8303567c`
preserves the interrupted marker byte for byte and retains
`closureVerified:false` for the failed run. Preserve the original logs
and use no further native authority from this attempt.

The census candidate keeps all three attempts, adds a 10 ms pause only
between discarded observations, and checks the same watchdog before the
next observation. It still requires a complete list with bound process
identities and leaves the final-empty check strict. The controlled replay
using a captured incomplete Win32 list failed before the change and passed
after it. All 22 census tests passed and an independent source review
confirmed that no new observation grants credit.

## Closed 11-film retry

The reviewed successor ran source `9908595d9a` at 09:34 UTC. Blender
PID 29732, creation FILETIME 134413688839960138, completed all 11 films
and both pose transitions. Actual sampling took 6.192 seconds. The
ordinary owner took 221.297 seconds from start to closure. Root completed
with a verified empty Job and restored the exact original HOLD. It saw
one exited-open race and zero incomplete lists. This run demonstrates a
closed path with the updated code. It does not show which startup change
contributed most or that the 10 ms wait cures every race.

An independent readback of the full native log and detached fields
confirmed bit-identical alpha, TEAM and weight across all 14 tiles against
the fresh direct control. The original affected tile had 24,150 covered
pixels in both, and 7,931 positive TEAM pixels. The float depth numerator
matched in four tiles and differed in ten. The diagnostic had no packet
encoder output for the complete frame, so there is no new production
quality or bank credit. The shorter history did not reproduce the blank.
That leaves the omitted 44 render calls, encoder/stream stages and their
interactions to test before choosing a production correction.

The closed report is `PHASE2_WARM_CLOSED.json` under
`_work/cataphract-warm-prefix-retry-20261210`, SHA-256
`8f0273f0a0e2c5fdd81d9733e982567d6ae40607f4954527f0ec8ff70c2bb164`.
The Root receipt begins `ffc88a947559` and verified restore begins
`a5bc8c332670`. The second one-use diagnostic is consumed.

## Exact renderer history

Source `d5c861d8ce` and the independent proposal `0f75df1e` bind all
24, 24 and 7 original films through the affected tile. The original
film dimensions are pinned to the two authenticated intermediate
receipts and the first seven frame-2 layouts. Source readiness closed
on all 178 files using the same resource bounds. This isolates the
omitted film history from packet encoding and shadow dispatch. The
reader compares the native result to both the fresh direct control and
the 11-film retry.

The reviewed run closed on 2026-12-10 with Blender PID 22416,
creation FILETIME 134413696625860929. All 55 native render and finish
events replayed from the retained log. GPU sampling took 20.928 seconds
and the owner took 264.117 seconds through closure. Target coverage was
24,150 pixels, matching both controls. Across all 14 tiles, alpha, TEAM
and weight match both controls bit for bit. Float depth matches four
tiles and differs in ten. The restrictive HOLD was restored byte for
byte, and the original failed output remains archived.

The full 55-film order alone did not reproduce the missing coverage.
Prioritize differences that remain in the failed production path,
including shadow dispatch, streaming, phase publication and their
interactions. Trace those stages against the saved actual receipts and
check the first differing observable. Use original decoded packets and
the compositor for equivalent output checks. This run publishes no
packet, bank, or installation credit.

The production ordering rules out frame-2 shadow dispatch as a direct
trigger. Each phase streams every color film before that phase's first
shadow call. Only frames 0 and 1 ran the shadow stage. Within the stream,
the maintained queue copies each scoped raw array into owned immutable
bytes before the encoder runs. The 11- and 55-film diagnostic paths crop
with the real render method and discard the resulting arrays. The next
test should bind each observed raster and planned tile to its raw alpha
peak and positive-pixel count at the crop, callback and queue admission
boundaries. This can tell whether an empty raster precedes any encoder
work or a mismatch first appears during handoff. The earlier rejection
message came from the encoder and did not preserve that preceding
observation.

The detached native call-55 receipts match extent 1536×1034, constructor
generation 14, 158 constructors, one render and one finish call, top-down
float32 layout and 44,470,272 bytes. They both report no callback errors.
An outer handle is process-local. Neither receipt proves reuse of the
inner session or pixel identity. The checked structural matches let the
next production capture focus on the first changed field and concurrent
handoff.

The exact readback report is
`_work/cataphract-film-history-20261210/PHASE2_FILM_HISTORY_CLOSED.json`,
SHA-256 `e77a642af0fa4eee1863a8c94106fe06f3d007fb39ef5a4f51100875529d2442`.
Root receipt starts `664a9b9fca84` and HOLD restoration receipt starts
`9c69a9448084`. The 55-film one-use proposal is consumed.

The native path has 24 render calls per approved source frame. The two
completed walking frames in the failed window spent 8.503 and 8.685 seconds
in GPU sampling, 24.252 and 20.342 seconds in render and readback, and
41.875 and 30.578 seconds end to end. Those are two samples from one action.
The constructor took a separate 70.531 seconds. Its hashing calls took
25.852 seconds of profiled Python self time. Optimizing the constructor can
help short runs. The complete export needs fewer repeated render operations
as well to approach the author's under-15-minute expectation.

A read-only audit checked 149,120 retained packets across all 80 streams
and 233 existing frames, including the completed mace walk and the partial
lance walk and mace rest. None of those frames had identical complete
encoded contents. Exact cached bank bytes are worth preserving. Simple
whole-frame deduplication on these saved outputs would save zero frames.
The audited receipt is `BANK_REUSE_AUDIT.json`, SHA-256
`e2d0eb3af934999abc6ab0eb6975165b6cf54fb233e5ab15c796423e237de2b6`.
That leaves 1,271 of 1,504 source frames. Fifteen minutes would permit
0.708 seconds per remaining frame for the entire pipeline before fixed
costs. The updated workers batch one execution manifest and one frozen
source check into four Git processes, down from 43. Three alternating
read-only comparisons on real source bytes measured median 2.199 seconds
before and 0.231 seconds after. The input receipt fields matched exactly.
Focused tests also verify rejection of a changed worktree file. The render
schedule, texture transfers and pose preparation still need separate measured
improvements to reach that target. The CPU comparison does not measure
end-to-end export speed or clear the native stage.

An additional read-only pass over the 55-film native log linked the two
complete provisional frames to their exact 24-call production receipts.
The first eight calls prepare 112 core and horse views per frame. They
accounted for 4.602 and 4.732 seconds of sampling, 2.790 and 2.676 seconds
of scene synchronization, and 14.609 and 10.732 seconds of Blender call
wall time. The other 16 calls produced 480 shield views and took 9.643
and 9.610 seconds of Blender call wall time. The sampling and synchronization
values sit inside call wall time. Removing every shield film would leave
the core and horse work alone above 0.708 seconds per frame. Faster
startup and shield reuse alone cannot reach fifteen minutes on this path.
This evidence points to material/film workload and native synchronization.
The profile does not support simplifying approved model geometry by itself.
The measured source reads and the separate prior compact-scene evidence
give us bounded baselines for testing ways to reduce that work.
The full variant install remains pending.

## Production handoff measurement

Source `f605d1827c` records the original phase-2, facing-6 film before
cropping, checks native alpha against the normalized callback and checks
RGBA, depth and TEAM against the immutable encoder input. The record
identifies every blank native tile and the first changed handoff when
present. It saves counts, origins and digests for fourteen tiles. It keeps
the existing coverage rejection and reports a successful phase spool
separately from owner closure and packet quality. Render settings, source
art and approved animation data are the same.

All 99 focused checks passed. The isolated CPU readiness job authenticated
107 exact sources and closed in 1.985 seconds. Its result SHA-256 starts
`5bfdc42c50fa`. The independently reviewed native binding
`09afec74ae65` and wrapper `3800384a5e78` are under
`_work/cataphract-production-handoff-20261210`. Use that exact package
only while all four output leaves are fresh and the existing resource
and ownership checks pass. An expired preflight watch consumes no run.
The previously run 11- and 55-film diagnostic bindings are consumed.

The old frozen `mace_walk` logs record a median of 121.10 seconds across
128 completed source frames. The two retained faster `lance_walk` samples
took 30.58 and 41.88 seconds including encoding and phase publication.
They are measurements of two different workloads, so they do not establish
a general speedup. Applying the current 24-call schedule to the 1,271
remaining frames would mean 30,504 Blender submissions and 752,432 color
component views. At the measured 8.50–8.69 seconds of sampling per walking
frame, sampling alone would be about three hours if those two samples
were representative of everything left. That extrapolation excludes
startup, synchronization, encoding, validation and installation.

The earlier window spent another 42.09 seconds on four image inventory
checks, each hashing 968,121,356 packed bytes. Consolidation would need to
preserve each protection boundary. A read-only benchmark on the approved
241,560,399-byte walk scene found median full SHA-256 reads of 0.214,
0.177 and 0.191 seconds with 64 KiB, 256 KiB and 1 MiB blocks. All nine
hashes matched. The result `c7d016137411` is preserved. Those measurements
do not justify spending a new native run on a read-buffer change.

The large time reduction has to come from fewer render submissions or
less rendering work per submission while maintaining complete coverage
and decoded depth and TEAM fidelity. Earlier blanket recoloring and
one-times-resolution controls failed measured quality checks. Continue
from actual component or scene timing and compare any narrower change
against original packets and the production compositor.

### December 10 native retry

The first two watches expired at physical-memory admission. The third
passed the existing gates with 11.83 GiB available and no competing
renderer or game. The exact reviewed attempt ran as Blender PID 32276,
creation FILETIME 134413724794221204. The original action's frame 0
completed rendering and provisional packet publication in 44.360 seconds.
After 26 completed render samplesets, Blender began writing the next
film's render result in frame 1. The native allocator logged
`Calloc returns null: len=4773888 in Depth, total 2661406628`, then Blender
reported an access violation and exited 11 before Python's frame-2 observer.
The first omitted phase-2 tile from the older incident remains unresolved.

The inner Job cap was 6,442,450,944 bytes. Its observed historical peak
was 6,456,950,784 and the supervisor's maximum observed sum of current
member-private allocations was 6,441,549,824. Minimum host physical
headroom was 8,682,156,032 bytes and host commit headroom was
30,023,274,496 bytes. These show a local allocation failure near the
worker's Job limit with substantial system headroom. The exact kernel
charge when the allocation failed was unavailable. The terminal exit
was native and no watchdog stop was recorded.

The scoped Job closed in 160.993 seconds and Root positively verified
retirement and restored the exact restrictive HOLD. All failed output
remains at
`_work/cataphract-fast-export-20261102/ordinary_production_handoff_20261210`.
The reference bank and installation were not written.

| Evidence | SHA-256 |
| --- | --- |
| Native stderr | `5e1901e1f298da49a39bec8e0502cdc8936bee491c9f6a6b4630bebe13d63681` |
| Native crash report | `a880fab56039476db36af6a12aaf5a96f61e3e8b62e51dcf90f1809d965e8f53` |
| Supervisor samples | `fec384d154f65b4e8441db240849b7ace87a15971e0a725328d4214f11557d7f` |
| Provisional frame 0 | `a1047c85de8bf17b78f663093fea538a62ea51faedd3380a192aea304aa6482e` |
| Root result | `ab49aa2dc33399f12a0121603b79e67b2140291ede895ae38965318eb47fdd10` |
| HOLD restoration | `5a99308cb9de29b58cb28b2ebf31441d9da5615c41070537659d14c1ef13f67a` |
| Closed independent readback | `e3d6a3d82ecff184f4e73dcd8c3ba0ac262c9bbd20227b89437721c68fa1ac41` |

The failed allocation named the built-in Depth render pass. The production
packet uses sampled camera depth `CAT_NATIVE_Z` divided by
`CAT_NATIVE_WEIGHT` and reads `CAT_NATIVE_TEAM` and Combined. The pooled
path removes the built-in Depth compositor output slot but leaves the
view-layer pass enabled. This is a concrete place to test memory
reduction. The native allocation could occur at another pass if headroom
remains too tight. First prove that direct pass capture can omit just
built-in Depth with all four consumed passes bit-identical and the scene
flags and compositor links restored. Preserve the original renderer,
camera, geometry, timing, actual depth and TEAM gates and resource caps.
Measure the whole-path memory effect before a new reviewed production
scope. The consumed binding cannot be reused.

### Native factory control

The first factory attempt stopped before rendering because Blender's
one-thread CLI setting overrode the manager's two-thread RNA check.
Its stderr `c6d357d3ce4f` and verified close `ed358003f1f1` are preserved.
The corrected fixture admits one thread only for the direct CPU control.
The production manager still defaults to two. All 121 focused checks
passed, including existing action scope, restoration and work-envelope tests.

Source `427fc9c0e3` ran three actual 12×12 CPU Cycles renders in an owned
factory scene. Built-in Depth was present, absent and present in the
actual result. Combined, sampled camera depth, TEAM and weight matched
bit for bit across all three runs, including 22 occupied pixels. Blender
exited zero. The measured peak Job commit was 327,995,392 bytes under
the existing 512 MiB cap. The launcher closed in 2.932 seconds and
restored the exact original HOLD. Field result `5c2621b5d163` and owner
outcome `835ceca72193` are in the `builtin_depth_api_20261210T104644Z`
run and its Root control leaf.

The next test must exercise the actual sprite compositor's original
Depth socket and stock restore boundary, which the factory scene lacks.
Qualify the candidate with a fresh matched Cataphract film, exact packet
comparison and memory measurements. The factory result supplies no
production quality, memory-savings or installation credit.

### Original compositor route control

The December 10 factory test on `362e6453da` rendered its baseline
and failed the compositor signature before the second render. Blender
had disabled the built-in Depth pass while its compositor output was
still connected. The receipt identifies the route guard and does not
identify the failed link. The failed stderr `49da4fc65713` and closed
outcome `253d48a9e8dc` remain in `builtin_depth_api_20261210T105014Z`
and its Root control leaf.

The December 11 factory test on `4f85d13b88` temporarily disconnected
only the built-in Depth output link, kept its slot and checked the four
used routes before and after each render. It verified the original
routes after re-enabling Depth and reconnecting the output. Actual
Depth presence was yes, no, yes. All four float32 fields were
bit-identical across all three renders. The bounded owner closed in
5.027 seconds and restored the exact restrictive HOLD. Evidence
`98a9f8204ad6` and `b1ea065d669f` is in
`builtin_depth_api_20261211T143827Z` and its Root control leaf.

A fresh production diagnostic on `4b5e3e6069` uses the same route
guard during the action, the original renderer and cap, and the same
phase-2 field observer. It selects the omission only for the exact
isolated three-frame bank, scratch and worker paths under the ordinary
resident owner. All 125 focused controls passed. The regular sandbox
could not read a required host input during the CPU readiness check.
The fresh bounded host read authenticated 107 sources, exited cleanly
and kept all inputs unchanged in receipt `cab366b544e0`. The factory
checks prove the reversible compositor setup. Real sprite memory,
both prior production failures and packet equivalence still require
the actual guarded run.

### Three-frame production result, December 11

The production run on `4b5e3e6069`, proposal `f497eb0aba99`, finished all
three provisional walking frames. Its renderer and owner closed cleanly in
249.525 seconds of worker supervision, and the exact restrictive HOLD was
restored. The formerly blank part had 24,150 covered pixels. All 14 traced
components matched isolated raw alpha, TEAM and weight. The callback and
queue preserved the traced fields. Ten raw depth tiles still differed.
Peak inner Job commit was 6,465,581,056 bytes, so this window supplies no
margin for a larger run. The two earlier native failures remain preserved.

| Source frame | Whole phase | Render and direct readback | Cycles synchronization | Path tracing | Films | Color views |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 0 | 34.438 s | 17.968 s | 7.086 s | 7.373 s | 24 | 592 |
| 1 | 27.906 s | 19.548 s | 7.560 s | 7.581 s | 24 | 592 |
| 2 | 28.516 s | 18.611 s | 5.998 s | 8.902 s | 24 | 592 |

Synchronization is Cycles session total minus its reported time without
synchronization. Synchronization and path tracing are inside the render
column. All 72 records of each kind came from the stopped worker's stderr
SHA-256 `5671741e52d630eed915582dfa6c9257126c392a7522ca50697a1a6188a3b3d7`.

Cold construction took 66.078 seconds, including 23.16 seconds in hashing,
8.18 seconds in world-mesh extraction and 7.48 seconds in JSON serialization.
Even removing cold construction entirely would leave about 19 seconds of
render and readback per measured frame. Completing 1,271 remaining source
frames in 15 minutes requires an average of 0.708 seconds per frame including
all processing. Measure a change in number of submissions or native work
per submission before offering a whole-run estimate.

The unchanged C# compositor rejected frame 2 against the frozen reference.
Across 640 packet pairs and 13,248 compositions, alpha, bounds and decoded
shadows matched exactly. There were 7,369 one-millimeter depth differences,
one raw TEAM word difference, 66 final mask byte differences and up to
seven final RGB byte levels of difference. The decoded overlap audit found
four changed depth words that can alter ordering and the single TEAM word.
These are locations for a file-only causal control. The frozen comparison
remains authoritative and a copied reference value cannot be used to
qualify the exporter.

Evidence is retained in `_work/cataphract-depth-omission-20261211`.

| Evidence | SHA-256 |
| --- | --- |
| Exact root/worker closure and coverage | `746796d77cb2b5b6c3d2d4f75941f2d11fc0c60ae4555ad857713ea397839b5f` |
| Failed actual packet comparison | `59b7d543cc9194f7170e7f02181e6fe326ea9ce116b48cffaecee2075295d0ba` |
| Decoded depth/TEAM location audit | `10f08dd7156e728bd87c8547a6745e1f7dd5e7285e23831bd716c35a54ad6194` |

The omission scope is consumed. The saved production bank and installed
single-appearance test were untouched. This is verified completion of a
short native worker window with failed packet quality. No full action
or installation credit follows.

### Five-word causal control

The untouched failed result is retained. On a fresh diagnostic copy,
restoring just the four order-sensitive depth words and one TEAM word from
the matching historical frame cleared all 66 mask differences. The same
C# comparator checked 640 packet pairs and 13,248 compositions. The maximum
RGB difference fell from seven to one, TEAM matched and 7,365 other depth
differences remained. This reproduces which stored fields caused the
failure. It supplies no values for frames without a frozen packet.

| Evidence | SHA-256 |
| --- | --- |
| Diagnostic changes and source pins | `092dbb7c3b92c6ee88c2bb39994947d788f6a1ab8ddfd515aab1f0c98f4567d9` |
| C# comparison of separate control packets | `a6a56a7fdf954242cc663e7224508cc7178b41aeea8e87276197405bf999c5eb` |

Depth and TEAM products must remain source-backed. Production source replay
has previously crossed both quantization boundaries. Check source-backed
sampling and overlap stability before modifying the packet encoder or
planner. The old global depth tie rule changed 4,098 masks and is excluded.

The saved-bank audit also counts exact compressed component matches.
Across all 233 retained frames it found no duplicate core or horse packet.
There was one duplicate shield packet and 1,602 duplicate shadow packets
across streams. Shadows are already produced separately from the 592 color
views. This rules out exact packet reuse as a substantial speedup for the
measured color workload. Constructor and render-submission improvements
need separate measurements against the original production path.

### Source-backed next tests

The checked-in actor split-depth diagnostic can test whether the existing
depth numerator changes during 64-sample accumulation. Verify an exact
current source and one affected film within the same resource limits
before admitting it. A synthetic fixture measured stable split outputs.
The actor diagnostic is still source-only and does not instrument TEAM.
If split reconstruction still changes across repeated identical samples,
inspect the producer's geometry-coordinate and sample-coverage fields
before moving the codec. A stable result must still reproduce the existing
packet/composition contract on real overlaps.

At the current film layout, cutting startup alone leaves more than
seven seconds of measured path tracing per source frame. The 30-context
reviewed cap also bounds how many full-size views one call can combine.
Existing evidence rejects exact color reuse, earlier coordinate repacking
and blanket recoloring as immediate production changes. The next throughput
work should reduce whole-scene submission or sampling work and compare a
bounded actual result, with construction hashing measured independently.
### Coverage reuse across appearances

A second file-only check tested 288 color-variant pairs on the same frame
in both the frozen and current arms. In each arm every pair differed in
bounds, alpha or depth. Copying one coverage/depth raster to the other
appearance would change the stored data, including for horse coats. Shader
recoloring alone cannot remove those renders under the current gates.
Receipt `SHARED_RASTER_AUDIT.json` SHA-256
`9cfb65d02a91794f879961dab9b206e06a8ca28ff89a0199aa8651e21b64aeaf`.

### Split-depth observer and original film width

The existing actor observer passed each complete row to a numeric analyzer
limited to 1,024 pixels. The earlier catalogue-repeat film was 1,024 pixels
wide. The original walking films are 1,536 pixels wide. Sending one of those
rows caused the analyzer to reject even valid synthetic input before it
evaluated the depth sums.

The actor observer now passes at most 1,024 pixels at a time, in raster
order. It retains the same mean digest on valid input and records the row
and horizontal span where a check fails. A test covers a boundary between
two depth values at column 1,024 and verifies the full-frame digest. A
second test places an invalid value at column 1,210 and verifies that the
second span is rejected. Both failed on the prior observer. The existing
arithmetic, coverage and out-of-range checks, depth and TEAM encoding,
runtime, and render limits are unchanged. This tests the numeric reader
using fake EXR inputs. It gives no native qualification or export credit.
