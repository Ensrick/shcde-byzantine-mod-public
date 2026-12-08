# Byzantine mod: current in-game status

**Author direction 2026-12-07:** we act as APIShared maintainer while Serpens is away: Claude runs the checks he asked for, posts the evidence and merges our PRs into develop (#202 Naval callee scope merged 12-07 as d52345b, #203 terrain broker merged 12-08 as 1f81134, #204 mapper start merged 12-08 as ee642cc (rally flag placed on the Keep with #204 installed: a flag is a decoration projectile, not a building, run byz-20261208-004151-f2d784); #205 and #207 merged; CrynCara #209 VanillaFill stockpile look (closes #208, keeps STK1 record 4/4, so it must ship no later than 0.87.0) merged 12-08 as 15baa70 after local Core 979/979, Content 48/48, runtime 2051/2054 (3 skipped); CrynCara #211 raid recruitment (a raid tunneler without a Tunneler's Guild no longer ends the AI raid recruitment pass; third exclusive span 0x40BF3..0x40C02, Serpens added the Fixes 0x40C02 and moat fixes and verified it in game) merged 12-08 as 5cca523 after AiMilitary native harness 3470 assertions and the same three suites on the merge; #99 closed: no consumer, no reproducible case). Landscape Framework main is 78a2267 (0.3.14 candidate plus the whole 0.3.5-0.3.8 line), pushed to its private GitHub and GitLab repos. Our branches in the Tweaker, Handicap (1.3.10 pushed and merged), Byzantine, Naval and Landscape repos are merged by content audit. Releases and live-game installs still need your go naming the version.

**Decisions waiting for the author (2026-12-03, Claude; default applies until you answer):**
1. Install **SE 2.15.2** + APIShared 0.84.0 + LandscapeAnimals 0.2.3.5 (one command, staged by se215; restaged from 2.15.0 after SE 2.15.1/2.15.2 came out on 12-04). 2.15.0 to 2.15.2 only adds an API overload and two small fixes; Animals 0.2.3.5 only adds the 2.15.2 hash. Rig on 2.15.2 (SerpsMods out): G0 run-20261204-113631 PASS, S1 run-20261204-115617 PASS 111/0 (no regressions vs the 2.15.0 and 2.14.6 rig runs), S5 run-20261204-133811 PASS 25/0 (save/load after 2000: 3 missing, all killed before the save; after 10000: identical ids, owners and types). Earlier S5 run-20261204-122554 stopped at the RAM floor (environment, not a verdict). On 2.15.0 the rig had one unclassified peasant state change in one of three S5 runs (no record lost), not seen since. Live dry run PASS 13 checks (12-04 13:52). Not covered by the gate because they are not installed here: Crusader DE Tweaker 2.11.3 breaks on SE 2.15.x (item 9), so players who use it need the rebuilt release (2.11.13 links against 2.14.6 and 2.15.2) before or with any SE 2.15 rollout. Handicap: live 1.3.9 and the staged 1.3.10 (`B9045CE3`) both link against 2.15.2. Your go must name SE 2.15.2 and APIShared 0.84.0. Default: not installed.
2. Release Handicap 1.3.10 (APIShared lifecycle adapter, default off; staged). Latest evidence 12-04: the staged build, installed by receipt into your game and rolled back afterwards (your 1.3.9 is back, hash 5204ED90), passed its self-test with the adapter on, 37 PASS / 0 FAIL, on APIShared 0.73.4 (run-20261204-131947). Default: not released.
3. Public `codex/` names on SE-related public repos (Ensrick/shcdese-contributions draft PRs #1-#3, four codex/* branches on the public ensrick7/shcde-script-extender fork, Ensrick/redbird-contributions #1/#2) versus your 12-02 rule that Rawra must not learn AI is involved. Default: left as they are (no public deletes), no new SE upstream issues or MRs.
4. Offsite backup of shcde-byzantine-mod (nothing offsite since 10-07; GitLab storage limit). Default: local bundles on D: only (preserve-codex is writing them now).
5. Cataphract full-unit export: the resource-safety hold (since 11-06) and the 45-minute target, which Codex's own cost model says one PC cannot reach. Default: hold stays.
6. A dedicated Windows test account for Codex's isolated rig route. Default: no; tests use the D: rig copy.
7. Balance rule when the Tweaker's health multiplier meets Byzantine profiles (ISSUES FWP-D1-08 options). Default: unchanged.
8. Whether an already-drawn unit may keep its last frame while a new art page loads (avoids the last read-delay stall). Default: unchanged (loads at once). Write-up: runtime/units/recipes/0.1.77.9-engine-reads/FOLLOW_UP.md section 3. #38 (Vanguard page 1) is prefetched since Units 0.1.77.10 (installed 18:07). Second case #42 (read-delay S1 run-20261203-181405, Sentinel 121.3 ms): page 21 was already prefetched at placement but still being read under the 50 ms per-file stress delay when the drawn unit needed it; on this NVMe nothing waits; recorded, no change.
9. URGENT, public mod: Crusader DE Tweaker 2.11.3 (Workshop/Nexus) breaks on Script Extender 2.15.x (SE changed GamePlayerManagerAPI.SetAutoTrade from void to bool; the Tweaker's settings loader then throws at session start). SE 2.15.0 is the official release since 12-01, with 2.15.1/2.15.2 out on 12-04, so players who update SE hit it. The staged Tweaker 2.11.13 (fwp/tweaker-fixes, DLL 4D700F5F) no longer calls SetAutoTrade and links against both 2.14.6 and 2.15.2; GitLab issue #29. In-game evidence on the rig (SE 2.15.2, APIShared 0.84.0, 12-04): full self-test 108 PASS / 3 FAIL / 2 SKIP in 16 min (run-20261204-120854), speed stage 7/7; no MissingMethodException. Two of the 3 FAILs are test faults, not mod faults: a stale Ballista engage check (clamp since 2.11.2) and an economy test fixture that fails only in full-run order (GitLab #31). The third is not explained yet: the lobby tab's two MaxCount lists showed 0 items in the hidden test window while the 10 lobby cap checks passed; SE's lobby view code is identical in 2.14.6 and 2.15.2; please look at the lobby tab in your two-PC check. Separate known limit since 11-27: with APIShared installed, the Miller GoodYieldMultiplier has no effect (APIShared owns that code; GitLab #30); Tweaker 2.11.14 (staged, not released) routes it through APIShared; on the rig one Miller trip then delivers 3 flour, and its skirmish, recruit (APIShared shared events, both hook modes identical) and full runs pass apart from known test-side items (GitLab #31-#33, no player-facing cause found). Choice: release 2.11.13 (SE 2.15 fix only) or 2.11.14 (same plus the Miller fix; one update for players instead of two). Recommended: the Miller fix, shipped as the newest build 2.11.17 (fwp/tweaker-fixes 3bc7724, DLL 541445B5; same mod code as 2.11.14, only self-test and docs changed since, and it carries the final texts). Latest evidence 12-04 22:00: 2.11.17's full self-test on the rig (SE 2.15.2, APIShared 0.84.0), run on a quiet desktop, passed 146 PASS / 0 FAIL / 6 SKIP (run-20261204-214111; installed by receipt and rolled back afterwards). The #31 fixture placed its keep this time (no refusal), so #31 did not reproduce; the lobby-tab check is now a SKIP because a windowless run gives the view no data (GitLab #32), so the lobby tab still needs your eyes. Update 12-07: Tweaker main is now 2.11.19 (a9d153e on GitLab and GitHub: 2.11.17 plus the GitLab #10 fix that stops Script Extender lookups of unit 10000 and unit 0, plus a self-test routing fix); its full self-test passed 147 PASS / 0 FAIL / 10 SKIP (run-20261207-204807, installed by receipt and rolled back), so 2.11.19 is now the build to release; the two unit 10000 checks skip because of a test defect (GitLab #34). Later 12-07: CrynCara's GitHub PR #7 (unit stat rebalance, 2.12.0, simulation version 4, so players on 2.11.x and 2.12.0 cannot play together) is merged, main 349ecca on both remotes; full self-test PASS 179 / 0 / 11 (run-20261207-233245) plus unit patch stage 31 / 0 / 2; Pikeman gatehouse and wall damage are not confirmed in game yet and the texts say so. 12-08: main 7e48e7b adds 2.12.1 (test-only: the unit 10000 checks now run, GitLab #34 closed; in game every unit id check passed, so the 2.11.18 fix is proven; that full run was stopped later by the memory floor in an unchanged stage). Release choice is now 2.11.19 (fixes only) or 2.12.1 (fixes plus the rebalance; same plugin code as 2.12.0). Both release-note drafts are in the Tweaker repo, docs/release/. Needs your two-PC check and your go naming the version to publish. Default: not released.
10. SE 2.15.1 and 2.15.2 were released on 12-04: the cohort (item 1) is restaged on 2.15.2 and rig-tested (G0/S1/S5 PASS); the 2.15.0 stage is superseded and is not the one to install.
11. For your eyes/ears after installs: first-use stock frames, the engine-read cache (units at most 30 frames stale, normally 1-2), CombatAudio bow-only build (#38) when staged, animals, ships' arrow immunity, Fire Siphoner Garrison recruitment, voices; Garrison 0.5.5.5 (installed 22:00, G0/S1 PASS): offer details now show on hover only, and clicking a Ruin you already own no longer captures it.
**Overnight 2026-12-03/04 (Claude, nothing new installed after 22:00 except Garrison 0.5.5.5):** Garrison 0.5.5.5 `6B9DE1B4` installed 22:00 (receipt 20261203-220043; G0/S1/S4/S5 PASS on the live game). Self-test harness 0.1.31 to 0.1.43 landed (S5 save/load census, N1 naval scenario, S3 full Armorer setup with a fixture map, #170 cargo stages, modal-dialog fail-fast, Maps-folder check); S3 Full passes for the first time (live run-20261204-034850, rig run-20261204-035728). APIShared: #194 merged into develop (bd27ff1); our drafts #99, #170, #202, #203, #204 open, Serpens wants them finished before 0.85.0 (#201). #202 (Naval broker route) has its acceptance evidence posted: post-reload ship order refused on develop, acknowledged only with the new scope; 96,817 unrelated reachability calls unchanged in an AI-lord skirmish. Naval co-installs with Serpens's Pathfinding develop on the rig (run-20261204-063038). All of that is rig-only; the live game is unchanged apart from Garrison. Open: #170 cargo rerun on a stock map, #204 acceptance (rally flags await Serpens), Landscape Framework 0.3.10 on #203, own-launcher scripts in companion repos (ISSUES SELFTEST-OWNLAUNCH-01).
**Morning 2026-12-04 (Claude, rig-only; live game unchanged since Garrison 0.5.5.5):** APIShared PRs, evidence on the D: rig: #202 (Naval broker scope) post-reload pair posted, 96,817 unrelated calls unchanged; #203 (terrain broker) Landscape Framework side proven (LF 0.3.11, editor self-test 35/35, a readiness bug in our LF 0.3.9-0.3.10 found and fixed); #204 (mapper start) SDK 1.0.0.4 on the shared hook, Garrison and editor starts in the approved order, camera suppression shown, rally flags await Serpens; #170 (retained workshop cargo): the stock game itself turns any carrier whose workshop is demolished back into a peasant, so the feature has no native basis; options posted to Serpens, PR stays draft. Co-install fixes staged, not installed: Landscape themes 0.4.2.3 (shares 0xD90D0 with Serpens's Pathfinding through APIShared; needs your look at tiles/trees before any live install) and Naval 0.2.11.x (needs a released APIShared 0.85+ with #202; live stays on Naval 0.2.9.1). Self-test harness now at 0.1.63-0.1.64 with naval, Landscape Framework, mapper-start and #170 cargo scenarios.
**Preview version collisions (startup-perf, 2026-12-03):** Preview 0.1.18.9 is both the cold build installed 16:45 (`1f75953b`) and Codex's private RC `e3f374f4`; 0.1.18.10 is both the build installed 17:17 (`7c3cde96`) and Codex's never-installed `3f512cacc`; 0.1.18.8 names PRV-05 `d6115c35` and an unstaged cold build. Installed DLL hashes and receipts identify the builds; the next Preview is 0.1.18.12 (0.1.18.11 `693de15f` was then installed at 17:36, receipt 20261203-173531). The Codex fold Units 0.1.77.10 / Preview 0.1.18.12 / CataphractTest 0.1.1.11 was installed 18:07 (receipt 20261203-180731) and main holds that lineage since merge 39b94c59; then Units 0.1.77.11 `6B064B9A` / CataphractTest 0.1.1.12 `3DB60705`, built from main (runtime/units/recipes/0.1.77.11-main-reconcile/README.md), were installed at 18:47 (receipt 20261203-184655; G0 run-20261203-184730, S1 run-20261203-184909, S5 run-20261203-185208 all PASS), and Preview 0.1.18.13 `16A82CC4` (main 2bb23873, FrameSpec) at 19:04 (receipt 20261203-190420; G0 run-20261203-190455 PASS, S1 run-20261203-190624 PASS 108/0).
## Script Extender upstream: no issues, merge requests or comments (author direction 2026-12-02)

The author to Codex on 2026-12-02 at 17:59Z (Codex root thread 01a0fa84): "It doesn't matter as long as we DO NOT let Rawra know AI is involved. If that's an issue, then don't submit issues to SE". AI involvement already shows on the SE GitLab (MR !28 ends with the Claude Code attribution line, MR !29's description says Codex assisted, and the !29/!30 source branches are named codex/*), so the second half applies: no agent files Script Extender issues, merge requests or comments, and none go to Rawra's RedBird either (inferred; the author's confirmation is decision 3 above). Findings stay in our records: shcde-framework-plan/evidence/SE_REQUESTS_2026-11-27.md and PLAN.md section 12. State on 2026-12-03: Rawra closed issues #200-#207 at 11:21Z labelled addressed / in-for-next-update, closed MR !28 on 12-01, and rejected MR !30 (12-02 09:05Z: the #202 event-argument pooling is deliberate) and MR !29 (12-02 09:16Z: no real mod needs it, weak guarantees, hot-path cost). Neither MR will land. Ensrick/redbird-contributions PR #1 is superseded by #2; both stay as they are under this rule (no public writes).

## Ready for the author's go: Script Extender 2.15.2 + APIShared 0.84.0 (staged 2026-12-04, NOT installed)

Nothing below is in the game yet. Installing needs your go naming **SE 2.15.2 and APIShared 0.84.0**.

| Change | Now | After |
| --- | --- | --- |
| Script Extender (official package 79262103, hash checked against GitLab) | 2.14.6 `904F735A` | 2.15.2 `56C2C172` |
| APIShared (official release, hash checked against GitHub; same 82 files; still the latest) | 0.73.4 `788B066D` | 0.84.0 `7F487860` (handles 2.15's reused event arguments) |
| LandscapeAnimals (built from landscape `5a03e53a`) | 0.2.3.3 `E6B8E4F1` (refuses SE 2.15) | 0.2.3.5 `9FBD4E5D` (admits 2.15.0 and 2.15.2; no behavior change) |

No other installed plugin changes: the compatibility gate passes all 34 installed assemblies against the new
pair with the same warnings as today (native patterns 370/370, SDK contracts 11/11).

**Not installed here, so not in the gate:** Crusader DE Tweaker 2.11.3 (public) breaks on SE 2.15.x (its settings
loader calls `SetAutoTrade`, which changed from void to bool); the staged 2.11.13 links against 2.14.6 and 2.15.2
and must ship before or with any SE 2.15 rollout for players who use it (decision 9). Handicap 1.3.9 (live) and the
staged 1.3.10 both link against SE 2.15.2.

**One command** (game closed; it holds the install lock across both updates):

```powershell
pwsh -NoProfile -File tools\dependencies\apply_dependency_cohort.ps1 -Manifest C:\Users\danjo\source\repos\shcde-framework-plan\.local\se2152-api084-txn-20261204\COHORT_MANIFEST.json -OutputRoot <fresh folder on C:>
```

Add `-DryRun` to check everything without writing. **Evidence:** dry runs PASS on the live game (twice on 12-04)
and on the D: rig; on a reduced copy of the live install an injected failure restored every file, a full apply
installed in 120 s, and its rollback restored every file exactly. Rig on 2.15.2: G0, S1 and S5 PASS (decision 1).
**Rollback:** the same script with `-Rollback -CohortReceipt <apply folder>\COHORT_RECEIPT.json -OutputRoot <fresh
folder>`; any failure during the apply restores the previous set by itself. **After the install:** a silent G0 on
the live game, then your look in game. Record: shcde-framework-plan/.local/se2152-api084-txn-20261204/README.md and
RIG_RECIPE.md (the superseded 2.15.0 stage is in se215-api084-txn-20261203).

**2026-11-28 morning (Claude):** PERF-02 (first-placement stutter) now passes its accepted rule in two
consecutive silent S1 runs (run-20261128-094538, -094844; worst Byzantine first placement 63-66 ms, was
up to 186 ms). Opening the Byzantine editor tab costs our code 3-4 ms. **For your eyes:** how first
placements feel in play. Nothing was installed this morning; the installed set is unchanged since 17:43
yesterday. Progress and the resume order: shcde-framework-plan/evidence/CLAUDE_CONTINUATION_2026-11-26.md
("Fifth wave").

**Stop point 2026-11-27 18:05 (Claude):** all agents stopped, nothing running, lock free. Installed now:
Units 0.1.77.7, Preview 0.1.18.7, CataphractTest 0.1.1.7, TeamHeraldry 0.1.7.2 (receipt
runtime/abi/receipts/20261127-174318.json; G0 run-20261127-174735 PASS) on top of the evening
installs below. Resume order: shcde-framework-plan/evidence/CLAUDE_CONTINUATION_2026-11-26.md,
section "Stop point".

## Evening installs - 2026-11-27 14:12 (silent G0 run-20261127-141408 OVERALL PASS)

| Change | What it does | Evidence |
| --- | --- | --- |
| ByzantineUnits **0.1.77.1**, ByzantinePreview **0.1.18.2** | PERF-02 attempt: art pages are read and hashed off the main thread before first placement (59 `prefetch-take result=ok` rows in S1) | S1 run-20261127-141859 still FAILS PERF-02: 7 first placements with one frame of 138-182 ms; the remaining cost is texture upload / sprite creation (being attributed) |
| CataphractTest **0.1.1.1** | Accepts Units 0.1.77 and exactly 0.1.77.1 (every Units member it binds proven identical); art files unchanged | `[CAT_TEST] loaded version=0.1.1.1 dependency-contract=accepted` |
| ByzantineArmorerUI **0.2.6**, Medium goods **0.1.3** | Medium economy can later move to APIShared shared storage; with the flag off (default) it runs the same private path as 0.2.5 | `owner=private reason=flag-off`; all Medium/Goods ready lines present, no errors |

**Later installs (15:13-15:28):** Units **0.1.77.4**, Preview **0.1.18.5**, CataphractTest **0.1.1.4**,
TeamHeraldry **0.1.7.2** (receipts 20261127-151321.json, 20261127-152810.json; silent G0
run-20261127-152852 PASS). First placements now spread their art uploads (one new page per frame)
and Heraldry banner files are read once in the background: S1 run-20261127-153351 has 2 slow first
placements (133 and 111 ms) instead of 7-9 (up to 186 ms). **For your eyes:** a unit type's first
appearance shows the stock sprite for a few frames until its Byzantine page is ready, and in the
editor the Vanguard hover preview showed the stock sprite in 4 of 9 samples (a fix is being built).
`FirstUseArtBudget = false` in the `[Performance]` section of the Units and Preview configs restores
the old behaviour. Also new: units carry APIShared exact identities once an APIShared release with
that service is installed (inert on 0.73.4).

**S5 with 4 computer lords** (run-20261127-153650): about 2,535 live units, two save/load cycles with
every unit accounted for, all 4 lords building and recruiting. One Rawhide error under that load
(ISSUES RAWHIDE-01).

**S5 stress with real battles** (run-20261127-142829, harness 0.1.17, 2 computer lords): 19 PASS,
0 FAIL. At the 500-unit step, 464 spawned units all came alive, fought (231 melee and 77 arrow
kills, every one of the 300 deaths attributed), and the game tick stayed at p99 28 ms / max 39 ms
during the battle; both computer lords ran their economy and recruited. The 2,000-unit step did not
start because the run projected too little free RAM (5.7 GiB free at the time); margins are being
calibrated from measured data (0.11 MiB per unit). Animals 0.2.3.3 kept `mode=SinglePlayer
balance=on` inside the running skirmish.

## Afternoon installs — 2026-11-27 (all verified by silent G0)

| Change | What it does | G0 |
| --- | --- | --- |
| ByzantineNaval **0.2.9.1** | Ships are no longer spawned for player 1 when the local player slot is unknown (FWP-U-37b); **ordinary arrows deal no damage to ships** (your request N-15, 2026-10-05; bolts, rocks, fire and melee unchanged) | run-20261127-130356 PASS |
| LandscapeAnimals **0.2.3.2** | No animal stat or damage writes in multiplayer games or lobbies; single-player Hyena table changes are undone at every map load (FWP-U-36a) | same run |
| Imperial Garrison **0.5.5.4** | Fire Siphoner recruitment from the Garrison bills the raw stockpile pitch Units expects (it could not be recruited before); saves with very long Garrison/Ruins or unit histories load (identity-history codec) | same run |
| VanguardBalance **0.1.0.1**, VanguardLiveSliceProbe **0.1.0.2** | Moved from loose DLLs into plugin folders with info.json NetworkMode 0 (same reasoning as your 2026-11-26 go for four plugins); loose DLLs archived | run-20261127-131532 PASS |

Plugin load is 4.9-5.3 s in the last three runs (the 7.65 s reading at 12:15 was a one-off).
Also measured today: **S1** editor placements: all checks pass except PERF-02 (7 first placements of a
Byzantine unit type have one frame of 127-151 ms while its art pages load; fix in progress).
**S5 AI stress**: a skirmish with 2 computer lords now starts and runs; the engine's own unit ceiling
is **2,999** (`PlayState.chimps_limit`), so the 10,000-unit target is capped by the game itself; the
first spawn step is waiting on a harness memory-reading fix. Still for your eyes: animals' look, the
ships' arrow immunity in a real fight, Fire Siphoner Garrison recruitment, and voice speakers after
fast shift-click selections.

## Faster startup, info.json releases, Handicap 1.3.9 — 2026-11-27

**Installed 11:59-12:02 America/Chicago (Claude).** Silent G0 `_work/selftest/run-20261127-120354`:
**OVERALL PASS**, main menu 18.0 s after harness arm, no Byzantine/companion Error/Fatal, peak job
commit 8.33 GB.

| Change | Effect / evidence |
| --- | --- |
| HospitallerTest **0.1.3.3** (startup-perf agent; built from installed 0.1.3 source plus the deferred loader only) | Art pages are verified and decoded on a background thread and uploaded one per frame. Hospitaller load **3,163 ms -> 262 ms**; all 22 plugins **7.2 s -> 5.0 s**. Decoder self-check PASS. Its "art ready" line was not yet logged before the G0 run ended, so the time until the art is ready is still being measured. |
| ByzantineCombatAudio 0.2.0.1, ByzantineHopliteBalance 0.3.1.1, ByzantineTeamHeraldry 0.1.7.1, MamelukVoiceTest 0.1.0.1 (author go 2026-11-26) | Each adds info.json with NetworkMode 0; IL otherwise identical to the installed build. The four SE "Mod has no info.json" startup errors are gone (FWP-U-36b). |
| CrusaderDEHandicap **1.3.9** replaces 1.2.2 in this game (author go) | 1.2.2 still changed gold and costs in multiplayer; 1.3.9 is the release with Codex's save fix. G0 log: `Loading [Crusader DE Handicap 1.3.9]`. |

Receipts: `runtime/abi/receipts/20261127-115912.json` .. `-120237.json`. Also tested and removed
again: CrusaderDETweaker 2.11.3 (Engineer Speed hotfix) passed its own windowless Speed self-test
(receipts `runtime/abi/receipts/20261127-120645.json`, `runtime/game_install/retirements/20261127-120814-retire.json`);
the Tweaker is not part of this game's set.

**12:12-12:16: APIShared 0.73.4 + ByzantinePreview 0.1.18.1 installed** (receipts
`runtime/dependencies/apishared/20261127-121238-install.json`, `runtime/abi/receipts/20261127-121151.json`).
Preview no longer detours the native speech functions; with APIShared 0.47+ it registers one
`UnitVoiceEvents` rule, so APIShared is the single speech hook owner (plan P8-04). G0
`_work/selftest/run-20261127-121519` **OVERALL PASS**: "Hoplite voice ready through APIShared 0.73.4.0
UnitVoiceEvents (Troop.Dispatcher, Ready): 26 one-to-one speech clips". The other Byzantine voices
(Units families, Hospitaller, Border Rider, Mameluk test) route through the same Preview rule.
**Your ear check:** the speaking unit is now chosen when the line plays (latest click within 0.5 s,
else first selected unit); listen for wrong speakers after fast shift-click selections. Open: plugin
load measured 7.65 s in this run (Preview 2.87 s, Units 1.98 s), up from 5.0 s; under investigation.
Naval 0.2.9 (FWP-U-37b) was installed at 12:17 and rolled back because its silent check could not
run while another game was open; it is next in the queue.

## Script Extender 2.14.6 and clean startup — 2026-11-26

**Installed 16:10-16:12 America/Chicago (Claude), author's exact-version go given the same day.**

| Change | Evidence |
| --- | --- |
| Official Script Extender 2.14.4 -> **2.14.6** (`904f735a`), through `tools/dependencies/update_script_extender.ps1` | `../shcde-framework-plan/evidence/contributions/byz-se2146-update-20261126-claude/UPDATE.json`; rollback `../shcde-framework-plan/.local/se2146-rollback-20261126-claude-1` |
| **LandscapeAnimals 0.2.3.1** in the same transaction: admits the reviewed SE 2.14.4/2.14.6 builds (0.2.3 refused 2.14.4 and kept the stock animals) and carries Sol's committed polling change. Art unchanged | `../shcde-landscape-themes/runtime/releases/animals_r5_se2144/` (SE_REVIEW.md, INSTALLATION.json) |
| **BorderRiderActions retired**: the installed 0.1.4 refused at every startup (stale Preview pin, FWP-D2-05) and drew nothing; moved byte-verified to `BepInEx/plugins_archive` | `runtime/game_install/retirements/20261126-161234-retire.json` (restore command inside) |
| AbiCheck after all three | PASS, 33 assemblies on SE 2.14.6, 14 pre-existing shared-native-site warnings |
| Silent G0 launch, `_work/selftest/run-20261126-161827` | **OVERALL PASS**: main menu 19.1 s after the harness armed, no Byzantine/companion Error or Fatal, no Unity exception block, all 31 restore actions and 5,331 plugin/config hashes verified; peak job commit 8.38 GB, game working set 4.00 GB |

Still open: one SE native diagnostic report per launch, a null-read access violation at the same
JIT code offset (`...5DDA`) during the Extender's own "Applying Managed Detours" step, right after
it creates the `GetRadarFromFile` detour; the game continues normally (a first-chance exception
Mono handles, not a crash; not yet attributed to a method). The SE "Mod has no info.json" lines for
CombatAudio, HopliteBalance, TeamHeraldry and MamelukVoiceTest remain (FWP-U-36). The only
visible difference expected: the animal plugin is active again on SE 2.14.x (it had been refusing
since the 2.14.4 install), so new Byzantine-palette animal placements get the Greek animals. The
retired Border Rider bank drew nothing before, so its removal changes nothing on screen. Animal
look and behavior still need your in-game verdict.

## Fire Siphoner attack audio removal — 2026-10-07

**Installed: ByzantineUnits 0.1.49, 2026-10-07 at 17:18 America/Chicago.**
The author rejects the per-damage-interval cacophony. The custom attack-sound
producer, damage-event subscription, native sound binding and hit/kill playback
are removed completely. Only the previously requested visual bash cadence remains;
its timing does not change melee DPS. No replacement sound fix is attempted.
Issue [F-03](runtime/units/FIRE_SIPHONER_ATTACK_AUDIO_ISSUE.md) records the repeated
failure, existing swap-only policy, mistaken hurt-sound/damage interpretation,
and entry-point process correction. Sentinel 0.1.48 work and all other installed
art, audio, voices, configs, flame mechanics and unit sizing are preserved.
404 offline checks and zero-warning builds passed. The compiled removal audit
preserved 801 unrelated methods and 167 type layouts and rejects the withdrawn
Siphoner sound bindings/subscriptions. [Scoped receipt](runtime/units/release-receipts/fire-siphoner-0.1.49/install.json)
and its compiled report record deployment. The game was not launched; listening
acceptance awaits the author's next session. Backup:
`runtime/units/backups/20261007-171840-fire-siphoner-attack-audio-removal`.

## Previous scoped update — Fire Siphoner, 2026-10-07

**Installed: ByzantineUnits 0.1.46**, source `51fa88ee`, at 13:33 America/Chicago.
Exact Siphoners draw 10% smaller in every pose/shadow, with matching nozzle offsets;
flame range is 10.5 tiles instead of 14. A zero native fire-table result no longer
prevents the scoped direct-contact override. Logs now measure actual HP removed.
Both complete native melee bashes advance in two updates per phase, approximately
1.5 times faster visually. This does **not** increase melee DPS. The macebasic
accents from this release were rejected as sound spam and withdrawn in 0.1.49. 90% fire resistance and half-frequency ground ignition are retained.

398 offline checks, zero-warning builds, 11 isolated native burn/cadence cases,
and preservation of 702 unrelated compiled methods/148 type layouts passed.
All unrelated installed art/audio/config stayed byte-identical; the game was not
launched. **Live damage, timing, sound and size acceptance remain pending.**
Backup: `runtime/units/backups/20261007-133320-fire-siphoner-stream`.
See [the current QA guide](runtime/units/FIRE_SIPHONER_FLAME_TEST.md).

**Prepared, not installed:** [team-colored trousers](art/fire_siphoner/trousers_scale_r1/README.md).
The 3D red/blue previews await author review before full sprite export. Original
boots/gloves, geometry, grips and actions remain untouched. This section supersedes
older Fire Siphoner deployment notes only; other units retain their own receipts.

## Latest scoped update — Fire Siphoner, 2026-10-03

**Installed: ByzantineUnits 0.1.38 and the accepted Fire Siphoner's first animation
assembly.** It has 3,496 frames, eight-direction alert/rest/inspection, approved
walk, reserve run, both bashes, cheer, low/middle/high aiming and both falls with
equipment drops/blood. Separate per-frame nozzle metadata is installed; flame
art is not baked into the unit. The separate flame stream/mechanics, clean/bearded
spawn bag and new device effects remain pending. Additional approved join clips
are retained in the source beyond this first native-state routing.

The [scoped receipt](art/fire_siphoner/game_r1/install_receipt.json) supersedes
the older Fire Siphoner status below. All 136 installed files were rechecked;
127 unrelated previous files stayed byte-identical, and other plugins/config
were preserved. The accepted source model is unchanged. Offline checks passed;
no game launch or author live QA occurred during this install. Next:
[Fire Siphoner in-game checklist](art/fire_siphoner/game_r1/IN_GAME_QA.md).
This updates only Fire Siphoner deployment; the other rows below remain historical.

Reconciled 2026-09-27 against installed manifests, the game's 19:59 session log, the 19:48 selective Hoplite rest receipt, and the 20:56 Sentinel-only jog receipt. This is the working list for visible changes and QA. A rendered review, committed source, an installed file, a new game session, and an accepted in-game result are **different states**. Update this file when an install or author QA changes a state; older handoff and animation notes are historical snapshots.

The local repository has no Git remote, so it cannot currently host GitHub issues. [ISSUES.md](ISSUES.md) lists the full active and later backlog; this file tracks exact deployment and the immediate QA queue. The two install receipts below and the installed plugin files take precedence over old prose saying something is or is not installed. Do not install from uncommitted working-tree art while other chats are editing it.

## What is installed now

| Package | Receipt / evidence | What can be tested | Acceptance still needed |
| --- | --- | --- | --- |
| ByzantinePreview 0.1.8 | Selective Hoplite rest runtime/art update at 19:48; all 65 files hash-match the game folder. It changed only the DLL and four rest-atlas files; the 19:59 session loaded it. | Darker Hoplite main/alert with longer-reach attack, 256-frame eight-facing relaxed idle, 120-frame dig/fill art, Greek voices and spear impacts; Border Rider's new naminoff horse, shadow and four coats; private Lord atlas and Options portrait | Author accepts digging and reports the earlier shield clip fixed, but rejects the relaxed pose's wide stance and forward shield placement. Horse look, Lord choice/save/load and other art need visual QA. |
| ByzantineUnits 0.1.23 | `runtime/units/installed.json`, source `a77b4e4` DLL with a **Sentinel-only double-cadence atlas swap at 20:56**; installer verified all 128 files and preserved 124 other plugin files. No game session has loaded this jog yet. | Native-style Byzantine editor tab; Vanguard, Sentinel, Cataphract, three Varangian loadouts, Icon Bearer and Fire Siphoner; Cataphract horse/gold/weapon variants; Varangian voices; revised armor order sounds; grounded Sentinel jog after next launch | Sentinel stride and foot sliding at its actual travel speed, plus every unit's appearance and behavior, recruitment, team colors, voices, and order audio in a live game |
| StrongholdStaticPreview 0.4.5 | Installed `BepInEx/plugins/StrongholdStaticPreview/info.json`; startup log says experimental Garrison ready; `../stronghold-static-preview/README.md` | Native Stone Barracks-based Imperial Garrison experiment with eight provisional slots and a Bedouin-style recruitment panel; older Ruins preview remains visible on old maps | Placement, coexistence, payment, recruitment, save/load, footprint and panel behavior; prices are provisional |

`ByzantineUnits` 0.1.24 is committed as `f8c4b98` but **not installed**: its exact-tag Vanguard moat dig/fill refusal is absent from the live 0.1.23 DLL. The Greek refusal lines are text drafts, not recorded or wired audio. Keep the gameplay rule as a separate install and QA step after the currently installed Hoplite color is judged.

The Preview receipt names source commit `a91ca7f` but also lists uncommitted Lord and Border Rider atlas changes; that commit alone cannot reproduce the installed pixels. The 18:34 full install added the provisional naminoff horse but unintentionally restored brighter Hoplite art. The selective 18:51 install restored the darker main/alert and added private rest/dig, retaining all 45 other files byte-identically. The 18:57 art update changed only Hoplite's main atlas for longer attack reach and backed up the 18:51 package at `runtime/preview/backups/20260927-185747-hoplite-art`. The full installer now refuses to replace or omit receipted Hoplite art unless an explicit override is passed. The editor/Garrison roster order is **Hoplite, Sentinel, Vanguard, Border Rider, Cataphract, Varangian, Icon Bearer, Fire Siphoner**. The editor has ten pictures because the three Varangian loadouts each have a button. A native carrier used without an exact Byzantine identity should remain a native unit.

## Requested changes and next visible delivery

| Request | Current state | Next action / QA observation |
| --- | --- | --- |
| Hoplite size, smaller chest arrow, alert facing, Greek lines, spear-hit sounds | Installed. Main art is 0.90 scale; the smaller B4 arrow and 240-frame all-facing alert are packed. The author reports this baseline looked good at the last check. | Recheck only if the new rest/dig art exposes a regression; ordinary Pikemen must stay stock. |
| Hoplite darker, Archer-like team color | **Restored at 18:51.** The author approved the darker look; main and alert use it again, with mask strength 1.0. | Confirm color still matches that accepted look after the next launch. The full installer now refuses to overwrite receipted Hoplite art without an explicit override. |
| Hoplite relaxed shield/hand clearance; shovel grip, dirt and shield on back | **Eight-facing rest installed at 19:48, but author rejected its pose in live QA.** A corrected 256-frame B5 C atlas is packed and reviewed **offline only**: the stance narrows without stepping forward and the shield lowers beside the left boot. The shield clip appears fixed and moat digging is accepted. The 120-frame dig remains unchanged. | The 256→256 rest-only installer passed real dry-run and rollback tests; install the revised art for in-game QA after the separately installed Sentinel jog is judged. A quick inherited elbow reposition at phases 7–8 remains for later polish. Test reverse-played filling separately. |
| Hoplite jog between Archer and Crossbowman speed; ladder climb; smoother, longer thrusts; helmet shine; victory button | **Longer reach installed at 18:57:** 24 attack frames extend the spear about 54 mm without changing the other 1,246 frames. Author reports directional attacks work. A coherent polished-steel helmet art set for all four tracks (1,886 frames) passed cross-track audit and real read-only installer dry-run, but **is not installed**. Jog art is staged; movement speed gate remains disabled pending live evidence. Ladder climb art and an exact-ID runtime route are staged but Off by default, and ladder destruction/fall still needs art. The native-menu Cheer fix is source-only; the existing small button covers some stock troops. | After Sentinel gait QA, install and judge helmet/rest as a separate art pass. Attack timing/smoothing, jog routing and ladder permissions/fall remain open; do not expect them from the current install. |
| Border Rider shadow, horse, and Bay/Black/Iron Grey/Chestnut coats | The new naminoff horse model, baked shadow and four-card saved coat selector are installed. The 19:17 game log records both horse and rider layers drawing. Its installed manifest still labels the render a rough candidate and has no horse team-color mask. | Author visually compares the horse and shadow, then tests a four-spawn coat cycle and save/reload. The rider's newer Warrior outfit is separate and not installed. |
| Border Rider warrior outfit, darker team-color clothing, Chi-Rho shield, black beard and fitted cavalry bow | Source/review work only; no new packed/installed atlas for this look. | Finish the art and both sprite layers, review at native size, then install as a separate candidate. Carrier stats remain the native Horse Archer's. |
| Cataphract horse colors, mace/lance and rare gold lamellar | Installed: the 56-card cycle gives 8 gold riders, 2 per coat, split between mace and lance. | Verify spawn distribution, team plume/pennon, horse scale and sound in game. The shared death still shows a mace for lance riders. New shield variants are future work. |
| Vanguard gear and special relaxed idles | Installed atlas is **look 1**. Look 2 is now a separate **packed, dry-run-validated but uninstalled** 3,544-frame QA candidate: all carrier blocks and three special relaxed-idle clips have art. Native-size eight-facing sheets are in `art/vanguard/review/`. The installed atlas has **no frames for those clips**, so they cannot appear until the swap. | Install this one atlas after Sentinel jog QA and with the game closed; then judge helmet, lamellar, team color, javelins and special idle timing. Javelin-count variants/mechanics remain open. |
| Varangian three loadouts, native voices and replacement armor order sound | Three older loadouts and 19-line voice pack installed. Armor-order code was repaired and reinstalled at 17:51 for move, target, building and wall orders. New Nordwar armor and helmet were committed after the 19:17 game session began; they are review/source work, not rendered in the installed atlas. | Finish remaining geometry checks, render/pack the new gear, then install as a separate labeled QA candidate. Verify armor order sound against a stock Swordsman. |
| Sentinel, Icon Bearer and Fire Siphoner art and sounds | The cadence-matched grounded Sentinel jog replaced the preliminary 20:26 pass at 20:56. Newer Sentinel gear remains under review; Icon Bearer and Fire Siphoner atlases were unchanged. Only Hoplite and Varangian have installed bespoke voice packs; other Greek voice sheets are scripts, not audio. | Check Sentinel foot contact and stride against actual travel speed in a new game session; continue animation/team-color QA. Record and wire the other voices only after the English scripts are approved. |
| Byzantine Lord choice, cathedral style and custom AI Lord appearance | The gilded-helmet Lord atlas and Options portrait were installed at 18:12 but have **not been loaded or seen in game yet**. A still newer masked-helmet variant is being developed separately. The installed config has `PrivateAppearance=true` but `PlayerByzantineAppearance=false`: the player must choose the ninth Byzantine portrait in pregame single-player Options. That route uses Crusader building style. No in-game choice/save-load evidence or four AI packages is recorded. | Test the pregame Options tile, cathedral, player appearance and save/load; review the masked-helmet variant separately. Register AI packages before expecting those four AI Lords. |
| Eight-slot Imperial Garrison and unit recruitment | Experimental native building is installed, **not accepted**. The eight slots use provisional carriers/prices and the Bedouin panel. | On a disposable map, test placement, selecting, one paid recruit per slot, missing-resource cases, native Barracks coexistence and save/load. Record each outcome; fix the first failure before treating it as complete. |
| Byzantine unit balance | Not active. Units still use native carrier combat stats; Garrison gold values are provisional. | Apply the reviewed `runtime/BYZANTINE_BALANCE_CANDIDATE.md` values through exact-ID hooks only, then live-test each unit. |

## Author observations to preserve

| Report | Follow-up state |
| --- | --- |
| Hoplite team color looked too bright and needed to be darker, closer to the vanilla Archer. | The approved darker art was restored at 18:51 after the 18:34 regression; it awaits a quick visual confirmation. |
| The Border Rider had no shadow. | A shadowed atlas is installed; the author has not yet accepted its appearance in-game. |
| The Varangian still played a Swordsman clank. | The old audio route had three native-matching bugs. A corrected DLL was installed at 17:51; the 17:53 startup log shows its clips loaded but contains no order-event result yet. |
| Sentinel jog looks like repeated hopping. | The old 32-frame loop had both feet airborne through much of the cycle. A first grounded pass was installed at 20:26, then replaced at 20:56 with two grounded strides per run cycle to better match travel distance. Exactly 248 run crops differ from that first pass; eight starting frames match, and 1,623 non-run slots remain byte-identical. **The 20:56 version awaits game load and author QA.** |
| Requested changes from yesterday and today are not appearing consistently. | Audit found a mix of installed but untested art, staged-only art, and stale handoff status. Do not mark a request done solely because its source file exists. |

## Current QA order

1. **Installed baseline:** judge the new Sentinel jog and confirm the 17:51 armor-audio fix, the already installed Hoplite alert, Border Rider shadow/coats, Lord tile, and experimental Garrison. Record observed pass/fail, not merely “loaded.”
2. **Next Hoplite QA:** confirm the restored color, rest clearance, dig/fill shovel and shield, and longer spear reach. H-05 jog and H-06 ladder still need safe runtime routes; do not claim them as in-game fixes.
3. Vanguard look 2 has a complete dry-run-ready atlas; install it as its own QA change after Sentinel jog review. Review and pack the newer Border Rider, Varangian, Sentinel and Lord looks as separate changes. Recheck unit identity isolation each time.

Never launch the game or seize the desktop for QA. The author runs the game. Install only while it is closed, using the package's dry run, verified install and rollback path. Preserve concurrent work in the shared checkout.
