# R33: correct the initial hold, not the finish

Author, 2026-10-07:

> He's stretching his arms all the way out, start with the initial dig position, we need to fix that. The haft of the shovel should be nearly touching his body

**PROPOSED_NEAR_BODY_INITIAL_AUTHOR_PENDING.** One initial hold is selected.
No new finish or animation is delivered. Author approval is pending; B4 is
unchanged, with no bank/export/install approval and U-HOP-02 still open.

R31 used an extended lower start. R32 delivered only a closer finish after
its closer-start searches failed. Those scoped checks remain historical
evidence for a different pose; they did not resolve the requested initial
haft-near-body hold. Treating the nearer finish as this correction was the
wrong target. R33 returns to p14's initial body and original calibration.

The author's correction supersedes the local frozen-R31 body, shaft-angle,
tip-height and translation-only restrictions. Original physical anatomy
bounds and protected assets/rests/lengths/scales, feet/back-shield, source
fingers and complete grasps remain required. LH midpoint offset is 0.255 m.

The first frontal search failed after about 57 s and 94 actual LH mesh tests.
Its source, receipt and raw log are preserved in
`reference/fit_initial_front_failed.py/json` and `out`.
A targeted fit with signed wrist-clearance and hand-role screens passed in
9.42 s after 16 mesh tests. It changed rigid tool/arm placement within original
bounds; it did not relax caps or change source contacts or fingers.

Selected `out/initial_pose.blend` has SHA-256
`e3194cb2bb30b8a9c236e3cb65798406533683e6f580eaaade517c04b220bf4c`.
Independent `out/inspect_initial_independent.json` passes mechanical,
near-body and comfort checks. The rejected R31 start reproduces both haft-gap
and reach failures. Actual selected working-wood gap is at least 2.53985 cm;
21/33 rings are within 5 cm over about 29 cm, but the maximum is 11.4779 cm.
The lower shaft angles outward; this is not an entire-span proximity pass.
Both elbows are bent (L 86.3762°, R 92.0444°) with shorter reach. All four
scoped arm/equipment pairs and wood/cuirass tests are clear; sampled closed
hull containment is zero. Hidden/proximal interfaces remain outside the scope.

The completed [independent pixel review](../../review/dig_initial_pose_r33/static_pixel_review.md)
covers four native views, both boards and the [grip close-up](../../review/dig_initial_pose_r33/initial_grips_close.png).
Bent arms and near-waist haft are visible, with LH fingers under the lower
haft and RH around the upper haft. No obvious exposed cuff disconnection
appears; the LH hand back, folded joins and shield-occluded regions remain
partly hidden. Bowed-head/compact-hold style and broadside blade remain for
the author to judge. The R31 comparison has preview soil absent from R33.

The close-up wrapper first failed its module import; preserve
`reference/render_grips_import_failed.py` and `out/render_grips_import_failed.log`.
Explicit script-directory import corrected the wrapper and the close-up
render succeeded, without changing source, scene or parameters.
The author's verdict and all motion remain pending. Numerical comfort,
selected clearance and pixels do not certify a full-body pass or soil entry.
