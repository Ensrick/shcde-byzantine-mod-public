# Cold first editor session: attribution, diagnostics and read paths (Units 0.1.77.8 / Preview 0.1.18.9)

Lead-directed (2026-12-03). Installed cohort: Units 0.1.77.7, Preview 0.1.18.7, Heraldry 0.1.7.2 and Codex's
CataphractTest 0.1.1.8 (CAT-PERF-01, `ffd5f61c`, receipt `runtime/abi/receipts/20261203-154433.json`); harness at
`04f447f4`. Two S1 runs 4 minutes apart:

- (a) run-20261203-155841, the first editor session after days without runs: FAIL. Over 150 ms in Byzantine
  windows: #34 Vanguard 518.3, #37 Vanguard 248.3, #40 Vanguard 519.0, #43 Sentinel 296.8 and #46 Fire Siphoner 290.0 ms.
  #42 Sentinel was 126.1 ms with no collection. Between windows: frame 6090 (475.7 ms), frame 5620 (222.9 ms, stock
  Bedouin tab click; warm 82-133 ms) and frame 6344 (454.8 ms, none of our rows).
- (b) run-20261203-160231, right after: PASS 110/0, worst Byzantine frame 7.0 ms, nothing judged
  ([`gc-acceptance-160231.txt`](gc-acceptance-160231.txt)).

Asked: attribute (a) from the art-phase and frame-phase rows (Unity-thread reads, waits for unfinished background
reads, behaviour of the 45-frame fallback and the synchronous ghost path under slow reads). Then fix so that slow
reads never block the Unity thread, consider a background warm of the page files after measuring its cost, and
propose how S1 can measure a cold cache.

Status: **installed** 2026-12-03 16:44 (receipt `runtime/abi/receipts/20261203-164431.json`; G0 run-20261203-164523 PASS;
warm S1 run-20261203-165549: engine-wait 95% of wait plus hold, see `../0.1.77.9-engine-reads/README.md`). Bundle `_work/cold-20261203/bundle` ([`new-files.json`](new-files.json)), six rows,
`replaces` = the installed cohort (Heraldry 0.1.7.2 stays). Preview is numbered 0.1.18.9 and carries PRV-05
(`d6115c35`, which took 0.1.18.8); the first cold Preview build `28869000` (also numbered 0.1.18.8) is superseded
and was never staged for install ([`../../../preview/recipes/0.1.18.9-cold/README.md`](../../../preview/recipes/0.1.18.9-cold/README.md)):

| Plugin | Version | Branch / commit | Built on | DLL | Replaces |
|---|---|---|---|---|---|
| ByzantineUnits | 0.1.77.8 | `claude/units-01778-cold-20261203` `d0a52a55` | 0.1.77.7 `b423a36e` | `CD98444F...` | `85BDCCDA...` |
| ByzantinePreview | 0.1.18.9 | `claude/preview-01189-cold-20261203` `1f75953b` | 0.1.18.8 PRV-05 `d6115c35` | `A11694CE...` | `5EE023CF...` |
| ByzantineCataphractTest | 0.1.1.9 | `claude/cataphract-01119-units-binding-20261203` `c61935e5` | Codex's 0.1.1.8 `ffd5f61c` | `47EE55E4...` | `0AD9BB00...` |

## 1. Attribution of run (a): the big stalls are not our page reads

The five window stalls over 150 ms each sit inside one ByzantineUnits SetBodySprite paint. That paint has no art row
at all: no read, no prefetch take or wait, no upload. Each stall also coincides with a simulation-tick gap of
matching length (harness `sim-gap` rows), and the gap ends 2-35 ms after the frame ends:

| Window | Frame ms | Units hook-covered ms (paints) | Art rows in the frame | Sim-tick gap |
|---|---:|---:|---|---:|
| #34 Vanguard | 518.2 | 512.0 (20) | 18.7 ms (one Vanguard page1 read 9.9, uploads 4.8) | 465 ms |
| #37 Vanguard | 248.2 | 245.2 (19) | 0.2 ms | 200 ms |
| #40 Vanguard | 519.0 | 514.7 (30) | 0.2 ms | 467 ms |
| #43 Sentinel | 296.8 | 289.4 (34) | 0.3 ms | 245 ms |
| #46 Fire Siphoner | 290.0 | 285.7 (29) | 0.3 ms | 268 ms |

#40 in detail ([`timeline-frame7205.txt`](timeline-frame7205.txt); raw log around line 11252 of the run's LogOutput.log):
- the paint's realization rows for the Vanguard's ready frames stop at 22:00:19.594;
- nothing is logged until 22:00:20.107;
- the next ready frames then continue.

The only calls in that paint that can wait that long are our unit reads. TryReadTag, TryReadVanguardIntent,
VanguardMeleeVariant, SentinelAimBand and TryReadFireMotion all take `lock (EngineInterface.threadLock)`, the game
engine thread's own lock. Either (A) a long engine tick held that lock while our paint waited, or (B) our paint held
it while something slow ran. The existing rows cannot tell these apart. The warm run (b) also has engine-tick gaps of
133-663 ms, but none inside a placement window.

Other frames in (a):
- **#42 Sentinel (126.1 ms, no collection):** this one is ours. Three synchronous uploads for an already-drawn Sentinel
  (page 20, page 21 colour and mask) took 108.7 ms, about 36 ms each instead of about 10 warm, plus a 15.8 ms Heraldry
  header read.
- **Frame 6090 (475.7 ms):** Preview driver-refresh took 472.6 ms with only 29.7 ms of art rows. Preview's routes also
  read unit state under the engine lock [unverified for this frame; its new engine rows will show it].
- **Frames 5620 and 6344:** the game itself is slower cold (the stock tab click; a stall with none of our rows).

Our own art work, cold against warm ([`art-costs-cold-vs-warm.txt`](art-costs-cold-vs-warm.txt)):
- **Uploads:** Units uploads totalled 1,112 ms against 597 warm, max 61 ms.
- **Heraldry:** standing-realization 646 against 95 ms, texture-pair 614 against 75 ms, header reads 520 ms. All
  spread over the run.
- **Largest single operation:** 92.4 ms (Preview first-use-step).
- **Heraldry's warm:** read its 333 files (21.6 MB) in 92 ms even cold. The game is on the Samsung 970 EVO Plus NVMe,
  so raw disk speed is not the bottleneck.

Unity-thread page reads ([`unity-thread-reads.txt`](unity-thread-reads.txt)):
- **Cold:** 5 reads, 71 ms in all, max 17 ms. Warm: 3 reads, 1.4-5.5 ms.
- **Paths:** all were synchronous realizations of an already-drawn unit's page (four Vanguard shield page1 files) or of
  the Icon Bearer page at startup.
- **Fallback:** none came through the 45-frame first-use fallback.
- **Waits:** prefetch takes cost about 0 ms by their rows, but a wait for an in-flight read happened before the row
  began, so a wait could have been invisible. None of the stall frames has a take row after its gap, so these stalls
  were not such waits.

## 2. Changes

Diagnostics (to settle A against B in the next cold run):
- Every `lock (engineLock)` in Units' UnitPlacement and in Preview's route classes is now
  `using (EngineScope.Enter(engineLock))`: the same Monitor enter and exit, timed.
  - Rows: `engine-wait` and `engine-hold` give, per frame, the Unity thread's total wait for and hold of the engine
    lock (detail: enters, the frame they belong to, the largest single wait and hold).
  - Exception: `UnitPlacement.TryReadTag` is bound by name by CataphractTest, so its body is unchanged. Its Unity-thread
    callers go through `TryReadTagTimed`, which counts the whole call (a few field reads under the lock) as wait.
- **Slow paints:** a Units paint of 50 ms or more writes `hook-slow` with its phases: select (unit reads and slot
  choice), ready (usable and first-use checks), draw (frame sprite, resolve, material), standing (Heraldry) and rest.
- **Waits for background reads:** a Unity-thread take that waits for a read already under way is now a
  `prefetch-wait` art row, whose elapsed time is the wait.

Read paths (for slow disks):
- **The first-use fallback** no longer reads on the Unity thread while a page's files are queued or being read:
  - after 45 frames its files move to the front of the read queue;
  - a file that is already read then uploads even if another plugin used this frame's shared upload;
  - the synchronous read remains only after 600 frames (about 10 s, a stalled disk).
- **Editor ghost pages are read early.** When map-editor mode opens, these page files are read once on a
  lowest-priority background thread (bytes discarded, nothing kept or realized), so the tab or menu opened later finds
  them in the file cache:
  - Units: every variant's editor ghost page;
  - Preview: the default Hoplite's and the Bay Border Rider's first-use pages.

  The Byzantine-tab log line reports the warm's files, MiB, failures and ms.
- **Not changed:** an already-drawn unit that needs a new page (the five reads above, and #42's uploads) still
  realizes it synchronously. Holding its last frame instead would change what the player sees, so it is not done
  without the author.

**Offline estimate against (a):**
- **The five window stalls:** no change is expected from the read-path changes, because they were not our reads. The
  new rows will name what they were waiting on.
- **The read changes:** they would not have altered (a) (no fallback reads). They only remove the possibility of a
  Unity-thread read behind a slow background queue.
- **The ghost warm:** it moves the first read of the ghost files from the tab click to editor open.

## 3. Background warm of all page files: not recommended

Measured on this machine (2026-12-03):

| Folder | DDS files | Size |
|---|---:|---:|
| ByzantineUnits | 206 | 2,583 MiB |
| ByzantinePreview | 330 | 2,735 MiB |
| ByzantineCataphractTest | 212 | 794 MiB |
| ByzantineIconBearerController | 4 | 57 MiB |
| ByzantineTeamHeraldry | 333 | 21 MiB |

- **Total:** about 6.2 GiB. The page0 colour and mask files alone are 1,045 MiB (Units, 68 files) and 1,935 MiB
  (Preview, 254 files). One S1 reads about 1.4 GiB of page files.
- **Memory:** 31.8 GiB of RAM, with 11.0 GiB on the standby list at the time.
- **Why not:** a blanket warm would push 3-6 GiB through the standby list, evict the user's other cached files, and
  add seconds of disk reads while the game loads.
- **Kept narrow:** the bundle warms only the editor ghost files.
- **Before any wider warm:** use the logged warm sizes, and the next cold run's `engine-*` rows showing whether reads
  matter at all.

## 4. Measuring cold in S1 (proposal)

1. **Real cold, no admin rights, our files and the game's:**
   - make the rig copy (`D:\SHCDE-rig\game`) fresh with unbuffered I/O (`robocopy /J` or `xcopy /J`). An unbuffered
     write bypasses the file cache and purges cached pages of the written range, so the copied files start uncached.
   - Then run S1 on the rig as a measurement.
   - Check first by timing one copied 16 MiB page before and after a read: cold MB/s against warm.
   - Cost: a full copy per cold run (the Byzantine folders alone are 6.2 GiB) on the USB SSD, which is slower than the
     NVMe, so the run is pessimistic.
   - Purging the live install's cache would need the system-wide standby purge, which requires administrator rights;
     memory pressure is barred by the resource-safety hold. Neither is proposed.
2. **Deterministic slow reads for our code paths:**
   - an opt-in S1 flag sets `BYZ_SELFTEST_READ_DELAY_MS`;
   - the loader honours it only under the self-test gate MamelukVoiceTest already uses (batch mode, `BYZ_SELFTEST_RUN`
     and the `-byz-selftest`, `-byz-run` and `-byz-scenario` arguments; `Probe.cs:17-24`);
   - it then sleeps before every page-file read, background or Unity thread.
   - This tests "slow reads never block the Unity thread" every run, but it does not reproduce the game's own cold
     behaviour. Not in this bundle.
3. **Label cold-ish runs:** the runner records system uptime and the last-access age of the plugin page folders, so a
   first-after-boot S1 is recognisable as cold. Free and harmless.

## Checks

- **Builds:** Units, Preview and CataphractTest each built twice, byte-identical. AbiCheck PASS x3 (pre-existing
  warnings only).
- **ParityGate, Units and Preview:** against 0.1.77.7 / 0.1.18.7, changes only in:
  - the methods that took the engine lock;
  - the hook, `EditorPanel.Update` and the editor warm methods;
  - FramePhases (plus `EngineScope`), DeferredArt (Advance, warm), FirstUseBudget.Decide;
  - the loader (ReadVerified, InFlight);
  - the version members.

  `UnitPlacement.TryReadTag` is unchanged.
- **ParityGate, CataphractTest 0.1.1.9:** against the installed 0.1.1.8, only the version, UnitsBridge's accepted list
  and strings. A control rebuild of `ffd5f61c` is IL-identical to the installed DLL (0 differences).
- **First-use checks:** 43/43 PASS against the built DLLs. The fallback cases now expect a wait while files are pending,
  an upload past 45 frames once read, and a synchronous read only past 600 frames.
- **Prefetch checks:** 26/26 PASS three times, including a take that waits for an in-flight read writing one
  `prefetch-wait` row and a take of a finished entry writing none.
- **CataphractTest binding:** binding checks 26/26 twice (`../../../cataphract-test/units-binding-0.1.77.1/checks-output-0.1.1.9*.txt`);
  lifecycle exit 0 x8. The first build failed "bound member unchanged: UnitPlacement.TryReadTag", hence the
  `TryReadTagTimed` route above. The pin finder lists only CataphractTest as a Units dependent
  ([`dependency-pins.txt`](dependency-pins.txt)).

Not established: installation, G0/S1 with this bundle, the cause of the cold window stalls (A or B) and the size of
the editor warm.

## Agreed with stress-harness (2026-12-03)

- **S1 PERF-02 work stages:** `engine-wait` and `engine-hold` count as our work for (3), for frame attribution (by their
  `lock_frame=`) and in MEASURE lines. They are not counted in the GC-only cost test: a full collection stops every
  managed thread, so a lock wait or hold that spans a GC pause is inflated by the pause, and counting it would leave
  (2a) without cost frames. `hook-slow` is keyed by `frame=`; `prefetch-wait` matches by utc like other art rows.
- **Runner finding:** before every self-test launch the runner SHA-256-hashes all of BepInEx/plugins (about 5,380
  files, 6.9 GiB, every Byzantine page included; run-20261203-155841 runner.log 15:58:46-15:58:58, launch 15:59:03).
  So our page files are in the file cache whenever a self-test game starts, cold machine or not. This independently
  supports section 1: the cold stalls are in the game's own files or the engine. It also means only a read-delay flag
  can exercise our slow-read paths in S1.
- **Read-delay contract (option 2; plugin side in the next Units/Preview build, runner side stress-harness's):**
  - `run_headless -S1ColdReadDelayMs N` (1-2000, S1 only) sets `BYZ_SELFTEST_READ_DELAY_MS=N` in the game child.
  - Each plugin evaluates the gate once in Awake: `Application.isBatchMode`, non-blank `BYZ_SELFTEST_RUN`, `-byz-run`
    with that id, `-byz-scenario` present, `-byz-selftest` present (MamelukVoiceTest's ProbeEnabled minus its S1 test).
  - Acknowledgement row, once per plugin: `BZSTAT schema=1 kind=counter plugin=ByzantineUnits|ByzantinePreview utc=...
    event=read-delay delay_ms=N gate=on|off|invalid`. "invalid" means not an integer in 1-2000, and no delay is applied.
  - Behaviour: `Thread.Sleep(N)` immediately before each page-file open in the shared loader's `ReadCore`, on any
    thread, and in the background file warm. Heraldry and CataphractTest use their own loaders and are not delayed.
  - Optional: a `event=read-delay-summary reads=K slept_ms=T` row at quit, best-effort.
