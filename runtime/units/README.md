# Byzantine units (runtime/units)

A separate BepInEx plugin, GUID `ByzantineUnits`, for Claude's six units: Vanguard, Sentinel,
Fire Siphoner, Varangian (three loadouts), Cataphract and Icon Bearer. It adds Map Editor buttons
that place these units on their stock carriers and draws our art only on the exact units placed
that way. Units placed with the stock tiles keep stock art, even standing next to ours. Gameplay is
the carrier's; nothing here changes stats, speech, recruitment or AI.

**Status (2026-09-26): version 0.1.2 is built and offline-checked, and NOT installed.** Nothing has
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
| Editor controls | "Preview" toggle at HUD_Main (278, 112), panel from (284, 44) growing right | "Byzantine" toggle at (192, 112), 2 x 4 grid at x 2-274, y 0-110 |

Every hook (StartMapperItem, PlaceMapperItem, SpriteMapping.SetBodySprite) calls the next one in
the chain. Our arming reacts only to our own buttons. The sprite hook touches only renderers of
units we tagged, and leaves a sprite alone when another mod already changed it. The plugin loads
after ByzantinePreview and RangerPrototype (soft dependencies), so the hook order is fixed. The
Expansion mod (RangerPrototype, currently in `BepInEx\disabled-plugins`) uses `RangerPrototype*`
keys; the offline checks scan its sources and ByzantinePreview's for any overlap.

## Units

Numbers checked against the installed Script Extender 2.10.4 and the game's Assembly-CSharp
(SHA-256 `BC8B6A39...`); the offline checks re-read each one, including the slot counts straight
from `spriteLoader.addGMFile` in the game's IL.

| Button | Saved key (+ loadout) | Carrier | Unit type | Editor tool | Sprite file | Slots | Art source (runtime/preview/out/) |
|---|---|---|---|---|---|---|---|
| Vanguard | `byzantine:vanguard` | Bedouin Skirmisher | 82 `CHIMP_TYPE_BEDOUIN_SKIRMISHER` | 404 `MAPPER_PEOPLE_BEDOUIN_SKIRMISHER` | 212 `body_skirmisher` | 0-2427 | `units/Vanguard/` |
| Sentinel | `byzantine:sentinel` | Archer | 22 `CHIMP_TYPE_ARCHER` | 270 `MAPPER_PEOPLE_ARCHERS` | 18 `body_archer` | 0-1751 | `units/Sentinel/` |
| Fire Siphoner | `byzantine:fire_siphoner` | Arabian grenadier | 76 `CHIMP_TYPE_ARAB_GRENADIER` | 356 `MAPPER_PEOPLE_ARAB_GRENADIER` | 196 `body_arab_grenadier` | 0-1255 | `units/FireSiphoner/` |
| Cataphract | `byzantine:cataphract` | Knight | 28 `CHIMP_TYPE_KNIGHT` | 276 `MAPPER_PEOPLE_KNIGHTS` | 44 `body_knight` | 0-1823 | `identity_units/Cataphract/` |
| Icon Bearer | `byzantine:icon_bearer` | Bedouin healer | 79 `CHIMP_TYPE_BEDOUIN_HEALER` | 401 `MAPPER_PEOPLE_BEDOUIN_HEALER` | 209 `body_bedouin_healer` | 0-1599 | `identity_units/IconBearer/` |
| Varangian, Danish axe | `byzantine:varangian` + `danish_axe` | Swordsman | 27 `CHIMP_TYPE_SWORDSMAN` | 275 `MAPPER_PEOPLE_SWORDSMEN` | 42 `body_swordsman` | 0-1087 | `identity_units/Varangian/danish_axe/` |
| Varangian, sword and shield | `byzantine:varangian` + `sword_shield` | Swordsman | 27 | 275 | 42 | 0-1087 | `identity_units/Varangian/sword_shield/` |
| Varangian, one-hand axe | `byzantine:varangian` + `one_hand_axe` | Swordsman | 27 | 275 | 42 | 0-1087 | `identity_units/Varangian/one_hand_axe/` |

All six sprite files map an image to slot = image - 1 (`SpriteMapping.getBodyImage`). The Knight's
two art families (even unit index mace, odd index lance) are already in the image index, so the
Cataphract needs no family logic (`runtime/preview/INTEGRATION_CLAUDE_UNITS.md`). The Knight's
celebrate asks for every frame one slot late (481-576 / 1201-1296 against the authored 480-575 /
1200-1295, `art/hoplite/CARRIER_KNIGHT.md`), as it does with the stock art, so each celebrate frame
shows the neighbouring facing's pose; a state-3 remap could correct that later. The Icon Bearer's
native heal stays active, as on the carrier.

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

## Art

Each atlas folder holds `pageN.png`, `pageN_m.png`, `frames.tsv` and `manifest.json` (schema
`byzantine_preview_assets/1`), built by `runtime/preview/tools/build_preview_assets.py`. The plugin
checks the manifest (schema, unit, file, pages) and the SHA-256 of every page, mask and table
before it loads anything; a failure disables that unit's art and its button, with a log line. The
atlases have the team-colour mask red zeroed, so our units show no team colour. install.ps1 copies
whatever atlases exist at the time; a unit without an atlas keeps a disabled button.

## Commands

Dry run (builds, runs the offline checks and prints what would be copied where; changes nothing):

```
pwsh -NoProfile -ExecutionPolicy Bypass -File runtime\units\install.ps1 -DryRun
```

Install, only after the author's go, with the game closed (it refuses while the game runs and
never starts it):

```
pwsh -NoProfile -ExecutionPolicy Bypass -File runtime\units\install.ps1
```

It moves an earlier install to `runtime\units\backups\<stamp>-install\`, verifies every copied
file's SHA-256, runs the offline checks again on the installed folder, checks that no other file
under `BepInEx\plugins` or `BepInEx\config` changed, and records everything in
`runtime\units\installed.json`.

Rollback (moves the plugin folder, and our config, to `runtime\units\backups\<stamp>-rollback\`;
nothing is deleted; `-DryRun` shows what it would move):

```
pwsh -NoProfile -ExecutionPolicy Bypass -File runtime\units\rollback.ps1
```

Offline checks alone:

```
dotnet build runtime\units\ByzantineUnits.csproj -c Release
dotnet build runtime\units\checks\UnitsChecks.csproj -c Release
dotnet runtime\units\checks\bin\Release\net9.0\UnitsChecks.dll "<game>" runtime\units runtime\preview\out source
```

## Testing in the Map Editor (for the author)

1. Open the Map Editor and a troop tab: European, Arabian or Bedouin units.
2. Above the left end of the build panel, a "- Byzantine" toggle shows the Byzantine buttons in two
   rows: Vanguard, Sentinel, Fire Siphoner, Cataphract; then Icon Bearer and the three Varangian
   loadouts. Faded buttons have no art installed yet.
3. Click a unit button (it turns bronze while armed); the cursor shows our unit. Click the map to
   place it. Shift, Ctrl and Alt place 5, 20 and 50.
4. Next to it, place the same carrier with its stock tile. That unit must stay stock.
5. Save the map, reload it, and check that both units keep their art; then play the map and order
   the units around to watch the animations.

`BepInEx\LogOutput.log` lines to look for: `Byzantine units 0.1.2 waiting for the Script
Extender`, one `frames ... loaded` line per unit, `Map Editor "Byzantine" buttons ready`,
`<unit> placed in the editor: unit N, global G`, `first frame drawn over the <carrier>`, and after a
reload `Loaded N Byzantine unit identities`.

## Not verified yet

Everything in game: the button position against the real HUD at the author's resolution, arming,
tagging, the cursor art, save and reload, starting a game on a map made in the editor, and
coexistence with ByzantinePreview installed alongside. Tags follow global unit IDs, which the
Expansion mod's tests showed surviving an editor save and reload; whether a game started from the
map keeps them is unknown. If it renumbers them, other units of the same carrier type could show
our art, so check that only the units placed with our buttons do. The offline checks prove only the catalog,
the save format, the game and Script Extender members, the built DLL's references and the atlases.
