# Sentinel gear: the author's recurve bow and arrow

The author (2026-09-27): "I found a perfect recurve bow and arrow model" / "It's in downloads for the archer".
The bow and arrow (the CGTrader "Recurve Bow" by formidabelt, CGTrader Royalty Free License, No AI) are prepared in
the shared, git-ignored [`art/shared_gear/recurve_bow/`](../../shared_gear/recurve_bow/README.md). That covers
the source, the licence handling, the preparation, the frames and the measurements. The Sentinel carries its
**"foot"** variant:

- 1.20 m tip to tip;
- a 31 mm round grip;
- strung by us over its recurves (brace 0.12 m);
- its arrow at 0.73 m, sized to the B3 shot's draw.

The credit is in [`CREDITS.md`](../../../CREDITS.md).

## The switch: `sentinel_gear.py`

- `GEAR["source"]` is `"model"` by default.
  - `SENTINEL_GEAR=procedural` in the environment keeps Sol's props for a whole run.
  - `SENTINEL_QUIVER=procedural` keeps Sol's quiver stubs with the model's bow.
- `use_bow(obj)`, `use_arrow(obj)` and `use_quiver(obj)` swap the model onto Sol's Sentinel props.
  - `BOW_FRAME` maps bow space into Sol's bow mesh frame: grip at (0, -0.10, 0), string on +Y.
  - `ARROW_FRAME` maps arrow space into Sol's arrow mesh frame: nock at (0, 0, -0.09).
  - The quiver gets three of the model's arrows, nock up, where Sol's three wooden stubs stood.
- `string_nocks()`, `brace()` and `string_path(nock)` are the foot bow's string, in bow space. That is the B3 shot's
  bow frame.
- `strip_models()` and `check_stripped()` come before any save. A missing prepared file stops the build with a
  message; it never falls back silently.
- Sol's other Sentinel bow objects in `Sentinel_Actions.blend` use the same bow mesh frame:
  - the carry, low carry, celebrate, rest and deaths bows;
  - their strings, which are Sol's meshes with a shape key and need `string_path` or `rest_string` instead.
  - Sol's own low carry (`core_common.attach_low_carry_bow`) puts the mesh's origin, not the grip, in the palm,
    10 cm from the grip. Check the fist on the grip there.

## Look check, 2026-09-27 (level shot, fd99727)

- `b3/review/shot_level_sheet.png` and `shot_level_game_timing_40fps.mp4` are the level shot with the recurve bow.
- `b3/review/shot_level_bow_old_new.png` sets full draw with Sol's bow beside full draw with the new bow, with
  close-ups of the bow and both hands.
- The shot's motion is unchanged: the same grip search result, the same wrists (bow hand 8.9, draw hand
  12.2 degrees at worst), nothing short.
  - The draw hand keeps the path set by Sol's 0.21 m brace. At the nock (draw 4) the new string, braced at 0.12 m,
    is taken up 9 cm to the hand.
  - The model's string at its own brace is out of the draw hand's reach there (54 mm short).
- **The fist closes on the handle.** The enclosure gate, at full draw, measured on the leather's outer face:
  - palm 0.9 mm off;
  - fingers at most 1.9 mm in;
  - wrapped 260 degrees;
  - knuckle row 2.2 degrees.
  - It fails on one criterion: the ring finger is 3.9 mm off the leather, and 3 mm is allowed.
  - No round size passes both that and the index finger's 2 mm overlap limit, so the looseness is in the shared
    B3 left fist, not in the bow.
  - With Sol's 52 mm grip, the palm was 7.2 mm and the fingers up to 9.8 mm inside it.
- **The string reaches the draw hand at full draw:** its nocking point is the draw fist's grip centre, and it ends
  on the model's nocks.
- **The arrow sits on the rest:** it lies on top of the bow fist, on the archer's left of the riser (as for a
  Mediterranean loose).
  - The shaft is 0.5 mm above the fist and 1.0-1.3 mm off the riser in every nocked phase, crossing neither.
  - Sol's review arrow ran through his grip (100 triangle pairs with the bow).
- **Crossings**, worst phase, before and now (the fists on what they hold left out):
  - bow/body 0 and 0;
  - arrow/body 12 and 0;
  - arrow/bow 100 and 0;
  - string/body 92 and 50.
  - At full draw (draw 5-8, release 5) the string's lower half passes through the bow arm's shoulder, 0.25-0.49 m
    from the grip.
  - Just after the loose (release 6-7), the braced string passes through the bow arm's padded sleeve, 12-15 cm
    below the grip.
  - At the anchor it clips the helmet's rim beside the draw fist.
  - Sol's bow did all of this too: it comes from the pose.
- **Quiver/body:** 94-131 pairs, the same with the new arrows as with Sol's stubs. Sol's quiver case sits into the
  hip.
- **At game scale** the recurve reads. The true-size arrow (7.5 mm, under half a pixel at 57.37 px/m) is a faint
  line; the lead accepts it as a real arrow's size.

### The flying arrow

The tracker's projectile item ("TODO (arrow, needs a remap)") is not done here.

- The arrow in flight is the shared projectile, `body_missile` / `body_missile_2`
  ([`art/hoplite/CARRIER_ARCHER.md`](../../hoplite/CARRIER_ARCHER.md)). A Sentinel's own arrow in flight needs that
  remap.
- This arrow would serve as its shape: the same length, head and fletching as the arrow in his hand.
- At game scale its shaft is under half a pixel, so a projectile render would need the shaft thickened to about
  a pixel (about 17 mm). The stock projectile's pixel size was not measured.

## Commands

From the repository root, one Blender process at a time (`run_blender.ps1`: headless Blender 4.4, `-t 2`,
`--factory-startup`, BelowNormal priority, a timeout; logs in `art/sentinel/_scratch/gear_logs/`). The bow is
prepared as in `art/shared_gear/recurve_bow/README.md`.

```powershell
pwsh -File art/sentinel/gear/run_blender.ps1 -Blend art/sentinel/Sentinel_Actions.blend -Script art/sentinel/b3/build_shot.py -Tag shot_level -ScriptArgs "level,still"
py -3 art/horse/sheet.py shot_level art/sentinel/b3
$env:SENTINEL_GEAR='procedural'; pwsh -File art/sentinel/gear/run_blender.ps1 -Blend art/sentinel/Sentinel_Actions.blend -Script art/sentinel/b3/build_shot.py -Tag shot_old_still -ScriptArgs "level,norender,still"; Remove-Item Env:SENTINEL_GEAR
py -3 art/sentinel/b3/compare_bow.py
```
