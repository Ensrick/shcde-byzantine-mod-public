# R8 — centered helmet, no collar patch, helmet-matched armor finish

Author requests: helmet is not centered; remove the collar patch; give armor the
same material texture as the helmet, excluding its gold areas. R7 is the frozen
source. This review changes placement, visibility and copied armor materials,
not body geometry, helmet proportions, weapons, poses or animations.

## Helmet and patch

Preserve the R7 uniform 0.88 scale and orientation. Match its measured symmetry
axis to the two upper-skull sections in the actual Head frame. Their measured
average center is close to the previous fit: approximately 0.072 mm lateral and
0.725 mm rearward correction. A brow-centered forward trial exposed the rear
skull and was rejected locally. Centering uses the actual skull, not the body's
front camera axis: the head has a slight native turn. This is a local centering
interpretation, subject to multi-angle author review. The hidden previous fit
remains in the scene. No helmet vertices or materials change, including the gold.

The offending rectangular chest patch is `Byzantine_Mail_Gorget`, a separate
68-vertex mesh. Hide only this piece. Neither the shirt nor the lamellar chest
is deleted. The collar's original geometry and attachment remain preserved.

## Material interpretation

Match the dark nongold crown surface, not its eagle decoration or gold bands.
`probe.py` samples 3,232 actual crown face centroids in the supplied helmet UV
map, selecting dark albedo texels below 0.32 and above 0.03. Gold texels are
bright ochre around 0.63 R and excluded; color temperature alone is insufficient
because the nongold aged metal also has a warm tint.

Convert the sampled sRGB palette to linear shader values. On copied armor
materials, use the dark palette and metallic 0.9, with the helmet's sampled
roughness range. Keep the original rectangular lamellar UV/albedo variation,
normal and lacing detail rather than mapping the helmet's incompatible UVs onto
the body. The original plate-field UV mask plus the donor's metallic texture
select the body/shoulder plates and existing metal gauntlet/boot surfaces,
protecting padding, cloth and straps. A separate bright-ochre albedo exclusion
protects original gold-colored fittings in the added metallic selection.
Apply the same surface finish to the five horse plate-armor meshes, preserving
saddle, harness, blanket and coat. The helmet's original gold texture/material
and all weapon materials remain untouched.
The separate `Cataphract_Varangian_Bracers_Greaves_Boots_R2` material also receives
the dark metal finish only where its metallic texture selects steel. Its leather
and glove meshes remain unchanged.

This supersedes the earlier leather finish on the armor plates. Other pending
equipment/hand/shield changes remain pending; do not treat this as their completion.

## Reproduce and coverage

Headless Blender 4.4 via `art/varangian/gear/run_blender.ps1`: first `probe.py`,
then `build_review.py`. `compose.py` uses Python/Pillow to verify media hashes and
compose the actual Cycles renders. `backup.py` stores source and candidate in a
new Downloads zip and verifies CRCs. Original helmet provenance remains in
`seljuk_helmet_review_r3/README.md`; original armor donor in `design_r3/README.md`.

The builder checks all original mesh coordinates/topology/UV fingerprints,
world transforms and both rig poses before/after save and reopen. The new helmet
shares its original mesh/materials. Its relative transform singular values must
remain 0.88 within 1e-6. Actual front, side, rear, quarter and full mounted Cycles
views require inspection. Static fitting/material/visibility review only;
author acceptance, animation clearance, sprites and game deployment are pending.

Editable scene: `_work/Mameluke_Centered_Helmet_Dark_Metal_R8.blend`.
