# R47 bigger lance ornaments with cloth physics, 2026-10-05

Author on R46: "Excellent, I like both. Make them a bit bigger, especially the
tassel one, and they must have cloth physics." Then: "Bigger tassel, the
pennons are good."

`ornaments.py` reuses R46's masks, materials and `Pennon_Team_Color` node and
replaces the hand-made waves with physics, following the Cataphract R54 cape
and plume solvers (shcde-byzantine-mod `art/cataphract/review/canter_headwind_r54`),
because Blender cloth's wind acts along face normals only and coarse free
cloth folds into bundles there:

- pennons: position-based cloth grid pinned along the hoist; gravity, drag
  toward the relative wind plus face pressure, Laplacian damping,
  stretch/shear/bend constraints, tethers to the hoist;
- tassel: the knop is a pendulum on its cord; 72 strands are chains rooted
  on the wrap, with root stiffness keeping the fan;
- both collide with the lance (shaft 2 cm, socket 2.8 cm, head 3.6 cm radius).

Two states, 200 frames at 40 fps x 10 substeps: standing (1 m/s breeze,
flutter) and riding (6 m/s canter headwind; the rider faces -Y). These are
settled previews; the animation pass will drive the same solvers with the
animated lance per action, looping as the Cataphract cape does.

Sizes: swallow-tail 0.36 x 0.80 m, streamer 0.30 x 1.30 m, tassel 0.42 m
strands (R46 0.19) under a 3.2 cm knop and 2.4 cm wrap.

The first full run was stopped by Claude Code for low system memory after the
swallow-tail's standing state (rendered: it hangs limp along the sloping
shaft). After "the pennons are good", only the tassel was re-run
(`-ScriptArgs only=C_tassel`, receipt `render_receipt_C_tassel.json`):
standing, knop 11 deg from vertical and strands 26 deg back; riding, knop
51 deg and strands 73 deg back.

    pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/mameluke/design_r47/render.py -Tag mameluke_r47_tassel -ScriptArgs only=C_tassel
    py -3 art/mameluke/design_r47/compose.py render_receipt_C_tassel.json

Boards on D: `design_r47/C_tassel_{standing,riding}_all_palettes.jpg`,
`mounted_red_C_tassel.jpg`. No scene saved, nothing installed.
