# Wiring the Varangian, Cataphract and Icon Bearer into the exact-identity route

> **Author correction, 2026-10-06** (DESIGN.md, "Death and ladder requirements for every unit"): no unit needs a fall-from-ladder animation; the game has none, whatever slots are listed below. Every unit needs three deaths: melee (with the blood splatter), arrow, and disease, which is the melee death without the blood splatter. Death-cause labels below are offline inferences where marked I.

Written 2026-09-26 by Claude (carrier-measure) for whoever wires these units: Sol, Claude once Sol's
rework is committed, or the separate ByzantineUnits plugin (`runtime/units/`, Claude's units-runtime
agent), which reads these atlases at install time. Nothing here is installed, enabled or tested in
game. The atlases are private build output under the git-ignored `out/identity_units/`, which
`install.ps1` (Hoplite only) never reads. Wire each unit the way `HOPLITE_SEPARATION_ROUTE.md` wires
the Hoplite: an exact `r_GlobalId` tag decides, never the carrier type, and a missing or incomplete
atlas keeps the native art.

| Unit | Atlas state (2026-09-28, each atlas's `sources.json` names its commits) |
|---|---|
| Varangian | Complete, all three loadouts (1,184 frames each), from varangian-gear's 9830db3: nordwar's armour, mayconcorreia67's helmet, the Danish axe's raised grips |
| Cataphract | Complete, the Kenchoo horse (2,080 frames), from cataphract-helper's 642cbf3: the barding's room with the rider's legs outside it, the team cloak and teardrop shield; the cloak, plume, pennon and shield face in team colour; four horse coats and four gold sets |
| Icon Bearer | Complete on the brass outfit (1,600 frames), from icon-helper's fab89bd: the cloth banner, its field in team colour |
| Vanguard, Sentinel, Fire Siphoner | Complete (3,544 with the relaxed-idle clips, 1,879 and 1,384 frames); see the last section |

## The three units

| Unit | Carrier | Chimp type | Editor mapper | Carrier file | Slots | Private atlas |
|---|---|---|---|---|---|---|
| Varangian | Swordsman | 27 `CHIMP_TYPE_SWORDSMAN` | 275 `MAPPER_PEOPLE_SWORDSMEN` | `body_swordsman`, GM 42 `GM_BODY_SWORDSMAN` | 0-1087 | `out/identity_units/Varangian/<loadout>/body_swordsman/`, one per loadout |
| Cataphract | Knight | 28 `CHIMP_TYPE_KNIGHT` | 276 `MAPPER_PEOPLE_KNIGHTS` | `body_knight`, GM 44 `GM_BODY_KNIGHT` | 0-1823 | `out/identity_units/Cataphract/body_knight/`, both families in one atlas |
| Icon Bearer | Bedouin healer (type 79, not the European healer) | 79 `CHIMP_TYPE_BEDOUIN_HEALER` | 401 `MAPPER_PEOPLE_BEDOUIN_HEALER` | `body_bedouin_healer`, GM 209 `GM_BODY_BEDOUIN_HEALER` | 0-1599 | `out/identity_units/IconBearer/body_bedouin_healer/` |

Sources: GM numbers, highest slots and mapper numbers are `src/PreviewCatalog.cs` (mappers from
Assembly-CSharp `Enums.eMappers`; the plugin and the offline checks re-check the GM numbers against
the Script Extender's enum). Chimp types, slot ranges and slot = image - 1 are the carrier docs
`art/hoplite/CARRIER_SWORDSMAN.md`, `CARRIER_KNIGHT.md` and `CARRIER_BEDOUIN_HEALER.md`. In code,
use the enum names (`global::Enums.eMappers.MAPPER_PEOPLE_SWORDSMEN`, as `HoplitePlacement` does)
rather than the numbers.

Suggested stable keys, after the route doc's `byzantine:hoplite`: `byzantine:varangian`,
`byzantine:cataphract`, `byzantine:icon_bearer`.

## Atlas format and location

- **Format:** the same as `out/units/<Unit>/<file>/`: `pageN.png` and `pageN_m.png` (4096 px wide),
  `frames.tsv` and `manifest.json` (schema `byzantine_preview_assets/1`, SHA-256 of every page and
  of the table). `PreviewArt` can load a folder unchanged.
- **Coverage:** `coverage.json` beside each manifest (`tools/identity_coverage.py`, schema
  `byzantine_identity_coverage/1`) lists every carrier block as complete, partial or missing, with
  frame counts and the table's SHA-256. A slot missing from `frames.tsv` must keep the native frame.
- **Provenance:** `sources.json` in the loadout (or unit) folder records the build time, the
  blocks, the commit and SHA-256 of every input, and `gear`: every prepared third-party model file
  the frames show (path, SHA-256, its key and the release registry's key; `[]` when none). Also the
  unit switches each block was rendered with (`renderEnvironment`: `VANGUARD_LOOK`,
  `UNIT_ICON_BEARER_REV` and the like, `{}` for the defaults) and, where the record alone can't say
  it, a `buildNote` (blocks carried over from an earlier render, a render pinned to a commit).
- **Build options:** sprite scale 1.0. Team colour: the Cataphract (its cloak, plume, pennon and
  shield face), the Vanguard (the kite shield's leather and wood, the coat's shoulders and skirt) and
  the Icon Bearer (the banner's field) pack the rendered team mask at strength 0.76
  (`--preserve-team-colour --team-mask-strength 0.76`); every other atlas has its mask red zeroed
  (manifest `"teamColour": "none (mask red zeroed)"`). The Varangian's manifests name the unit
  `Varangian/<loadout>`.
- **Why not `out/units/`:** `checks/Program.cs` `CheckAssets` fails any folder under
  `out/units/<Unit>/` that is not one of the catalog's carrier files ("asset folder for a file the
  unit does not use"), and `install.ps1` runs those checks on the whole of `out/units`. A loadout
  level there would stop the Hoplite install.
- **Installed layout (suggestion):** `units/Varangian/<loadout>/body_swordsman/`,
  `units/Cataphract/body_knight/`, `units/IconBearer/body_bedouin_healer/`, with a loadout list for
  the Varangian in `PreviewCatalog` and `CheckAssets` taught the loadout level.

## Varangian: three loadouts on the Swordsman

| Loadout folder | Equipment (DESIGN.md, author 2026-09-26) |
|---|---|
| `danish_axe` | Danish axe used two-handed, large round shield on the back |
| `sword_shield` | Sword and shield |
| `one_hand_axe` | One-handed axe and round shield |

Each folder is a complete `body_swordsman` atlas: 1,056 frames plus the walk's 128 `x` in-betweens,
slots 0-415 and 448-1087 (416-447 do not exist in the native file).

**Loadout rule** (DESIGN.md, Varangian row): "the first recruit gets a random loadout, the second a
random one of the other two, the third the remaining one; then a new random order repeats." That is
a shuffle bag: deal the three loadouts in a random order without replacement, and deal a fresh
random order when the bag is empty.

Wiring:
1. **The loadout belongs to the identity, not only the art.** Store it with the tag, persisted with
   the global ID (for example `byzantine:varangian` plus a loadout field, or one variant key per
   loadout). DESIGN.md gives the loadouts different combat traits (Danish axe: more vulnerable to
   arrows, more devastating in melee; sword and shield: more durable), so art and stats must read
   the same stored value.
2. **Draw from the bag in the transaction that tags a paid recruit** (route step 3). Map Editor
   placement does not draw: give each loadout its own button, so the tester chooses. Button
   pictures: `out/identity_units/Varangian/<loadout>/button.png` (96 x 76, the upper body from
   walk phase 0, facing 2, slot 2, where each loadout's weapon shows).
3. **SpriteSwap:** for a tagged Varangian, draw from `Varangian/<its loadout>/body_swordsman`, slot
   = image - 1 as for the Hoplite. If that loadout's atlas is missing or incomplete, keep the native
   art; never fall back to another loadout's art.
4. **Nothing else to route.** Every atlas already covers the carrier's behaviour
   (CARRIER_SWORDSMAN.md): melee alternates variant 0 (overhead, 224-319) and variant 1 (lunge,
   320-415) on each attack, attacks on buildings use variant 0, idle is 24 phases per facing pair
   (128-223). Celebrate (448-511) is laid out phase-major, the way the native formula reads it (the
   stock art is facing-major and seems to turn in play), so it needs no remap.

Open for the author (not decided in DESIGN.md): one bag per player (my reading) or one per game, and
whether the bag's position survives save and load.

## Cataphract: two families on the Knight

The Knight carrier draws two art families, chosen by the parity of the unit's array index
(CARRIER_KNIGHT.md, "Two art families by unit-array index"). Family A is the even index (the native
sword knight), family B the odd index (the native lance knight). Our assignment (lead, 2026-09-26):
**family A = mace, family B = lance**. One atlas holds both:

| Block | Family A, mace (even index) | Family B, lance (odd index) |
|---|---|---|
| Walk | 0-127 + `x` | 720-847 + `x` |
| Gallop (the ordinary move) | 128-255 + `x` | 848-975 + `x` |
| Idle | 384-479 | 1104-1199 |
| Celebrate | 480-575 | 1200-1295 |
| Melee and attack a building | 576-719 | 1296-1439 |
| Death A (111) | 1440-1631, shared | 1440-1631, shared |
| Death B (112-116) | 1632-1823, shared | 1632-1823, shared |

Slots 256-383 and 976-1103 do not exist. Total 1,568 frames plus 512 `x`.

Wiring:
1. **No family logic is needed for the art.** The native image index already carries the family
   (+720 for an odd index), so slot = image - 1 lands in the right family. The family is fixed by
   the engine per unit slot, not chosen by us: a group of Cataphracts shows mace and lance riders
   mixed.
2. **If the author wants to choose the family** (DESIGN.md still asks whether to keep the lance),
   there are two ways. Render family B with the mace art as well (the carrier doc allows "the same
   art twice"), or remap in SpriteSwap by 720 between 0-719 and 720-1439. A remap must allow for
   two native quirks: family B's idle plays 13 phases (its 13th is the first celebrate frame,
   1200-1207), and state 3 requests celebrate one slot late (481-576 and 1201-1296; the HRR:46-63
   remap in the carrier doc).
3. **Deaths are shared** by both families, so the death art is one fall for either rider.
4. **The horse** comes from the stables (DESIGN.md); that is gameplay code. The corpse fade
   releases the stable link as for a Knight.

Atlas: `out/identity_units/Cataphract/body_knight/` (manifest unit `Cataphract`), from cavalry's
`art/cataphract/b3/` (walk, gallop, idle, celebrate) and cataphract-helper's `b3/melee/` and
`b3/deaths/`, on the Kenchoo horse since 2026-09-28 (`tools/unit_cataphract_kenchoo.py` over
`unit_cataphract.py`: the barding's room, the team cloak and teardrop shield, the cloth cached per group
for every pass); the deaths render in a Blender of their own (their scene adds the arrow and the pools
and lifts the horse). The cloak, the plume, family B's pennon and the shield's face are team colour:
neutral in the colour pass, red in the mask. Button picture: `out/identity_units/Cataphract/button.png`
(the rider and the horse's head from family A's walk, phase 0, facing 2). Beside the base:
`coats/{Bay,Black,IronGrey,Chestnut}/body_knight/` and `gold/coats/{same}/body_knight/`, each pinned to
the SHA-256 of the base atlas's `manifest.json`: rebuild them whenever the base atlas is rebuilt (below).

## Icon Bearer on the Bedouin healer

Slots (CARRIER_BEDOUIN_HEALER.md, "Render plan for the Icon Bearer"): walk 0-127 + `x`, heal (the
blessing) 384-639, idle 640-895, deaths 896-1087 (arrow), 1088-1279 and 1280-1471 (doubled over),
run 1472-1599 + `x`. The run is what an ordinary move order shows. 128-383 are never requested.

Carrier facts for the route (the same doc): the native heal stays active (+10 HP per update to one
own unit in range) unless our code switches it off; there is no melee state, so the sword is only
carried; no ladder, moat, celebrate or sit.

Atlas: `out/identity_units/IconBearer/body_bedouin_healer/` (manifest unit `IconBearer`), from
hoplite-actions' `art/icon_bearer/` on the brass outfit (idle 02aff87, walk df66a72, run 3beee42,
blessing 5203f6d and its saved digits 1a8e150) and icon-helper's `deaths/` (3378421), in icon-helper's
metal brass (`ib_common.metal_look` in its `setup`, 31d946b), through `tools/unit_icon_bearer.py`. Button
picture: `out/identity_units/IconBearer/button.png` (the icon and the upper body from the idle's
phase 1, facing 2).

## Rebuilding

From 2026-09-27 every identity atlas is rendered with `tools/render_identity_sprites.py` (as
`render_unit_sprites.py`, plus the team-colour mask pass where the scene has materials tagged
`team_colour`, and each block's prepared third-party gear files in its `frames.json`) and built with
`tools/build_identity.ps1` (the steps below in one script: alpha-only masks for blocks without a
team mask, the finish, the pack, `-TeamColour` for `--preserve-team-colour --team-mask-strength 0.76`,
coverage, and `sources.json` with the inputs and the gear from `tools/identity_gear.py`, whose
registry keys come from `tools/release/third_party_models.json`):

```
blender --background -t 2 --factory-startup --python-exit-code 1 --python runtime\preview\tools\render_identity_sprites.py
     -- --unit cataphract --out runtime\preview\out\cataphract --resume --blocks walk_A walk_B ...
pwsh -NoProfile -File runtime\preview\tools\build_identity.ps1 -Unit cataphract -TeamColour -Blocks walk_A,walk_B,...
```

Render each unit's blocks into `out/<module>/raw` (`--out runtime\preview\out\<module>`; one Blender can
render several blocks, so a unit's scene is set up once), then build them all at once. The script
sets aside the earlier frames, atlas and `sources.json` (the atlas under `out/old/identity_units/`),
and refuses blocks rendered from another version of their `.blend`. Per unit, as built on 2026-09-27:

| Module(s) | Blocks | Build |
|---|---|---|
| `varangian` | per loadout `<l>`: `<l>_walk`, `<l>_melee0`, `<l>_melee1`, `<l>_idle`, `<l>_celebrate`, `<l>_deathA`, `<l>_deathC`, `<l>_deathB` | `-AtlasUnit Varangian/<l> -FramesName frames_<l>` |
| `cataphract_kenchoo` | `<state>_<A\|B>` for walk, gallop, idle, celebrate, melee; `deathA`, `deathB` in a Blender of their own; into `out/cataphract_kenchoo` | the Kenchoo pipeline below, not `build_identity.ps1` |
| `vanguard` + `vanguard_motions` | walk, run and idle, each `_javelin` and `_sword`; `melee`, `throw`, `death_arrow`, `death_back`, `death_forward`; `dig`, `ladder_climb`, `ladder_fall`; the relaxed-idle clips `idle_clip_spin`, `idle_clip_glance`, `idle_clip_swing` (look 2) | `-AlsoUnits vanguard_motions -TeamColour -MaxSlot 3195`; render with `VANGUARD_TEAM=neutral` |
| `sentinel` + `sentinel_motions` | `walk`, `run`, `celebrate`, `idle`, `rest`, `melee`, `death_arrow`, `death_forward`, `death_back`, `shot`; `dig`, `ladder_climb`, `ladder_fall` (not Sol's `fall`) | `-AlsoUnits sentinel_motions` |
| `icon_bearer` | `walk`, `run`, `idle`, `bless`, `death_arrow`, `death_struck`, `death_doubled` | `-TeamColour` (the banner); reads the committed data at `UNIT_ICON_BEARER_REV`, default HEAD, for the render and the build |
| `fire_siphoner` | `walk`, `melee`, `aim`, `idle`, `death_arrow`, `death_back`, `death_forward` | |

A motions module renders either the ladder's blocks or the dig's in one Blender, never both.

Button pictures, after the build: `py -3.13 -B runtime\preview\tools\unit_<unit>.py buttons` for the
Varangian, the Cataphract and the Icon Bearer; `py -3.13 -B runtime\preview\tools\identity_button.py
Vanguard Sentinel FireSiphoner` for the others (make_button_icons.py's portrait slot and crop).

The Kenchoo Cataphract builds in its own root, `out/cataphract_kenchoo/identity_units/Cataphract/`, by
the candidate's recipes: `art/cataphract/b3/KENCHOO_CANDIDATE.md` ("Isolated atlas build": the raw
blocks, `build_kenchoo_atlas.ps1`), `art/horse/kenchoo_coats/DIRECT_DELTA_ATLAS.md` (the four coats:
`render_direct_delta_pass.py` per block group, deaths apart, then `compose_direct_delta_atlases.py`) and
`art/cataphract/lamellar/README.md`'s Kenchoo block (the gold: `run_lamellar_masks.ps1 -UnitModule
unit_cataphract_kenchoo`, `check_lamellar_masks.py`, `recolor_lamellar.py build`, `check_gold_atlases.py`,
which hashes the recipe scripts at HEAD). The coat and gold passes of a block can start as soon as its
raw block is sealed. Then `check_kenchoo_candidate.py` and TeamMaskChecks; promotion sets the live
`identity_units/Cataphract` aside under `out/old/identity_units/Cataphract/live.bak.v<n>` and copies in
`body_knight`, `coats`, `gold/coats` and `button.png`; `build_identity.ps1 -Unit cataphract_kenchoo
-AtlasUnit Cataphract -TeamColour -SourcesOnly` then writes its `sources.json`. Every input stays frozen
from the first render to the promotion: `cat_horse`'s guard stops a render when one changes. A rebuilt
base atlas changes its `manifest.json` even when its pages do not, so the coats and gold are made again
after every Cataphract build.

`build_identity.ps1 -SourcesOnly` writes `sources.json` again for an atlas already built from the same
blocks, without finishing or packing (for a promoted atlas, or when an input's commit changes nothing
the frames show); `-Note` adds its `buildNote`.

When only the gear record's rules change, `render_identity_sprites.py --gear-only` makes each block's
record again over the frames already rendered from the same `.blend` and unit module, without
rendering; then build again.

Do not use `refresh_unit.ps1` without `-RenderOnly` for the Varangian: its build step writes to
`out/units/Varangian/`, which the install checks scan, and with all 24 blocks it would put three
loadouts' frames on the same slots.

## The Vanguard, the Sentinel and the Fire Siphoner

Their identity atlases are built the same way, into `out/identity_units/Vanguard/body_skirmisher/`
(3,544 frames with the relaxed-idle clips at 2428-3195, `runtime/units/IDLE_CLIPS.md`, for
ByzantineUnits 0.1.23 and later), `out/identity_units/Sentinel/body_archer/` (1,879 frames) and
`out/identity_units/FireSiphoner/body_arab_grenadier/` (1,384 frames), every carrier block complete,
with the button pictures one level up. The Vanguard's and the Sentinel's atlases each join two unit
modules' blocks from one raw folder (`out/vanguard/raw`, `out/sentinel/raw`): Sol's states through
`unit_vanguard.py` and `unit_sentinel.py`, and hoplite-actions' shared motions (`art/shared_motions/`:
the dig and fill, the ladder climb and the fall off a ladder) through `unit_vanguard_motions.py` and
`unit_sentinel_motions.py` (the helpers in `unit_shared_motions.py`), rendered on the unit's outfit.
A Blender renders either the ladder's blocks or the dig's, never both (each has its own kit). The
Sentinel's atlas takes the shared fall (984-1047) in place of Sol's, so the fall follows the shared
climb in the same kit.

The gear, put on at render time by each unit's module (no `.blend` is edited):
- Vanguard (hoplite-actions; look 2 the default from 3246ac1, the melee and ladder from c7dfe46):
  `vanguard_gear.install("neutral")`: the sulitsa, the Magpie and mypPi's kite shield, whose leather and
  wood are team colour (neutral in the colour pass, red in the mask; set `VANGUARD_TEAM=neutral` for the
  shared motions too), the metal standard; look 2 adds the war helmet, the lamellar to the belt, the
  coat's team colour, the belt scabbard, the ready javelin at his right side, the aimed throw, the melee
  rework and, through `idles.build()`, the relaxed loop B and the three clips. The javelin blocks are the
  3-javelin kit and the sword blocks the 0 kit; atlases for the 2- and 1-javelin kits, and runtime code
  that picks one by javelin count, are still open.
- Sentinel (sentinel-bow; look 2 the default from 85baebf, its stowed kit from 184b445):
  `sentinel_gear.dress()`: the recurve bow, its arrows, iedalton's axe (melee only), Faolan's helmet with
  its lappets and the hip quiver; the shot solved by `build_shot.Sentinel`; the run from Sol's
  cadence-matched grounded jog (its git-ignored actions file, pinned by `gear/data/look2_run.json`).
- Fire Siphoner (icon-helper, ee02fc2): `fs_look.metal_look()` (polished brass helmet, softer brass
  coat) and `fs_look.b2_arrow()` (the Hoplite B2 arrow in the arrow death). The older preview atlas in
  `out/units/FireSiphoner/` (ByzantinePreview) is a separate build.
