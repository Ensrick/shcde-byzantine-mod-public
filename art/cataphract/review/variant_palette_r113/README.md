# Cataphract shield, team-color and armor review R113

Prepared 2026-10-14 by Codex. **Static native review; author verdict pending.**
This package answers the author's request for every shield in every team color,
both armor types/finishes, and a review of appearance selection. It does not
change an animation, render a production atlas, modify runtime or install art.

There are 23 shield appearances in this review: nine current teardrops, seven
current small rounds, and seven retained original triangular kites. Every design
has all eight native team colors. The triangular libraries are preserved gear
assets, not proof of their current-rider full-action fitting or game routing.

| Preview | Contents |
|---|---|
| [Teardrops 1](almond_kite_colors_1.jpg) | White/gold chevrons, white/gold diagonal stripes, gold Chi Rho |
| [Teardrops 2](almond_kite_colors_2.jpg) | Gold B cross, gold disc cross, moon/star, white flower/border |
| [Small rounds 1](sentinel_round_colors_1.jpg) | Chi Rho, white flower/border, moon/star, B cross, disc cross |
| [Small rounds 2](sentinel_round_colors_2.jpg) | Scalloped star, white diamond ring |
| [Triangular kites 1](long_kite_colors_1.jpg) | White/gold chevrons, white/gold diagonal stripes, gold Chi Rho |
| [Triangular kites 2](long_kite_colors_2.jpg) | Gold B cross and gold disc cross |
| [Armor comparison](armor_four_variants.jpg) | Lamellar steel/gilded, full scale steel/gilded; matching horse armor |
| [Armor, all colors](armor_all_colors_unit.jpg) | All four armor/finish assemblies in eight team colors |
| [Armor close views, all colors](armor_all_colors_detail.jpg) | Same assemblies with close rider/helmet/team-color views |

The actual large Hoplite shield is excluded. Rejected blank and scalloped-star
teardrops stay excluded; the accepted small round scalloped star is retained.
Gold/white shield emblems stay fixed, independently of the armor finish. Gold
on yellow has lower contrast; this review does not change the approved art to
hide that result. Original roughness, wear and paint texture remain visible.

## Native render and mask method

The actor is the approved R111 gentle-rest native, frame 0, SHA256
`f9f31c051c2bbdcdf8e19958ce241633337d552cbac1a736d2ff62331d66491d`,
with the approved R108 helmet and original repaired fists/cuffs. The exact actor,
23 gear library paths and source hashes are frozen in [case.json](case.json).
Lamellar horse shader provenance is the approved R66 source recorded in
armor_render_receipt.json. No source scene is saved or overwritten.

Headless Blender 4.4 uses Cycles, 32 samples, the Hoplite sprite lighting preset,
fixed cameras, native textured surfaces, and the existing R101 model-mask adapter.
Shield fronts share a 1.35 m orthographic view at 320 x 400; the smaller round
shield is not enlarged to pretend it is physically the same size as a kite.
The actor has full-unit, close and opposite-side cameras at 560 x 640.
Temporary material copies neutralize only declared team components. Existing
native alpha branches remain intact. A legacy non-node material is converted
only in the disposable render copy; original native properties are preserved.

The native palette comes from the extracted game values in
art/sentinel/review/team_depth_r65/native_palette.json. PNG color composition is
the game's encoded-RGB multiply, using the rendered 3D mask's red channel:

`result = beauty * ((1 - maskRed) + maskRed * teamRGB)`

This is not a hand-painted sprite mask. Beauty and mask alpha match exactly in
all 35 native pairs. All eight composed PNGs retain the original beauty alpha
and exact opaque fully-unmasked pixels. JPEG sheets are presentation copies;
pixel claims apply to the underlying PNGs, not lossy JPEG compression.

The four armor comparisons use the same actor, pose, camera and light. Rider
and horse armor change together. Gold copies use the existing metal-mask gold
shader recipe, retaining roughness, normal maps and fixed cloth/leather. The
mace metal also follows gold in this proposed comparison; this task did not
change a production weapon-finish assignment.

## Checks and boundaries

[verification.json](verification.json) records all native inputs/output hashes,
palette coverage and exact production-source harness provenance.
[self_review.json](self_review.json) records the images actually opened by Codex.
All nine complete sheets and two opposite-side native armor views were visually
inspected, not inferred from shader names or check numbers. These static views
do not establish all-action contact, cloth cadence, sprite-size readability,
eight-facing atlas completeness or live game behavior. Earlier source/action
approvals remain intact; this new review has no inferred author verdict.

Original prep failures and the accidental duplicate compositor are retained in
[INCIDENT.md](INCIDENT.md). The empty first discovery inventory and invalid late
Blender property references are not credited as checks.

## Reproduction and continuation

Scripts are scoped to this review. prepare.py freezes the actor/libraries/palette
and copies actual production sources into an isolated net9.0 harness. The
render_shields.py and render_armor.py jobs run via run.ps1 in hidden headless
Blender; compose.py creates the native palette PNGs and presentation sheets.
Retain and poll a shell tool's session_id when a job yields. Do not launch a
duplicate while the first job is still running.

Rendering deliberately refuses existing outputs. Reproduce in a new owned review
folder/work area with pinned input hashes; do not overwrite this review or run
prepare.py against an existing case as an update shortcut. probe.py is preserved
historical discovery code only, not an authority or required reproduction step.
The raw PNGs, exact harness sources and failed/successful logs are preserved in
the private backup named in backup_manifest.json.

Next implementation work is specified in [VARIANT_REVIEW.md](VARIANT_REVIEW.md):
complete armor-style/shield assignment and all approved horse-coat integration,
preserve balanced gold/weapon/coat quotas and save/load identity, then validate
current whole actions and export/routing. Keep runtime/install and author game
acceptance separate from this static art review.
