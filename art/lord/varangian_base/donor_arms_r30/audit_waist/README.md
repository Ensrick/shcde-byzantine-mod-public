# Independent R30 waist review (read-only)

Reviewer: Sol subagent `waist_rig_review`, 2026-10-11. This review does not edit,
save, export or install a model. Root owns the integrated candidate and author
review. Source is the exact R29 native scene SHA
`d94d13efdafa8a294ae486fe67ad8821f7eebb7fd699f2a7b7f6b05b7eb6896d`.

Author: “The belt doesn't bend naturally with the armor ... the skirt under the
belt juts out when he walks.” Retain the improvement, original full skirt shape
and protected source lower-panel motion. Do not clear intersections by shrinking
the skirt or suppressing its legs.

## Native findings

`inspect_waist.py` samples 25 saved native walk phases, 240–360 every five frames.
The belt has 428 vertices, padding 463; both use `spine_01=1` and Preserve Volume.
They remain rigid in lumbar-relative coordinates (measurement roundoff only).
The torso uses linear skinning. At belt height 0.945–1.025 m its mean weights are
pelvis .3484, spine_01 .5434, spine_02 .0870, plus .0211 summed thigh influence.
Its belt-zone points move up to **51.02 mm relative to lumbar** during the same
walk. Contiguous surfaces therefore do not share the deformation field.

R29 skirt vertices at raw Z >=0.87 m are rigid lumbar. The 0.80–0.87 transition
retains mixed native influences: displacement up to148.25 mm relative to lumbar,
radial outward excursion up to69.88 mm. This identifies the moving mounting
transition, not a proof that every such excursion is a visible defect. Protected
lower panels below0.80 m retain the original leg following.

`topology.py` finds seven disconnected belt components, one padding component,
two torso components and50 skirt components. Decorative trim and panels include
long edges that cross the lower/upper weight transition. Over25 native phases,
skirt transition edge stretch peaks2.246x and compression bottoms at.249x.
Torso lower-edge extremes reach4.08x. Small geometric details can magnify ratios;
these are warning diagnostics, not acceptance thresholds or a garment stress sim.

All four have Armature plus Collision. Collision is for the separate cape
simulation; none has Cloth or a native inter-garment collision solver. Rebinding
only the skirt to a rigid belt does not solve the torso/belt driver mismatch.

## Analytically evaluated proposal, not a saved candidate

`field_probe.py` uses saved native rest/pose matrices without mutating a Blender
object. It evaluates one smooth shared raw-height pelvis/spine_01/spine_02 field
on the waist surfaces; original skirt skin fades to the field only above0.80 m.
Torso skin fades back to original over1.04–1.12 m in this diagnostic. In an actual
candidate, start that upper fade above1.08 m so the padding's uppermost1.073 m
also shares the field. The probe knots are exploratory, not donor-derived facts:

| Height | Pelvis | Spine 1 | Spine 2 |
|---|---:|---:|---:|
| .80 | .90 | .10 | 0 |
| .90 | .65 | .35 | 0 |
| .98 | .35 | .58 | .07 |
| 1.025 | .10 | .75 | .15 |
| 1.12 | 0 | .10 | .90 |

The baseline skirt is reproduced to2.21e-7 m; protected lower-panel motion stays
at that roundoff tolerance. Belt/padding would need linear skinning for the same
multi-bone field to exactly match the torso/skirt mathematical deformation.
Their current single-bone Preserve Volume is equivalent; multi-bone is not.
Do not switch the entire skirt to Preserve Volume, which would change protected
lower motion.

The shared field reduces lower-torso extreme stretch4.08x ->1.36x, but a.87 m
skirt blend end worsens transition peak2.246x ->2.415x. Merely widening the blend
to.92/.94 m worsens it further to2.946x/3.307x. It therefore must not be described
as a completed natural rig or selected solely on intersection counts. The belt
also gains deformation (peak local edge1.56x, .35x compression); full native
visual review must distinguish desirable bending from a rubbery fitting.

## Recommendation for the integrated correction

1. Make the waist surfaces share a continuous anatomical field in their actual
   overlap: lower torso, belt strap, pad and skirt mounting strip. Exclude direct
   thigh/arm influence from this field; keep lower source skirt skin intact.
2. Preserve the full raw skirt and lower motion. Use one declared narrow upper
   transition. Never make the transition taller merely because it sounds smooth.
3. Inspect the native complete walk and fixed source/candidate seam phases. Add
   waist driver consistency and local edge-strain evidence to the guard alongside
   existing geometry, fist, action, material and lower-panel preservation tests.
4. If the shared field still visibly flares, use a narrow pose-corrective or an
   articulated seam cage above0.80 m with raw Basis geometry preserved. This has
   not been implemented or validated here. Long sparse edges can require a
   geometric attachment solution rather than only a different weight profile.
5. Treat the seven separate belt components separately if hard fitting details
   visibly deform. A rigid buckle can follow the belt's center frame while the
   leather strap bends; arbitrary vertex hiding is not a fit.

External evidence:
`C:/CodexArtBackups/lord-varangian/donor_arms_r30/audit_waist/inspection_v1/waist_diagnosis.json`,
`topology_v1/topology.json`, `field_v1/field_probe.json`.
No renders, cloth bake, equipment changes, installation or author acceptance are
claimed by this subtask. Root must reopen and audit the actual saved candidate.

Continuation: [original skin and shared-field alternatives](ALTERNATIVE_FIELDS.md)
compares the complete original R27 upper skin, field values derived from that
source, and near-pure pelvis mounts. It separates tiny detail-edge extremes from
long edges and documents the measured torso-derived upper field extension.
