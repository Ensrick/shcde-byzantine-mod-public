# R38 native flat-pattern failure: force-unit correction and mass-only test

This supplement follows the root's visual rejection of the first completed
V5 native cloth pass. The three actual diagnostic images were opened: rear
scene240, right-side scene240 and rear-quarter scene300. They show a broad flat
back, a horizontal scarf-like shoulder/front band, and irregular side notches.
They do not establish motion quality or identify which collision creates a notch.
The separate saved contact audit remains pending; no visual contact pass is
claimed here.

The actual601 samples and saved candidate remain under
`C:/CodexArtBackups/lord-varangian/cape_arms_r38/pattern_v5_native_v2`.
The actor source is corrected-arm-v2 SHA33d6584d…, the flat-pattern input is
cdcbd783…, the actual selected480..600 window is unfiltered, and its49.698mm
maximum/7.709mm RMS boundary remains open. The new input eliminated the rejected
intrinsic rest-metric defect; it did not by itself prove convincing cloth.

## Verified force semantics; correction to the preliminary estimate

Blender4.4 sets every cloth vertex's `mass` directly to the material's mass
scalar. RNA calls this **Vertex Mass**, not whole-garment mass. The pin group
sets goal weights; it is not a calibrated spatial material-density map. Default
mass is0.3. Installed Cotton also sets0.3, Silk0.15 and Leather0.4. The current
0.001898443 value is about158 times below the default and79 times below Silk.
Preset values are implementation references, not measured kilograms for our
particular mesh, and switching an entire preset would confound many controls.

Gravity is multiplied by0.001 before mass is applied. This is Blender's
intentional internal force convention, **not a reproduced gravity bug**. An
early diagnostic message incorrectly compared this directly with unconverted
wind. The full wind path sets `EffectedPoint.vel_to_sec=sceneFPS`, divides the
wind field force by that value, and then applies cloth pressure with factor0.02
times face area and normal projection. At60fps, strength2 enters the pressure
function as2/60 before the0.02 factor (constant plane field, falloff1, flow0).
The nominal all-face wind bound is therefore about0.00077 internal force units,
not0.046. Current summed gravity is about0.0263; the wind bound is about2.9%
of that. No factor250 is applied: the legacy effector-wind-scale field is
explicitly unused in RNA and absent from this force path. This correction is
recorded separately; frozen older reports are not rewritten.

Solver dt is1/quality times point-cache frame-time scale, and pinned velocities
are frame displacements divided by time_scale. Force coefficients must not be
casually described as SI Newtons or per-second damping constants. The60fps
conversion above is specifically implemented in the wind-effector code. The
actual native substep forces and velocities were not recorded.

An authorized headless saved-settings read confirmed both corrected ArmV2 and
protected R34 have `use_gravity=True`, gravity−9.81,60fps/base1, frame-map100/100,
and unit scale1. Their two legacy Cloth modifiers are disabled for both viewport
and render. No frame was advanced, no explicit evaluation update was requested,
and no cloth solve or source save occurred. Thus a missing saved gravity flag
does not explain this failure. `SCENE_GRAVITY_FLAGS.json` preserves the actual
read and unchanged source hashes.

## More useful hypothesis: load relative to viscosity and crease resistance

Air drag is0.01 times the air-damping scalar, applied per vertex against root
velocity with its velocity Jacobian. For current mass0.001898443 and air1.099788,
the isolated free-vertex force-balance speed under gravity is:

`mass * (9.81 * 0.001) / (air * 0.01) = 0.00169334`

in solver frame-velocity units. Under the builder's ordinary one-frame time
mapping,60 such frame increments would be about0.1016m/s. This is an isolated
force-balance illustration, **not a measured garment terminal speed**, and
excludes stretching, angular forces, moving goals, body contact and self contact.
The very small vertex mass leaves weak gravity loading relative to fixed
viscosity and material coefficients. A shallow collar/shoulder panel may keep
its arranged form or recover slowly instead of settling naturally. The former
flat-rest hypothesis was necessary but was not the sole cause.

Self friction1 is not100% Coulomb friction: the collision code multiplies it
by0.01. Body cloth friction0.025 is also scaled by0.01. This does not eliminate
collision trapping, but does not support treating these values as extremely
sticky without identifying actual contacts. Notches may be contact-driven
indentations or coarse boundary/force response; exact boundary connectivity is
preserved. A mass-only test must not be described as proof the notches are fixed.

## One bounded test, dispatched by the root

Change only mass by **×4**, to0.007593772 per vertex (aggregate tuning10.73).
Keep the same input/rest geometry, eight anatomical targets, corrected-arm-v2
actor,600-step clock/120-frame static warmup, headwind2/noise0, air1.099788,
tension/compression/shear22, structural damping3, bend0.006/damping0.02,
collision thickness/quality/friction and original material. This remains about
39.5 times below default mass; do not call10.73 a measured garment weight.

The isolated speed calculation increases fourfold and gravity loading relative
to elastic bending/drag increases. Free-fall acceleration itself does not
increase: mass cancels in the gravity acceleration. Reduced drag relative to
inertia can also increase movement/oscillation, so improvement is not promised.
The test is specifically intended to compare drape under unchanged headwind,
not to create more fore/aft drift or slow playback.

Compare matching actual native clock windows, separately static0..120 and final
480..600. Verify actual input/triangles/binding/source/profile/raw signatures.
Report strain, angular fold ranges, world and spine-relative lower/hem motion,
drift and actual endpoints. Render identical complete views at the same speed;
inspect collar height, front flap droop, back folds, notches and bounce. Exact
saved actor/material/contact checks remain required before author review.

Primary Blender4.4 source links:

- [Vertex initialization](https://github.com/blender/blender/blob/v4.4.0/source/blender/blenkernel/intern/cloth.cc#L773)
- [Vertex Mass RNA](https://github.com/blender/blender/blob/v4.4.0/source/blender/makesrna/intern/rna_cloth.cc#L615)
- [Gravity and air scaling](https://github.com/blender/blender/blob/v4.4.0/source/blender/simulation/intern/SIM_mass_spring.cc#L568)
- [Effector frame conversion](https://github.com/blender/blender/blob/v4.4.0/source/blender/blenkernel/intern/effect.cc#L417)
- [Wind force accumulation](https://github.com/blender/blender/blob/v4.4.0/source/blender/blenkernel/intern/effect.cc#L1090)
- [Cloth pressure integration](https://github.com/blender/blender/blob/v4.4.0/source/blender/simulation/intern/implicit_blender.cc#L1436)
- [Self friction scaling](https://github.com/blender/blender/blob/v4.4.0/source/blender/blenkernel/intern/collision.cc#L857)

No native solve, source save, game action, geometry edit or frozen-report change
was performed by this diagnosis. One headless Blender process loaded the two
saved sources for the settings-only read described above. The root owns the
mass trial; this is an unaccepted physical hypothesis until its actual complete
result is reviewed.
