# Cataphract corner-only kite fillet - R31

Author: "Too smooth now, keep the curve smoothness as localized as possible to
the part where there was a hard angle." R30 broad rounding is rejected. R31
restores R29's straight sides and original cap except for a narrow tangent fillet
centered on the junction. Sharp tip and arm attachment remain fixed.

Immutable source: original seven almond libraries in shields/catalog.json.
Donor: mypPi Kite Shield, CC BY 4.0; retain the existing attribution registry.
Source/candidate hashes in manifest. The unchanged mounted assembly is the R26
source; before review uses actual R30 renders at the same production cameras.

## Exact local scope

Native frame X across, Z up; anchor (.4332,-.0063,.2927), .90 X/Z reduction.
The compact band is source Z 0.2255569 to 0.3055569: 80 mm before the .90 scale,
about 8% of the shield height. Everything above matches the original reduced cap;
everything below matches R29's straight lower flanks exactly. The small quadratic
fillet matches position and derivative of those two existing segments at its ends.
It cuts the corner rather than changing the slope of the long lower edge.

Nine horizontal bisect rows provide actual mesh samples for this small radius.
Without refinement, the old sparse boundary could still render as a hard corner
regardless of the analytic smoothing function. Cuts are on shield/paint surfaces
only, never on pad/straps. BMesh interpolates UVs and weights. Sample original
triangle normals and transform them with the profile Jacobian. Preserve source
surface positions in R31_Source_Local_Position for procedural artwork mapping.
Source UV interpolation is checked before shaping; original vertices must remain
at their expected mapped locations, and grip geometry/UV/weights remain exact.
This local topology refinement is explicit; topology is not claimed unchanged.

Reproduce headlessly, Blender 4.4, from repository root:
```powershell
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/cataphract/candidates/shield_local_fillet_r31/build.py -Tag cat_local_r31_build
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/cataphract/candidates/shield_local_fillet_r31/render.py -Tag cat_local_r31_render
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/cataphract/candidates/shield_local_fillet_r31/verify.py -Tag cat_local_r31_verify
python art/cataphract/candidates/shield_local_fillet_r31/compose.py
python art/cataphract/candidates/shield_local_fillet_r31/finalize.py
```
Use process-local OPENBLAS_NUM_THREADS=1 to avoid oversized NumPy thread pools.
Saved checks: outside-band drift <0.000042 mm; grip coordinates exact;
maximum turn between nine fillet samples 2.47 degrees; UV interpolation error
<0.000000246 in normalized UV space. UV seams are disambiguated by island
rather than arbitrary nearest-triangle tie order.

Saved verification checks both geometry mapping and R29 equality outside the
band, fixed grip, nine real boundary samples, and material team flags. Render
receipts check the original rider/horse meshes, rig and materials separately.

Process lesson: rounding a shoulder by changing the entire lower-edge slope
can pass continuity checks yet change the desired silhouette. Preserve the
accepted edges outside an explicit local band, and refine real boundary geometry
rather than relying on smooth shading or an unsampled mathematical curve.

**R31 shape accepted by author:** "Eh, that'll do." Seven designs shown for
review; their new-shape artwork review remains pending. No sprites, runtime or installation changes.
Motion clearance, shield/collider and native team-mask review remain separate.
