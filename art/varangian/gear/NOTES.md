# Varangian gear: the downloaded axes, sword, shield and armour

The author (2026-09-27): "Let's try to shape up the Varangian Axe, I downloaded a one-handed axe model
(check latest one), and a viking shield, they each may come with some kind of free license, so we'll need
attribution with our mod." Minutes later: "I found a better one-handed axe, try the most recent one."
(DESIGN.md, commit 9ca1585). He picked Taylor's axe for the Danish axe (b6daedc). The credits are in
[`CREDITS.md`](../../../CREDITS.md) at the repository root.

## Sources

| | One-handed axe | Danish axe | Round shield |
|---|---|---|---|
| Model | "axe" by Cyril43 (Sketchfab) | "Axe" by Taylor (Sketchfab, https://sketchfab.com/r.taylor) | "Viking Shield" by IChikiBrikiI (CGTrader) |
| Page | https://sketchfab.com/3d-models/axe-0787310e01c04d91966a11d82d304768 | https://sketchfab.com/3d-models/axe-ae71823d5dc8451c96c7ca0f56d83a07 | https://www.cgtrader.com/free-3d-models/military/melee/viking-shield-0c23d849-d0c4-4bc5-b7c9-724ee3ef1c20 |
| Licence | CC BY 4.0 (the Sketchfab API: "Author must be credited. Commercial use is allowed.") | CC BY 4.0 (the Sketchfab API, checked by the lead) | CGTrader Royalty Free License |
| Downloaded file | `axe(1).zip`, 13,859,844 bytes, SHA-256 `80b2bcf078966e89754ecad594ba7e7dc500a3235c9c94e93d5c132188b36fac`: `source/axe.fbx` and 2048 px textures | `axe.zip`, 21,851,424 bytes, SHA-256 `3ef0d8fcd5275ea45d394990d0e282d2253e7a351369815515552d850d5351b9`: a nested `source/*.rar.rar` holding `Axe_Mesh.FBX` (SHA-256 `b0fb1901ff927666e016547a2d2332f4a2365fc1fbd3e16b2ba7477390f2d1cf`) and its textures | `Blend.zip`, 32,380,214 bytes, SHA-256 `567cc9cacd46ad4289c199a94cbe33b53ed46332337729becbfa383a3ac355c2`, holding `Shield.blend` (Blender 4.4, SHA-256 `8fd7597c00014808b0e85ad27ff8326769235c81c87bbf515600d7fdc7919a6d`) |
| What it holds | head (162 vertices), handle (146), and one mesh of leather wraps, bindings and a lanyard (9,724) | one mesh, 8,844 faces, every face loose: head, haft, three leather straps and three bands; one texture set | 8 low-poly parts, 1,073 vertices; one 4096 px texture set |

- The sword (the author: "I downloaded a good viking sword for the Varangians"):
  - Model: CGTrader "High Quality Viking Sword",
    https://www.cgtrader.com/free-3d-models/military/melee/high-quality-viking-sword (item 650381).
  - File: `Viking-Sword-fbx.fbx`, 1,035,008 bytes, SHA-256
    `72331dfe5d44db0a06dbe1bdb282c72542f938b55598f97100d02eca6c4e4dae`. It holds blade, crossguard, a
    wire-wound grip and a lobed pommel. Its textures were not in the download.
  - **The licence and designer are not yet confirmed:** CGTrader's bot check blocked the lead, and the FBX
    names no author. Until they are, it is treated as Royalty Free (never redistributed), and `CREDITS.md`
    has no line for it.
- The author's first one-handed pick, CGTrader "Viking Axe" by tim-1982 (`Viking+Axe.blend`, Blender 2.79,
  31,087,080 bytes, SHA-256 `4980f62690ed65d4653c3a8eb71ba60e99e960fee7c93593ac2d62e925a41aa0`), is kept
  unused in `_source/`.
- `Axe.rar` in the author's Downloads was passed over.

### Licence handling

- **CC BY 4.0** (both axes): we may share and adapt the models, even commercially, if we credit the author,
  link the licence and the source, and say what we changed. `CREDITS.md` does all four.
- **CGTrader Royalty Free License** (the shield): https://www.cgtrader.com/pages/terms-and-conditions.
  - It lets us use the model inside an end product, such as rendered images or game sprites.
  - It forbids passing the model on in the form it was downloaded. The page also offers its No AI
    variant, which in addition forbids training AI models on it; our use fits both.
  - It asks for no credit; we give it anyway.
- The raw files and everything built from their meshes or textures stay out of git; only renders are
  committed. Keeping the CC BY axes out as well keeps one rule for all downloads:
  - `gear/_source/` (git-ignored) holds the copies taken from Downloads (the originals are untouched);
  - `gear/_source/prepared/` holds the framed meshes and the downscaled textures.
- `Varangian_Core.blend` keeps the procedural props. `var_common.strip_models()` runs before every save of
  it (`varangian_core_common.save_core_blend`), so no model data can reach a committed `.blend`. A test
  save (swap in, build new props, strip, save, reopen) found no model mesh, material or image left.

## Preparing the models: `prepare_gear.py`

Run once per model after a fresh download; each writes `<key>.blend` and `<key>.json` to
`gear/_source/prepared/`. The FBX is first imported to a `.blend` beside it (`import_fbx.py`).

### The axe (Cyril43)

- **Native size:** the FBX has no real scale: 8.93 units from the butt's end grain to the head's top.
- **Scale:** ×0.0873 to **0.78 m** overall, the old B3 hand axe's length, so the grip and the authored
  poses keep their reach.
- **Head:** the edge runs **0.175 m** from horn to beard (the old head's: 0.19 m); the head is 0.175 m
  tall.
- **Frame:** as `build_hand_axe`'s old one.
  - The origin is on the haft's centreline, 0.11 m along it from the butt.
  - +Z runs along the haft through the fist (fitted over ±4.5 cm).
  - +Y points toward the edge, in the blade's plane.
- **Curve:** the haft bends 3.7 degrees, which puts the head 4 cm in front of the fist's line. The edge
  reaches 0.21 m in front of the line (the old axe: 0.17 m) and the poll 3 cm behind it. Over the fist's
  width the haft is straightened onto the line.
- **Lanyard:** left out (400 vertices). It is a rigid loop hanging past the butt, and could never swing.
- **Grip:** the fist sits on the leather grip wrap, 46 mm thick after scaling. The B3 power grip passes
  `art/tools/grip_enclosure.py`'s gate only on about 31 mm: on round shafts, a 15.25 mm radius fails its
  finger wrap and 15.75 mm its 2 mm overlap limit.
  - The wrap's strands are pressed into a leather sleeve 30.6-31.4 mm across, over the handle made round
    and 30.2 mm across beneath it.
  - The strands' 776 inner and side faces, hidden under their tops, are removed, and 406 faces are turned
    outward. The gate reads inside and outside from the faces' normals; with the pressed two-sided strands
    it reported hand points 20 to 100 mm "deep".
  - The wood below the wrap is round, 31.4 mm across. Above the wrap the bare handle eases back to the
    model's 28 × 40 mm by the upper wrap.
- **Materials:** the model's base colour textures are kept, downscaled from 2048 to 1024 px: the head and
  handle share one, the leather another. They are plain images on the UVs, which the Workbench sprite
  renderer shows. The metal, roughness and normal maps are dropped.

### The Danish axe (Taylor)

- **Native size:** the FBX is in inches, and at that size the axe is 2.50 m long.
- **Scale:** ×0.5514 to **1.38 m** overall, the old Danish axe's length, so the two grips and the authored
  poses keep their reach.
- **Head:** the edge runs **0.31 m** from horn to beard (the old head's: 0.30 m), a long crescent with a
  beard sweeping down the haft. The head reaches from 1.07 m to the top, the edge 0.24 m in front of the
  haft.
  - Its proportions are a Dane axe's: edge over length is 0.22, the same as the old procedural axe's.
  - So the haft is not too short, and nothing is lengthened.
- **Frame:** as `build_danish_axe`'s.
  - The origin is at the butt's centre.
  - +Z runs up the haft (fitted over the grip zone and straightened onto that line there).
  - +Y points toward the edge. The fists hold it 0.045 m (left) and 0.275 m (right) above the butt.
- **Haft:** the model's haft is a plank, 26 mm wide and 63 mm deep at the butt, 81 mm deep under the head.
  A real Dane axe's is about 35 mm round, and a 63 mm grip would put the fingers 16 mm inside it. So the
  haft is made round:
  - over the grip zone (the butt to 0.345 m), 31 mm across on bare wood and 30.2 mm under the straps and
    bands there;
  - easing to 36 mm by 0.15 m below the head's eye (at 1.24 m), then back into the model's shape where it
    enters the eye.
  - The oval haft's rings had their vertices crowded at the ends of its depth. Made round, they left
    48-degree flats 1.3 mm inside the circle, so over the grip zone each ring's vertices are spread evenly.
- **Straps and bands:** all six are pressed into thin shells on the new haft (30.6-31.4 mm across over the
  grip zone). Their 3,804 hidden inner and side faces are removed, as on Cyril43's grip. The model as
  downloaded, at the same scale, is saved beside it (`danish_axe_as_downloaded.blend`) for the look
  check's lineup.
- **Material:** its one diffuse texture is kept, downscaled to 1024 px (the FBX carried no material).

### The sword

- **Native size:** 0.54 m overall, with the blade 0.46 m from the guard's lower face.
- **Scale:** ×1.832 so the blade runs **0.84 m** from the guard, the procedural sword's. Then:
  - the sword is 0.98 m overall (Wikipedia, "Viking sword": 84 to 105 cm overall, blades 70 to 90 cm);
  - the blade is 6.5 cm wide at the guard (the old 5.6 cm) and 7 mm thick;
  - the guard is 12 cm wide, the grip 9.2 cm long and the pommel 8.5 cm wide.
- **Frame:** as `build_sword`'s. The origin is at the fist's grip socket, on the grip's line 4.5 cm below
  the guard (as the old); +Z points to the tip; +Y runs across the blade (an edge's direction).
- **Grip:** a flat wire winding, 38 × 17 mm, round a tang.
  - A round core, 30.2 mm across, now runs from the pommel to the guard.
  - The winding is pressed into a shell 30.6-31.4 mm across on it, with 6,000 hidden inner and side faces
    removed.
  - The tang, hidden in the grip, is removed. Otherwise the enclosure gate found it first: it takes the
    first surface out from the grip's line as the grip.
- **Materials:** flat colours, since the textures are missing: steel blade, darker iron guard and pommel,
  brown leather grip.

### The axe (tim-1982, first pick)

`prepare_gear.py hand_axe viking_axe` still builds it into the same `hand_axe.blend`.
- It was scaled ×0.7328 to 0.78 m, its edge 0.19 m from horn to beard.
- Its oval haft was made round, 31 mm across, below the eye.
- Its curve put the head 6.3 cm behind the fist's line.
- It got flat colours sampled from the model's own render, since its materials are node graphs Workbench
  cannot show.
- It passed the same fist gate and had no crossings; its look check was never sent.

### The shield

- **Native size:** the rim is 1.121 m across.
- **Scale:** ×0.7246, so the rim's outer edge is **0.812 m** across, where the procedural shield's is
  (a 0.80 m board and its 6 mm rim band).
- **Scaled parts:**
  - the board is 0.755 m across and 21 mm thick;
  - the rim is 37 mm thick;
  - the boss and its plate are 0.216 m across and stand 75 mm proud of the board's mid-plane (the old boss
    79 mm).
- **Left out:** the hand-grip bar across the back, its two mounts and its winding. The Varangian's shield is
  strapped on his forearm (the Hoplite's strap socket), and the bar would pass through the arm.
- **Frame:** as `build_round_shield`'s: the origin at the board's centre, +Y out of the face (the boss
  side), +Z the board's up.
- **Material:** the model's painted base colour is kept, downscaled from 4096 to 1024 px: a white raven on
  dark red, an iron rim and boss. Workbench shows it as the texture colour, and the raven reads at game
  scale. The metal, roughness and normal maps are dropped.
- **Other boards:** `var_common.model_mesh` scales the shield uniformly so its rim stays 6 mm outside the
  requested board; the Danish axe loadout's 0.43 m board on the back gives ×1.074.

## Using them

- The Varangian's own loadout code asks for the models by name, with `varangian_hand_axe`,
  `varangian_danish_axe`, `varangian_sword` and `varangian_round_shield` in `b3/var_common.py`.
  - `VARANGIAN_GEAR=procedural`, or `var_common.GEAR["source"] = "procedural"`, gives the old meshes instead.
  - A missing prepared file stops the build with a message; it never falls back silently.
- The shared builders `build_hand_axe`, `build_danish_axe`, `build_sword` and `build_round_shield` always
  build the procedural props; their earlier `*_procedural` names still work.
  - Other units import `var_common`: the Icon Bearer (`art/icon_bearer/ib_common.py`) and the shared
    motions (`art/shared_motions/sm_common.py`). Neither asks for the models, so they never reach another
    unit's renders.
  - From be87cec until this change, the shared builders returned the models to every importer: the axe and
    the shield from be87cec, the Danish axe from b1becf1 and the sword from ccfa671. Only the Icon Bearer
    calls one, `build_sword` for its spathion, and it was pinned to `build_sword_procedural` meanwhile.
- `varangian_core_common.existing_kit` swaps the models onto `Varangian_Core.blend`'s saved props: every
  loadout's shield and weapon (its `weapon_model`).
- The review sheets name the models from the mesh (`varangian_core_common.gear_note`).
- Every state's review now shows the new gear (the full re-render below).

## Look check: the one-handed axe, 2026-09-27

- `review/one_hand_axe_gear_old_new_sheet.png` puts the old and the new gear side by side:
  - the props alone at 300 px/m and at game scale, over a 1 m bar;
  - the idle guard in the three-quarter view and game facings 1 and 3;
  - the right fist close up;
  - the strapped arm behind the shield.
- `review/idle_one_hand_axe_sheet.png` and `review/idle_one_hand_axe_game_timing_40fps.mp4` are the idle
  re-rendered with the new gear.
- `gear_check.json` holds the numbers, over all 24 idle phases:
  - **Right fist** on the grip, the enclosure gate: the new axe **passes**. Palm gap 1.27 mm; finger
    overlap at most 0.98 mm (pinky); wrap 228 degrees; knuckle row 0.0 degrees. The old procedural haft
    fails the same gate, its pinky 2.18 mm deep, over the 2 mm limit.
  - **Crossings** (intersecting triangle pairs), new as old: **none**. That covers axe and body, axe and
    arms other than the right hand, shield and body, shield and right arm, and axe and shield.
  - **Strapped left arm:** the padded left sleeve dips into the back of the board where the forearm is
    strapped, **exactly as it did with the old shield**: 20 mm past the board's mid-plane under the boss,
    which covers it, and 5 mm outside the boss, inside the board (its face is at 11 mm). Nothing shows
    through the front.
  - The face stays at least 138 mm behind the board (the old: 141 mm).

## Look check: the Danish axe, 2026-09-27

- `review/danish_axe_gear_old_new_sheet.png` puts the old and the new gear side by side (`gear_compare_danish.py`):
  - the props alone at 200 px/m and at game scale, over a 1 m bar, with Taylor's axe as downloaded;
  - the idle guard in the three-quarter view and game facings 1 and 3;
  - both fists close up;
  - the shield on his back.
- `review/idle_danish_axe_sheet.png` and `review/idle_danish_axe_game_timing_40fps.mp4` are the idle
  re-rendered with the new gear.
- `gear_check_danish.json` holds the numbers, over all 24 idle phases:
  - **Right fist**, 0.275 m up: the new axe **passes** the enclosure gate. Palm gap 1.18 mm, finger overlap
    at most 0.62 mm.
  - **Left fist**, at the butt: overlap and palm are fine (palm gap 1.11 mm, deepest finger 1.77 mm), but
    it **fails the finger-wrap criterion**. Its ring finger's proximal pad stands 3.9 mm off the haft (the
    limit is 3 mm).
    - This is the mirrored left grip's own shape, tilted 2.2 degrees on the haft. Its index sinks 1.5 mm
      while its ring stands 3.9 mm off, so no round haft satisfies both limits.
    - The old procedural haft (35 mm) fails both fists' overlap limit instead: the left ring 4.3 mm deep,
      the right pinky 3.6 mm.
  - **Crossings** (intersecting triangle pairs), new as old: **none**. That covers the axe against body,
    arms (other than the hands) and shield, and the shield against body and arms.
  - The back shield stays at least 54 mm off the body (old 54 mm).

## Look check: the sword, 2026-09-27

- `review/sword_shield_gear_old_new_sheet.png` shows the old and new gear side by side
  (`gear_compare_sword.py`): the props alone over a 1 m bar, the guard in three views, and the right fist
  close up.
- `review/idle_sword_shield_sheet.png` and `review/idle_sword_shield_game_timing_40fps.mp4` are the idle
  re-rendered with the new gear.
- `gear_check_sword.json` holds the numbers, over all 24 idle phases:
  - **Right fist**, the enclosure gate: the new sword **passes**. Palm gap 1.14 mm; finger overlap at most
    1.39 mm (pinky); wrap 248 degrees.
  - The old procedural sword fails it: its index finger sinks 3.7 mm into the old grip and guard.
  - **Crossings**, new as old: **none**. That covers the sword and the shield against body and arms, and
    against each other.
  - The strapped left sleeve meets the board's back exactly as before.
  - The face stays at least 138 mm behind the board (old 141 mm).

## Full re-render with the downloaded gear, 2026-09-27

The author wants the Varangian "wired up and ready for in-game viewing", so every state of all three
loadouts was re-rendered with the new gear, in this order:
1. the B3 attacks (`b3/var_*.py`, cee0748);
2. the walk (it rebuilds `Varangian_Core.blend` from the outfit);
3. the idle, the celebrate and the three deaths, each with its review sheet and MP4.

- **The data barely moves.** The walk, idle and celebrate poses and prop frames are unchanged: the celebrate
  differs by at most 1e-5 in rounding.
- The attacks' poses are unchanged too. Only the deaths' props change: they settle 5 to 20 mm differently on
  the ground, since their lowest points are the models'.
- `Varangian_Core.blend` keeps the procedural props. A search of the saved file finds none of the models'
  meshes, materials, images or authors.
- **The atlases** pose from the data on `Varangian_Core.blend`
  (`runtime/preview/tools/unit_varangian.py`). Its `Posing.__init__` now calls `gear_models.wear_core_kit()`,
  so they show the new gear. The prepared models must be on the machine (`gear/_source/prepared/`), and
  `VARANGIAN_GEAR=procedural` renders the old props.
  - A smoke test put 18 frames through `render_identity_sprites.py` into a scratch folder: walk, both
    blocks' contact phase, idle and death A of each loadout. The models render in Cycles with their
    textures, beside the 2026-09-26 frames of the same keys.
  - Each block's `frames.json` lists the prepared files it shows: the Danish axe loadout `danish_axe.blend`
    and `round_shield.blend`, sword and shield `sword.blend` and `round_shield.blend`, the one-handed axe
    `hand_axe.blend` and `round_shield.blend`, each with its colour images.
  - The Danish loadout's larger shield is a scaled copy of the model's mesh. It keeps Blender's `.001` name,
    since the renderer finds a prepared file by mesh name without that suffix.
  - The frames reach no nearer than 77 px to the 384 px canvas edge (the 2026-09-26 frames). The models
    change the gear's reach by a few centimetres, 2 to 3 px, so nothing clips.
- **Crossings in every state**, posed exactly as the atlas renderer poses them (`check_states.py`,
  `state_crossings.json`):
  - The sword and one-handed axe loadouts: none, in any state.
  - The Danish axe loadout: only crossings that are there with the procedural props too, on the same data
    and in the same phases (`state_crossings_procedural.json`):
    - variant 0 phase 8, the butt against the left hip (31 triangle pairs; 22 before);
    - the celebrate's phases 7 to 12, the back shield against the body (21; 8 before);
    - deaths A and B phases 9 to 11, and C phases 11 and 12, the shield falling from his back through the
      falling body and arms (fixed in the second re-render below);
    - death C phases 6 and 7, the axe against the arms (fixed below).

## Second re-render: steel and the Danish deaths, 2026-09-27

Every state of all three loadouts was re-rendered again, in the same order, with the steel helmet and mail
(below) and new drops for the Danish loadout's deaths.
- **The Danish deaths' drops** (`varangian_deaths.DANISH_DROP`) were searched for paths that cross neither
  the falling body nor the arms in any phase. Each drop is an offset from where the prop lets go (x toward
  his left, y behind him) and the phases it takes to land:
  - the back shield in deaths A and B: (0.86, 0.40) m in 5 phases, where it was (0.86, -0.18) m in 6;
  - the back shield in death C: (0.86, 0.00) m in 6 phases;
  - the axe in death C: (-0.75, -0.25) m in 4 phases, where it was (-0.55, -0.25) m in 6.
  - The other loadouts' drops are unchanged, and every death's checks now record its drops.
- **The data:** the B3 attacks, the walk, the idle and the celebrate come out identical. In the deaths only the
  Danish props' paths change.
- **Crossings** (`state_crossings.json`): none in any state of the sword and one-handed axe loadouts, and none
  in the Danish deaths. Two small Danish ones remain from before the new gear:
  - variant 0 phase 8, the butt against the left hip (31 pairs);
  - the celebrate's phases 7 to 12, the back shield against the body (21 pairs).
  - In deaths A and B the fingers still touch the haft in phase 6, as they open just after letting go.
- The saved `Varangian_Core.blend` holds none of the models' data, and the helmet and mail keep their own
  values (checked in Blender).

## Third re-render: the lamellar toned down, the Danish celebrate, 2026-09-27

The lead's decisions: keep the helmet at 0.9/0.3, and tone Sol's lamellar down so it stops blowing out into white
blocks. The Danish celebrate's back shield is fixed in the same pass, so all three loadouts are re-rendered once.
- **The lamellar and shoulder guards** (`gear_models.TAME`): metallic 0.6, roughness 0.5 and half their base colour
  (in Cycles only), at render time like the helmet, on the atlas path (`Posing`) and in the reviews.
  - These are the Cataphract rider's values (88df4d4), except the roughness: 0.45 there left a 5 px patch here.
  - Over four poses (idle, celebrate, melee contact, walk) and eight facings at game scale, the plates had
    412 blown pixels of 6,821, in patches of up to 14 px. They now have none (`review/helmet_steel_sheet.png`).
- **The Danish celebrate:** in the cheer's arch the back shield's lower half met his seat. It now swings out
  about its top edge, just far enough to clear: 1 degree in phases 6-12 and 0.5 in phase 13
  (`varangian_celebrate.clear_back_shield`; the celebrate's checks record it). Its crossings went from 21 pairs to 0.
- **Crossings** (`state_crossings.json`): none in any state, except the Danish axe's butt at variant 0 phase 8
  (31 pairs). That is a 5 mm graze at the left hip, 0.3 px at game scale. Fixing it would mean re-solving the B3
  chop, so it is left.
- **The data:** unchanged except the Danish celebrate's shield in phases 6-13. The saved
  `Varangian_Core.blend` keeps Sol's own values for the helmet, mail, lamellar and shoulder guards (checked in
  Blender).

## Steel helmet and mail, 2026-09-27

The author: "All the troops helmets should look metallic, I see we haven't got them all with that steel shien."
- `gear_models.steel_look()` makes the helmet bowl (`Sol_Varangian_Helmet`), its mail skirt (`mail.001`), and the
  mail gorget and front-slit liner at the neck (`mail`) polished steel at render time: metallic 0.9, roughness 0.3.
  - It sets both the Principled BSDF values, which Cycles renders the in-game atlases from, and the materials'
    display values, which Workbench renders the reviews from. Their colours and textures are kept.
  - `var_common.varangian_look()` also turns Workbench's specular highlight on for the reviews, in the
    Varangian's own processes only.
  - With the highlight on, Workbench's default display roughness (0.4) made cloth and skin glossy. So
    `gear_models.review_look()` gives every other material its Cycles metallic and roughness for display,
    or matte (0, 0.8) where a texture drives them. The lamellar plates now show as the metal they are
    in the atlases.
  - The outfit .blend is never edited, and `strip_models()` takes the steel off before any save.
- Who calls it: the B3 kits, the core kits (`make_kit`, `existing_kit`), and the atlas renderer's `Posing`.
- Their own values were: helmet 0.88/0.26 in Cycles (Sol's steel already), the mail 0.45/0.70, and 0/0.4 on
  display for all three.
- `review/helmet_steel_sheet.png` shows the look check, before and after (`helmet_steel_look.py`,
  `helmet_steel_sheet.py`, numbers in `helmet_steel.json`):
  - idle phase 1 at game facings 1, 3, 5 and 7, as the atlas poses it;
  - the in-game sprite in Cycles with the sprite lights at 57.37 px/m, 1:1 and the head at 4x;
  - the review look in Workbench;
  - close-ups at 640 px/m.
- **In-game (Cycles):**
  - The helmet barely changes, since it was already steel.
  - The mail turns darker, by about 13 of 255 levels on average, with sharper ring glints.
  - The helmet's glint clips: 24 of its 415 pixels in four facings reach 250 or more, both before and after.
    - That is a 4-9 pixel glint per frame, not a white blob.
    - Raising the roughness to 0.45 leaves it unchanged, because it is the sprite fill light's reflection.
    - No pixel clips only at roughness 0.7, or 0.6 with the helmet's colour 20 % darker. That reads as satin,
      not polished, so it is not used (`STEEL` is one constant to change).
  - The mail clips 1 pixel in four facings.
- **Reviews (Workbench):** the helmet was flat grey and is now dark polished steel with a highlight. 5 of its 413
  pixels reach 250 or more in four facings.
- Sol's lamellar plates and shoulder guards (0.80-0.83 metallic, roughness 0.30-0.36) are left as they are. At game
  scale in Cycles they clip far more than the helmet: 121 of 1,740 pixels over eight facings; roughness 0.7 would
  bring that to 4.

## The armour: nordwar's "Viking lamellar armor", 2026-09-27 (review, not yet in any re-render)

The author: "Well, I just downloaded something else actually that might work for the full body" / "I have a
Viking lamellar armor" / "If we could use that, none if it's animated but it has all the equipment we'd need from
head to tow" (DESIGN.md).
- **Source:** `viking-lamellar-armor.zip` (Downloads, 100.8 MB, SHA-256 `bed787be...4149`), unzipped to the
  git-ignored `_source/nordwar_armour/`.
  - Its `source/model.zip` holds `model/model.dae` (Collada) and the maps; `import_dae.py` saves it as a .blend.
  - Page https://sketchfab.com/3d-models/viking-lamellar-armor-297c2536534c4045aa0be028d10d39d4 by nordwar
    (https://sketchfab.com/nordwar), 16,973 faces.
  - Licence CC BY 4.0: the lead checked it through the Sketchfab API ("CC Attribution", slug "by"), and the zip's
    Zone.Identifier points to Sketchfab's archive for the same model. Registered as `varangian_armour`, verified,
    in `tools/release/third_party_models.json`; credited in `CREDITS.md`.
- **The model:** three meshes in a static A-pose at 1/90 scale, facing +Y: `Helmet` (1,898 faces), `Torso` (6,897)
  and `Gauntlets_Boots` (8,178), with albedo, metallic, roughness and normal maps each.
  - The helmet: spiked, a spectacle guard and a mail veil. The torso: lamellar over a quilted gambeson,
    pauldrons, baldric, belt and trousers. The rest: gloves, vambraces with splints, boots with greaves.
- **Fitting (`prepare_armour.py`, to `_source/prepared/varangian_armour.blend` and its `.json`):**
  - x90, turned to face -Y and set on his ground. At that size its arms and legs match his bones. Its torso and
    head are about 10 cm taller than his body's.
  - Its joints (`JOINTS_L`, from its pieces' axes; the spine, neck and head by height) give each of his bones a
    target. Each bone turns onto the armour's limb and stretches along its own length only: the spine
    1.11-1.22, the arms 0.96-1.02, the legs 0.98-1.03, and the head evenly 1.11, so the helmet keeps its shape.
  - His body, skinned to those targets, takes the armour's A-pose. Each armour vertex takes the weights of the
    nearest point of that posed body within its own limb, his hands left out, so a vambrace hanging by the hip
    takes no hip weight.
  - The weights are smoothed along the armour. Pieces under 15 cm across take their mean and move rigidly. The
    torso's own pieces near the middle (cuirass, belt, collar, baldric) take no arm weight, so they stay on
    the body when he raises an arm.
  - Every vertex then goes back to his rest pose through the inverse of its blended bone matrix. The round
    trip is exact (0.0 mm).
  - The gloves (37 pieces, 1,291 vertices, every piece centred past a wrist) are left out: their fingers are
    rigid and open and could not take the B3 power grip. His own hands stay, in the gloves' leather
    (`GLOVE` in `armour.py`: the BG map's mean colour).
  - The helmet sits on his own head (`helmet_fit`). The author rejected the first sheet: "The Varangian Guard
    has not face or head." / "You just replaced the body with the armor".
    - It is turned 11.06 degrees as his head is at rest, and its spectacle guard's eye holes are centred on his
      eyes.
    - Scale, depth and height were searched until none of his head's, eyes' or brows' points come through its
      bowl, band or guard: scale 0.97 (his eye spacing alone gives 0.965), the guard 3.5 cm in front of his
      eye centres, 0 points through.
    - The bowl, band and guard (1,019 vertices) move rigidly with his head. The mail veil hangs where the
      model has it and blends down to the torso's fit at its lower edge.
  - Maps at 1,024 px. The metal follows its own metallic maps: the helmet 0.9/0.3, the lamellar, splints
    and fittings 0.6/0.45; elsewhere its own roughness.
- **Wearing it (`armour.py`, render time only):** `wear_armour()` links the prepared pieces to his rig
  (Armature modifiers) and hides the outfit's coat, plates, helmet, mail, sleeves and buckle. He wears it over
  his own body. The author: "Keep his own head, face, eyes and neck visible inside the helmet" / "Anywhere the
  armour leaves a gap (neck, collar, wrists, the face) must show him, not empty space."
  - A Mask modifier on each of his body meshes hides only what the armour covers whole: his torso, arms and
    legs, which would come through it.
  - His head mesh (head, face, ears and neck), his eyes and brows, and his hands always show. The only
    exception is a point that comes out through the armour: armour within 8 cm under it, before its own
    mesh's far side, and none within 3.5 cm over it. At rest that is 29 of the head's 1,603 vertices.
  - His model has no hair or beard: a bald head with brows.
  - His wrists (the arms mesh within 8 cm of the hand bones) show wherever the game's camera sees them past
    the armour, face by face. The views are 30 degrees down, plus 15 and 45 for his motion, from 16 sides.
  - His body mesh's neck opening dips in a notch at the front, up to 7 cm below his head mesh's neck. Sol's
    outfit covered it with its mail front-slit liner; the collar's opening showed it as a black hole.
    `throat()` closes it with his skin: 11 columns bridging the two meshes, weighted between them.
  - His body mesh stays hidden at the collar: it lies on the collar's own surface there, and when shown it
    flickered through it.
  - Shown: the head 1,574 vertices, all eyes and brows, the arms 2,032 of 3,315 (hands and wrists); the body,
    legs and feet none.
  - `strip_armour()` undoes all of it before any save. None of the render inputs (`gear_models.py`,
    `unit_varangian.py`, the data) wear it yet.
- **Checks (`armour_check.py`, `armour_crossings.json`, every state posed as the atlas poses it):**
  - Nothing comes through a shield's front: 0 armour vertices in front of the board's face or the boss's
    dome, in every state. The strapped left vambrace reaches into the boss's hollow, under its dome.
  - The sword's grip end below the fist touches the right sleeve's cuff at the wrist: 4-26 triangle pairs.
    The one-handed axe's butt brushes the forearm in death C phase 6 (12 pairs, just after the release).
  - The Danish back shield clears the armour in every state except death C phase 11: 172 pairs as it falls.
    The drop was searched against the body, and the armour is bulkier. This is to redo with the armour in
    the full re-render.
  - His shown head against the helmet (`body_through`, `CC0_Head_Only/Helmet`): at most 3 points through in
    any living state, and 13 at the end of death C, lying down. So the helmet and veil do not clip into his
    face.
  - His head against his arms' armour (`CC0_Head_Only/Torso` and `/BG`): 11 points in the shield loadouts'
    idle, and 66 in the Danish idle, at his mouth, where his forearm crosses in front of it.
  - In some melee and celebrate phases his raised arm's sleeve and vambrace pass through his face: up to 457
    points (Danish celebrate phase 13) and 388 (sword and shield melee 0 phase 3). They are thicker than his
    bare arms.
  - His hands and wrists against the armour (`Male_Peasant_Arms/Torso`, `/BG` and `/Helmet`). In the living
    states: at most 49, 32 and 7 points. In the deaths: up to 428 against the torso (Danish deaths A and B,
    where his hands lie on his body) and 59 against the vambraces.
  - The poses are render inputs, so this waits for the full re-render.
- **Metal at game scale (`armour_review.json`):** in all game-scale frames of the review, the helmet has 5
  blown pixels of 2,977, each a single pixel. The lamellar and gambeson (22,361 px) and the boots, splints and
  vambraces (9,905 px) have none.
- **Review (`review/armour_review_sheet.png`, `armour_review.py`, `armour_review_sheet.py`):** in Cycles with the
  sprite rig, as the atlas renders it:
  - each loadout's idle guard from the front, his right side and the back at 57.37 px/m, beside the front as he
    looks now;
  - a melee contact, a celebrate peak and a death's end per loadout;
  - a close-up at 400 px/m;
  - his face under the helmet at 900 px/m, front and three-quarter;
  - his face at game scale (6x), front and three-quarter per loadout;
  - his weapon hand and wrist at 600 px/m per loadout.
  - The full re-render waits for the author's OK on this sheet.

## Commands

From the repository root, one Blender process at a time
(`run_blender.ps1`: headless Blender 4.4, `-t 2`, `--factory-startup`, BelowNormal priority).

```powershell
pwsh -File art/varangian/gear/run_blender.ps1 -Script art/varangian/gear/import_fbx.py -Tag import_axe -ScriptArgs art/varangian/gear/_source/cyril43_axe/source/axe.fbx
pwsh -File art/varangian/gear/run_blender.ps1 -Blend art/varangian/gear/_source/cyril43_axe/source/axe.blend -Script art/varangian/gear/prepare_gear.py -Tag prepare_axe -ScriptArgs hand_axe
pwsh -File art/varangian/gear/run_blender.ps1 -Blend art/varangian/gear/_source/Shield.blend -Script art/varangian/gear/prepare_gear.py -Tag prepare_shield -ScriptArgs round_shield
pwsh -File art/varangian/gear/run_blender.ps1 -Blend art/varangian/Varangian_Core.blend -Script art/varangian/gear/gear_compare.py -Tag gear_compare
py -3 art/varangian/varangian_core_sheet.py one_hand_axe_gear_old_new
pwsh -File art/varangian/gear/run_blender.ps1 -Blend art/varangian/Varangian_Core.blend -Script art/varangian/varangian_idle.py -Tag idle_review -ScriptArgs "review_only,one_hand_axe"
py -3 art/varangian/varangian_core_sheet.py idle_one_hand_axe
pwsh -File art/varangian/gear/run_blender.ps1 -Script art/varangian/gear/import_fbx.py -Tag import_taylor -ScriptArgs art/varangian/gear/_source/taylor_axe/source/Axe_Mesh.FBX
pwsh -File art/varangian/gear/run_blender.ps1 -Blend art/varangian/gear/_source/taylor_axe/source/Axe_Mesh.blend -Script art/varangian/gear/prepare_gear.py -Tag prepare_taylor -ScriptArgs danish_axe
pwsh -File art/varangian/gear/run_blender.ps1 -Blend art/varangian/Varangian_Core.blend -Script art/varangian/gear/gear_compare_danish.py -Tag gear_compare_danish
py -3 art/varangian/varangian_core_sheet.py danish_axe_gear_old_new
pwsh -File art/varangian/gear/run_blender.ps1 -Blend art/varangian/Varangian_Core.blend -Script art/varangian/varangian_idle.py -Tag idle_danish_review -ScriptArgs "review_only,danish_axe"
py -3 art/varangian/varangian_core_sheet.py idle_danish_axe
pwsh -File art/varangian/gear/run_blender.ps1 -Script art/varangian/gear/import_fbx.py -Tag import_sword -ScriptArgs art/varangian/gear/_source/viking_sword/Viking-Sword-fbx.fbx
pwsh -File art/varangian/gear/run_blender.ps1 -Blend art/varangian/gear/_source/viking_sword/Viking-Sword-fbx.blend -Script art/varangian/gear/prepare_gear.py -Tag prepare_sword -ScriptArgs sword
pwsh -File art/varangian/gear/run_blender.ps1 -Blend art/varangian/Varangian_Core.blend -Script art/varangian/gear/gear_compare_sword.py -Tag gear_compare_sword
py -3 art/varangian/varangian_core_sheet.py sword_shield_gear_old_new
pwsh -File art/varangian/gear/run_blender.ps1 -Blend art/varangian/Varangian_Core.blend -Script art/varangian/varangian_idle.py -Tag idle_sword_review -ScriptArgs "review_only,sword_shield"
py -3 art/varangian/varangian_core_sheet.py idle_sword_shield
```

The full re-render, in order (each core script saves `Varangian_Core.blend`, stripping the models first):

```powershell
foreach ($b in 'var_one_hand_axe','var_sword_shield','var_danish_axe') { pwsh -File art/varangian/gear/run_blender.ps1 -Blend art/outfits/outfit_varangian.blend -Script "art/varangian/b3/$b.py" -Tag "b3_$b" }
py -3 art/varangian/b3/var_sheet.py one_hand_axe; py -3 art/varangian/b3/var_sheet.py sword_shield; py -3 art/varangian/b3/var_sheet.py danish_axe; py -3 art/varangian/b3/var_sheet.py danish_axe hands
pwsh -File art/varangian/gear/run_blender.ps1 -Blend art/outfits/outfit_varangian.blend -Script art/varangian/varangian_walk.py -Tag core_walk
foreach ($s in 'idle','celebrate','deaths') { pwsh -File art/varangian/gear/run_blender.ps1 -Blend art/varangian/Varangian_Core.blend -Script "art/varangian/varangian_$s.py" -Tag "core_$s" }
foreach ($s in 'walk','idle','celebrate','deaths') { foreach ($l in 'danish_axe','sword_shield','one_hand_axe') { py -3 art/varangian/varangian_core_sheet.py "$($s)_$l" } }
pwsh -File art/varangian/gear/run_blender.ps1 -Blend art/varangian/Varangian_Core.blend -Script art/varangian/gear/check_states.py -Tag check_states
```

The steel look check (`-ScriptArgs sweep` first for the roughness sweep):

```powershell
pwsh -File art/varangian/gear/run_blender.ps1 -Blend art/varangian/Varangian_Core.blend -Script art/varangian/gear/helmet_steel_look.py -Tag helmet_steel
py -3 art/varangian/gear/helmet_steel_sheet.py; py -3 art/varangian/varangian_core_sheet.py helmet_steel
```

The armour (`viking-lamellar-armor.zip` unzipped to `_source/nordwar_armour/`, then its `source/model.zip` into
`_source/nordwar_armour/source/`):

```powershell
pwsh -File art/varangian/gear/run_blender.ps1 -Script art/varangian/gear/import_dae.py -Tag import_armour -ScriptArgs art/varangian/gear/_source/nordwar_armour/source/model/model.dae
pwsh -File art/varangian/gear/run_blender.ps1 -Blend art/varangian/Varangian_Core.blend -Script art/varangian/gear/prepare_armour.py -Tag prepare_armour
pwsh -File art/varangian/gear/run_blender.ps1 -Blend art/varangian/Varangian_Core.blend -Script art/varangian/gear/armour_check.py -Tag armour_check
pwsh -File art/varangian/gear/run_blender.ps1 -Blend art/varangian/Varangian_Core.blend -Script art/varangian/gear/armour_review.py -Tag armour_review
py -3 art/varangian/gear/armour_review_sheet.py; py -3 art/varangian/varangian_core_sheet.py armour_review
```

- `axe(1).zip` is unzipped to `gear/_source/cyril43_axe/`.
- `axe.zip` is unzipped to `gear/_source/taylor_axe/` with 7-Zip, and then its nested `.rar.rar`.
- `inspect_source.py`, `inspect_nodes.py` and `preview_source.py` dump and render a source `.blend` read
  only, into `art/varangian/_scratch/`.
