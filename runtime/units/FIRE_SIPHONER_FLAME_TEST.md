# Fire Siphoner: stream combat test (0.1.42)

The author tested 0.1.39 and liked the unit art. Its flame displayed successfully,
but the native Fire Thrower grenade still supplied damage. This update preserves
that character atlas and replaces exact-tagged Siphoner grenades with a separate
2D flame strip. Ordinary Fire Throwers keep their existing projectiles and range.

## Current behavior

- Target acquisition and target-distance tests use **14 tiles**, up from the
  carrier's 11. Two guarded exact-ID hooks change the radius locally; no shared
  projectile/carrier range table is changed. Unit and ground grenade requests
  (0x22/0x24) are intercepted before spawning.
- A wider, longer stream travels from the displayed nozzle. Source art, textures,
  team colors, model, sockets, animation atlases and voices are preserved.
- A burst emits for up to 16 simulation ticks and travels for 30. Every six ticks,
  each live unit whose body intersects the current flame strip takes **600 native
  HP units** of fire damage. The moving front/tail prevent instantaneous full-line
  hits. This is an initial combat tuning value, not a validated balance target.
- Terrain/building collision height clips the centreline and each victim's ray.
  A level shot cannot hit a unit on a high wall or far below. The effect's particle
  centres are clipped to the engine's stop distance; sprite edge/layering and
  the exact visual-to-map reach still require live QA.
- Hits call the native burn routine at RVA 0x192400. Its HP subtraction receives
  a scoped exact-victim amount, with native health bars, death flags, burning
  deaths and source-player attribution retained. Individual source-unit kill
  credit is not established. No direct HP/death writes or fake grenade impacts.
- Contact applies to allies and enemies in the line, excluding the shooter.
- A reached low-ground cell has a **20% ignition chance**, rolled once per burst
  and cell, with at most **two successful fire-creation calls** per burst. Native
  fire creation retains flammability rules, spread and attribution. Tower/cliff
  shots do not ignite ground far underneath. Native fires can persist/spread.
- An exact Siphoner takes **10% incoming fire damage** (90% resistance) from native burns and
  recognized fire projectiles. It combines with the Icon Bearer aura. Ordinary
  Fire Thrower defenses are unchanged.
- Singleplayer only. Native build/byte guard failure leaves the carrier attack
  intact and logs the failure. A failed visual capture also leaves that shot
  native. Movement, death, map/load changes and reused IDs clear active bursts.
  Bursts are transient across saves; their created native fires save normally.

`FireSiphoner.FlamePreview=true` enables this test at the next game start. The
existing option is retained so the installed configuration need not change.

## What to test after installation

1. An exact Siphoner should emit a larger stream with **no thrown grenade**.
   An ordinary Arabian Fire Thrower beside him should still throw grenades.
2. Put several enemies along the line, with others beside it. The line should
   take damage as the flame reaches it; the off-line units should not.
3. Try a target between 11 and 14 tiles away. Check all facings, range alignment,
   targets on walls and shots down from walls. Solid obstacles must block damage.
4. Kill a low-health troop with the stream and inspect its burning death. Repeat
   several bursts on flammable ground: some should start fires, some should not.
5. Compare an exact Siphoner with an ordinary Fire Thrower in the same fire.
   Check the Siphoner's resistance and its combination with the Icon Bearer.
6. Move/kill a firing Siphoner, pause/unpause, save/load or leave the map. No
   persistent floating streams or continuing old burst damage should remain.

## Reproduce, package and diagnose

Build `runtime/units/ByzantineUnits.csproj -c Release`; run the installed-mode
`runtime/units/checks/UnitsChecks.csproj` against the actual game and asset folder.
Checks cover API resolution, identity separation, unchanged asset compatibility,
native function/site hashes, native boolean ABI declaration, flame contact timing,
range/height exclusions, deterministic ignition and resistance composition.
They cannot prove native hook installation or visual/combat acceptance in-game.

`runtime/units/install_fire_siphoner_flame.ps1 -DryRun` builds **committed source**
and verifies the package. Omit `-DryRun` to install only DLL/info, after SHCDE closes.
It never launches/closes/controls the game, backs up the replaced files/receipt,
verifies every other installed troop asset/audio/config and rolls back on failure.
It accepts only installed 0.1.39/0.1.41/0.1.42, so another chat's different runtime update
cannot be silently overwritten. Pending recruitment/equipment edits in this shared
checkout are not part of this release.

Look in BepInEx/LogOutput.log for `Fire Siphoner combat ready`, `grenade replaced
by stream`, `first native 2D stream drawn` and `Fire Siphoner totals`. Startup
guard errors identify why the native fallback remained. Totals distinguish releases,
burn contacts and native fire-creation calls. Live acceptance is pending the author.
