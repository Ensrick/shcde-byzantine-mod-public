# Sentinel shot, B3 (cavalry, night shift 2026-09-26)

A redo of the Sentinel's shot on foot. Sol's first pass (`art/sentinel/`, commit d031905) stays as it
is; this folder only reads `art/sentinel/Sentinel_Actions.blend` and never saves it.

**Look:** the Hoplite's appearance as Sol dressed the Sentinel (`art/outfits/outfit_sentinel.blend`), the
helmet rendered as steel. Sol's hip quiver and the small round shield on the back are reused; his held
shield and hand axe stay hidden. The bowstring is rebuilt every frame through the nocking point.

**Bow (2026-09-27):** all three shots use the author's recurve bow and its arrow, the CGTrader "Recurve Bow"
by formidabelt. `Sentinel` puts the whole kit on with `sentinel_gear.dress()` (`art/sentinel/gear/NOTES.md`).
- The bow is 1.20 m tip to tip, strung from its own nocks over its recurves (brace 0.12 m).
- The arrow is 0.73 m, sized to the draw, and three more stand in the quiver.
- `SENTINEL_GEAR=procedural` renders Sol's props instead (his 0.96 m bow and the thick review arrow, 34 mm
  across) and reproduces the 369ca61 solve exactly.
- Every other state's bow and string saved in `Sentinel_Actions.blend` (carry, low carry, celebrate, rest,
  deaths) is hidden here. The walk builds had saved the low-carry pair visible, and a re-render showed it
  in the bow hand.
- `Sentinel.solve(height, prm)` gives a height's frames and `Sentinel.show(f)` puts one on the scene;
  `main()` renders with them, and the atlas should too (`runtime/preview/tools/unit_sentinel.py`).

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
With the recurve bow the arrow lies on top of the fist on the archer's left of the riser, 0.5 mm above the fist
and 1 mm off the riser, instead of on the bow's centre line.

**Checks (`data/shot.json`, all three heights):**

| Check | Result |
|---|---|
| Wrists from straight, bow / draw hand, worst phase | 8.9 / 12.2 deg |
| Elbow moving further than the wrist between phases | bow arm 9.0 cm (draw 2-3, the bow lifted from the low hold), draw arm 1.7 cm |
| Arms or legs short of their targets; feet off their marks | 0 mm |
| Bow crossing the body, shield or quiver | 0 |
| Arrow crossing the body (the fists on what they hold left out) | 0, except draw 5 and 6 (8 and 12 triangle pairs), where it rests on the bow hand's wrist as the bow is raised |
| Draw length | 0.605 m to the jaw |

**The shots with the recurve bow (2026-09-27, `data/shot.json`):** the same motion and the same numbers as
above, except:

| Check | Result |
|---|---|
| Arrow crossing the body; crossing the bow | 0; 0 at every height (Sol's arrow ran through his grip: 100 pairs) |
| Arrow on the rest | 0.5 mm above the bow fist, 1.0-1.3 mm off the riser, every nocked phase |
| Bow fist on the grip (`art/tools/grip_enclosure.py`, full draw) | palm 0.9 mm off, fingers at most 1.9 mm in, wrapped 260 deg; fails only on the ring finger, 3.9 mm off (3 mm allowed) |
| String crossing the body (the fists left out) | at most 50 pairs level and up, 53 down (Sol's bow: 92): the bow arm's shoulder at full draw, its padded sleeve after the loose, the helmet's rim at the anchor |
| Quiver crossing the body | 131 pairs level and down, 213 up: Sol's case into the hip |

**The string at the shoulder:** at 57.37 px/m the 9 mm string is about half a pixel wide. Draw 6, 7 and 8 in
facings 1, 3 and 7, rendered as they are and with the string flat red (`string_shoulder_check.py`,
`review/shot_level_string_shoulder.png`), show its pass through the shoulder nowhere, so the draw pose is
unchanged.

**Review:** `review/shot_level_sheet.png`, `shot_up_sheet.png`, `shot_down_sheet.png`, with a movie for each
at game timing (`review/shot_<height>_game_timing_40fps.mp4`). The sheets show the three-quarter view and the
game camera at facings 1 and 3. `review/shot_level_bow_old_new.png` sets full draw with Sol's bow beside full
draw with the recurve bow, with close-ups of the bow and both hands. `review/shot_level_string_shoulder.png`
is the string check above.

**Open:**
- With Sol's bow (0.96 m, the fallback), a draw to the jaw bends the string into a deep V.
- The string crosses the bow arm's shoulder at full draw and its sleeve after the loose, with either bow: that
  is the pose (anchor, cant, bow arm). It does not read at game scale.
- The recurve bow's arrow is true to size (7.5 mm), a faint line at game scale.
- Release 8 and draw 1 both keep the hand near the quiver, so repeated shots loop smoothly. The walk and
  idle, not made yet, will need to meet draw 1's side-on stance.

**Tools:** the pose tools in `art/border_rider/br_common.py` (two-bone IK, wrist bend, B3 grip) and the
review tools in `art/horse/` (`horse_common.py`, `sheet.py`, `blender.ps1`).

**Rebuild** from the repository root:

```powershell
pwsh -File art/horse/blender.ps1 art/sentinel/Sentinel_Actions.blend art/sentinel/b3/build_shot.py sen_shot level up down
py -3 art/horse/sheet.py shot_level art/sentinel/b3    # and shot_up, shot_down
```

The recurve bow needs `art/shared_gear/recurve_bow/_source/prepared/` (its README.md). Add `still` for full draw into
`_work/still_<gear>/`; run it once more with `SENTINEL_GEAR=procedural` and `norender`, then
`py -3 art/sentinel/b3/compare_bow.py` for the old/new sheet. The string check: `string_shoulder_check.py` in
Blender, then `py -3 art/sentinel/b3/compose_string_shoulder.py` (`art/sentinel/gear/NOTES.md`, Commands).
