# Evidence base for PERF-02 and V-15 (2026-10-12)

Read-only workflow synthesis (5 discovery agents, 5 adversarial verifiers, 1 completeness critic), Claude Opus 5.5.
Line numbers in LogOutput refer to the preserved copy in _work/critical-20261012/evidence-1906/. Facts carry citations; leads are labelled.

**issue1_freeze**

Tracked already: no.
- Not in ISSUES.md (HEAD a1477443 or the working tree), PROJECT_WORK_ITEMS.json, WORK_LOG.md or docs/issues/. The only folder there is startup-performance-20261012.
- Not on GitHub: Ensrick/shcde-byzantine-mod-builds has issues #1-#60, and the newest is #60, updated 2026-10-12T22:32:07Z (`gh issue list`, re-run now).
- Nearest entry is PERF-01 (ISSUES.md@HEAD:552-558, working tree:566-572) / GitHub #60, which covers startup only. Its row says "peak memory/firstuse/art acceptance pending", and #60's body says first-use timing is "not established". So first-use cost was a known item, never measured, and never filed as a defect.

First report: 2026-10-12 19:12:22 CDT (2026-10-13T00:12:22Z).
- Codex Hoplite/Garrison thread 01a0fa7e, ~/.codex/archived_sessions/rollout-2026-10-01T21-43-23-01a0fa7e-....jsonl:58080.
- That turn was aborted 1.85 s later (lines 58080-58084) and nothing answered it.
- The same text reached Claude at 00:15:21Z (transcript 872640a3...jsonl).
- No earlier report found: Codex author messages were scanned from 2026-09-20 and Claude prompts from 2026-09-25.
- The PERF-01 owner thread (01a0fa84, WORK_LOG.md:1380-1389) has not received the report.

The session behind the report:
- Live BepInEx/LogOutput.log (sha256 215198668d55...), 19:06:32-19:11:14 CDT (lines 947 and 1702). The author's message came one minute after quit.
- Running Units 0.1.71, DLL sha256 178aedb3bfcd4a1db5be05b9d41338410c76bcb199068be4a69d00c672efb3ec. The hash match is in receipt _work/startup-followup-20261012/export-a5a3501681/install-receipts/20261012-155910.json, installed per journal:406 at 15:59:29.
- Version strings disagree: info.json says 0.1.69/0.1.68, LogOutput:918 says 0.1.71, LogOutput:972 says 0.1.68. Cite the DLL hash, not a version string.
- No Error/Warning/Exception lines after line 1280.

Units implicated:
- **Vanguard (fact).** 16 placement lines covering 15 unit numbers (unit 17 appears twice, at 1549 and 1584). Lines: 1340, 1360, 1376, 1394, 1407, 1420, 1495, 1539, 1545, 1549, 1584, 1588, 1592, 1598, 1605, 1608.
  - The first 7 placements (units 8-14, player 1) were each followed by a page0 realization of a different shield bank:

    | Lines | Bank | ms |
    |---|---|---|
    | 1340 -> 1344 | triangular/flower_border | 832 |
    | 1360 -> 1365 | cross_bs_gold | 910 |
    | 1376 -> 1380 | chevrons_white | 840 |
    | 1394 -> 1398 | triangular/chevrons_gold | 840 |
    | 1407 -> 1411 | triangular/crescent_star | 834 |
    | 1420 -> 1425 | diagonal_white | 874 |
    | 1495 -> 1499 | triangular/diagonal_gold | 869 |

    Total 5,999 ms.
  - Six page1 realizations (251/274/274/285/334/263 ms = 1,681 ms, lines 1453, 1456-1458, 1509-1510) happen on a variant's first movement, not on placement. VANGUARD_ROUTE movement lines 1446-1461 come just before them. Lines 1456-1458 are back to back (833 ms, or 1,084 ms including 1453).
  - The "first frame drawn" line is written once per unit type (1346), so "realized before first frame" is shown only for unit 8.
  - Later placements were mostly player 7, who draws from a separate per-player cycle. Player 7 is supported only by probe lines 1602/1611/1614 with owner=7 (lead).
- **Fire Siphoner (fact).** First placement at 1287, then page1 at 514 ms (1292) before its first-frame line (1293). A page0 at 711 ms (1313) followed the 7th placement (1310). It has only 2 pages (LogOutput:924), so at most 2 stalls per launch.
- **Icon Bearer.** Page0 at 695 ms (1181) during frontend setup, not on placement; 641 ms in the 17:26 log. Not a placement freeze.
- **Cataphract (9 banks x 3 pages), Hoplite (14 appearances), Sentinel (27 pages), Border Rider, Varangian:** lead only. None was placed in any log since 0.1.70 (LogOutput:883-946 shows them as resources=deferred).

Log blind spots and evidence of hidden stalls:
- Realization notices stop after 16 (DeferredArt.cs@HEAD:396 `if (readyNotices++ >= 16) return;`). Exactly 16 appear, the last at 1510. The first was used by Icon Bearer at startup.
- The IBDIAG heartbeat runs on the main thread in LateUpdate and fires on the first frame at least 10 s after the previous one (runtime/icon-bearer/src/Diagnostics.cs:63-66; Plugin.cs:157,170-172). Lateness is therefore a lower bound on a stall.
  - 1216 -> 1314: 10.203 s. This brackets the 711 ms Fire Siphoner page0 and validates the method.
  - 1544 -> 1596: 10.587 s. A stall of at least 0.587 s near 19:10:47.9 CDT, after the notice cap, overlapping Vanguard placements 1545-1592 and the first throw/death draws (baseBankReuse=true at 1553-1582). Cause is a lead.

Mechanism (fact):
- The deferral came in commit 2acfd54b (13:53, "Defer troop artwork allocation until first use"), exported as 0fcff847. Units 0.1.70/Preview 0.1.11 were installed 14:01:48 CDT (journal:368). 0.1.71 keeps the deferral; it only swaps 3 hash call sites (runtime/startup-hash-20261012/Program.cs:17-28).
- Before 0.1.70, all 520 PNG references were decoded at startup (runtime/startup-art-20261012/INCIDENT.md:39-41; r137 UnitArt.cs:130).
- runtime/startup-art-20261012/DeferredArt.cs@HEAD:
  - :42 "no Unity work runs on a worker thread"; :356-361 CheckThread.
  - :136-145 GetSprite -> EnsureFrame.
  - :158-232 EnsureFrame does File.ReadAllBytes (:246), SHA-256 (:248) and LoadImage (:258) for colour and mask, then creates 7 materials and the sprite.
  - :389-390 Keep() sets HideAndDontSave and DontDestroyOnLoad, so pages are never evicted.
  - The installed decompile matches (:14939-15081, :15286-15292).
- Each Vanguard bank is picked by paint + 9*shape (decompile :10242-10245) from a shuffled 9-card paint bag per player and an independent 2-card shape bag (C:/CodexArtWork/vanguard-game-r137-runtime/.../VanguardShieldState.cs:35-48,118-131; LogOutput:952). There are 18 banks.
- Page sizes:
  - Kite banks: page0 4096x4016, page1 4096x1280.
  - Triangular banks: 4096x4012/4016 and 4096x1276.
  - Page0 colour+mask PNGs are 20.1-21.5 MB.
  - Base bank: 6 pages, 91.6 MB of PNG (LogOutput:920).
- Per process the worst case is up to 36 shield pages plus 6 base pages, each stalling once.
- Resident estimate reached 1,534,459,904 bytes at the 16th notice (LogOutput:1510).
- The 18 banks arrived with R138/0.1.66 on 2026-10-10 (journal:182). That ties issue 1 to the same architecture as issue 2 (lead).
- The design acknowledged a first-use cost but never measured or gated it: README.md:11-12,19-22,57-59; DEFERRED_ART_DESIGN.md:67 (synchronous by design; gates 1-7 have no latency check); ENGINEERING_REVIEW.md:49-71 has no frame-time standard. Border Rider documented "First use may briefly pause" earlier (runtime/border-rider-actions/REVIEW.md:15, 454b1335).

Top leads, ranked:
- **L1 (near-fact).** Synchronous first-use page realization on the main thread for each new Vanguard shield bank. The per-player bag sends successive placements to unloaded banks.
- **L2.** The same bytes are hashed four times. TeamHeraldry CaptureBytes runs two managed SHA-256 passes per texture (ByzantineTeamHeraldry decompile :110-114, :180-198). That DLL (cbf9e74f...) was pinned and never patched (units-recipe.json:9). This comes on top of FastHash at first use and the startup ReadPage hash. Estimated 0.39-0.61 s of each 0.83-0.91 s, inferred from INCIDENT.md:36-38,73-74 throughput; unmeasured.
- **L3.** GPU upload runs on a threaded renderer (Player.log:9 threaded=1) outside the stopwatch, so wall time may exceed elapsed_ms. This could account for "a couple seconds".
- **L4.** The first throw/death/climb loads the legacy base bank (6 pages) after the notice cap; a candidate for the 0.587 s gap.
- **L5.** GC from 15-21 MB allocations; unmeasured.
- **L6 (low for placement).** Per-tick work that grows with army size: RosterBalance reflection scan; Units Refresh taking engineLock 3x per Vanguard.
- **Not a fix as scoped:** the BC7/DDS work (runtime/troop-dds-20261012) is not installed (CHANGELOG.md:30) and keeps load-on-first-use (README.md:17).

The one diagnostic that would confirm the cause: a single instrumented fresh launch with three changes:
1. The 16-notice cap removed.
2. A stage-split stopwatch inside EnsureFrame/LoadTexture: read, hash, decode colour, decode mask, CaptureBytes, materials.
3. A per-frame logger that writes UTC plus Time.unscaledDeltaTime for every frame over 100 ms.

Then, in the Map Editor, place 25 or more Vanguards for two players, logging each placement's shield/shape, and let them move, throw and die. Cause is confirmed if:
- every hitch over about 0.5 s falls in a frame that contains a realization,
- the stage sum roughly equals the frame delta,
- placements onto banks that are already realized show no hitch.

Acceptance criteria the author can check:
1. Fresh launch, Map Editor: place 25+ Vanguards quickly for at least 2 players, plus 10 each of Fire Siphoner, Cataphract, Hoplite, Sentinel, Border Rider and Varangian. No visible freeze on any placement, first move, first javelin throw, first death or first climb.
2. Same check for paid Garrison recruitment in a Skirmish. It uses the same assignment path (decompile :10474-10475); not yet observed.
3. Uncapped log from that run shows no frame over the agreed threshold (suggest 100 ms; author to confirm) caused by Byzantine art, and every realization is logged.
4. No PERF-01 regression: startup no worse than the author's 50-60 s (#60), memory within PERF-01 acceptance.
5. Installed under lock with a receipt naming the DLL hash. Closed only on the author's in-game ACCEPTED.

**issue2_vanguard_art**

Tracked already: partly, and with no priority.
- U-VAN parent: ISSUES.md@HEAD:18, open, "R138 full-unit author live review FAILED October11".
- Children: U-VAN-01 (HEAD:90), U-VAN-02 (:91), U-VAN-07 "Complete current sprites and native routing" (:96; working tree :95), U-VAN-11 (:100; working tree :99).
- R139 audit: V139-02 / high and V139-07 (art/vanguard/game_ready_r139/AUDIT.md:48,53).
- Related: S-EDITOR-02 / GitHub #2, placement ghost (HEAD:257).
- No defect row.
- GitHub #9 [U-VAN] is stale: updated 2026-10-08T10:31:34Z, no labels, 0 comments, re-checked now. PROJECT_GITHUB_PUBLICATION.json lists 162 children; the JSON now has 179.
- Stale rows: V-01 (HEAD:469) says look-2 is "not installed", but it was installed by d0bab7e7 and 16776abc. V-03 (HEAD:471) says the atlas lacks the idle clips, but installed frames.tsv has them at 2428-3195.

Attempt list:

| Era | Count |
|---|---|
| Vanguard installs that verifiably wrote pixels | 9 |
| Installs with unknown pixel change | 1 |
| Rolled-back installs | 1 |
| Gait-only installs | 1 |
| Staged-only rounds | 4 |
| Rounds since Oct 8 (current-model era) | 9, of which 4 wrote pixels |

The author's "about 12" falls within 9-16 depending on how an attempt is counted; it cannot be reconciled exactly.

1. **2026-09-26 08:45, Preview 0.1.0 (a0883914).** Vanguard over the Bedouin Skirmisher; dig, climb and fall stock (disclosed). No verdict found. Vanguard is no longer in the installed ByzantinePreview.
2. **2026-09-26 23:33, Units 0.1.10 (90d596f4).** Vanguard atlas listed in runtime/units/installed.json. No verdict.
3. **2026-09-27 00:34, Units 0.1.11 (1002c7cf).** Whether Vanguard pixels changed is unknown.
4. **2026-09-27 06:44, Units 0.1.16 (53ef6b27).** Author's gear, "every block complete". Author: "I can't see the changes in the game... the Vanguard has a new helmet" (01a0df5f:26269, 09-28T00:29Z).
5. **2026-09-27 20:48, look-2 art-only install (d0bab7e7).** No verdict.
6. **2026-09-28 00:15, follow-up art-only install (16776abc).** Climb and fall in look 2. These pages 0/1 (mtime 2026-09-28 00:13) are still installed. Verdict: "red looks pink" (01a0efed:3759, 09-30).
   - (0.1.27 at 09-28 02:07, 5f0c3f11, left the Vanguard atlas byte-identical and is not counted.)
7. **R122 -> 0.1.56, 2026-10-08 06:21 CDT (journal:2; receipt game_ready_r122/install_receipt.json).** Melee 512-767 and Cheer only; README:53-54 kept walk, sprint, idles, climb, throw and deaths. The install notice (01a0fe71:24238) did not say so.
   - Verdict FAILED: "It was the old one" (01a0fe71:24323, 14:31Z).
   - Cause per FAILURE_REVIEW.md:19-23: "incomplete exported state coverage". It was reproduced on 0.1.57 "without claiming which precise session the author meant". The SE 2.14 swap at 06:43 also left units stock in the 06:55 launch (incident doc).
8. **R123, 10-08 (staged).** Idle/movement only; dig/climb/throw/death retained (FAILURE_REVIEW:36). Blocked by the SE currency gate (README:46-52).
9. **R124 -> 0.1.60, 2026-10-08 17:28 CDT (journal:108-110).** Current idle/walk/sprint. The notice disclosed the legacy actions (25272).
   - Verdict 10-09T18:45Z: "looks good", but missing painted shield and team colour, and runs instead of walking (25288).
10. **R125, 10-09 (staged).** Team-mask fix and walk selector. The selector was dropped from R135/R137 (R135 README:13; R137 README:48-50).
11. **R135, 10-09/10 (staged).** 12 groups hard-coded (prepare.py:16-17,20). Author hold (30018).
12. **R137, 10-10 (staged).** Adds dig and the triangular shield.
13. **R138 -> 0.1.66.** Attempt 1 at 19:07-19:08 CDT rolled back (journal:168-170; evidence/install_conflict_r1.json). Retry 4 installed 2026-10-10 19:57:57 CDT (journal:182); 13 groups, 18 banks.
    - Pre-install disclosure (33764, 21:19Z) and the last line of the install notice (35761).
    - Verdict FAILED 10-11T17:12:45Z (35776): "turns into the old model when throwing javelins... also... attack animations... death animation is still the old death animation".
14. **R139 -> 0.1.67, 2026-10-11 13:10 CDT (journal:238).** Gait only, no art. Verdict pending (QA.json).
15. **TeamHeraldry R4 standing test -> 0.1.69, 2026-10-12 01:46 CDT (journal:340).** Idle colour test that holds the first pose (standing_test/README.md:3-10). No verdict.
    - 0.1.70 and 0.1.71 (PERF-01) changed delivery only, not pixels.

Action-by-action status of installed bytes (0.1.71), from frames.tsv tabulation, the decompile and the live log. Each item has the action, its slots, the state number where known, and the source.

- **Current art** (R135 appearance / R138 export; base pages 4/5 and 18 overlays dated 2026-10-10 18:30-18:40):
  - Walk, javelin kit: 0-127 (R106)
  - Walk, sword kit: 128-255 (R90)
  - Run, javelin kit: 256-383 (R106)
  - Run, sword kit: 384-511 (R92)
  - Thrust: 512-639 (R49)
  - Overhead: 640-767 (R53)
  - Passing cut: 3200-3327 (R69; state 106 only)
  - Dig/fill: 768-887 (R136)
  - Cheer/celebrate: 3328-3551 (R119)
  - Private idles: 3552-4575; native idle rows 984-1495 hold half-phase copies (R135 pack.py:21-25)
  - Live log: melee drawn with baseBankReuse=false (1543, 1577, 1620).
- **Overridden on screen:** every idle range (984-1495, 3552-4575) on 19 tracks is replaced by the TeamHeraldry R4 test colours, held at one pose (standing-rules.tsv; LogOutput:1180 "scope=idle-only", :1348). Its asset_receipt.json says installed:false, which contradicts the README and the log.
- **Legacy look-2 art** (base pages 0/1, 2026-09-28; filled silently into all 18 banks):
  - Climb: 888-983, state 104
  - Throw: 1496-1751, states 4/5/6; live baseBankReuse=true at 1553, 1555, 1556, 1652
  - Arrow death: 1752-1943, state 111
  - Backward death: 1944-2135, states 110/114-116; live at 1578, 1582, 1624
  - Forward death: 2172-2363, state 113
  - Ladder fall: 2364-2427, state 112; waived by the author (GAME_STATE_CHECKLIST.md:25); whether the game ever requests it is unknown
  - Relaxed idle clips: 2428-3195; disabled whenever a current idle slot exists (decompile UnitSprites:962 `num4 >= 3200`; VanguardAnimation.IsCurrentIdle). Lead: unreachable in normal play.
  - Measured gap: 16,704 = 18 x 928 required keys (coverage_red.json:4; AUDIT.md:81-87).
- **Stock art:** the javelin projectile, since no body_javelin is installed (CARRIER_SKIRMISHER.md:304-306,329). Any null slot also shows stock art (decompile :12439).
- **Unconfirmed:** the "old melee" report. All melee keys are current (AUDIT.md:85-87). Lead: a close-range throw read as melee.
- **Approved but never exported** (APPROVALS.md; GAME_STATE_CHECKLIST.md:17,21-24): climb R94 (10-05), arrow death R95-R97 (10-05), melee/forward deaths R98/R99 (10-07), throw R111-R113 (10-07). Disease death R100 is still PROPOSED (:23), and the 2- and 1-javelin kits were never made. All of these predate the R125-R134 appearance and need it re-applied (AUDIT.md:65-66).

Recurring failure patterns:

Architecture:
- Sparse overlays with silent legacy fill. The 0.1.71 decompile at UnitsPlugin :373-398 copies base FrameArt into every null overlay slot (also r137 UnitsPlugin.cs:220-225; V139-02). HasFrameAt cannot tell current art from legacy. Fallback is a design feature (R122 README:36-38; R123 FAILURE_REVIEW:34; R125 README:93).
- Four separate art sources reach the screen with no single owner: Sep-28 base pages, Oct-10 overlays, the Oct-12 TeamHeraldry graft, and the stock projectile.
- Runtime source is split. runtime/units/src/VanguardAnimation.cs is the 33-line R122 version (562c2b5e). The installed routing lives only in round folders (game_ready_r124/VanguardAnimation.cs; r135/baseline_source) and in C:/CodexArtWork. Installs are scoped-delta IL patches, and version metadata is inconsistent.
- Shared live install interference: SE 2.14 swap (incident:26,34), SE gate blocking R123, R138 attempt 1 rollback.

Engineering:
- Scope inherited instead of derived. R135 prepare.py:16-17,20 asserts `len(groups)==12`; R138 plan.json has 13 groups. Approved throw, death and climb never entered an export queue.
- Gates prove preservation, not coverage. R138 verify_package.py:15-17,43 asserts "Legacy row changed" must not happen. 407 checks passed (FAILURE_REVIEW:19-23); see also V139-07. audit_coverage.py (f4fe8eef, 10-11) is RED, checks only key presence, skips the base bank, private slots and projectile, and is not called by guarded_install.py or preinstall_gates.py.
- A failure review fixed only the symptom. R123 named the cause, then kept dig/climb/throw/death legacy in its own matrix (FAILURE_REVIEW:36), and the same failure recurred at R138.
- Corrections dropped between deltas: the R125 walk selector.
- QA claimed untested behaviour: R138 QA.md:32-33 says "he should walk", but the selector had no speed input (AUDIT:17,47).

Standards and documentation:
- No machine-readable coverage manifest. GAME_STATE_CHECKLIST.md is prose and referenced only by R122 README. tools/release/approved_art.json is stale (ff51fc3d, 09-28, pins manifest 2767BBB5; installed manifest is 22fd96eb). The base manifest's provenance stops at r122/r123.
- ART_PROCESS.md:81-87 rule 8 (render the whole unit once; fb92576f, 09-29) was not applied. Context: on 10-08 the author said "we don't need a complete set" (23619) while digging was blocked.
- No tint acceptance check against native units: "red is pink" on 09-30 and again on 10-11 (AUDIT:21,51).
- Trackers stale or divergent: #9; V-01 and V-03; runtime/units/CHANGELOG.md has no entries for 0.1.60/0.66/0.67/0.70/0.71.

Communication and instruction-following (supported cases only):
- **R122.** The agent listed approved "movement, idles, attacks, throws, deaths and victory", plus the items "Map approved attacks, timing and javelin release" and "Export all directions... pack and install the updated sprites" (23612, 10-08T10:40Z). The author answered "Let's continue with the other 3 checklist items" (23619). R122 shipped melee and Cheer only, and its notice (24238) omitted the retained legacy actions. Supported: an agreed item was not fully carried out, and the scope cut was not disclosed. Whether the "complete set" waiver covered approved actions or only blocked digging is a reading (lead).
- **R138.** Author, 10-10T05:09Z: "I think that covers everything now. Shall we get it in-game?" (30544). The reply (30547) did not correct that. Disclosure came 16 hours later (33764) and again in the last line of the notice (35761). This is a communication failure, not an ignored instruction.
- **Gait.** The default-walk instruction (25288, 10-09T18:45Z, recorded in 1e53bd0f) was not implemented in R138. Author: "I've said this probably about 7 or 8 times now" (35776).
- **Dropped as unsupported:** "willfully ignoring instructions". No evidence of intent, and R124 and R138 disclosed the legacy actions.

Structural fix requirement, as acceptance criteria:
1. One machine-readable coverage manifest per unit (e.g. art/vanguard/COVERAGE.json). It maps every native slot range (normal, alternate, private, idle clips, ladder fall, projectile) for each bank (base plus 18 shields) to:
   - an action,
   - an approval record,
   - an appearance version,
   - an export receipt, or an author waiver with quote and date.

   READMEs, QA lists and install notices are generated from it.
2. An extended coverage gate:
   - It checks provenance (page or appearance version), not key presence.
   - It runs on the candidate and on installed bytes.
   - It is wired into guarded_install.py and preinstall_gates.py.
   - Install refuses if any reachable slot resolves to legacy or stock art without a waiver.
   - Target: coverage 16,704 -> 0, and base pages 0/1 referenced by no reachable row.
3. No silent fill. The loader logs per-bank counts of filled, legacy and stock slots at startup, and logs the provenance of each action's first draw (deduplicated per action, not capped at 16).
4. The first line of every install notice lists any action still legacy or stock. The author OKs a non-empty list before install.
5. A whole-unit sheet of every action x 8 facings x both shield shapes, rendered from installed bytes, before asking for review.
6. The TeamHeraldry idle test is either adopted into the manifest or removed.
7. U-VAN-11 depends on this item, and it closes only when the author confirms in game that every action shows the current model.
8. The same manifest and gate apply to U-BOR-06 (ISSUES.md@HEAD:116, the same "Older installations do not certify" text) and to any unit using the overlay loader (lead).
9. Any fix to the 18 banks must not worsen issue 1. Sharing duplicate pages across banks was weighed in DEFERRED_ART_DESIGN.md:90-96 and rejected then in favour of deferral.

**tracking_procedure**

Priority convention: none exists, so one must be introduced.
- No field anywhere: tools/project_work_items.py:14,25-33,82-124; tools/github_work_items.py:174-188. Unknown JSON keys are silently dropped.
- TRACKING.md:20-22 requires exact state words (open, staged, QA, accepted, later, moot). PERF-01 already deviates with "OPEN / PARTIAL".
- Builds repo labels are GitHub's 10 defaults; the only precedent is the closed #4 titled "[P0] ...".
- TRACKING.md and CONVENTIONS.md belong to the Claude lead (OWNERS.md:37), so the lead adds the rule; the author's live request authorizes it.
- Recommendation:
  - In ISSUES.md, put "**CRITICAL (author, 2026-10-12)**" at the start of the Issue cell and leave the state cell `open`.
  - Add one line to TRACKING.md defining that token.
  - On GitHub, create label `0-critical` (#b60205), matching the author's VT2 scheme (memory feedback_github_priority_labels.md), plus `bug` and a "[CRITICAL]" title prefix.

Next free IDs, verified at HEAD a1477443 and in the working tree:
- **PERF-02**: the freeze.
- **V-15**: the art mix. The working tree holds uncommitted V-06..V-14 rows that exist in no commit.
- **U-VAN-16**: optional delivery child. If added, include it in U-VAN-11's depends_on list.
- GitHub numbers are assigned on create; the next is likely #61/#62 (lead).

Steps:
1. Claim in WORK_LOG.md: `| 2026-10-12 | <session> | Track critical PERF-02 and V-15 | ISSUES.md rows; docs/issues/<slug>/ | CLAIMED: ... |` (CONVENTIONS.md:37-38).
2. Defect records following the PERF-01 precedent (cd026c83, 393b04c8):
   - docs/issues/placement-freeze-20261012/REPORT.md, starting `<!-- byzantine-defect: PERF-02 -->`.
   - docs/issues/vanguard-legacy-art-20261012/REPORT.md, starting `<!-- byzantine-defect: V-15 -->`.
   - Each with a GITHUB.json receipt: issue number, labels, body SHA-256, exact title/body/state/label readback, and a duplicate check.
3. ISSUES.md rows only through tools/git/rowcommit.py, one commit per row.
   - Its first line must be unique; rowcommit.py:45-46 silently skips a row whose first line already appears and still prints "committed".
   - Anchors, each found exactly once in HEAD, index and working tree: '| PERF-01 |' for PERF-02 and '| V-05 |' for V-15. V-15 will land between V-05 and the uncommitted V-06 in the working tree; to avoid that, append a marker section with `after: null`.
4. Never `--render` and commit the whole file:
   - HEAD's delivery section has not matched the JSON since 7f677b32 (10-08 17:25).
   - The working tree has already dropped Sol's committed S-LIVESTOCK row (edb25f16).
   - CONVENTIONS.md:34-36 ("never regenerate") conflicts with AGENTS.md:99-102 (`--render`). Lead to resolve.
5. GitHub:
   - Two new issues in Ensrick/shcde-byzantine-mod-builds, cross-linking #60 and #9.
   - #9 is managed by tools/github_work_items.py: republishing belongs to its owner (Codex). A manual comment is allowed only outside the managed section.
6. Hand off:
   - Freeze: PERF-01 owner, Sol thread 01a0fa84.
   - Art: Vanguard owner, Codex thread 01a0fe71 (OWNERS.md:17,24).
   - Neither has the report, because thread 01a0fa7e aborted it.
7. Preserve evidence before the next launch overwrites it (AGENTS.md:17 rule 8). An owner with write access must copy the live LogOutput.log (sha 215198668d55...) and Player.log (sha 318a2be1...) into _work/. Read-only copies exist only in this session's scratchpad: .../scratchpad/evidence-20261012-1906/.

**gaps**

Not established:
- The wall-clock length of the freeze. There is no frame timing, BepInEx lines have no timestamps, the disk log excludes Debug (BepInEx.cfg:99), and HEAD has no frame-time code.
- Whether the simulation also stalls, i.e. whether SetBodySprite runs under EngineInterface.threadLock. The only local game decompile is of an unknown version.
- Realizations after the 16th notice, including Vanguards 15-22 and the base bank on first throw/death.
- How the 0.83-0.91 s splits across read, hash, decode, CaptureBytes and upload. The managed-hash share is an estimate only.
- Whether other multi-bank units freeze, and whether paid Garrison recruitment freezes. Inferred from code, not observed.
- Whether any placement stall existed before 0.1.70. The pre-change logs (e.g. 10-10, 0.1.60.3) predate both the notice and the 18 banks, so they cannot show it.
- How much the BC7/DDS work would cut the cost. It is unmeasured and not installed.
- The cause of the "old melee" observation. No per-slot trace exists.
- Whether the game ever requests state 112 (ladder fall).
- Whether 0.1.11 changed Vanguard pixels, and so an exact attempt count.
- Which session the 10-08 "It was the old one" referred to (stock units after the SE swap vs 0.1.57). R123 reproduced the coverage cause regardless.
- Author verdicts on R139 and R4.
- Which record is right for TeamHeraldry: asset_receipt.json installed:false vs README INSTALLED.
- Who owns the uncommitted V-06..V-14 and R-04..R-07 rows, and who re-rendered the working-tree delivery section.

Contradictions resolved:
- A claim that the log has "no timing evidence" for the freeze: refuted by the page-realized lines.
- "15 Vanguards": actually 16 placement lines, 15 unit numbers.
- "7.7 s blocking on placement": only the 5,999 ms page0 total is placement-linked; page1 (1,681 ms) comes on first movement.
- The heartbeat as "not a clock": it is a lower-bound detector.
- "Fire Siphoner stopped paying after first placement": refuted by the 711 ms page0 at 1313.
- "B9/0.1.69 was what the author saw": he was running 0.1.71.
- "No pre-install disclosure for R138": refuted by 33764 (21:19Z, before the 00:57Z install).
- "Each time the scope cut was mentioned": refuted for R122's notice (24238).
- Idle clips as an active 11,520-key legacy source and the "practice swing" melee lead: contradicted by the code gate at UnitSprites:962. Downgraded to a lead that the clips are unreachable.
- The legacy fill being "only a lead in 0.1.67+": confirmed in the 0.1.71 decompile.
- "Install 0.1.70 at 14:09": it is the 14:01:48 journal entry (9313e3f4 is only the commit that recorded it).
- "Installed bytes = 2acfd54b": the export was 0fcff847, which contains it.
- WORK_LOG.md:1389 is a working-tree line number, and U-VAN-07 is ISSUES.md@HEAD:96.