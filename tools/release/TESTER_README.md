# Byzantine units for Stronghold Crusader: Definitive Edition (dev builds)

Test builds of a fan mod that adds Byzantine units to Stronghold Crusader: Definitive Edition.
This repository only holds the builds; the mod's source code is not published here.

**{{RELEASE}} is an early development build for volunteer testers. Nothing in it has been
confirmed to work in game yet.** Please test on disposable maps, and back up any map or save you
care about first.

## What is in this build

| Folder in the zip | Version | What it adds |
|---|---|---|
| `BepInEx\plugins\ByzantineUnits` | {{UNITS_VERSION}} | A Byzantine troop tab in the Map Editor, and the art for the Vanguard, Sentinel, Fire Siphoner, Cataphract, Icon Bearer and Varangian (three weapon loadouts) |
| `BepInEx\plugins\ByzantinePreview` | {{PREVIEW_VERSION}} | The art for the Hoplite and the Border Rider, and the Hoplite's voice lines |

Each Byzantine unit runs on a stock unit. It moves, fights and costs exactly what that stock unit
does, but looks different. Only units placed with the Byzantine buttons change; every other unit
keeps its normal look.

| Byzantine unit | Runs on the stock |
|---|---|
| Hoplite | Pikeman |
| Sentinel | Archer |
| Vanguard | Skirmisher |
| Border Rider | Horse Archer |
| Cataphract | Knight |
| Varangian | Swordsman |
| Icon Bearer | Healer |
| Fire Siphoner | Fire Thrower |

In this build, Byzantine units can only be placed in the Map Editor. The Imperial Garrison, where
they will be recruited in a normal game, is not included yet.

## Requirements

- Stronghold Crusader: Definitive Edition on Steam.
- BepInEx 5 (version {{BEPINEX_VERSION}}), for example from the
  [SHCDE BepInEx bootstrapper](https://gitlab.com/rawra-stronghold-crusader/shcde-bepinex/-/releases).
- The SHCDE Script Extender {{SE_VERSION}}: download `SHCDESE_{{SE_VERSION}}.zip` from its
  [official release page]({{SE_RELEASE_URL}}) and follow its install notes. This build was made
  and checked against version {{SE_VERSION}}; other versions are untested.

If you already play other Script Extender mods, you probably have both.

## Install

1. Close the game.
2. Find the game folder: in Steam, right-click Stronghold Crusader: Definitive Edition, then choose
   Manage, then Browse local files.
3. Extract `{{ZIP}}` into that folder, so that the `BepInEx` folder in the zip merges with the
   game's own `BepInEx` folder. Windows' "Extract All" suggests a new subfolder; change the
   destination to the game folder itself.
4. Check that these two files now exist in the game folder:
   - `BepInEx\plugins\ByzantineUnits\ByzantineUnits.dll`
   - `BepInEx\plugins\ByzantinePreview\ByzantinePreview.dll`
5. Start the game. The file `BepInEx\LogOutput.log` in the game folder should contain
   `Byzantine units {{UNITS_VERSION}} waiting for the Script Extender` and
   `Byzantine animation preview {{PREVIEW_VERSION}} waiting for the Script Extender`.

The zip also places this file, `{{README_NAME}}`, and `{{CREDITS_NAME}}` in the game folder.

## How to test

1. Open the Map Editor with a new or disposable map.
2. Open the troops menu. A new tab showing a bronze shield and a spearhead sits after the Bedouin
   tab. Click it.
3. It shows ten buttons: Hoplite, Sentinel, Vanguard, Border Rider, Cataphract, Varangian (Danish
   axe), Varangian (sword and shield), Varangian (one-hand axe), Icon Bearer and Fire Siphoner.
   A dimmed button means that unit's art or placement did not load; please report it with your
   log.
4. Click a button, then click the map to place the unit. While you place it, the cursor should
   show the Byzantine unit. Shift, Ctrl and Alt place 5, 20 and 50 units, as usual.
5. Next to it, place the stock unit it runs on (see the table above) from the normal troop tab.
   The stock unit must keep its normal look.
6. Save the map, load it again, and check that every unit kept its look.
7. Play the map and give the Byzantine units orders: walk, run, fight, use ladders and dig moats
   where the stock unit can, and let some die. Check that every animation shows the Byzantine art,
   faces the right way, and has no flicker or stock frames mixed in.
8. Hoplites: listen for their new voice lines when you select them and give orders. Stock Pikemen
   keep their normal voices.
{{EXTRA_TEST_STEPS}}
A small separate panel on the troop tabs has a **Cheer** button. It is a development tool: for a
few seconds, idle Hoplites, Sentinels, Cataphracts and Varangians (and some stock units) play
their victory animation, so that art can be checked.

## Known issues and untested areas

- Nothing has been tested in game yet. Every step above is something we need checked.
- Unit stats, costs and behaviour are still those of the stock unit. Balance changes are not
  active.
- Units can only be placed in the Map Editor; there is no recruitment in a normal game yet.
- It is unknown whether the Byzantine look survives starting a game from an editor map. If other
  units of the same stock type suddenly look Byzantine, or Byzantine units turn stock, please
  report it.
- The new tab's position and look have not been checked against the real game screen, at any
  resolution.
- The Vanguard, Sentinel, Fire Siphoner, Cataphract, Icon Bearer and Varangian show no team
  colour yet, so it is hard to tell whose they are. The Hoplite and Border Rider have team colour.
- Only the Hoplite has its own voice; the other units still use their stock unit's voice. The
  Hoplite has no victory line, and its ladder lines are unverified.
- Multiplayer is untested; please test in single player only. The Hoplite voices are switched off
  in multiplayer.
- These log lines are expected in this build: `Optional spear impacts unavailable; native combat
  sounds remain` and `Imperial Garrison add-on is absent`.
- Maps and saves made with this build should still open without it, with the placed units shown
  as their stock units. This is untested.

## Uninstall

1. Close the game.
2. Delete these two folders from the game folder:
   - `BepInEx\plugins\ByzantineUnits`
   - `BepInEx\plugins\ByzantinePreview`
3. Optionally, also delete `BepInEx\config\ByzantineUnits.cfg`,
   `BepInEx\config\ByzantinePreview.cfg` (BepInEx writes them at the first start),
   `{{README_NAME}}` and `{{CREDITS_NAME}}`.

## Report a bug

Open an issue at {{ISSUES_URL}}. Please include:

- the build ({{RELEASE}}) and what you did, step by step;
- what you expected, and what happened instead;
- a screenshot, if it is something you can see;
- the file `BepInEx\LogOutput.log` from the game folder, from the session where it happened. It
  can contain your Windows user name in file paths; you may remove that before posting.

## Credits

- Mod by Ensrick.
- The base characters, animations and horse come from free CC0 packs by Quaternius
  (quaternius.com). The full list is in `{{CREDITS_NAME}}` in the download, and in `CREDITS.md`
  in this repository.
- The Hoplite voice lines were made with ElevenLabs.

This is an unofficial fan mod. It contains no game files, and it is not made or endorsed by
Firefly Studios.
