# In-game animation preview

A throwaway preview for judging our animations in the game before proper armour exists. Our rough
frames are drawn over the stock unit each of ours runs on: every Pikeman shows as the Hoplite, every
Bedouin Skirmisher as the Vanguard, every Fire Thrower as the Fire Siphoner, every Archer as the
Sentinel. Only the pictures change. Stats, behaviour, sounds, the recruit
button, portraits and saves all stay stock. It is local only and is not part of the mod.

**Not yet seen in the game.** The build passes every check that can run without starting the game.
If a unit still looks stock, see "If something is wrong" below.

## Which stock unit carries each of our units

| Our unit | Recruit or place this stock unit | In the preview |
|---|---|---|
| Hoplite | Pikeman (Barracks) | Installed: every state |
| Vanguard | Bedouin Skirmisher | Installed: every state except dig and fill, the ladder climb and the fall from a ladder |
| Fire Siphoner | Fire Thrower (Mercenary Post) | Installed: every state |
| Sentinel | Archer (Barracks) | Installed: every state except the ladder climb and dig and fill (coming) |
| Varangian | Swordsman (Barracks) | Coming, Danish axe loadout first |
| Border Rider | Horse Archer (Mercenary Post); horse and rider are separate layers | Coming, last |
| Cataphract | Knight (Barracks) | Not on tonight's list |
| Icon Bearer | Bedouin healer | Not on tonight's list |
| Lord | Your lord, in the default appearance | Not on tonight's list |

Every copy of the stock unit on the map shows as ours, yours and the AI's alike, and so does the map
editor's placement cursor. A state we have no frames for shows the stock unit.
`runtime/preview/installed.json` records exactly what is installed.

## Placing our units in the Map Editor (0.1.3)

Open the Map Editor and pick one of the troop tabs: European, Arabian or Bedouin units. A **Preview**
toggle appears above the construction strip, where the Expansion mod's "+ Custom" button was, with a
small panel above it holding one button per installed unit: **Hoplite**, **Vanguard**, **Fire
Siphoner** and **Sentinel** so far, each with a picture from our own frames. Click a button, then click the map to place the unit; the ghost
under the cursor shows our unit too. The button arms the editor's own tool for the stock unit (the
Pikeman, the Bedouin Skirmisher), exactly as that unit's tile does, so Shift and the other placement
keys work as usual. The toggle folds the panel away.

As a fallback, F9 places 5 Hoplites, F10 5 Vanguards and F11 5 enemy Hoplites at the mouse cursor, in
games and in the editor.

## Hoplite, over the Pikeman

All 1,142 Pikeman frames plus the walk's 128 in-betweens, every one from hoplite-actions' B3 set:

| State | Version shown |
|---|---|
| Walk (with its in-betweens) | B3: the elbow wiggle smoothed out and the pinky curled (commit 92d25a8) |
| Idle | B3: the alert. Mostly looking ahead, a glance left then right, very subtle breathing (e82b8b7) |
| Melee at all three heights, and attack a building (the same frames) | B3: in-betweens in the thrust, weight behind it, up and down closer to level, the shield forward (8c8ef8e) |
| Dig and fill moat | B3: shovel instead of the spear, shield on his back, two-handed dig (e135024) |
| Rest | B3: standing at ease, spear butt planted by his right foot, shield set down on its edge with his hand on the rim (d19b0e2) |
| Celebrate | B3: spear and shield raised together, the spear arm wider (dd74eec) |
| Deaths, all three | B3: a natural forward collapse with the arms in; the arrow 44 mm thick and 1 m long (6882cd1) |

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

## Vanguard, over the Bedouin Skirmisher

Sol's actions (`art/vanguard/Vanguard_Actions.blend`, commit e4f62b8): 2,112 frames plus 512
in-betweens.

| State | What is shown |
|---|---|
| Run and walk, javelin kit | Javelin in the right hand, two spares in the shield hand (40f48b3, 2bb3433) |
| Run and walk, sword kit | Sword drawn, no javelins (the same commits) |
| Idle, both kits | Loop A on guard, loop B relaxed (673d2b1) |
| Throw | The javelin leaves the hand at phase 20; from there the game draws its own javelin in flight |
| Sword attacks | A thrust, then two swings, rebuilt with whole-body motion (e4f62b8); attack a building uses the thrust |
| Deaths, all three | Backward with the arrow (javelin kit), backward and forward (sword kit), the gear falling free (9f69b48) |
| Dig and fill, ladder climb, fall from a ladder | Still the stock Skirmisher: coming next from `art/shared_motions/` |

How to make each state play (from `art/hoplite/CARRIER_SKIRMISHER.md`):

| State | How to see it |
|---|---|
| Kits | A Skirmisher holds a javelin until he throws it. For the next 10 seconds (counted only outside melee) he shows the sword kit, then the javelin kit again. |
| Run | Any ordinary move order: the Skirmisher runs. |
| Walk | Patrol orders; the walk is not used for ordinary moves. |
| Idle | Stop them. With enemies near and no throw possible, some play loop A and some loop B; with none near, loop B. |
| Throw | Order an attack on an enemy in range while they hold a javelin; moving Skirmishers also stop to throw at enemies close by. |
| Sword attacks | Enemies in contact. |
| Celebrate | Win a fight: it plays the idle's loop A. |
| Deaths | As for the Hoplite: the arrow death for arrows and bolts, the others for melee kills. |

## Fire Siphoner, over the Fire Thrower

Sol's actions (`art/fire_siphoner/Fire_Siphoner_Actions.blend`, commit b99b3ee): every Fire Thrower
frame, 1,256 plus 128 in-betweens.

| State | What is shown |
|---|---|
| Walk (with its in-betweens) | Heavy two-hand carry of the siphon (e3b3254) |
| Idle | One facing, front, as the stock unit: the alert with glances (d66d2ba), joining the standing rest (0487a3a) |
| Aim (the carrier's throw) | Braced two-hand aim, the nozzle level at phase 19, where the stock unit releases its pot (17e1342). The game still throws its own fire pot; the spray is future code |
| Melee, and attack a building (the same frames) | Two-hand club with the siphon (bcd47b6) |
| Deaths, all three | The siphon falls free, a blood pool, the arrow in the arrow death (b99b3ee) |

How to make each state play (from `art/hoplite/CARRIER_FIRE_THROWER.md`):

| State | How to see it |
|---|---|
| Walk | Move them. |
| Idle | Stop them. With enemies near they play the alert; with none near, the rest. |
| Aim | Attack an enemy in range: the aim plays and the fire pot flies at phase 19. |
| Melee | Enemies in contact, or order an attack on a building. |
| Deaths | As for the Hoplite: the arrow death for arrows and bolts, the others for melee kills. |

## Sentinel, over the Archer

Sol's actions (`art/sentinel/Sentinel_Actions.blend`, commit 18cc8da) and cavalry's B3 shot: 1,396
frames plus 256 in-betweens.

| State | What is shown |
|---|---|
| Walk and run (with their in-betweens) | The bow carried low at his side, shield on his back (59bd678, d6f8afe, 153a561) |
| Idle | One facing, front, as the stock unit (023fcea) |
| Standing rest (the stock sit, rest and stand block) | Standing at ease with the bow (18cc8da) |
| Celebrate | Bow raised (d0d004b). The game asks for these frames three slots past where the stock art sits; ours are placed where it asks, one frame per quarter turn (right, front, left, back). Its last three cells are idle slots the game also shows, so they stay the idle |
| Melee, and attack a building (the same frames) | Axe stab and swing with the shield on his arm, rebuilt with whole-body motion (67e997b) |
| Deaths, all three, and the fall from a ladder | The bow falls free, blood, the arrow in the arrow death (1f416f0) |
| Shot: draw, then aim and release level, up or down | Cavalry's B3 redo (369ca61): side-on stance, whole-body draw to the jaw. The arrow leaves at release phase 6 and the game flies its own |
| Ladder climb, dig and fill | Still the stock Archer: coming from `art/shared_motions/` |

How to make each state play (from `art/hoplite/CARRIER_ARCHER.md`):

| State | How to see it |
|---|---|
| Walk and run | Move them: the run is the usual move. The walk shows on the way to dig or fill a moat, and in some moves whose trigger is not identified yet. |
| Idle and rest | Stop them. Left unselected with no enemies near, they settle into the rest. |
| Celebrate | Win a fight. |
| Shot | Attack an enemy in range. The up and down shots play when a close target stands much higher or much lower than the archer. |
| Melee | Enemies in contact, or order an attack on a building. |
| Fall | Remove a ladder while an Archer is on it. |
| Deaths | As for the Hoplite: the arrow death for arrows and bolts, the others for melee kills. |

## Switching it off

Edit `BepInEx\config\ByzantinePreview.cfg` in the game folder
(`C:\Program Files (x86)\Steam\steamapps\common\Stronghold Crusader Definitive Edition`):

- `Enabled = false` under `[General]` turns the whole preview off.
- `Hoplite = false` (or `Vanguard = false`, and so on) under `[Units]` turns off one unit.

Changes take effect the next time the game starts. The file is there from the install onwards.

## Rolling it back

With the game closed, run this one command:

    pwsh -NoProfile -ExecutionPolicy Bypass -File "C:\Users\danjo\source\repos\shcde-byzantine-mod\runtime\preview\rollback.ps1"

This removes the preview completely. It moves the plugin folder
(`BepInEx\plugins\ByzantinePreview`) and its config into `runtime\preview\backups\`, deleting
nothing. It then checks that no other plugin or config changed. To put the preview back, run
`runtime\preview\install.ps1` the same way.

## What to expect

- **No team colour.** Our units look the same whoever owns them. The Hoplite's shield face, where
  team colour will go, is drawn in the plain light grey the renders use for it; the Vanguard's shows
  Sol's placeholder colours.
- **Everything but the picture stays the stock unit's:** speed, stats, sounds, the recruit button,
  portrait and name.
- **Other mods come first.** If another mod has already changed one of these sprites, the preview
  leaves it alone. If we have no frame for a slot, the stock frame shows.

## If something is wrong

`BepInEx\LogOutput.log` in the game folder has the preview's lines, tagged
`Byzantine animation preview`. A working start shows, in this order:

1. `... waiting for the Script Extender; units switched on: Hoplite, Vanguard, ...`
2. `Hoplite: 1142 frames and 128 in-between frames loaded for body_pikeman.` and
   `Vanguard: 2112 frames and 512 in-between frames loaded for body_skirmisher.`
3. `Preview ready: SetBodySprite hook installed after the stock drawing code.`
4. `Map Editor buttons prepared for Hoplite, Vanguard; they show on the editor's troop tabs.`
5. When the first one is drawn: `Hoplite: first preview frame drawn over the Pikeman (...)`, and the
   same for the Vanguard over the Bedouin Skirmisher.
6. In the Map Editor: `Map Editor preview buttons ready on the troop tabs: Hoplite, Vanguard.`, and
   after the first click on a button: `Hoplite button: the editor's Pikeman tool (MAPPER_PEOPLE_PIKEMEN)
   is armed; click the map to place.`

If the buttons fail, a line says so and the preview itself keeps drawing.

An error line says what failed, and the stock sprites stay. Roll back if in doubt; nothing else
depends on the preview.

## For the team

- Plugin: `runtime/preview/` (BepInEx 5 plugin; built against Script Extender 2.10.1).
- Install or reinstall with `runtime/preview/install.ps1`. It builds (warnings fail it), runs the
  offline checks, backs up the earlier install, verifies every file hash, records `installed.json`,
  and never starts the game.
- Refresh the Hoplite from hoplite-actions' committed B3 files with
  `runtime/preview/tools/refresh_hoplite.ps1 -BlenderUser <scratch folder>`, then install again.
- Render another unit's committed actions with
  `runtime/preview/tools/refresh_unit.ps1 -Unit vanguard -BlenderUser <scratch folder>` (its blocks,
  slots and props are in `runtime/preview/tools/unit_<unit>.py`), then install again.
- Sprite images stay local in `runtime/preview/out/` (git-ignored).
