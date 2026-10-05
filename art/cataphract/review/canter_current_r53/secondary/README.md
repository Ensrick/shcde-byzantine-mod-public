# R53 canter secondary motion

Keep the accepted R52 flexible bending/roots and the actual keyed canter armor
assembly. Rebuild physics for this faster gait; do not reuse walking coordinates.

First native pass: cape plus initial plume, six settling wind cycles. The cape
uses the original R52 parameters: 0.75 kg nominal, goal 0.16, bend 0.055,
structural/shear 80/45, damping 4, air 0.06, wind weight 0.12; no internal springs.
Its raw native seam is 114.63 mm (below the unchanged 150 mm limit).

Initial plume trials were rejected. Damping alone and longer settling did not
produce a loop within the unchanged 80 mm limit. See the retained trial receipts.
The final native plume uses nominal mass 0.16 kg, goal 0.04, bend 0.055,
structural/shear 100/60, structural damping 35, shear/bending damping 25, air 8,
wind weight 0.65; no internal springs. Native solver quality 64, collision quality
16. The installed source mesh, original 11 roots and appearance are retained.

The complete native settled trajectory is retained in `plume_settled_cycles.npz`.
`select_plume.py` inspects 128-frame complete wind cycles starting at 32-frame
gait boundaries. At source frame 961 (7.5 settled wind cycles; wind phase 64,
gait phase 0), the raw seam is 78.28 mm. No threshold was loosened. Both the
initial wind-minimum failures and the later successful phase choice are recorded;
finer solver steps alone were not proof of a closed loop.

Close each loop explicitly with the same half-cosine drift correction used in
R52. Apply 12 cape / 6 plume cyclic binomial passes to source-relative residuals,
with gain 1, then restore original 15/11 roots. Phase-rotate the closed cape by
64 frames to share the plume's chosen wind phase. This is two full horse strides,
so every garment root and the complete body/armor gait remain aligned. Wind is
still 0.20–0.80 with a smooth 3.2-second/128-frame cycle, +/-8-degree yaw, no noise
or turbulence. No post-bake collision pushout or independent hand translation.

The output contains 128 frames plus its exact repeated endpoint at 40 Hz.
Production review uses 64 samples at 20 Hz over 3.2 seconds per camera. Native
and corrected caches stay separate. `physics_settings.json`, `loop_receipt.json`,
`plume_cycle_selection.json` and reopened/rendered-scene checks describe actual
coverage. Other equipment/actions and sprite/game integration remain pending.

Source information for Blender collision controls: [official Python API](https://docs.blender.org/api/4.4/bpy.types.ClothCollisionSettings.html).
The numerical findings above are local tests, not claims made by that API.
