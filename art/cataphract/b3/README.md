# Cataphract on the Knight carrier, B3 (cavalry, night shift 2026-09-26)

A quality placeholder of the Cataphract (`DESIGN.md`: heavy melee cavalry, mace, heavy armour, no bow) in
every Knight state, so the unit can be tried in the game. The Knight carrier
(`art/hoplite/CARRIER_KNIGHT.md`) draws even unit indices from family A and odd ones from family B, so the
two families show the author both weapon options: **family A a mace, family B a lance with a pennant**
(the lance variant is still undecided). The files one folder up (`art/cataphract/*`, an earlier mounted
candidate) belong to another agent; nothing here reads or writes them.

**Look:** Sol's Cataphract outfit (`art/outfits/outfit_cataphract.blend`, only read): dark steel lamellar and
a mail gorget; its fitted helmet is hidden under sheffrator's (see Helmet). The horse is the Quaternius horse of `art/horse/`
under the Border Rider's saddle and tack. Family A's mace is the author's ornate mace (neofigurelab's,
`CREDITS.md`), 0.792 m and a little shiny, prepared by cataphract-helper in `art/cataphract/gear/` and
loaded by `build_mace` through `cat_gear.ornate_mace` (`CATAPHRACT_MACE=procedural` builds the old flanged
mace). Its licence keeps the model out of the repository: `cat_gear.strip_models()` before any `.blend`
save (these builders save none). Family B's lance is the Border Rider's spear stretched to 3.3 m.

**Pennant** (author, 2026-09-27: "make the pennant on the cataphract's lance triangular and make it 100% team
colored"; "A little smaller too"): `build_pennant`.
- **Shape:** one tapering triangle of cloth from the shaft to a point, 3/4 of the way up the hoist, rippled a
  little. No swallowtail, no stripes.
- **Size:** 22 % smaller than the swallow-tailed pennant it replaces. Hoist 0.26 to 0.20 m along the shaft,
  fly 0.48 to 0.37 m.
- **Place:** lashed to the shaft just under the blade, its top edge 0.40 m below the lance's point. The old
  pennant hung on the blade itself, which is the top 0.385 m of the stretched spear, with its top edge
  0.16 m below the point.
- **Team colour:** all of it, like the plume (see Helmet). Its material `Cataphract_Pennant_Team` and its
  object carry `team_colour = 1`.
- **Motion:** as before. It stirs about the shaft in the idle and the celebrate (their `swing`) and hangs
  still in the walk and the gallop.

**Barding** (author, 2026-09-27: "hang long over the flanks and the front with a parting on the back side
for the tail and behind"; "It will need basic physics, semi-rigid"). Lamellar in rows of steel plates
(8 cm, 4.6 px at 57.37 px/m) on dark lines, in two parts:
- **The shell** (`build_barding`): 12 mm off the horse's neck, body and haunches, deforming with it. It is
  open under the saddle and behind the hindquarters (behind y 0.56 m, below 1.20 m); level tops are plain.
- **The skirt** (`Skirt`): 12 flat, rigid lamellar panels: 4 down each flank, 4 round the chest. Each hangs by
  its top edge from a line 3.5 cm off the skin round the flanks and the chest, 1.01-1.17 m up. The hems are
  at **0.55 m, about the knees** (front knee 0.48 m, hock 0.54 m), flaring 4 cm, with a leather edge. The
  rows continue the shell's. Neighbouring panels overlap by 3 cm, every other one a little further out.
  Each flank's skirt ends at the side of the hindquarters, level with the root of the tail, so the back is
  **parted**: the tail and the hindquarters are free, with no panel under the tail. Where a panel hangs over
  the skin at rest (the shoulders, the hips), it flares out to clear it (10-14 deg).
- **Physics** (`Skirt.simulate`): semi-rigid. Each panel stays flat and swings on the hinge along its top
  edge, which rides the skin (the nearest skin vertices' bone weights). The swing is the Border Rider's
  slung-spear pendulum (`br_common.simulate_spear`) held to the hinge's axis. A damped spring (3 Hz,
  damping 0.4) pulls the panel toward its hang as the body carries it; gravity and the hinge's acceleration
  make it lag and sway, and it settles. The frequency sits above the gaits' second harmonic (2.5 Hz), so
  the loops do not ring.
- **Collision:** the horse's own skin pushes the panels out. At every sample, the horse's evaluated
  vertices within a panel's reach must lie 1.5 cm behind it. Every vertex behind a flat panel keeps every
  face behind it, so the legs can never pass through. A panel pushed out loses the speed that drove it in.
- **Loops:** a gait's drive is its 32 samples fitted as one periodic curve (`br_common.smooth_cycle`), run
  8 times round; the last cycle is kept, so it joins without a jump (measured: 0.0 deg).
- **Without a simulation:** at a gait's own samples `Stage.show` takes the cached `Stage.gait_physics`.
  Otherwise it hangs the panels still, out past the skin and above the ground, until a state passes
  `props["skirt"]`. `Stage.barding_objects()` lists the shell and the skirt for crossing checks.

**Helmet** (author, 2026-09-27: "give it a point with a team colored horse-hair plume with physics as well";
"The cataphracts face should be covered by the chainmail skirt on the helmet"; then his download: "I downloaded
a thing called medieval mace, helmet and shield, I think these will be good for the Cataphract"). Own props on
the rider's Head bone; Sol's outfit is only read:
- **The helmet** (`build_helmet`, `gear/`): sheffrator's "Medieval mace, shield and helmet." (Sketchfab,
  CC BY 4.0, `CREDITS.md`): a pointed bowl with a finial, a face mask on a brow hinge and a scale aventail.
  It replaces Sol's helmet (hidden by `br.HIDE`, never edited) and the earlier procedural point and mail
  veil. `gear/prepare_helmet.py` keeps its pieces, drops its sculpted horse-tail and bakes a steel colour
  (Sol's helmet's times its occlusion map, it has no colour map); `gear/NOTES.md` has the source and the
  licence handling. The model stays in the git-ignored `gear/_source/`: `strip_models()` before any `.blend`
  save (these builders save none).
- **The fit** (`HELMET`, in the rest pose): 1.05 times the model, tipped 12 deg forward, the mask's eye line
  on the rider's eyes plus 5 cm forward and 3 cm up; the aventail lengthened round the back (to the coat's
  collar, the nape covered) and flared toward its hem. The mask is 9 mm clear of the face at its closest,
  the head 3 mm or more inside everywhere. The head under the helmet wears a dark padded coif (an
  object-level material), so the mask's eye slits read dark.
- **The steel's sheen** (author, 2026-09-27: "All the troops helmets should look metallic, I see we haven't
  got them all with that steel shien"): the helmet's bowl, finial and mask are polished steel, metallic 0.9
  and roughness 0.3, its aventail's scales 0.9 / 0.5 (at 0.3 their rows mirrored the key light as a streak),
  on the materials' nodes (Cycles, the atlas) and in their viewport values (Workbench, the reviews). Cycles
  takes the baked steel at half brightness (`STEEL_TONE`). `SHEEN` and `metal_sheen()` set the other metal,
  with a tone on Cycles' base colour where it is needed: the lance's blade and the tack's irons 0.9 / 0.3;
  the barding's plates 0.6 / 0.45 at 0.65; Sol's lamellar plates overridden in our scene to 0.6 / 0.45 at 0.5
  (his file is never saved); his mail keeps its own values. The reviews render with Workbench's specular on
  (`hc.setup_render` wrapped). Workbench draws metal darker than Cycles does: `review/cat_helmet_sheen.png`
  shows both.
- **Blown pixels** (250 or more) at 57.37 px/m, in Cycles under the sprite rig's light, both families at walk
  sample 0 and gallop sample 8, facings 1, 3, 5, 7:

  | Part | Blown pixels | Largest patch | Before |
  |---|---|---|---|
  | Helmet | 39 of 4,751 | 4 px | 119 over the walk's four facings alone, at full brightness |
  | Rider's lamellar plates | 5 of 5,605 | 2 px | 176, patches of up to 15 px (Sol's values) |
  | Barding | 6 of 43,073 | 3 px | patches of up to 62 px at 0.8 / 0.35 |
  | Lance | 0 of 1,759 | | |
- **The plume** (`Plume`): one tuft of horse-hair from the finial, spreading toward its end, in two lengths
  (15 + 17 cm). Each length is the same pendulum (a ball joint, not hinged) hanging from the end of the one
  above. The upper length is sprung from the socket (2.2 Hz), the lower is loose (1.0 Hz), both damped at
  0.6 against spring and gravity together. Each length's hang is partly carried by the head, the rest
  plumb. Points along each length stay outside the helmet: its shape is a solid of revolution about the
  helmet's own (tipped) axis, measured from its mesh, plus 3 cm. Loops as the barding's.
- **Checks** (`Stage.helmet_crossings`, every state): the helmet against the weapon, the hands and the head
  under it; the plume against the rider, the helmet and the weapon (the finial's surface within 3 cm of the
  plume's root left out); the aventail against the coat, the plates, the body, the arms and the gorget
  (pressing, reported).
- **Team colour:** see `runtime/preview/HOPLITE_TEAM_COLOUR.md`. The game's shader multiplies the sprite by
  (1 - m) + m x team, where m is the mask's red x 0.76.
  - The plume's material `Cataphract_Plume_Team` and the pennant's `Cataphract_Pennant_Team`, and both objects,
    carry the custom property `team_colour = 1`; `Stage.team_objects()` lists them.
  - `Stage.team_colour(None)` renders them neutral (albedo 0.67, the Hoplite's cloth). That is the atlas's
    colour pass.
  - `Stage.team_colour(rgb)` renders them as the game would tint them (`team_tint`). The Stage starts in the
    game's palette 1 (red), which the reviews show.
  - **The atlas step must keep them:** render them neutral, write their pixels into the mask's red (255, then
    x 0.76 as the Hoplite's), and pack with `--preserve-team-colour --team-mask-strength 0.76`. Today's
    atlases zero the team mask (`render_unit_sprites.py` writes alpha-only masks), and the Stage starts in the
    red review colour, so both would show red for every owner.

**Seat and hands:** the Border Rider's calibrated seat, stirrups and chest bounce
(`art/border_rider/data/mounted.json`, imported read only). The fists ride 80 % of the chest's bounce. Reins
in the left fist over the pommel, thumb up. One solve for all states (`cat_common.calibrate`, stored in
`data/ride.json`) picks each fist's turn, the weapon's slant and each elbow's swivel: first clear of the rider,
horse and caparison at rest and at both ends of the bounce, and of the skirt's panels at every sample of both
gaits as they swing (`Stage.weapon_skirt_hits`), then the straightest wrist.

## 1. Walk and gallop

| State | Knight slots (A / B) | Horse | Timing |
|---|---|---|---|
| walk | 0-127 / 720-847, 16 phases + 16 x | `Horse_Walk` | one phase per movement step, 0.8 s cycle |
| gallop (the Knight's ordinary move) | 128-255 / 848-975, 16 + 16 x | `Horse_Canter`, as `art/horse/README.md` proposes | the same |

Family A carries the mace at the right hip, head up and forward; family B holds the lance upright, its tip
9 deg forward and 4 deg in toward the horse, its butt beside the right foot (within 5 cm of it fore
and aft, 13 cm outside it).

**Checks (`data/ride.json`):**

| Check | Walk | Gallop |
|---|---|---|
| Wrists from straight, rein / mace hand (A) | 4.1 / 2.7 deg | 4.6 / 2.6 deg |
| Wrists from straight, rein / lance hand (B) | 4.1 / 4.3 deg | 4.6 / 3.9 deg |
| Arms short of their targets; feet off the treads | 0 mm | 0 mm |
| Weapon crossing the horse or barding (A; B) | 0; 0 | 0; 0 (was 14: the lance's butt and the right shoulder's panel) |
| Weapon crossing the rider (fist left out) or the helmet; hands through the helmet; the head through it | 0; 0; 0 | 0; 0; 0 |
| Horse legs through the skirt, every sample (triangle pairs) | 0 in 32 of 32 | 0 in 32 of 32 |
| The panels: largest swing from their hang; largest step between samples; the loop's join | 18 deg; 6.5 deg; 0.0 deg | 58 deg; 12.7 deg; 0.0 deg |
| The plume: largest swing from its hang; step; join; through the rider, the helmet or the weapon | 20 deg; 3.8 deg; 0.0 deg; 0 | 26 deg; 8.0 deg; 0.0 deg; 0 |
| Horse skin under the shell (haunch, chest) through the panels' top edges | up to 82 | up to 80 |
| The aventail pressing the coat and the shoulders (triangle pairs) | 16 | 24 |
| Rider's legs pressing the barrel / the shell / the skirt (triangle pairs) | 318 / 270 / 472 | 320 / 278 / 477 |

The rider's legs press the barrel as in the Border Rider's ride. His feet hang over the skirt's upper edge
and press into it, as a rider's legs press on barding. The skin under the shell that reaches the panels' top
edges has the shell over it, so no bare skin shows. In the gallop the right shoulder's panel, pushed out by
the right foreleg, swung into the butt of family B's lance (14 triangle pairs). The calibration now checks
the weapon against the panels swinging through both gaits. That moved the lance's butt back about 11 cm:
its tip leans 9 deg forward (was 3 deg), and the lance hand's wrist is straighter (4.3 / 3.9 deg, was
8.2 / 8.3). Family A's calibration is unchanged.

**Review:**
- `review/cat_walk_sheet.png` and `review/cat_gallop_sheet.png`: families A and B, phases and x frames, the
  three-quarter view and the game camera at facings 1 and 3.
- Each has a movie at game timing, `review/cat_<gait>_game_timing_40fps.mp4`: family A's cycle three times,
  then family B's.
- `review/cat_barding_compare.png`: the walk's phase 0 before (the short caparison) and after, side by side,
  including the game camera from behind (facing 7). It predates sheffrator's helmet.
- `review/cat_helmet_compare.png`: the earlier helmet (Sol's, the point, the plume and the mail veil) against
  sheffrator's face-mask helmet, family A, walk samples 0 and 16, close up and at game scale (before the
  steel's sheen).
- `review/cat_helmet_look.png`: sheffrator's helmet with the plume (family A) and the lance's pennon (family
  B), close up and at game scale (before the steel's sheen).
- `review/cat_helmet_sheen.png`: the helmet's polished steel in Cycles under the sprite rig's light (as the
  atlas renders it) and in Workbench with specular (as the reviews show it), close up and at game scale.

All four states (walk, gallop, idle, celebrate) are rendered with the barding's panels and their physics,
sheffrator's helmet with the team plume on its finial, the triangular team pennon, the ornate mace and the
lance's new carry (2026-09-27, for the in-game atlas). `CAT_GAITS=walk` renders only the walk; both gaits
are always checked. The aventail is rigid on the head, so where the head turns or tips back it presses the
coat and the shoulders; that is counted, like the legs pressing the barrel.

## 2. Idle

| Family | Knight slots | Phases | Table (delay 5, 6 updates per entry) |
|---|---|---|---|
| A | 384-479 | 1-12 | 1, 1-12, 12-1, 1, 1-12, 1, 1-12, 1, 1-12, 12-1, 1, 1-12, 1-12 (15.2 s) |
| B | 1104-1207 | 1-12, and 13 = the celebrate's first frame (item 3) | 1-13 and 1-12 runs, forward only |

One 12-phase cycle; every motion is a smooth wave over it, so 12 to 1 is an ordinary step and the loop
reads the same played backwards. The horse stands and sways its head, with a swish of the tail (the
source `Idle`, frames 0-30 and back). The rider keeps the walk's hold, breathes (the chest 1.2 deg either
way), looks up to 10 deg to either side; the pennant stirs 12 deg about the lance.

**Checks (`data/idle.json`):** wrists rein / mace 1.5 / 1.6 deg (A), rein / lance 1.5 / 2.9 deg (B); arms
short and feet off the treads 0 mm; weapon crossings with the horse, the barding, the rider and the helmet 0;
hands and head through the helmet 0; the plume 0; the aventail presses the coat and the shoulders (15 triangle
pairs). Largest bone turn between phases: rider 5.0 deg (12 to 1: 5.0), horse 36.6 deg at the tail's tip
(12 to 1: 0.4). The skirt's panels and the plume hang still (the horse stands).

**Review:** `review/cat_idle_sheet.png`; `review/cat_idle_game_timing_40fps.mp4` plays family A's table once,
then family B's loop four times (its own table, with phase 13, comes with the celebrate).

## 3. Celebrate

| Family | Authored slots (requested one late) | Phases | Table (delay 4, 5 updates per entry) |
|---|---|---|---|
| A | 480-575 (481-576) | 13-24 | 13-22, 21-16, 23, 24, twice (4.5 s) |
| B | 1200-1295 (1201-1296) | 13-24; 13 is also the odd idle's last frame | the same |

Straight on from idle phase 12. 13-15: the rider raises the weapon from the walk's hold, leaning back,
turning to it, head up. 16-22: he shakes it overhead: family A waves the mace out and in above the right
shoulder; family B pumps the lance up and down, and the pennant flies. The table plays the shake forward and
back. 23-24: he brings the weapon down; 24 is close to the hold again. The horse lifts its head with the raise
and tosses it through the shake. Those poses come from the source `Attack_Headbutt`'s high-headed frames 21-23,
blended in from the idle's standing pose.

How it is built:
- The raised poses are solved keys. The wrist is kept as straight as it can be, with the hand's turn on the
  forearm within 40 deg of the hold's, so the wrist never corkscrews. The shake's keys keep the elbow within
  15 deg of the centre key's.
- On the way up and down, the wrist and the elbow follow their own paths.
- The mace swings up with the forearm (the wrist cocks back, up to 24 deg, as a raised weapon does). The lance
  stays upright.

**Checks (`data/celebrate.json`):**

| Check | A | B |
|---|---|---|
| Wrist, weapon hand, worst phase | 23.9 deg (the mace held aloft) | 15.7 deg (the lance pumped up) |
| Wrist, rein hand | 5.3 deg | 1.8 deg |
| Largest rider bone turn between phases the table plays | 41.5 deg (16 to 23) | 30.3 deg (24 to idle 1) |
| 12 to 13 / 24 to 13 / 24 to idle 1 (rider) | 24.0 / 14.5 / 36.7 deg | 19.7 / 10.9 / 30.3 deg (13 to idle 1: 19.6) |
| Largest horse bone turn | 18.9 deg (the tail's tip) | the same |
| Weapon crossing the rider, horse or caparison; arms short | 0; 0 mm | 0; 0 mm |
| Weapon or hands through the helmet; the plume | 0; 0 | 0; 0 |
| The head through the helmet (triangle pairs) | 0 | 10, at phases 17 and 21 (the lance at the top, the head tipped back) |
| The aventail pressing the coat and the shoulders, worst phase | 92 (the head tipped back) | 82 |

**Review:** `review/cat_celebrate_sheet.png` and `review/cat_celebrate_game_timing_40fps.mp4`:
- family A: idle 9-12, the celebrate table, idle 1-4;
- family B: its idle run 1-13 and 1-12, the celebrate table, idle 1-4.

**Tools:** the pose tools in `art/border_rider/br_common.py` and `build_mounted.py` and the review tools in
`art/horse/` (`horse_common.py`, `sheet.py`, `blender.ps1`), all imported read only. `CAT_NORENDER=1` runs a
builder's checks alone.

**Rebuild** from the repository root (the ride first: it stores the calibration the other states use):

```powershell
pwsh -File art/horse/blender.ps1 art/outfits/outfit_cataphract.blend art/cataphract/b3/cat_ride.py cat_ride
py -3 art/horse/sheet.py cat_walk art/cataphract/b3      # and cat_gallop
pwsh -File art/horse/blender.ps1 art/outfits/outfit_cataphract.blend art/cataphract/b3/cat_idle.py cat_idle
py -3 art/horse/sheet.py cat_idle art/cataphract/b3
pwsh -File art/horse/blender.ps1 art/outfits/outfit_cataphract.blend art/cataphract/b3/cat_celebrate.py cat_celebrate
py -3 art/horse/sheet.py cat_celebrate art/cataphract/b3
```
