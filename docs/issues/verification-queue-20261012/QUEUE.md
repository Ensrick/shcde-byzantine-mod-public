<!-- Verification queue for the author directive of 2026-10-12: "Work through every open issue on the project that remains unverified one at a time, and then if it requires a human to verify it's working, come back and get me." -->
> Built by a read-only triage workflow (7 chunk triagers, 7 adversarial verifiers, harness design + review, queue builder), Claude Opus 5.5. Critical issues have since been filed: CRIT-FREEZE = PERF-02 (#61), CRIT-ART-MIX = V-15 (#62), CRIT-SPEED = P-12 (#63). HC-0 D1 (background runs) is answered by the author's directive and CONVENTIONS.md section 10. Progress is tracked in PROGRESS.md.

# Byzantine work queue (Claude-owned rows), built 2026-10-12, about 20:50

**State when this was built** (read-only checks this pass):
- **The game is running now.** `Stronghold Crusader Definitive Edition.exe` is pid 10280 (about 3.8 GB); SE Awake at 20:43:27.234 (LogOutput.log:31). It started after Astra installed LandscapeAnimals 0.2.2 under the lock (journal 20:40:24-20:41:04) for an "author-requested game review" (WORK_LOG tail). Treat it as the author's session. No harness run and no plugin or config write until it exits.
- **The 19:06 author log is overwritten in the game folder.** LogOutput.log now has 1201 lines, mtime 20:44:27. Every "LOG19:06 :N" citation below refers to the preserved copies in the scratchpad: `evidence/LogOutput_20261012_1906.log`, `fire/...`, `LogOutput_1906.log` (all sha256 215198668d55c7435e6c...), plus `evidence-20261012-1906/{LogOutput.log, Player.log}`.
- **This launch repeated the startup dump pair (PERF-01).** Dumps at 20:43:29.991 (46 MB) and 20:43:57.846 (188 MB), the same pattern as 17:26 and 19:06. SE Awake to `ViewModel Linked [SEMainMenuContainer]` took 34.4 s (LogOutput.log:31 to :1149), against 30.2 s at 19:06.
- **Install lock:** free (`byzantine-install.lock.released`).
- **Sol's BC7/DDS troop-art claim is still open.** WORK_LOG.md:1389; commits 24a97bcd..4caf5d89, the last at 20:37. Not installed.
- **The three critical issues have no GitHub issue yet.** The newest open issue is #60. They are referenced below as CRIT-FREEZE, CRIT-ART-MIX and CRIT-SPEED.
- **One conflict between chunks is resolved:** the Icon Bearer burn counter. LOG19:06 :1280 reads 0, but :1687 reads "Burns checked while an Icon Bearer was on the map: 47" alongside "0 tagged Icon Bearer(s)". So the counter defect from the fire-balance chunk stands (decompile all.cs:4398). The border-icon verdict "no inconsistency" read only :1280.

## 1. Totals

| Measure | Count |
|---|---|
| Row instances across 7 chunks | 263 |
| Unique IDs (14 cross-chunk duplicates removed: I-01..I-11, P-10, D-03, FWP-D2-01) | 249 |
| Codex-excluded IDs, total | 61 |
| - inside the 249 (P-04, P-07, FWP-U-36a, FWP-U-37b, and 20 systems rows) | 24 |
| - family-skipped (U-CAT 9, U-VAR 10, U-LORD 6, L-01/02, C-01..03, R-01..07) | 37 |
| Claude/shared rows in scope | 225 |
| **Accepted (author verdict on the current installed version)** | **0** |
| Closed (V-11, V-12, V-13 author-rejected/deleted; I-03 at source scope) | 4 |
| Deferred/withdrawn by author (sound quarantine 2026-10-09, V-04, G-02, C-FOG-01, X-COAST-02, X-EXPANSION-01, GH#59) | 29 |
| Superseded/duplicate (verified under another ID) | 25 |
| **Open** | **167** |

The 0 accepted already reflects three reversals. U-HOP-01 lost "accepted": the verdict predates the 0.99 scale and the R50 pages. C-NAVAL-01 (Codex) lost it too: that verdict was on 0.1.6, and 0.2.8 is installed. F-07's verdict is on 0.1.68, and 0.1.71 is installed.

**Open rows by verification mode** (final, after every adversarial reclassification):

| Mode | Count | Note |
|---|---|---|
| needs_implementation_first | 37 | feature or required diagnostic not built |
| headless_game | 42 | none runnable today: no unit-driving harness exists |
| offline_check | 15 | runnable now, read-only |
| human_visual | 41 | many also wait on implementation or on the DDS install |
| human_feel_or_balance (includes listening) | 17 | batchmode bypasses all audio |
| human_input_then_log | 2 | I-05 and U-ICO-02: author right-click, then Claude reads IBDIAG |
| blocked | 13 | 7 roll-ups; S-EDITOR-01/E-03 author hold; S-DEPOT-04; S-RELEASE-03; C-MOATS-01; X-COAST-01 |

**Per chunk (unique rows):**

| Chunk | Rows | Codex | Closed | Deferred | Superseded | Open |
|---|---|---|---|---|---|---|
| hoplite | 21 | 0 | 0 | 0 | 6 | 15 |
| vanguard-sentinel | 44 | 0 | 3 | 1 | 7 | 33 |
| border-icon | 39 | 0 | 1 | 2 | 6 | 30 |
| fire-balance (minus I-rows, P-10) | 35 | 2 | 0 | 1 | 1 | 31 |
| garrison-editor-armor (minus FWP-D2-01, D-03) | 36 | 2 | 0 | 1 | 0 | 33 |
| audio | 29 | 0 | 0 | 20 | 0 | 9 |
| systems-later | 45 | 20 | 0 | 4 | 5 | 16 |

**Rows no chunk triaged:**
- U-FIR parent (ISSUES.md:23, stale "0.1.58 FAILED").
- S-BALANCE parent (ISSUES.md:30, stale "Roster 0.1.3"; 0.1.4 is installed).
- FWP-D2-05, which has no ISSUES row at all.

**L-03 ownership:** the fire-balance chunk wrongly excluded it as Codex. It is AI lords, so Claude's, and it is superseded by S-AI-01..04.

## 2. One-at-a-time queue for Claude

Format: **ID** | what | mode | evidence needed | dependencies.

### A. Critical issues (filed separately: only Claude's verification method is listed here)

1. **CRIT-FREEZE** (unit placement freeze)
   - What: measure per-variant placement cost and main-thread stall, cold, warm and in a 10-unit loop, in the editor and through Garrison recruitment.
   - Mode: headless_game (harness R1/S1).
   - Evidence: MEASURE lines for each of these:
     - native place-call ms;
     - OnUnitCreate Pre to Post;
     - tag time;
     - first Byzantine paint;
     - largest unscaledDeltaTime gap in 5 s;
     - `startup-art|stage=page-realized ... elapsed_ms`;
     - GC and crash-dump deltas.
   - Leads: Vanguard page realization about 0.83-0.91 s per new shield bank (LOG19:06 :1344, :1365, :1380); Icon Bearer page 641 ms (`_work/startup-observation-20261012-172857` :1181); art deferred until first use since 2acfd54b.
   - Deps: items 5-7 (harness), and the author's stall threshold (HC-0 D2).
2. **CRIT-ART-MIX** (Vanguard new/old sprite mix)
   - Offline now:
     - extend `art/vanguard/game_ready_r139/audit_coverage.py` ACTION_RANGES (it stops at 2363, skips 2136-2171, and has no relaxed clips 2428-3195 and no Cheer);
     - map slots to groups through the per-group frames JSON (`framesJsonSha256`). Do not use framesFrom order: it is alphabetical and covers only 3,544 of 4,920 frames.
   - Then harness S3 census.
   - Mode: offline_check now, headless_game (R3) after.
   - Evidence so far:
     - coverage_red.json `passed=false`, `missingRequiredAcross18=16704` = (96 climb + 256 throw + 576 deaths) x 18; the throw alone is 4,608;
     - VANGUARD_ROUTE melee `baseBankReuse=false` (LOG19:06 :1543, :1577, :1620) against throw/death `baseBankReuse=true` (:1553-1556, :1578, :1582, :1624, :1652);
     - the base bank has 640 rows in 2428-3195 and the overlays have 0.
   - Rows that depend on it: U-VAN-01, U-VAN-02, U-VAN-07, V-03, V-07, V-14, U-VAN-03 (Cheer bytes), U-SEN-05.
   - Deps: item 7 for the census.
3. **CRIT-SPEED** (unit speed wrong)
   - What: per-unit speed-application evidence, plus tiles per sim tick against stock carrier, Crossbowman and Spearman references.
   - Mode: needs a probe (item 9), then headless_game (R2).
   - Evidence of the gap:
     - ApplySpeed is silent (`runtime/shared/ExactUnitStatsRuntime.cs:298`) and writes only while moving (:311-349);
     - `HopliteBalancePlugin.cs:80-82` Diagnostics returns when combat==null, and Health/Melee/ArrowBoltResistance are false in its cfg;
     - the MovementTrace TSV has no Spearman role (`HopliteMovementTrace.cs:67-96`).
   - Competing writers: two roster runtimes with movement=True (LOG19:06 :1032, :1036); Hoplite "carrier delay=2, target delay=1" (:985); `IconBearerController.cs:68-71`; Vanguard delay 2 with gait run (:1622, :1626, :1651, :1664).
   - Rows that depend on it: U-HOP-06, P-03 (movement part), U-VAN-09, U-FIR-08, U-BOR-08, U-ICO-06, I-06, U-SEN-07 walk.
   - Deps: items 7 and 9.

### B. Unblockers

4. **EVIDENCE-2043**
   - What: once pid 10280 exits and before any launch, copy LogOutput.log, Player.log and the whole BepInEx/crashdumps folder to `scratchpad/evidence-20261012-2043/`. SE retention keeps 5 dumps, and the next start deletes the 19:06:18 pair.
   - Then read the copies for author verdicts and Byzantine evidence.
   - Mode: offline (read-only copy). Evidence: sha256 of each copy. Deps: the author's game closed.
5. **HARNESS-PERMISSION** (STOP: author)
   - The rules still forbid launching: AGENTS.md Non-negotiables row 6 and CONVENTIONS.md:84-85. CONVENTIONS section 4 (version bump, CHANGELOG and rollback for every install) needs a carve-out for a per-run test plugin.
   - The 2026-10-12 permission is recorded only in memory `feedback_shcde_silent_background_verification.md`.
   - Mode: author decision (HC-0 D1), then a doc edit through rowcommit.
6. **H0 build (offline, no game)**
   - What: `runtime/selftest/` ByzantineSelfTest (guarded, reflection-only) plus `tools/selftest/`:
     - HiddenDesktopProcess.cs copied from CrusaderDEHandicap hc/support 56c9488, with a provenance header;
     - run_headless.ps1;
     - summarize.py.
   - Scenario S0 only at first.
   - Mode: needs_implementation_first.
   - Evidence: the plugin is a no-op without `-byz-selftest` and the env key; it builds against SE 2.14.1.
   - Deps: a WORK_LOG claim.
7. **R0 first run (S0 boot census)**: see section 5.
   - Mode: headless_game.
   - Evidence: overall.txt with 0 window hits, every restore check passing, AbiCheck --native PASS before and after, and the peak job memory.
   - Deps: items 4, 5, 6; lock free; the author's game closed.
8. **fire_session_gate.py identity fix**
   - `runtime/units/checks/fire_session_gate.py:18-20` matches version strings. Scoped-delta builds print both "Byzantine units 0.1.71" (LOG19:06 :918) and a hardcoded "0.1.68 waiting" (:972), so the gate rejects valid sessions. Key it on DLL SHA-256 instead.
   - Mode: needs_implementation_first (offline tool).
   - Evidence: on LOG19:06 the gate returns startup/release/contact True with no identity failure.
   - Unblocks: U-FIR-02, F-02, F-04, F-06, F-07.
9. **Harness-side probes** (in place of production diagnostics)
   - What:
     - a per-hit damage hook recording attacker key/carrier, defender key/carrier, native amount, applied amount and matrix cell;
     - per-tick speed field readback;
     - an HP timeline (for F-05);
     - Border Rider coat readback by reflection on HorseCoatState;
     - Sentinel draw route and death state through the S3 census.
   - Why: production logs only the aggregate "Roster balance hits" (`RosterBalancePlugin.cs:128`) and one HP line per unit (`ExactUnitStatsRuntime.cs:277`). Units after 0.1.57 is an IL delta, so adding logs to it means going through the recipe path.
   - Mode: needs_implementation_first. Unblocks R1-R6.
10. **Production diagnostics that must ship**
    - MountedHybrid skip reasons and an engagement-restore count, for U-BOR-05 and FWP-D2-01 (`HybridController.cs:195-206, 229-241, 254`; `Plugin.cs:35`; 32-note caps).
    - A melee hurt decision counter, for AUD-01 and A-03 (`MeleeHurtRoute.cs:75`). The CombatAudio DLL 8f383ba7 is pinned by the quarantine, so this needs the author's OK.
    - The Icon Bearer burn counter fix (all.cs:4398).
    - Stale strings: Units "0.1.68 waiting", Preview "0.1.8 waiting" (:917), Hoplite "120-frame" dig atlas (:902), "dig sound once a pass" (AUD-23, :964), IBDIAG version=0.1.7 on controller 0.1.8 (:986-987).
    - Mode: needs_implementation_first.
11. **S-EDITOR-03** (remove the editor-placement recruit bark)
    - Where the bark is played:
      - `FireSiphonerVoices.cs:97-104`;
      - the same pattern in Vanguard, Sentinel, IconBearer, Varangian and Cataphract Voices.cs (about line 105);
      - Preview `HopliteAudioRuntime.cs:271-281` and `BorderRiderVoices.cs:94`.
    - Mode: needs_implementation_first.
    - Evidence after the fix: 0 "recruitment bark previewed on exact editor placement" lines (today LOG19:06 :1291, :1302, :1342, :1362, :1378, :1396, :1409), while the paid-Garrison line remains.
    - Deps:
      - author confirmation (HC-0 D3): #3 asked for no bark, but 6 commits re-added it on 2026-10-02 (11d486af, c509186c, 9f921d6a, 90300cba, 10fdf840, b18c737d);
      - Codex coordination for the Varangian and Cataphract routes;
      - the Units IL-delta path.
    - Must land before the U-HOP-08 listening pass.
12. **FWP-D2-05 and the Border Rider path**
    - Open a tracked row.
    - Replace the whole-DLL pin (`runtime/border-rider-actions/src/PreviewBridge.cs:22-24`; art/preview.sha256 3655b786 against installed Preview 4f4908f8) ONLY together with a corrected layer-isolated bank. A pin-only fix re-activates the R138 art the author rejected on 2026-10-09 ("two of him mounted").
    - Evidence: LOG19:06 :974 `[BR_R138] startup refused`.
    - Deps: hand-off of Sol's open R156 claim (WORK_LOG.md:1335).
    - Blocks: U-BOR-01/02/03/06 and B-02..04.
13. **DDS coordination**
    - Sol's claim (WORK_LOG.md:1389) rewrites the troop providers and the heraldry path. Get the install ETA.
    - After that install, re-run the hash checks: U-HOP-02/07 543/543 R50; U-SEN-03 R82; Vanguard R138 116/118; the heraldry receipt.
    - This gates the art passes HC-2 and HC-3.
14. **Record corrections** (owner session, through rowcommit). Stale entries:
    - H-06 "Staged, disabled": the cfg has `LadderMode = Enabled`.
    - H-08 and E-02 "not installed": Preview 4f4908f8 contains "Native-menu Cheer started".
    - P-03, P-05, P-06 and P-09 HP figures.
    - U-FIR and S-BALANCE parents.
    - S-ARMOR-05 and ARM-GOODS-01 say GoodsIntegration 0.1.0; 0.1.1 E39ABDD2 is installed.
    - `runtime/economy/goods-integration/installed.json` and `armorer_ui_installed.json`.
    - OWNERS.md:13, :26, :44.
    - U-HOP-11 depends_on omits U-HOP-12.
    - S-AUDIO-02 and U-VAR-05 "missing Varangian recruit": LOG19:06 :965 shows 20 recordings, and the VarangianVoicePack parser requires them.
    - Roster README:25 says Sentinel 15,000; the installed value is 17,000.
    - The ANIMATION_CHECKLIST melee_swing row.
    - The S-GARRISON-04 "success tick" text against withdrawn AUD-20.
    - The C-NAVAL-01 "accepted" label (Codex row).

### C. offline_check (read-only, safe while the game is open)

15. **D-01 + S-RELEASE-01 + D-ABI-01**
    - What: installed SHA against the newest receipt, and a version-identity table.
    - Expected failures:
      - Units: FileVersion 0.1.66.0+940052eb, info.json 0.1.69/0.1.68, log 0.1.71, self-report 0.1.68.
      - Preview: FileVersion 0.1.8.0, info.json 0.1.10, receipt 0.1.12.
      - SDK: FileVersion 1.0.0.0, info.json 1.0.0, log 1.0.0.3.
      - IconBearer: FileVersion 0.1.7, log 0.1.8.
      - Roster: FileVersion 0.1.3, log 0.1.4.
      - VanguardBalance and LiveSliceProbe: FileVersion 1.0.0.0 against logs 0.1.0 and 0.1.0.1.
      - No info.json for CombatAudio, HopliteBalance or TeamHeraldry (LOG19:06 :32-34).
    - Add Preview 0.1.12 (a recipe transform of 48115a0c) to the D-ABI-01 source-port list.
16. **FWP-U-36, FWP-D2-01, FWP-D1-02**
    - Re-confirm the log acceptance on the 20:43 log (after item 4) and on LOG19:06:
      - no "declares no GUID";
      - `[HYBRID] loaded version=0.1.4` (:995);
      - 46 foreign bytes equal to the 3 SE spans (:997);
      - controller-installed (:998);
      - 0 "Path is empty";
      - :869, :992, :1177.
    - Then take it to the author (HC-0 D14).
17. **FWP-ABI-01**: run the AbiTests native-sites suite; expect 35/35. Note the unjournaled AbiCheck.dll rebuild: 14ECCF3D on disk against 6811FA86 in the journal; the source is unchanged since c5f98e91.
18. **X-MULTIPLAYER-01 pre-gate.** It fails today on:
    - 3 plugins without info.json;
    - NetworkMode declared only by GoodsIntegration;
    - FWP-D3-01 (`HopliteLadderRoute.cs:95` is the only IsMultiplayerGame call);
    - FWP-U-36a (Codex);
    - IsMultiplayerGame absent from TeamHeraldry, Rawhide, GoodsIntegration and ArmorerUI.
19. **S-AUDIO-02 (includes U-FIR-07)**
    - What: a per-unit table of required, present, missing and meaning-mismatched slots, comparing each bank with the installed `*VoiceNames` Required tables.
    - Bank hashes: Hoplite 2475c742, Sentinel 03f66948, Vanguard 5daaf15d, Varangian f4b733ee, IconBearer d8ab5175, FireSiphoner 69cd86ff (19 Agrenadier slots), Cataphract c19548d4, BorderRider e1b49b15.
    - Known open: the M5 and Healer/Bedouin M4 meanings (VOICE_SLOT_AUDIT_2026-10-07.md:20-23, :37-40).
20. **AUD-24 / U-FIR-04 / F-03, plus the AUD-18/21/22/23 guards**
    - Re-scan the installed bytes for sound calls after every Units or Garrison install.
    - PASS today:
      - the only Fire* sound call is `FireSiphonerVoices.cs:115` PlaySpeech;
      - SentinelGameplay.OnMelee is empty;
      - QuietPageTransition is present;
      - VanguardPitchScoop has `_ = soundAt;`.
    - Then a single listening check in HC-1.
21. **U-FIR-06**: diff the approved source registry (art/fire_siphoner/finish_r1, game_r1/export_mapping_checks.json) against the installed manifest (A33678A6...) and list missing actions, facings and masks. The export waits on the U-FIR-03 decision.
22. **U-SEN-01**: a frozen source record. For each required row, the approval.json scene SHA must match the .blend; the installed melee cites R69/R71 (the checklist's melee_swing row is stale). The R48, R51 and R53 sources sit outside the repo in D:/CodexArtReviews.
23. **U-SEN-05**: count required native Archer slots that have no row and so fall back to the stock Archer (LOG19:06 :923), and audit the 2359 alias rows.
24. **S-BALANCE-02**: a table of Garrison offers from the installed contract against DESIGN.md:207-217 and the 80-gold horse (:219-226), with mismatches flagged for the author's fee decision.
    - Sentinel: eGoods 17+23. Vanguard: 22. Cataphract: 21 + medium + horse. Icon Bearer: 22 + medium. Fire Siphoner: 8 (pitch). Varangian: none. Hoplite and Border Rider are priced in Preview.
25. **S-RELEASE-03**: run the licence gate at committed HEAD fca15b10 (30 verified; 3 unapproved, 6 unverified, 1 blocked) and produce the author decision list. The working copy has 3 uncommitted "verified" additions.
26. **E-02**: from `EditorCheerSequence.cs:21-22` and `SpriteSwap.cs:736-760`, list which stock troops lack victory frames. This feeds an implementation item.

### D. headless_game, one harness run per group

All of these wait on R0 passing and on HC-0 D1.

- **R1. Editor placement, identity, HP, save/load** (S1, S4 HP part, S5)
  - Rows: CRIT-FREEZE timings, U-HOP-10, U-HOP-09 HP, U-SEN-08, U-SEN-07 HP, U-VAN-10, U-VAN-09 stock Skirmisher readback, U-BOR-09 (with coat readback), U-BOR-08 HP, U-ICO-07, U-ICO-06 HP, U-FIR-09, D-02, S-RELEASE-02, S-BALANCE-03, P-01/P-05/P-06/P-09 HP, S-EDITOR-03 post-fix check.
  - Evidence: `Exact byzantine:<key> HP: unit=, global=, max=A->B` (ExactUnitStatsRuntime.cs:277). Expected values:
    - Hoplite 50000->15000
    - Sentinel 10000->17000 (corrected 2026-10-13: the native Archer default is 10000, Roster 754c3a81 profile and 0ADBC14B :1653; 15000 was the 0.1.3 value)
    - Vanguard 15000->18000
    - Border Rider 10000->14000
    - Icon Bearer 14000->25000
    - Fire Siphoner 7000->16000
  - After reload: `Loaded N exact Byzantine balance records without reapplying HP.` (:494) and no second HP line; wound fraction kept; `Loaded N Border Rider identities.` / `Loaded N Byzantine unit identities`; VanguardShields.v1 and VanguardShieldShapes.v1 restored.
  - Stock carriers: positive native values read back, not just the absence of a line.
- **R2. Movement** (S2): CRIT-SPEED and the rows listed under item 3. Evidence: tiles per sim tick and the ratio to references; the r_CurrentSpeed/r_CurrentSpeed2 change series; gait bank; repeated after save/load and at fast speed. For I-06/U-ICO-02 walk: paint `bank=walk speed==crossbow`, with run only at an edited faster speed.
- **R3. Sprite census** (S3)
  - Rows: CRIT-ART-MIX; U-VAN-01 (melee slots 512-767 come from overlay rows); U-VAN-07; V-03; U-SEN-05; U-SEN-10 (no idle slot between chained shots); U-SEN-12 (requested death state 111/113-116, slot, phase 24 frame); U-ICO-04 routing; I-11/U-ICO-11 (bank=victory on exact IDs only, healerStateWritten=false); H-08 (Cheer route, and no "optional stock/Byzantine audition did not start" from EditorMenuBridge.cs:173); U-HOP-07 per-action routing (no route log exists today); U-HOP-02 dig phase.
  - Rule: a paint where GetGMSprite returned no real sprite is INCONCLUSIVE (see section 5).
- **R4. Combat matrix** (per-hit probe)
  - Expected per-hit values:
    - S-BALANCE-01: 1v1 and 5v5 against the BYZANTINE_BALANCE_PROPOSAL comparators.
    - U-HOP-09: Maceman 45 per hit, arrow 500, bolt 1000, outgoing 20.
    - U-SEN-07: melee 16/14.
    - U-VAN-09: Swordsman row at 90%, javelin 120%, arrow/bolt 400/1200.
    - U-BOR-08: 700/4500, 85/40.
    - U-ICO-06: 450/2500, 90/45.
    - U-FIR-08: 400/1400.
  - Duels and the rest: P-03 (a healthy Pikeman beats a healthy Hoplite), P-05 (75/187.5/240% plus a Spearman duel), P-06 Maceman duel, P-01.
- **R5. Fire Siphoner** (needs item 8)
  - U-FIR-02 (a) approach: `fire_approach ... native_plan>0 ... command_preserved=4`.
  - U-FIR-02 (b) line of sight: `fire_stream_stop reason=target_obstructed` or `fire_target_miss reason=victim-line-of-sight`.
  - U-FIR-02 (c) height and (d) cancellation. Part (e) is already evidenced: LOG19:06 :1637 shows 834 requested, 83 removed.
  - F-02.
  - F-04: totals counters, or one offset per run (8-line note cap).
  - F-05: harness HP timeline (about 12 pulses of 834 against a 10,000-HP Spearman in about 1.2 s; contact notes are capped at 16).
  - F-06.
  - F-07 regression: `--require release`.
- **R6. Icon Bearer behaviour**
  - U-ICO-03 aura: `Icon Bearer aura so far: N arrow hits, M fire-weapon hits and K burns lowered; 1 tagged` with N, M, K > 0; protected units take 30% less arrow and fire damage than the control; bolts unchanged; no stacking with two Icon Bearers.
  - I-10/U-ICO-10 chaining: a stationary high-HP target, state=106 held, cycles 61 (cut) or 64 (thrust) beats apart, no idle paint. Then a moving target.
  - Whether IBDIAG paint rows appear in batchmode is [unverified].
- **R7. Garrison and Medium economy** (skirmish on a 2-player map)
  - S-GARRISON-01:
    - `GARRISON_CLICK schema=1 stage=entry -> begin -> cursor-armed`;
    - `Garrison cursor start: armed=`;
    - `Garrison native prefab: tick=`;
    - `Garrison paid placement rejected/queued: player=`;
    - stone -15 exactly once; tile heights before and after.
  - S-GARRISON-02: 8 slots, stock-delta readback, `recruitment bark queued for a verified paid Garrison reservation.`; native Barracks and Bedouin-panel purchases unchanged.
  - S-GARRISON-05 pre-check: `Garrison native UI refresh:` exists in the installed 6e40723b.
  - S-GARRISON-06 full loop.
  - S-ARMOR-01: +2 Medium per iron.
  - S-ARMOR-02: -30 gold per buy, +15 per sell; 5 per click, 25 with Shift.
  - S-ARMOR-03: debit once; cancel restores once.
  - S-ARMOR-05/ARM-GOODS-01: the trade switch persists, a direct buy is refused, the counter counts.
  - Payment readbacks: U-SEN-07 (20 gold + bow + leather; the log has no amounts, so read stock deltas), U-VAN-09, U-ICO-06 (1 Medium, MediumEconomy.cs:312), U-FIR-09 (1 pitch).
- **R8. Vanguard pitch and moat** (U-VAN-06)
  - `Vanguard pitch scooping so far: N tiles scooped` with N >= 1 (LOG19:06 :1281 reads 0).
  - VANGUARD_ROUTE action dig.
  - A stock Skirmisher does not scoop.
  - No pitch cue plays (sound quarantine).
- **R9. MountedHybrid** (after item 10)
  - U-BOR-05/FWP-D2-01 matrix: `[HYBRID] melee-decision`, `melee-path` and `native-melee-observed` for reachable targets.
  - New skip-reason lines for walled targets, Hold and leash.
  - Bow fire attributed per unit.
  - No `[HYBRID]` lines for a stock Horse Archer.
  - Engagement-restore count after reload.
- **R10. Later** (after implementation): S-DEPOT-01..04, U-VAN-04 ammo ledger, S-AI-01..04 skirmish readback.

## 3. Human test card

Order: HC-0 first; it needs no game and unblocks most implementation. HC-1 can follow at any time. HC-2 and HC-3 wait for Sol's DDS install (item 13), or the author accepts a short spot check after it.

**HC-0. Decisions and source previews** (no game; about 15 min)

Source previews:
- **U-HOP-04**: R52 shield sheets (art/hoplite/review/shield_gold_r52/README.md; C:/CodexArtReviews/hoplite_shield_gold_r52). Approve for export to every action? Your note of 2026-10-11 was "The shields are not right".
- **U-VAN-12**: R140 team gain previews (art/vanguard/team_review_r140). R138 failed on 2026-10-11 for its tint.
- **U-VAN-14**: R141 triangle rear and stripes (art/vanguard/shield_review_r141).
- **U-FIR-03**: art/fire_siphoner/trousers_scale_r1 front_red, back_blue and side.
- **U-BOR-01**: R156 soft-sling forward shot (art/border_rider/review/soft_sling_shot_r156).
- **U-BOR-02**: confirm the full 2.76 m lance (R134). Later rounds use it, but there is no explicit verdict.
- **S-AI-04**: the Alexios avatar candidate (runtime/ai/alexios/assets/avatar_candidate.png), and supply a castle layout (Free Build save or editor AIV).

Decisions:
- **D1 Harness:** may the game run hidden on a private desktop while you work?
  - Steam shows you in-game and counts playtime during each run of 10 minutes or less (console_log "Game process added").
  - Whether a skirmish can unlock achievements is [unverified].
  - Runs only ever start while your game is closed.
  - This also approves amending AGENTS.md row 6 and CONVENTIONS.md:84-85.
- **D2:** the placement-stall threshold to treat as a freeze (suggested 1000 ms).
- **D3 S-EDITOR-03:** confirm there should be no recruit voice on editor placement (your #3, 2026-09-29). Code re-added it on 2026-10-02.
- **D4 Fire Siphoner friendly fire:** player 1's stream hurt player 1's own Siphoners (LOG19:06 :1637, :1642). Intended?
- **D5 Vanguard ATKW1-4:** VANGUARD.md says they are included, but APPROVALS.md:15 says you deleted them. Keep or remove?
- **D6 P-02:** is custom javelin or arrow projectile art still wanted?
- **D7 P-08:** fire resistance for other Byzantine units: candidates 0.85/0.75 (runtime/stats/FIRE_RESISTANCE_ROUTE.md), or none?
- **D8 Costs:** gold fees (table from item 24), Icon Bearer gold (P-01), Border Rider horse or rouncey cost.
- **D9 S-DEPOT-04:** 6 bursts per 1 pitch?
- **D10 S-RELEASE-03 licences:** kenchoo_horse (CC BY-NC-SA), sid_ahearne_basemesh (CC BY), vegu_soldiers_sword (CC BY-NC 4.0).
- **D11 C-MOATS-01:** still paused? There is no recorded pause quote.
- **D12 X-COAST-01:** which seaside objects?
- **D13 FWP-U-37:** is Rawhide Claude's? It adds no animal.
- **D14:** accept FWP-U-36, FWP-D2-01 and FWP-D1-02 on log evidence (item 16)?
- **D15 PERF-01:** the menu came up 34.4 s after Script Extender start at 20:43. Acceptable, or keep working?
- **D16 P-05:** accept the Sentinel's 75% damage fallback, or require genuinely slower shooting?

**HC-1. Listening session** (any skirmish or editor play; about 20 min)
- Claude's prerequisite: with the game closed, set BepInEx.cfg [Logging.Disk] LogLevels to include Debug (a journaled config write), so `Byzantine voice queued: <clip>` and `Hoplite voice queued:` prove routing (HopliteAudioRuntime.cs:186-201). The item 11 fix should land first.
- Steps, for each of Hoplite, Sentinel, Vanguard, Icon Bearer, Fire Siphoner and Border Rider, each beside its stock counterpart:
  1. Select it several times.
  2. Give 3 normal moves, one move to an unreachable spot, and one long move.
  3. Attack, then disband.
  4. Then have archers fire for a while, and run a crowded melee.
- Look for:
  - Pronunciation and meaning of each line, especially the corrected "can't get through" lines.
  - Stock units keep their own voices.
  - Pain cries in melee and from arrows feel rare but present, with death cries intact (AUD-01/02, S-AUDIO-03, A-03).
  - Bow releases vary across 8 sounds, and crossbows stay native (AUD-05, A-02).
  - No Fire Siphoner attack sound effect (AUD-24, U-FIR-04, F-03).
- Rows: S-AUDIO, S-AUDIO-01, S-AUDIO-03, S-AUDIO-04, AUD-01, AUD-02, AUD-05, A-01, A-02, A-03, U-HOP-08, U-SEN-06, U-VAN-08, U-BOR-07, U-ICO-05, U-FIR-04, F-03, AUD-24. U-FIR-07 too, after item 19.

**HC-2. Map editor look-through** (about 15 min)
1. Open the Byzantine troop tab.
   - Check the order of the ten choices, the hover states, and that the stock tabs come back after leaving it (S-EDITOR-04, E-01).
2. Place one of each Byzantine unit, both Vanguard shield shapes, and the stock Pikeman, Spearman, Archer, Skirmisher, Healer, Fire Thrower and Horse Archer.
   - Note any pause, and roughly how long (CRIT-FREEZE).
   - Note whether the placement preview still shows the wrong frame (S-EDITOR-02).
3. Colour test, idle only. Place Hoplite, Sentinel, Vanguard and Icon Bearer for a yellow player and for at least two other colours.
   - Judge against your rule: white artwork only on yellow, gold everywhere else, metal unchanged; Hoplite field brightness against the stock Archer and Spearman.
   - Rows: U-HOP-12, U-SEN-11, U-VAN-15, U-ICO-12.
   - The test shows idle art next to the older art for other actions, and holds idles still, on purpose. That mix is not the CRIT-ART-MIX defect.
4. Press the developer Cheer with these units and stock troops placed.
   - Rows: H-08, I-11/U-ICO-11, U-VAN-03 (Cheer part).
   - Report which stock troops do not cheer (E-02).
5. Zoom in on the helmets of all units (D-04), and judge the Icon Bearer at 95% size against stock troops (I-07).
- Claude afterwards: read the log for the absence of "did not start" (EditorMenuBridge.cs:173) and the expected placement lines.

**HC-3. Action session** (about 30 min, after R1 shows placement works, and after the DDS install)
1. Order Hoplites, Sentinels and Vanguards to dig a moat tile, then fill it, in several facings.
   - Look for: both tool grips, the shield staying on the back, dirt loaded and dumped every cycle, the Sentinel axe staying on its belt.
   - Rows: U-HOP-02, U-SEN-03, U-VAN-03.
2. Hoplites up a siege ladder. Also give a stock Pikeman the same order.
   - Look for: ascent and centering, no ground shadow, size next to stock troops, exit at the wall top; the Pikeman is refused.
   - Row: U-HOP-05. Claude then reads the ladder milestone lines (HopliteLadderRoute.cs:152, :176, :211, :325, :360-363).
3. Melee at close zoom, all facings.
   - Hoplite double pokes and overhead, and sleeve joins (U-HOP-01, U-HOP-03).
   - Sentinel R72 horizontal and R4 overhead axe (U-SEN-02).
   - Icon Bearer cut speed and joins (I-08, U-ICO-04).
4. Sentinel chained shots at level, up and down targets.
   - Look for: no flash back to the relaxed pose and no per-shot step (U-SEN-10; R77 failed on exactly this).
5. Select an Icon Bearer and right-click an enemy, then do the same with a stock Healer.
   - Rows: I-05, U-ICO-02. Claude then reads `[IBDIAG] stage=attack-order-eligible`.
6. Walk, run and death passes.
   - Rows: U-HOP-07, U-SEN-04, U-FIR-01, F-01, U-ICO-01, I-04, V-06, V-09, U-VAN-13 (sheath during sprint), U-FIR-02 feel.
   - The Hoplite and Icon Bearer idles stay held until the heraldry test ends.

**HC-4. Later passes** (each needs implementation first)
- Vanguard after the art-mix fix: U-VAN-01, U-VAN-02, V-07, V-14.
- Border Rider after the corrected bank: U-BOR-01..06.
- The real mouse click on the Garrison and the Garrison panel GUI, after R7: S-GARRISON, G-01, S-GARRISON-03/05.
- Medium carry art, market and score screen: S-ARMOR-02/04/05.
- Sentinel death, after diagnosis: U-SEN-12.
- Hoplite size and cadence, after R2: U-HOP-06.
- Whole-unit acceptances: U-HOP-11, U-SEN-09, U-VAN-11, U-BOR-10, U-ICO-08, U-FIR-10.

## 4. Needs implementation (not verification work)

- **Infrastructure:** H0 harness (items 6-7); harness probes (item 9); production diagnostics (item 10); fire_session_gate fix (item 8); S-RELEASE-02 driver; D-03/S-RELEASE-04 reproducible build and tester package; GH#59 installer (deferred).
- **Hoplite:**
  - U-HOP-04: R52 export to every action, after the HC-0 verdict.
  - U-HOP-12 heraldry: full paired all-action bake. Same for U-SEN-11, U-VAN-15 and U-ICO-12.
  - H-06: 192-frame ladder-destruction fall.
  - FWP-D3-01: per-call multiplayer gate in OnPermission and OnSharedLadder.
- **Vanguard:**
  - U-VAN-02, U-VAN-07, V-03: throw (R111-R113), climb, three deaths, relaxed clips 2428-3195 and count idles into all 18 overlays.
  - U-VAN-04: ammo ledger. Fix the 0x27 bypass, Hold-spend and disposal defects first.
  - U-VAN-05, V-05, S-DEPOT-01..03: Arsenal in the military menu, refill and return to post, hold fire, AI arming.
  - U-VAN-12 and U-VAN-14: exports after the verdict.
- **Sentinel:** U-SEN-12 fix after the death-state trace. P-05 slower shooting, if D16 requires it.
- **Border Rider:**
  - U-BOR-01..06: R156 propagation, R130 lance re-export, locomotion and deaths with the disease fall, six coat and seven shield pools with persistence, layer-isolated bank plus a contract check (FWP-D2-05).
  - U-BOR-05: stealth.
  - P-06: camel bonuses and no walls.
- **Fire Siphoner:** U-FIR-03 trousers and the 50/50 beard shuffle bag; F-08 flame spread; F-09 tile cutout; S-DEPOT-04 fuel (rebase onto 0.1.71).
- **Balance:** P-08 fire resistance (after D7); P-02 projectile art (if D6 says yes).
- **Garrison and editor:**
  - S-GARRISON-03/04/05: commit the sibling `../stronghold-static-preview` source and install from it, removing the rally sound first (GarrisonRally.cs:62, quarantine).
  - S-EDITOR-02 placement ghost.
  - S-EDITOR-03 bark removal.
  - E-02 stock victory frames.
- **Economy and AI:** S-ARMOR-04 AI produce/buy/recruit; S-AI-01..04 (after the castle layout and avatar); X-CALTROPS-01.
- **Multiplayer and other:** FWP-U-37 Rawhide owner range check; missing info.json for CombatAudio, HopliteBalance and TeamHeraldry.
- **Records:** item 14.

## 5. Harness: corrected design and first safe step

**Design** (the proposal with every harnessCheck correction applied):
- **Launcher:** HiddenDesktopProcess from CrusaderDEHandicap hc/support 56c9488.
  - A private desktop that is never switched to.
  - A job object with KILL_ON_JOB_CLOSE plus DIE_ON_UNHANDLED_EXCEPTION.
  - Started suspended, BelowNormal priority, CREATE_NO_WINDOW.
  - Arguments `-batchmode -nosound -silent-crashes -byz-selftest <run> -byz-scenario <s> -logFile <run>\unity.log`, with SteamAppId and SteamGameId 3024040.
  - Never use the `-WindowStyle Hidden` pattern: the Tweaker showed a window for about 25 s on 2026-10-11.
- **Test plugin:** `ByzantineSelfTest` (GUID `byzantine.selftest`), never shipped.
  - Two-key guard: the flag plus Application.isBatchMode plus env BYZ_SELFTEST_RUN.
  - First active line: `[ByzSelfTest] BATCHMODE SELF-TEST RUN <id>; NOT AN AUTHOR SESSION`.
  - Reflection-only, against the installed IL. A missing member gives SKIP, never PASS.
  - Hard dependencies on Units, Preview and `byzantine.sdk`. ("ByzantineSdk" is wrong and would silently disable the harness.)
  - Soft dependencies on BorderRiderActions, HospitallerTest, Naval and ArmorerUI.
  - The census also samples renderer.sprite in LateUpdate. Results key on DLL SHA-256, because the version strings are wrong.
- **Execution:**
  - A background shell (the reaper has been disabled since 2026-10-05), or an internal deadline of 8 minutes or less. Never a foreground call near the 600 s cap.
  - Build and test before taking the lock. The lock covers only file moves and the run.
- **Preflight:** refuse if any of these holds:
  - any Stronghold process is running;
  - Steam is not running;
  - the BepInEx console is on;
  - the lock is held;
  - Available memory leaves no room for the job cap below the floor;
  - C: has under 15 GB free;
  - the baseline AbiCheck --native does not PASS.
- **Memory:** cap the job at preflight AvailableMBytes minus a 6-8 GB floor, and kill when Available drops below about 6 GB. Record PeakJobMemoryUsed and replace the 30 GB estimate with it. A 32 GB cap would protect nothing: Available is about 12 GB.
- **Disk:** kill if crashdumps grow by more than N files or 1 GB, or if C: drops under 10 GB (25.6 GB free today).
- **Evidence preservation, before any write:**
  - the whole crashdumps folder (each start keeps 5 and adds about 2; batchmode adds about 6 [inferred]);
  - LogOutput.log, Player.log, abi-guard.txt and ByzantineNaval.log;
  - hashes of plugins/** and config/**, compared afterwards against an explicit allowlist of files every launch writes;
  - IBDIAG session logs created by the run move into the run folder, because they carry no batchmode marker;
  - the Vuplex chromium-cache is snapshotted or explicitly excluded.
- **Foreign Stronghold process, or a Steam `LaunchApp 3024040` in console_log:** kill ours and write nothing. Leave pending.json, add a journal entry, tell the author, and run -Recover only after his process exits.
- **-Recover:** restore LogOutput.log only if it still carries this run's marker line and matches the hash saved in pending.json.
- **Scenarios:** S0 boot census; S1 placement; S2 speed; S3 census; S4 stats; S5 persistence.
  - S1: call the native placement the way the real caller does, and measure lock wait separately. Whether EditorDirector holds threadLock is [unverified].
  - S3: record whether GetGMSprite returned a real sprite, and mark the paint INCONCLUSIVE otherwise. hc run 142309 logged 391,803 "Missing Sprite" lines, including GM_BODY_SPEARMAN 2,699, ARCHER 586, SWORDSMAN 647 and LORD 563.
  - Maps: a 2-player skirmish map to avoid the no-keep flake.
- **Output:**
  - result.txt and `byz-selftest/1` jsonl; a header with the harness SHA and every DLL SHA;
  - overall.txt with window hits, restore results, AbiCheck before and after, peak memory, dump delta and duration;
  - a WORK_LOG row that reads "machine-verified on DLL SHA X, run Y", never "accepted".

**First safe step**, now and with no game contact. The author's game is running, so nothing touches the game folder yet:
1. Claim "Byzantine silent verification harness" in WORK_LOG through rowcommit (a writer session, since this triage run is read-only).
2. Copy HiddenDesktopProcess.cs with a provenance header.
3. Write the ByzantineSelfTest skeleton with the guard and S0 only.
4. Build it and prove the guard offline.
5. Draft the AGENTS.md and CONVENTIONS amendment for HC-0 D1.

The first game-touching step is R0 (S0 boot census only, no unit placement). It runs only after all of these:
- pid 10280 has exited and item 4 is done;
- D1 is approved and the docs are amended;
- the lock is free and the preflight passes.

## 6. Gaps and uncertainties

- **19:06 log overwritten.** It was replaced at 20:43; every LOG19:06 line number refers to the scratchpad copies (sha 215198668d55...). The live 20:43 session (pid 10280) may contain new author verdicts or evidence that this queue does not include.
- **Chunk conflicts resolved here:**
  - Burn counter: the fire-balance chunk is right.
  - L-03 belongs to Claude.
  - P-10 and D-03 are superseded, not needs_implementation.
  - I-09 and U-ICO-09 are treated as deferred under the quarantine.
  - I-05 is human_input_then_log.
- **Mode assignment rule:** where a verdict changed only what_to_verify (U-SEN-07, U-VAN-09, F-05), the row keeps headless_game, with a probe as a dependency. U-HOP-06/09/10 and S-RELEASE-02 are needs_implementation_first, as their verdicts set. So "headless_game" never means runnable today.
- **Unverified in batchmode:**
  - tagged Byzantine units (never spawned headless);
  - IBDIAG paint rows;
  - Preview speech requests under -nosound;
  - whether the editor sim moves units;
  - lock behaviour of EditorDirector;
  - Steam achievement exposure;
  - Chromium profile-lock conflicts.
- **Batchmode stock body banks** are partly missing, so some S3 verdicts will be INCONCLUSIVE and need the author's eyes.
- **Units IL patching:** Units after 0.1.57, and Preview 0.1.12, are IL-patched. Source line citations may not match the installed IL, so the harness and every offline check must work on installed bytes.
- **Sol's open DDS claim** re-encodes troop and heraldry atlases. Today's hash matches (543/543 Hoplite R50, Sentinel R82, Vanguard R138) and any art verdict given before that install must be rechecked after it.
- **Ownership:** FWP-U-37 needs D13. C-MOATS-01 has no author pause quote. OWNERS.md still lists Sol for Hoplite and Garrison.
- **Rows not triaged:** the U-FIR and S-BALANCE parents and FWP-D2-05. Whether ISSUES.md has separate parent rows for U-SEN, U-VAN, U-BOR, U-ICO, S-DEPOT, S-AI and S-RELEASE is [unverified]; a quick grep found none in the format I tried.
- **Codex count:** the 37 family-skipped IDs come from the listed ranges, not from reading each ISSUES row.
- **Critical issues** have no GitHub numbers yet, so they are referenced by name only.

Relevant paths:
- `C:\Users\danjo\source\repos\shcde-byzantine-mod\ISSUES.md`
- `C:\Users\danjo\source\repos\shcde-byzantine-mod\WORK_LOG.md`
- `C:\Users\danjo\source\repos\shcde-byzantine-mod\AGENTS.md`
- `C:\Users\danjo\source\repos\shcde-byzantine-mod\CONVENTIONS.md`
- `C:\Users\danjo\AppData\Local\Temp\claude\C--Users-danjo-source-repos\872640a3-1743-45ff-b9be-f6156e1511b1\scratchpad\evidence-20261012-1906\LogOutput.log`
- `C:\Program Files (x86)\Steam\steamapps\common\Stronghold Crusader Definitive Edition\BepInEx\crashdumps\`
- `C:\Users\danjo\source\repos\CrusaderDEHandicap` (branch hc/support 56c9488)