# In-game animation preview

A throwaway preview for judging our animations in the game before proper armour exists. Our rough
frames are drawn over a stock unit: every Pikeman shows as the Hoplite. Only the pictures change. Stats,
behaviour, sounds, the recruit button, portraits and saves all stay stock. It is local only and is
not part of the mod.

**Not yet seen in the game.** The build passes every check that can run without starting the game.
If your Pikemen still look stock, see "If something is wrong" below.

## What is installed (2026-09-26)

**Hoplite over the Pikeman**, every Pikeman state: 1,142 frames plus the walk's 128 in-between
frames, so no stock Pikeman frame is left.

| State | Version shown |
|---|---|
| Walk (with its in-betweens) | B3: the elbow wiggle smoothed out and the pinky curled (commit 92d25a8) |
| Idle | B3: the alert. Mostly looking ahead, a glance left then right, very subtle breathing (e82b8b7) |
| Melee at all three heights, and attack a building (the same frames) | B3: in-betweens in the thrust, weight behind it, up and down closer to level, the shield forward (8c8ef8e) |
| Dig and fill moat | B3: shovel instead of the spear, shield on his back, two-handed dig (e135024) |
| Rest | B3: standing at ease, spear butt planted by his right foot, shield set down on its edge with his hand on the rim (d19b0e2) |
| Celebrate | B3: spear and shield raised together, the spear arm wider (dd74eec) |
| Deaths, all three | B3: a natural forward collapse with the arms in; the arrow 44 mm thick and 1 m long (6882cd1) |

Every Pikeman state is B3 now; nothing from v1 is left. The preview is refreshed as hoplite-actions
commits each revised state. `runtime/preview/installed.json` records exactly what is installed.

## Seeing it in the game

Start the game as usual; the preview loads with the other mods. Recruit Pikemen at the Barracks in
any mode, or place them in the map editor. Every Pikeman on the map shows as the Hoplite, yours and
the AI's alike, and so does the map editor's placement cursor.

How to make each state play (from `art/hoplite/CARRIER_PIKEMAN.md`):

| State | How to see it |
|---|---|
| Walk | Move them. |
| Idle | Stop them. It plays after each move, and keeps playing while enemy troops are close. |
| Rest | Leave them standing unselected with no enemies near; after the idle they settle into the rest. Selecting them brings them back to the idle. |
| Melee | Attack enemy troops. A target on clearly higher ground gives the "up" frames; clearly lower ground gives "down". |
| Attack a building | Order them to attack a building (this uses the level melee frames). |
| Dig and fill moat | Order them to dig a moat, or to fill one (the dig played backwards). |
| Celebrate | Win a fight: troops cheer for about 15 seconds after a victory. |
| Deaths | Forward fall: killed in melee by most troop types. Backward fall with the arrow: killed by arrows or bolts. Plain backward fall: killed in melee by a Maceman, for example. |

Pikemen cannot climb ladders, so there is no climb to see.

## Which stock unit carries each of our units

| Our unit | Recruit or place this stock unit | In the preview |
|---|---|---|
| Hoplite | Pikeman (Barracks) | Installed |
| Vanguard | Bedouin Skirmisher (its javelin too) | Not yet (Sol) |
| Sentinel | Archer (Barracks) | Not yet (Sol) |
| Varangian | Swordsman (Barracks) | Not yet (Sol) |
| Fire Siphoner | Fire Thrower (Mercenary Post) | Not yet (Sol) |
| Border Rider | Horse Archer (Mercenary Post); horse and rider are separate layers | Not yet (cavalry) |
| Cataphract | Knight (Barracks) | Not yet (cavalry) |
| Icon Bearer | Bedouin healer | Not on tonight's list |
| Lord | Your lord, in the default appearance | Not on tonight's list |

A unit's row switches on by itself once its frames are installed; this table is updated when that
happens.

## Switching it off

Edit `BepInEx\config\ByzantinePreview.cfg` in the game folder
(`C:\Program Files (x86)\Steam\steamapps\common\Stronghold Crusader Definitive Edition`):

- `Enabled = false` under `[General]` turns the whole preview off.
- `Hoplite = false` under `[Units]` turns off one unit (each unit has its own line).

Changes take effect the next time the game starts. The file is there from the install onwards.

## Rolling it back

With the game closed, run this one command:

    pwsh -NoProfile -ExecutionPolicy Bypass -File "C:\Users\danjo\source\repos\shcde-byzantine-mod\runtime\preview\rollback.ps1"

This removes the preview completely. It moves the plugin folder
(`BepInEx\plugins\ByzantinePreview`) and its config into `runtime\preview\backups\`, deleting
nothing. It then checks that no other plugin or config changed. To put the preview back, run
`runtime\preview\install.ps1` the same way.

## What to expect

- **No team colour.** Every Hoplite looks the same whoever owns it. The shield face, where team
  colour will go, is drawn in the plain light grey the renders use for it.
- **Everything but the picture stays the Pikeman's:** speed, stats, sounds, the recruit button and
  portrait. The unit is still named Pikeman.
- **Other mods come first.** If another mod has already changed a Pikeman sprite, the preview leaves
  it alone. If we have no frame for a slot, the stock frame shows.

## If something is wrong

`BepInEx\LogOutput.log` in the game folder has the preview's lines, tagged
`Byzantine animation preview`. A working start shows, in this order:

1. `... waiting for the Script Extender; units switched on: Hoplite, ...`
2. `Hoplite: 1142 frames and 128 in-between frames loaded for body_pikeman.`
3. `Preview ready: SetBodySprite hook installed after the stock drawing code.`
4. When the first Hoplite is drawn: `Hoplite: first preview frame drawn over the Pikeman (...)`.

An error line says what failed, and the stock sprites stay. Roll back if in doubt; nothing else
depends on the preview.

## For the team

- Plugin: `runtime/preview/` (BepInEx 5 plugin; built against Script Extender 2.10.1).
- Install or reinstall with `runtime/preview/install.ps1`. It builds (warnings fail it), runs the
  offline checks, backs up the earlier install, verifies every file hash, records `installed.json`,
  and never starts the game.
- Refresh the Hoplite from hoplite-actions' committed B3 files with
  `runtime/preview/tools/refresh_hoplite.ps1 -BlenderUser <scratch folder>`, then install again.
- Sprite images stay local in `runtime/preview/out/` (git-ignored).
