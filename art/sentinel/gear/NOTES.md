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
  - the hand axe becomes iedalton's, the helmet's iron bowl becomes steel, and the metal gets its look
    ("The metal" below).
  - It is safe to call twice (build_shot's `Sentinel` calls it too): the bows are held once.
- **`dress_stowed(kit)`** does the same for the kit `art/shared_motions/sm_common.py` stows for the dig, the ladder
  and the fall (its copies of the bow, the string and the quiver, and the helmet); in look 2 it then puts look 2 on
  them (`look2_stowed.py`, "Look 2 in the shared motions" below).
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
frames 5-12) and the rest (up to 1,956, frames 5-15); held, it crosses neither sleeve. The rest's frames 5-7 cross
the cuirass and body by at most 87 pairs, a transition of the arm's own motion.

### The celebrate's lift

Held in the fist, the 1.20 m bow's line ran up and back across his body as the celebrate lifts it (phases 3-8):
through his torso (1,451 triangle pairs at phase 5) and the shield on his back (1,786 at phase 6). A bow in a fist
lies along the fist, so `lift_celebrate()` turns the bow hand at the wrist, the fist and the bow together, and moves
it a little where that is not enough, the arm re-solved to reach it (`br_common.hinge_limb`), before the bows are
held. The keys are `data/celebrate_lift.json`'s, from `celebrate_lift.py`: per phase every lean round the bow's axis
(12 directions, up to 80 deg) and every move the arm reaches (up to 12 cm), kept where the bow clears his torso,
legs, head, back gear and right arm on the rig posed with it, then the path with the least turning and moving and
the smoothest change from phase to phase, eased in and out from Sol's phases 1 and 10.

| Phase | Sol's arm, held (pairs) | Now | The hand |
|---|---|---|---|
| 3 | 54 | 0 | turned 10 deg |
| 4 | 413 | 0 | turned 30 deg |
| 5 | 1,451 | 0 | turned 40 deg |
| 6 | 1,786 | 0 | turned 30 deg, 8 cm forward |
| 7 | 1,048 | 0 | turned 10 deg, 4 cm out, forward and up |
| 8 | 21 | 0 | turned 10 deg |

The bow crosses nothing in any of the 12 phases (`celebrate_check.py`). The wrist bends at most 32 deg from the
grip's straight wrist (Sol's 2-12 deg). The left arm's own shoulder sinks into the cuirass and the back shield in
Sol's pose as well (up to 302 pairs), and no more so now.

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
  prepared at metallic 0.9, roughness 0.35, and rendered at roughness 0.5 (`METAL`, "The metal" below).

**The fist on the grip (`axe_gate.py`):** the right fist passes the enclosure gate in all 12 phases of
`Sentinel_Melee`: palm 0.93 mm off, fingers at most 1.8 mm in (the pinky), wrapped 256 degrees, knuckle row 0
degrees. Sol's 32 mm haft passes too (palm 1.15 mm off). The gate is measured on a clean cylinder of the grip's
radius: the leather itself is a wrap of overlapping turns, which the rounding leaves 14.6-15.8 mm from the axis,
joined by narrow steps facing along the haft. Where such a step is a palm vertex's nearest face, the gate's inside
test takes the step's normal and calls a vertex 4.6 mm outside the grip 4.6 mm inside it: that is the "fail" the
raw leather gives in 8 of the 12 phases (`axe_gate.py raw`).

## The metal

The author (2026-09-27): "All the troops helmets should look metallic ... that steel shien". Everything here is set
at render time; Sol's outfit files are not touched. Cycles, which renders the in-game atlas, reads a material's
Principled node; Workbench, which renders the reviews, its viewport values (0 and 0.4 in Sol's files). Both are set.

- **The helmet:** `steel_helmet()` gives the helmet (`Byzantine_Fitted_Helmet`, the Hoplite's look) an object-level
  material override on its iron bowl's slot (`helmet_iron`). `STEEL`: a flat blue-grey steel, linear base
  (0.26, 0.273, 0.291), **metallic 0.9, roughness 0.55** (below).
- **The rest (`metal_look()`, `METAL`):**
  - Sol's steel (`Sentinel_Steel`: the shields' rims and bosses, the quiver's rim): **metallic 0.8, roughness 0.5,
    its colour at 0.35 times its own** in Cycles;
  - the axe head: **metallic 0.9, roughness 0.5**;
  - the arrowheads: metallic 0.9, roughness 0.3 (a pixel or less);
  - the mail and the buckle keep their own node values, as the Vanguard's do on the same outfit;
  - every other material's viewport values follow its node (0 and 0.8 where a texture drives them), so cloth and
    skin stay matte in the reviews, as in the atlas.
- **The reviews** turn Workbench's specular highlight on: Sol's render scripts here already did; `build_shot.py`
  wraps `horse_common.setup_render` and `dress_stowed` wraps `b1_common.setup_render`, in their own processes only
  (`review_specular`).
- **Measured** (`metal_check.py`, Cycles under the atlas's lights, 57.37 px/m, 32 views: the idle's guard, walk
  phase 4, melee phases 5 and 11, 8 facings each; pixels at 250 or more on each part's own mask):
  - Sol's steel at its own 0.75 / 0.34: 143 blown pixels, a streak of up to 20 along the shields' rims. At the
    standard 0.9 / 0.3 still 146 (clusters of 20), and rougher only spread the streak (0.55: 186, clusters of 34);
    the colour's tone is what dims it. 0.8 / 0.5 at 0.35: none, brightest 227.
  - The axe at its own 0.9 / 0.35: 7 blown (clusters of 5); at 0.5: none, brightest 205.
  - The helmet, mail, buckle and arrowheads: none. In Workbench, after: none on any part.
  - `review/metal_check.png`: the two worst views, before and after, and the Workbench review.

### The helmet

- **Roughness 0.55, not the 0.3 asked:** lit as the in-game atlas is (Cycles, `art/hoplite/sprites/sprite_config.json`,
  preset hoplite-b), every roughness below 0.5 blew the bowl's highlight out to pure white at 57.37 px/m
  (`helmet_check.py sweep`).
- **Measured** (`helmet_check.py`, the idle's guard, all 8 facings at 57.37 px/m, the helmet's own visible pixels):
  - Sol's iron (metallic 0.7, roughness 0.48, textured): brightest pixel 178, mean 68-77 of 255;
  - the steel: brightest 228, mean 79-97, and no pixel clipped in any facing.
- `review/helmet_steel_check.png`: before and after, close up (600 px/m) and at game scale, facings 3 and 1.
- varangian-gear's Varangian helmet (cd15251) kept roughness 0.3 and a 4-9 pixel glint that clips; the lead kept
  0.55 here (hoplite-actions chose it for the Vanguard too) and lists glint or no glint as a taste call.

## Every state, 2026-09-27

Rendered again after the metal, the celebrate's lift and the atlas hook (and the braced string made from
`string_path` through the brace point, within 0.02 mm of the prepared rest string). Every Sentinel render script
calls `dress()` after its own setup: `render_core.py` (walk, run), `render_idle.py`,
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

## The atlas (`runtime/preview/tools/`)

carrier-measure renders the in-game atlas through `unit_sentinel.py` and `unit_sentinel_motions.py`, not through the
review scripts, so the kit is hooked in there too (as varangian-gear's `wear_core_kit()` is in `unit_varangian.py`):
- `unit_sentinel.Posing` calls `sentinel_gear.dress()` when the file opens, before any block.
- Its `ShotSolve` uses `Sentinel.solve(height, prm)` and `Sentinel.show(f)`, as `build_shot.py`'s `main()` does
  (its old copy strung the model bow from Sol's `STRING_ENDS` and missed the arrow's rest). It sets the body's
  turntable back to rest first: made after another block's frames, the turntable still stood at that block's last
  facing, and the grip search chose another low hold (a 90 deg turn: 18 clear nocks and 40 clear lows, not 13
  and 49).
- `Posing.show` also hides the shot's string (`Sentinel_B3_String`, made when the shot is first solved) in the
  other blocks, and `Posing.face` sets the shot's turntable back to rest for them.
- `INPUTS` (and the Sentinel's in `unit_shared_motions.py`) list `sentinel_gear.py` and `recurve_bow.py`.
- The dig, the ladder and the fall reach `dress_stowed` through `sm_common._stow`.
- `render_identity_sprites.py`'s gear record also globs `art/shared_gear/*/_source/prepared/*.blend`, so the frames
  record the recurve bow (key `recurve_bow`) as well as the axe (`basic_medieval_axe`, the registry's
  `iedalton_axe`).
- **Smoke test** through `render_identity_sprites.py`: walk, celebrate, idle, rest, melee, the arrow death, two shot
  frames and a run frame after them in one process, then the ladder, the fall and the dig: every frame wears the
  kit and the steel, each block records its prepared gear, and the shot's grip search matches `build_shot.py`'s.
  At the atlas's 64 samples no steel pixel blows out; the shot's string at full draw is a white line (12 pixels at
  255, its own material, not metal).
- The prepared files are git-ignored and on this machine only: the bow's
  (`art/shared_gear/recurve_bow/_source/prepared/recurve_bow.blend`) and
  `art/sentinel/gear/_source/prepared/basic_medieval_axe.blend`, with their `.json` sidecars.

## Look 2: the hip quiver (the atlas's look since 2026-09-27)

The author (2026-09-27): "I was hoping to have the Sentinel's quiver on the hip instead of the back if that's more
historically accurate". Our sources (`art/GEAR_AND_OUTFITS.md`: LT 6.2, 6.22; ST 39.4; PM I.4) have foot archers
carry the bow and quiver on a shoulder strap; which hip is [unverified] there, and the right hip here follows the
right-hand draw.

**The switch.** `sentinel_gear.LOOK` (`SENTINEL_LOOK`): "2", the default since the author's OK (the lead's GO,
2026-09-27: "Take look 2 as approved: the hip quiver, and Faolan's helmet with the lappet skirt"), adds
`look2_run.install()` (Sol's grounded jog, below), `hip_quiver.install()` and `faolan_helmet.install()` (the helmet,
below) to `dress()`, and `undress()` takes them off; "1" is the look the atlas had before, unchanged (three atlas
frames, walk_p04_f1, walk_p04_f5 and melee_p03_f7, rendered again with it matched the installed ones pixel for pixel,
checked again after the helmet below).

**What reads as a back quiver now.** Sol's case is upright, 0.18 m across and 0.42 m tall, hung from the pelvis a
little behind the right hip, its arrows up to his lower chest: from the side and back it sits against his back line.
It also crosses his right arm and body in every frame of every state (`quiver_check.py`).

**Look 2** (`hip_quiver.py`):
- A slimmer case, 0.11 m across and 0.47 m long (Sol's case and rim scaled; the three model arrows moved in whole).
- Hung outside his right thigh: the mouth at the belt, forward (rest pose, armature space (-0.26, -0.09, 1.05)), the
  case leaning 35 deg forward and 10 deg in, so its foot hangs back and out and the fletchings show at his side.
  `quiver_place.py` found it: of 5,880 placements, 1,155 clear his right arm, legs and coat over the walk, run, idle,
  rest and celebrate by 8 mm or more; this one keeps 30 mm, close to his side with the mouth forward.
- A pale leather strap, 35 mm wide, from the case's upper end across his front to the top of his left shoulder and
  down his back to the case, laid on the outside of his coat and skinned to it. Named `Hip_Quiver_Strap` (not
  `Sentinel_...`), so every state shows it as worn.
- The shield stays on his back.

**Checks** (`quiver_check.py`, triangle pairs):

| State | Now (look 1) | Look 2 |
|---|---|---|
| walk, run | every frame, up to 815 | none |
| idle, rest, celebrate | every frame, up to 345 | none |
| melee | every frame, up to 477 | 5 of 12 frames, up to 659 (the axe arm drawn back, phase 3) |
| deaths | every frame, up to 1,206 | 9-10 of 24 frames, up to 1,442 (the arrow death, falling) |
| the shot | up to 131 | none |

- The shot's draw hand goes to the quiver from its frame (`build_shot.right_point`), so it follows: at draw 1 the
  fist closes among the fletchings (0 mm from its target, the arm reaching, wrist 6.3 deg; now 12.2), draw 2 lifts
  the arrow clear and release 8 brings the hand back toward the quiver as before.
- No place clears the melee as well: the only near one (6 mm; the mouth behind the hip's middle, leaning 45 deg)
  lays the case back behind him with its mouth's pale lid facing forward, which reads worse.
- The strap crosses the right sleeve's back under the shield in the walk, run, idle and rest (up to 102 pairs) and
  the left shoulder as the celebrate lifts the bow (126), both out of sight; in the melee the drawn-back axe arm
  crosses it too (304), and in the deaths up to 158.
- The dig, ladder and fall: below ("Look 2 in the shared motions"), the quiver at a place of their own.
- Review: `review/sentinel_look2.png`, look 2's one sheet with the helmet below (`look2_review.py` renders, as the
  atlas does, for each look; `compose_look2.py`; they were `quiver_review.py`, `compose_quiver.py` and
  `quiver_hip_look2.png`).

## Look 2: Faolan's helmet with a leather skirt (the atlas's look since 2026-09-27)

The author (2026-09-27): "I found a helmet, all it needs is a leather like skirt around the side, and it'll work
perfectly". The model: "Helmet test" by Faolan (Sketchfab, CC BY 4.0,
https://sketchfab.com/3d-models/helmet-test-eb13368bf9d242bfa869ba8828b5ac8f; the licence confirmed by the lead through
the Sketchfab API), a conical nasal helmet of 770 faces: two shells, a riveted brow band and a nasal bar. It replaces
his Hoplite helmet and its mail in look 2 (the outfit's `Byzantine_Fitted_Helmet` is hidden, not changed).

**Prepared** (`prepare_helmet.py`, from `helmet-test.zip` extracted to the git-ignored `_source/helmet/`): one mesh,
`Faolan_Helmet_Model`, in its own units, the inner rim's centre at the origin and the rim at z = 0, the nasal at -Y;
its material rebuilt on the model's own five maps (albedo times AO, metallic, roughness, normal), the images packed,
all of it tagged `gear_model` = `faolan_helmet`. `_source/prepared/faolan_helmet.blend` and `.json` (the source, the
rim, band and nasal, the maps' means over the surface).

**The fit** (`fit_helmet.py` writes `data/helmet_fit.json`; `faolan_helmet.deform` applies it):
- On the head bone, in the head frame (the bone's frame turned to x his left, y back, z up; his head is turned 11 deg
  to his left in the rig's rest, and the face frame from his eyes agrees with the bone's within 0.1 deg).
- His head, eyes and eyebrows sampled every 2.5 mm over 39 frames of the walk, run, idle, rest, celebrate and melee
  (263,372 samples: his jaw and neck move against the bone).
- The rim is drawn to his head's outline all round: its scale at each 2 deg about the helmet's axis is the least
  smooth curve that keeps every sample above the rim 3 mm inside the inner shell (both sides alike). Across, the
  scale runs from 0.111 at his temples to 0.174 m per unit at his brow; the height scale is its mean, 0.130, so the
  model keeps its proportions on average: 0.169 m wide, 0.221 m long, 0.176 m from the rim to the point.
- Placed where the rim stands least off his head (888 placements: the rim's centre fore and aft, its front's height
  0-10 mm over his eyebrows, its tilt): the rim's centre 14 mm behind the head bone, its front tilted up 4 deg and
  2 mm above his eyebrows (his eyebrows 2.3 mm under the rim, his face open). The rim stands 5.4 mm off his head on
  average, 13 mm at most (at the temples); the shell is at least 2.45 mm off his head in every sampled frame.
- The nasal bar, 6.4 mm off his nose as modelled, is turned 8.5 deg about its top edge toward his face, to lie
  3.2 mm over his nose. Its length is the model's: it ends 1.6 cm below the tip of his nose.
- Nothing of his head comes through: helmet and head cross in no frame of any state or the shot (`skirt_check.py`).

**The steel** (`faolan_helmet.STEEL`, set on the prepared material's three neutral nodes and its viewport values;
`metal_look` keeps a material's own `viewport_metal`). The model's maps as they come are a polish (metallic 0.97,
roughness 0.23 on average, a light grey albedo, 0.53 sRGB). `metal_check.py helmet2`, Cycles under the atlas's
lights, the idle's guard and walk phase 4 at all eight facings (83-118 helmet pixels a view), pixels at 250 or more:

| Metallic map times, roughness map laid over, colour tone | Blown | Largest cluster | Brightest |
|---|---|---|---|
| its own (1.0, 0-1, 1.0) | 85 | 7 | 255 |
| 0.93, 0.30-0.80, 1.0 | 26 | 3 | 255 |
| **0.93, 0.45-0.90, 1.0** (used; mean roughness 0.55, as his helmet now) | **0** | 0 | 226 |
| 0.93, 0.45-0.90, 0.8 | 0 | 0 | 205 |
| 0.93, 0.55-0.95, 1.0 | 0 | 0 | 195 |

**The leather skirt** (`faolan_helmet.skirt`, `SKIRT`, `LAPPETS`):
- Plain brown (sRGB 0.42, 0.28, 0.17; roughness 0.7), near his coat's leather (its texture's mean 0.44, 0.29, 0.18),
  not team-coloured. 3 mm thick.
- Hung from the outside of the brow band, its top edge 5 mm up over the band's lower edge, round his sides and back
  from 75 deg on his left to 75 deg on his right (his face and jaw open; the front edges just ahead of his ears),
  0.165 m long at the front edges, 0.185 m at the sides and 0.20 m at the back: to his neck and the tops of his
  shoulders.
- Built in the walk's first frame (his head straight over his chest, his arms down), each of 72 columns hanging
  from the band, leaning out 6 deg, pushed out to lie 16 mm off whatever is under it (his ears, jaw, neck, collar,
  shoulders, the quiver strap, the shield's top; 2 mm near the band, where it is as rigid on his head as the
  helmet), then smoothed across; bound to the rig's rest by undoing its skin.
- Skinned so it is semi-rigid: the Head bone's at the band, and from a tenth of the way down to four tenths more and
  more the weights of the skin under it (the nearest point of his head mesh's neck, his body, the coat and the
  gorget, blended from its triangle, smoothed over the leather). So it follows his head at the top and lies on his
  shoulders at the foot, and his head turns inside it: the idle, rest and celebrate turn his head 60 deg against his
  chest, the shot 78, the melee 35 the other way.
- Tried and left: weights from single nearest vertices (the idle crossed his body at the foot, up to 72 pairs); from
  his torso alone (his neck, up to 329); 6 mm off (the idle, up to 9); 9 and 12 mm off (none in the idle, but his
  neck through it in the shot, where his head turns 78 deg: up to 117 and 40 pairs; 16 mm, none); the front edges
  at 62 deg (they left no room at his jaw for the draw hand: see the draw below); built with his head turned 20 or
  30 deg more (`DESIGN_TURN`: the shot's drawing and the celebrate crossed less, but the melee's foot touched the
  quiver strap, up to 12 pairs).
- Two cuts, `SENTINEL_SKIRT`: `lappets` (the default and our pick: nine strips side by side at the band, opening to
  12 mm gaps at the foot, their ends round) or `curtain` (one piece). At game scale they read alike, the lappets'
  gaps as faint lines down the leather; close up the lappets read as leather strips, the curtain as a hood.
- Named `Look2_Helmet` and `Look2_Helmet_Skirt` (not `Sentinel_...`), so every state shows them as worn.

**Checks** (`skirt_check.py`, triangle pairs with his body, the strap, the quiver and the shield; now: his helmet
and the mail hanging from it; and his arms and sleeves into his face or helmet), with the draw and the celebrate's
raised arm below:

| State | Now (look 1): helmet and mail | arms into head | Curtain | Lappets | arms into head (both) |
|---|---|---|---|---|---|
| walk, run, idle, rest, melee | every frame, up to 209 | none | none | none | none |
| celebrate | every frame, up to 391 | 4 frames, up to 180 | none | none | none |
| the shot | 17 of 17 phases, up to 734 | 12 of 17, up to 1,846 | none | none | none |
| deaths | every frame, up to 220 | 2-4 frames, up to 10 | 8 and 2 of 24, up to 386 | 9 and 2 of 24, up to 377 | none |

- The deaths: the arrow and back deaths in frames 12-15 (up to 35 pairs) and most in the last five as he lies (his
  body, his neck and the quiver strap, up to 377-386); the forward death in its last two (8).
- The string, arrow and bow cross the leather in no phase (now 10 phases, up to 20).
- The dig, ladder and fall: below ("Look 2 in the shared motions").
- Review: `review/sentinel_look2.png` (now, the curtain, the lappets: the idle and walk at four facings, the shot's
  draw 1, 2 and 6 and release 8, full draw close up from his front and his left, the celebrate's phases 9-12, the
  helmet close up at 600 px/m from the front, three-quarter, side and back).

## Look 2: the full draw and the celebrate's raised arm (the atlas's look since 2026-09-27)

The lead (2026-09-27): "fix the full-draw pose under look 2. A draw hand buried in his own head is exactly the crude
animation the author wants gone ("a lot of the animations are very crude ... I think we can fix them")" / "at full
draw the string hand anchors at the jaw or cheek, touching and not inside, with the forearm clear of the head and the
leather skirt. The thumb and fingers stay outside the face. Keep Sol's timing, and the draw and release phases, so
the arrow spawn lines up." / "The celebrate: its raised bow arm (frames 9-12) must clear his head and the skirt too."

**What was wrong** (look 1 and look 2 alike, `skirt_check.py`): Sol's full draw closes the fist on ANCHOR_REST, 4.5 cm
off his right cheek at the height of his nose, with the elbow raised to it: the forearm runs across the back of his
head and the hand and thumb into his face, 12 of the shot's 17 phases (up to 398 pairs with the arm, 836 with its
sleeve; with his helmet and mail, up to 1,846). In the celebrate's phases 9-12 the raised bow arm lies against his
head (up to 180 pairs with his helmet and mail).

**The shot** (`look2_shot.py`; `b3/build_shot.py` applies it when SENTINEL_LOOK=2 through its `arm_cost` hook, which
is 0 in look 1: look 1's shot frames are unchanged, pixel for pixel):
- The anchor (`data/draw_anchor.json`, `draw_anchor.py`): under the right of his jaw, the fist's grip socket 6 cm
  off his skin; the hand touches his jaw (1.2 mm) and is not in it, thumb and fingers outside his face. 11 cm from
  Sol's anchor (lower and a little forward). The search: 33 points of his skin from the cheek to under the jaw, seven
  spacings each, every fist turn and elbow swivel the solve knows, at the solve's own costs and `arm_cost` (below),
  paid at full draw and again at release 5's creep; the 60 cheapest measured on the rig: 18 clear, 8 clear and
  touching. Up the cheek, anchors clear only with the fist by his eye and the forearm at his helmet's band (8 mm off
  his face), so the jaw.
- The bow comes down with the anchor (build_shot's full draw lays the arrow from the anchor over the bow hand), so the
  arrow stays level and the bow arm reaches it at shoulder height; its cant at full draw is kept at Sol's 20 deg
  (`FULL_CANTS`): upright, as the grip search would stand it for the lower bow, the fist only clears his jaw with the
  wrist bent 50-70 deg.
- The draw arm: build_shot's solve over the whole sequence, the draw arm also paying `arm_cost`: its skin (the arms
  mesh's right arm, its sleeve and the body's right shoulder, skinned in the script as Blender skins them: every
  point of the hand, 220 of the rest) 6 mm off his face (the hand 1 mm), 5 mm off the helmet and skirt, 20 per mm
  short. His face, helmet and skirt per phase come from a first solve without it (the skirt's foot moves with his
  shoulder). At full draw the elbow is at shoulder height (1.25 m, his shoulder 1.27; Sol's 1.49), behind and out.
  The draw hand's wrist is 9 deg from straight at full draw (Sol's 5) and at most 34, at draw 6, mid-draw (Sol's at
  most 9): the price there of keeping clear.
- The loose (release 6) and follow-through (7): the hand from the anchor 6 and 10 cm back along the arrow and 10 and
  14 cm out (`RELEASE`), past the skirt; build_shot's went back along his neck into it.
- Kept: the phases, their tables and timing; the arrow leaves on release 6 as before, and is as level (0.7 deg up).
  At full draw it is 10 cm lower than Sol's (the nock at 1.36 m, his at 1.47; the bow's grip at 1.32, his at 1.42),
  its tip 3 cm further forward.

**The celebrate** (`celebrate_raise.py` writes `data/celebrate_raise.json`; `sentinel_gear.lift_celebrate` applies it in
look 2, in place of the lift's phase 9): phases 9-12's left arm re-solved with the wrist where Sol has it and the hand
turned with the forearm (so the fist and the bow stay as they were), the elbow swung out about the line from shoulder
to wrist, 45 deg in phase 9 and 60 in 10-12: of 540 moves and swivels tried per phase, cheapest first, the first clear
on the rig (the arm and sleeve off his face, helmet and skirt, the bow on the fist crossing nothing, his shoulder's
skin off the skirt), then the path with the least change of elbow from phase to phase.

## Look 2: the run, Sol's grounded jog (the atlas's look since 2026-09-27)

The lead (2026-09-27): "Your look-2 atlas must not bring back the old bouncy jog. Build look 2's run states from Sol's
grounded jog, reading and importing Sol's files without editing them" / "Build look 2's run from THAT one [8f032ca,
recorded in 45edea2], the version now in the game, so the installed motion isn't reverted."

- The jog (ISSUES.md S-03): Sol's `art/sentinel/jog_candidate/build_double_cadence.py` (8f032ca) makes the git-ignored
  `Sentinel_Actions_Double_Cadence.blend` from `Sentinel_Actions.blend`, two grounded walk strides per native run
  cycle. Its run is the one in the game since 20:56 (45edea2, `runtime/units/ART_QA_INSTALL.md`).
- `look2_run.py` appends that file's `Sentinel_Run`, read only, and renames the file's own airborne jog to
  `Sentinel_Run_Original` while it is in, so `unit_sentinel.py`'s run block plays Sol's jog under look 2's gear.
  `data/look2_run.json` pins it: the file (SHA-256 `43e50a39...`, as Sol's atlas frames record it) and a digest of
  every key of its action. Another jog stops the render with a message (`run_check.py pin` records one once it is
  approved), and so does a missing file, with Sol's command to rebuild it.
- Checked (`run_check.py`): posed as the atlas render poses it, after the walk block, each of the 32 run frames
  matches Sol's render of it, every bone to 0.0003 mm and the low-carry bow, its string and the shield to 0.0006 mm.
  Only the outfit differs: the hip quiver and its strap, and the helmet and its skirt. The skirt crosses nothing in
  the run (0 of 32 frames) and no arm reaches his head or helmet; the quiver crosses nothing (0 of 32), and the strap
  meets the right sleeve's back under the shield (up to 100 pairs, as in the walk's 78 and the idle's 80).
- `review/sentinel_look2_run.png`: eight run frames, one per facing, as installed (Sol's) and in look 2, and the
  pixels that differ: the helmet and skirt, the quiver and strap. The legs, arms and bow match.
- The atlas's inputs in look 2, beyond `unit_sentinel.py`'s `INPUTS`: `gear/look2_run.py`, `gear/hip_quiver.py`,
  `gear/faolan_helmet.py`, `gear/look2_shot.py`, `gear/data/look2_run.json`, `helmet_fit.json`, `draw_anchor.json`,
  `celebrate_raise.json` and `celebrate_lift.json`, the prepared helmet (`gear/_source/prepared/faolan_helmet.blend`,
  in the frames' gear record), and Sol's jog: `art/sentinel/jog_candidate/Sentinel_Actions_Double_Cadence.blend`
  (made by `build_double_cadence.py`).

## Look 2 in the shared motions: the dig, the ladder climb and the fall

The lead (2026-09-27): "bring the dig, ladder climb and ladder fall into look 2: Faolan's helmet with lappets, the hip
quiver, and the bow stowed as look 2 carries it. A helmet that switches mid-game would be the first thing the author
notices."

These render on his outfit (`art/outfits/outfit_sentinel.blend`, `unit_sentinel_motions.py`) with `sm_common`'s
stowed kit, which `dress_stowed` dresses; in look 2 it then calls `look2_stowed.install(kit)`. Sol's and
hoplite-actions' files are not touched.
- **The helmet and skirt** are `faolan_helmet.install`'s, the skirt built in the same design pose (the walk's first
  frame, its action appended read only from `Sentinel_Actions.blend`) on the same body, the drape feeling the kit's
  copy of Sol's shield, still at Sol's place then: the same as in every other state (`stowed_check.py`: every vertex
  within 0.001 mm, the skin's weights within 0.00003).
- His own helmet stays out of the render but not out of the viewport: the builders' fits count it as his head
  (`var_common.visible_body`), and hidden from the viewport it stayed where it was hidden, so the dig's `fit_out` had
  pushed the back gear its full 0.15 m out (now 0.01 m, as in look 1).
- **The quiver** is the slim case, its strap laid from it as `hip_quiver` lays it, at a place per motion
  (`data/stowed_place.json`). At the hip quiver's own place his right arm crosses it on the ladder in 11 of the 13
  phases on it (the climb's 12, the fall's first; up to 364 pairs, the hand at the lower rungs), and the dig's bend
  brings his coat's hem into it (6 of 16 phases, up to 77). `stowed_place.py` tried 4,860 places (the mouth up to
  16 cm back, 6 cm out, 9 cm down or 3 cm up; the lean 50 to -10 deg forward and 0-20 deg in; the case 6 mm fatter
  for a margin) and took the least move with at least 5 of its grid neighbours clear too: on the ladder 10 cm back,
  6 cm out and 3 cm down; in the dig 3 cm out and 3 cm down; the lean as the hip quiver's.
- **The fall:** the quiver comes off with the shield and bow as in look 1 (`sm_common.FALL_GROUP`; lying on his back
  he would lie on it) and lands with them, 0.6 m out from his right hip and 0.3 m toward his feet (look 1: 0.8 m out);
  the strap stays on him. In the dig it joins the kit as `hip_quiver`, so `sm_dig.fit_swing` leaves it at its place.
- The bow stays slung across the shield, as in look 1 (the native Archer frames show it so).

**Checks** (`stowed_check.py`, triangle pairs):
- The climb: nothing crosses (the skirt, the helmet, the quiver, the strap, his arms into his head).
- The fall: the skirt meets his head in phase 4 (14 pairs); lying (6-8) it meets his body, head and the strap as in
  the deaths' lying frames (up to 359, 209 and 347). The strap's two ends, left at his hip, go up to 135 mm below the
  ground under him (phase 5), under his body in the renders.
- The dig: the helmet and quiver cross nothing. As he bends deepest (phases 5-9) the skirt meets his body (up to 122)
  and arms (32); the strap crosses his right arm and sleeve on his front in phases 1-10 (up to 353), the arm at his side
  holding the shovel, and on his back under the shield in phase 15 (118). His arm into his own head (phases 5-9, up
  to 59) is the dig's pose (his helmet: 0).
- Review: `review/sentinel_look2_stowed.png` (`compose_stowed.py`): 9 ladder and 6 dig frames as installed and in
  look 2.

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
pwsh -File art/sentinel/gear/run_blender.ps1 -Blend art/sentinel/Sentinel_Actions.blend -Script art/sentinel/gear/metal_check.py -Tag metal_check   # -ScriptArgs sweep: the candidates
py -3 art/sentinel/gear/compose_metal.py
pwsh -File art/sentinel/gear/run_blender.ps1 -Script runtime/preview/tools/render_identity_sprites.py -Tag atlas_smoke "-ScriptArgs:--unit,sentinel,--out,<scratch folder>,--samples,8,--blocks,walk,shot,--keys,walk_p03_f1,shot_p08_f1"
pwsh -File art/sentinel/gear/run_blender.ps1 -Blend art/sentinel/Sentinel_Actions.blend -Script art/sentinel/gear/axe_gate.py -Tag axe_gate
pwsh -File art/sentinel/gear/run_blender.ps1 -Blend art/sentinel/Sentinel_Actions.blend -Script art/sentinel/gear/celebrate_lift.py -Tag celebrate_lift   # writes data/celebrate_lift.json
pwsh -File art/sentinel/gear/run_blender.ps1 -Blend art/sentinel/Sentinel_Actions.blend -Script art/sentinel/gear/celebrate_check.py -Tag celebrate_check  # -ScriptArgs nolift: on Sol's arm
pwsh -File art/sentinel/gear/run_blender.ps1 -Blend art/sentinel/Sentinel_Actions.blend -Script art/sentinel/gear/quiver_place.py -Tag quiver_place
$env:SENTINEL_LOOK='2'   # (and again with '1'; Remove-Item Env:SENTINEL_LOOK after)
pwsh -File art/sentinel/gear/run_blender.ps1 -Blend art/sentinel/Sentinel_Actions.blend -Script art/sentinel/gear/quiver_check.py -Tag quiver_check -ScriptArgs states   # and shot
pwsh -File art/sentinel/gear/run_blender.ps1 -Script art/sentinel/gear/prepare_helmet.py -Tag prepare_helmet   # once, after extracting helmet-test.zip
pwsh -File art/sentinel/gear/run_blender.ps1 -Blend art/sentinel/Sentinel_Actions.blend -Script art/sentinel/gear/fit_helmet.py -Tag fit_helmet   # writes data/helmet_fit.json
pwsh -File art/sentinel/gear/run_blender.ps1 -Blend art/sentinel/Sentinel_Actions.blend -Script art/sentinel/gear/metal_check.py -Tag metal_helmet2 -ScriptArgs helmet2   # SENTINEL_LOOK=2
pwsh -File art/sentinel/gear/run_blender.ps1 -Blend art/sentinel/Sentinel_Actions.blend -Script art/sentinel/gear/draw_anchor.py -Tag draw_anchor   # writes data/draw_anchor.json (-ScriptArgs refine: round it)
pwsh -File art/sentinel/gear/run_blender.ps1 -Blend art/sentinel/Sentinel_Actions.blend -Script art/sentinel/gear/celebrate_raise.py -Tag celebrate_raise   # writes data/celebrate_raise.json
pwsh -File art/sentinel/gear/run_blender.ps1 -Blend art/sentinel/Sentinel_Actions.blend -Script art/sentinel/gear/skirt_check.py -Tag skirt_check -ScriptArgs states,lappets   # and shot; curtain; SENTINEL_LOOK=1 for look 1's
pwsh -File art/sentinel/gear/run_blender.ps1 -Blend art/sentinel/jog_candidate/Sentinel_Actions_Double_Cadence.blend -Script art/sentinel/gear/run_check.py -Tag run_check_pin -ScriptArgs pin   # writes data/look2_run.json
pwsh -File art/sentinel/gear/run_blender.ps1 -Blend art/sentinel/Sentinel_Actions.blend -Script art/sentinel/gear/run_check.py -Tag run_check_compare -ScriptArgs compare
pwsh -File art/sentinel/gear/run_blender.ps1 -Blend art/outfits/outfit_sentinel.blend -Script art/sentinel/gear/stowed_place.py -Tag stowed_place_ladder -ScriptArgs ladder   # and dig
pwsh -File art/sentinel/gear/run_blender.ps1 -Script art/sentinel/gear/stowed_place.py -Tag stowed_place_pick -ScriptArgs pick   # writes data/stowed_place.json
pwsh -File art/sentinel/gear/run_blender.ps1 -Blend art/sentinel/Sentinel_Actions.blend -Script art/sentinel/gear/stowed_check.py -Tag stowed_pin -ScriptArgs pin
pwsh -File art/sentinel/gear/run_blender.ps1 -Blend art/outfits/outfit_sentinel.blend -Script art/sentinel/gear/stowed_check.py -Tag stowed_ladder -ScriptArgs ladder   # and dig
py -3.13 art/sentinel/gear/compose_stowed.py <look 2 render folder>
pwsh -File art/sentinel/gear/run_blender.ps1 -Blend art/sentinel/Sentinel_Actions.blend -Script art/sentinel/gear/look2_review.py -Tag look2_review   # look 1, and look 2 with SENTINEL_SKIRT=curtain and lappets
py -3 art/sentinel/gear/compose_look2.py
pwsh -File art/sentinel/gear/run_blender.ps1 -Blend art/sentinel/Sentinel_Actions.blend -Script art/sentinel/b3/string_shoulder_check.py -Tag string_shoulder
py -3 art/sentinel/b3/compose_string_shoulder.py
pwsh -File art/sentinel/gear/run_blender.ps1 -Blend art/sentinel/Sentinel_Actions.blend -Script art/sentinel/b3/build_shot.py -Tag shot_level -ScriptArgs "level,still"
$env:SENTINEL_GEAR='procedural'; pwsh -File art/sentinel/gear/run_blender.ps1 -Blend art/sentinel/Sentinel_Actions.blend -Script art/sentinel/b3/build_shot.py -Tag shot_old_still -ScriptArgs "level,norender,still"; Remove-Item Env:SENTINEL_GEAR
py -3 art/sentinel/b3/compare_bow.py
```
