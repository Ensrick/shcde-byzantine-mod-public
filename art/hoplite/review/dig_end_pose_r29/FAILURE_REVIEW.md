# R29: shovel burial and static thrust endpoints

Author, 2026-10-07:

> Let me see both stances the back swing the shove finish here. It seems like the shovel handle is getting moved around without actually doing any digging. It never enters the ground. It should follow a thrusting path into the ground. If that's not right fix it. If the static poses are right, show me from multiple angles

**PROPOSED_AUTHOR_PENDING, static study only.** The buried R29 finish passes
matching saved-pose checks and multiple-angle review. Author approval remains pending;
no motion, interpolation, recovery, approved shared bank, export or installation.
The full dig/fill issue U-HOP-02 remains open and installed B4 is unchanged.

Preserve failed source commit
`e5b6a07aa9ae7c2d223ab2d2abb0f0825cc19fd5` and R28 C candidate SHA-256
`8ea336d58857e63a61745cdf48639f1c35fcb56db484890693358bf5abc7ffdf`.
The exact author-approved p14 backswing remains the source; R28's extension,
contact and scoped mesh passes did not establish meaningful blade burial.

The native [R28 insertion RED receipt](../../actions/dig_end_pose_r29/out/insertion_r28_red.json)
reads nominal tip Z = -0.000000238 m, effectively the ground plane. Only the
cambered edge reaches 1.624 cm below ground; just 3 of 28 selected blade vertices
are below it. The blade is about 28 cm long by 22 cm wide. Ground contact and
a shallow edge crossing were insufficient evidence of a digging finish.
`penetration_gate_passed` is false; the source/candidate were not changed by
that inspection.

The missing contract was actual burial, separate from shaft slant and elbow
extension. R28 deliberately placed the nominal tip at ground contact. Checking
that pose's elbow, grasp and triangles could not show that the blade had been
driven into soil. Its source-to-finish chord is 27.75 degrees from the final
shaft, with 18.72 cm transverse displacement; that endpoint measurement is
neither an authored trajectory nor proof of how the tool would thrust.

| R29 requirement | Final evidence and scope |
| --- | --- |
| Real ground entry | Native nominal tip depth is 8 cm and actual blade bottom is 9.6 cm below Z = 0, passing the 7.5 cm minimum. |
| Recognizable shove finish | Saved right elbow is 25.000058 degrees flexed, with projected-down bend alignment +0.10453; original hard arm bounds remain unchanged. |
| Approved backswing and working slant | Exact p14 source remains untouched; show the whole shovel, hands and blade from matched multiple angles. |
| Protected contact and body assets | Full RH source grasp; both palm/radial orientations and all fingers unchanged; only prior conditionally authorized LH axial translation. Original assets, rests, lengths, scales, hard arm/knee caps, source feet and back-shield mount remain protected. |
| Native clearance | Independently reopen the saved pose and inspect the same actual skin+sleeve/cuirass/shield pairs; retain selector limitations. |
| Thrust geometry boundary | C surface contact to burial translates 11.31 cm along the shaft, transverse error below 1 micrometre and no rotation. The overall p14-to-finish chord retains 18.7 cm transverse displacement; static endpoints do not prove a full axial stroke or motion path. |
| Human verdict | Review actual matched images; numerical, geometry and agent pixel passes do not grant author approval. |

Final native R29 is `out/hoplite_end_pose_r29.blend`, SHA-256
`837db2acd124a0f1cb2ab0648ef0174a403ead97f3e91f1cd173271c7c8a2611`.
It is built from exact p14 with frozen elbow positions and original hard arm
bounds. R28 C's upper body and tool share translation
(0.067364, -0.043152, -0.08) m; total authored hip drop is 13 cm with 10 degrees
extra working lean. The fitting workspace preference was expanded for that drop;
original hard arm and knee bounds were not expanded. LH retains C's 34.608284 cm
conditional axial station, without a changed palm/radial orientation or finger.

Independent native inspection has zero failures, retains protected grips,
fingers/assets/rests/lengths/scales/source feet/back-shield mount, and finds all
four scoped skin+sleeve/cuirass/shield pairs clear. Native knees are 74.0 degrees
left and 67.7 right, forward-bending within the original 4–135 degree guard.
Their relative rotation retains the source hinge rather than adding a nonhinge
knee twist. Hip cones, ankle orientation limits and longitudinal roll are not
certified; these checks do not establish that all source anatomy passes.

Earlier lighter-body and wrist-workspace failures remain in
`bounded_probe_summary.json`. The valid common translation preserves the upper
arm/grasp solution by lowering it together with the tool; it does not demonstrate
that the arms supplied an animated thrust. The finish is visibly more crouched.
Timing, continuity, interpolation and the complete digging action remain outside
this static chunk.

Matching review receipts are `saved_pose_checks.json`, `leg_pose_checks.json`,
`lockout_check.json`, `shaft_pitch_check.json`, `insertion_r28_red.json` and
`insertion_r29_green.json`, pinned by `manifest.json`. Eight actual CPU PNGs show
both stances from right, front34, front and left; the comparisons are
`backswing_and_shove_side_oblique.png` and `backswing_and_shove_front_left.png`.
`static_pixel_review.md` records the matching image/hash verdict and its limits.
Burial is clearest from the side; exposed faces in other views can still resemble
surface contact. Only the right diagnostic hides the back shield. The author
still needs to judge both stances and the crouched finish.

The initial GPU render failed at the OptiX/CUDA boundary (`Failed to retain
CUDA context`), retained in [render_start.log](../../actions/dig_end_pose_r29/out/render_start.log).
CPU fallback is recorded separately in
[render_start_cpu.log](../../actions/dig_end_pose_r29/out/render_start_cpu.log).
That environment fallback changes no protected source pose or native geometry;
it is not evidence that a burial target passes. Source and destination captures
must still identify their actual candidate hashes, renderer and diagnostic
visibility. No game launch, desktop input or live/game verdict is claimed.

Review remains open for both stances and actual buried-blade visibility. Static
pose acceptance would not approve an in-between thrust, loaded lever/lift/toss,
recovery, reverse fill, transferable full motion or installation.
