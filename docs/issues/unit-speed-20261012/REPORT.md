<!-- byzantine-defect: P-12 -->
## Report

**CRITICAL (author, 2026-10-12).** "Open an issue for unit speed being incorrect in-game despite numerous attempts to fix
it as well. Proper application of unit stats must be verified with evidence in the log while we're in development. I want
to make sure we include extremely comprehensive logging and diagnostics. We're failing to maintain coherent and
consistent standards."

## Evidence

Full cited evidence base: [EVIDENCE.json](EVIDENCE.json) (read-only workflow, 2026-10-12: decompiles of the installed
DLLs, 25 preserved logs, receipts, git history, Codex/Claude transcripts; adversarially verified).

- **No log has ever proven a Byzantine unit's speed.** 24 preserved LogOutput copies plus the author's 2026-10-12 19:06
  session contain 0 movement-application lines (HP is logged per unit: 266 lines). The roster's MovementAdjustments
  counter is never logged; the Hoplite speed counter is gated off (HopliteBalancePlugin.cs:82); Sentinel and Hoplite
  print only a startup "ready" line. No tool has ever measured travel (tiles per tick).
- **14 change rounds, 2026-09-27 to 2026-10-11, 5 units; 0 accepted.** 8 wrote the native delay or walk flag, 6 changed
  art/gait only. Author FAILED: Icon Bearer 0.1.0/0.1.1 ("why he still runs"), Vanguard R138 ("Default run"), and this
  report against R139 (Units 0.1.67-0.1.71).
- **The 19:06 session contradicts the R139 claim.** VANGUARD_ROUTE lines show state-101 Vanguards at delay 2 drawn as
  walk (1447, 1450) and at delay 1 drawn as run (1454, 1461); native run frames pass through in states 4/8/11/106.

- **The 20:43-21:33 session reproduces it on the same bytes** (Units 178aedb3; log 0ADBC14B, preserved in
  `_work/critical-20261012/evidence-2043/`). Five state-101 VANGUARD_ROUTE lines show crossbowDelay 2 throughout:
  - delay 2 drawn as walk at lines 1604 and 1612 (native 287 remapped to art 31);
  - delay 1 drawn as run at lines 1616 and 1695 (art 302 and 278).

  The Icon Bearer controller's 63 sampled state-101 paints all read delay 2 = crossbow 2 on the walk bank (IBDIAG).
  This is the delay at draw time only; travel was not measured.

## Why it keeps failing

- **Delay mistaken for gait.** The Vanguard's Skirmisher carrier, the Archer and the Healer run on a plain move with a
  +1 run bonus (art/hoplite/CARRIER_SKIRMISHER.md:91-93, CARRIER_ARCHER.md:92-93, CARRIER_BEDOUIN_HEALER.md:82). Only
  Sentinel R67 forces walk (+0x408). Vanguard rounds changed the delay or the art, never the travel mode.
- **Four writers, four models, no owner.** Roster 0.1.4 (carrier + offset, treats +0x346 as additive, OnTick, restores
  outside its state window), Hoplite 0.3.0 (absolute Spearman delay), Units SentinelGameplay (absolute Crossbowman +
  walk flag), IconBearerController (carrier + crossbow - 1). Sentinel and Icon Bearer each have two writers.
- **Silent skips and one-shot faults** (ExactUnitStatsRuntime.cs:262,280,303-308); traces read the delay at draw time
  only, first-of-key, capped.
- **Targets drift and are uncommitted.** Hoplite target changed 4 times (Spearman vs medium vs between Crossbowman and
  Maceman); the cross-unit pace summary exists only in uncommitted DESIGN.md edits.
- **Unbacked release claims.** R138 QA.md:32 "he should walk" for a selector with no speed input; R139 WORK_LOG
  "normal base speed selects walk" contradicted by the 19:06 log.
- **Provenance.** Roster source is untracked; installed roster/Units/Preview are IL transforms of installed DLLs; version
  strings in logs and info.json are stale (cite DLL SHA-256).

## Required per unit (author targets to be confirmed in committed DESIGN.md)

| Unit | Reference | Status |
|---|---|---|
| Vanguard | Crossbowman pace, walk by default, run only when edited faster | FAILED |
| Sentinel | walk at Crossbowman speed | installed R67, pace unverified |
| Icon Bearer | walk at Crossbowman speed, sprint only when edited faster | FAILED 0.1.0/0.1.1, open |
| Hoplite | CONFLICT: needs the author's ruling | unverified |
| Varangian x3 (Codex unit, Claude stat writer) | about Crossbowman speed | never reviewed |
| Cataphract (Codex) | Knight | never reviewed |
| Border Rider | Arab horsemen (Horse Archer) | never reviewed |
| Fire Siphoner | not committed | never reviewed |

## Acceptance

1. Each unit's target recorded in committed DESIGN.md with the author's words and date; one declared speed owner per
   unit and field, or a declared composition order.
2. The BZSTAT evidence standard (CONVENTIONS.md section 9) implemented for every speed writer: startup writer registry
   and profile lines (re-emitted after map/save load), first-sight lines with re-read, sampled movement readback via SE
   OnUnitMovement (AI state, path flags, +0x348, +0x346, +0x2BA, +0x408, +0x2B8, expected, last writer, art bank),
   mismatch WARNs, counters, no silent faults.
3. Observed travel per unit: 3+ straight 10-tile runs logged as ticks per tile next to the stock reference unit in the
   same session; ratio within +/-10% (tolerance to be confirmed by the author); gait art = travel mode.
4. An offline log gate PASSes on the author's preserved session (hash recorded).
5. The author's in-game verdict per unit. Closes only at ACCEPTED.

Related: U-VAN-09, U-SEN-07, I-06/U-ICO-02, U-HOP-06, U-VAR-08, U-CAT-04, U-BOR-08, U-FIR-08, S-BALANCE-03, V-15, PERF-02.
## 2026-10-19 movement-only counter correction (offline, uninstalled)

The installed Hoplite DLL remains `52242c82ff60e97798a50f86ef0db0f5fdbe7fd4374d6f43f1050a5658349717`. Its actual Diagnostics IL and exact owning source `367b58618614d4ba9255cfb8365065ae577fef617250a6f77648bd900b257795` require a combat runtime and nonzero HP applications before logging the speed counter. Actual configuration enables movement and disables standalone combat, so that counter cannot appear. Roster likewise does not log its movement counter. Neither installed writer contains BZSTAT output.

The narrow Hoplite candidate keeps the 400-tick bound, reports movement without requiring combat/HP applications, uses null-safe combat counters, and states runtime presence explicitly. It changes no movement/stat values, configuration, identity, targets, or native API. Full actual plugin startup/subscription/Diagnostics plus movement on controlled records produced five old failures out of twelve versus twelve candidate passes. Constructed Pikeman=2 / Spearman=1 values are not a measurement of live defaults. The native-build guard call is the sole declared startup boundary; its original body is preserved but unexecuted.

Actual bounded proof: `_work/bc7-dds-20261012/dds-followups-20261018-1/backlog-20261019-1/p12-perf02-audit-1/diagnostics-source-preparation-2/ACTUAL_CLOSED_READBACK.json`, SHA-256 `fee7d2b5679e77f31dc2692cb156152ceac6abdf60a743d8d1178940c257480d`. First compile-only fixture failure is preserved separately; the controlled fixture adds only its missing projectile contract and constructed distinct speed values. No game, installed bytes or existing dirty tests/docs changed.

This is a partial observability correction, not comprehensive BZSTAT or evidence that speed, gait, writer coexistence or performance is fixed. Current same-session travel comparisons, native writer readbacks, PERF-02 frame/GC measurements and the author's verdict remain open. Historical target-ruling/failure statements remain historical; the later confirmed target authority is unchanged.
## 2026-10-19 Hoplite identity adapter correction (offline, uninstalled)

The owning `HopliteIdentityReader.Resolve` built an argument array, boxed its slot/output values and called `MethodInfo.Invoke` for each eligible candidate. The private candidate binds one closed typed delegate after validating the actual `int/out int/out bool` ABI. It retains per-call owner-field `Ready` checks, identity decisions, reentrant output independence and ordinary target-exception wrapping. The audit also reproduced default-binder acceptance of a malformed `long` slot signature; the candidate explicitly rejects all mismatched parameter types with `MissingMethodException`. Roster identity, movement/stat values, configuration and targets are unchanged.

Both .NET9 and copied game Mono reproduced the old malformed-ABI failure (one of 23) and passed all 23 candidate cases. A frozen 615-byte production owner method executed with explicitly controlled pointer APIs in that private proof. On .NET9, 100,000 warmed calls allocated 16,800,832 bytes with the old adapter and zero with the candidate. Mono reported zero for both; no Mono allocation reduction or Unity/FPS improvement is claimed. The private wrapper remains FAIL solely because its final collector required a measurable Mono reduction after the semantic runs; the closed factual readback preserves this failure and the first refusal-fixture error.

The maintained sibling `runtime/hoplite-balance/identity-checks` links the real adapter and uses an explicitly controlled internal owner in a separate assembly; it does not duplicate native owner behavior. Its new project/driver still requires a fresh committed port qualification. No game installation or native scenario ran. P-12/PERF-02 remain open for comprehensive instrumentation, writer ownership, measured travel/performance and author acceptance.
## 2026-10-19 Roster Preview identity adapter correction (offline, uninstalled)

The installed Roster DLL `754c3a81a1cb714d0352e4e3e4703622011139f28d34f03481704cf127519887` uses three-argument reflection arrays for Hoplite and Border probes before its separate Units fallback. Three enabled HP runtimes resolve common identities before filtering their accepted families; stable eligible carriers therefore repeat these probes. The private candidate binds typed delegates for only the two known Preview signatures, explicitly rejects widened malformed slot types, and preserves owner `Ready`, priority/global checks, exception-to-null behavior and the complete unknown-variant Units path. It changes no native/stat/movement/target rules.

Actual selected-source .NET controls produced two old ABI failures versus 41 candidate passes. For 100,000 warmed calls, Hoplite-hit allocations fell 19,200,832 to 2,400,000B; Border-hit 36,001,664 to 2,400,000B; Units-miss 61,603,328 to 28,000,832B. Reflected readiness and Units costs remain. Separate controlled owners and a named profile-lookup boundary do not establish native identity/stat semantics, Mono behavior or Unity/FPS improvement. The maintained sibling `runtime/roster-balance/identity-checks` uses standard explicit projects and requires a fresh committed port build/run. No game/install/cohort run occurred; P-12/PERF-02 stay open.
## 2026-10-19 UTC: committed identity regression ports

The Hoplite sibling project passed all 23 controls from exact db6a4bed source,
using two real captured Csc builds and a separate controlled owner. Its warmed
100,000-call .NET measurement reports zero allocations. The earlier actual-owner
Mono result remains uninformative (zero for both adapters), and its failed
reduction collector remains a failure. No Mono/FPS improvement is inferred.

The Roster sibling project likewise passed all 41 controls from exact ea8feab7
source. Its two original committed Csc builds and binlogs were reused unchanged
for the final runtime check. The separate raw report records 2,400,000 bytes for
100,000 Hoplite hits, 2,400,000 for Border hits and 28,000,832 for Units misses;
reflected readiness and the unknown-variant path retain their existing costs.
The initial wrong runtime filename failed after compilation without executing
checks. A subsequent run passed checks but its collector overwrote the raw
report through a Windows case-insensitive name collision. Both defective runs
remain recorded; the final run uses distinct raw/summary paths and retains the
actual raw report. No raw result was reconstructed and no compiler was repeated.

These tests execute the actual adapters with separately controlled owners and
an explicit profile-label boundary. They do not establish native identity/stat
semantics, live speed, Mono performance or Unity frame time. Installed stats,
movement, configuration and protected Roster/Hoplite DLLs remain unchanged.
P-12/PERF-02 and the author/native benchmark gates remain open.
## 2026-10-19 UTC: typed Units identity reader

The Units fallback now uses one reader object closed over the owner's runtime
variant reference type. It binds the five-parameter identity method and the
Key/Loadout getters once, then reads into independent local variables. This
removes per-call reflection argument arrays and boxed identity integers. The
existing Ready getter, Preview priority, current global/null checks, getter
order, outer exception-to-null behavior and profile-label expression remain.
No identity, variant or output string is cached.

All four output parameters must now have exact out metadata, and the reference
variant must expose readable nonindexed string instance getters. These are
intentional fail-fast refusals of malformed contracts; the separately pinned
actual Units metadata from commit 6d5a8112 satisfies them. No native tag or stat policy is changed.

The existing separate-owner family retained its original 41 cases and added
private variants/getters, getter gating/order, Units reentrancy/live records and
seven malformed-ABI cases. Actual old source fails those seven refusals and the
allocation requirement; the candidate passes 61 .NET controls. At 100,000 warmed
Units misses, actual allocated bytes fall from 28,000,832 to 2,400,000, equal to the
unchanged Preview/readiness residual. Both .NET positive allocation controls
measure 155,648 bytes; the criterion permits 16 KiB noise and does not claim zero.

The exact same emitted candidate passes 60 semantic/binding controls on the
copied game Mono runtime, including the private cross-assembly cases. Mono
reports zero even for its positive allocation control, so allocation is
unavailable there. No Mono memory saving or live FPS improvement is inferred.
One existing contained execution closes all six commands (expected old RED),
three actual Csc builds, stable source/compiler/runtime bookends and typed
handles in 42.855 seconds with no cleanup errors. That pair is a direct-Csc proof.

The exact `ad5c5cff` committed-source SDK port now passes all 61 .NET controls
through the unchanged owner/checks projects and their original source links.
Both actual builds retain Csc argument/source captures and binlogs; the checks
reference the exact emitted owner DLL. Five offline commands exit zero, raw and
summary paths remain distinct under Windows case folding, and all declared
inputs and owned handle closures remain stable in 47.956 seconds. Each 100,000
call path still measures 2,400,000 allocated bytes; the positive control measures
155,648. Baseline and Mono were not replayed. This verifies maintained project
wiring, with native behavior and production release still separate.

Private actual readback fc1d6cf1 and independent review 910d8408 bind the exact
50f64881 adapter and controlled-owner source. Source admission does not activate
the protected installed Roster DLL. Versioned production release, real native
identity/stat flow, Unity frame time and author acceptance remain separate.
## 2026-10-19 UTC: readiness Boolean allocation

The readiness correction binds the exact owner's Boolean getter once
to Func<bool>. All three owner-reference checks, their order, current readiness
polling and catch-to-false behavior remain; identity readers/mapping and native
state are unchanged. Indexed/write-only getters now fail closed at construction.
This is an intentional malformed-ABI refusal matching the actual owner contract.

One actual private pair retains the prior suite and adds live getter counts,
owner replacement/restoration, failures, private getter and malformed controls.
The old ad5 source has three expected failures; candidate passes 70 .NET cases.
The causal Ready-only100k loop invokes the getter100k times on each side while
allocation changes2,400,000 to0B. All three measured100k Resolve paths also change
2,400,000 to0B, with valid155,648B positive controls. Same emitted candidate
passes68 semantic checks on copied Mono; its zero positive allocation control
makes that meter unavailable. No Mono/game/FPS saving is claimed.

Six commands close under the existing contained runner in41.821s, with stable
source/compiler/runtime bookends, actual typed handle closes and empty owned
Job. This is direct-Csc/controlled-owner qualification; the earlier ad5 SDK61
port remains intact.

The exact `db0cd45c` committed-source SDK port passes all 70 .NET controls through
the original owner/checks projects and links. Both actual builds retain Csc
source/argument captures and binlogs, with 3/4 compiler inputs including two SDK
generated inputs each and the exact emitted owner reference/copy. Five offline
commands exit zero in 46.635s; declared inputs stay stable, raw/summary paths
remain distinct, typed handles close and the owned Job empties. The Ready-only
100,000 polls invoke the getter 100,000 times with 0 B; each measured Resolve path
also has 0 B, with a 155,648 B positive control. Baseline and Mono were not replayed. This
qualifies project wiring; production release and native/Unity behavior remain
separate.
Protected installed Roster, stats, movement, game/native/Unity acceptance and
P-12/PERF-02 remain unchanged/open.
## 2026-10-19 UTC: versioned identity release preparation

Roster 0.1.5 and HopliteBalance 0.3.1 identify the qualified identity allocation
corrections and Hoplite movement-only diagnostics correction. This change only
updates five existing version declarations. The committed diagnostic, identity
and readiness project qualifications remain separate and were not replayed.

Actual installed SE 2.14.2 and hash-pinned Preview 39023361 / Units ee793d47
satisfy the selected reflection contracts. Their BepInPlugin versions are 0.1.14
and 0.1.73 even though other version channels retain older values. The earlier
private release plan's inference that those labels were uninstalled was wrong;
the explicit version-channel addendum supersedes it. No provider upgrade is
required to stage these two components independently.

The exact `d3c852ed` export now builds through both original net481 projects with six/seven manual
sources, pinned installed references, SDK 9.0.311, offline restore and actual Csc captures/binlogs
(closed `1d263b99`). Current and two-substitution projected static link/native-site ABI each cover
32 assemblies with 0 broken, 0 errors and 14 warnings on installed SE 2.14.2. Earlier failed
collectors and rejected pre-dispatch plans remain recorded.

Raw comparisons retain all 35 Roster and 16 Hoplite differences and their original FAIL verdicts.
Independent review `39a2295d` accepts the bounded source/binary scope, including every new leaf,
only under the reviewed configuration. The existing dormant Hoplite shared-table exception covers
precisely the Hoplite and Sentinel rows; it is not an identity or compiler change. Active Roster R78
stats and the Hoplite movement/scheduler bodies remain protected.

The three pinned configs remain Roster `b280845f`, Hoplite `78ddd21f` and Vanguard `37775f72`.
Preflight requires Roster Enabled and all five Profile switches true; Hoplite Enabled/Movement true
with Health/Melee/ArrowBoltResistance false; Vanguard Enabled false. Unsupported standalone combat
or ownership state is refused, with no config writes. The exact private three-payload stage contains
the two qualified DLLs and committed Roster 0.1.5 metadata bytes plus its maintained manifest (`0388be7e`,
root readback `a4debf74`). Configs remain outside the stage, and all 24 guarded inputs, including 16
live game files, stayed unchanged.

Fresh dependency/config/cohort checks and a maintained locked live installation remain separate
gates. Comprehensive BZSTAT/writer evidence, native/Unity activation, same-session travel/gait
checks, loading/RAM/frame-time measurements and author acceptance remain pending. This offline
qualification and private stage do not establish a live stat, movement-speed or performance
correction. P-12/PERF-02 remain open.

## Current-cohort S2 attempt, 2026-10-20

The maintained silent S2 runner passed the parent preflight with 13.1 GiB free
RAM, then its detached child refused with 12.7 GiB, below the unchanged
7+6 GiB start requirement. Commit headroom, disk reserve, current 32-plugin
ABI, committed harness c58965dd and 172 metadata bindings passed preflight.
This is OVERALL REFUSED before lock acquisition, test-plugin installation or
game launch. The dispatch exit0 records detachment only. No driver result,
travel ratio, leg coverage, gait or writer outcome exists for this attempt.

Thirty selected source/input hashes match before and after; no temporary
harness, owned runner or game remains, and the install lock is free. No restore
was needed because nothing was installed. Closed `fd880a04` and raw refusal
are under `_work/startup-resume-20261020-1/s2-current-speed-validation-1/`.
Current same-session travel and all author acceptance remain pending; P-12 stays open.

## Actual current-cohort S2 run, 2026-10-20

The fresh maintained run launched the actual installed SE 2.14.2 cohort with
committed harness c58965dd and completed all eight travel legs for 24 units.
All 11 tagged units arrived; all 11 expected coverage keys were measured. Raw
overall remains **FAIL: 67 PASS, 3 FAIL, 15 SKIP, including 13 required SKIPs**.

| Target comparison | Actual maintained verdict |
| --- | --- |
| Vanguard, both shields / Crossbowman | FAIL: 1.500x on eight clean same-route legs |
| Varangian, all three kits / Crossbowman | PASS: 1.000x |
| Cataphract / Knight | PASS: 1.000x |
| Border Rider / Horse Archer | PASS: 1.000x |
| Sentinel, Fire Siphoner, Icon Bearer / Crossbowman; Hoplite / Spearman | SKIP: no clean same-route target pair |

The other FAIL is Animals explicitly refusing the unreviewed SE binary. Five
carrier-arrival comparisons also lack same-route references. Sentinel/Icon
retain four required within-update writer/speed checks that OnTick sampling
cannot establish. Their recorded absolute rates do not turn target SKIPs into
passes. Gait observations remain capped hook assignments, not proof of rendered
pixels or comprehensive movement acceptance.

Both Vanguards retained moving fields delay2/delay2/bonus1/walk0 and took
16 native ticks per axis tile versus Crossbowman's 24. The installed Roster
754c3a81 baseline decompile confirms ApplySpeed changes the two delay fields
while retaining the Skirmisher bonus. The held identity/ABI rebaseline preserves
that policy; the coordinated thirteen-file bundle has no Roster replacement.
A pace correction and an actual repeat remain necessary.

Batch menu readiness was 25.5 seconds after harness arming; this is not a direct
launch-to-menu measurement. Peak Job commitment was 9.6524 GiB and peak game
working set 4.6543 GiB. In-process private/working-set counters returned
unavailable zero values. Two startup AV report/dump pairs and the rollover
NullReferenceException were preserved. The same process subsequently completed
S2 and exited naturally with code 0; no terminal-crash or causal-plugin
attribution follows from those dumps.

All six restore steps and 29 actions passed, with 5,012 hashes and 5,111 listings
verified; all thirty selected source/input pins stayed exact and the lock was
released. Root closed receipt `71115170` and independent readout `7f46fbc7` are
under `_work/startup-resume-20261020-1/s2-current-speed-validation-2/` (the latter
in `run-20261020-170759/`). This is the current baseline, not a staged performance
cohort result. P-12/PERF-02 and interactive author acceptance remain open.
## Vanguard native-walk source correction: PROPOSED, 2026-10-20

The actual S2 failure above remains the baseline: both shields ran 1.500x
Crossbowman pace with delay2/delay2/bonus1/walk0. The reviewed Roster v0.1.6
source candidate adds a narrowly owned Skirmisher update entry detour. During
an eligible Vanguard's synchronous native call it sets only the guarded walk
byte, then restores that byte if the same live identity still owns it; native
ordinary bonus output is retained. The existing engine lock, identity/path,
ordinary-bonus and live reference checks preserve stock units and faster edited
profiles. No shared speed table/profile/save-format or Units change is included.
Native entry/body/vtable/layout guards preserve the six SE interior hook sites.

The actual production controller and SDK record type passed 320 controlled-boundary
assertions. Warmed .NET wrapper allocation was 0 B for 10,000 calls, with a
4,120 B positive control. The check build preserved two MSB3277 transitive
.NET9/shipped-SDK framework conflicts and zero errors; ordinary full net481
Roster compilation had zero warnings/errors. Both bounded jobs exited normally,
queried zero owned processes and closed their process/Job handles; selected
source/reference pins and persistent user/machine environment values/types
remained unchanged. No native installer or game was executed in qualification.

The compiled private P3 code retains v0.1.5. Its v0.1.6 admission successor changes
only the plugin/csproj/info.json version declarations; method bodies remain
identical. Frozen qualification is
`_work/startup-resume-20261020-1/p12-vanguard-native-walk-private-3/OFFLINE_QUALIFICATION_CLOSED_READBACK.json`,
SHA-256 `a2386805be83e94fec497eb34481fae2271ae6f36e39f9b28c110334c080f15d`.
Existing held v0.1.5 Roster/Hoplite packages and the installed cohort are unchanged.

This is a **PROPOSED source checkpoint**, not runtime promotion or a measured
pace correction. Committed-source release provenance, actual hook lifetime and
coexistence, same-route travel on both shields at 1.000x Crossbowman within10%,
faster-edit/stock controls and a silent launch of the exact installed candidate
remain pending. P-12, PERF-02 and interactive author acceptance stay open.
## Committed Vanguard 0.1.6 package, 2026-10-20

The exact code export from `896944290a048c702319c382f123b7911ab6d9e4`
now builds once through the original net481 project with zero warnings/errors.
Assembly, plugin and manifest versions agree at 0.1.6; informational version
includes that full source ID. The 59,392-byte DLL has SHA256
`bfe5b4a523fea9990811a23006fe0a8da9f21cc29e1c5efad2f1b362adf705cb`.
A separate two-file candidate contains only that DLL and its committed manifest.
It does not replace the existing held v0.1.5 package.

Single-target static ABI/native-site checks pass against both installed SE
2.14.2 and staged official SE 2.14.3, with zero errors/warnings. These are static
compatibility results, not live detour installation or coexistence tests. The
one bounded Job finished in 4.58 seconds with zero active processes and successful
handle closes; all 73 selected inputs and persistent environment values/types
stayed unchanged. Normal Git archive CRLF conversion is recorded with both raw
compiler-input and committed-tree hashes. Two preparation failures were retained;
no SDK build was retried and the unchanged controller checks were not repeated.

Closed receipt `7a7922fa` and the two-file manifest `809e6686` are under
`_work/startup-resume-20261020-1/p12-vanguard016-committed-release-1/`.
The candidate remains PROPOSED and uninstalled. A current approved dependency
stack, complete cohort check, locked installation/rollback, actual native speed
and lifetime verification, silent installed launch and author acceptance remain
pending. The current installation still has the measured Vanguard speed defect.
## Native cadence measurement gap, 2026-10-20

Passive tracing of the pinned FBCB image identifies the shared speed decision
after unit wrappers return: signed SpeedBonus, CurrentSpeed2 and
PathPlanRelated1 are read at RVAs 184203, 18420B and 18421C, followed by the
elapsed/threshold comparison at 184230. CurrentSpeed and the temporary walk
byte influence earlier calculations; they are not those direct operands.
The movement helper also uses the bonus, so threshold alone does not establish
complete displacement.

The existing OnUnitMovement event observes RVA 180230, which cannot provide
this final decision for every unit. A proposed temporary common-loop observer
would sample subjects and stock controls at one point. Its source plan remains
under lifecycle review; no observer code, hook or native trace is installed.
Wrapper-boundary snapshots and an available API cannot turn the existing four
Sentinel/Icon intra-update checks into passes. Current raw failures/skips stay
unchanged. The exact passive evidence and bounded plan are under
`_work/startup-resume-20261020-1/s2-cadence-consumption-audit-1/` and
`s2-cadence-observer-plan-1/`.
## Actual native cadence and shared routes, 2026-10-21

The preceding proposal advanced to committed test-only source `dc96b54b` and
one actual silent batch run, `byz-20261020-194719-5fb814`, on installed SE2.14.2.
The temporary observer was explicitly enabled for that private process. Its
actual prepared 270-byte stub (`fb2020a6`) passed the source-qualified decoder,
dependency, mapping and branch-target checks before activation. Callback identity
remains source-backed. Retirement restored the entry and retained the complete
owner until process exit; zero callback depth is not proof of quiescence.

All 192 unit-leg cadence checks completed: 24 units, eight legs, 159,432 decisions
(97,890 waiting and 61,542 step-attempt eligible), with zero recorded operand or
identity mismatches, native counter gaps, faults or overflow. This observes the
operands consumed at that decision point. It does not establish writer history,
complete displacement or drawn gait. Dropped OnTick samples remain separate:
201/51/51/52/0/0/0/0 across the eight legs.

| Units | Same-route travel | Qualified legs | Remaining result |
|---|---|---:|---|
| Vanguard, each shield | 1.500 x Crossbowman | 8 each | FAIL: target is 1.000 |
| Sentinel, Icon Bearer | 1.000 x Crossbowman | 4 each | Six required writer/gait/combined-target checks remain SKIP |
| Fire Siphoner | 1.000 x Crossbowman | 4 | Pace PASS |
| Cataphract | 1.000 x Knight | 8 | Pace PASS |
| Varangian, all three kits | 1.000 x Crossbowman | 8 each | Pace PASS |
| Border Rider | 1.000 x Horse Archer | 8 | Pace PASS |
| Hoplite | 1.000 x Spearman | 4 | Pace PASS |

Sentinel and Icon each consume the recorded `2/2/0/0` signature in all 3,740
packets anchored to moving samples. Sentinel's 16 delay-1 records occur after
arrival, so its whole-leg constant-input comparison correctly remains absent.
The anchors are last-OnTick observations, not exact native writer-order proof.

Raw END remains **267 PASS, 3 FAIL, 8 SKIP (six required)** and overall FAIL.
The two Vanguard pace failures and pre-existing Animals refusal are retained.
The staged Roster0.1.6 correction is still uninstalled and unverified natively.
No author acceptance or general gameplay/graphics/audio acceptance follows.

The game exited naturally0; restoration passed six steps/29 actions, 5,012
protected hashes and 5,111 other listing entries. All 34 selected inputs match,
native ABI remains32 assemblies/14 warnings, four owned process IDs are absent
and the install lock is free. Raw local evidence is under
`_work/startup-resume-20261020-1/s2-cadence-current-validation-1/`:
independent closeout `6f6383b2` and Root closure `18916554`. The production
installation and settings were restored; the observer remains default-off.

## October21 installed main18: measured travel and consumed cadence

Actual S2 byz-20261021-163705-09a683 ran on SE5cb/main18 with the committedf93
harness and accepted067b28ad targets. Every expected Byzantine key had8 clean
legs;24 units produced192 unit-leg records.

| Unit | Measured pace | Same-route reference |
| --- | --- | --- |
| Hoplite |16 ticks/tile |1.000x Spearman;1.500x Crossbowman |
| Fire Siphoner |24 ticks/tile |1.000x Crossbowman |
| Vanguard, both shapes |23.789474 ticks/tile |1.00552368x Crossbowman |

The observed Vanguard pace meets its numeric target under Roster0.1.6.
Its required target SKIP is drawn walking-gait coverage, not a measured pace
miss. Sentinel/Icon each retain three required gaps: intra-tick writer coverage,
field consistency and drawn gait. Zero visible OnTick flips does not prove
complete writer history. Consumed observer counts are descriptive and do not
waive those checks:157,776 decisions =96,878 waits +60,898 step-attempt-eligible;
zero mismatches/gaps/faults/overflow, eight CSVs agree with JSON. Capture disabled
and entries restored/rooted at retirement; quiescence/native disposal were not
asserted before process exit. Current economic S3 does not cover drawn gait.

Natural0 after131.231s;9.526302GiB peak commitment/16GiB cap,
4.546375GiB game working-set peak. Full restoration and source/input/process/
ABI/lock checks pass. Raw269PASS/1 Animals FAIL/8 required SKIP remains FAIL and
incomplete; native diagnostic artifacts remain preserved. This supersedes only
the earlier lack of measured travel for these exact routes/cohort. Combat,
ordinary play, complete writer/gait coverage and author acceptance remain OPEN.
Closed evidence: `_work/startup-resume-20261020-1/resume-20261021-2017-1/`
`s2-main18-1/CLOSED_READONLY_ANALYSIS.json` SHA c2600103.
## October22 source review: remaining S2 writer and gait evidence

The main18 result remains269PASS/1 known Animals FAIL/8 required SKIP: four
Sentinel/Icon writer-history or field-consistency gaps and four drawn-gait target
gaps (both Vanguards, Sentinel and Icon). The measured pace and existing
controller/cadence observations above retain their stated scope. The active
cadence observer samples one native decision site, not movement Pre/Post or
complete writer history; its successful operand checks do not waive these SKIPs.

The preserved log contains a concrete default-context gait discrepancy:
`captured-log.txt:7973` assigns RUN at this hook to Vanguard u16/global29,
native/art354, owner101, delay1 versus Crossbowman2, with exact motion read.
Vanguard u15/global28 has WALK observations at7228/7286. Seven deduplicated route
rows lack simulation-tick/leg coverage and final-camera proof, so neither a
leg-wide verdict nor the producer/duration of delay1 is established. Numeric
travel1.00552368x Crossbowman can coexist with that draw-time RUN assignment.
Confirmed target authority067b28ad9a0a3f9ca0d9910b7f400285571f20fa requires
default WALK, RUN only when edited faster (author2026-10-16); R139 requires both
kits/all eight facings. Author feel acceptance remains separate.

Icon diagnostics were already active (`movementTracing=True`, line1206): zero
paint/camera rows, zero caps, and ten `no-exact-bindings` status observations.
The first unobserved stage is `IdentityAdapter.Paints()` yielding an exact
renderer/file/tag binding before controller snapshot and bank selection. Its
individual rejection reason is unknown; this does not justify a registry rewrite.

Recommended future scope: a small typed public Roster movement-intent API,
`TryGetVanguardMovementIntent(unitId, expectedGlobalId, out desiredBaseDelay,
out crossbowBaseDelay)`, validates current exact live identity and reports the
owning configured intent. Both Units selection callers would consume that intent,
not private `StatProfile`, a hardcoded WALK, or volatile native delay. Explicit
faster intent must retain RUN; unknown intent keeps the mapped native fallback.
Qualification must cover transient native1/2 with baseline intent, faster/reset
intent, both kits/phases/facings, missing frames and rejected identity. This is a
withheld two-plugin proposal, not an implemented fix or permission to relax S2.

Source pins, raw line anchors and minimum negative cases are saved in
`_work/startup-resume-20261020-1/resume-20261021-2017-1/s2-writer-gait-readonly-analysis-1/FINDINGS.json`
(SHA-256 `2ee19638fbb9d6d86cc92ad35380827819851f7202e17160ef9d487b41cd5a6b`,
23,198 bytes). No target, flags, balanced stats, runtime source, installation or
issue/author-acceptance state changed; no tests or native replay ran for this review.
