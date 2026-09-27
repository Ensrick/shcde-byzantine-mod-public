# Sentinel gear: the author's recurve bow and arrow

The author (2026-09-27): "I found a perfect recurve bow and arrow model" / "It's in downloads for the archer".
The archer is the Sentinel (DESIGN.md). The credit is in [`CREDITS.md`](../../../CREDITS.md) at the repository root.

## Source

| | |
|---|---|
| Model | "Recurve Bow" by formidabelt, https://www.cgtrader.com/free-3d-models/sports/equipment/recurve-bow-d66eac16-4ffd-4aca-99a7-6038b553f9bc |
| Designer | https://www.cgtrader.com/designers/formidabelt |
| Licence | CGTrader Royalty Free License, No AI variant |
| Downloaded file | `Bow.blend`, saved by Blender 2.92, 3,190,424 bytes, SHA-256 `290a2f89c37b96e67b160672da0d06690dea1f093e3c239d2a7f482703cf3f9a` |
| What it holds | one bow mesh (8,582 faces: riser and limbs, a leather grip, two cord bindings and a bowstring) and one arrow (137 faces); 8,719 faces in all, as the page says |

The bow's armature was deleted before upload: two empty Armature modifiers and the vertex groups of a
whole character rig (`Handle`, `Limb1-5`, `BowString.001` among them) are left over.

### Licence handling

- We may use the model inside our end product (renders and sprites). We may not pass the model on, and the
  No AI variant forbids training AI models on it. Rendering it breaks neither rule.
- The download and everything built from its meshes stay out of git:
  - `gear/_source/` (git-ignored) holds the copy taken from Downloads; the original is untouched;
  - `gear/_source/prepared/recurve_bow.blend` and `.json` hold the framed meshes and their measurements.
- Only renders of the model are committed.
- `sentinel_gear.strip_models()` puts every prop back on the mesh it was saved with and removes the model's
  meshes and materials. Any script that saves a Sentinel `.blend` after swapping the model in must call it first,
  then `check_stripped()`. `b3/build_shot.py` never saves.
  - Test, 2026-09-27: four props were swapped in (bow, arrow, quiver, low-carry bow: 11 model blocks), stripped,
    saved to a scratch copy and reopened. No model mesh, material or image was left.

## Preparing the model: `prepare_bow.py`

Run once after a fresh download. It writes `_source/prepared/recurve_bow.blend` (three meshes) and
`recurve_bow.json`.

### The bow

- **Native size:** 1.428 m tip to tip; its string 1.407 m nock to nock; the leather grip 99 mm long,
  37 mm wide, 41 mm deep; the riser 29 mm wide.
- **Scale:** ×0.8404, to **1.20 m tip to tip**. That is the middle of the Byzantine bow's 1.17-1.25 m in
  [`art/GEAR_AND_OUTFITS.md`](../../GEAR_AND_OUTFITS.md) (LT 6.2, 6.22; ST 39.4; PM I.4). Sol's bow was 0.96 m.
- **Frame:** as Sol's bow mesh (`build_sentinel.bow_mesh`), so the model drops into any Sentinel bow object.
  - The grip's centre is at (0, -0.10, 0): the centre of the leather's section at the bow's middle.
  - +Z runs along the grip to the upper limb.
  - The string is on +Y, and the string plane is x = 0.
  - `b3/build_shot.py`'s `SOL_BOW` frame therefore holds for both bows: the same grip point and axis, and the
    same string plane.
- **Grip:** the leather is made round, **31 mm** across, and straight on the grip's axis over the fist's
  width (|z| up to 34 mm). It fades back to the model's section at the leather's ends (42 mm).
  - The model's grip is a slightly curved 30.5 × 33.3 mm oval, its centre line up to 2.0 mm off the axis.
  - The largest point move is 2.4 mm.
  - 31 mm is the size on which the B3 power grip closes (the Varangian's axe haft,
    [`art/varangian/gear/NOTES.md`](../../varangian/gear/NOTES.md)).
  - The wooden riser inside the leather follows the section's centre, so it stays inside.
- **Bowstring:** the model's own string is left out.
  - It is a 1 mm square tube, straight from nock to nock. Both recurves stand 28 mm past its line, so it passes
    through the limbs.
  - Its rig is gone, so nothing bends it to a nocking point.
  - Our string (`br_common`'s 9 mm, oversized for the sprite) runs from the model's own string nocks, 9 mm in
    from the limb tips (0.591 m from the grip's centre).
  - `sentinel_gear.string_path()` keeps the string on the string side of both limbs, as a taut string would
    lie. It is the upper convex hull of the nocks, the nocking point, and the limbs' bellies raised by the
    string's radius.
    - Braced, it lies on the two recurves and runs straight between them. The **brace is 0.12 m** from the grip's
      centre (0.105 m from the grip's face).
    - Once drawn, it lifts off the recurves and runs straight to the tips.
- **Materials:** flat colours sampled from the model's own look.
  - Its node materials are procedural wood, cord and feather, plus leather whose texture files are not in the
    download. The Workbench sprite renderer cannot show them.
  - `sample_colours.py` renders the model in Cycles under its own light and takes each material's median sRGB
    colour:
    - wood (0.757, 0.459, 0.298);
    - grip leather (0.157, 0.157, 0.157), the measured (0.161, 0.149, 0.161) without the magenta cast of the
      missing texture;
    - cord bindings (0.804, 0.706, 0.682).

### The arrow

- **Native size:** 0.71 m. The nock to the head's base is 0.63 m; the shaft is 7.2 mm.
- **Sized to the draw:** ×1.032, to **0.73 m**. That puts the head's base 0.65 m from the nock and makes the shaft
  7.5 mm.
  - The B3 shot draws 0.605 m to where the arrow crosses the bow, and up to 0.62 m in release 5's creep.
  - The riser's back is 19 mm in front of the crossing.
  - At its own 0.63 m, the model's head ran into the riser in release 5 (28 triangle pairs).
- **Frame:** as Sol's arrow: the nock (4 mm inside the end) at (0, 0, -0.09), +Z to the head, and the cock
  feather along +X.
- **Parts:** a 79 mm bodkin head, 11 mm across, and a metal nock cap. The fletching is 26-103 mm from the end
  and 39 mm across, with leather bindings at either end of it.
- **Colours** (`sample_colours.py`):
  - shaft (0.894, 0.561, 0.392);
  - bindings (0.302, 0.122, 0.090);
  - metal (0.416, 0.416, 0.416);
  - fletching (0.510, 0.322, 0.212).
- **Quiver arrows:** a second mesh keeps only the arrow's top 0.26 m. Three of them stand in Sol's hip quiver
  where his wooden stubs stood, nock up, their ends 1 cm above the stubs' tops, fanned a little.

## Using them: the switch

- `sentinel_gear.GEAR["source"]` is `"model"` by default.
  - `SENTINEL_GEAR=procedural` in the environment keeps Sol's props for a whole run.
  - `SENTINEL_QUIVER=procedural` keeps Sol's quiver stubs with the model's bow.
  - A missing prepared file stops the build with a message; it never falls back silently.
- `use_model(obj, "bow" | "arrow")` and `use_quiver(obj)` swap the model onto an existing prop; `strip_models()`
  swaps it back.
- `string_path(nock)` and `rest_y()` give the model's string at any nocking point, and at rest.
- **Only the level shot shows the new bow so far** (`b3/build_shot.py`). Every other Sentinel state still has Sol's
  bow: walk, run, the idles, standing rest, celebrate, deaths, dig and ladder, and the up and down shots. They
  are re-rendered only after the author approves this look check.
  - Those states' bow objects use Sol's mesh frame, so `use_model` drops the model into them.
  - Their strings are Sol's meshes with a shape key. They need `string_path`, or a rest string built from
    `rest_y()`, in its place.
  - Sol's own low carry (`core_common.attach_low_carry_bow`) puts the mesh's origin, not the grip, in the palm:
    10 cm from the grip. Check the fist on the grip there before re-rendering.

## Look check, 2026-09-27 (level shot only)

- `b3/review/shot_level_sheet.png` and `shot_level_game_timing_40fps.mp4` are the level shot re-rendered with the
  recurve bow.
- `b3/review/shot_level_bow_old_new.png` sets full draw with Sol's bow beside full draw with the new bow: the
  sheet's three views, the bow, the bow hand from both sides and the draw hand.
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
  - The gate still fails on one criterion: the ring finger is 3.9 mm off the leather, and 3 mm is allowed.
  - No round size passes both that and the index finger's 2 mm overlap limit, so the looseness is in the shared
    B3 left fist, not in the bow.
  - Before, with Sol's 52 mm grip, the palm was 7.2 mm and the fingers up to 9.8 mm inside it.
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
  - **The string still crosses the body.** At full draw (draw 5-8, release 5) its lower half passes through the bow
    arm's shoulder, 0.25-0.49 m from the grip. Just after the loose (release 6-7), the braced string passes
    through the bow arm's padded sleeve 12-15 cm below the grip. At the anchor it clips the helmet's rim beside
    the draw fist.
  - Sol's bow did all of this too. It comes from the pose (anchor, cant, the bow arm), which this pass did not
    change.
- **Quiver/body:** 94-131 pairs, the same with the new arrows as with Sol's stubs. Sol's quiver case sits into the
  hip.
- **At game scale:** the recurve reads. The true-size arrow (7.5 mm, under half a pixel at 57.37 px/m) is a faint
  line, where Sol's 34 mm review arrow was a clear one. The quiver arrows read as fletched ends at 120 px/m and as
  a small dark cluster at game scale.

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
`--factory-startup`, BelowNormal priority, a timeout; logs in `art/sentinel/_scratch/gear_logs/`).

```powershell
pwsh -File art/sentinel/gear/run_blender.ps1 -Blend art/sentinel/gear/_source/Bow.blend -Script art/sentinel/gear/sample_colours.py -Tag sample_colours
pwsh -File art/sentinel/gear/run_blender.ps1 -Blend art/sentinel/gear/_source/Bow.blend -Script art/sentinel/gear/prepare_bow.py -Tag prepare_bow
pwsh -File art/sentinel/gear/run_blender.ps1 -Blend art/sentinel/Sentinel_Actions.blend -Script art/sentinel/b3/build_shot.py -Tag shot_level -ScriptArgs "level,still"
py -3 art/horse/sheet.py shot_level art/sentinel/b3
$env:SENTINEL_GEAR='procedural'; pwsh -File art/sentinel/gear/run_blender.ps1 -Blend art/sentinel/Sentinel_Actions.blend -Script art/sentinel/b3/build_shot.py -Tag shot_old_still -ScriptArgs "level,norender,still"; Remove-Item Env:SENTINEL_GEAR
py -3 art/sentinel/b3/compare_bow.py
```
