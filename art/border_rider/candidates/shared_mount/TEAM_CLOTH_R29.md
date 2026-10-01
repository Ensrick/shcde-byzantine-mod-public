# R29: torso and saddle blanket team color

Author accepts R28 resting motion (e07c610), then requests team color on the
torso and green parts of the patterned saddle blanket. Preserve geometry,
weights, UVs, fist/grip, rest pose and timing. R29 is opt-in private offline
material work, not production integration or an assembled model distribution.

Torso: copy the R6 matte padded `Warrior_Mail` shader. Select only its existing
faces above the belt, using the original `Warrior_Skirt` depth classification;
apply the copied slot to source, draped display and all five display parts.
Do not dye the bracers, shoulder straps, lower padding, skin, helmet or hardware.
Keep the same procedural quilt shading, weave bump, roughness and specularity.
Replace only the brown albedo constant with the existing team tint at neutral
linear albedo .34. Region counts and selected face IDs are in the receipt.

Blanket: copy `BR_R11_TrouserPattern_Blanket`, not the trousers. Keep its original
UV mirror sampling and PBR images. Original atlas green has low linear B/G;
cream/gold has high B/G. Use continuous coverage 1 at <=.28 and 0 at >=.45.
Tint the green field with its original grayscale detail, leaving the cream/gold
motif untouched before the existing AO multiply. Normal/roughness/metallic and
all original texture files remain unchanged. Original-map provenance remains
R4 / Warrior by den4ikk669; only authentic offline Cycles renders are shared.

`team_cloth_r29.install(stage, base)` returns the changed-region state;
`tint(state, base, team)` uses existing red/blue palettes and .76 team strength,
then updates the two new shader tint nodes. `None` renders neutral albedo.

IMPORTANT FOR FUTURE EXPORT: the blanket has partial team coverage. A generic
Workbench pass that whitens all of this material will incorrectly dye its motif.
Use `new_region_mask()` as a temporary Cycles emission pass for ONLY the R29
additions; merge it with the existing source cloth mask at atlas export. The
material records `team_colour_mask_node` and `team_colour_mask_socket` for that
future adapter. No manual sprite masking. Production exporter wiring remains
deferred until animation review/export; these tags alone do not wire the game.

Headless render: `render_team_cloth_r29.py` through the existing runner and
uniform source blend; compose with `compose_team_cloth_r29.py`. Outputs under
`art/border_rider/review/team_cloth_r29/`: same-pose before/neutral/red/blue,
front/left/back/threequarter, close and native, and shader-derived new-region ID.
Verify all mesh positions, topology, weights and UVs after material install,
original material graphs before tinting, and 32 source-fist/saddle/joint samples.
Static material author review pending; no sprites, install or game launch.


Completed R29 selection: 473 padded torso faces and 1,392 blanket faces. Forty-two
mesh geometry/weight/UV signatures and 61 original material graphs are preserved
by material installation. Thirty-two idle samples retain the source fist
(maximum measured error 1.26 micrometres), joints and evaluated saddle sync.
The separate ID visibly excludes the cream/gold blanket design. Use Raw display,
no look, exposure 0 and gamma 1 for emission ID coverage; validate shader graph
restoration after the pass. Red and blue static views were inspected at four
angles and native/close scale. Full atlas integration and author verdict pending.
