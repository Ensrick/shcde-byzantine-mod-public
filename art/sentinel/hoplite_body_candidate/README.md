# Sentinel with the accepted Hoplite body

Requested 2026-10-01: use the exact Hoplite body armor on the Sentinel,
excluding the Hoplite helmet. The Sentinel retains his Faolan nasal helmet,
leather lappets, face, bow, arrows, hip quiver and strap, shield and axe.

`Sentinel_Hoplite_Body.blend` is an isolated review candidate. The original
`../Sentinel_Actions.blend`, Hoplite donor and installed sprites are unchanged.
The candidate is **pending author review**, not an approved/exported Sentinel.
Existing animation approvals are preservation checkpoints and are not reset
by this body request. No animation redesign is included.

The exact donor is `../../hoplite/buckle_metal_candidate/hoplite_buckle_metal.blend`:
the approved cuirass, wrapped shoulder covers, original skirt/belt, narrow rounded
buckle in the helmet's steel material, clothed body, arms, trousers and boots.
The obsolete Sentinel gorget and mail slit liner are removed, following the
accepted Hoplite assembly. No Hoplite beard or shield icon is transferred.
Source asset provenance/licenses remain those recorded in the shared-humanoid,
Hoplite gear notes and root credits; there is no new third-party download.

Both rest skeletons are exactly equal. Meshes, UVs, weights and local transforms
are copied directly, with armature and shoulder shrinkwrap references remapped
to the Sentinel assembly. `manifest.json`, `edit_contract.json`, selection
counts and `saved_checks.json` record exact sources and reopened preservation
checks. No guessed rescaling or weight transfer is used.

The body look uses the accepted Hoplite final shader recipe in
`../../hoplite/game_ready_r1/sprite_config.json`: sleeves match trousers,
team-colored shoulder cloth and skirt, and preserved leather/steel surfaces.
These render-time corrections are not baked into the editable source mesh.
The Sentinel helmet recipe is unchanged; its leather lappets are fitted by the
existing gear dresser against the new body, as they are in the original route.

Review renders use Cycles/OptiX, 24 samples, hoplite-b atlas lights and Standard
color management. Close-up camera uses the game camera's 30-degree elevation;
`out/after_native_blue.png` uses the exact native camera/scale/pivot. Red/blue
tints apply only on the existing team face masks. These are review renders,
not final-quality sprite output.

Checked visually: matched front/three-quarter/side/back, red and blue;
16 walk and 16 run samples, axe stab/swing and raised-arm celebrate samples,
and the level shot at full draw from four angles. The shot review reuses the
recorded Sentinel bow grip (roll 300 degrees, full cant 20 degrees) and the
existing look-2 arm/face clearance recipe; it does not author a new grip.
Saved checks confirm all original animation curves and protected assembly
unchanged, and exact donor body geometry/UVs/weights after reopening.
Continuous collision freedom, all death/dig/climb phases and live game fit have
not been certified in this body-only review.

`out/preview.png` is the compact review; `out/comparison.png` shows before/after.
`out/walk.gif` and `out/run.gif` are **pose reviews at 100 ms per sample**,
not claims about live carrier cadence. All-phase contacts show sampled fit.
`out/draw_checks.png` shows full draw with the body armor and Sentinel helmet.

Reproduce from repository root with headless `run.ps1`: `probe.py`,
`review.py -- selection donor`, `review.py -- selection before`, `build.py`,
`audit.py`, then `review.py -- still before/after` and `review.py -- motion after`.
Pass review arguments through `-Extra @('still','after')`. Run `compose.py` with
system Python/Pillow to build contact sheets and GIFs. Selection views must be
inspected before a rebuild. Rendered outputs and .blend files remain local.
