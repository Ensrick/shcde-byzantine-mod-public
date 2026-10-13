# R38 stiffness diagnosis: a fold-resistance hypothesis

Author rejected the R37 review: "Too stiff now, I'm seeing a lot of clipping
around the arms on the scale". This task diagnoses cape motion only. Prior
cape/body crossing checks did not test whether scale armor intersects adjacent
arm armor. The parallel arm investigation owns that separate defect.

No Blender solver, desktop, game, source scene, raw sample or original receipt
was modified by this diagnosis. The root owns any new solver experiment.

## Observed mechanics, not a proved visual cause

The R37 mesh is triangulated **before** Cloth. In Blender4.4, every resulting
edge becomes a structural spring; triangles do not acquire the extra shear
springs used for quads. Therefore reducing only the shear-stiffness slider
would not soften this particular solver graph. It would be a misleading no-op.

The actual3256-node fitted input has9519 structural edges and9273 interior
angular hinges. Its mean structural rest length is23.9753mm. Blender's linear
elastic coefficient is the tension/compression scalar divided by this global
mean:22/0.0239753 =917.611. This is an implementation coefficient, not a
calibrated cloth Young modulus or useful damping ratio. Vertical edges have
median12.9054mm spacing versus28.6224mm horizontally. The prior balanced area
loading is not an isotropic triangle grid or a mesh-independent material model.

Angular bending dispatch scales the elastic coefficient by edge rest length:
`k = bending_stiffness * edge_rest_length * 0.1`. At bending0.006, the median
coefficient is1.56842e-5. In contrast, the angular damping setting0.1 is passed
directly to the force function. It is not multiplied by the bending stiffness.
That function uses relative face-centroid/edge velocities projected onto the
face normals. Thus lowering an already tiny bending stiffness alone would not
remove this local fold-motion resistance. These source facts support a
specific damping hypothesis; they do not prove a visual fix.

Using the actual R37 recorded840..960 samples, an analysis-only reconstruction
estimates RMS damping-force terms135.679 times RMS angular elastic terms
(upper112.719; lower161.819). The velocities are finite differences of60fps
positions, not recorded solver-substep velocities or forces. This ratio is
**not** a dimensionless modal damping ratio, a critical-damping test or a causal
measurement. Coupled stretching, contacts, gravity, pins and headwind still
matter. Proper rigid-rotation and coherent-translation invariance are tested.

The original fitted3D rest surface contains curved/raised shoulder geometry.
Changing damping cannot promise to remove its broad shoulder shelf/front lip.
The actual protected actor supplies about79mm of vertical forcing; fabric
shape-relative motion and world hem bob must be reviewed separately.

## Narrow next probe

Reduce only angular bending damping **0.1 to0.02**. Retain stretching22,
bending0.006, structural damping3, aggregate mass2.6825, air1554/3256,
headwind2/noise0, original eight sewn targets, fitted points/UVs/triangles,
gravity, enabled colliders and the original actor. This attempts to allow fold
evolution without removing the existing bulk air drag. It is an untested
material hypothesis, not a guarantee against bounce. Do not change a suite of
parameters or slow playback to make it look better.

The root's capped241-sample probe preserves the failed baseline separately.
Compare actual120..240 to R37's actual120..240, **the same absolute solver
clock**, not its final840..960 showcase. This second cycle is still early
settling. Record local angle evolution and length strain alongside both
world/spine-relative hem and lower-panel excursion, acceleration and actual
endpoints. Numerical descriptors screen regressions; complete production-color
pixels and the author's verdict remain required.

Baseline selected840..960 absolute edge-strain p99 is0.3071%. The maximum
39.634% occurs on a tiny6.044mm pinned-to-free collar edge at native921:
IDs1/38, rows0/1,col1. Its absolute extension is about2.396mm. Report local
attachment strain separately rather than claiming the whole fabric stretches
40% or dismissing it as zero. The most compressed edge is8.512% at native840,
IDs2601/2638, rows70/71,col11. Strain limits are a diagnostic here, not newly
invented acceptance thresholds.

## Reproducible evidence and consumer

- `measure_folds.py` reads source/actual triangles and recorded positions only,
  evaluates fold/strain descriptors, and refuses changed evidence or missing
  windows. Triangle cyclic starting corners/order are canonicalized while
  preserving orientation; a first strict ordered-array read correctly refused
  Blender's equivalent output ordering, before any receipt was written.
- `compare_probe.py` refuses an incomplete probe, unexpected material/setup
  change, moved sewn binding, changed original actor record, wrong raw hash,
  missing actual connectivity records or changed evidence during readback.
  It uses the unchanged R37 `measure_bounce.py` descriptor on matched original
  material points and reports world/relative coordinates independently.
- External evidence bank:
  `D:/CodexArtWork/Lord_Cape_Arms_R38/cape_diagnosis`.
  `R37_FOLD_DIAGNOSTIC.json` is the selected failed-baseline descriptor;
  `PRIMARY_SOURCE_MECHANICS.json` preserves exact public source hashes and
  bounded excerpts. No native arrays or scenes are duplicated.

Primary Blender4.4 sources:

- [Spring graph: cloth.cc](https://github.com/blender/blender/blob/v4.4.0/source/blender/blenkernel/intern/cloth.cc#L1588)
- [Angular coefficient and dispatch](https://github.com/blender/blender/blob/v4.4.0/source/blender/simulation/intern/SIM_mass_spring.cc#L368)
- [Structural normalization](https://github.com/blender/blender/blob/v4.4.0/source/blender/simulation/intern/SIM_mass_spring.cc#L393)
- [Angular force and damping](https://github.com/blender/blender/blob/v4.4.0/source/blender/simulation/intern/implicit_blender.cc#L1923)

The root must run the eventual complete equipped solve after arm fitting,
prove updated native/saved connectivity and contacts, preserve the approved
body/rig/fists/colors/other equipment/actions, and review all actual frames.
This read-only diagnostic cannot certify the arm correction, cloth contact,
saved scene, full static preservation, loop closure or natural weight.

## Completed short probe: bounded result

The241-sample root probe completed. All actual source/pin/binding/triangle and
single-material-change checks pass, including the unchanged121-phase original
actor record. Seven in-memory corruptions are refused; an equivalent oriented
triangle representation is accepted. The probe's declared review array is
exactly the actual120..240 slice. Original evidence stayed unchanged.

The same-clock early second-cycle comparison is mixed:

| Descriptor | R37 damping0.1 | Probe damping0.02 |
| --- | ---: | ---: |
| Matched original hem, spine-relative fore/aft median excursion |80.422mm|84.700mm|
| Matched original hem, spine-relative vertical median excursion |33.556mm|25.882mm|
| Matched original hem, world vertical median excursion |98.493mm|101.183mm|
| Matched original hem, world p95 vertical acceleration |5.583m/s²|4.869m/s²|
| Median fold temporal angle range, all interior hinges |10.960°|9.758°|
| Absolute edge-strain p99 |0.2295%|0.1504%|
| Absolute edge-strain maximum |14.142%|9.715%|
| Actual120-to240 boundary maximum / RMS |44.176/21.932mm|49.123/13.925mm|

This does **not** numerically demonstrate more supple fabric. Fold motion
actually decreases, and world vertical hem excursion increases2.7%. The
reconstructed angular damping-term/elastic-term RMS ratio falls132.131 to
29.922, consistent with the changed force coefficient, but that cannot grant
visual naturalness. Relative fore/aft hem motion increases5.3% without a large
early strain/vertical-bounce regression. Fore/aft centroid drift also changes
from−3.685 to−8.534mm, so part of that excursion is settling. Repetition still
fails the12/4mm limits. Later equilibrated motion is untested.

Visual screening of this actual complete probe is needed before treating the
material as a fix. The eventual equipped solve will also have different arm
collision geometry after its separate correction, so this old-equipment short
probe cannot stand in for final cloth/contact/visual verification.

External completed receipts:

- `PROBE_COMPARISON.json`: SHA256
  `b4b3fb01ee677f6439735d33fd538f702bbc3c3085c81fc68efac90a8d50a3c4`.
- `GUARD_PROBES.json`: SHA256
  `17a523f2588c0261a70bbd0a6032a1be09084f00274cef2b548dc103517cc5ac`.
- `PRIMARY_SOURCE_MECHANICS.json`: SHA256
  `3efaa97b61786b6704ed024e69f7412c6fe88c49563dc768e808fa80309f5833`.

`FINAL_RECEIPT.json` binds these receipts and the diagnosis scripts. No native
solve, replay asset, rendering, deployment or shared-row edit was performed by
this diagnosis agent. The root owns visual review and subsequent work.
