# Vanguard combat balance: first in-game slice

`ByzantineVanguardBalance` is a separate, singleplayer BepInEx plugin for the
**exact tagged Byzantine Vanguard**, not stock Bedouin Skirmishers. It supplies
the first-test profile from `runtime/BYZANTINE_BALANCE_CANDIDATE.md`:
19,200 HP; 350 arrow and 8,500 bolt damage taken on the local default matrix;
the planned Varangian speed tier 2 (the Varangian profile is not installed by
this slice); 90% of the live Arabian Swordsman's target-specific
melee row, except 100 against an Arabian Swordsman. It reads the live matrix
where the stat runtime supports it and does not edit any shared native default.

The plugin uses `UnitPlacement.TryReadTag` in the installed `ByzantineUnits`
assembly through a checked private ABI. That reader verifies the unit's live
global ID and carrier. The installed 0.1.23 assembly was checked offline:
`TryReadTag(int, out int, out UnitVariant, out int, out int)`,
`UnitPlacement.IsReady: bool`, and `UnitVariant.Key: string` all exist. A
changed or missing ABI disables this slice rather than affecting Skirmishers.
The source project is 0.1.26; the separate plugin is deliberately compatible
with the verified 0.1.23 shape and does not require that pending version to be
installed. Game launch and actual combat behavior still require user QA.

This plugin **does not** implement finite ammunition, the Munitions Depot,
hold-fire, cavalry target priority or Lamellar. The native Skirmisher's
javelin cooldown and normal throw behavior continue until their exact-ID
entry hook and sprites are verified. The config's `General.Enabled` switch
defaults to true when the DLL is installed; switch it off and restart the game
to return all Vanguard combat stats to its carrier behavior. Existing units
whose HP was already changed retain that saved health until they die or a
matching balance record is loaded, so test new placements on a fresh map.

Build with `dotnet build runtime/balance/ByzantineVanguardBalance.csproj -c
Release`. The source-only stat and damage-table checks are in `runtime/stats`.
`install.ps1` builds, refuses to copy while a process under the game directory
is running, backs up an older balance DLL if present, then verifies the copied
hash. The DLL is placed directly under `BepInEx/plugins`: the extender scans
plugin subfolders as asset packs and logs a missing-`info.json` error for a
code-only folder. The installer never launches the game or changes the other
Byzantine plugins.

On 2026-09-27, the installed 0.1.0 DLL passed a windowless `smoke.ps1` launch:
BepInEx loaded it, the exact-stat hook registered, and the save key was
accepted. The test stopped only its marked batch-mode process and did not
place a unit or verify the combat numbers. Its logs stay in ignored
`smoke-logs/` without overwriting the previous session copy.

For QA, place one Vanguard and one stock Skirmisher in the editor on a fresh
singleplayer map. Check that the Vanguard has 19,200 max HP and moves at the
Crossbowman's tier-2 pace while the Skirmisher keeps its original HP and pace.
The currently installed Varangian may still use its stock carrier speed until
its own balance profile is installed. Compare arrow, crossbow, and Arabian
Swordsman damage next. The intended unarmed
Vanguard narrowly loses the latter duel; **the native carrier still throws
javelins until the ammunition route is completed**, so keep the Vanguard out
of throwing range when judging that melee result. Logs report each HP change
and whether the exact-ID runtime installed; failure leaves stock behavior.
