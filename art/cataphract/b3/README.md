# Cataphract on the Knight carrier, B3 (cavalry, night shift 2026-09-26)

A quality placeholder of the Cataphract (`DESIGN.md`: heavy melee cavalry, mace, heavy armour, no bow) in
every Knight state, so the unit can be tried in the game. The Knight carrier
(`art/hoplite/CARRIER_KNIGHT.md`) draws even unit indices from family A and odd ones from family B, so the
two families show the author both weapon options: **family A a mace, family B a lance with a pennant**
(the lance variant is still undecided). The files one folder up (`art/cataphract/*`, an earlier mounted
candidate) belong to another agent; nothing here reads or writes them.

**Look:** Sol's Cataphract outfit (`art/outfits/outfit_cataphract.blend`, only read): dark steel lamellar,
the fitted helmet with its mail aventail, a mail gorget. The horse is the Quaternius horse of `art/horse/`
under the Border Rider's saddle and tack, in a placeholder **lamellar caparison**: a shell 12 mm off the
horse's neck, body and haunches that deforms with it, in rows of steel plates (8 cm, 4.6 px at 57.37 px/m)
on dark lines, a leather hem, level tops plain, open under the saddle. Family A's mace is the gear kit's
flanged mace, 20 % larger; family B's lance is the Border Rider's spear stretched to 3.3 m, with a
swallow-tailed pennant in two colours (no team colour).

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
| Weapon crossing the horse or caparison; the rider (fist left out) | 0; 0 | 0; 0 |
| Legs pressing the barrel / the caparison (triangle pairs) | 318 / 291 | 320 / 291 |

The legs press the barrel as in the Border Rider's ride; the caparison lies 12 mm outside it.

**Review:** `review/cat_walk_sheet.png` and `review/cat_gallop_sheet.png` (families A and B, phases and
x frames, three-quarter view and the game camera at facings 1 and 3), each with a movie at game timing
(`review/cat_<gait>_game_timing_40fps.mp4`: family A's cycle three times, then family B's).

**Tools:** the pose tools in `art/border_rider/br_common.py` and `build_mounted.py` and the review tools in
`art/horse/` (`horse_common.py`, `sheet.py`, `blender.ps1`), all imported read only.

**Rebuild** from the repository root:

```powershell
pwsh -File art/horse/blender.ps1 art/outfits/outfit_cataphract.blend art/cataphract/b3/cat_ride.py cat_ride
py -3 art/horse/sheet.py cat_walk art/cataphract/b3      # and cat_gallop
```
