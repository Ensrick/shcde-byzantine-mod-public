# Sentinel painted team shield R9

Request: use the accepted second round shield, with team color instead of the
wooden surface. R8 shield shape/back fit accepted by "That's good"; its original
brown face finish is to be replaced. Team paint finish pending review.
Baseline: ../round_shield_r8/Sentinel_Alternate_Back_Shield_R8.blend,
SHA256 e67988a129884cf1662c9335bdc17f56fc4ab607788a6f290f5f411fae3bc2ef.
Allowed change: outward board-face material slots and a parameterized team-paint
material. Protect shield geometry/UVs/mount, steel boss/rim, rear grip/wood,
Sentinel stance, all other materials/meshes, fingers, rig and actions.
Identify front faces by actual raw source +Z normal, confirmed by R8 source boss
and rear grip proof; render selected nonzero faces before material assignment.
Use identical camera/light/pose for brown-before/red-after comparison; red and blue
full figure and close shield proofs. Static material scope, no motion recertification,
sprites or runtime installation.

## Result and reproduction

Source-front selection: 114 outward board polygons / 89 vertices, raw source +Z
normal > 0.1, verified in `out/selection_labeled.png`. The other 114 board polygons
keep their original wood material. Steel boss/rim and rear grip material are exact.
Only selected material indices, a new paint shader and face-domain `sprite_team`
values change. `audit.json` records 12 passing fresh-saved checks: all geometry,
UVs, weights, rigid mount, rest rig, pose/fingers, original action keys/materials
and other material slots exact; front assignment and mask match selected faces.

The new paint has neutral 0.67 linear albedo, roughness 0.72, no wood grain albedo
or normal map. `SHCDE_Team_Color` is the editable paint color parameter. Renderer
preview uses neutral albedo multiplied by red (.68,.055,.04) or blue (.04,.17,.68),
and updates the existing garment tint nodes to the same team. `team_region.json`
provides the exact object/material/expected-faces selector for the eventual sprite
pipeline; its actual `sprite_team` attribute is saved and audited now. No atlas or
runtime edit performed. Native-size diagnostic uses the existing sprite camera,
57.37 px/m configuration and lighting; it is review evidence, not a sprite export.

Run `run.ps1 selection.py`, `run.ps1 build.py`, `run.ps1 audit.py`, then
`run.ps1 review.py -Extra before`, `-Extra red`, `-Extra blue`; Python `compose.py`
with Pillow makes matched comparison, red/blue close/full views and native strip.
All color previews reopen the same saved candidate. Local R6/R8 dressing adapter
required for accepted kit; saved candidate itself retains the clean source scene.
R8 standing shield contact evidence is retained by geometry/pose identity; this
material change does not certify motion or resolve earlier bow/forearm contacts.

Repeatable lesson: multiple source reopens in one Blender process invalidate the
borrowed bow helper's cached mesh references. Separate each dressed before/color
render into its own headless process; do not save cached/dressed borrowed kit to
the clean candidate. Front-face material isolation removes the wood appearance
without recoloring the separately authored metal or rear board.
