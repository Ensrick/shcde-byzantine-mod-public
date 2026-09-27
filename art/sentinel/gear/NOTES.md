# Sentinel gear: the author's recurve bow, arrows and hand axe, and the helmet's steel

The author (2026-09-27): "I found a perfect recurve bow and arrow model" / "It's in downloads for the archer".
The bow and arrow (the CGTrader "Recurve Bow" by formidabelt, CGTrader Royalty Free License, No AI) are prepared in
the shared, git-ignored [`art/shared_gear/recurve_bow/`](../../shared_gear/recurve_bow/README.md). That covers
the source, the licence handling, the preparation, the frames and the measurements. The Sentinel carries its
**"foot"** variant:

- 1.20 m tip to tip;
- a 31 mm round grip;
- strung by us over its recurves (brace 0.12 m);
- its arrow at 0.73 m, sized to the B3 shot's draw.

His hand axe is iedalton's "Basic Medieval Axe" (below), and his helmet renders as steel. All of it is put on at
render time; `Sentinel_Actions.blend` is never saved with it. The credits are in [`CREDITS.md`](../../../CREDITS.md).

## The switch: `sentinel_gear.py`

- `GEAR["source"]` is `"model"` by default.
  - `SENTINEL_GEAR=procedural` in the environment keeps Sol's props for a whole run.
  - `SENTINEL_QUIVER=procedural` keeps Sol's quiver stubs with the model's bow.
- **`dress()`** puts the whole kit on `Sentinel_Actions.blend`'s props, for a render:
  - every Sentinel bow (the shot's, the carry, the low carry, the celebrate's, the rest's, the deaths') becomes the
    foot bow, and its string the bow's braced string lying on the recurves;
  - the bows Sol's states held on the older B2 palm socket are turned onto the fist (below);
  - the arrow in hand and the death arrow become the model's arrow;
  - the quiver's three wooden stubs become the nock ends of three of the model's arrows;
  - the hand axe becomes iedalton's, and the helmet's iron bowl becomes steel.
  - It is safe to call twice (build_shot's `Sentinel` calls it too): the bows are held once.
- **`dress_stowed(kit)`** does the same for the kit `art/shared_motions/sm_common.py` stows for the dig, the ladder
  and the fall (its copies of the bow, the string and the quiver, and the helmet).
- **`undress()`** comes before any save: every prop goes back on its saved mesh, the held bows' keys and matrices
  and the helmet's slot go back as they were, and the models' meshes and materials leave `bpy.data`
  (`recurve_bow.strip_models`, then `check_stripped`). A missing prepared file stops the build with a message; it
  never falls back silently.
- `use_bow(obj)`, `use_arrow(obj)`, `use_quiver(obj)` and `use_axe(obj)` swap one prop.
  - `BOW_FRAME` maps bow space into Sol's bow mesh frame: grip at (0, -0.10, 0), string on +Y.
  - `ARROW_FRAME` maps arrow space into Sol's arrow mesh frame: nock at (0, 0, -0.09).
- `string_nocks()`, `brace()` and `string_path(nock)` are the foot bow's string, in bow space. That is the B3 shot's
  bow frame.

### The bows on the fist

Sol's walk, run, celebrate and standing rest held the bow on the older B2 palm socket (`b2_common.palm_socket`):
the bow ran 33.6 degrees across the fist the fingers close (the B3 power grip, `grip/power_grip_hand_local_b3.json`,
mirrored), and the low carry hung by its mesh origin, its grip 112 mm from the fist. The recurve bow's black grip
shows that, so `hold_bows()` turns each of these bows the least way that lays its grip along the fist's axis, the
grip's centre in the fist: the bone-parented low carry once, the celebrate's and the rest's path actions key by key.
The idle's carry, the shot and the deaths already held it there.

| State | Grip off the fist, Sol's placement | Now |
|---|---|---|
| walk, run (low carry) | 112 mm, 33.6 deg | 0 |
| celebrate, standing rest | up to 13.0 mm, 33.6 deg | 0 |
| idle, shot, deaths | 0 | 0 |

With Sol's placement the bow ran through the bow arm's padded sleeve in the celebrate (up to 2,069 triangle pairs,
frames 5-12) and the rest (up to 1,956, frames 5-15); held, it crosses neither sleeve. Left: as the celebrate lifts
the bow (frames 3-8) it passes through his body, at most 1,430 pairs in frame 5 (Sol's placement: 840 in frame 4);
the rest's frames 5-7 cross the cuirass and body by at most 87 pairs. These are transitions of the arm's own motion.

### The quiver

The first full re-render showed the quiver's case orange with a dark red mouth: `use_quiver` had given Sol's leather
case and steel rim the arrows' materials. It told the appended arrows' faces apart with a set of the faces taken
before each append, and the first append re-lays the faces' data, so the set matched none of them and every face got
the arrows' material offset. The arrows' material indices now move before they go in, and `use_quiver` asserts that
the case keeps its own. Every state was rendered again after the fix.

## The hand axe: `prepare_axe.py`

"Basic Medieval Axe" by iedalton (https://sketchfab.com/iedalton,
https://sketchfab.com/3d-models/basic-medieval-axe-70cb38e6c10d492896218f0886dcd263), 5,482 faces, licence
[CC BY 4.0](http://creativecommons.org/licenses/by/4.0/). The download (`basic-medieval-axe.zip`) is extracted into
the git-ignored `gear/_source/axe/`, and `prepare_axe.py` writes `gear/_source/prepared/basic_medieval_axe.blend`
(one mesh, `Sentinel_Gear_Hand_Axe_Mesh`) and its sidecar `basic_medieval_axe.json` (key `basic_medieval_axe`; the
release registry knows it as `iedalton_axe`, by its title and author). Neither is committed.

- **Scale:** uniform, ×0.4 to 0.80 m from the butt knob to the head's top, Sol's hand axe's length.
- **Frame:** Sol's hand axe's: the fist's grip point at the origin, 0.14 m above the butt, on the haft's axis; +Z up
  the haft; +X toward the edge.
- **Grip:** the leather wrap made round, 31 mm across (it was 65 x 55 mm at the fist), easing back to the haft's own
  section over 80 mm above the wrap. 31 mm is the round size on which the B3 power grip passes
  `art/tools/grip_enclosure.py` (varangian-gear's finding). The haft above keeps the model's section (62 x 49 mm),
  and so do the butt knob and the head.
- **Head:** from 0.47 to 0.66 m above the grip point, the edge 0.29 m out from the haft's axis and 0.19 m long.
- **Materials:** flat colours, the medians of the download's own albedo textures (wood, steel, leather); the steel
  metallic 0.9, roughness 0.35. Its glint under the atlas's lights was not measured.

**The fist on the grip (`axe_gate.py`):** the right fist passes the enclosure gate in all 12 phases of
`Sentinel_Melee`: palm 0.93 mm off, fingers at most 1.8 mm in (the pinky), wrapped 256 degrees, knuckle row 0
degrees. Sol's 32 mm haft passes too (palm 1.15 mm off). The gate is measured on a clean cylinder of the grip's
radius: the leather itself is a wrap of overlapping turns, which the rounding leaves 14.6-15.8 mm from the axis,
joined by narrow steps facing along the haft. Where such a step is a palm vertex's nearest face, the gate's inside
test takes the step's normal and calls a vertex 4.6 mm outside the grip 4.6 mm inside it: that is the "fail" the
raw leather gives in 8 of the 12 phases (`axe_gate.py raw`).

## The helmet's steel

The author (2026-09-27): "All the troops helmets should look metallic ... that steel shien". `steel_helmet()` gives
the helmet (`Byzantine_Fitted_Helmet`, the Hoplite's look) an object-level material override on its iron bowl's slot
(`helmet_iron`) at render time; Sol's outfit files are not touched. `STEEL`: a flat blue-grey steel, linear base
(0.26, 0.273, 0.291), **metallic 0.9, roughness 0.55**.

- **Roughness 0.55, not the 0.3 asked:** lit as the in-game atlas is (Cycles, `art/hoplite/sprites/sprite_config.json`,
  preset hoplite-b), every roughness below 0.5 blew the bowl's highlight out to pure white at 57.37 px/m
  (`helmet_check.py sweep`).
- **Measured** (`helmet_check.py`, the idle's guard, all 8 facings at 57.37 px/m, the helmet's own visible pixels):
  - Sol's iron (metallic 0.7, roughness 0.48, textured): brightest pixel 178, mean 68-77 of 255;
  - the steel: brightest 228, mean 79-97, and no pixel clipped in any facing.
- `review/helmet_steel_check.png`: before and after, close up (600 px/m) and at game scale, facings 3 and 1.
- The review sheets render in Workbench with its specular highlight on, where the steel shows a small bright glint;
  the atlas renders in Cycles, as measured above.
- varangian-gear's Varangian helmet (cd15251) kept roughness 0.3 and a 4-9 pixel glint that clips.

## Every state, 2026-09-27

Every Sentinel render script calls `dress()` after its own setup: `render_core.py` (walk, run), `render_idle.py`,
`render_standing_rest.py`, `render_celebrate.py`, `render_melee_b3.py` (both axe blows) and `render_deaths.py`, and
`b3/build_shot.py` (the level, up and down shots) through its `Sentinel`. The dig, the ladder and the fall
(`art/shared_motions/`) get it through `sm_common._stow`, which calls `dress_stowed`. All were rendered again with the
kit and the reviews replaced: `review/*_sheet.png` and `*_game_timing_40fps.mp4`, `b3/review/shot_<height>_*`, and
`art/shared_motions/review/{dig,ladder}_sentinel_*` (the ladder's sheet and movie hold the fall).

- **The shots:** all three heights now use the recurve bow. String/body crossings at most 50 pairs (level, up) and
  53 (down); quiver/body 131 (level, down) and 213 (up), Sol's case into the hip. Arrow/body and arrow/bow 0.
- **The deaths:** on Sol's paths the dropped recurve bow comes to rest with its lowest point 2.4 mm below z = 0
  (Sol's own bow rested 6 mm above it), under a sixth of a pixel.
- **The celebrate** keeps carrier-measure's slot fix (phase 12, facing pairs 1-3 at 640-642): that mapping lives in
  `runtime/preview/tools/unit_sentinel.py`'s `frames()`, which none of this changes.

### The string at the shoulder

At full draw (draw 5-8) the string's lower half runs through the bow arm's shoulder (level shot: 2, 47, 50 and 6
pairs). `b3/string_shoulder_check.py` renders draw 6, 7 and 8 at 57.37 px/m in facings 1, 3 and 7, as rendered and
with the string flat red (`b3/review/shot_level_string_shoulder.png`). The 9 mm string is about half a pixel wide and
reads as a faint light line; its pass through the shoulder does not read in any of the nine, so the draw pose is
unchanged.

## For the atlas (`runtime/preview/tools/`)

- `unit_sentinel.py` renders from `Sentinel_Actions.blend` without `dress()`: it needs `sentinel_gear.dress()` once
  after the file opens, before any block, or the blocks before the first shot frame render Sol's props (the shot's
  `bs.Sentinel()` dresses the file on its way).
- Its `ShotSolve` repeats `build_shot.py`'s old solve and string: with the model it misses the arrow's rest (set in
  `Sentinel.solve`) and strings the bow from Sol's `STRING_ENDS`. `Sentinel.solve(height, prm)` returns each height's
  frames and `Sentinel.show(f)` puts one on the scene, the way `build_shot.py`'s `main()` does.
- `render_identity_sprites.py`'s `Gear` index globs `art/*/gear/_source/prepared/*.blend`; the bow's prepared file
  is at `art/shared_gear/recurve_bow/_source/prepared/recurve_bow.blend`.
- The prepared files are git-ignored and on this machine only: the bow's (above) and
  `art/sentinel/gear/_source/prepared/basic_medieval_axe.blend` with their `.json` sidecars.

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
prepared as in `art/shared_gear/recurve_bow/README.md`; the axe once after a fresh download:

```powershell
pwsh -File art/sentinel/gear/run_blender.ps1 -Script art/sentinel/gear/prepare_axe.py -Tag prepare_axe
```

The states (each render script, then its composer; `render_core.py` takes `walk` or `run`):

```powershell
pwsh -File art/sentinel/gear/run_blender.ps1 -Blend art/sentinel/Sentinel_Actions.blend -Script art/sentinel/render_core.py -Tag render_walk -ScriptArgs walk
py -3 art/sentinel/compose_core.py walk
pwsh -File art/sentinel/gear/run_blender.ps1 -Blend art/sentinel/Sentinel_Actions.blend -Script art/sentinel/render_idle.py -Tag render_idle
py -3 art/sentinel/compose_idle.py        # and standing_rest, celebrate, melee_b3, deaths the same way
pwsh -File art/sentinel/gear/run_blender.ps1 -Blend art/sentinel/Sentinel_Actions.blend -Script art/sentinel/b3/build_shot.py -Tag shot_all -ScriptArgs "level,up,down"
py -3 art/horse/sheet.py shot_level art/sentinel/b3                          # and shot_up, shot_down
pwsh -File art/sentinel/gear/run_blender.ps1 -Blend art/outfits/outfit_sentinel.blend -Script art/shared_motions/sm_ladder.py -Tag sm_ladder_sentinel -ScriptArgs sentinel
py -3 art/shared_motions/sm_sheet.py ladder_sentinel                         # and sm_dig.py / dig_sentinel
```

The checks:

```powershell
pwsh -File art/sentinel/gear/run_blender.ps1 -Blend art/sentinel/Sentinel_Actions.blend -Script art/sentinel/gear/helmet_check.py -Tag helmet_check
py -3 art/sentinel/gear/compose_helmet.py
pwsh -File art/sentinel/gear/run_blender.ps1 -Blend art/sentinel/Sentinel_Actions.blend -Script art/sentinel/gear/axe_gate.py -Tag axe_gate
pwsh -File art/sentinel/gear/run_blender.ps1 -Blend art/sentinel/Sentinel_Actions.blend -Script art/sentinel/b3/string_shoulder_check.py -Tag string_shoulder
py -3 art/sentinel/b3/compose_string_shoulder.py
pwsh -File art/sentinel/gear/run_blender.ps1 -Blend art/sentinel/Sentinel_Actions.blend -Script art/sentinel/b3/build_shot.py -Tag shot_level -ScriptArgs "level,still"
$env:SENTINEL_GEAR='procedural'; pwsh -File art/sentinel/gear/run_blender.ps1 -Blend art/sentinel/Sentinel_Actions.blend -Script art/sentinel/b3/build_shot.py -Tag shot_old_still -ScriptArgs "level,norender,still"; Remove-Item Env:SENTINEL_GEAR
py -3 art/sentinel/b3/compare_bow.py
```
