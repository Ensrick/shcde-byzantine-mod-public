# Byzantine units (runtime/units)

> **Deployment/QA status:** see [CURRENT_STATUS.md](../../CURRENT_STATUS.md). This implementation guide contains historical status prose; the installed receipt and the author's live observations determine what is actually visible and accepted.

Fire Siphoner combat planning: [stream, ground ignition and fuel research](../FIRE_SIPHONER_RESEARCH.md)
(2026-10-01; proposed behavior and verification steps, not an installed feature).

Fire Siphoner's accepted art now has a separate
[first game assembly and QA guide](../../art/fire_siphoner/game_r1/README.md).
Version 0.1.38 adds exact-identity private animation routing through slots
1256–3367; the native carrier still ends at 1255. Flames remain a separate effect,
with per-frame nozzle positions in `units/FireSiphoner/siphon_attachments.json`.
Consult that assembly's receipt for installation status, rather than the historical
status/version paragraphs below. Live author review is required.

AI integration planning: [custom lords, castle AIVs, Garrison recruitment and Medium armor](../AI_LORDS_CASTLES_RESEARCH.md)
(2026-10-02; source audit, proposed architecture and L-03 subtasks; not installed).

A separate BepInEx plugin, GUID `ByzantineUnits`, for Claude's six units: Vanguard, Sentinel,
Fire Siphoner, Varangian (three loadouts), Cataphract and Icon Bearer. It adds a native-size Map
Editor troop tab with ten unit choices, including external Hoplite and Border Rider callbacks. It
places its six units on their stock carriers and draws our art only on the exact units placed
that way. Units placed with the stock tiles keep stock art, even standing next to ours. The
experimental Imperial Garrison can also buy these exact units through verified paid receipts when
the separate structure add-on and their complete art are installed. Gameplay and combat stats are
still the native carrier's; the balance proposal is not active.

**Status (2026-09-29): version 0.1.31 is built and offline-checked; live QA is still pending.** Nothing has
been tested in game. Only the author can confirm that it works. Deploys happen only when the author
gives the go (relayed by the lead), because the game install is shared with other mods under test.

## What is separate from ByzantinePreview

ByzantinePreview (`runtime/preview/`, Sol) owns the Hoplite, Border Rider and Lord. This plugin
reads that folder and never edits or builds anything in it. Both plugins can be installed together.

| | ByzantinePreview | ByzantineUnits |
|---|---|---|
| Plugin folder | `BepInEx\plugins\ByzantinePreview\` | `BepInEx\plugins\ByzantineUnits\` |
| Config | `BepInEx\config\ByzantinePreview.cfg` | `BepInEx\config\ByzantineUnits.cfg` (written by BepInEx at the first start) |
| Save key (ModSaveDataAPI) | `ByzantinePreview.Hoplite` | `ByzantineUnits.Identities` |
| Log source | `Byzantine animation preview` | `Byzantine units` |
| Sprite and texture names | `ByzantinePreview_*` | `ByzantineUnits_*` |
| Sprite files drawn over | GM 40 (and later 194, 199, 100) | GM 18, 42, 44, 196, 209, 212 |
| Editor controls | Supplies exact Hoplite and Border Rider callbacks; the development popup holds only Cheer | Owns one 30×35 native troop tab (60×70 source art) and ten unframed 44×55 full-body idle pictures in `BuildMenuGrid` (496×90) |

Every hook (StartMapperItem, PlaceMapperItem, SpriteMapping.SetBodySprite) calls the next one in
the chain. Our arming reacts only to our own buttons. The sprite hook touches only renderers of
units we tagged, and leaves a sprite alone when another mod already changed it. The plugin loads
after ByzantinePreview and RangerPrototype (soft dependencies), so the hook order is fixed. The
Expansion mod (RangerPrototype, currently in `BepInEx\disabled-plugins`) uses `RangerPrototype*`
keys; the offline checks scan its sources and ByzantinePreview's for any overlap.

## Optional selected-troop groups

Set **Hud → DistinctTroopGroups** in ByzantineUnits.cfg before starting the
game to use APIShared's selected-troop categories in single-player. The setting
defaults off. On the first Unity update after BepInEx loads its plugins, the
opt-in driver checks for APIShared. It waits up to two minutes for shared
readiness and the native HUD before reading the installed menu icons once. It
classifies the eight Units-owned variants by their exact saved tag and
live carrier. The three Varangian loadouts have independent category IDs.
A compatible ByzantinePreview build also supplies its saved-tag matchers
for live Hoplites and Border Riders when their art and identity routes are
ready. Without that companion route or its menu icon, the kind keeps its
native group. The shared owner activates only in a confirmed local ready
session and returns to native grouping on loading, exit, or multiplayer.

Hoplite and Border Rider are owned by ByzantinePreview. Their categories and
the Knight Champion require separate identity and presentation integration.
Keep the private experimental selection hooks disabled when testing the
shared route. Author review is required for visuals, mixed selection and
group commands after recruitment, editor placement and save/load.

## Units

Numbers checked against the installed Script Extender 2.10.4 and the game's Assembly-CSharp
(SHA-256 `BC8B6A39...`); the offline checks re-read each one, including the slot counts straight
from `spriteLoader.addGMFile` in the game's IL.

| Button | Saved key (+ loadout) | Carrier | Unit type | Editor tool | Sprite file | Slots | Art folder (under identity_units/ or units/) |
|---|---|---|---|---|---|---|---|
| Vanguard | `byzantine:vanguard` | Bedouin Skirmisher | 82 `CHIMP_TYPE_BEDOUIN_SKIRMISHER` | 404 `MAPPER_PEOPLE_BEDOUIN_SKIRMISHER` | 212 `body_skirmisher` | 0-2427, plus idle clips 2428-3195 | `Vanguard/` |
| Sentinel | `byzantine:sentinel` | Archer | 22 `CHIMP_TYPE_ARCHER` | 270 `MAPPER_PEOPLE_ARCHERS` | 18 `body_archer` | 0-1751 | `Sentinel/` |
| Fire Siphoner | `byzantine:fire_siphoner` | Arabian grenadier | 76 `CHIMP_TYPE_ARAB_GRENADIER` | 356 `MAPPER_PEOPLE_ARAB_GRENADIER` | 196 `body_arab_grenadier` | 0-1255 native, 1256-3367 private art | `FireSiphoner/` |
| Cataphract | `byzantine:cataphract` | Knight | 28 `CHIMP_TYPE_KNIGHT` | 276 `MAPPER_PEOPLE_KNIGHTS` | 44 `body_knight` | 0-1823 | `Cataphract/` |
| Icon Bearer | `byzantine:icon_bearer` | Bedouin healer | 79 `CHIMP_TYPE_BEDOUIN_HEALER` | 401 `MAPPER_PEOPLE_BEDOUIN_HEALER` | 209 `body_bedouin_healer` | 0-1599 | `IconBearer/` |
| Varangian, Danish axe | `byzantine:varangian` + `danish_axe` | Swordsman | 27 `CHIMP_TYPE_SWORDSMAN` | 275 `MAPPER_PEOPLE_SWORDSMEN` | 42 `body_swordsman` | 0-1087 | `Varangian/danish_axe/` |
| Varangian, sword and shield | `byzantine:varangian` + `sword_shield` | Swordsman | 27 | 275 | 42 | 0-1087 | `Varangian/sword_shield/` |
| Varangian, one-hand axe | `byzantine:varangian` + `one_hand_axe` | Swordsman | 27 | 275 | 42 | 0-1087 | `Varangian/one_hand_axe/` |

All six sprite files map an image to slot = image - 1 (`SpriteMapping.getBodyImage`). The Knight's
native art family comes from unit-array index parity (even mace, odd lance). For tagged Cataphracts,
`CataphractVariantState` now saves a separate, balanced appearance choice by exact global unit ID.
The sprite route draws from the chosen mace or lance bank after the native celebrate correction;
native Knight combat behavior and hit timing remain unchanged. The Icon Bearer's native heal stays
active, as on the carrier.

Each player's 56-card Cataphract cycle has four horse coats, two weapons and steel/gold lamellar.
Every two recruits show one of each weapon, every four show all four coats, and every seven include
one gold set. In a completed 56, eight are gold: two for each coat, one mace and one lance. Every
coat/weapon combination has six steel riders. A successful paid receipt or editor placement consumes
one card; duplicate receipts do not. The cycle, its cursor and each living unit's appearance are
saved under the existing `ByzantineUnits.CataphractHorseCoats` key. Old horse-coat saves migrate:
existing units keep their coat and native weapon family in steel, and new recruits begin a fresh
56-card cycle. Gold atlases install under `units/Cataphract/gold/coats/<Coat>/body_knight`.

The current shared Knight death frames show a mace even for a lance rider. A weapon-neutral death
rerender is needed to remove that visible switch; the sprite route keeps shared death slots intact.
The Imperial Garrison currently charges one mace and one metal armour for either visual weapon.
Future shield iconography (for example, distinct Chi-Rho and other custom emblems) belongs in a
separate `ShieldStyle` field on `CataphractAppearance` and a new save version. Assign the shield
*after* drawing the existing 56-card horse/weapon/lamellar permutation, without adding shield cards
to or changing that deck. If there are `N` shield styles, balance them over `N` complete 56-card
cycles for each horse/weapon/lamellar combination: a gold combination occurs once per cycle, so
each style can receive it once over `N × 56` recruits. The exact current 4×2×7 counts still hold in
every 56 recruits. Shield art, style count and icon choices remain to be decided.

Gold atlases carry the SHA-256 of their steel coat manifest and of the three mask/compositor recipe
scripts. The offline units check rejects missing or stale proof, and the installer runs
`art/cataphract/lamellar/check_gold_atlases.py` before planning gold files. That checker compares
the pixels against steel, including unchanged alpha and team masks, so a copied steel atlas cannot
masquerade as gold.

### Celebrate corrections (src/SlotRemap.cs)

Two carriers ask for celebrate frames that miss our authored layout, and the Vanguard needs three
corrections of its own: two in its idles and one in its building attack. Each correction applies only
to a tagged unit, and where the slots involved are also real slots of other animations, only while
the unit is in its celebrate state. The conflict guard still compares the native slot.

- **Cataphract (Knight, state 3).** The game asks for every celebrate frame one slot late: 481-576
  and 1201-1296 against the authored 480-575 and 1200-1295 (`art/hoplite/CARRIER_KNIGHT.md`,
  Celebrate; KnightUpdate case 3, DEC:188347-188376), so each frame would show the neighbouring
  facing and the last one the first melee frame. In state 3 we draw the slot before the request.
  576 and 1296 are also the first melee frames (states 106 and 107), so outside state 3 nothing
  moves.
- **Sentinel (Archer, state 7).** Our frames sit where the game asks during a pass
  (639 + 4 x phase + facing pair, `art/hoplite/CARRIER_ARCHER.md`, Celebrate; ArcherUpdate case 7,
  DEC:183869-183878), except phase 12 of facing pairs 1-3, whose requests 688-690 are the first
  idle frames. At the end of a pass the game asks for 640 + facing pair, where our atlas has
  nothing, so pairs 0-2 showed stock Archer art; they now draw their own phase 1 (643-645). That
  end request is the only native request of 640-642, so this move needs no state gate. Pair
  3's end request is 643, which is also pair 0's phase 1, so in state 7 a request for 643 draws
  phase 1 of the pair the unit faces now (facing / 2, read from `r_Direction` as the Expansion
  mod's Archer route does, `runtime-research/PrivateSpriteRuntime.cs` TryReadContext). Phase 12 of pairs 1-3 draws
  640-642 when the atlas has frames there (nothing else asks for those slots once the end-of-pass
  requests are moved); until those three frames are rendered, phase 11 of the same pair (684-686)
  stands in. CARRIER_ARCHER.md's list of unrequested slots names 640-642, but its celebrate
  section and the decompile show the end-of-pass request.
- **Vanguard (Skirmisher, state 8).** This one is not a celebrate. The alert idle plays loop A for
  odd unit indices and loop B for even ones (`art/hoplite/CARRIER_SKIRMISHER.md`, Idle; RVA
  `0x179DE7`/`0x179DF3`). Our loop B is the relaxed posture of state 11, with the idle clips below.
  So in state 8 a loop B request (1112-1239 or 1368-1495) draws the same step of loop A, 128 slots
  earlier, and every alert Vanguard stands on guard. The relaxed idle and every other state stay
  native.
- **Vanguard (Skirmisher, state 11), end of each pass.** When a loop's table ends (the tables at RVA
  `0x3210B0` and `0x3210D8` are 1-16 and 17-32, each followed by 0), the idle handler draws phase 1
  for one update (image facing + `0x3D9`, SkirmisherUpdate case 11 at DEC:213022). That is loop A's
  first frame (984-991, or 1240-1247 without the javelin). Between two relaxed passes it would flash
  the on-guard pose, so in state 11 it draws loop B's first pose, 128 slots later. A playing idle
  clip keeps its own phase there instead.
- **Vanguard (Skirmisher, state 107), attacking a building.**
  - The handler plays the thrust's slots 512-639: table `0x320FF8`, phases 1-16, 2 updates each.
  - It sounds the hit when its counter reaches 7 (DEC:213262-213273). That is phase 8, the
    Vanguard's held pull-back; his blade meets the target on phase 12.
  - So in state 107 each request draws the phase 4 later, wrapping 13-16 to 1-4. The sound comes on
    the full-length thrust and the loop keeps its order.
  - Melee (106), which asks for the same slots, stays native.

The game does not repaint while the image number stays the same (GameMap.addUpdateChimp, noted in
the Expansion mod's HOBILAR_RUNTIME_ROUTE.md), for example when the Knight's last celebrate
request 576 becomes the first melee frame 576, or an even-index Vanguard turns from relaxed to alert
on the same loop B image. So a unit showing a remappable request is checked
again each frame and repainted when its state changes the choice. State 0, where both carriers
decide their next state, writes no image (ArcherUpdate DEC:183387-183510, KnightUpdate
DEC:188285-188314), so the state before it keeps owning the image on show; otherwise the end of
every cheer pass would flip the last frame for the update the unit spends deciding.

### Vanguard relaxed-idle clips (src/RelaxedIdle.cs)

In the relaxed idle (Skirmisher state 11) a tagged Vanguard now and then plays a short clip:
- the javelin spin with the javelin kit;
- the glance at the sword or the practice swing with the sword kit.

How the clips are scheduled:
- A clip is 16 or 32 phases, one or two whole passes of loop B. It starts at loop B's seam, with
  its phase 1 drawn in place of loop B's phase 17, and loop B's phase 17 follows its last phase. So
  no frame is held or doubled at either seam.
- The end-of-pass frame between passes keeps the clip's current phase. It neither steps nor ends a
  clip.
- A unit waits 3-8 loop passes (6-16 s) between clips. The waits and picks come from its global ID.
- Only a new native image steps a unit's clock, and nothing is saved.
- Alert, a kit change or any other request stops a clip, and the same per-frame re-check as the
  celebrate corrections repaints it.

The clips live in slots 2428-3195 of the Vanguard atlas, above the carrier's 2427. The loader
accepts those slots for the Vanguard only. [IDLE_CLIPS.md](IDLE_CLIPS.md) has the slot layout,
the splice rule for the animation and the rules for the atlas build. The installed look-2 Vanguard
atlas carries all three clips; an atlas without them plays loop B as before.

### Moats: Vanguards dig, Varangians do not

The author, 2026-09-29: "I've changed my mind, they will dig". Since 0.1.30 tagged Vanguards take dig
and fill orders as their Skirmisher carrier does: state 0 turns last command 6 or 7 into the dig and
fill states 124 and 125 (`art/hoplite/CARRIER_SKIRMISHER.md`, Dig and fill moat). The 0.1.24-0.1.29
rule that withheld those orders (VanguardMoatGuard) is out of the build, kept in the source folder as
`VanguardMoatGuard.cs.bak.v0.1.29`. It saved nothing, so no save needs migrating.

Varangians still do not dig, and that needs no code. The native tribe order FUN_18011e960 gives dig
(6) or fill (7) only to the unit types in its switch (DEC:166441-166451): 0x16 Archer, 0x18
Spearman, 0x19 Pikeman, 0x1A Maceman, 0x1E, 0x47 Arab Slave, 0x50 Eunuch, 0x52 Skirmisher, 0x54
Sapper and 0x55 Demolisher. The Varangian's carrier, the Swordsman (0x1B), is not among them.
`MoatRule` keeps the native numbers, checked against the Script Extender.

### Vanguards scoop up enemy pitch (src/VanguardPitchScoop.cs, src/PitchScoopRule.cs)

The author, 2026-09-29: "they'll also automatically scoop up pitch like Demolisher's" (DESIGN.md
e81837e). The Skirmisher carrier has no scoop, so the plugin rebuilds the Demolisher's at parity from
his handler FUN_18017CF50 (unit table entry 85), state 0x82 (DEC:215737-215892).

- **When.** Automatically, with no order. A tagged Vanguard scoops enemy pitch that is dormant or
  part-scooped, on the tile he stands on (idle states 0, 8 or 11, not during dig or fill work) or walks
  onto (state 101, not on the first step of a path longer than 2 unless the move has ended), when no
  other unit is scooping that tile. There is no search radius; own, allied and burning pitch is left
  alone. The in-game help says the same of the Demolisher: "dig up any enemy pitch ditches they
  encounter".
- **How.** State 0x82, which the Skirmisher's handler ignores (it returns for any state above 125,
  DEC:212545-212547), driven by the plugin once a game tick with the Demolisher's own writes:
  - delay 3, so the unit loop steps the animation every 4 updates;
  - the dig and fill frames, slots 768-887, played 15 down to 1, which the installed Vanguard
    atlas has;
  - FX_MOAT_DIG once a pass, and no speech.
  - Pass 2 turns the pitch part-scooped and pass 5 marks it for the game's pitch manager to remove,
    each with the Demolisher's tile redraw: about 7.5 seconds a tile.
- **After a tile.** He takes the next enemy pitch tile among the 8 neighbours, straight ahead first,
  fanning out, behind last (the order at RVA `0x3124D0`). So a connected ditch is cleared tile by
  tile. Then he walks on to where he was going, or stays if he was standing. A chained walk that ends
  without a scoop also goes on to where he was going.
- **Safety.** Singleplayer only; exact tagged Vanguards only.
  - Every game tick, any Skirmisher-type unit found in state 0x82 without a live scoop goes back to
    state 0, idle. That covers a loaded game, the switch off, a lost tag and an error, and it comes
    with one log line each.
  - An order during a scoop wins, and the tile keeps its passes.
  - The two native calls, the positional sound (FUN_180002960) and the tile redraw (FUN_1800E3B90),
    are made only on the pinned CrusaderDE.dll (FBCB9319) with their first bytes checked.
  - The offline checks match every unit field the scoop writes to the native offsets.

Config: `[Vanguard] ScoopPitch = true` in `BepInEx\config\ByzantineUnits.cfg`. `false` stops the
scoop at the next game start, and the idle sweep still runs. Log lines:
- at startup, `Vanguard pitch scooping ready: ...`, `... off in the config ...` or `... unavailable
  (<reason>) ...`;
- every 30 seconds while they change, `Vanguard pitch scooping so far: T tiles scooped, C chain
  steps, R resets (S scoops started, W walks resumed, I interrupted by an order or the game).`

### The Icon Bearer's aura (src/IconBearerAura.cs, src/AuraRule.cs, src/FireDamageHook.cs, src/AuraRing.cs)

The author: "Let's make the Icon Bearer's Aura make troops more resistant to Fire and Arrows, and
give them a fairly large radious. If you could, have it show up like a circle when selected"
(DESIGN.md at 92fcf88). The numbers are the lead's, each one named constant in `AuraRule`.

- **Who.** Every unit of a tagged Icon Bearer's owner within 11 tiles of him, the Icon Bearers
  included. In range of several Icon Bearers a unit still gets the bonus once. Singleplayer only;
  his healing is unchanged.
- **Radius: 11 tiles**, the Fire Thrower's own attack range: `gProjectileAttackRangeTiles[0x22]`
  (RVA `0x2DA978`), which FUN_18019b630 tests as a circle (DEC:233931-233947). The stock Healer
  heals within 4 tiles (FUN_18018de10, DEC:225243). The test uses fine positions (8 per tile,
  `r_CurrentWorldPositionX/Y`): dx² + dy² <= 88², height ignored, as the native check.
- **Arrows: 30% less.** Projectile types 1 (ArcherArrow) and 0x18 (the same bows shooting at a
  spot): Archers, in towers too, Arabian Bows, Horse Archers, Heavy Camels and Hunters. Lit arrows
  are these types. Crossbow bolts (7 and 0x19) are unchanged; `AuraRule.CrossbowBolts` adds them.
- **Fire: 30% less**, in two parts:
  - direct hits of fire weapons, through the projectile event: the fire ballista's bolt (type 0x14
    with the word at +0xE4 = 1, DEC:228136-228138), and the Engineer's oil, embers and fire pots if
    their hits reach the event [unverified];
  - burns from standing in fire, through the plugin's own hook (below, config `AuraLowersBurns`).

**Projectile hits.** The Script Extender detours the native projectile damage function FUN_180192750:
`OnUnitTakeProjectileDamage` Pre, then the function, inside which `OnUnitTakeProjectileDamageEx`
carries the final damage and writes its `Damage` back before the HP subtraction, then Post
(BulkUnitDetours.cs:98-112, 1532-1554). The Ex event reads its unit and projectile IDs from stack
slots that hold registers of the Script Extender's own entry detour [unverified], so the aura takes
the IDs from the plain Pre event, the values the native function received, and counts how often Ex
names others. It scales the current damage, so it multiplies with the Vanguard balance plugin's
scaling in either order. Icon Bearer positions are read once per game tick (`GameTimeManagerAPI
.OnTick`), not per hit; the tick and both events run on the engine thread.

**Burns.** Every burn goes through one native routine, FUN_180192400 (the fire object's tick
FUN_180099420 calls FUN_18009e030, which calls it for each unit on the burning tile). The Script
Extender's hook there sets the amount per unit type and raises no event. `FireDamageHook` is a
RedBird context hook of our own at RVA `0x1924DC`, the HP subtraction, where ECX is the final burn
and RBX locates the unit (unit manager + 0x490 x ID). It lowers ECX for a unit in an aura. It does
not overlap the Script Extender's patch at `0x1924B0`. It installs only when the loaded
CrusaderDE.dll file's SHA-256 is FBCB9319..., the fire routine's first 256 bytes hash as in that
build and the 17 bytes at the site are unpatched. Each burn's unit must resolve through
`TryGetUnitById` to exactly the hooked record; otherwise that burn stays stock. The callback
catches everything, so no exception reaches the native routine, and with no tagged Icon Bearer on
the map a burn costs one check. The startup line says whether the hook installed, or why not.

Upstream: [SE_REQUEST_DRAFT.md](SE_REQUEST_DRAFT.md) drafts the Script Extender requests: a fire
damage event, the Healer event's `HealerUnitId` (always 0) and a power's area damage that bypasses
every event. It is a draft and has not been posted.

**The circle.** While an Icon Bearer is selected (`GameData.Instance.lastGameState`), a thin ring
of his team colour at 35% opacity traces 11 tiles around his feet, one ring per selected Icon
Bearer, following him. On the isometric grid it is an ellipse about 15.6 x 7.8 world units. The game
draws the world row by row (ground at sortingOrder -20000 + 49 x row, units at + 8;
TilemapManager.cs:209, GameMap.cs:1863), so the ring is cut at every tile edge and each piece
drawn in its row at + 1: over the ground, under every unit. Pieces follow the tile heights and skip
building tiles. Any failure turns only the circle off, with one log line.

Config (`[IconBearer]` in `BepInEx\config\ByzantineUnits.cfg`): `Aura`, `AuraLowersBurns` and
`AuraCircle`, all on by default. `AuraLowersBurns = false` leaves the fire hook out, so only direct
fire-weapon hits are lowered.
Log lines:
- at startup, `Icon Bearer aura ready: radius 11 tiles (88 fine units, the Fire Thrower's attack
  range); arrows 30% less, crossbow bolts unchanged; fire 30% less from fire-weapon hits; burns ...;
  circle ...`;
- the first time the ring is drawn, `Icon Bearer aura circle drawn for N selected Icon Bearer(s)`;
- every 30 seconds while the counts change, `Icon Bearer aura so far: A arrow hits, F fire-weapon
  hits and B burns lowered; N tagged Icon Bearer(s) on the map. Burns checked while an Icon Bearer
  was on the map: C (R failed the unit check). Projectile hits seen: H; the SE's Ex event named
  other IDs on M, U had no Pre frame.`

## How the identity route works

1. A Byzantine button calls the editor's own `EditorDirector.placeBuildingInteraction` for the
   carrier's tool, exactly as the carrier's stock tile does, while our `StartMapperItem` detour
   notes that this arming came from our button. Any other tool, including the stock tile of the
   same carrier, ends our session.
2. When the armed tool places a unit (`PlaceMapperItem`, editor click, mouse state 3), the native
   spawn runs inside our scope, and `OnUnitCreate(Post)` tags that one unit's `r_GlobalId` with
   the button's key (and loadout). Shift, Ctrl and Alt place 5, 20 and 50 units as usual; each is
   tagged.
3. The tags are saved in the map or save file under `ByzantineUnits.Identities` (binary, version 1,
   text keys). Bad or unknown data is rejected as a whole and every unit falls back to stock art.
   Closing a map clears the tags. Deleting a unit removes its tag, and a recycled unit slot never
   inherits one, because the tag belongs to the global ID and the live unit must still be the
   carrier type.
4. After the game's own `SetBodySprite`, a renderer bound to a tagged unit gets our frame for the
   same slot. A slot missing from our atlas keeps the native frame. While a button is armed, the
   editor's placement cursor shows our unit too.

The identity store now uses one 8 MiB inner-record budget across Add, Save and
Load, retaining V1 ASCII fields and exact catalog variant references. A new row
that exceeds the budget is refused before identity mutation; no IDs are pruned.
Older readers still reject histories above 100,000 units. This does not reserve
native creation/payment or protect the outer save archive; those gates remain open.
The [focused codec checks](#focused-identity-codec-checks) record the verified scope.

## Art

Each atlas folder holds `pageN.png`, `pageN_m.png`, `frames.tsv` and `manifest.json` (schema
`byzantine_preview_assets/1`), built by `runtime/preview/tools/build_preview_assets.py`. The plugin
checks the manifest (schema, unit, file, pages) and the SHA-256 of every page, mask and table
before it loads anything; a failure disables that unit's art and its button, with a log line. The
atlases have the team-colour mask red zeroed, so our units show no team colour. install.ps1 copies
whatever atlases exist at the time; a unit without an atlas keeps a disabled button.

Each atlas comes from `runtime/preview/out/identity_units/<unit>/` when that folder holds it, else
from `runtime/preview/out/units/<unit>/` (the older builds of the Vanguard, Sentinel and Fire
Siphoner), never a mix of the two. `button.png` comes from the same folder, or from the other one
when that folder has none. The offline checks make the choice and verify that atlas, and the dry
run names the source, any other source left unused, and where the button picture came from.

## Varangian voice

Exact-tagged Varangians speak the author's recordings (`art/varangian/audio`, script
`art/voices/VARANGIAN.md`); ordinary Swordsmen keep the native voice.

**The Varangian voices need ByzantinePreview's Hoplite voice runtime to be running.** This plugin
only supplies the recordings; that runtime plays them. It needs a ByzantinePreview build with commit
c10ba73 or later, and it starts only when ByzantinePreview's Hoplite art loads. Without it,
Varangians keep the Swordsman voice.

- **One native speech owner.** ByzantinePreview's `HopliteAudioRuntime` already detours the game's
  three native speech entry points, and a second detour would fail its guard. This plugin registers
  the native `Sword_` family with `src/ByzantineVoiceApi.cs`, and ByzantinePreview's route asks it
  about each queued line that is not an exact Hoplite's (`runtime/preview/src/ByzantineVoiceBridge.cs`,
  by reflection).
- **Who speaks.** The unit being clicked, else the first selected live unit of the speaking carrier
  owned by the local player, which is the unit the game speaks for (the Hoplite route's rule).
  `src/VarangianVoices.cs` answers only when that unit is a live, local Swordsman with an exact
  `byzantine:varangian` tag, in single player. In a mixed selection, an ordinary Swordsman that
  speaks keeps the native voice.
- **Which line.** `src/VarangianVoiceNames.cs` maps the 19 native Sword lines one to one
  (`Sword_s1` to `Varangian_s1` and so on); the game queues them as `fx\speech\sword_s1.wav`. Its
  Swordsman table also names `sword_atks1-4`, which have no game WAV and no recording, so they stay
  native like every other file. `Varangian_Recruit1` is optional (not recorded yet) and nothing plays it.
- **Pack.** `BepInEx\plugins\ByzantineUnits\VarangianVoices.dat` holds the recordings in the
  HopliteVoices.dat layout, with its own magic and key; a clip is decoded in memory for the game's
  `MyAudioManager` speech channel. The game's own WAVs are never replaced.
- **When it is off.** No ByzantinePreview Hoplite voice runtime (above), no pack, no loaded
  Varangian atlas, batch mode or multiplayer: Varangians keep the Swordsman voice.

The pack is a git-ignored build output (`runtime\preview\out\audio\VarangianVoices.dat` and its
JSON); install.ps1 copies it when it is built: `py -3.13 -B art/varangian/audio/build_voice_pack.py`.
The offline checks cover the voice API's registry rules, every installed `Sword_*.wav` with a master
mapping to it (also as the native queue spells it), the native table names that stay native, and the
pack's structure and recorded SHA-256. Run from the repo, they also check that the pack decodes to its
WAV masters and rebuilds byte for byte; install.ps1's export has no `art\`, so there that is INFO. Log lines: `Varangian voice ready`
(ByzantineUnits) and `Voice families from ByzantineUnits connected` (ByzantinePreview, at the first
non-Hoplite speech line).

## Commands

The legacy `install.ps1` is retired for the native-DDS runtime, including its old `-DryRun`
plan. It stops before loading helpers, exporting source, building or changing files. Its original
PNG-copy and audio plan remains below the hold for historical reference. Do not use it or the
old folder rollback script to deploy or roll back the current DDS stack. The
`runtime/preview/DDS_OWNING_BUILD.md` workflow is Preview compile-only, and
`runtime/troop-dds-20261012/release/README.md` documents the authenticated transaction requirements.
A complete owning-source producer/cohort remains pending. These documents do not authorize reuse
of a frozen historical recipe for the new source cohort.

The old ArmorOrders instructions are historical: that effect is withdrawn. Source-art checks do
not authorize restoring sound packs; the current scope is in
[runtime sound quarantine](../combat-audio/quarantine/README.md).

The maintained checker explicitly audits editable PNG source art with `source-png`. Its original
PNG team-mask check remains a source-art check. Runtime `AtlasManifest.Parse`, `PngSize` (legacy
name) and `ReadVerified` accept DDS only; there is no format detection or fallback. PNG menu and
button artwork uses the checks-only PNG dimension helper. Generic old `source` and `installed`
full modes refuse before art checks; installed DDS validation belongs to the authenticated DDS
coverage and owning-entry gates.

```
dotnet build runtime\units\checks\UnitsChecks.csproj -c Release -p:GameDir="<game>"
dotnet runtime\units\checks\bin\Release\net9.0\UnitsChecks.dll "<game>" runtime\units runtime\preview\out source-png
```

The full source audit retains its catalog, source, ABI, voice and art prerequisites; the bounded
format regression is not a claim that the whole source-art corpus passes. A focused regression
uses a tiny original PNG plus constructed DDS pages and frame tables:

```
dotnet runtime\units\checks\bin\Release\net9.0\UnitsChecks.dll --source-art-format-only runtime\units\assets\menu_hoplite.png "<fresh owned output>"
```

The checker compiles the unchanged DDS header against the actual game's `TextureFormat` through
an aliased Unity Core reference, isolated from the EditorPixie fixture's modeled Unity objects.
No game, Unity API, native hooks or rendering is run by these focused checks. The private
2026-10-19 qualification passes 34 format checks, 53 EditorPixie checks and the three capture-time
Cheer checks; a separate actual owning-entry replay retains all 163 public-DDS checks. The
source-PNG checker is not a deployment authority or a live/pixel acceptance result.

## Testing in the Map Editor (for the author)

1. Open the Map Editor and select the Byzantine troop tab beside the native Bedouin tab.
2. The native troop panel shows Hoplite, Sentinel, Vanguard, Border Rider, Cataphract,
   Varangian Danish axe, Varangian sword and shield, Varangian one-hand axe, Icon Bearer and
   Fire Siphoner. Each unframed button shows one complete idle atlas silhouette. A dimmed tile
   has no working exact placement route or loaded art. The three Varangian buttons arm their
   saved loadouts directly. The separate small development popup contains only Cheer.
3. Click an available unit button; the cursor shows one exact idle frame of our unit. Click the map to
   place it. Shift, Ctrl and Alt place 5, 20 and 50.
4. Next to it, place the same carrier with its stock tile. That unit must stay stock.
5. Save the map, reload it, and check that both units keep their art; then play the map and order
   the units around to watch the animations.

`BepInEx\LogOutput.log` lines to look for: `Byzantine units 0.1.31 waiting for the Script
Extender`, one `frames ... loaded` line per unit, `Place Byzantine Troops tab attached`,
`<unit> placed in the editor: unit N, global G`, `first frame drawn over the <carrier>`, and after a
reload `Loaded N Byzantine unit identities`. The Vanguard also logs `Vanguard relaxed idle clips:`
with each clip's phases or `not in the atlas`, and `first relaxed idle clip '<clip>' drawn` the
first time each clip plays.

The Icon Bearer's aura, a short test: place two equal groups of your own troops (say ten Spearmen
each) and an enemy group of archers that can shoot both. Put an Icon Bearer beside one group, more
than 11 tiles from the other. Select him: a faint ring of his colour should circle the first group.
Under the same arrows, that group should lose health visibly slower. For fire, light a pitch ditch
under both groups. The log's `Icon Bearer aura so far:` line counts the lowered arrow hits and
burns.

Pitch scooping, a short test: in the Map Editor, lay an enemy player's pitch ditch across open
ground, a line of a few tiles. [unverified: the editor's pitch tool and how it picks the player.]
Place tagged Vanguards on one side for your own player, then play the map. Order them to a spot
beyond the ditch. The first to step onto it should stop there and dig with the moat animation and
sound, then move along the ditch one tile at a time, about 7.5 seconds each. Then he should walk on
to the spot. Stock Skirmishers walk over it. The log's `Vanguard pitch scooping so far:` line counts
the tiles.

## Not verified yet

Everything in game: the button position against the real HUD at the author's resolution, arming,
tagging, the cursor art, save and reload, starting a game on a map made in the editor, and
coexistence with ByzantinePreview installed alongside. Tags follow global unit IDs, which the
Expansion mod's tests showed surviving an editor save and reload; whether a game started from the
map keeps them is unknown. If it renumbers them, other units of the same carrier type could show
our art, so check that only the units placed with our buttons do. The Varangian voice has not been
heard in game: which moments speak, the volume, and that ordinary Swordsmen stay native. The Vanguard's
relaxed-idle clips have not been seen in game; their schedule is proved only in the offline simulation. The Icon
Bearer's aura has not run in game: the damage it lowers, the fire hook, and whether the ring shows, where and
under what. The Vanguard's pitch scoop has not run in game: the frames at game speed, the dig sound, the ditch
chaining, and whether an enemy ditch shows from its second pass. The offline
checks prove only the catalog, the save format, the game and Script Extender members, the built DLL's
references, the atlases and the voice route's tables and pack.
## Editor placement cache source correction (2026-10-19)

GitHub #2 / S-EDITOR-02 remains OPEN. `EditorPixie` in Units and Preview now caches the
GeneralPool parent by both frame and reference-identical current `ObjectPool` owner. A null or
destroyed owner clears the cached parent; the normal same-owner frame snapshot is unchanged.
The actual old helper copies fail six same-frame replacement/null/destroyed-owner checks.
Both corrected copies pass all 53 focused checks, including seven exact metadata contracts
read from the captured game and Unity assemblies. Run the maintained checks with
`UnitsChecks --editor-pixie-only <game>` after building the existing checks project.

These are controlled CLR/reflection checks with explicit Unity null/lifetime and ObjectPool
models. They do not execute native placement callbacks or real Unity lifetime handling, prove
what the physical GeneralPool contains, or establish the requested current idle/facing pixels.
This is a source correction only; it is not installed and does not close the author's issue.
The private RED/GREEN handoff is
`_work/bc7-dds-20261012/dds-followups-20261018-1/backlog-20261019-1/owning-units-body-semantic-review-1/editor-pixie-actual-1/FINAL_HANDOFF.json`
(SHA-256 `9cf52e72256e9752ae8212d07b1415544736cf9ee7d6b75719a87ed3419a2682`).
## Focused missing-slot log budget checks

After building the existing `runtime/units/checks/UnitsChecks.csproj`, run:

```powershell
dotnet runtime/units/checks/bin/Release/net9.0/UnitsChecks.dll --missing-slot-logs-only
```

This early focused mode runs 17 managed checks without reading art or starting game/native/Unity work. It covers per-variant isolation, distinct-slot deduplication, the fortieth-detail closing notice and frozen capped streams. The machine-readable `units-missing-slot-log-checks/1` summary includes two warmed 100,000-call loops that must allocate zero bytes. The maintained project retains its NativeUnity reference and exact Core/Shared runtime dependencies; this mode does not verify rendering, installation or native performance.
## Focused sprite diagnostic key checks

After building the existing UnitsChecks project, run:

```powershell
dotnet runtime/units/checks/bin/Release/net9.0/UnitsChecks.dll --sprite-log-keys-only
```

This early mode runs 21 managed checks for the actual typed `SpriteLogState` helper: variant/category isolation, full signed numeric keys, first-observation behavior and warmed duplicate loops. Applied, remap, clip and conflict loops each reject 100,000 duplicate observations with zero allocated bytes. A separate positive allocation control must report a bounded value above zero; its byte size is not fixed by the oracle. The summary schema is `units-sprite-log-key-checks/1`. No art, native hooks or Unity rendering is executed. These checks preserve the maintained project's Core/Shared runtime dependencies and do not establish in-game performance or installation.
## Focused Vanguard route-log key checks

After building the existing UnitsChecks project, run:

```powershell
dotnet runtime/units/checks/bin/Release/net9.0/UnitsChecks.dll --vanguard-route-logs-only
```

This early mode runs 18 managed checks against the actual BCL `VanguardRouteLogState` helper. It covers native-slot/action and art-slot/gait categories, full signed owner identity, independent flags, equal-hash distinct keys, the unchanged 64-record cap and labels for the 64th record. Warmed duplicate and capped loops each reject 100,000 observations with zero allocated bytes. A separate allocation control must report a bounded positive value; its byte size is not fixed by the oracle. The machine-readable summary is `units-vanguard-route-log-checks/1`. This mode does not call `VanguardGait.Observe`, the real logger, Unity or native/render code, and does not establish game performance or installation.

## Experimental shared selection HUD (issue #64)

`EnableExperimentalSelectionBar` defaults to `false`, preserving the existing
selection behavior and dependency set. Setting it to `true` compiles
`SelectionBarPolicy` and the three `SelectionHud*` files. The opt-in uses the
APIShared categories and UI command broker as the selection hook owner.

The opt-in requires a qualified APIShared 0.84 cohort with complete selection
classification and corrected group-click deselection. The reviewed provider
includes those changes at `79bcb4e6ee16db6d2112bc8e34921fa47a8ceb93`. BepInEx
requires `APIShared_Serp` 0.84.0 and `byzantine.sdk` 1.0.0. Select the reviewed
assemblies with `APISharedReferencePath` and `SDKReferencePath`. These optional
references use `Private=false`. The staged SDK 1.0.0 passed static linking.

Cached icon sources and category registrations have process lifetime. The
runtime matches current unit ownership and exact GlobalId. Stock, ambiguous,
and multiplayer selections retain native grouping. Preview identity is
optional and guarded by its existing contract. Failed startup and repeated
Start retire the active consumer before replacing placement. A Knight
Champion category requires its own identity owner.

The normal default and opt-in builds, consumer boundary checks, bidirectional
saved-identity codec replay, and static dependency linking passed. Native
save restoration, Noesis lifecycle, mixed selection commands, and visual
review remain open in issue #64. Installation requires a separately versioned
committed build and the normal dependency, rollback, and launch checks.

## Focused identity codec checks

After building the maintained UnitsChecks project with its actual Unity Core
reference, run this early mode without game, voice or source-art inputs:

```powershell
dotnet runtime/units/checks/bin/Release/net9.0/UnitsChecks.dll --identities-only
```

It runs the sixteen existing identity checks and five new cases for 100,001-row
history, the largest old-readable catalog rows, exact ASCII/catalog references,
malformed-load preservation and exact 8 MiB Add/Remove/Clear accounting. The
2026-11-26 combined Garrison/Units run passed candidate 21/21; baseline failed only
Historical100001RoundTrip and FullBudgetAccountingAndRefusal. All original sixteen
passed and both Units builds had zero warnings/errors. Independent compiler/PDB
joins are not claimed for this run. The mode executes no native/game/media path;
whole-plugin compilation, safe save registration, native pre-effect capacity,
outer archive refusal/roundtrip, installation and issue #68 closure remain pending.
