# Alexios castle: capture, preview, then AI integration

Status: workflow prepared; **no Alexios AIV exists yet**. The author's first
review target is one castle layout and its build sequence. The current Alexios
economy and dialogue drafts do not make him playable.

## If the author builds it in Free Build

Free Build is a good way to settle the appearance and spacing of the **fixed
castle core**. The author only needs a Keep, walls, gate, towers, stairs and a
clear ground route from the gate to the cavalry rally point. Leave room for
the Imperial Garrison's complete 5×5 footprint and for a stockpile, granary,
Armory, housing and a few workshops. These economic buildings can be placed
as examples if their location matters to the design; the castle does not need
to be a fully functioning Free Build economy.

Do **not** spend time laying out all the farms, woodcutters, mines or quarries.
Firefly's editor guide says these are controlled by the lord configuration and
placed according to map resources rather than ordinary AIV build steps. Keep
space and access for them outside the fixed core. Build on an ordinary
skirmish-compatible map, save the game, and tell the agent the save filename
and map name. A couple of views from the front and back can clarify intended
walls and entrances, but the save is the primary reference. Preserve the
original save unchanged.

**A `.sav` is not an `.aivjson` export.** Serpens's `MapParser` explicitly does
not parse `.sav`/`.msv`, and `CastlePlanner` consumes existing `.aivjson`
castles; neither claims a Free Build-to-AIV converter. A finished save also
does not provide a reliable AI construction order or troop-post assignments.
The final footprint is useful, but the sequence must be authored separately:
early food/worker support and a usable gate first, then defenses, workshops
and later elite structures as resources permit.
Do not rename or copy a save into `CustomLords` and call it an AIV.

After a save exists, inspect it read-only. The Script Extender exposes the live
building array with owner, type and tile coordinates, so a narrowly scoped
**read-only capture** from a save the author loads is a feasible extraction
route. That capture still needs validation of walls, gates, paths, footprint
anchors, owner and orientation, plus a deliberately authored build order and
defender posts. Implement and test the collector against the actual save; do
not assume the current `.map` parser can read it. The agent must not launch
the game or take desktop control. If live capture is unsuitable, recreate the
layout by reference in the official editor.

## Faster direct route

Firefly's standalone **Castle & CPU Lord Editor** can create Alexios's castle
directly as `.aivjson`. Its timeline explicitly records each build step,
pauses and native defender gather points. The editor can load a built-in castle
as a starting point. This is the most reliable route when the author is ready
to author the AI sequence rather than experiment in Free Build.

For either route, retain the source layout and a versioned exported AIV. A
Garrison, Depot or other custom building that the native editor cannot express
must have a separately recorded owner, exact footprint, site and construction
stage. Leave its site clear in the native AIV. The AI controller places it only
through the paid building service after checking the selected AIV checksum and
rotation; a visual placeholder alone does not create an AI building.

## Preview and acceptance sequence

1. Inspect the `.aivjson` with Serpens's read-only `AIVParser` to produce a
   100×100 SVG preview and parsed build-order JSON. Render all four rotations.
   Annotate the Garrison and Depot reserved footprints in a separate overlay;
   never invent native AIV mapper IDs for custom buildings.
2. Review the footprint, gate route, tower access, food/workshop court, and
   troop posts with the author. Revise the AIV or capture source until the
   layout is accepted. Record source and export SHA-256 hashes.
3. Run `AIVPlacement`/CastlePlanner's map-fit checks on representative maps.
   They report likely fit and build prefix, not proof the economy will work.
   CastlePlanner can display the selected AIV as a blueprint in-game when the
   author elects to test it.
4. Pair that exact castle with a native `.lordjson` personality. Test one
   paid Garrison, one basic Byzantine equipment chain and at least one exact
   Byzantine troop in a controlled skirmish before expanding Alexios to all
   eight. The author performs the game test. Check building reconstruction,
   owner/resource receipts, troop identity, save/load and gate pathing.

The native AIV controls ordinary castle construction and native gather points.
It does **not** identify `byzantine:*` troops, Medium armor, the Imperial
Garrison, Munitions Depot, javelin refills or Fire Siphoner fuel. Those need
an owner-scoped extension with paid transactions and exact-unit identity. The
AI must be able to produce or buy each required good, reserve it, recruit the
correct unit, and assign the resulting unit to a defensive or assault role.
If a service is absent, report the blocked target; never substitute a vanilla
unit or grant free goods.

Primary references:

- [Firefly's Castle & CPU Lord Editor guide](https://steamcommunity.com/sharedfiles/filedetails/?id=3669320761): `.aivjson`, build timeline, defensive gather points, personality fields and pre-built preview.
- [Serpens's CastlePlanner](https://github.com/Serpens66/Stronghold-Crusader-DE-Mods/tree/main/CastlePlanner): visible in-game AIV blueprint and map-fit checks.
- Local `C:/Users/danjo/source/repos/_serpens_shcde_mods/Helpers/AIVParser/README.md`: offline SVG/build-order inspection.
- Local `C:/Users/danjo/source/repos/_serpens_shcde_mods/Helpers/MapParser/README.md`: `.sav`/`.msv` deliberately unsupported.
- Local `C:/Users/danjo/source/repos/shcde-script-extender/src/SHCDESE.BepInEx/API/GameBuildingManagerAPI.cs`: live building enumeration API.
