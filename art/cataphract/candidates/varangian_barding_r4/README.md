# Varangian lamellar texture on Cataphract horse armor

The author requested the same texture/pattern as the Varangian armor for the
horse barding. This separate R4 candidate changes only the material assignments
on the three existing visible horse armor sections: croup/flanks/rear curtain,
neck, and brow/nose/cheeks. The complete R2 rider remains intact, including its
Varangian limbs, protected closed fists, guarded stance and dark-steel mace.

## Original pattern and maps

All four maps come from nordwar's **Viking lamellar armor**:
[original source](https://sketchfab.com/3d-models/viking-lamellar-armor-297c2536534c4045aa0be028d10d39d4),
[author](https://sketchfab.com/nordwar),
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
Existing source attribution is also in the repository `CREDITS.md`.

`prepare_tiles.py` takes exactly the same `(560, 846, 1012, 1133)` pixel rectangle
from the original 4096-square albedo, metalness, roughness and normal maps. This
metal-only region retains eight narrow, irregular-edged lamellae across two
overlapping rows, their fasteners and worn surfaces. The resulting 452x287 tiles
are crops without recoloring, painting, resampling or generated texture detail.
They exclude the donor's garment edges, cloth, belt and unrelated atlas islands.
Tile edges are cut at source plate/row gaps. Source and output hashes are in
`texture_receipt.json`.

The steel shader is cloned separately from `varangian_armour_torso_gold_trim`.
Its original metalness multiplier, roughness mixing and normal graph are retained.
Only its four image/vector inputs are changed. Each new tile is packed into the
saved candidate. The rider's original materials, gold fittings, team regions and
non-gilded mace remain unchanged. The horse's three material overrides are separate
from their original shaders. This pass does not wire game gold variants or atlases.

## Pattern size and original UVs

The original downloaded torso's actual UV triangles are used to measure two
129-sample traces through the selected source patch. Its saved object basis
includes the original import scale; an unlinked appended object's `matrix_world`
is not an evaluated source transform. The measured tile is 212.85 mm across
and 133.99 mm high, corresponding to approximately **26.6 mm-wide plates** and
**67.0 mm row height**. The calibration records the native preparation scale 90.

`original_uv_mapping()` reads the existing armor grid and UVs without writing
them. It derives each section's shader repeat factors from measured edge lengths:
full lower flank contours for the body and average valid edges for neck/head.
These are section reference scales; curved upper regions do not have perfectly
uniform physical plate density. The original UVs keep their anatomical orientation.
All four maps use the same scale and UV source; the tangent normal map explicitly
names that original UV layer. No geometry displacement is added.

## Rejected UV trial and repeatable lesson

The first distance-based UV overlay left all original control vertices untouched
but shifted 16 evaluated body-armor vertices, with maximum coordinate difference
3.82 mm (nearest-point distance up to 5.34 mm). Reopening the untouched source,
adding/removing a blank UV layer and calibrating the source model each gave zero
drift. Filling the new UV layer reproduced the drift. The exact internal modifier
cause is not established; do not claim it was diagnosed as a particular Blender bug.

The chosen implementation retains every original UV layer and uses shader-only
mapping. Fresh checks measure **zero evaluated world-coordinate drift** against
the immutable R2 source. `evaluation_probe.py` and `evaluation_probe.json` retain
the rejected trial and its measurements; it is not the accepted construction path.

Lesson: for material-only edits on fitted/modifier-driven equipment, verify the
evaluated surface as well as the control vertices. Prefer the original UVs when
a new layer unexpectedly changes the fitted surface. Do not relax a shape gate
to accept an unrelated geometry change.

## Rebuild and review

Source checkpoint and exact hashes are in `contract.json`. It is a local saved
scene; the reproduction requires the original prepared assets/private blends,
as with earlier art candidates. From the repository root, using Blender 4.4:

```powershell
python art/cataphract/candidates/varangian_barding_r4/prepare_tiles.py
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend art/cataphract/review/varangian_limbs_r2/_work/cataphract_varangian_limbs_dark_steel_r2.blend -Script art/cataphract/candidates/varangian_barding_r4/build.py -Tag cat_barding_pattern_build
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend art/cataphract/review/varangian_barding_r4/_work/cataphract_varangian_horse_lamellar_r4.blend -Script art/cataphract/candidates/varangian_barding_r4/verify.py -Tag cat_barding_pattern_verify
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend art/cataphract/review/varangian_barding_r4/_work/cataphract_varangian_horse_lamellar_r4.blend -Script art/cataphract/candidates/varangian_barding_r4/render.py -Tag cat_barding_pattern_render
python art/cataphract/candidates/varangian_barding_r4/compose.py
```

Run one headless Blender job at a time and wait for completion between steps.
Cycles, real PBR maps, and the production `hoplite-b` lights are used. Horse-only
comparison hides the rider in both before/after views. The complete-unit views
retain all visible equipment. A separate 256-square native inspection uses
57.37 px/m and the 30-degree sprite camera. It is an inspection render, not an atlas.

Fresh saved checks protect 50 mesh geometries, all original UVs/weights, joint
poses/rest matrices, attachment transforms, modifier states and other material
assignments. Every visible mesh compares with zero evaluated coordinate drift.
All three new armor selections contain real faces and packed correlated PBR maps.

**Coverage:** one static mounted rest. No gait, attack, cloak or gold-variant
validation is added by this material pass. Original horse-armor shape and old
cloth limitations remain. Author review is pending; no game files are changed.

Horse geometry remains the existing Kenchoo CC BY-NC-SA asset; inherited motion
is Quaternius CC0. See `art/cataphract/b3/KENCHOO_CANDIDATE.md`. No new source is
downloaded, and the unrelated horse skin/tack textures are unchanged.
