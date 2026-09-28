# Cataphract: the team-coloured cloak and the long teardrop shield (cataphract-helper, 2026-09-27, for the author's review)

The author: "Can we give the cataphract a team colored cloak?", and of sheffrator's set: "it also had a long shield
which I wanted for the Ctaphract" (DESIGN.md). Both are **opt-in and not in the game**: new files in this folder
only. `cat_common.py`, the builders and the atlas's unit module (`runtime/preview/tools/unit_cataphract.py`) are
unchanged, and no atlas input changes before the author's OK. The review sheet is `review/cat_cloak_review.png`,
its numbers are in `data/cloak.json`.

## The cloak

- **A chlamys:** pinned by a gold brooch on the right shoulder, so the weapon arm (the mace or the lance) stays
  free. It hangs from the shoulders down the back and falls over the saddle's cantle onto the horse's croup:
  1.17 m long, 0.52 m round the neckline, widening to 1 m at the hem. The neckline runs from the top of the right
  shoulder across the upper back, under the aventail's hem, to the top of the left shoulder. Its pins ride the chest
  (`spine_03`) and, toward the shoulders, the collarbones, 2 cm off the coat.
- **Team colour:** all the cloth, like the plume and the pennon. Its material `Cataphract_Cloak_Team` and its
  object carry `team_colour = 1`. It renders neutral (albedo 0.67, the atlas's colour pass), and
  `render_identity_sprites.py`'s mask pass marks it red. The atlas is packed with `--preserve-team-colour
  --team-mask-strength 0.76`. `Cloak.tint(rgb)` shows it in a team's colour as the game would, for the close-ups.
- **The brooch:** a gold disc, 64 mm across, on the front of the right shoulder, riding the collarbone; metal at
  the metal standard (metallic 0.9, roughness 0.3).

## The shield

- **The model:** the long teardrop shield of sheffrator's "Medieval mace, shield and helmet." (Sketchfab,
  CC BY 4.0; the set whose helmet he wears; CREDITS.md, `tools/release/third_party_models.json`
  `sheffrator_shield`). `prepare_shield.py` makes it from the git-ignored copy in `../gear/_source/sheffrator/`
  into `../gear/_source/prepared/shield.blend` and `shield.json`, as `../gear/prepare_helmet.py` made the helmet.
  Nothing made from the model is committed.
- **Our changes:** the two long loose straps hanging down its back (and the small keeper at one's end) removed,
  as they would swing into his leg; rescaled to 1.30 m; the painted face team colour (neutral albedo 0.67,
  `team_colour = 1` on its material `Cataphract_Shield_Team`, so the mask pass marks it); the boss, the rim clips,
  the buckle and the rivets steel at the metal standard; the back, the arm pad and the straps leather. It has no
  colour map: each colour is multiplied by its ambient-occlusion map, as cavalry did for the helmet, and its normal
  map is kept.
- **The carry** (`cat_shield.py`): on his left arm in every state. The rein fist is moved 0.18 m out to his left
  and 0.05 m down (the saddle's frame) and the arm solved again at the ride's rein swivel, so the forearm runs
  outside his thigh; the reins run to the moved fist. The shield is fitted once in the seated pose (the arm pad at
  three quarters of the forearm, 0.12 m out from its axis; the face turned out to his left and a little forward and
  up, so the board leans in at the top and the point hangs out over the barding) and then carried by the forearm:
  at the same point along it, turned with the saddle and by half the turn of the forearm's line. The lance stays
  couched under his right arm.
- **The length:** the longest that fits him on the horse in 5 cm steps: at 1.35 m the point touches the barding's
  skirt at the horse's shoulder in the gallop; at 1.30 m its lower third clears the skirt by 6 mm.
- **In a death** it drops from his arm when he lets go of the reins (cat_deaths' timing: A after phase 8, B after
  4), with the arm's speed and the least throw out to his left that keeps it clear of the horse, its barding and
  saddle, the reins, the rider, the mace, the arrow and the blood in every later phase (3.0 and 2.5 m/s), and comes
  to rest face up on the ground (`cat_deaths.drop`, as the mace).

`unit_cataphract_cloak.py` is `unit_cataphract` with the shield's rein fist on every frame (in a death, in
`cat_deaths`' own order, before the arms let go and the fall eases from them), the shield, and the cloak.

## The cloth (`cat_cloak.py`)

Semi-rigid, like the barding's skirt:
- **The grid:** 19 x 15 nodes, the top row pinned.
- **The dynamics:** position-based, with Verlet steps at 480 a second: gravity and air damping (10 per second).
  Distance constraints along the rows and the columns keep it from stretching; the diagonals resist shear; over
  every second node it resists bending a little.
- **Friction:** where the cloth rests, it loses its speed (25 per second). A push out of a collider moves a node
  but never throws it.
- **Its shape:** a 2 Hz spring pulls every node toward the cloak's drape at rest (settled on the rider, the shield
  and the horse at rest), as the rider's chest carries the part on his back and the horse's back carries the part
  on the croup. Gravity and the motion make it lag and sway about that shape.

**What it meets**, measured at every sample of a state:
- the rider's back and shoulders: depth fields seen from behind and from above, carried by his chest;
- the horse, its barding's shell and skirt, the saddle and his legs: a height field seen from above, carried by the
  horse's back. Each field is grown by a cell or two, so a face between two nodes clears a ridge (the cantle)
  under it;
- the shield: its board's outline in its plane and the depth from its boss to its straps, 4 cm round both; a node
  inside goes out the nearest way (in front of it, behind it or past its rim), so the cloak's left edge drapes
  behind or over it and a face between two nodes clears its rim;
- the ground;
- capsules for the weapon (the cloth kept 5 cm from a shaft's axis, so it drapes over the lance) and the plume;
- in a death, also the helmet.

**Timing:**
- **Loops** (walk, gallop, idle, melee): driven by a periodic fit of the samples (as the barding), run 12 times
  round after a still settle, the last kept. The small drift between its start and end is spread over the cycle,
  so the loop joins exactly.
- **A death:** runs through its phases in order from a settled start, without the shape spring, so the cloak falls
  with him. It streams behind as he is thrown and lies spread on the ground beyond his head.

`render_cloak_frames.py` runs `render_identity_sprites.py` with `unit_cataphract_cloak` (`--unit
cataphract_cloak`), into this folder's `_work/`.

## The review (`build_review.ps1`)

Needs `../gear/_source/prepared/shield.blend`: run `prepare_shield.py` first after a fresh download (its
docstring has the command). Rendered as the atlas renders (Cycles, the sprite rig's camera and light, beauty and
mask passes), "now" and with the cloak and the shield, at game scale:
- idle at facings 1, 3, 6 and 7; walk and gallop also at facing 5 (his left side, the shield's face);
- family A's melee (the blow cocked back, and struck) and family B's (the thrust held);
- death A (the shield let go, thrown, down, lying).

Then:
- finished and packed into two test atlases (23 frames each) with the team mask kept at 0.76;
- TeamMaskChecks run on both (`teammask/` compiles `runtime/units/checks/TeamMaskChecks.cs` unchanged);
- two frames with the cloak and the shield tinted red and blue by the game's shader equation (the game's palettes
  1 and 2): the back and his left side, and the neutral colour pass and the mask beside them;
- Cycles close-ups from behind, in the three-quarter view and of the shield from his left, in palette 1 and the
  shield also in palette 2 (`cloak_review.py closeups`).

**Checks** (`data/cloak.json`): the sheet's groups as rendered, in the render processes (`_work/checks/`); every
group of both families, including the celebrate and death B, with `cloak_review.py states` and `cloak_review.py
deaths` (`_work/checks_all/`). Crossings are triangle pairs, worst frame:
- **The shield:** 0 with the horse, the barding's shell and skirt, the saddle, the reins, the weapon, the pennon,
  the plume, the helmet, the cloak and every part of him, in every frame of every group; in the deaths also 0 with
  the arrow and the blood, and it lies on the ground.
- **The cloak:** 0 with the horse, the barding, the plume, the pennon, the weapon, the saddle and the shield; none
  with the rider in the idle, the walk and the gallop; in each melee one frame where his right shoulder rises into
  the neckline (48 at melee A phase 6, 22 at melee B phase 13, as before the shield); in death A as he lands
  (phase 16), 86 with his body and 184 with the aventail pressing the cloak's top.
- **The rein arm:** the wrist bends at most 26 deg (the melee), 13 deg in the ride and the idle.

## On the Kenchoo build (2026-09-27)

The Cataphract in the game rides the Kenchoo horse (`runtime/preview/tools/unit_cataphract_kenchoo.py`), so the
cloak and the shield go in there: `CLOAK_AND_SHIELD = True` puts `unit_cataphract_cloak.CloakShield` on its posing
(`Posing` here is the same mixin on `unit_cataphract`'s). Every pass of the Kenchoo atlas poses through it: the
beauty and team mask (`render_identity_sprites.py --unit cataphract_kenchoo`), the four coats
(`render_direct_delta_pass.py`) and the gold IDs (`render_lamellar_masks.py`), where both are black occluders. The
cloth can differ by a hair between processes, so the first pass to simulate a group writes it to
`runtime/preview/out/cataphract_kenchoo/cloth_cache/` (named by the inputs' hash) and every later pass reads it.
The cloak's neckline and the rider's fields move with his neck (`ANCHOR`): the Kenchoo sits him 75 mm lower.

Checked on the Kenchoo with its barding room and his legs riding outside it (`art/cataphract/b3/kenchoo_barding.py`),
every frame of both families' idle, walk, gallop, melee and celebrate and both deaths: the shield 0 crossings with
everything; the cloak 0 with the horse, the barding, the saddle, the plume, the pennon, the weapon and the shield.
With the rider the cloak meets his shoulder at the neckline in one melee frame each (52 and 22, as on the
Quaternius) and, as he lands in the deaths, his aventail (108 and 57) and his body (8 and 120). The shield keeps its
1.30 m; its face turns up a little more (`CARRY` normal 0.16, from 0.10) so its lower half clears his wider left leg
in melee A's wind-up, 16 cm off the skirt in the gallop. In the deaths it is flung clear at 2.5 m/s.

## Still open

- The celebrate is checked (both families) but not on the sheet.
- The DESIGN.md lines are the lead's.
