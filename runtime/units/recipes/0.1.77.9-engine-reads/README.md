# Non-blocking engine reads in the paint path (Units 0.1.77.9 / Preview 0.1.18.10)

Lead-directed (2026-12-03) after warm S1 run-20261203-165549 (harness 0.1.25) on the installed cold-session cohort
(Units 0.1.77.8, Preview 0.1.18.9, CataphractTest 0.1.1.9, Heraldry 0.1.7.2; receipt
`runtime/abi/receipts/20261203-164431.json`; G0 run-20261203-164523 PASS):
- worst Byzantine frame 8.1 ms;
- engine-wait 2,155.4 ms in 858 frames (max 14.6 ms; Preview 1,344.9 ms in 546, Units 810.5 ms in 312);
- engine-hold 103.0 ms in 20 frames (max 11.2 ms);
- hook-slow none.

Wait is 95% of wait plus hold: case (A) of `../0.1.77.8-cold/README.md`. The engine thread holds
EngineInterface.threadLock and our paint waits for it.

Status: **installed** 2026-12-03 17:17 (receipt `runtime/abi/receipts/20261203-171738.json`); results and the follow-up
in [`FOLLOW_UP.md`](FOLLOW_UP.md). Bundle `_work/engine-reads-20261203/bundle` ([`new-files.json`](new-files.json)), six
rows, `replaces` = the installed cohort (Heraldry 0.1.7.2 stays):

| Plugin | Version | Branch / commit | Built on | DLL | Replaces |
|---|---|---|---|---|---|
| ByzantineUnits | 0.1.77.9 | `claude/units-01779-engine-reads-20261203` `289770db` | 0.1.77.8 `d0a52a55` | `993CDCF6...` | `CD98444F...` |
| ByzantinePreview | 0.1.18.10 | `claude/preview-011810-engine-reads-20261203` `7c3cde96` | 0.1.18.9 `1f75953b` (carries PRV-05) | `0232C311...` | `A11694CE...` |
| ByzantineCataphractTest | 0.1.1.10 | `claude/cataphract-011110-units-binding-20261203` `44bdd559` | 0.1.1.9 `c61935e5` | `FABAA886...` | `47EE55E4...` |

## Change

- **`EngineRead`** (shared FramePhases.cs): the paint and refresh route reads take the lock with `Monitor.TryEnter`.
  - **Engine holds the lock:** this unit's last value of the same read is used instead, if it was read within
    `MaxStaleFrames` (30) Unity frames. An `engine-cached` row per frame counts these reads.
  - **No such value:** the read waits as before.
  - **Every successful read** refreshes the value, so staleness is normally a frame or two. Only an engine holding
    the lock for 30 consecutive frames' reads brings back one waiting read.
  - **Other threads** (engine-thread hooks, voices) always wait, as before.
- **Units:** `TryReadTagTimed` plus `SentinelAimBandCached`, `TryReadVanguardIntentCached`, `TryReadFireMotionCached` and
  `VanguardMeleeVariantCached`, used by every UnitSprites call site.
  - `TryReadTag` and the other originals are unchanged. CataphractTest and VanguardBalance bind TryReadTag by name;
    CataphractTest also binds `CataphractAppearanceFor`, which takes no lock.
- **Preview:** `*Cached` wrappers in HoplitePlacement (ReadIdentity, the stock-cheer, idle and rest facings, travel,
  melee, attack, dig) and BorderRiderPlacement (ReadIdentity), used by every SpriteSwap call site.
  - The originals are unchanged; border-rider-actions binds `ReadIdentity` by name.
- **Nested EngineScope uses** inside a held lock are no longer counted twice.
- **`hook-covered` rows** carry `outside_ms`: paint time while none of this plugin's timed phases was open.
- **S1 read-delay hook** (stress-harness contract, `../0.1.77.8-cold/README.md`):
  - In a maintained self-test launch only, `BYZ_SELFTEST_READ_DELAY_MS` (1-2000) sleeps before each page-file open in
    the shared loader and in the background warm.
  - One `event=read-delay delay_ms=N gate=on|off|invalid` row per plugin at start.
  - The collector-mode read and the batch-mode test sit in their own methods, so a runtime without Unity fails safely
    inside the try.

**Offline estimate against run-165549:**
- **Upper bound:** the paint-path share of the 2,155 ms engine-wait goes away. The rows do not split the wait by call
  site, so the exact share is not established. Lock uses in placement, editor and voice code still wait.
- **First reads still wait:** a new unit's first read of each kind has no cached value.
- **Cold run-155841:** its five window stalls (245-519 ms) were waits inside paints of units already drawn, so they
  would have used cached values.
- **Remaining risk:** if the game's own Unity-side code also waits for the lock in the same frame, the stall moves out
  of our rows. The amended (3) then reports it rather than counting it.

## PERF-02 rule (3) amended (lead, 2026-12-03)

- **When (3) counts:** a frame over 150 ms counts against us only when our rows are what push it over (the frame minus
  our rows' time is under 150 ms), or our rows are at least half of the frame. Otherwise it is reported, not counted.
  It applies only outside the Byzantine windows (stock windows and between windows); a Byzantine window frame over
  150 ms fails (3) as before (lead, 2026-12-03; stress-harness 0.1.26).
- **Our rows' time** (reference: `../0.1.77.6-perf02e/gc_acceptance_dryrun.py`):
  - the top-level Units/Preview phases: driver-panel, driver-refresh, driver-late, driver-menu, tab-click, place-call;
  - plus `hook-covered`: its `outside_ms` from this build, all of it before (an upper bound that can count paints inside
    our own phases twice);
  - plus the top-level (parent 0) art rows of CataphractTest and IconBearerController, which have no phase rows.
  - Not added, since they lie inside those phases or paints: engine-wait/hold, nested phases (place-native,
    tab-native) and other art rows.
- **Vectors:**
  - run-165549 ([`gc-acceptance-165549.txt`](gc-acceptance-165549.txt)): frame 5779, the stock Bedouin tab click
    (174.0 ms, our rows 6.3 ms, 167.7 ms without them), is reported, not counted. PERF-02 PASS.
  - run-155841 ([`gc-acceptance-155841.txt`](gc-acceptance-155841.txt)): the five window stalls fail (3) as Byzantine
    window frames; frame 6090 (Preview driver-refresh 472.6 ms) is counted; frame 5620 (stock tab, our rows 5.3 ms) is
    reported. FAIL.
- **Harness difference:** our rows' time here adds `outside_ms` and not the nested engine-wait. Harness 0.1.26 adds
  hook-covered plus the nested engine-wait, an intentional overstatement (12.5 ms for frame 5779).

## Checks

- **Builds:** each plugin built twice, byte-identical. AbiCheck PASS x3 (pre-existing warnings only).
- **ParityGate** against 0.1.77.8 / 0.1.18.9: changes only in:
  - the new wrappers and caches, and their call sites (UnitSprites hook and RemapChanged; SpriteSwap paint, refresh and
    interpolate handlers);
  - the UnitPlacement constructor (cache fields);
  - FramePhases, EngineScope, EngineRead, EngineReadCache;
  - the loader read delay (ReadCore, ApplyReadDelay);
  - the warm thread;
  - the Start/StartEditorButtons lines that configure the delay;
  - the version members.

  `UnitPlacement.TryReadTag` and Preview's `ReadIdentity` methods are unchanged.
- **engine-read-checks** (new, `runtime/startup-art-20261012/engine-read-checks` on both branches), 13/13 PASS
  ([`engine-read-checks-output.txt`](engine-read-checks-output.txt)):
  - a free lock is taken at once;
  - while another thread holds it, a value from this frame (or 30 frames old) is returned in 1.3 ms without the lock;
  - 31 frames old, or never read, waits (307 / 202 ms);
  - other threads always wait and store nothing;
  - a nested EngineScope is not counted twice;
  - the cache stays bounded;
  - outside a batch-mode launch the read-delay gate is off with one acknowledgement.
- **prefetch checks** 27/27 PASS three times ([`prefetch-checks-output.txt`](prefetch-checks-output.txt)): a 60 ms
  delay makes a read take at least 60 ms, counted once.
- **Other plugin checks:**
  - first-use checks 43/43;
  - Preview spear-audio-checks PASS (PRV-05 carried);
  - CataphractTest binding 26/26 twice and lifecycle exit 0 x8;
  - the pin finder lists only CataphractTest as a Units dependent ([`dependency-pins.txt`](dependency-pins.txt)).

Not established: installation, G0/S1 with this bundle, the real reduction in engine-wait, and visual correctness of
cached frames in play.
