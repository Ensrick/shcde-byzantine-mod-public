# Source re-baseline plan: Units, Preview and the speed writers on SE 2.14.1

2026-10-12. Repo shcde-byzantine-mod HEAD 756ea49e (main). Read-only investigation (Claude workflow: three tracers plus a synthesizer that re-ran the key checks); nothing was installed and the game was not launched. Tracer output: [TRACES.json](TRACES.json); scripts: [scripts/](scripts/).

**Status: A1 GO** (author, 2026-10-16, answering "may I start the Units/Preview source re-baseline? It covers the plan ..., parking other sessions' conflicting working copies on a preserve branch (renamed, not deleted), and freezing IL installs to Units, Preview, Icon, Roster and Hoplite until it lands": "Go"). Each install still needs its own go. Progress 2026-10-16: A2 posted in WORK_LOG (freeze + option (a) asked of Sol; no answer yet); A3 preserve branch preserve/wt-20261012 (001f8516, 126 files verified); phase B done: step 5 Roster (9d6f40fc, 24476bdd: G1 PASS A1+A7), step 6 Hoplite (G1 PASS A1+A7 + one pinned review of the shared StatProfile table, dead code under the installed cfg), step 7 Icon (G1 PASS A1 + one pinned review of Plugin.Paint); ParityGate gained A7 (dependency reference version) for builds made before SE 2.14. Phase C done: Units 0.1.72 rebuilds installed 178aedb3 (G1 PASS against da5e9f37, eb57a0a5, 9773471b, c86d8818, d94b66b9, ce2c5759 and 178aedb3, all machine-verified; G2 PASS 0 warnings); phase D done: Preview 0.1.13 rebuilds installed 4f4908f8 (G1 PASS against 3655b786, 78cadf0e, df670476, 4f4908f8, steps 19+20 gated together; 2 pinned reviews of no-op conv.u2; G2 PASS 0 warnings). Allowlists: runtime/*/parity-allowlist.json and docs/issues/rebaseline-20261012/allowlists. Found on the way: LangVersion preview (FrameArt field keyword) rebinds SequenceEqual to MemoryExtensions (pinned to Enumerable at 5 sites); working-tree builds pick a stale SHCDESE 2.14.0 from nested check bin/ folders and embed the LF sockets resource, so every gate builds from git archive. On top: Units 0.1.73 (#2 pixie ghost, #3 editor bark port, #64 selection bar; UnitsChecks 488/489, the 1 FAIL is the pre-existing Vanguard team mask) and Preview 0.1.14 (#2, #3). Next: G4 (reproducible release build, rollback dry run) and the install with the author's go; G3 windowless comparison after it. The IL-install freeze stays until then. Step G is done: `tools/abi/ParityGate` (schema 2, self-test 80/80, 2026-10-13); section 2 lists what changed from the first draft.

Goal: every installed Units, Preview and speed-writer DLL rebuilds from committed source (`tools/abi/build_plugin_from_commit.py`, git archive) with installed behaviour preserved. After that, the fixes for PERF-02, V-15 and P-12 land as ordinary source diffs.

## 0. Spot-checks run in this session

| Claim the plan depends on | Check | Result |
|---|---|---|
| Installed bytes are the ones the tracers traced | SHA-256 of the plugin DLLs; install journal (411 lines) | Units 178AEDB3, Preview 4F4908F8, Garrison 6E40723B, Roster 754C3A81, Hoplite 52242C82, Icon E3B90F33, Heraldry CBF9E74F, legacy VanguardBalance 3FF8A29A (in the plugins root). The last Units/Preview install is journal line 406 (15:59:29); later lines are LandscapeAnimals only. PASS |
| A committed compile base exists for Units | Re-ran `provenance/units/scripts/repro66.py`: git archive 940052eb (`art/vanguard/game_ready_r135/baseline_source` + `game_ready_r137/src`), dotnet build against the live SE 2.14.1 | `da5e9f37d73a7f6f...`, byte-identical, exit 0. PASS |
| V-15 fill is in that base and in the installed DLL | `git show 940052eb:art/vanguard/game_ready_r137/src/UnitsPlugin.cs` :215-224; installed decompile UnitsPlugin.cs:250-260 | `if (candidates[i].Normal[slot] == null) candidates[i].Normal[slot] = vanguardBase.Normal[slot]` (also for Alternate) is present in both. PASS (the fill is at :222-223 at 940052eb) |
| IL-layer sources are committed and unchanged since install | `git diff --name-only <install commit> HEAD`, minus .json/.md, for startup-art (0fcff847), startup-hash (a5a35016), team-heraldry (b2764241), quarantine (ff3cefd2); `git cat-file -e` for 13 inputs | No code drift. All inputs exist at HEAD: DeferredArt.cs, UnitsLoader.cs, PreviewLoader.cs, FastHash.cs, HeaderOnly.cs, Graft.cs, units-quiet-recipe.json, QuietPageTransition.cs, r80 SentinelMeleeAnimation.cs (78 lines) and Tool.cs, fire-graft-0.1.68/Fire.cs, FireSiphonerPlanner.cs, r50 Helper.cs. PASS |
| PERF-02 decodes on the main thread | HEAD `runtime/startup-art-20261012/DeferredArt.cs`: GetSprite/GetMaterials -> EnsureFrame -> LoadTexture under `lock(gate)` | ReadAllBytes + SHA256 + `Texture2D.LoadImage` + 7 `new Material` on the caller (render) thread; installed decompile UnitSprites.cs:980 has the IsUsable guard. PASS |
| r139/src is r137/src plus additions | diff r137/src vs r139/src at HEAD | UnitPlacement +19 lines, UnitSprites +22, VanguardGait.cs new. PASS |
| Units fold scope | r135 csproj:22-26; diff of snapshot vs HEAD runtime/shared and fire-siphoner-flame | Units compiles `src/*.cs` + shared/HorseCoatState.cs, CataphractVariantState.cs + fire-siphoner-flame/FlamePlan.cs. The snapshot's shared files equal HEAD's (only checks/.gitignore differs), and the csproj differs by the version line only. The fold replaces `runtime/units/src/*.cs` and the version, nothing else. |
| Preview snapshot vs HEAD | `diff --strip-trailing-cr` of `runtime/preview/out/spear_audio_r4/runtime_snapshot/runtime/preview/src` vs HEAD | CORRECTION: 4 files differ only in line endings (HopliteAppearanceArt, HopliteLadderRoute, HoplitePlacement, SpriteSwap), not 3. Real changes are in 3 files: LordAppearanceRoute (82 diff lines), LordOptionsSelector (24), PreviewPlugin (3). Only the two Lord files are byte-identical between working tree and snapshot. The working-tree PreviewPlugin.cs (ffedbcf8) is NOT the compiled one (snapshot 5d706888). |
| One shared stats file cannot match both Roster and Hoplite | LogOutput 0adbc14b:983 (Hoplite HP=False), :1032 (Roster Hoplite key HP=True) | CONFIRMED. The StatProfile in ByzantineHopliteBalance is dead code and Roster's is live, so a waiver (W1) is needed. |
| BZSTAT can serve as the parity signal | grep in 0adbc14b | 0 BZSTAT lines. Parity uses the existing startup lines, and BZSTAT is added after parity. |
| Troop-DDS collides | runtime/troop-dds-20261012/design/PROVIDER_BASELINES.json:8,19; METHOD_MIGRATION_SITES.json:11893,34770; CHANGELOG.md:5 (Units 0.1.72, Preview 0.1.13); WORK_LOG.md:1389 (open Sol claim) | CONFIRMED. The DDS transform is pinned to 178aedb3/4f4908f8. |

A build from ported HEAD source would add one type that is not installed: `GarrisonReceiptBridge.<>c__DisplayClass23_0` (legacy GoodsMatch). The fold drops it, which matches what is installed.

## 1. Decision

Do not port `runtime/units/src` at HEAD. It is 0.1.50-era source, about 11 installed layers are missing from it, and it would bring the quarantined sounds back. Instead, re-baseline each plugin onto the committed source its installed bytes were compiled from. Then fold each IL layer in as plain C#, in install order, and gate each layer against the exact intermediate DLL it produced. Fold in place, so each plugin keeps one tree. The 0.1.50 Units tree stays in history at 40426427.

| Plugin (installed) | Committed compile base | Layers to fold, in order (intermediate DLL = gate target) |
|---|---|---|
| Units 178aedb3 | 940052eb r135 `baseline_source/runtime/units/src` + r137/src (= da5e9f37, reproduced) | L1 quiet recipe ff3cefd2 + L2 R80 dig selector 958b21f1 (-> eb57a0a5); L3 r139/src overlay 84ecbb54 (-> 9773471b); L4 F-07: keep HEAD FireSiphonerPlanner.cs/Range.cs 40426427 (-> c86d8818); L5 heraldry b2764241, 5 sites (-> d94b66b9); L6 DeferredArt 0fcff847, 4 sites (-> ce2c5759); L7 FastHash a5a35016, 3 sites (-> 178aedb3); L8 version unify |
| Preview 4f4908f8 | e3f697ee `runtime/preview` + snapshot Lord blobs (c00f6ae8, 68d41a38, PreviewPlugin 5d706888) + SE 2.14 port: 8 CS errors fixed plus 10 `(byte)` casts, mirroring AbiMigrate R1-R3 (-> 3655b786) | R50 Helper.cs 9fd6e0f7 (-> 78cadf0e); heraldry, 4 sites (-> df670476); DeferredArt + PreviewLoader, 5 sites (-> 48115a0c); FastHash + HeaderOnly, 4 sites (-> 4f4908f8); version unify |
| Roster 754c3a81 | Untracked `runtime/roster-balance` + working-tree shared/stats files (all 8 match `installed.json` baselineSourceInputs) | R78 constants: Sentinel 17000/16/14 at ExactUnitStatsRuntime.cs:61-63 (recipe a37dcd6c `checks/Program.cs:37-51`), Version 0.1.4 |
| Hoplite 52242c82 | 0.3.0 HopliteBalancePlugin.cs (367b5861, committed only as the overlay `art/hoplite/speed_scale_r1/runtime_patch`) + committed shared file | none; waiver W1 |
| Icon e3b90f33 | HEAD `runtime/icon-bearer/src` (rebuild IL-identical to 6c421265) | heraldry: AttackArt.Texture, AttackArt.Dispose, Plugin.Paint (b2764241 Graft.cs); version 0.1.8 |

The P-12 Sentinel speed writer, SentinelGameplay.OnUpdate, comes with the Units base: its IL is unchanged between c59ff364 and 178aedb3. The installed preserved predecessors live in `BepInEx/plugins_archive/abi-migration-<stamp>`; for example, eb57a0a5 is in -20261011-131029 and ce2c5759 is in -20261012-155910.

Out of scope:
- Garrison 6e40723b: no source for 4ccaccd7 survives, its rally code needs fork-only APIs, and it is not on the path of any of the three issues. Open a separate issue.
- Legacy ByzantineVanguardBalance 3ff8a29a: not rebuilt. It stays disabled (cfg Enabled=false, LogOutput 0adbc14b:1043). Archiving it is its own install and needs the author's go.

## 2. Parity gate

**G1, static (new tool, Claude-owned `tools/abi/ParityGate`, Mono.Cecil).**
- Inputs: the installed or intermediate DLL (by SHA-256), the candidate DLL, and a per-plugin `parity-allowlist.json` committed beside the csproj.
- Checks:
  - Type and member inventory equal. Compiler-generated members are matched by their owning method, not by ordinal.
  - Per-method normalized IL equal: short/long opcode forms, local slot order, display-class ordinals and token numbers are normalized. Start from the tracers' normalizer in [scripts/ilnorm.py](scripts/ilnorm.py).
  - Assembly references equal. Units and Preview keep the hard ByzantineTeamHeraldry reference, and no new `BepInDependency` is allowed.
  - Custom attributes equal except version attributes.
  - String literal set equal except version strings.
  - Deliverable: an ilspycmd decompile diff stored in `_work/rebaseline-<date>/`.
- Every residual difference must match one allowlist entry (member + difference kind + reason, no wildcards; one entry covers one difference). The classes as built (allowlist schema 2; the tool's README is authoritative):
  - A1: declared version changes only (`versions: [{from, to}]`), at the known places: assembly identity, AssemblyVersion/FileVersion/InformationalVersion, the BepInPlugin version argument, and exact tokens in literals. A changed BepInDependency minimum or TFM is not A1.
  - A2: `public` -> `internal` on named types, only if a build needs it (the Preview tracer did this; the reason is [unverified]). The tool cannot prove a type is only a linked helper.
  - A3: AbiMigrate R1/R2 owner shapes, machine-checked. Any other body under A3 gives verdict REVIEW (exit 3) unless the entry pins the reviewed diff by `reviewedDiffSha256`.
  - A4: W1, ByzantineHopliteBalance `StatProfile..cctor` only, numeric stat arguments only (not array sizes, indexes or enum arguments). Hoplite cfg has Health/Melee/ArrowBolt=false (0adbc14b:983), and Roster owns Hoplite HP (:1032).
  - A5 (new): leftovers of the IL injectors: unreferenced `*.CompilerMetadata` support types, and `[CompilerGenerated]`/InitOnly on one side of an accessor whose body is equal. `<*PrivateImplementationDetails>` classes are merged by content with no entry.
  - A6 (new): patch shapes no C# reproduces (dead loads + pops; `dup` instead of a reloaded local), compared as expression trees with side-effect order kept.
- Fold builds pin SDK 9.0.311 with a `global.json` (rollForward disable): SDK 9.0.102 already changes iterator Dispose codegen in Units. The report records the compiler from the PDB and the host SDK; the r135 base builds without a PDB, so the fold receipt records `dotnet --version`.
- Self-test (`tools/abi/ParityGate/tests/selftest.py`, 80/80, re-run 2026-10-13 00:30 from a fresh folder):
  - da5e9f37 vs the repro: PASS; the attribution of every installed layer pair (L1-L7, Preview R50 to FastHash) matches [TRACES.json](TRACES.json).
  - Planted changes (constant, literal, call target, added method, swapped branch, marshalling, CLASS vs VALUETYPE, attribute order, type forwarders): FAIL.
  - Ported HEAD (rebuilt with port214.py) vs 178aedb3: FAIL with the 31-type gap (the only added type is the GoodsMatch display class).
  - A review fold of L1+L2 from committed sources against eb57a0a5 differs only in Drive and passes with one A6 entry, which settles the QuietPageTransition question below.

**G2, ABI.** `tools/abi` AbiCheck against SE 2.14.1 (SHCDESE B170F163) must PASS, with warnings a subset of the installed DLL's (Units has 2 shared-site warnings).

**G3, runtime.** Only for the standalone Units and Preview installs. Needs the install lock, a journal entry and the author's go, and runs windowless per CONVENTIONS section 10.
- Run one baseline session on the installed bytes and one candidate session, same save and driver. Preserve both logs with SHA-256 (CONVENTIONS 9.11).
- Compare the normalized multiset of lines (timestamps, UTC, ms, versions and hashes stripped) from Byzantine units, Byzantine preview, roster, Hoplite, Icon Bearer and the ABI guard. Required lines:
  - "Vanguard: nine paints on two shield shapes loaded" (V-15 bank)
  - deferred-art ReadyNotice and ArtStatistics counts
  - Hoplite "carrier delay=2, target delay=1" (0adbc14b:986)
  - Roster arm lines (:1032-1040)
  - IBDIAG stages (:987-990)
- Re-key `runtime/units/checks/fire_session_gate.py` (keyed on the DLL hash since 58ebdabd) to the new Units hash.
- Visual and feel verdicts stay with the author. They are not required for parity once G1 passes.

**G4, release.** Build with `build_plugin_from_commit.py`, which gives a byte-reproducible hash. The receipt's sourceCommit is the fold commit. Do a rollback dry run (`tools/abi/rollback_abi_migration.py`) before the install.

Fallback for any layer that fails G1 twice: commit the ilspycmd decompile of that installed member as its source, then re-run G1. It is our own assembly. The fallback does not help the A6 shapes (recompiling the decompile does not give the patch's loads + pops or `dup`). The committed QuietPageTransition.cs does compile to the installed helper (ParityGate review fold, above).

Per-step entries the gate run showed (README "Shapes and classes per step"): step 9 one A6 entry for `VanguardPitchScoop::Drive`; steps 12 and 18 A6 for the heraldry graft methods, writing a site with an effectful sprite value through a local first; steps 13 and 19 A5 for the FrameArt getters, their backing fields and the `ByzantineStartupArt.CompilerMetadata` types, and A2 for DeferredArt/DemandLoader; steps 14 and 20 A5 for the `ByzantineStartupHash.CompilerMetadata` types. Folding L1 needs `#pragma warning disable CS0649, CS0169` in SentinelGameplay (no IL change). `tools/abi/build_plugin_from_commit.py` does not pin the SDK yet; that is part of step 8.

## 3. Steps, in order (solo, sequential)

**A. Coordination (no code)**
1. A1, author go on:
   - this plan;
   - the dirty-path parking in A3;
   - a freeze on IL installs to Units, Preview, Icon, Roster and Hoplite until D ends;
   - keeping the heraldry R4 colour test and its reference unchanged for parity (OWNERS "NEEDS AUTHOR RULING" row).
2. A2, claims and messages:
   - WORK_LOG claims (Claude): runtime/units/src, runtime/preview/src, runtime/roster-balance, runtime/hoplite-balance, runtime/shared/ExactUnitStatsRuntime.cs, runtime/stats, runtime/icon-bearer/src.
   - Agree with Sol (WORK_LOG.md:1389): troop-DDS (a) waits and lands as a source change on the new trees (preferred; its OWNERS scope is art-loading surfaces only) or (b) installs first and becomes one more layer to fold. Also settle version numbers, since DDS claims Units 0.1.72 / Preview 0.1.13.
   - Notify the Lord owner (Codex) that the installed Lord files are being committed.
3. A3, preserve other sessions' uncommitted work:
   - Put it on branch `preserve/wt-20261012`, built in a separate worktree with `-c core.longpaths=true`, without touching the shared checkout. It covers:
     - runtime/units/src/GarrisonReceiptBridge.cs (M) and GarrisonEquipmentContract.cs (??), Oct-4 copies that differ from the installed R78 V2 contract;
     - runtime/preview/src: HopliteAppearance, HopliteAppearanceArt, LordAppearanceRoute, LordOptionsSelector, PreviewPlugin, SpriteSwap (.cs);
     - runtime/hoplite-balance/** (6 M), runtime/stats/** (5 M), runtime/shared/ExactUnitStatsRuntime.cs, runtime/roster-balance/** (??);
     - a copy of the ignored Preview snapshot `runtime/preview/out/spear_audio_r4/runtime_snapshot`, the only copy of the compiled PreviewPlugin.cs.
   - With the go, park the conflicting working-tree copies that the folds replace: rename to `.bak.wt-20261012`, no deletes.
   - Commit by pathspec through `tools/git/rowcommit.py`. Never use `git add -A`.

**G. Gate tooling**
4. Write ParityGate and the allowlist format, then run its self-test. Done 2026-10-13 (80/80).

**B. Speed writers (unblocks P-12)**
5. Roster commit 1: commit the untracked project and the three working-tree shared/stats files (5a008561, 048d12be, 09559f6b) as they are. Commit 2: fold the R78 constants and 0.1.4. Then G1 vs 754c3a81, which should leave A1 only.
6. Hoplite: commit 0.3.0 into `runtime/hoplite-balance/src` with the matching csproj and installed.json. G1 vs 52242c82 with W1.
7. Icon: fold the 3 heraldry methods and 0.1.8. G1 vs e3b90f33 (A1, plus the IBDIAG label that still prints 0.1.7, 0adbc14b:987).
   - These three builds are IL-equal under A1/W1, so no standalone install is needed. The first P-12 change installs from the new source with the G1 report attached.

**C. Units (unblocks V-15 and the Sentinel/Vanguard P-12 ownership moves)**
8. Base: r135 src + r137/src. The stop-point build must reproduce da5e9f37.
9. L1 + L2 (quiet: OnMelee emptied, ctor text, PitchScoop SoundAt, EditorPanel -> QuietPageTransition; R80 selector). G1 vs eb57a0a5.
10. L3: r139/src overlay. G1 vs 9773471b.
11. L4: HEAD fire files and the Fire.cs version. G1 vs c86d8818.
12. L5: heraldry at UnitArtLoader.Load, LoadTexture, UnitSprites.ReleaseGhost, SetBodySpriteHook, TryDrawStockCheer, plus the reference, with no BepInDependency. G1 vs d94b66b9.
13. L6: link `runtime/startup-art-20261012/DeferredArt.cs` + UnitsLoader.cs; rewire UnitArtLoader.Load -> DemandLoader.Load, the FrameArt getters, and the IsUsable guard. G1 vs ce2c5759.
14. L7: link FastHash.cs/HeaderOnly.cs; use `FastHash.Create` in AtlasManifest.Sha256, DeferredArt.LoadTexture and DemandLoader.ReadPage. This is the shared DeferredArt.cs, and Preview got the same retarget at 4f4908f8. G1 vs 178aedb3.
15. L8: one version in BepInPlugin, const Version, AssemblyVersion and info.json. Then G2, G3, fire-gate re-key, G4, and install with go.

**D. Preview (needed for PERF-02: the measured stall is the Hoplite body page in Preview, _work/critical-20261012/evidence-2043 lines 1850-1901)**
16. Base: commit the snapshot Lord blobs and the SE 2.14 port. G1 vs 3655b786.
    - Fix the 8 errors: BorderRiderPlacement.cs:118; ByzantineVoiceBridge.cs:121-122; HopliteAudioRuntime.cs:136,150-151; LordAppearanceRoute.cs:129,157.
    - Add the `(byte)` casts: BorderRiderPlacement.cs:94,194; HoplitePlacement.cs:78,101; LordAppearanceRoute.cs:203; HopliteMovementTrace.cs:101.
    - These line numbers are from the tracer [re-check against the committed Lord blobs].
17. R50: fold Helper.cs into 5 types: ForGlobal, IsCompleteAtlas 480, PreviewCatalog dig max 479, Refresh/RefreshDigTrack, SetBodySpriteHook/TryDigSlot. G1 vs 78cadf0e.
18. Heraldry, 4 sites. G1 vs df670476.
19. DeferredArt + PreviewLoader (linked): FrameArt getters, PreviewArtLoader.Load, HopliteAppearanceArt.Release, IsUsable guard. G1 vs 48115a0c.
20. FastHash: HopliteAppearanceArt.Preflight (HeaderOnly x2) and VerifyHashes. G1 vs 4f4908f8.
21. One version (replacing DLL 0.1.12 / info.json 0.1.10 / csproj 0.1.8). Then G2, G3, G4, and install with go.

**F. Where the fixes then land (not part of the estimate)**
- **V-15:** `runtime/units/src/UnitsPlugin.cs`, the shield-bank fill (r137 :215-224); the author rules on reject vs fill-from-current-model.
- **P-12:**
  - StatProfile rows in the shared file (Sentinel :62, Vanguard :64-67, Icon :88);
  - BZSTAT registry, profile and counter lines (CONVENTIONS 9) in Roster, Hoplite (also remove the counter gate at HopliteBalancePlugin.cs:82), Icon and SentinelGameplay;
  - the Hoplite target needs the author's ruling (docs/issues/unit-speed-20261012/REPORT.md:56).
- **PERF-02:** the linked DeferredArt.cs (EnsureFrame/LoadTexture). Move the read and hash off the render path and budget LoadImage per frame, or adopt the DDS loader. Add the 9.8 timing lines. One edit ships Units and Preview together.

## 4. Steps that touch other owners

| Step | Owner | Needed |
|---|---|---|
| A2, C15, D21 | Sol (troop-DDS, OWNERS DDS row, WORK_LOG.md:1389) | Agree on order and version numbers. The DDS transform pins 178aedb3/4f4908f8 and will not apply to a rebuilt DLL. |
| D16 | Codex (Lord) | Notice only. The bytes have been installed since 10-03; no behaviour change. |
| C12, D18 | Team heraldry (NEEDS AUTHOR RULING) | Author: keep the R4 colour test in source for parity. |
| B5 | Varangian (Codex): its speed and stats come from the shared runtime | Notice. The re-baseline changes no value. Later P-12 row changes for the three Varangian kits are Claude's per OWNERS but should be announced. |
| F (P-12) | Cataphract (Codex), MountedHybrid (Sol, needs ruling) | Declaration of native/state ownership only, no edits in their code. |
| A3 | Unknown earlier sessions (Oct-4 Garrison contract copies, Preview Hoplite edits) | Preserve branch + the author's go to park. |

Not touched: Knight, Mameluke, Navy, animals, landscape, Garrison.

## 5. Risks

1. **Allowlist masks a real change.** Mitigations: per-member entries only, the planted-change self-test, and per-layer gating against the exact intermediate DLL, so each difference is attributed to one layer.
2. **Troop-DDS race.** If Sol installs an IL layer during C or D, every later G1 target moves. The freeze in A1 and the agreement in A2 are preconditions, not courtesies.
3. **Shared checkout.** 19 dirty paths sit inside the target folders. Landing without A3 either fails or clobbers another session's work. Use pathspec commits only, through rowcommit.
4. **One shared file, three assemblies.** ExactUnitStatsRuntime.cs compiles into Roster, Hoplite and legacy Vanguard. W1 covers Hoplite. Legacy Vanguard is not rebuilt; if someone rebuilds it later, it picks up the new table.
5. **DeferredArt is shared.** After linking, any edit ships to Units and Preview together, so version and install them as a pair.
6. **Parity preserves known hazards on purpose:**
   - the heraldry hard reference without a BepInDependency (load-order effect [unverified]);
   - the Preview R50 raw unit reads (int[14..16], ushort[446]; AGENTS rule 4);
   - the 16-bit owner reads in the r137 Vanguard Assign code (whether the old high byte was ever nonzero is [unverified]).
   - File issues for them. Do not fix them inside the re-baseline.
7. **Not byte-identical to installed.** The installed DLLs are IL-patched, so G1 is a semantic comparison. Every new build is byte-reproducible from its commit, and that hash becomes the next baseline.
8. **SE or BepInEx changes mid-work.** All gates pin SHCDESE B170F163; stop if it changes.
9. **Version noise.** Stale strings (Units const 0.1.68, IBDIAG 0.1.7, Preview info.json 0.1.10) must be normalized in G3 and unified once in C15/D21.
10. **Installs are shared-game writes.** Each one needs the install lock, a journal entry, AbiCheck, a rollback archive and the author's go. Never install while the game is running.

## 6. Estimate

One work step = one edit + build + gate run.

| Phase | Steps |
|---|---|
| A coordination | 3 |
| G gate tooling + self-test | 2 |
| B Roster 2, Hoplite 1, Icon 1 | 4 |
| C Units base, 7 layers, version/install | 8 |
| D Preview base+port, 4 layers, version/install | 6 |
| **Total** | **23** (+ about 2 fallback decompile-commits if a recipe does not reproduce) |

Author touchpoints: 1 go on the plan and parking, plus 2 install goes (Units, Preview). One agreement with Sol.

Critical paths: P-12 roster and Icon rows after A+G+B = 9 steps. V-15 after A+G+C = 13. PERF-02 after A+G+C+D = 19.
