# Cataphract full-variant continuation — current entry point

Updated 2026-12-11. The objective remains all approved variants in game, with
approved animations unchanged. **The full-variant upgrade is not installed.**
Do not use the October continuation command or its historical PIDs as a resume
plan. The previous contents of this file remain available in Git history.

## Current installation and holds

Read-only disk inspection on 2026-12-08 found CataphractTest **0.1.1.12**,
DLL SHA-256 `3db60705f6b74104320b58e47ae18efa2c21141f15004557e503fcb653fc3d86`.
Its description is still one approved appearance with both saved weapons;
`art` and `art_dds` exist. This inspection did not launch the game or certify
current behavior. It supersedes the old fa8/0.1.0 installation assumption.

`runtime/cataphract-fast-export-20261102/RESOURCE_SAFETY_HOLD.json` is ACTIVE,
SHA-256 `099d19840ebb5b6b6cd23980d218a231be1462db90b318dcc9773573b0b55381`.
Read its current bytes and linked incident before work. Heavy rendering/export
is blocked; free RAM alone does not release it. Source/file-only preparation
may continue. Preserve the original banks, source scenes, physics, fists,
materials, poses and action timing. Do not restart the old bulk renderer,
change the HOLD, raise resource limits, or activate another heartbeat here.

## Latest retained-bank check

The successful retained resident2 checkpoint is:

`_work/cataphract-fast-export-20261102/ordinary_resident2_20261201_admission_retry_1/PARENT_CLOSED_WINDOW.json`

It records source `0aaa3c79809691620e66051222485209a7d8d5d6`, natural source
frames 0 and 1 of `lance_walk`, original facing groups, 80 streams and 16 slots
per stream. The 2026-12-08 file-only audit authenticated all **1,280 packet
hashes/headers/ranges**, 58,818,871 encoded bytes, pinned metadata and production
prefix bookends. The new explicit phase1 parser reads the passive recipe.
This is retained transport integrity, not source replay, native closure
requalification, C# image equivalence, a completed action, or art acceptance.

The current `ClosedFastCheckpoint.load` correctly refuses the old proof with
`Parent closed FAST checkpoint identity differs`. Its recorded exporter SHA
is `b05df2579f52262ca5b395c86136c3b27f53dead24a7f017729d5277aa99972b`;
current exporter SHA is
`27b9ff698b0f87a71ec365c8293478b0856feacd2c27d19b03781b0b41cd9c16`.
The recorded exporter bytes were reproduced exactly from its recorded Git
commit with CRLF checkout encoding. This is consumer/source-cohort drift,
not evidence of bank corruption. Preserve the refusal and receipt unchanged.

Evidence and limits: [resume review](../../cataphract-fast-export-20261102/resume_20261208/README.md).

## Next work, in order

The December 11 three-frame run on `4b5e3e6069` completed the previously
blank third walking frame with all 14 observed components covered. It
omitted only the unused built-in Depth pass. Exact HOLD restored, with
249.525 seconds of supervised wall time. Closure SHA `746796d77cb2` in
`_work/cataphract-depth-omission-20261211`. Both comparison controls and
the production omission scope are consumed. No bank or install credit.

Actual frame-2 packet quality failed on 66 mask bytes, one raw TEAM half
word and maximum RGB difference of seven. All 640 packets and 13,248
compositions were compared, with exact alpha, shadows and bounds.
The decoded audit (`10f08dd7156e7`) isolates four depth-order words and one
TEAM word. A separate same-frame counterfactual (`a6a56a7fdf95`) restores
only those five words, clears all masks and TEAM differences and brings
maximum RGB back to one. It proves causality for this frame using the
historical reference. Develop a source-based correction for new renders
before production. Keep the current quality and resource gates. See the
December 11 entry in the linked failure review.

The independently reviewed `resident3` walking run is closed and its HOLD
has been restored. Phase 2, facing 6 failed with missing color coverage for
the first core component in the 14-context film. It is the first new frame
beyond the earlier two. The original matching packet has 24,150 covered pixels.
The native run reached the failure in its 55th film and completed cleanup
in 252.3 seconds of supervised wall time. No saved bank was replaced.
The [failure review](../../cataphract-fast-export-20261102/incidents/20261210-resident3-empty-film/README.md)
pins the evidence. The capture now reports the failed source tile and field
coverage before encoding. Both independently owned fresh control films have
closed. Stock EXR and direct readback matched coverage in all 14 tiles and
had identical raw alpha, TEAM and weight. The target was covered in both.
The unchanged C# compositor compared the 84 retained color packets against
the original frame, with the other 556 packets as matching original controls.
Masks, alpha, shadows and bounds matched, maximum RGB difference was one
byte and all TEAM words matched. This verifies the observed prefix only.

The 11-film warm prefix proposal has been used. Its first attempt refused
before startup on RAM headroom. The eligible 09:05 UTC attempt reached two
frame-0 films and cancelled on an unstable Windows Job process census before
frame 2. The prior exact restrictive HOLD is restored. The cancelled evidence
remains, including the original interrupted marker. The separate stage
retirement receipt closes only the coordination slot. It preserves the
failed census and grants no render credit. The successor on `9908595d9a`
completed all 11 films and both pose transitions and restored the exact
restrictive HOLD. The target had 24,150 covered pixels and matching raw
TEAM, alpha and weight in all 14 compared tiles. Float depth still differs
in ten tiles. Both one-use warm proposals are consumed. The original
55-film production failure remains open. Compare the production history
and stream-only stages under a fresh reviewed scope before adopting a
correction. Preserve the original and warm readbacks, and do not repeat
the closed fresh controls or reuse consumed authority.

The exact 55-film renderer-history diagnostic ran at
`d5c861d8ce`. The independently reviewed operational package is
`_work/cataphract-film-history-20261210/binding/PROPOSAL.json` SHA
`0f75df1eb8a715ed0b867abad722feb6c0a108059f8274912172c54c658802af`.
It closed and independently verified all 55 native render/finish events.
The original target stayed covered, with alpha/TEAM/weight matching the
fresh and 11-film controls across all 14 tiles. Float depth differs in
ten tiles. Receipt `e77a642af0fa` under
`_work/cataphract-film-history-20261210`. Keep this proof and original
HOLD. Do not replay the consumed proposal. Investigate the remaining
production-only stages with preserved evidence first.

The production handoff trace is committed at `f605d1827c`. Its now consumed,
independently reviewed three-frame `lance_walk` package is at
`_work/cataphract-production-handoff-20261210/binding-2/PROPOSAL.json`
SHA-256 `09afec74ae650431d2fdc300b13a7ed29fc49cffdd44c70ea97ab371fc8a8514`.
The reviewed third watch passed admission. Blender completed provisional
frame 0 and then crashed while allocating 4,773,888 bytes for the built-in
Depth pass during frame 1 at nearly the full 6 GiB Job commit limit.
System memory remained available. Root verified closure and restored the
restrictive HOLD. The failure occurred before the frame-2 observer, and
no new source frame is credited. See the native retry in the
[failure review](../../cataphract-fast-export-20261102/incidents/20261210-resident3-empty-film/README.md).
Keep this run, both prior successful controls and all saved banks intact.
Test omitting only the unused built-in Depth pass while preserving the
production sampled depth, TEAM, weight and Combined fields, then bind a
fresh production scope only if the evidence supports it. The existing
comparison helpers can read the eventual frame-2 trace and all 640 exact
reference packet pairs after a positive native closure.

The asset-free native CPU prerequisite has passed at `427fc9c0e3`.
Actual Depth pass presence was yes/no/yes, with all four consumed
float outputs bit-identical and byte-exact restrictive HOLD restoration.
The pass omission remains off by default. Qualify the original sprite
compositor's Depth socket restoration and a matched actual Cataphract
film under fresh review and admission. Then measure whether this change
gets the production window past the allocation failure without changing
normalized depth, TEAM, shadows or the approved motion.

Preserve the 233 existing frames. The hash audit found no byte-identical
whole-frame duplicates among them. Fifteen minutes allows only 0.708 seconds
per remaining frame before startup and verification.

1. The explicit **read-only retained-artifact** consumer is now CPU-qualified:
   `retained_phase1_checkpoint.RetainedPhaseOneCheckpoint` authenticates the
   exact saved helper bytes from Git and reuses maintained full checkpoint
   inspection. Eight actual-bank/refusal controls passed, including
   `ActualPhaseOneCase.closed_inputs(..., api=RetainedPhaseOneCheckpoint)`
   against the frozen reference. It returns QA data without `bank_proof`, mint
   or START/resume capability. The ordinary live loader remains unchanged.
   Keep this explicit provider separate from native exporter authority; do not
   rewrite receipts or substitute a no-op source verifier. A future compositor
   invocation must pin this new provider in its separately reviewed source cohort.
2. The retained phase1 comparison completed on 2026-12-09. The pinned C#
   compositor checked 640 packet pairs and 13,248 compositions across all eight
   facings. Final masks, alpha, shadows and bounds match exactly. RGB differs by
   at most one byte. The strict raw TEAM gate still fails at two half-float
   samples on black shields. A separate phase0 experiment identifies one stored
   rider depth as the cause of all 24 final mask differences in facing 2. See
   [the two-frame diagnosis](../../cataphract-fast-export-20261102/resume_20261208/PHASE1_COMPARISON_20261209.md).
   Reference-constrained field repair subsequently passed both saved frames,
   all 16 facings, 1,280 packet pairs and 26,496 compositions under the
   existing strict gates. The correction applies where the exact original
   same-frame reference exists. It cannot fill missing frames. A tested
   scalar observer is ready for integration into the bounded source replay
   needed to measure pre-encoding TEAM and weight at both diagnosed sites.
   See [repair evidence](../../cataphract-fast-export-20261102/resume_20261208/RETAINED_FIELD_REPAIR.md).
3. Before any native/render work, satisfy the current resource-hold release
   procedure and exact staged work envelope. Preserve failed evidence and use
   bounded owned processes. The 45-minute full-export target is still unproven.
4. Only after source/quality/resource qualification, complete the 17 banks,
   whole-action multi-facing review and full actual-packet verification. Keep
   the original approved animation timing and appearance pools intact.
5. Requalify the full-variant runtime against the **actual current dependency
   cohort** if it changes. The December 9 offline qualification ran against
   Script Extender 2.15.2 and ByzantineUnits 0.1.77.11. Install only committed
   outputs under the maintained lock, journal and rollback procedure. Run full
   native ABI after writes and verify the installed candidate through supported
   silent native runs before handing it to the author.

## December 9 native and runtime checks

The [small native render](../../cataphract-fast-export-20261102/resume_20261208/TINY_CPU_RENDER_RESULT.json)
completed three actual 4×4 Blender render calls. The supervisor's owned Job
closed at a measured peak of 162,947,072 bytes of commit and the original
restrictive hold was restored byte for byte. This confirmed the launch and
cleanup path for the asset-free fixture.

The [reviewed actor stage](../../cataphract-fast-export-20261102/resume_20261208/ACTOR_FILM_RENDER_REVIEW.json)
binds the approved phase 96 Cataphract source, one film with 11 views, exact
execution inputs and fresh host/GPU checks. Run
`actor_film_stage_20261209T201516Z` loaded the snapshot and entered canonical
verification. Its supervisor stopped on a newly active conflicting renderer
before sampling. The owned Job closed and the restrictive hold was restored.
Keep the failed stage/log files under `_work/cataphract-fast-export-20261102`.
Wait for the reviewed no-conflict and headroom checks before retrying.
On December 9 the [optimized 11-view run](../../cataphract-fast-export-20261102/resume_20261208/PACKED_TEXTURE_VERIFICATION.md#native-retry-on-december-9)
completed and restored the hold. Source verification dropped from 163.27
seconds to 46.63. Sealed inputs, camera plan and captured canonical state
match the retained run apart from per-launch identity. All 11 packet
headers, alpha, TEAM and coverage matched. The strict comparison still
fails on 96 RGB words and 702 one-millimeter depth differences. This
preserved a reproducible exact film for the matched repeat.

Both matched phase 96 arms at `fe06e79819` have now closed. Verification
took 201.02 seconds uncached and 46.00 seconds cached, with 0.43 seconds
of sampling in each. The comparator still finds one-millimeter depth and
small RGB differences. Same-policy comparisons reproduce the same class
of difference. See the [matched run report](../../cataphract-fast-export-20261102/resume_20261208/PACKED_TEXTURE_VERIFICATION.md#matched-native-results).
Use these preserved results. The larger phase 1 and remaining banks
need separate source and resource qualification.

The phase 1 TEAM adapter now selects the unchanged original 30-context film for
either affected facing and captures one sample before encoding. Ten offline
checks passed through the existing planner and encoder. The original-side adapter now uses the original batch and EXR readback.
Both arms bind the exact retained film extents and reproduce packed TEAM
and depth from the sampled float32 AOVs. See the [adapter evidence](../../cataphract-fast-export-20261102/resume_20261208/RETAINED_FIELD_REPAIR.md#original-renderer-observation).
The phase 96 checks do not qualify these larger films.

The four one-film roles are wired into the retained owner at `b1551af3bd`
and independently reviewed for source integration. The [output reader](../../cataphract-fast-export-20261102/phase1_film_receipt.py)
requires actual completion, renderer retirement, native log replay and the
decoded target packet. Offline tests cover both facings and both renderer
paths.

Both independently reviewed phase 1 shield pairs closed and restored the
restrictive hold. At facing 4 the complete decoded shield packets match.
At facing 5 the target TEAM differs by one packed word, `15096` original
and `15095` current. Both sites show an adjacent float32 pair in the raw
TEAM field with exact alpha, weight and depth. Full facing-5 packet
comparison found one RGB word and one TEAM word different, with exact
alpha and depth. Each film took 0.185–0.441 seconds of GPU sampling
within 191.72–215.13 seconds of guarded wall time. Preserve these pairs.
They qualify the measured samples and do not authorize broad export.

In the two saved walking frames, only five of 14,597 one-millimeter
depth differences affect the relative order or equality of two overlapping
components that can appear together. Restoring those five depth words and
five TEAM words from the exact matching reference passed the unchanged
compositor across 1,280 packet pairs and 26,496 compositions. Final masks,
alpha, shadows and bounds match. Maximum RGB difference is one byte.
The diagnostic relies on exact reference packets for those frames.
A new action window still needs a source-backed method for finding and
validating its overlapping depth and TEAM cases.

The [committed offline runtime qualification](../../../_work/cataphract-full-variants-20261028/runtime_checks_8/qualification.json)
used source `479339d864214f61016be9ed7412b1c9dbd2250f`, exported 71
tracked files and pinned 244 installed DLLs. Candidate SHA-256
`9b40cf3707066998784c3f5fe33b3ad997d34c98e1433b2edbdb919a9b628e6e`.
All nine steps passed, including zero-warning builds, compiled binding and
state checks, all 370 SE pattern locations and the candidate ABI. The new
release binding belongs to the full-variant package and preserves both
accepted fallback art inventories. The complete banks, actual-packet
verification, installation, silent native verification and author acceptance
remain pending.
A later readback found a changed MamelukVoiceTest DLL and two unreadable
LandscapeFramework DLLs. Refresh qualification using the current dependency
cohort before packaging.

The 2026-12-10 recheck read all 244 installed DLLs with the approved
read-only access. It confirmed the MamelukVoiceTest change and matched the
two previously inaccessible LandscapeFramework DLLs to their earlier
hashes. The installed Cataphract DLL still matches `3db60705f6b7…`.
Read-only evidence is
`_work/cataphract-warm-prefix-20261210/DEPENDENCY_READBACK_3.json`.

The [refreshed offline qualification](../../../_work/cataphract-full-variants-20261028/runtime_checks_9/qualification.json)
passed all nine gates on source `f8c317bb0252bb17e788aa16e4caf46ed1d61bbf`.
It exported 71 committed sources and pinned the 244 DLL cohort. The
official currency gate matched installed Script Extender 2.15.2. The
candidate ABI matched all 370 native locations with zero warnings and
zero errors. Candidate SHA-256 is
`108e2256b1696b7ab19741d20e4e7facb2eae60e110598fb46607c54f26e2fa7`.
Check the current cohort again before packaging. This is offline candidate
qualification. Bank closure, installation and actual silent native checks
remain pending.
