# Icon Bearer "no frame for body_bedouin_healer" lines and slot -1 fallbacks, offline diagnosis

2026-10-13, Claude (SHCDE Expansion). Lead from the 20:43 author session (PROGRESS.md 2026-10-12 22:20). Installed Units `178aedb3`, Icon Bearer controller `e3b90f33` (0.1.8), Preview `4f4908f8`.

Method: read-only. One investigator decompiled the installed DLLs (ilspycmd, by SHA-256) and read both preserved author logs (19:06 `21519866`, 20:43 `0ADBC14B`, `_work/critical-20261012/evidence-*`). An independent verifier re-checked every citation; its corrections are folded in. Decompile line numbers refer to ilspycmd output of the installed bytes and are reproducible from them. Nothing was installed, built or launched. **Diagnosis only: nothing is fixed.** Full structured result: [evidence.json](evidence.json).

## Summary

ByzantineUnits (178aedb3, loaded as 0.1.71 at log line 918) prints the 40 'IconBearer: no frame for body_bedouin_healer slot N' lines (20:43 log lines 1760-1832) from its SpriteMapping.SetBodySprite hook (units/ByzantineUnits/UnitSprites.cs:984-992). Its installed Icon Bearer bank has normal frames only at slots 0-127 and 384-1599 (frames.tsv). Every native slot 128-383 therefore misses, and the hook returns without assigning, leaving the stock GM 209 sprite that original() set (UnitSprites.cs:827). Logging stops at exactly 40 lines because a static cap shared by all variants was reached (UnitSprites.cs:147, 987); no 'capped' line is written. In this log the native healer stood on slots 128-199 in AI states 0 and 1. In single player with the controller ready, the IconBearer controller (e3b90f33, 0.1.8) re-assigns those renderers every LateUpdate from slots 640-895 (ib/ByzantineIconBearer/Plugin.cs:45-58, 348-354, 365-379). Every native SetBodySprite call runs in Update (Director.Update, GameMap.Update), and Units' own re-calls run in UnitsDriver.Update, so the stock sprite Units leaves is overwritten before rendering. All 2652 idle paint records selected 640-895: 2630 had a 128-383 source and 22 a 0-127 source. The 3 'frame-unavailable-bank-walk-slot--1' lines (1821, 3908, 3936) come from the controller (Plugin.cs:363). In each case the controller's simulation-side state is a move state while the binding's native image (Binding.Image-1) is still an idle slot, so TravelSlot returns its -1 'no slot' value (IconBearerRule.cs:92-100). ExistingFrame refuses -1 (IdentityAdapter.cs:269), and for that one LateUpdate the controller keeps the renderer's current sprite. Each miss lasted a single LateUpdate: no repeat is logged before the walk paint 11-12 ms later. The 19:06 log, and its Player.log, have 0 of each line because no Icon Bearer had a binding in that session. Verdict: mainly a logging defect. The 'stock frame is shown' text is misleading, and the global cap of 40 was spent on Icon Bearer idle slots. There is also a possible one-frame stock frame at the switch from idle to walk, which the logs cannot prove or rule out. Stock idle would persist only on paths where the controller does not paint (multiplayer, controller not ready, snapshot miss), and this session hit none of them [whether an Icon Bearer can exist in multiplayer is unverified]. Confidence: high on the mechanism, medium on what is drawn in those 3 frames.

## Mechanism

Identification: in the 20:43 log, line 876 loads Preview 0.1.12, line 918 Units 0.1.71 and line 986 the IconBearer controller 0.1.8. These match the decompiled BepInPlugin attributes: preview/ByzantinePreview/PreviewPlugin.cs:15, units UnitsPlugin.cs:15 and ib Plugin.cs:14. The installed files are Units 178aedb3 and Preview 4f4908f8 (written 2026-10-12 15:54) and IconBearer e3b90f33 (01:44), all before both sessions. Two stale strings: 'Byzantine units 0.1.68 waiting' at log line 972 comes from UnitsPlugin.cs:235 (const Version '0.1.68' at UnitsPlugin.cs:141), and the IBDIAG awake line reports version=0.1.7 (log line 987) from Plugin.cs:157. Decompiles are in <scratch>/leads-20261013/verify-iconbearer-frames/{units,ib,preview,heraldry,game}.

1. Message sources.
- The 'IconBearer: no frame for body_bedouin_healer slot N; the stock frame is shown.' lines come from ByzantineUnits, UnitSprites.cs:984-992.
  - The hook is SetBodySpriteHook (UnitSprites.cs:822), detoured onto SpriteMapping.SetBodySprite (UnitSprites.cs:305-306).
  - For gm 209, SlotRemap.ArtSlot has no branch and returns nativeSlot (SlotRemap.cs:31-84). The Icon Bearer variant has no IdleClips (UnitCatalog.cs:41), so RelaxedIdle does not remap (RelaxedIdle.cs:129-133).
  - When Normal[slot] (and Alternate[slot]) is null, the hook logs and returns, leaving the sprite that original() assigned at line 827 (game/SpriteMapping.cs:299 'renderer.sprite = bodyImage').
  - The log is gated by 'missingSlotLogs < 40' plus a once-per-(variant, slot) key (UnitSprites.cs:147, 987).
- Preview's similar text reads 'no preview frame for' (preview/ByzantinePreview/SpriteSwap.cs:1454) and does not appear in either log.
- '[IBDIAG] stage=paint-status reason=frame-unavailable-bank-walk-slot--1' comes from ib/ByzantineIconBearer/Plugin.cs:363 through Diagnostics.Route (Diagnostics.cs:125-133). Route logs whenever the reason differs from the last one, and repeats an unchanged reason after 10 s. The record cap is 3000 (Diagnostics.cs:87-94).

2. Slots and override.
- The Units catalog lists healer blocks: walk 0-127, heal 384-639, idle 640-895, deaths 896-1471, run 1472-1599. It has no block for 128-383 (UnitCatalog.cs:33).
- The installed units/IconBearer/body_bedouin_healer/frames.tsv has normal frames at 0-127 and 384-1599 (1344 rows) and alternate frames at 0-127 and 1472-1599 (256 rows).
- Native callers, all in Update:
  - Director.Update (game/Director.cs:470) consumes render buffers (483-490) and calls GameMap.processTestMap. That calls addUpdateChimp (GameMap.cs:1154), which calls SetBodySprite at GameMap.cs:1864 for a new chimp, and at GameMap.cs:2259-2265 for an existing chimp only when its file, image, colour, transparency or chop changes.
  - GameMap.Update (GameMap.cs:3729, 3747) calls lerpChimps, then interpChimp (2529-2535), which re-applies the same image with altFrame:true (GameMap.cs:2634-2638).
- Units' Refresh re-calls SetBodySprite (UnitSprites.cs:438-508) from UnitsDriver.Update (UnitsDriver.cs:32-35, UnitsPlugin.cs:545-548). Units' LateUpdate only drives the aura ring and flames (UnitsPlugin.cs:561-565). Preview and TeamHeraldry have no LateUpdate (grep of the decompiles).
- The controller paints in Driver.LateUpdate (Plugin.cs:45-58, Paint at 280-383).
  - For states 0-3 it selects slot 640 + ((LastBeat-Started)%160)/5*8 + facing (Plugin.cs:348-354) through IdentityAdapter.ExistingFrame, which reads Units' own Icon Bearer art arrays (IdentityAdapter.cs:240-287).
  - It then assigns the sprite and material (Plugin.cs:365-378). A paint record is logged only after an assignment, and only when state, facing, bank and so on change (Plugin.cs:379; Diagnostics.cs:155).
- Exceptions where the controller keeps the current sprite (stock if SetBodySprite ran with an idle slot in that frame):
  - snapshot miss or cheer (Plugin.cs:314-322);
  - frame lookup miss (Plugin.cs:355-363);
  - no painting at all in multiplayer (Plugin.cs:296-299) or before identity is ready (291-294).
- On the no-frame path Drawn stays false (UnitSprites.cs:840, 992), so Refresh re-issues SetBodySprite for these bindings whenever the placement revision changes (UnitSprites.cs:454, 479). This also runs in Update.

3. Slot -1.
- IconBearerRule.TravelSlot returns -1 when the native slot is outside 0-127 and 1472-1599 (IconBearerRule.cs:92-100). Moves() is true for states 101/105/122/124/125 (IconBearerRule.cs:39-46).
- Two sources disagree:
  - copy.State is written by the native unit-update detour under EngineInterface.threadLock (IconBearerController.cs:189, 277, 301-328) and read by Snapshot (345-368).
  - item.Slot is Binding.Image-1 (IdentityAdapter.cs:234), updated only when SetBodySprite runs (UnitSprites.cs:833-834).
- When the simulation has moved the unit into a move state but no walk image has reached SetBodySprite yet, slot -1 results. ExistingFrame rejects it (IdentityAdapter.cs:269), and the fallback re-assigns the renderer's current sprite through SpriteScale.Frame (Plugin.cs:357-362; pixelsPerUnit/0.95 for a sprite it does not already own, SpriteScale.cs:23-41).
- This is not an out-of-range read. It is a guarded miss caused by the controller's state running ahead of the rendered image.

## Hypotheses

| Confidence | Claim | For | Against |
|---|---|---|---|
| high | The 40 Units lines are a SetBodySprite-time census of native healer slots 128-383, which the Units Icon Bearer bank leaves empty. During steady single-player idle, the controller replaces those frames in the same Unity frame, so the stock sprite is not what renders. | frames.tsv has no normal frames at 128-383. UnitSprites.cs:984-992 leaves the stock sprite in place during Update (Director.cs:470-490, GameMap.cs:1154, 2259-2265, 3747/2634-2638). The controller re-assigns in LateUpdate (Plugin.cs:45-58, 348-354, 365-379). All 2652 idle paint records in the 20:43 log select 640-895. Of these, 2630 have a 128-383 source, for example log lines 1761 (128->640), 1775 (138->704) and 1794 (187->716). No 'frame-unavailable-bank-idle' line exists. | Nothing proves the final rendered frame. Both logs have 0 'camera-observation' lines: Diagnostics.ObserveFinal is reached only through Camera.onPreCull (Plugin.cs:102-110, 195-203, 217-219), and the game ships Unity.RenderPipelines.Universal.Runtime.dll, where onPreCull is not expected to fire [unverified for this game]. A snapshot miss for one unit among several keeps the current sprite (Plugin.cs:314-322) with no log line; 'no-native-snapshot' is logged only when every unit misses (Plugin.cs:382), and it was logged 0 times. |
| medium | Each of the 3 slot -1 lines is a race lasting one LateUpdate when an idle Icon Bearer starts walking. During that frame the renderer keeps its current sprite. That is the stock GM 209 idle sprite (passed through SpriteScale) if SetBodySprite ran in that frame's Update with the old idle image, from a new buffer (GameMap.cs:2259-2265) or from the alt-frame re-call (GameMap.cs:2634-2638). Otherwise it is the controller's previous Icon Bearer frame. | Each line sits between an idle paint and a state=101 walk paint of the same unit: - 1820 (unit 24, state 1, source 133, 15.2343Z), then 1821 (15.2648Z), then 1823 (unit 24, state 101, source 0, 15.2761Z); - 3905 (unit 23, state 1, source 163), then 3908 (25.8131Z), then 3910 (unit 23, state 101, source 67, 25.8250Z); - 3935 (unit 24, state 1, source 187), then 3936 (31.4925Z), then 3938 (unit 24, state 101, source 76, 31.5039Z). Lines 1822, 3909 and 3937 carry the same utc as the miss. They are the end-of-pass route of the same LateUpdate (Plugin.cs:382; 'painting' because the other Icon Bearer painted). Because Route logs any change of reason (Diagnostics.cs:127), a miss in the next pass would have been logged again; none appears before the walk paint. TravelSlot returns -1 for idle native slots (IconBearerRule.cs:94-99). | The Route line carries no unit, native slot or sprite identity, so the unit is inferred from the neighbouring paint records, and which sprite stayed on the renderer is not logged. Whether SetBodySprite ran in that frame is [unverified]. Nothing is counted after the IBDIAG trace cap (log line 5314). |
| high | This is a logging defect. The Units line says 'the stock frame is shown' for slots the controller re-assigns, and its global cap of 40 was used up by Icon Bearer idle slots by log line 1832, with no 'capped' line. From then on, missing-frame logging for every variant was silent for the rest of the session. | The cap is a static counter shared by all variants (UnitSprites.cs:147, 987). This breaks CONVENTIONS.md:173-175 ('caps are per unit and counted ... a capped stream logs that it stopped'). All 40 lines are body_bedouin_healer. Varangian art was first drawn after the cap (log lines 3556 and 5549). Native idle slots painted only after the cap got no Units line, for example first paints of 188 at line 1870, 197 at 1872 and 192 at 1878, so even the healer census is incomplete. The IBDIAG cap of 3000 records was reached at line 5314, and the camera-observation check never fired. | None found; the code reads directly. |
| low | Throughout idle, the stock Healer sprite stays on Icon Bearers in this session (a persistent visible defect). | Only the literal text of the Units log line. | In Unity, all Update calls run before any LateUpdate. Every idle pass in the 20:43 log was a successful assignment from 640-895, multiplayer was off (for example log line 1797, 'multiplayer=False'), and no 'frame-unavailable-bank-idle', 'no-native-snapshot' or 'multiplayer-disabled' route was logged. The latent case is multiplayer: the controller does not paint (Plugin.cs:296-299) and Units has no multiplayer gate, so the stock sprite would stay [unverified whether reachable]. |

## Log evidence

20:43 log (evidence-2043/LogOutput.log, sha 0ADBC14B):
- Lines 1760-1832: 40 'IconBearer: no frame for body_bedouin_healer slot N' lines, covering slots 128-139, 176-187 and 152-167. These are the only 'no frame' lines; 40 is the cap. Player.log in the same folder has the same 40 lines and 3 slot -1 lines.
- Line 1755: IconBearer placed (unit 23, global 74). Line 1813: unit 24 (global 77). Line 1740 is a Vanguard placement, not an Icon Bearer.
- Line 1759: first frame drawn (native slot 0, art slot 0).
- Lines 1761-1762: first idle paint (sourceSlot=128, selectedSlot=640, bank=idle), then 'painting'.
- 'frame-unavailable-bank-walk-slot--1' at lines 1821, 3908 and 3936. Each is preceded by an idle paint (1820, 3905, 3935), followed by a same-utc 'painting' route (1822, 3909, 3937), and then by a state=101 walk paint (1823, 3910, 3938).
- IBDIAG tallies:
  - 2715 paint records and 274 paint-status records (painting 98, no-exact-bindings 173, frame-unavailable 3; no-native-snapshot, no-mapped-frame and multiplayer-disabled 0 each);
  - camera-observation 0; trace-cap at line 5314.
- Paint records by range:
  - idle, state 1: 2460 with a 128-383 source;
  - idle, state 0: 170 with a 128-383 source;
  - idle, states 0/1: 22 with a 0-127 source;
  - walk, state 101: 63 with a 0-127 source and selection.
  - All idle selections fall in 640-895. Observed idle source slots range from 128 to 199.

19:06 log (evidence-1906/LogOutput.log, sha 21519866): 0 'no frame' lines, 0 slot -1 lines, 0 paint records and 0 camera-observation lines. There is no IconBearer placement or first-frame line. IBDIAG paint-status is 'no-exact-bindings' only (26 times). Lines 1280 and 1687 say '0 tagged Icon Bearer(s) on the map'. Its Player.log has 0 of both lines. The controller startup stages are at lines 987-990 and 1182-1189 in both sessions (986 is the BepInEx 'Loading' line). Those stages do not mention slot 640; the 640 idle bank comes from the code (Plugin.cs:351; IdentityAdapter.cs:172) and from the 20:43 paint records.

Counts: 20:43 has 40 and 3; 19:06 has 0 and 0.

## Diagnostic to add (CONVENTIONS section 9)

Five bounded lines, all through each plugin's ManualLogSource at Info. Each carries plugin, InformationalVersion, SHA-256 computed at load, sim tick and UTC (CONVENTIONS.md:160-162).

(1) Controller fallback, per unit, capped at 20 per unit, with a closing 'capped' line:
BZSTAT schema=1 kind=fault plugin=ByzantineIconBearerController ver=<iv> sha=<dll> tick=<t> utc=<u> unit=<id> global=<g> state=<copy.State> nativeSlot=<item.Slot> alt=<a> bank=<walk|run|idle|unmapped> selected=<num4> reason=travel-slot-outside-walk-run renderer=<STOCK|BYZ|OTHER> sprite=<name>
STOCK means SpriteArtwork.Normal(renderer.sprite) is the same object as spriteLoader.GetGMSprite(209, item.Slot, alt).

(2) Controller counter, every 400 ticks (CONVENTIONS.md:179):
BZSTAT schema=1 kind=counter plugin=ByzantineIconBearerController ... key=byzantine:icon_bearer painted=<n> idle=<n> walk=<n> run=<n> fight=<n> victory=<n> fallbackStock=<n> fallbackOwned=<n> snapshotMiss=<n> cheerKeep=<n>

(3) Final-frame census, replacing the Camera.onPreCull hook that never fired: subscribe to RenderPipelineManager.beginCameraRendering, or use a DefaultExecutionOrder(int.MaxValue) LateUpdate.
BZSTAT schema=1 kind=counter plugin=ByzantineIconBearerController ... finalStock=<n> finalByz=<n> finalOther=<n> worstStreakFrames=<n> lastStockState=<s> lastStockSlot=<slot>

(4) Units, once at startup:
BZSTAT schema=1 kind=registry plugin=ByzantineUnits ... variant=byzantine:icon_bearer file=body_bedouin_healer emptySlots=128-383 laterWriter=ByzantineIconBearerController hook=LateUpdate

(5) Units, with a per-variant counted cap replacing the global 40:
BZSTAT schema=1 kind=summary plugin=ByzantineUnits ... variant=<key> missingSlots=<ranges> deferredToOwner=<n> stockLeft=<n>

Proof and refutation: the leading hypothesis is proven if (3) reports finalStock=0 during steady idle and fallbackStock equals finalStock at the switches from idle to walk. It is refuted if finalStock keeps growing while units stand.

## Fix direction

Controller (installed IL: ib Plugin.cs:342-363):
- Where to change it: the repo source runtime/icon-bearer/src/Plugin.cs:133-148 is version 0.1.7 (Plugin.cs:12), and its fallback differs from the installed one. Per docs/issues/rebaseline-20261012/PLAN.md:37, the installed e3b90f33 is that source plus a TeamHeraldry IL graft on Plugin.Paint and the version bump to 0.1.8. The fix therefore lands in the rebaselined source, like Units.
- When Moves(state) is true but TravelSlot returns -1 because the native image is still an idle slot, do not keep the renderer's current sprite. Either select the idle bank (the same 640 + phase*8 + facing formula) or hold the last painted sprite and material per global.
- Do the same in the snapshot-miss branch for a live exact unit whose native slot is in 128-383.
- Replace the Camera.onPreCull observation with RenderPipelineManager.beginCameraRendering.

Units (installed 178aedb3, UnitSprites.cs:984-992, UnitCatalog.cs:33; an IL delta until the rebaseline, per PLAN.md:33):
- Declare 128-383 as an empty block owned by the controller.
- Make the missing-slot cap per variant and counted, with a 'capped' line.
- Reword the message so it does not claim stock is shown when a later writer exists.
- Optional: map gm 209 states 0-3 to the 640 bank inside Units, so the Update-time frame is already Icon Bearer art. This also covers multiplayer, where the controller does not paint.

Harness: as designed, S3 classifies right after orig() returns inside the SetBodySprite hook (docs/issues/verification-queue-20261012/HARNESS_DESIGN.json:235, the 'S3 Sprite routing census' section). It would therefore report STOCK for every Icon Bearer idle paint, a false FAIL. S3 must classify at render time, or treat (209, 128-383) as deferred and re-check after the controller's LateUpdate.

## Question for the author

When a standing Icon Bearer starts to walk, have you ever seen a single-frame flicker to the stock Bedouin Healer art? And while he stands idle, does he ever show stock Healer art for longer than that?

## What a windowless run can check

A windowless batchmode S3 variant is needed. The current S3 design classifies at SetBodySprite time (HARNESS_DESIGN.json:235) and would mark every Icon Bearer idle paint as STOCK.

Proposed run:
- In a disposable editor map, place 2 Icon Bearers and 1 stock Bedouin Healer as a control.
- Let them idle for 60 s, then issue about 50 alternating move and stop orders to create switches from idle to walk.
- Sample each exact Icon Bearer renderer from a DefaultExecutionOrder(int.MaxValue) LateUpdate, after the controller's LateUpdate. This does not depend on cameras rendering in batchmode [unverified]. Also sample from beginCameraRendering if it fires.
- Classify each sample as STOCK (SpriteArtwork.Normal(sprite) is the same object as GetGMSprite(209, image-1, alt)), BYZ (owned by the controller's SpriteScale, or Units or StandingPreview art) or OTHER. Key each sample by global, state, native slot and the controller's selected bank.
- Record per (file, slot) whether GetGMSprite returned a real sprite, and mark INCONCLUSIVE where it did not. This is the known batchmode gap (HARNESS_DESIGN.json:280).

Measurements:
- STOCK samples during steady idle (expected 0).
- STOCK samples per switch from idle to walk, compared with the number of slot -1 fallbacks counted in the same run.
- Longest STOCK streak, in frames.

A PASS means 0 STOCK samples outside switches and a streak of at most 1 frame at a switch. The visual verdict stays with the author.
## Missing-slot diagnostic source correction (2026-10-19)

The shared forty-line counter is replaced by a separate forty-distinct-slot budget for each variant. Duplicate observations are counted before the cap without allocating string keys. The fortieth detail emits one closing notice; capped streams remain silent and frozen. The message now says `leaving renderer unchanged at this hook`; frame selection, the null-frame return and later writers are unchanged.

The full net481 Units candidate compiled once with 84 manual plus two generated sources, 31 effective references and the existing FireSockets resource; all five contained phases exited zero. The maintained UnitsChecks build also exited zero. Its collector initially refused the unlisted transitive Unity SharedInternals copy before any tests; that failure is preserved. After exact Core and Shared origin/copy qualification, the already built host ran once with `--missing-slot-logs-only`: all 17 cases passed. Both warmed 100,000-call duplicate/capped loops measured zero allocated bytes. This establishes the managed budget behavior, not native hook performance.

The first production directory failure and focused collector failure remain historical failures. Shared was first observed after the focused build, and SourceLink has no before-Csc consumed-byte proof; neither gap is relabeled. No game or Unity hook was run and nothing was installed. Final-frame sampling, approved art exports and the author's visible acceptance remain required; V15 stays open. The private combined closed-DATA receipt is `missing-slot-diagnostics-combined-closed-readback-1/CLOSED_READBACK.json` beneath the existing 2026-10-19 backlog evidence root.
