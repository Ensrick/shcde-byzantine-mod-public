# Cataphract saddle fitting R6

Author asks for a smaller middle gap, rear armor reaching the saddle, front
armor wrapping the forequarter/front leg, and a curved saddle instead of blocks.
The follow-up explicitly restricts new team color to **the blanket**, not leather.
Exact frozen R5 source and allowed/protected regions: `contract.json`.

## Anatomy and bounded changes

Horse forward is -Y, up is +Z. Existing saddle centre is Y -0.28 m. `probe.py`
identifies eight blanket boxes, five seat/bow/flap boxes and four protected
strap/stirrup components in `BR_Tack`. The original source is retained hidden;
the 56 original strap/stirrup vertices and their bone attachment are copied intact.

The two new armor objects copy the full R4 shell's original coordinates, UVs,
weights, materials and fitting stack. A fixed rest-space smooth MASK before the
armature creates a narrow lower gap: front boundary Y -0.385, hind -0.175 m.
These boundaries curve outward only around the upper blanket region. The actual
saved lower-flank opening measures **209.6 mm**, versus R5's 698.2 mm. Neither
selection depends on the frame, action, contact test or camera. The head/neck
defenses and rear tail parting are retained. This is forequarter curtain coverage;
separate articulated lower-leg armor was not added.

Six named new saddle pieces replace the boxes: a rounded shallow-dish leather
seat, filled curved pommel/cantle, two rounded leather flaps, and a continuous
fitted padded blanket. The central support remains at 1.424407 m, preserving
the rider's pose. These are bounded procedural equipment geometry, not a new
horse or human body. The flaps are moved outside the blanket to expose their
curved silhouette; they retain contact with the stirrup straps.

General shape references: [Met Parade Saddle, c.1450](https://www.metmuseum.org/art/collection/search/21991)
and [Met shaped saddle-tree description](https://www.metmuseum.org/art/collection/search/25402).
Their curved bows/seat construction inform the simplified outline; this is not
a reconstruction of either object or evidence of Byzantine provenance. No image
or downloaded geometry from these pages is included in the model. The original
human-authored horse remains the fitting reference; local R11 saddle code is an
implementation precedent, not an independent quality benchmark.

## Cloth, team color and checks

The native 3D blanket material alone is tagged `team_colour=1`, with named
`R6_Team_Tint` RGB node. Its albedo includes procedural cloth variation, bump and
sheen. Leather stays brown and non-team. Red/blue color and a blanket-only native
material-ID pass are rendered; no sprite frame or mask is painted manually.
Future export must add the new blanket to its color/ID passes and set this RGB
node to the exporter's neutral cloth value. The old stage's explicit plume/pennant
list alone does not include this new object; no current atlas/runtime is changed.

Blanket fitting uses the actual posed horse and new visible armor. It records
1,225 radial fit samples; the largest outward move from the initial circular
proposal is 162.3 mm near the high front withers. That magnitude is documented,
not a tolerance pass. Local curved-boundary fitting then moves at most 41.6 mm.
Control-surface checks reached zero crossings but the Solidify shell still crossed
the armor. A second bounded pass checks the actual native thickened result;
crossed shell faces fell 16 / 14 / 7 / 0. Fresh saved verification confirms zero
blanket/armor, blanket/horse, flap/blanket and armor/horse/rider intersections.

All **52 original mesh data**, original rig poses/binds, original attachments,
modifier states and material assignments are retained. Twenty unrelated visible
meshes compare with **zero evaluated coordinate drift**. These preservation checks
do not approve the inherited assembly's quality.

**Remaining contact limitations:** `saved_checks.json` records the seated support
and outfit intersections, without treating them as passes: seat/horse 108 triangle
pairs, seat/rider torso/skirt 462, blanket/torso/skirt 864, blanket/bracers/greaves
116. Saddle part unions and flap/stirrup strap contacts are also recorded. The old
box tack already intersected horse, torso/skirt and legs (403 / 794 / 239 pairs;
see diagnostic source comparison); this is context, not justification or numerical
equivalence, since topology has changed. The current correction is a static
shape/color review, not a fully collision-free seated assembly. Covered saddle
support interfaces and rider skirt fitting require a dedicated pass before export.

The old cloak bake/collider remains unchanged. Update its horse/barding/saddle
proxy for these new visible pieces before rebaking. Gait, combat, death, actual
blanket dynamics and in-game team tint are not validated here. Author review pending.

## Reproduce

Run headless Blender 4.4 from the repository root, waiting for each dependent step:

```powershell
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend art/cataphract/review/saddle_gap_r5/_work/cataphract_front_hind_saddle_gap_r5.blend -Script art/cataphract/candidates/saddle_fit_r6/build.py -Tag cat_saddle_fit_build
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend art/cataphract/review/saddle_fit_r6/_work/cataphract_curved_saddle_narrow_gap_r6.blend -Script art/cataphract/candidates/saddle_fit_r6/verify.py -Tag cat_saddle_fit_verify
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend art/cataphract/review/saddle_fit_r6/_work/cataphract_curved_saddle_narrow_gap_r6.blend -Script art/cataphract/candidates/saddle_fit_r6/render.py -Tag cat_saddle_fit_render
python art/cataphract/candidates/saddle_fit_r6/compose.py
```

Local ignored source/private blends are needed. Cycles 8 samples and production
`hoplite-b` lights are used for review. Matched before/after cameras are fixed in
one run. Horse-only diagnostic shots temporarily hide the rider; the complete
mounted shot retains him. Neither saved input is modified by rendering.

Repeatable lesson: separate lower gap width from upper saddle clearance. Preserve
named saddle anchors and measure real parts before replacing blocks. Check the
thickened surface after fitting its base mesh: zero base crossings did not establish
clearance of the final padded shell. Keep inherited support/skirt contacts visible
in reports rather than calling the whole saddle collision-free.

Existing provenance is retained: Kenchoo horse (CC BY-NC-SA), Quaternius motion
(CC0), Nordwar lamellar maps (CC BY 4.0), and other recorded rider/gear sources in
`CREDITS.md`. No new external asset is introduced.
