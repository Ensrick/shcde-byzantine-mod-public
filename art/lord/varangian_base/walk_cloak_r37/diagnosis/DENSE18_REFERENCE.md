# Historical1554 cloth versus current4380 refinement

This is read-only diagnostic reference. The historical `native_dense18_v2`
saved contact/adaptive-diagonal failure remains blocked. Nothing is restored,
promoted, exported or used to weaken the current fixed-topology guards.

Exact old raw SHA256:
`eac9999b7226ebfd9590e72bc815aed4e57482927054c8b977546ed576c5d622`.
The old 601 actual samples contain1554 points on42×37 rows/columns; the current
799 samples contain4380 on60×73. Eight attachment targets, local bound points
and all121 torso transforms are **exactly equal**. Every original1554 fitted
rest point is exactly preserved in the current input using the explicit mapping
`old(r,c) → new(2r,2c)` forr≤18, otherwise`new(r+18,2c)`.

The comparison uses corresponding original material points and the **same
actual native frame windows**, not unrelated selected-cycle clocks. Both have
aggregate mass2.6825, wind2/noise0, scalar stiffness22/0.006 and damping3/0.1,
air1, the same original body and actual equipped colliders.

## Measured broad motion

| Actual cycle | Old hem world median vertical | Corresponding current points | Old/current maximum wrap |
| --- | ---: | ---: | ---: |
| 240–360 | 57.8 mm | 96.8 mm | 58.876 / 116.454 mm |
| 360–480 | 55.7 mm | 117.3 mm | 64.918 / 122.313 mm |
| 480–600 | 72.8 mm | 80.0 mm | 39.502 / 83.805 mm |

Old broad world travel is smaller, and hem p95 world speed is generally10–21%
lower in the first two windows. Old world acceleration is nevertheless higher
by about25–43%, so the old result is not uniformly less jerky. Torso-relative
hem median vertical travel is old66.2/68.6/66.8 mm versuscurrent64.5/82.1/76.3,
again illustrating why world-space forcing/lag must be reviewed alongside
body-relative descriptors.

## Refinement redistributes numerical load

Using one third of each exact fitted rest triangle's area for its vertices:

| Solver | Upper vertex mass | Lower vertex mass | Upper/lower equivalent area load |
| --- | ---: | ---: | ---: |
| Old1554 | 1.2135 kg | 1.4690 kg | 2.975× |
| Current4380 | 1.6542 kg | 1.0283 kg | 5.807× |

The current lower panel loses about30% of its vertex-mass allocation while the
global mass parameter sum is unchanged. These are uncalibrated solver settings
divided by fitted rest area, not measured garment density.

There is another mesh-count coupling: Blender4.4 air drag applies the same
`air_damping×0.01` velocity coefficient to **every vertex**, without multiplying
by area or mass. With unchanged scalarair1, whole-panel rigid-translation drag
sum changes1554×0.01→4380×0.01, a2.8195× increase. Lower-panel drag sum changes
8.51→16.79 while its mass changes1.4690→1.0283; drag relative to that mass also
increases2.8195×. These are native coefficient ratios, not calibrated kg/s.

[Primary drag force and Jacobian](https://github.com/blender/blender/blob/v4.4.0/source/blender/simulation/intern/implicit_blender.cc#L1394)
and [air coefficient scaling](https://github.com/blender/blender/blob/v4.4.0/source/blender/simulation/intern/SIM_mass_spring.cc#L576)
establish this count dependency. The same scalar spring controls also depend
on edge/rest geometry: structural stiffness is divided by average spring
length, and angular stiffness includes the edge rest length.
[Primary spring dispatch](https://github.com/blender/blender/blob/v4.4.0/source/blender/simulation/intern/SIM_mass_spring.cc#L375).

The newer recipe additionally places a Triangulate modifier **before** Cloth,
changing the actual solver graph relative to the old quad mesh. Consequently
this comparison supports investigating refinement/force scaling, but **does
not isolate mass allocation as the sole cause** of lost perceived weight.
Uniform-area sampling alone is not proof of mesh-independent cloth.

Do not repurpose `vertex_group_mass` as a density map: the inspected Blender
implementation assigns the same per-vertex mass coefficient and uses that
group for goals/pins. Enlarging it would reintroduce broad positional support,
change the eight-sewn-target semantics and possibly create a stiff mantle.

## Coverage limits and evidence

The old raw recording has **no actual triangles or per-frame connectivity
signatures**. Its rest-area calculation uses exact stored input triangles only.
No old native/saved topology/contact proof is reconstructed from those arrays.
The known saved diagonal/contact failure remains. This task uses no Blender,
model edit, raw disk copy or production-helper mutation.

All compared raw/input/binding/setup/build signatures were checked before and
after the analysis; every protected byte remained unchanged. Full measurements:
`D:/CodexArtWork/Lord_Cloak_Weight_R37/diagnosis_v1/OLD_DENSE18_COMPARISON.json`,
SHA256 `fa32f6b308b42f1a311697b945732ebaa7238c3e7211dfc964cd50bb77703c8c`.
Recipe is `compare_old_dense18.py` in this owned diagnosis directory.
