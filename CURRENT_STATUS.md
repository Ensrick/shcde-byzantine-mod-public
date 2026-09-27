# Byzantine mod: current in-game status

Reconciled 2026-09-27 against the installed manifests and the game's 17:53 BepInEx log. This is the working list for visible changes and QA. A rendered review, committed source, an installed file, and an accepted in-game result are **different states**. Update this file when an install or author QA changes a state; older handoff and animation notes are historical snapshots.

The local repository has no Git remote, so it cannot currently host GitHub issues. The two install receipts below and the installed plugin files take precedence over old prose saying something is or is not installed. Do not install from uncommitted working-tree art while other chats are editing it.

## What is installed now

| Package | Receipt / evidence | What can be tested | Acceptance still needed |
| --- | --- | --- | --- |
| ByzantinePreview 0.1.8 | `runtime/preview/installed.json`, source `53ba4fb`, installed 14:36; 57 files match the game folder; startup log loads its art | Exact Hoplite main and all-facing private alert, 27-line Greek voice pack, spear impacts; Border Rider's two sprite layers, ground shadow and four horse coats; private 1,936-frame Lord atlas and Options portrait | Appearance, timing, speech, Lord choice/save/load, and Border Rider coats in a live game |
| ByzantineUnits 0.1.23 | `runtime/units/installed.json`, source `a77b4e4`, installed 17:51; 128 files match; startup log loads six unit families | Native-style Byzantine editor tab; Vanguard, Sentinel, Cataphract, three Varangian loadouts, Icon Bearer and Fire Siphoner; Cataphract horse/gold/weapon variants; Varangian voices; revised armor order sounds | Every unit's appearance and behavior, recruitment, team colors, voices, and order audio in a live game |
| StrongholdStaticPreview 0.4.5 | Installed `BepInEx/plugins/StrongholdStaticPreview/info.json`; startup log says experimental Garrison ready; `../stronghold-static-preview/README.md` | Native Stone Barracks-based Imperial Garrison experiment with eight provisional slots and a Bedouin-style recruitment panel; older Ruins preview remains visible on old maps | Placement, coexistence, payment, recruitment, save/load, footprint and panel behavior; prices are provisional |

The editor/Garrison roster order is **Hoplite, Sentinel, Vanguard, Border Rider, Cataphract, Varangian, Icon Bearer, Fire Siphoner**. The editor has ten pictures because the three Varangian loadouts each have a button. A native carrier used without an exact Byzantine identity should remain a native unit.

## Requested changes and next visible delivery

| Request | Current state | Next action / QA observation |
| --- | --- | --- |
| Hoplite size, smaller chest arrow, alert facing, Greek lines, spear-hit sounds | Installed. Main art is 0.90 scale; the smaller B4 arrow and 240-frame all-facing alert are packed. Installed Hoplite team-mask strength is 1.0. | Compare size, arrow, slowed alert, voice, and impact timing in-game; check a stock Pikeman beside him. |
| Hoplite darker, Archer-like team color | **Not achieved.** The last live report said the installed color was too bright. | Prepare one isolated darker candidate, compare red and blue to a vanilla Archer, then install only that change after the game is closed. |
| Hoplite relaxed shield/hand clearance; shovel grip, dirt and shield on back | Corrected rest and dig are staged in private candidates, **not installed**. | Validate and promote rest first, then dig as separate one-change QA steps. Dig/fill needs a live action trace. |
| Hoplite jog between Archer and Crossbowman speed; ladder climb; smoother, longer thrusts; helmet shine; victory button | Jog art is staged but its movement gate is not enabled. Ladder route and attack refinement remain open. A Cheer audition exists, but it does not yet cover every stock troop. Helmet shine and victory behavior need live checks. | Finish and test each route separately; do not label the staged animation files as visible. |
| Border Rider shadow and Bay/Black/Iron Grey/Chestnut coats | Installed; the horse atlases record a baked shadow and the four-card saved coat selector is loaded. | Verify the shadow and a four-spawn coat cycle, then save/reload. |
| Border Rider warrior outfit, darker team-color clothing, Chi-Rho shield, black beard and fitted cavalry bow | Source/review work only; no new packed/installed atlas for this look. | Finish the art and both sprite layers, review at native size, then install as a separate candidate. Carrier stats remain the native Horse Archer's. |
| Cataphract horse colors, mace/lance and rare gold lamellar | Installed: the 56-card cycle gives 8 gold riders, 2 per coat, split between mace and lance. | Verify spawn distribution, team plume/pennon, horse scale and sound in game. The shared death still shows a mace for lance riders. New shield variants are future work. |
| Vanguard gear and special relaxed idles | Installed atlas is **look 1**. Look 2 gear is review/source work. The scheduler for javelin spin, sword glance and practice swing is present, but the installed atlas has **no frames for those clips**, so they cannot appear. | Complete and pack every look-2 state and clip, then test one revised atlas. Javelin-count variants/mechanics remain open. |
| Varangian three loadouts, native voices and replacement armor order sound | Three loadouts and 19-line voice pack installed. Armor-order code was repaired and reinstalled at 17:51 for move, target, building and wall orders. Later Nordwar armor/helmet work is not installed. | Verify one exact Varangian order versus a stock Swordsman and a mixed group. The new log records route, mute and playback reasons once. Review gear before a new render/install. |
| Sentinel, Icon Bearer and Fire Siphoner art and sounds | Their current atlases are installed. Newer Sentinel gear remains under review. Only Hoplite and Varangian have installed bespoke voice packs; other Greek voice sheets are scripts, not audio. | Live animation/team-color QA; record and wire the other voices only after the English scripts are approved. |
| Byzantine Lord choice, cathedral style and custom AI Lord appearance | Private Lord atlas and Options portrait are installed and loaded. A newer gilded-helmet output differs from the installed files. The installed config has `PrivateAppearance=true` but `PlayerByzantineAppearance=false`: the player must choose the ninth Byzantine portrait in pregame single-player Options. That route uses Crusader building style. No in-game choice/save-load evidence or four AI packages is recorded. | Test the pregame Options tile, cathedral, player appearance and save/load; review the new helmet separately. Register AI packages before expecting those four AI Lords. |
| Eight-slot Imperial Garrison and unit recruitment | Experimental native building is installed, **not accepted**. The eight slots use provisional carriers/prices and the Bedouin panel. | On a disposable map, test placement, selecting, one paid recruit per slot, missing-resource cases, native Barracks coexistence and save/load. Record each outcome; fix the first failure before treating it as complete. |
| Byzantine unit balance | Not active. Units still use native carrier combat stats; Garrison gold values are provisional. | Apply the reviewed `runtime/BYZANTINE_BALANCE_CANDIDATE.md` values through exact-ID hooks only, then live-test each unit. |

## Author observations to preserve

| Report | Follow-up state |
| --- | --- |
| Hoplite team color looked too bright and needed to be darker, closer to the vanilla Archer. | Open; the installed mask is still strength 1.0. |
| The Border Rider had no shadow. | A shadowed atlas is installed; the author has not yet accepted its appearance in-game. |
| The Varangian still played a Swordsman clank. | The old audio route had three native-matching bugs. A corrected DLL was installed at 17:51; the 17:53 startup log shows its clips loaded but contains no order-event result yet. |
| Requested changes from yesterday and today are not appearing consistently. | Audit found a mix of installed but untested art, staged-only art, and stale handoff status. Do not mark a request done solely because its source file exists. |

## Current QA order

1. **Installed baseline, no new deployment:** confirm the 17:51 armor-audio fix and the already installed Hoplite alert, Border Rider shadow/coats, Lord tile, and experimental Garrison. Record observed pass/fail, not merely “loaded.”
2. **One visible change at a time:** darker Hoplite team color; Hoplite rest; Hoplite dig; then jog/speed and ladder after their runtime routes are complete.
3. Review and pack the newer Border Rider, Vanguard, Varangian, Sentinel and Lord looks as individual installs. Recheck unit identity isolation each time.

Never launch the game or seize the desktop for QA. The author runs the game. Install only while it is closed, using the package's dry run, verified install and rollback path. Preserve concurrent work in the shared checkout.
