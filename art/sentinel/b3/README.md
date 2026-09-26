# Sentinel shot, B3 (cavalry, night shift 2026-09-26)

A redo of the Sentinel's shot on foot. Sol's first pass (`art/sentinel/`, commit d031905) stays as it
is; this folder only reads `art/sentinel/Sentinel_Actions.blend` and never saves it.

**Look:** the Hoplite's appearance as Sol dressed the Sentinel (`art/outfits/outfit_sentinel.blend`).
Sol's props are reused: the bow, the thick review arrow (34 mm shaft), the hip quiver and the small round
shield on the back. Sol's held shield and hand axe stay hidden. The bowstring is rebuilt every frame
through the nocking point.

**Carrier:** Archer (`art/hoplite/CARRIER_ARCHER.md`), 3 updates per table entry.

| Height | Draw | Aim | Release | Arrow leaves |
|---|---|---|---|---|
| level | 256-319, 8 phases | 320-327, phase 1 | 384-447, 8 phases | release phase 6 |
| up (25 deg) | the same draw | 448-479, 4 phases | 480-543, 8 phases | release phase 6 |
| down (20 deg) | the same draw | 544-575, 4 phases | 576-639, 8 phases | release phase 6 |

**Motion:** the whole body moves.
- The feet are set side-on, left foot toward the target, and stay planted through the shot.
- The hips turn from -64 to -75 deg and the chest from -70 to -98 deg. At full draw the shoulders line
  up with the arrow and the head faces the target.
- Draw 1-2: an arrow from the quiver, the bow held low. Draw 3-4: the nock, bow arm down toward the target,
  arrow pointed at the ground ahead. Draw 5-8: raise, then draw. The bow arm reaches its line first, then
  the string comes back along the arrow to the jaw, left shoulder leading, draw elbow up behind.
- Release 1-5: held at full draw, the back opening a little. Release 6: the loose. The string snaps home,
  the arrow is gone (the game flies its own) and the draw hand flies back past the ear. Release 7:
  follow-through. Release 8: the bow comes down and the hand goes back toward the quiver for the next draw.
- Up and down shots bend the upper body sideways at the waist; the arms keep their line.

**Hands:** one grip on the bow throughout (grip-wrap's B3 power grip mirrored, turned 300 deg in the fist),
so the bow never turns over in the hand. The draw hand closes on the string like on a thin shaft. The arrow
rests on the bow hand (it crosses the bow 5 cm above the grip's centre). Each phase is one sprite frame. Both
arms are solved over the whole sequence at once (dynamic programming) for straight wrists and no elbow pops.

**Checks (`data/shot.json`, all three heights):**

| Check | Result |
|---|---|
| Wrists from straight, bow / draw hand, worst phase | 8.9 / 12.2 deg |
| Elbow moving further than the wrist between phases | bow arm 9.0 cm (draw 2-3, the bow lifted from the low hold), draw arm 1.7 cm |
| Arms or legs short of their targets; feet off their marks | 0 mm |
| Bow crossing the body, shield or quiver | 0 |
| Arrow crossing the body (the fists on what they hold left out) | 0, except draw 5 and 6 (8 and 12 triangle pairs), where it rests on the bow hand's wrist as the bow is raised |
| Draw length | 0.605 m to the jaw |

**Review:** `review/shot_level_sheet.png`, `shot_up_sheet.png`, `shot_down_sheet.png`, with a movie for each
at game timing (`review/shot_<height>_game_timing_40fps.mp4`). The sheets show the three-quarter view and the
game camera at facings 1 and 3.

**Open:**
- The bow is short (Sol's, 0.96 m), so a draw to the jaw bends the string into a deep V.
- Release 8 and draw 1 both keep the hand near the quiver, so repeated shots loop smoothly. The walk and
  idle, not made yet, will need to meet draw 1's side-on stance.

**Tools:** the pose tools in `art/border_rider/br_common.py` (two-bone IK, wrist bend, B3 grip) and the
review tools in `art/horse/` (`horse_common.py`, `sheet.py`, `blender.ps1`).

**Rebuild** from the repository root:

```powershell
pwsh -File art/horse/blender.ps1 art/sentinel/Sentinel_Actions.blend art/sentinel/b3/build_shot.py sen_shot level up down
py -3 art/horse/sheet.py shot_level art/sentinel/b3    # and shot_up, shot_down
```
