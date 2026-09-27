# Cataphract on the Knight carrier, B3 (cavalry, night shift 2026-09-26)

A quality placeholder of the Cataphract (`DESIGN.md`: heavy melee cavalry, mace, heavy armour, no bow) in
every Knight state, so the unit can be tried in the game. The Knight carrier
(`art/hoplite/CARRIER_KNIGHT.md`) draws even unit indices from family A and odd ones from family B, so the
two families show the author both weapon options: **family A a mace, family B a lance with a pennant**
(the lance variant is still undecided). The files one folder up (`art/cataphract/*`, an earlier mounted
candidate) belong to another agent; nothing here reads or writes them.

**Look:** Sol's Cataphract outfit (`art/outfits/outfit_cataphract.blend`, only read): dark steel lamellar,
the fitted helmet with its mail aventail, a mail gorget. The horse is the Quaternius horse of `art/horse/`
under the Border Rider's saddle and tack. Family A's mace is the gear kit's flanged mace, 20 % larger;
family B's lance is the Border Rider's spear stretched to 3.3 m, with a swallow-tailed pennant in two colours
(no team colour).

**Barding** (author, 2026-09-27: "hang long over the flanks and the front with a parting on the back side
for the tail and behind", with basic, semi-rigid physics). Lamellar in rows of steel plates (8 cm, 4.6 px at
57.37 px/m) on dark lines, in two parts:
- **The shell** (`build_barding`): 12 mm off the horse's neck, body and haunches, deforming with it. It is
  open under the saddle and behind the hindquarters (behind y 0.56 m, below 1.20 m); level tops are plain.
- **The skirt** (`Skirt`): hangs from a top line 3.5 cm off the skin round the flanks and the chest, 1.01-1.17 m
  up. The hem is at **0.55 m, about the knees** (front knee 0.48 m, hock 0.54 m), flaring 4 cm, with a
  leather edge. The rows continue the shell's. Each flank's skirt ends at the side of the hindquarters,
  level with the root of the tail, so the back is **parted**: the tail and the hindquarters are free, with no
  panel under the tail.
- **Movement:** each of the skirt's 63 columns is a chain of 7 stiff links (the lamellar's laced rows). Each
  column's top rides the skin, using the nearest skin vertices' bone weights. In a looping state
  (`Skirt.simulate`), every node is a damped spring (2.5 Hz) toward the column's straight hang, half
  carried by the body and half hanging plumb. The links keep their length, neighbouring columns stay
  together, and the legs push the nodes out. The legs' bones are capsules sized from the horse's mesh.
  The thighs sit under the shell and are far fatter than a capsule, so they push only past each node's
  rest clearance.
- **Without a simulation:** `Stage.show` hangs the skirt still, clear of the legs and above the ground.
  This is what the other states get until they pass `props["skirt"]`. `Stage.barding_objects()` lists the
  shell and the skirt for crossing checks.

**Seat and hands:** the Border Rider's calibrated seat, stirrups and chest bounce
(`art/border_rider/data/mounted.json`, imported read only). The fists ride 80 % of the chest's bounce. Reins
in the left fist over the pommel, thumb up. One solve for all states (`cat_common.calibrate`, stored in
`data/ride.json`) picks each fist's turn, the weapon's slant and each elbow's swivel: first clear of the rider,
horse and caparison at rest and at both ends of the bounce, then the straightest wrist.

## 1. Walk and gallop

| State | Knight slots (A / B) | Horse | Timing |
|---|---|---|---|
| walk | 0-127 / 720-847, 16 phases + 16 x | `Horse_Walk` | one phase per movement step, 0.8 s cycle |
| gallop (the Knight's ordinary move) | 128-255 / 848-975, 16 + 16 x | `Horse_Canter`, as `art/horse/README.md` proposes | the same |

Family A carries the mace at the right hip, head up and forward; family B holds the lance upright, its
butt ahead of the right foot.

**Checks (`data/ride.json`):**

| Check | Walk | Gallop |
|---|---|---|
| Wrists from straight, rein / mace hand (A) | 4.1 / 2.7 deg | 4.6 / 2.6 deg |
| Wrists from straight, rein / lance hand (B) | 4.1 / 8.2 deg | 4.6 / 8.3 deg |
| Arms short of their targets; feet off the treads | 0 mm | 0 mm |
| Weapon crossing the horse or barding; the rider (fist left out) | 0; 0 | 0; 0 |
| Horse legs through the skirt, every sample (triangle pairs) | 0 in 32 of 32 | 0 in 32 of 32 |
| The skirt's largest swing from its hang | 25 deg | 44 deg |
| Horse skin under the shell (haunch, chest) through the skirt's top edge | up to 16 | up to 38 |
| Rider's legs pressing the barrel / the shell / the skirt (triangle pairs) | 318 / 270 / 658 | 320 / 278 / 735 |

The rider's legs press the barrel as in the Border Rider's ride. His feet hang over the skirt's upper edge
and press into it, as a rider's legs press on barding. The skin under the shell that reaches the skirt's
top edge has the shell over it, so no bare skin shows.

**Review:** `review/cat_walk_sheet.png` and `review/cat_gallop_sheet.png` (families A and B, phases and
x frames, three-quarter view and the game camera at facings 1 and 3), each with a movie at game timing
(`review/cat_<gait>_game_timing_40fps.mp4`: family A's cycle three times, then family B's).
`review/cat_barding_compare.png` sets the walk's phase 0 before and after the long barding side by side,
including the game camera from behind (facing 7).

The walk is rendered with the long barding; so far that is the only state re-rendered, as a look check.
The gallop's sheet and movie, the idle's and the celebrate's still show the short caparison until the
author has seen the walk. `CAT_GAITS=walk` renders only the walk; both gaits are always checked.

## 2. Idle

| Family | Knight slots | Phases | Table (delay 5, 6 updates per entry) |
|---|---|---|---|
| A | 384-479 | 1-12 | 1, 1-12, 12-1, 1, 1-12, 1, 1-12, 1, 1-12, 12-1, 1, 1-12, 1-12 (15.2 s) |
| B | 1104-1207 | 1-12, and 13 = the celebrate's first frame (item 3) | 1-13 and 1-12 runs, forward only |

One 12-phase cycle; every motion is a smooth wave over it, so 12 to 1 is an ordinary step and the loop
reads the same played backwards. The horse stands and sways its head, with a swish of the tail (the
source `Idle`, frames 0-30 and back). The rider keeps the walk's hold, breathes (the chest 1.2 deg either
way), looks up to 10 deg to either side; the pennant stirs 12 deg about the lance.

**Checks (`data/idle.json`):** wrists rein / mace 1.5 / 1.6 deg (A), rein / lance 1.5 / 7.5 deg (B); arms
short and feet off the treads 0 mm; weapon crossings 0. Largest bone turn between phases: rider 5.0 deg
(12 to 1: 5.0), horse 36.6 deg at the tail's tip (12 to 1: 0.4).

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
| Wrist, weapon hand, worst phase | 23.9 deg (the mace held aloft) | 24.8 deg (the lance pumped up) |
| Wrist, rein hand | 5.3 deg | 1.8 deg |
| Largest rider bone turn between phases the table plays | 41.5 deg (16 to 23) | 30.2 deg (24 to idle 1) |
| 12 to 13 / 24 to 13 / 24 to idle 1 (rider) | 24.0 / 14.5 / 36.7 deg | 19.8 / 10.6 / 30.2 deg (13 to idle 1: 19.7) |
| Largest horse bone turn | 18.9 deg (the tail's tip) | the same |
| Weapon crossing the rider, horse or caparison; arms short | 0; 0 mm | 0; 0 mm |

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
