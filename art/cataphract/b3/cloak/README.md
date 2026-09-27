# Cataphract: the team-coloured cloak (cataphract-helper, 2026-09-27, for the author's review)

The author: "Can we give the cataphract a team colored cloak?" It is **opt-in and not in the game**: new files
in this folder only. `cat_common.py`, the builders and the atlas's unit module (`runtime/preview/tools/
unit_cataphract.py`) are unchanged, and no atlas input changes before the author's OK. The review sheet is
`review/cat_cloak_review.png`, its numbers are in `data/cloak.json`.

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
- His other gear is unchanged: sheffrator's face-mask helmet and its team plume, the barding, the ornate mace or
  the lance with its triangular team pennon.

## The cloth (`cat_cloak.py`)

Semi-rigid, like the barding's skirt:
- **The grid:** 19 x 15 nodes, the top row pinned.
- **The dynamics:** position-based, with Verlet steps at 480 a second: gravity and air damping (10 per second).
  Distance constraints along the rows and the columns keep it from stretching; the diagonals resist shear; over
  every second node it resists bending a little.
- **Friction:** where the cloth rests, it loses its speed (25 per second). A push out of a collider moves a node
  but never throws it.
- **Its shape:** a 2 Hz spring pulls every node toward the cloak's drape at rest (settled on the rider and the
  horse at rest), as the rider's chest carries the part on his back and the horse's back carries the part on the
  croup. Gravity and the motion make it lag and sway about that shape.

**What it meets**, measured at every sample of a state:
- the rider's back and shoulders: depth fields seen from behind and from above, carried by his chest;
- the horse, its barding's shell and skirt, the saddle and his legs: a height field seen from above, carried by the
  horse's back. Each field is grown by a cell or two, so a face between two nodes clears a ridge (the cantle)
  under it;
- the ground;
- capsules for the weapon (the cloth kept 5 cm from a shaft's axis, so it drapes over the lance) and the plume;
- in a death, also the helmet.

**Timing:**
- **Loops** (walk, gallop, idle, melee): driven by a periodic fit of the samples (as the barding), run 12 times
  round after a still settle, the last kept. The small drift between its start and end is spread over the cycle,
  so the loop joins exactly.
- **A death:** runs through its phases in order from a settled start, without the shape spring, so the cloak falls
  with him. It streams behind as he is thrown and lies spread on the ground beyond his head.

`unit_cataphract_cloak.py` is `unit_cataphract` with the cloak on every frame: each group (a state and a family,
or a death) is simulated once over its frames in time order, as the atlas poses them. `render_cloak_frames.py`
runs `render_identity_sprites.py` with it (`--unit cataphract_cloak`), into this folder's `_work/`.

## The review (`build_review.ps1`)

Rendered as the atlas renders (Cycles, the sprite rig's camera and light, beauty and mask passes), "now" and with
the cloak, at game scale:
- idle, walk and gallop at facings 1, 3, 6 and 7;
- family A's melee (the blow cocked back, and struck) and family B's (the thrust held);
- death A (thrown, down, lying).

Then:
- finished and packed into two test atlases (20 frames each) with the team mask kept at 0.76;
- TeamMaskChecks run on both (`teammask/` compiles `runtime/units/checks/TeamMaskChecks.cs` unchanged);
- a frame with the cloak tinted red and blue by the game's shader equation (the game's palettes 1 and 2);
- Cycles close-ups from behind and in the three-quarter view (`cloak_review.py closeups`).

**Checks** (`data/cloak.json`, every frame of each group on the sheet, made in the render processes):
- **Crossings, triangle pairs, worst frame:**
  - 0 with the horse, the barding's shell and skirt, the plume, the pennon, the weapon and the saddle;
  - none with the rider in the idle, the walk and the gallop;
  - in each melee, one frame where his right shoulder rises into the neckline (48 at melee A phase 6, 22 at melee B
    phase 13);
  - in death A as he lands (phase 16), 150 with his back and 171 with the aventail pressing the cloak's top.
- **Motion:** the hem moves at most 8 mm between the idle's phases; walk 50, gallop 108, melee 211 mm.
- **Team mask:** 1,761 red pixels now, 27,134 with the cloak. Both PASS (the mask pages agree with their manifests).

`cloak_review.py states` and `cloak_review.py deaths` check every group of both families the same way, into
`_work/checks/`.

## After the author's OK (not done)

- The cloak goes into the atlas, either by rendering the Cataphract's blocks with `--unit cataphract_cloak` or by
  moving it into `cat_common`.
- The celebrate is simulated in order from its start, like a death, but it has not been reviewed.
- The DESIGN.md line is the lead's.
