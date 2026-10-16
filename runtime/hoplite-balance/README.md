# Active Hoplite balance profile

**2026-10-02: movement owner only.** The installed v0.2.0 plugin retains
Hoplite's existing 3/2 ordinary-walking schedule. HP and both damage matrices
are owned by [ByzantineRosterBalance](../roster-balance/README.md): 12,500 HP,
arrow 500, bolt 1,000 and Spearman-level outgoing melee with explicit incoming
protection. Health/Melee/ArrowBoltResistance switches are false; Movement
remains true. The old HP save key is loaded by the roster for wounded-save
migration. Preview and its ladder routes were not changed. Details below about
the old 20,000-HP independent combat slice are historical.

Requested and installed as a separate plugin on 2026-10-01. The ladder chat can
continue changing ByzantinePreview: this plugin reads its existing exact saved
Hoplite identity through `HoplitePlacement.ReadIdentity` and does not rebuild,
patch or replace Preview, ladder routes, art, animation clocks or spear audio.

The enabled profile is:

| Property | Hoplite value |
| --- | --- |
| HP | 20,000 at the stock Pikeman baseline of 50,000 |
| Outgoing melee | Full live Spearman attacker column against each defender |
| Incoming melee | Retains native Pikeman row |
| Arrow damage taken | 1,100 per stock arrow, before composed modifiers |
| Bolt damage taken | 1,450 per stock bolt, before composed modifiers |
| Slinger/javelin damage taken | Native Pikeman values |
| Ordinary solo walking target | Alternate 3/2 updates per step on flat ground; nominal 20% faster than Pikeman/Crossbowman walking |

Combat reuses `runtime/shared/ExactUnitStatsRuntime.cs`, compiled into this DLL.
The resolver returns a profile only for a live exact tagged Hoplite. No stock
Pikeman or other Byzantine identity is assigned it, and no global type tables are
written. Singleplayer only. Tweaker remains disabled; its saved files are not
edited or used to turn it on. If it is enabled later, health composes with the
live carrier default, and projectile damage scales against live carrier rows.
Positive explicit melee damage from another hook is preserved; future Tweaker
hook ordering still needs a compatibility check.

Existing wounds retain their fraction: a 12,500/50,000 Hoplite becomes
5,000/20,000, not fully healed. Living 1-HP units keep 1 HP rather than dying to
rounding. The separate `ByzantineHopliteBalance.ExactStats` save record prevents
double scaling. An unknown previously modified maximum is preserved rather than
blindly scaled again. Save the map with the balance plugin installed to retain
its record; removing the plugin does not undo HP already written into a map save.

Movement is separate from the shared integer-tier candidate. `HopliteStepSchedule`
shortens alternate native recalculated waits by one update, only in ordinary
walking state 101 with a valid path, zero run/pause bonus and native Pikeman base
speed. It changes only the exact unit's active wait field. Terrain penalties
remain; a pair of five-update waits becomes 5/4, not a fixed flat-ground interval.
It never writes in climbing state 104, melee, dig/fill or other FSM states and
does not touch ladder permissions or sprite routing. Native slower base/pauses
suspend acceleration. Map load/unload clears scheduler state and waits for the
next observed native recalculation; it cannot compound a saved pending edit.
Mixed formations, blocked paths, ladder transitions and visible gait still need
the author's live test. The nominal 20% figure is a static flat-ground timing
target, not a measured game race.

Controls are in `BepInEx/config/ByzantineHopliteBalance.cfg`:
`[General] Enabled` and `[Profile] Health`, `Melee`, `ArrowBoltResistance`,
`Movement`, all true for this test. Changes take effect on next game start.
The startup log reports `Hoplite profile armed`; HP changes and periodic combat/
movement counters provide evidence after actual tagged units appear.

Validation completed:

- Release build against installed game/SE 2.12.0.0: zero errors/warnings.
- Actual shared runtime, reflection reader and movement sources tested against a
  controlled simulated engine: healthy/wounded/critical HP, save/load/no double
  scale, corrupt record handling, multiplayer guard, exact identity/stock/reused
  slot isolation, live Spearman melee, explicit damage preservation, arrow/bolt
  resistance, unchanged javelins, scheduler boundaries and no ladder-state writes.
- Existing offline matrix checks cover all 80 defender rows.
- Installed Preview's exact reader ABI was inspected. Native game hash and
  extender movement-field offsets are checked at startup; ABI/layout failures
  log an error and keep the plugin inert.
- Install fingerprints all other active plugin/config files and native DLL.

No game was launched for this work. Runtime activation, repeated Pikeman duels,
new editor and paid Garrison spawns, wounded save/reload, healing, flat/rough
travel and mixed groups remain in-game checks. With equal ordinary hit cadence,
20,000 versus 50,000 HP and matching 20-damage cells makes Pikeman the winner;
that arithmetic is not a substitute for real duels.

```powershell
dotnet build runtime/hoplite-balance/ByzantineHopliteBalance.csproj -c Release
dotnet run --project runtime/hoplite-balance/checks/Checks.csproj -c Release
./runtime/hoplite-balance/install.ps1 -DryRun
./runtime/hoplite-balance/install.ps1
```

The shared core still has other unit profiles, but this plugin cannot resolve them.
The Vanguard's separately installed balance plugin is unchanged. Other profiles
remain source-only. [Install receipt](installed.json) records this DLL's exact
sources, hashes, enabled profile and pending live checks.
