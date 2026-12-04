# Changelog: Byzantine units (runtime/units)
## 0.1.77.11 main reconciled with the installed line; 0.1.78 Vanguard route context (2026-12-03, built from main 39b94c59, DLL 6B064B9A, installed 18:46, receipt 20261203-184655)

- Main now holds the installed lineage: this source is 0.1.77.10 (`a647ec09`, the Codex fold) plus the one change unique to
  main's 0.1.78/0.1.79 candidates, Sol's 704b442ed (0.1.78 below: Vanguard route rows distinguish global ID, native kit,
  desired/crossbow delay, intent read and assignment; diagnostic only). Merge recorded in
  `runtime/units/recipes/0.1.77.11-main-reconcile/README.md`.
- 0.1.79 below is superseded: its only code change (art-row clock endpoints in the shared `ArtEvidence.cs`) reached the
  line byte-identical through Codex's 817459f3b in 0.1.77.10; its plugin edits were version numbers.

## 0.1.77.10 Codex fold: optional shared troop HUD (default off), #63 diagnostic, Vanguard page 1 prefetch, ghost pump (2026-12-03, installed 18:07, receipt 20261203-180731)

- Built on 0.1.77.9 (289770db); carries 0.1.77.1-0.1.77.9. The 0.1.78/0.1.79 candidates must carry all ten.
- Codex's #64 work, reviewed and folded in, both default off: `Hud.DistinctTroopGroups` (b7d6fe321 + 0a035b217: APIShared
  selected-troop groups, a config entry that starts nothing while false) and the compile-time
  `EnableExperimentalSelectionBar` route (fb39feac4 + 492e31245: SelectionHud* files, excluded from the default build).
- Codex's #63 diagnostic: the Vanguard route record compares the sprite actually assigned (a yellow frame resolves to its
  companion sprite first).
- Vanguard page 1 (alert idle) is now prefetched with page 0 when a Vanguard is armed or placed.
- Carries main's c112a6c13 (builds #68, Astra's Units part of 4bdd3e2cd, landed without a version bump for this build):
  the identity history is bounded by one 8 MiB serialized budget across Add, Save and Load instead of refusing more than
  100,000 rows on load; a new row over the budget is refused before mutation.
- The editor-ghost pump change (Codex editor-ghost-pump-source-1): a ghost page queued when the Byzantine tab opens is not
  uploaded on that same frame.
- Shared FramePhases (`max_wait_site`) and ArtEvidence (raw clock and thread endpoints, from 817459f3b) as in Preview
  0.1.18.12. Record: `runtime/units/recipes/0.1.77.10-codex-fold/README.md`.

## 0.1.77.9 non-blocking unit reads in the paint path; S1 read-delay hook (2026-12-03, staged from a side branch, not installed)

- Built on 0.1.77.8 (d0a52a55); carries 0.1.77.1-0.1.77.8. The 0.1.78/0.1.79 candidates must carry all nine.
- Warm S1 run-20261203-165549 with the 0.1.77.8 rows: the Unity thread waited 2,155 ms in 858 frames for
  EngineInterface.threadLock (Units 810.5 ms in 312 frames, Preview 1,344.9 in 546) and held it 103 ms in 20: the
  engine holds the lock and our paint waits.
- The paint and refresh reads (tag, Sentinel aim band, Vanguard intent and melee variant, Fire Siphoner motion) take
  the lock without waiting. While the engine holds it, this unit's last value of the same read, at most 30 frames old,
  is used (`engine-cached` rows count them); without one the read waits as before. Other threads always wait.
  TryReadTag's body is unchanged (bound by name by CataphractTest and VanguardBalance).
- `hook-covered` rows carry `outside_ms` (paint time while none of our timed phases was open), so a sum of our rows
  need not count the same paint twice.
- S1 read-delay hook (agreed with stress-harness): only in a maintained self-test launch, `BYZ_SELFTEST_READ_DELAY_MS`
  (1-2000) makes every page-file open sleep that long first; one `event=read-delay` acknowledgement row at start.

## 0.1.77.8 cold-session diagnostics; no Unity-thread page read while a background read is pending (2026-12-03, staged from a side branch, not installed)

- Built on 0.1.77.7 (b423a36e); carries 0.1.77.1-0.1.77.7. The 0.1.78/0.1.79 candidates must carry all eight.
- Cold S1 run-20261203-155841 (first editor session after days): five window frames of 245-519 ms each spent in one
  SetBodySprite paint with no art row (no read, wait or upload), beside simulation-tick gaps of the same length. Our
  route reads in that paint take `EngineInterface.threadLock`, the game engine thread's lock.
- Every `lock (engineLock)` in UnitPlacement except TryReadTag is now `using (EngineScope.Enter(engineLock))` (the same
  enter and exit, timed): `engine-wait` and `engine-hold` frame-phase rows give, per frame, how long the Unity thread
  waited for that lock and held it. TryReadTag is bound by name by ByzantineCataphractTest, so its body stays as it
  was; the hook and refresh call it through TryReadTagTimed, which counts the whole call as an engine-lock wait. A paint of 50 ms or more writes `hook-slow` with its phases (select, ready, draw, standing, rest).
- A Unity-thread take that waits for a background read already under way is a `prefetch-wait` art row (it was
  invisible). The first-use fallback no longer reads on the Unity thread while a page's files are queued or being
  read: they move to the front of the read queue after 45 frames, a read file then uploads without waiting for the
  shared per-frame upload, and the synchronous read remains only after 600 frames (a stalled disk).
- When map-editor mode opens, every editor ghost page file is read once on a low-priority background thread (bytes
  discarded, nothing realized), so the Byzantine tab finds them in the file cache.

## 0.1.77.7 PERF-02 editor tab click rows (2026-11-27, staged from a side branch, not installed)

- Built on 0.1.77.6 (531e14a9); carries 0.1.77.1-0.1.77.6. The 0.1.78/0.1.79 candidates must carry all seven.
- S1 run-20261127-172740 frame 5627 took 243.1 ms when the S1 harness clicked the Byzantine editor tab, with 8.9 ms
  of logged Byzantine rows. The tab handler now writes `tab-click` (the whole handler, `tab=byzantine`) and
  `tab-native` (the game's sub-mode, tab report and build-screen setup inside it) frame-phase rows; the stock tab
  handler writes `tab-click` with `tab=stock`. Rows at 2 ms or more only. No behaviour change.

## 0.1.77.6 PERF-02e page buffers reused by size class; newest prefetches first (2026-11-27, staged from a side branch, not installed)

- Built on 0.1.77.5 (cafbb68e); carries 0.1.77.1-0.1.77.5. The 0.1.78/0.1.79 candidates must carry all six.
- S1 run-20261127-163333: one window left, #42 Sentinel 146.1 ms: the just-placed Sentinel needed page 21 (alert) while
  already showing art, so both textures uploaded in that paint (29 ms), and a full GC (heap 1,018 MiB) ran inside the
  same hook call; the frame before had grown the heap by 32.8 MB (the two page-21 buffers). 21 of 39 Byzantine windows
  held a GC (26 in 0.1.77.4); 25 of the 34 frames with 8 MiB+ heap growth sat on a 16 MiB page read.
- The 0.1.77.5 pool reused only exact lengths, and that run read 20 different page sizes: 6-13% reuse on a replay. A page
  file now takes the smallest free buffer at least its length (82-92% on the same replay, fresh page allocation 143-246
  MiB instead of 1,333 MiB per S1); the buffer remembers the file's length, and the hash, header check and upload use
  that length only. Up to six buffers are kept (the largest).
- Pages prefetched for a unit just armed or tagged now go to the front of the realization queue, ahead of older pages
  (ghost pages stay behind), so a new unit's next pages are realized before it needs them.
- One `collector-mode` frame-phase row at install: Unity's GarbageCollector mode, whether the incremental collector is on
  and its time slice (the game's boot.config has gc-max-time-slice=3), so each GC row reads as blocking or sliced.

## 0.1.77.5 PERF-02d editor preview never stock; page buffers reused (2026-11-27, staged from a side branch, not installed)

- Built on 0.1.77.4 (2b266fc9); carries 0.1.77.1-0.1.77.4. The 0.1.78/0.1.79 candidates must carry all five.
- S1 run-20261127-153351 failed "editor placement preview (#2)": the Vanguard placement preview showed the stock
  Skirmisher frame in 4 of 9 samples, because PERF-02b deferred the editor cursor and pixie too. The cursor and the
  placement-preview pixie now never defer: when the Byzantine tab opens, every variant's ghost page is queued for
  realization over the next frames (one upload per frame), and a ghost page that is still not ready is realized
  synchronously in its first paint, as before 0.1.77.3. Placed units keep the PERF-02b path.
- The two remaining over-limit frames (#50 Cataphract 132.6 ms, #67 Hoplite 111.4 ms) each held a full GC (heap 0.93 to
  0.99 GB, about 85 ms). GCs came every 0.5 to 1.3 s while units were placed against 2.3 to 5 s otherwise, with 2 to 7
  freshly allocated 16 MiB page buffers between them. The shared troop-dds loader now reuses up to four page buffers
  (DdsBufferPool); a buffer returns only after Unity copied it, a failed read or hash, or an expired prefetch.
- Frame-phase rows now carry `alloc_bytes` (managed heap growth in the phase), and an `alloc-frame` row marks frames whose
  heap grew 8 MiB or more without a collection, to find what else fills the heap between the full collections.

## 0.1.77.4 PERF-02c frame-phase rows (2026-11-27, staged from a side branch, not installed)

- Built on 0.1.77.3 (PERF-02b, a42568ad); carries 0.1.77.1-0.1.77.3. The 0.1.78/0.1.79 candidates must carry all four.
- Diagnostics only: up to 82 ms of the failing S1 frames fell before the first art-phase row. New `event=frame-phase`
  rows (runtime/startup-art-20261012/FramePhases.cs) for each driver phase (panel, refresh, ticks, late), the frame's
  covered SetBodySprite time, the editor placement call and its native part, each written only at 2 ms or more, and
  GC collection counts whenever they move. No behaviour change.

## 0.1.77.3 PERF-02b first-use pages over frames (2026-11-27, staged from a side branch, not installed)

- Built on 0.1.77.2 (APIShared identities, 01775edf) plus this change; carries 0.1.77.1 (prefetch) too. The 0.1.78/0.1.79
  candidates must carry all three.
- S1 run-20261127-141859 still failed PERF-02 (worst 182 ms) with the prefetch working: the stalling frames realized one to
  four 16 MiB pages on the Unity thread, each upload 6 to 45 ms, and when the first draw came within a frame of the arm or
  placement, the colour file was still read and hashed there (26 to 72 ms).
- A unit or editor cursor that has not shown Byzantine art yet now keeps its stock frame while its page realizes: the files
  are read on the prefetch workers, and at most one texture is uploaded per Unity frame, shared with ByzantinePreview
  (runtime/startup-art-20261012/FirstUseBudget.cs); the driver repaints it when the page is ready. Prefetched first-use pages
  are realized the same way before their first draw. Units already showing Byzantine art keep the synchronous path, so
  there are no held or stock frames mid-animation. After 45 frames a waiting page is realized synchronously as before.
- `[Performance] FirstUseArtBudget = false` restores the 0.1.77.2 behaviour. Visible change to review: the first draw of a
  page can show the carrier's stock frame for a few frames (offline estimate in the recipe).

## 0.1.77.2 APIShared exact troop identities (U-06, APIShared #86) (2026-11-27, staged from a side branch, not installed)

- Built on 0.1.77.1 (PERF-02 prefetch, bcd53564) plus this change only; the 0.1.78/0.1.79 candidates must carry both.
- When the loaded APIShared has `ModApiClient.UnitIdentities` (develop d2c9e9f, 0.76.0), the eight catalog variants are
  registered as `ByzantineUnits` identities (variant ID = key, plus `/loadout` for the three Varangians; carrier = the
  catalog chimp). Each new exact tag (paid Garrison reservation, editor placement) is marked under the engine lock it
  already holds; after each successful load the restored tags are marked at the next native ticks once APIShared
  reports the world ready, up to 16 marks or 0.5 ms per tick. Real multiplayer never marks. A refused or conflicting mark changes nothing.
- The private tags, their save record and every art, voice and stat path are unchanged and stay authoritative.
- APIShared 0.73.4 (installed): the binding refuses, one log line says so, no tick handler is added and nothing else
  runs. Registration is posted to the Unity thread captured in Awake (APIShared requires it). No new hook; SetBodySprite stays on the private hook (the APIShared broker measured slower, FW-26).

## 0.1.77.1 PERF-02 first-use page prefetch (2026-11-27, staged from a side branch, not installed)

- Built from the installed 0.1.77 source (b9413082) plus this change only; the 0.1.78/0.1.79 candidates are not included and must carry it.
- S1 run-20261127-130606 failed PERF-02 with seven placements over 100 ms: each first use of a page read 16 MiB, checked its SHA-256 and uploaded it, colour and mask, on the Unity thread.
- A bounded background store (two below-normal threads, at most six files, untaken results expire after 30 s) now reads and verifies a page's files ahead of use with the same DdsTexture code; ReadVerified takes those bytes, so the upload still receives exactly the bytes that were hashed. A miss reads as before; on a miss the mask is verified in the background while the colour loads.
- Prefetch triggers: an editor button arming a variant (its base bank) and a unit being tagged (its own bank; a Vanguard also queues the shield bank its owner's bags deal next, peeked without dealing). First-use pages from S1: Sentinel 2/21/20, Fire Siphoner 1/0, Cataphract 0/2/1, Vanguard, Icon Bearer and Varangian 0.
- Art, pixels, identities, bags, saves, stats and every integrity refusal unchanged. New evidence: `prefetch-take` art-phase rows for pages whose bytes came from the store.

## 0.1.79 clock/frame interval diagnostics (2026-10-22, source candidate; SUPERSEDED, content in 0.1.77.10)

- Add raw art-operation clock endpoints, frequency and managed thread IDs for future synchronous frame-interval joins. Preserve live elapsed reads, first-Stop timing and the committed Vanguard assignment diagnostic correction.
- Private linked-source qualification: ArtEvidence98 PASS;908 unchanged Guard
  checks carried from the preserved full-run fixture failure; targeted driver44
  PASS after its shared-reader correction. Overlapping earlier checks are not
  added. Two Guard assembly-resolver warnings remain.
- Maintained tests now embed both consumer sources; that portability adaptation
  needs a later focused build/run. Original-project builds, static ABI, guarded
  installation and installed S1 measurement remain pending. Diagnostic overhead,
  actual Unity callback ordering and a cause of slow frames are not established.

## 0.1.78 Vanguard assignment diagnostic context (2026-10-22, source candidate; carried into 0.1.77.11)

- Preserve default gait, speed, artwork and sound behavior. Route diagnostics now
  distinguish the existing global identity, native kit, configured intent and
  assignment result instead of coalescing different units or early unknown rows.
- Retain the exact public Observe signature and the shared first-64-record cap;
  phase/facing still coalesce. Native kit is a coordinate bank, not shield shape.
- Focused actual-source checks passed21 context groups and18 changed route-state
  groups, including old-source suppression RED and bounded allocation/cap checks.
  Installed assignment coverage and author visual/feel acceptance remain separate.
## 0.1.77 configured Vanguard gait intent (2026-10-22, source candidate)

- Select Vanguard WALK/RUN from the active public Roster configured movement intent,
  replacing the transient native delay read in both refresh and assignment paths.
  The configured Crossbowman tier walks; explicitly faster configured intent runs.
- Require exact live Vanguard identity and the guarded public typed contract.
  Missing/inactive/not-yet-owned intent preserves the mapped native fallback.
  Kit, phase, facing, alternate frames and missing-frame behavior are retained.
- Preserve all stats, native writes, DDS direct upload, artwork, sound quarantine,
  targets and S2 verdicts. The focused managed source fixture keeps original-method
  baseline RED and candidate requirements separate from complete Unity/native proof.
- Build, API/ABI, installed observations and author feel acceptance remain pending;
  this version label alone does not qualify or install a correction.

## 0.1.76 direct DDS payload upload (2026-10-22, candidate)

- Upload validated single-mip BC1/BC3/BC7 payloads through the public Unity
  raw-texture API, then Apply(false, true), replacing the SE/Pfim factory on this
  route. Preserve linear=false, including mask textures.
- Retain complete source SHA-256, header/dimension/device/owner-thread checks,
  existing counters/art scopes, returned-texture validation and failure cleanup.
  The verified capture transaction and ordinary capture hashing remain unchanged.
- Borrow the private source array only during synchronous Raw, with finally-based
  unpinning before Apply; retain no DDS buffer, pointer or payload cache. Input
  consumption/no-retention is the public API/cohort contract, not native isolation.
- Existing SE/Pfim factory-profile evidence does not qualify this changed route.
  Original-project production builds, metadata/API/ABI, guarded installation,
  silent installed launch and author acceptance remain separate gates. No measured
  loading-time, memory, GPU or visual improvement is claimed by this source draft.

## 0.1.75 verified DDS capture transaction (2026-10-22, candidate)

- Units and Preview deferred pages retain their original owner read, complete SHA-256,
  header/dimension validation and Upload. Heraldry holds that same private transient
  array through a guarded one-shot transaction and registers the successful upload
  using its already verified identity, avoiding the second capture SHA.
- Keep, capture-time folder context, pair/dimension checks, ordinary CaptureBytes/File
  hashing, team colours and caller texture cleanup remain unchanged. The ordinary
  Heraldry standing/companion loaders keep their existing verification/capture route.
- Source/managed qualification, original-project production build/ABI and installed
  silent launch are separate gates. No loading-time, RAM or visual acceptance follows
  from this candidate entry; no DDS payload cache or supplied-hash public bypass.
<!-- owning-dds-source 0.1.74 2026-10-19 -->

## 0.1.74 owning DDS source preparation (2026-10-19, not installed)

- Bind the exact SE 2.14.3 time contract; preserve the installed Fire manifest/raw socket bytes and defer full DDS page verification to first demand.
- Restore central publication/failure evidence. Separate strict public DDS parsing from the explicitly named source-PNG checker; preserve the committed EditorPixie and stock Cheer corrections.
- The legacy PNG/audio installer is held. Fresh coordinated compiler/QA/native/cohort gates and author acceptance remain pending.


## 0.1.73 editor preview, editor placement voice, selection bar (2026-10-16, not installed)

- #2: the editor's troop placement preview (a pixie, not the cursor; S1 2026-10-15) now shows the armed Byzantine unit's idle frame (EditorPixie, UnitSprites.IsEditorCursor). Hoplite and Border Rider follow with the Preview re-baseline.
- #3: placing a unit in the editor no longer plays its recruitment voice (Sol's 243281aa, ported); paid Garrison recruitment keeps it.
- #64: each Byzantine kind gets its own group on the troop selection bar (SelectionBar; 75 offline checks).
- Offline: UnitsChecks on the re-baselined checks folder. Author in-game verdicts pending for all three.

## 0.1.72 source re-baseline (2026-10-16, not installed)

- runtime/units/src now rebuilds the installed 0.1.71 (178aedb3) from committed source: the r135 compile base plus every IL layer folded in as C# (quiet recipe, R80 dig selector, r139 Vanguard gait, F-07 fire planner, team heraldry, deferred art, BCrypt hash). ParityGate G1 PASS against each archived intermediate and 178aedb3 (docs/issues/rebaseline-20261012/allowlists, runtime/units/parity-allowlist.json); AbiCheck PASS, 0 warnings. One version everywhere: BepInPlugin, the Version const (the startup line said 0.1.68), assembly, file and informational version and info.json were 0.1.71/0.1.68/0.1.69. No behaviour change; installing it needs the author's go.

## 0.1.69 standing color test (2026-10-12)

- Install exact installed0.1.68 managed art callbacks for the author-selected R3 standing/idle test from b2764241ce0b. Preserve the Fire planner, Vanguard gait, all other compiled gameplay/audio and all original art. Add bounded Sentinel arrow-death final-assignment observations. Whole native ABI PASS29/8 pre-existing warnings; author color verdict and death diagnosis pending.

## 0.1.68 Fire Siphoner planner fix (2026-10-11)

- F-07: the Fire Siphoner's stream combat no longer aborts at startup on the SE's own move-order hook at 196280; it requests paths through the SE's named Int64 planner wrapper. Fix from 23e72f29 (reviewed as 0.1.61, never installed), grafted into installed 0.1.67 bytes by fire-graft-0.1.68; all other units, Vanguard gait, Sentinel, audio quarantine and art unchanged.
- 118/118 production startup scenarios pass (installed 0.1.67 fails the same gate with the in-game error); scope 872 methods preserved; incident 4542 assertions; AbiCheck PASS. Author gameplay acceptance pending.

## 0.1.59 Fire planner repair candidate (2026-10-08)

- Committed and offline-tested; not installed. The named SE Int64 planner restores the startup route while retaining exclusive patch guards and callback identity/order/path rechecks. Combat, other units, art, voices, balance and withdrawn attack audio are preserved.
- 118 production composition scenarios, 39 installer fixtures and exact committed frozen SE2.14.1 technical review pass. The shared install awaits dependency approval, a closed game and fresh promotion gates; author gameplay acceptance remains pending. See FIRE_PLANNER_REPAIR_2026-10-08.md.


## 0.1.56 Vanguard R122 installed (2026-10-08)

- Exact-tagged Vanguard melee uses approved R49 thrust, R53 overhead and R69 passing cut. Read the stock A/B/B variant counter; no damage, attack-rate, AI or native memory writes. Keep the native1.6-second attack cadence; remove the thrust's long holds. R69's2.2-second clip is compressed into that cadence for in-game review.
- Approved R119 victory has its own eight-facing private bank for developer Cheer and native celebrate. Cheer runs the complete3.5-second action and restores normal idle; stock Skirmisher idles/Cheer stay unchanged.
- Model-derived team masks retain authored0.94 strength and the production projected shadow. Preserve all installed unrelated atlas rows/pages, including120 blocked-dig frames. Current-model gaits/idles/throw/deaths are outside this scoped export.
- Built from the exact installed0.1.55 source snapshot with a committed Vanguard-only delta;11,408 route cases and828 unrelated compiled methods/173 type layouts pass. Installation and author in-game acceptance must be recorded separately below.
- Installed at06:21 from06a96a26; DLL7EA3C9C9 matches candidate.407 staged and407 installed checks pass;157 unrelated owned files and4045 external plugin/config files hash-preserved. Backup: `backups/vanguard-r122-20261008-062113`. Author live QA pending; later runtime installs must preserve the actual0.1.56 source snapshot in installed.json.

## 0.1.55 attack-reach installed (2026-10-08)

- Correct the reproduced gap between eight fixed aim directions. Visual and contact width cover the entire nearest-facing sector, with a rounded seven-tile cap; no target steering or increased range.
- Keep an explicit attack order while requesting the native path to a firing position with a tile-rounding margin. Correct the hardcoded 11-tile ready check and the native range callback's full EAX return type. Exact identities, target globals, native walking state, readiness/network guards and hook conflict/layout checks protect other units.
- Preserve 834 HP every0.1s, 90% resistance, existing aim art, ignition policy and withdrawn attack sounds. Source/native tests precede installation; live acceptance remains open. See FIRE_ATTACK_REACH_2026-10-08.md for actual deployment state and review limits.
- Installed at05:27 from committed63498534; DLL B94B1B68 matches candidate;407 post-install checks pass. Protected assets/plugins/config retained; rollback20261008-052746-fire-stream-incident. Author live QA pending. Later shared releases must rebase on this installed baseline.

## 0.1.54 installed (2026-10-07)

- Author requested installation; committed candidate2c5b2193 installed at20:35 over exact0.1.53. Damage834 every0.1s, twelve contacts kill default10000HP Spearman (~1.2s exposure).
- Installed DLL matches ED50256E9AF18923BACC5BC64A9B42744B7F679F80C1556B678382260D6DB503;404 post-install checks pass. Protected unit assets, other plugins/config and fixed gun-facing widening AoE are preserved; no custom attack sounds. Author live QA remains open.
- Rollback: backups/20261007-203521-fire-stream-incident. Later shared releases, including pending SentinelR72, must rebase on0.1.54 and bump version so they retain these pulses.
- Evidence: release-receipts/fire-stream-candidate-0.1.54/installed.json and FIRE_PULSE_BALANCE_2026-10-07.md.

## 0.1.54 pulse candidate, NOT INSTALLED (2026-10-07)

- Latest author contract: damage every 0.1 second, enough to kill a Spearman in about 1.2 seconds. Candidate applies 834 HP every four simulation ticks; configured 10000-HP Spearman dies on contact twelve. This replaces the earlier coarse pulses and Slave timing target.
- Preserves installed 0.1.53 gun-facing widening AoE, ignition policy, 90% resistance and attack-audio withdrawal. No art or native hook changes.
- 558 relevant regressions, 404 offline production checks and 17 pinned native cases pass; 739 unrelated methods/158 layouts preserved. Installer refused at initial game-running guard before mutation. Actual runtime remains 0.1.53; installed checks and author QA for this candidate are pending.
- Concurrent Sentinel staging also proposes version 0.1.54 with different bytes. Reconcile/rebase both changes into a uniquely versioned committed runtime before deployment; baseline DLL/receipt guards forbid an overwrite.
- Evidence: runtime/units/FIRE_PULSE_BALANCE_2026-10-07.md and release-receipts/fire-stream-candidate-0.1.54/checks.json.

## 0.1.53 installed (2026-10-07)

- FAILED0.1.52 review: restore eight-facing gun-aligned flames and matching discrete damage cone, remove continuous target steering. Keep widening AoE and seven-tile range.
- Direct damage3000HP per six ticks: observed6000HP Slave dies in two contacts,0.9s from maximum-range release under unobstructed sustained contact. Keep90% resistance/ignition policy and withdrawn attack sounds.
- 558 relevant regressions,404 offline/404 installed checks,15 native cases pass;739 unrelated methods/158 layouts preserved. Author live acceptance pending. Later releases must preserve/rebase on0.1.53.
- Evidence: runtime/units/FIRE_FIXED_FACING_2026-10-07.md.

## 0.1.52 installed (2026-10-07)

- Distance-dependent flame fan: visible width and hit footprint share the same radius, growing from 0.5 tile full width at the nozzle to 4 tiles at seven-tile maximum range. Per-victim damage, resistance and ignition policy unchanged; no custom attack audio.
- Includes previous exact-target aim/HP diagnostics; preserves installed Sentinel R70/Garrison and other units. 10,535 regressions, 404 offline and 404 installed checks pass. Author live QA pending; F-04/F-05 remain open.
- Evidence: runtime/units/FIRE_STREAM_FAN_2026-10-07.md and release-receipts/fire-stream-candidate-0.1.52/checks.json.

## 0.1.51 candidate (2026-10-07)

- F-04/F-05: seven-tile range and separate 2D flame projected through the actual target; bounded target/HP/resistance/stop/draw diagnostics. Raw damage and resistance unchanged; no custom attack SFX.
- Correct zero-emission cancellation before visual sampling. Scoped offline build passes; NOT INSTALLED. Preserve concurrent Sentinel 0.1.50 plan, rebase/audit before install.
- Incident: runtime/units/FIRE_STREAM_INCIDENT_2026-10-07.md.

## 0.1.48 (2026-10-07)

- Sentinel R67 shrinks all actions/patterns by 15% through PPU. Exact Sentinels
  use the native walking condition at the live Crossbowman base speed.
- Play the approved horizontal axe cut through six forward alternate entries,
  retaining native attack order, hit counter and damage cadence. R51 primary is
  preserved for the author's native-timing review.
- Replace confirmed exact-Sentinel fatal spear cues with native axe kill banks
  in their newly appended positional records. Existing Hoplite audio hooks and
  all other voices/reactions remain intact. Four supplied custom strike masters
  are identified for listening; nonfatal custom strikes are not installed.
- INSTALLED from f033dc8b: 404 production checks passed before/after install,
  794 actual-runtime fixture cases and 3,154 roster checks passed. 792 unrelated
  compiled methods / 165 types and unrelated installed assets were preserved.
  Author live travel and native melee acceptance remain pending. No game launch.
  Receipt: art/sentinel/game_ready_r67/install_receipt.json.

## 0.1.47 (2026-10-07)

- Wire the approved Sentinel R66 sprites to the Archer carrier. Exact tagged
  Sentinels select one of seven shield banks by saved global ID; the editor
  ghost uses Chi-Rho. Ordinary Archers retain their native art and behavior.
- Separate alert and relaxed idle appearances, and select the approved direct
  up/down draw from the live target height. Missing private banks retain the
  previous atlas. Approved movement, shooting, axe attacks, celebration,
  climbing and deaths use the native carrier slots; dig/fill uses the author's
  visible stationary placeholder until the shared Hoplite motion is approved.
- State: INSTALLED from b69042fe; 401 offline checks passed before/after install,
  all 780 unrelated compiled methods / 164 types preserved. Author live acceptance
  remains pending. Receipts: art/sentinel/game_ready_r66.

## 0.1.44 (2026-10-04)

- Correct armor-order group validation to test only the low word of the packed
  native flag/tile-link field. A live selected Varangian sharing a tile is no
  longer rejected merely because its high word links another occupant.
- State: INSTALLED from bb2cbdf8. The isolated native selector passed 60 flag/link/hover/owner
  cases. The pinned installed 0.1.43 DLL receives exactly two `conv.u2`
  instructions and version metadata; all 769 other compiled methods are checked
  unchanged. This preserves the latest installed Medium/Garrison integration.
  Native Swordsmen, mixed groups, voices, armor recordings and group-size mixing
  retain their existing rules. Live acceptance remains pending.

## 0.1.38 and 0.1.39 (installed 2026-10-03), 0.1.32 to 0.1.34

Installed by Codex sessions without changelog entries (audit 2026-10-03, finding docs-truth-07). The receipt
runtime/units/installed.json names the source commit and the DLL hash; the commits of 2026-10-02 and 10-03
(voice banks for the Icon Bearer, Fire Siphoner, Cataphract and Varangian; the Fire Siphoner game assembly and
flame test) describe the content. The installing session owes the entries; CONVENTIONS.md section 4 makes them
part of every install from now on.

## 0.1.37 (2026-10-02)

- Add the author's 20 Cataphract R4 recordings: all 19 Knight speech slots and
  one recruitment response, including three refusals of moat work. Cavalry
  cannot dig; no digging behavior is added.
- Exact local Cataphract identity selects the custom voice. Ordinary Knights
  retain their native speech. Recruitment uses verified paid reservations or
  exact editor placement, main-thread identity checks, cooldown and unload cleanup.
- Master to the same -14 LUFS median target as the roster. Compare every decoded
  clip with its WAV master using the production parser. Add optional installation
  and release packaging, plus a backed-up installer for only the DLL, metadata
  and new bank.

## 0.1.36 (2026-10-02)

- Add the author's 19 Fire Siphoner recordings: all 18 Agrenadier speech slots
  and one recruitment response. Exact local Fire Siphoner identity selects the
  custom voice; ordinary Fire Throwers keep their native speech.
- Recruitment plays for exact editor placement or a verified paid Garrison
  reservation, with a main-thread identity recheck, cooldown and unload cleanup.
- Master the set to the roster's -14 LUFS median target, keeping duration and
  relative delivery. Offline checks compare every decoded clip to its WAV master.
- Include the optional bank in normal installation and release packaging.

## 0.1.35 (2026-10-02)

- Replace the September Varangian takes with the author's 20 October recordings.
  Add his recruitment response on exact editor placement and verified paid Garrison
  reservation, with main-thread identity recheck, cooldown and unload cleanup.
- Vanguard and Varangian retain the shared armor pack, clip selection and volumes.
  Armor sound distribution changes await the author's stock Swordsman comparison.
- Offline checks compare all 20 decoded recordings to their new WAV masters and
  verify the closed native speech table and recruitment route.

## 0.1.31 (2026-09-29)

- **Vanguards scoop up enemy pitch as the Demolisher does** (the author, 2026-09-29: "they'll also
  automatically scoop up pitch like Demolisher's"; DESIGN.md e81837e; the lead's go for route (c),
  tracker 812a58b). Built at parity with the Demolisher's handler FUN_18017CF50, state 0x82
  (`src/VanguardPitchScoop.cs`, `src/PitchScoopRule.cs`).
  - **Trigger:** automatic.
    - Enemy pitch, dormant (1) or part-scooped (10), with no other unit scooping the tile.
    - On the tile he stands on: idle states 0, 8 and 11, not during dig or fill work.
    - On the tile he walks onto: state 101, not on the first step of a path longer than 2 unless the
      move has ended.
    - There is no search radius.
  - **Scoop:** state 0x82, inert in the Skirmisher's handler (DEC:212545-212547), driven each game
    tick with the Demolisher's writes (DEC:215738-215766).
    - Delay 3, so the unit loop steps the counter every 4 updates.
    - The dig and fill frames, slots 768-887, played 15 down to 1: the installed atlas, so no art step.
    - FX_MOAT_DIG once a pass.
    - Pass 2 sets the pitch to 10 and pass 5 to -1 for the pitch manager, each with the tile redraw
      FUN_1800E3B90: about 7.5 s a tile.
  - **Then:** the next enemy pitch tile among the 8 neighbours, straight ahead first (the order at RVA
    0x3124D0), so a ditch is cleared tile by tile. Then on to where he was walking, or idle.
    - A chained walk that ends without a scoop also resumes (DEC:215286-215293).
    - One difference from the Demolisher: a chain begun standing ends standing, where his code would
      walk back to the first chained tile [inferred].
  - **Never stranded:** every tick, any Skirmisher-type unit in state 0x82 without a live scoop goes to
    state 0, idle, with one log line. That covers a loaded game, the switch off, a lost tag, an error
    and multiplayer's absence of the driver.
    - The scoop is singleplayer only, and nothing is written in multiplayer.
    - An order during a scoop wins.
  - **Native calls:** the positional sound FUN_180002960 and the tile redraw FUN_1800E3B90 run only on
    the pinned CrusaderDE.dll with their first 48 and 64 bytes checked. The pitch, tile, team and move
    order go through the Script Extender's APIs.
  - Config `[Vanguard] ScoopPitch = true`. Every 30 s while they change, the log counts tiles
    scooped, chain steps, resets, scoops started, walks resumed and interruptions.
- `NativeGuard` holds the CrusaderDE.dll pin and the byte checks that the fire hook and the scoop
  share. The fire hook's checks are unchanged.
- `UnitPlacement.IsTagged(global, variant)`; `UnitPlacement.Vanguard` is internal again.
- Checks:
  - the scoop's numbers, states, frames (all in 768-887), pass steps, a simulated tile (removed after
    about 300 updates, 5 dig sounds);
  - the fill table and neighbour order against the DLL, and the two native calls' bytes;
  - 30 GameUnit fields at their native offsets, computed from the Script Extender's metadata, and the
    pitch record's layout;
  - FX_MOAT_DIG = 0x45, and the stranded-unit, multiplayer and config source guards.
  - The 0.1.30 check now forbids writing a unit's tribe command; the scoop only reads it.
- Also since 0.1.30 in the exported sources: 55effc3, the record of the 0.1.30 install.

## 0.1.30 (2026-09-29)

- **Vanguards dig and fill moats again** (the author, 2026-09-29: "I've changed my mind, they will
  dig"; DESIGN.md e81837e, reversing 0.1.24).
  - The moat guard no longer runs:
    - no Post-phase withholding of dig and fill orders;
    - no sweep;
    - `UnitPlacement.WithholdMoatOrders`, `StopVanguardMoatWork` and `IsTaggedVanguard` are gone.
  - `src/VanguardMoatGuard.cs` is renamed out of the build to `VanguardMoatGuard.cs.bak.v0.1.29`.
    It saved nothing, so saves need no change.
  - Tagged Vanguards now take dig and fill orders as their Skirmisher carrier does.
- **Varangians still do not dig, with no code.** The native tribe order gives dig and fill only to
  the types in its switch (DEC:166441-166451), and the Swordsman (0x1B), the Varangian's carrier, is
  not one of them.
- `MoatRule` keeps the native numbers, still checked against the Script Extender's TribeAICommand. Its
  comment now says nothing acts on them.
- Checks:
  - the moat guard is out of the build and no source touches a unit's tribe command;
  - the four members the separate ByzantineVanguardBalance plugin binds are kept, read from the built
    DLL: the static `UnitsPlugin.placement`, `UnitPlacement.IsReady`, the single
    `TryReadTag(int, out int, out UnitVariant, out int, out int)` and `UnitVariant.Key`.
  - The member checks for the order event and GetUnits, which only the guard used, are gone.
- Also since 0.1.29 in the exported sources: 928891a, the record of the 0.1.29 install.

## 0.1.29 (2026-09-28)

- **The aura's fire hook, to the lead's conditions** (the lead's go for option A, arriving after
  0.1.28 was installed; `src/FireDamageHook.cs`).
  - It now also requires the loaded CrusaderDE.dll file's SHA-256 to be FBCB9319... (the module's
    path from GetModuleFileNameW, hashed once at startup), besides the fire routine's hash and the
    unpatched site bytes.
  - The 256 hashed bytes hold no base relocation, so that hash does not depend on the load address.
  - With no tagged Icon Bearer on the map, a burn now costs one check (`IconBearerAura.HasSources`),
    before the unit check.
  - Nothing thrown in the callback reaches the native routine, not even from logging. ECX changes
    only after every check passes.
  - The 30-second count line adds the burns checked and those whose unit failed the check.
- **Upstream draft** `SE_REQUEST_DRAFT.md`, not posted (the lead asks the author first). It asks for:
  - a fire damage event from the Script Extender's existing fire hook;
  - the Healer event's `HealerUnitId`, which is always 0 (UnitHealByBedouinHealerEventArgs.cs:16
    assigns it to itself);
  - an event for the player-power area damage (FUN_1800cd630 into FUN_1800dd6c0, DEC:118751,
    118801, 128308), which subtracts HP past every damage event.
- Checks: the DLL pin against the installed CrusaderDE.dll, the one-check early return and the
  catch-all in the callback.
- Also since 0.1.28 in the exported sources: 3f9773f, the record of the 0.1.28 install.

## 0.1.28 (2026-09-28)

- **The Icon Bearer's aura** (the author: "make the Icon Bearer's Aura make troops more resistant to
  Fire and Arrows, and give them a fairly large radious"; DESIGN.md 92fcf88; the lead's values, each
  one constant in `src/AuraRule.cs`).
  - Every unit of a tagged Icon Bearer's owner within **11 tiles** of him, the Icon Bearers included,
    takes **30% less damage from arrows** and **30% less from fire**, once however many Icon Bearers
    are in range. Singleplayer only; his healing is unchanged.
  - 11 tiles is the Fire Thrower's attack range (`gProjectileAttackRangeTiles[0x22]`, RVA 0x2DA978;
    a circle in FUN_18019b630, DEC:233931-233947). The stock Healer heals within 4 (FUN_18018de10,
    DEC:225243). The test is a circle on fine positions, 88 units, height ignored.
  - Arrows: projectile types 1 and 0x18, all bow shooters. Crossbow bolts stay unchanged.
  - Fire-weapon hits (the fire ballista's bolt, type 0x14 with +0xE4 = 1; oil, embers and pots if
    they reach the event) go through the Script Extender's projectile damage event
    (`src/IconBearerAura.cs`). It takes the victim and projectile IDs from the plain Pre event, the
    values the native function received, because the Ex event reads them from stack slots
    [unverified], and it logs how often the two disagree.
  - Burns from standing in fire go through one native routine that no event reaches. A RedBird context
    hook of our own at RVA 0x1924DC, the HP subtraction in FUN_180192400, lowers ECX, the burn
    (`src/FireDamageHook.cs`; config `AuraLowersBurns`, on by default: the lead's approval, tracker
    655ec78). It installs only when the routine's bytes hash as in CrusaderDE.dll FBCB9319 and the
    site is unpatched. Each burn's unit must resolve through `TryGetUnitById` to the hooked record.
    Otherwise burns stay stock.
  - Icon Bearer positions are read once per game tick. Every 30 s while they change, the log counts
    the arrow hits, fire-weapon hits and burns lowered.
- **The aura circle** (`src/AuraRing.cs`, `src/RingGeometry.cs`): while an Icon Bearer is selected, a
  thin ring of his team colour at 35% opacity traces the 11 tiles around him and follows him.
  - It is cut at every tile edge and each piece drawn in its tile row just above the ground
    (sortingOrder -20000 + 49 x row + 1): over the ground, under the units.
  - It follows the tile heights and skips building tiles.
  - `UnitsDriver` gained a LateUpdate so it draws after the game moves the units.
  - Config `AuraCircle`.
- `UnitPlacement.CollectIconBearers`: the tick's list of live exact-tagged Icon Bearers.
- New references: RedBird 1.5.0 (Abstractions, Core, X64, Backends.NativeX64), Iced and
  Microsoft.Extensions.Logging.Abstractions, all from the Script Extender's folder.
- Checks: the aura's numbers, circle test, rounding, hit types, owner and no-stacking rules; the
  circle's grid mapping, its cuts at tile edges and its 15.6 x 7.8 ellipse; the fire site's hash,
  bytes and uniqueness in the installed CrusaderDE.dll, clear of the Script Extender's own patch; and
  every Script Extender and game member the aura uses.
- README: the aura section and test; the Vanguard idle-clip note now says the installed atlas has
  the clips.
- Also since 0.1.27 in the exported sources: 5f0c3f1, the record of the 0.1.27 install.

## 0.1.27 (2026-09-28)

- **The full install after tonight's art.** The game has run "0.1.23" (a77b4e4) since 17:51, with
  newer atlases swapped in art-only. This build brings the plugin code from 0.1.24 and 0.1.26:
  - tagged Vanguards do not dig or fill moats (0.1.24);
  - the building attack's hit lands on the full thrust (0.1.26, state 107).
- **Cataphract: cataphract-helper's FINAL 642cbf3 on the Kenchoo horse**, built by carrier-measure
  (sources head f38a000, 30 inputs):
  - room in the barding, with the rider's legs outside; gold helmets; the team cloak and the
    teardrop shield;
  - 1,568 frames + 512 in-betweens, every block complete. Team colour in 3,903,636 pixels: the
    cloak, the plume, the pennon and the shield's face;
  - the four steel coats and the four gold coats rebuilt from this base with the current gold
    recipe (d857718), so the gold provenance check passes again;
  - gear: sheffrator's helmet and shield, and the ornate mace (f38a000 fixed the gear record, which
    had named the helmet for the shield);
  - a new button.
- **Tab pictures regenerated** with `tools/build_editor_menu_art.py` for the seven units whose art
  changed since 0.1.20: the Vanguard, the Cataphract, the three Varangians, the Sentinel and the Icon
  Bearer. Team-coloured parts show untinted in these stills, as before.
  - The Hoplite and Fire Siphoner pictures rebuild byte for byte.
  - The Border Rider's picture stays as it was: its atlas has uncommitted changes in the working
    tree (another agent's work in progress).
- **Carried in full, installed art-only since 0.1.23:** the Vanguard's look 2 and its follow-up
  c7dfe46, the three Varangian loadouts, the Sentinel's look 2 (85baebf) with its dig and ladder
  follow-up 184b445, and the Icon Bearer's banner (fab89bd, hook 4b70b50). Their buttons, which the
  art-only installs left alone, come in with this install.
- Also since 0.1.26 in the exported sources: the records of those art-only installs (dad9d2f,
  f005ea9, 16776ab, 73793e3, 47b484b). The 0.1.26 entry missed two from its own window: d0bab7e (the
  Vanguard's art-only record and the installer's one-update history fix) and 00d536c (the Sentinel
  double-cadence preflight).
- The separate ByzantineVanguardBalance plugin (6bee277) and the live-slice probe (6bd47f7) bind
  four private members of this plugin by name. 0.1.27 keeps all four unchanged:
  `UnitsPlugin.placement`, `UnitPlacement.IsReady`,
  `UnitPlacement.TryReadTag(int, out int, out UnitVariant, out int, out int)` and
  `UnitVariant.Key`.

## 0.1.26 (2026-09-27)

- **Tagged Vanguards: the building attack's hit now lands on the full-length thrust**
  (`src/SlotRemap.cs`; the lead's request via hoplite-actions).
  - State 107 plays the thrust's slots 512-639 (table 0x320FF8, phases 1-16, 2 updates each).
  - It sounds the hit when its counter reaches 7, on phase 8 (DEC:213262-213273). That is the held
    pull-back, while the blade meets the target on phase 12.
  - Each request in state 107 now draws the phase 4 later, wrapping 13-16 to 1-4. The sound comes
    on phase 12 and the loop keeps its order. The end-of-pass frame, which is phase 1's slot, shows
    phase 5.
  - Melee (106) uses the same slots and stays native. The per-frame re-check covers those slots, so
    a switch between 106 and 107 on the same image repaints at once.
- The remap log names each correction ("building attack", "alert idle", "relaxed idle
  end-of-pass", "celebrate") through `SlotRemap.Describe`.
- The checks cover every Skirmisher request in every state, and one full pass of the building attack.
- Not installed. The next full install carries it.
- Also since 0.1.25, from other agents, none compiled into this plugin's DLL:
  - 4c84ede: the art installer takes the Icon Bearer and full Sentinel builds.
  - 45edea2: the record of the cadence-matched Sentinel jog install.
  - 5f81a7e and 8c32e8d: runtime/shared stats drafts (ExactUnitStatsRuntime, DefaultMeleeRow,
    ProjectileDamageRatio). ByzantineUnits.csproj does not compile them.

## 0.1.25 (2026-09-27)

- **Vanguard art: look 2 with the relaxed idles** (carrier-measure's atlas from hoplite-actions'
  FINAL e4655ce, tools c859136, sources head 4602c74):
  - the look-2 gear (kite shield, Magpie sword, sulitsa javelins and the war helmet) and the aimed
    throw;
  - loop B of each idle kit is now a relaxed stance: the javelin upright at his side, or the sword
    pointed down;
  - the three occasional idle clips in slots 2428-3195: the javelin spin (16 phases), the glance
    at the sword (32) and the practice swing (32).
  - 3,032 frames + 512 in-betweens, every block complete. Team colour in 3,652,515 pixels: the
    shield's leather and wood, the coat's shoulders and the skirt. A new editor button from the
    look-2 guard.
- This is the first build with clip frames to reach the game. Relative to the installed "0.1.23"
  (a77b4e4), it also brings the moat rule (0.1.24).
- No plugin code change. The other commits since 0.1.24 in the exported sources change tooling
  and ByzantinePreview, not this plugin's DLL:
  - 69989fb, cbdddb4 and b142244: `install_unit_art.ps1`, `rollback_unit_art.ps1` and their
    checks, for one-unit art QA installs.
  - 9176da5: the record of the Sentinel grounded-jog QA install.
  - a3f0330, 58ca4c5, 81da48b, 15408b0, 5ecc4c0 and 53e2523: ByzantinePreview sources (the
    Hoplite movement trace, ladder and rest routes, and the Cheer menu). The checks scan them.

## 0.1.24 (2026-09-27)

- **Tagged Vanguards no longer dig or fill moats** (the author: "These guys also won't be able to
  dig moats"; `src/VanguardMoatGuard.cs`, `src/MoatRule.cs`).
  - The native tribe order (FUN_18011e960, the Script Extender's `c_game_tribe_issueorder_withtarget`)
    first moves the whole group (DEC:164538 and 166432), then gives dig (6) or fill (7) to every
    member that can dig (DEC:166413-166456).
  - In the Script Extender's Post phase of that order, still before any unit updates, each tagged
    Vanguard in the group gets back command 3, "move here". So it walks with the group and stands,
    as a Swordsman does in the same selection. Stock Skirmishers keep the order.
  - A sweep about once a second catches moat work that came another way, such as a save made while
    a Vanguard was digging. The command becomes 3, and a dig or fill state ends as the dig handler
    itself ends it (counter 0, state 0), only at the end of a tile step.
  - Both parts write only exact tagged Vanguards, save nothing new, and stay off in multiplayer.
- The checks cover:
  - the rule's numbers;
  - the Script Extender members it uses (`TribeR3EventHooks.OnTribeIssueOrderWithTarget`,
    `GameTribeManagerAPI.GetUnits`, `TribeAICommand` 6 and 3);
  - the Post-phase-only and multiplayer gates, and the exact-tag write path.
- Not installed.
- Also in this version: other agents' commits after 0.1.23 that kept the version number.
  - b4c29e5: exact-tag armor order accents for the Vanguard and Varangian.
  - cbd1396: the accents fail open.
  - 20a04a3: canonical Cataphract gold recipe hashes.
  - 8ba1137: native Varangian order cues and the selected tribe.
  - a77b4e4: building and wall orders with owned-tribe validation.
  - 71ef000, 2292f56 and 654f22b: records and docs.
  - The "0.1.23" installed at 17:51 was built from a77b4e4, not from 79db9b6.

## 0.1.23 (2026-09-27)

- **Idle clip seams follow hoplite-actions' rule (abe580f):**
  - a clip is exactly 16 or 32 phases (one or two whole passes of loop B);
  - its phase 1 is loop B's first pose, drawn in place of loop B's phase 17;
  - its last phase leads into that pose as loop B's phase 32 does, and loop B's phase 17 follows it.
  So no frame is doubled or held at either seam. Other lengths are off: the checks fail them and the
  plugin does not play them.
- **Fixed: the idle loops' end-of-pass frame.**
  - Every pass of the Skirmisher's idle loops ends with one update of phase 1, loop A's first frame.
    The tables at RVA 0x3210B0 and 0x3210D8, read from the installed CrusaderDE.dll, are 1-16 and
    17-32, each followed by 0, and at the 0 the handler draws image facing + 0x3D9 (SkirmisherUpdate
    case 11, DEC:213022).
  - In 0.1.21 and 0.1.22 that frame counted as leaving the relaxed idle, so no clip would ever have
    started. It would also have flashed the on-guard pose between relaxed passes.
  - Now, in state 11, it shows loop B's first pose (`src/SlotRemap.cs`), or a playing clip's current
    phase, and it neither steps nor ends a clip. The per-frame re-check covers those slots.
- The checks simulate the idle as the game drives it, end-of-pass frames included, with the clip
  lengths as made (16, 32, 32). The remap log names the new correction "relaxed idle end-of-pass".
- Not installed.

## 0.1.22 (2026-09-27)

- **Tagged Vanguards in the alert idle (state 8) now always draw loop A, in both kits**
  (`src/SlotRemap.cs`).
  - Natively, state 8 plays loop B for even unit indices (CARRIER_SKIRMISHER.md, "Which loop
    plays"). Loop B is now the relaxed posture of state 11, with its clips, so a loop B request in
    state 8 (1112-1239 or 1368-1495) draws the same step of loop A, 128 slots earlier.
  - Loop A, the relaxed idle and every other state stay native.
  - An even-index unit that turns from relaxed to alert on the same image gets loop A through the
    per-frame re-check, which now covers the Skirmisher's loop B slots.
- The remap log line names this correction "alert idle" instead of "celebrate".
- The checks cover:
  - every state and slot of the Skirmisher file;
  - state 0 keeping the choice;
  - the relaxed-to-alert transition with and without a clip playing.
- Not installed.

## 0.1.21 (2026-09-27)

- **Occasional relaxed-idle clips for the Vanguard** (`src/RelaxedIdle.cs`, `IDLE_CLIPS.md`).
  - In the relaxed idle (Skirmisher state 11) a tagged Vanguard now and then plays a clip: the
    javelin spin with the javelin kit, or the glance at the sword or the practice swing with the
    sword kit.
  - A clip starts at the seam of idle loop B and holds its last pose until the next seam.
  - A unit waits 3-8 loop passes (6-16 s) between clips. The waits and picks come from its global
    ID, and nothing is saved.
  - Alert, a kit change or any other request stops a clip at once.
  - Inert for now: no clip frames exist yet, so the Vanguard still plays loop B.
- The Vanguard's atlas may now hold slots 2428-3195 above the carrier's 2427, one 32-phase,
  8-facing block per clip. The loader accepts them for the Vanguard only.
- The offline checks cover:
  - the layout and the schedule, simulated over 80 units and 300 passes;
  - clips stopping, and falling back to loop B;
  - clips reported per atlas as absent, whole or incomplete (incomplete fails).
- Not installed. The lead asks the author before any install.
- Also in this version: other agents' commits after 0.1.20 that kept the version number.
  - c6ccf45: the native page sound on the Byzantine editor tab.
  - 5b27d8b: the polished spear-shield tab images.
  - 57bebf7: Cataphract appearances balanced over saved 56-unit cycles.
  - b794563: a check of the Cataphract gold atlases' provenance before install.

## 0.1.20 (2026-09-27)

- The Byzantine tab's unit pictures (`assets\menu_*.png`) are regenerated from the rebuilt art with
  `tools\build_editor_menu_art.py`, so the tab shows the new gear. Eight pictures change: the
  Sentinel, Vanguard, Cataphract, the three Varangian loadouts, the Icon Bearer and the Fire
  Siphoner. The Hoplite's and the Border Rider's come out byte-identical, and the four tab images
  are unchanged. The offline tab mock (`review\editor_byzantine_tab_mock.png`) is redrawn from
  them.
- The script now reads the Fire Siphoner from `identity_units\FireSiphoner`, the atlas the
  installer uses since 0.1.19.
- The pictures are stills, so the team-coloured parts show their untinted grey: the Vanguard's
  shield face and the Cataphract's plume.
- No code change.

## 0.1.19 (2026-09-27)

- Fire Siphoner art rebuilt in metal brass (carrier-measure's atlas from icon-helper's ee02fc2,
  with the render-time look of 102abb9): a polished brass helmet, a softer brass coat and the thin
  B2 arrow in the arrow death. 1,256 frames + 128 in-betweens, every block complete (walk, melee,
  throw, idle and the three deaths); a new editor button from the new art.
- This is the Fire Siphoner's first identity atlas, so it now loads from
  `identity_units\FireSiphoner` instead of the older `units\FireSiphoner` build, which stays in
  place unused.
- No team colour on the Fire Siphoner (the checks decode 0 red mask pixels, matching the manifest).
- All six units now carry their rebuilt art. No code change.

## 0.1.18 (2026-09-27)

- Icon Bearer art rebuilt in metal brass (carrier-measure's atlas from icon-helper's 31d946b): a
  polished brass helmet, a softer brass coat that no longer blows out to white, and the procedural
  spathion. 1,344 frames + 256 in-betweens, every block complete (walk, run, idle, the blessing and
  the three deaths); a new editor button from the new art.
- No team colour on the Icon Bearer (the checks decode 0 red mask pixels, matching the manifest).
- No code change.

## 0.1.17 (2026-09-27)

- Sentinel art rebuilt with the author's downloaded gear (carrier-measure's atlas from
  sentinel-bow's 5dcde32): the recurve bow with strung arrows and a quiver, iedalton's hand axe
  (melee only) and a steel helmet; the bow is stowed for the dig and the ladder climb, and the
  celebrate no longer passes the bow through the body. 1,623 frames + 256 in-betweens, every block
  complete including the dig, ladder climb and fall; a new editor button from the new art.
- The celebrate's three end-of-pass frames stay packed at 640-642, so the 0.1.3 celebrate
  correction still draws them.
- No team colour on the Sentinel (the checks decode 0 red mask pixels, matching the manifest).
- No code change.

## 0.1.16 (2026-09-27)

- Vanguard art rebuilt with the author's downloaded gear (carrier-measure's atlas from
  hoplite-actions' 7851301): sulitsa javelins, the Magpie sword, the mypPi kite shield and a steel
  helmet, and the throw starting from the ready hold. 2,392 frames + 512 in-betweens, every block
  complete including the dig, ladder climb and fall; a new editor button from the new art.
- Team colour on the kite shield's leather and wood; the boss and rim stay metal (mask strength
  0.76; the checks decode 1,722,883 red mask pixels, matching the manifest).
- The javelin blocks show the three-javelin kit and the sword blocks the empty-handed kit, as
  before; separate two- and one-javelin atlases are still to come.
- No code change.

## 0.1.15 (2026-09-27)

- Cataphract art rebuilt with the author's downloaded gear (carrier-measure's atlas from cavalry's
  88df4d4 and cataphract-helper's c816765): face-mask helmet with a plume, barding, a triangular
  pennon and the ornate mace. 1,568 frames + 512 in-betweens, every block of both families and
  both deaths complete.
- First team colour in our atlases: the plume and the pennon take the owner's colour (mask packed
  at strength 0.76; the checks decode 197,896 red mask pixels, matching the manifest). Everything
  else stays untinted.
- The four horse coats (Bay, Black, Iron Grey, Chestnut) are regenerated from the new base with
  Sol's coat pass and pinned to its manifest; they carry the same team masks.
- No code change.

## 0.1.14 (2026-09-27)

- Varangian art rebuilt with the author's downloaded gear (carrier-measure's atlases from
  varangian-gear's 3a1d5fc): polished steel helmet, toned-down lamellar, and the Danish axe
  loadout's crossings fixed. All three loadouts keep 1,056 frames + 128 in-betweens with every
  block complete, no team colour, and new editor buttons made from the new frames.
- The sword and shield loadout's sword model is not licence-verified yet, so the tester release
  keeps that loadout's earlier art; this local build uses the new art.
- No code change.

## 0.1.13 (2026-09-27)

- Border Rider editor button rebuilt by Sol from the shadowed horse atlas (ef0837a;
  `tools/build_editor_menu_art.py` reproduces it). 0.1.11 had installed it from Sol's working tree;
  0.1.12, built from the commit, still carried the earlier shadowless button.
- Varangian voice checks no longer read the WAV masters from outside the build export; from the
  repo they still compare byte for byte (044a05f, voice-route; checks and README only).
- No other change.

## 0.1.12 (2026-09-27)

- Varangian voices, by voice-route (c10ba73): tagged Varangians of the local player speak with
  their own recorded lines from `VarangianVoices.dat` (19 clips), through ByzantinePreview's speech
  route (its `ByzantineVoiceBridge`), so this needs a ByzantinePreview build with c10ba73.
  Without the pack or that build, Varangians keep the Swordsman voice.
- install.ps1 builds and installs from a clean git archive of the commit, never from the working
  tree (f7a4236); the offline checks now prove team colour from the mask pages themselves and the
  dry run shows "team colour in N pixels" per unit (76ef44f).
- No art change.

## 0.1.11 (2026-09-27)

- The native Map Editor Byzantine tab has ten unframed full-body unit buttons,
  including direct buttons for all three Varangian loadouts. Its spear shield
  uses separate 60×70 normal, hover, active and disabled artwork matched to the
  game's faction tabs.
- Cataphracts draw one of four horse coats per player from a saved shuffled bag.
  The source atlases preserve all frame tables, team masks and silhouettes.
- Built and checked offline; live editor and recruitment QA remains.

## 0.1.9 (2026-09-26)

- Art picked up from carrier-measure's rebuilds (48975db8), now with the shared moat digging,
  ladder climb and ladder fall:
  - Vanguard from `identity_units/Vanguard` (was `units/Vanguard`): 2,392 frames + 512
    in-betweens, every block complete.
  - Sentinel: 1,623 frames + 256 in-betweens, every block complete; the shared ladder fall
    replaces the earlier one at 984-1047.
  Every animation block of all six units' carriers now has our art.
- Also carries Sol's editor-tab follow-up 3d38c5f (restore native troop visibility, expose menu
  availability), which landed after 0.1.8 without a version bump; see `EDITOR_MENU.md`.
- No code change of mine. Dry run only; not installed, not tested in game.

## 0.1.8 (2026-09-26)

- Sentinel celebrate: request 643 in state 7 (pair 3's end-of-pass request, also pair 0's phase 1)
  draws phase 1 of the live facing pair (`r_Direction & 7` halved, as the Expansion mod's Archer
  route reads it); other states and a missing frame keep 643. A unit showing 643 is repainted
  when its facing changes.
- Art picked up from carrier-measure's rebuilds (e12270b): Cataphract with both shared deaths
  (1,568 frames + 512 in-betweens, every block complete) and Icon Bearer with its three deaths
  (1,344 frames + 256 in-betweens, every block complete).
- Dry run only; not installed, not tested in game.

## 0.1.7 (2026-09-26)

- Native-size Byzantine Map Editor troop tab with the Hoplite and Border Rider as external
  callbacks from ByzantinePreview, by another agent (9e446de, 1783b80); see `EDITOR_MENU.md`.
  Not installed, not tested in game.

## 0.1.6 (2026-09-26)

- Icon Bearer art picked up (carrier-measure's brass atlas, `identity_units/IconBearer`, 768
  frames + 256 in-betweens): walk, blessing (heal), idle and run complete; the three deaths keep
  the native frames. Its editor button is now enabled, so all eight buttons have art.
- Sentinel art now comes from carrier-measure's rebuild in `identity_units/Sentinel` (1,399
  frames + 256 in-betweens) instead of `units/Sentinel`: celebrate is complete, with phase 12 of
  facing pairs 1-3 at 640-642, which the 0.1.3 remap draws for requests 688-690 in state 7.
  Ladder climb and moat digging keep the native frames, as before.
- No code change. Dry run only; not installed, not tested in game.

## 0.1.5 (2026-09-26)

- Celebrate corrections judge a request by the state that owns the image: state 0 (deciding,
  writes no image, ArcherUpdate DEC:183387-183510 and KnightUpdate DEC:188285-188314) keeps the
  previous state's choice. Without it, the end of every cheer pass flipped the last frame back for
  one update (a Knight at facing 7 to the first melee frame).
- The Sentinel's end-of-pass move (640-642 to 643-645) no longer needs the state gate: that end
  request is the only native request of those slots.
- Offline checks for both. Dry run only; not installed, not tested in game.

## 0.1.4 (2026-09-26)

- Art source preference: each atlas comes from `runtime/preview/out/identity_units/<unit>/` when
  that folder holds it, else from `runtime/preview/out/units/<unit>/`, never a mix; `button.png`
  from the same folder, else the other. The offline checks choose and verify the source, and the
  dry run names it, any source left unused, and the button's source. Ready for carrier-measure's
  rebuilt Sentinel in `identity_units/Sentinel/body_archer/`.
- install.ps1 `-ArtRoot` (dry runs only) to test the plan against another art folder.
- Dry run only; not installed, not tested in game.

## 0.1.3 (2026-09-26)

- Celebrate corrections (new `src/SlotRemap.cs`), each only for a tagged unit in its live
  celebrate AI state:
  - Cataphract (Knight, state 3): requests 481-576 and 1201-1296 draw the authored 480-575 and
    1200-1295, so every cheer frame shows its own facing (CARRIER_KNIGHT.md, Celebrate). Melee
    keeps 576 and 1296.
  - Sentinel (Archer, state 7): the end-of-pass requests 640-642 draw phase 1 of their facing pair
    (643-645) instead of stock art; phase 12 of facing pairs 1-3 (688-690, idle slots) draws
    640-642 once those frames are in the atlas, and phase 11 (684-686) until then
    (CARRIER_ARCHER.md, Celebrate; DEC:183869-183878).
- A unit showing a remappable request is repainted when its AI state changes the choice, because
  the game does not repaint an unchanged image number.
- Offline checks for both (146 passed). Dry run only; not installed, not tested in game.

## 0.1.2 (2026-09-26)

- Cataphract art picked up (carrier-measure's partial atlas, 3 pages, 1,184 frames + 512
  in-betweens): walk, gallop, idle, celebrate and melee complete for both Knight families (mace and
  lance); the shared deaths 1440-1823 keep the native frames. Its editor button is now enabled. No
  code change. Dry run only; not installed, not tested in game.

## 0.1.1 (2026-09-26)

- Editor buttons: a two-line name (Fire Siphoner, Icon Bearer, the Varangian loadouts) gets a
  22 px picture instead of 26 px, so both lines fit in the 50 px button. Not installed, not tested
  in game.

## 0.1.0 (2026-09-26)

- New plugin `ByzantineUnits`, separate from ByzantinePreview: exact-identity Map Editor route
  (StartMapperItem/PlaceMapperItem detours and `OnUnitCreate` tagging by `r_GlobalId`), saved under
  `ByzantineUnits.Identities`, and a SetBodySprite hook that draws only on tagged units.
- Eight editor buttons in a collapsible "Byzantine" group on the troop tabs: Vanguard, Sentinel,
  Fire Siphoner, Cataphract, Icon Bearer and the Varangian's Danish axe, sword and shield, and
  one-hand axe loadouts.
- Art ready at this version: Vanguard, Sentinel, Fire Siphoner and all three Varangian loadouts.
  The Cataphract and Icon Bearer buttons stay disabled until their atlases exist.
- install.ps1 with `-DryRun`, rollback.ps1, offline checks (132 passed). Built and offline-checked
  only; not installed, not tested in game.

## 0.1.57 Sentinel R77 (2026-10-08)

- Export the approved planted R76 archery chain for level, upward and downward
  shots across seven shield patterns and eight directions. Preserve the native
  projectile event; hold archery ready between shots only for the exact living
  Sentinel with a living ranged target. Reset on movement, melee, death, cheers,
  identity/tick changes and session lifecycle changes.
- Restore the original eight-second alert/relaxed idle cadence at all facings.
  Include the approved accelerated R72 horizontal axe swing and Varangian R4
  overhead. Preserve Crossbowman walking speed, 85% scale, native axe kill sounds
  and the authorized stationary dig/fill placeholder.
- Rebuild exact installed 0.1.56 sources against the already maintained official
  SE 2.14 and BepInEx 5.4.23.5 bundles. Retain the audited native read semantics;
  update the two obsolete production metadata assertions to exact UInt16 types
  and offsets. No Fire Siphoner gameplay correction is included.
- Verify every new sprite crop/mask, all legacy rows/pages, compiled lifecycle
  and unrelated methods, full staged/installed production checks and whole-install
  ABI/native-site checks. Hold the shared install lock, journal the result, and
  preserve an exact rollback. Author in-game acceptance remains pending.


##0.1.58 Sentinel R78

Correct native retained-image draw/aim/release/decision handoffs. Preserve approved animations/native timing/walking/audio/atlas. Sentinel paid contract20gold/bow/leather; companion recipe17000HP and16/14 melee. Author live acceptance pending.


##0.1.58 Sentinel R78

Correct native retained-image draw/aim/release/decision handoffs. Preserve approved animations/native timing/walking/audio/atlas. Sentinel paid contract20gold/bow/leather; companion recipe17000HP and16/14 melee. Author live acceptance pending.

Installed2026-10-08:0.1.58 froma37dcd6c88a2 onofficialSE2.14.1;112056 installed routing/407 production/compiled values andwhole23-assembly ABI pass.20gold/bow/leather,17000HP,16/14melee;4273 protected files/atlas preserved. Exact rollback andreceipt recorded;no game launch,liveauthor QA remainsopen.
## 0.1.66.1 Sentinel R82 installed (2026-10-10)

- Install approved rear-left belt axe attachment for64-pose dig/reverse filling, seven shield patterns/eight facings. Retain actual Vanguard0.1.66 DLL and all62832 other animation rows/25 texture pairs; reviewed atlas unchanged.
- Supersedes uninstalled0.1.60.4 plan after concurrent Vanguard install. Fresh full dependencies/whole-install ABI/compiled selectors and protected-file checks pass; exact predecessor rollback in art/sentinel/game_ready_r82/install_receipt.json. Author in-game acceptance pending.

