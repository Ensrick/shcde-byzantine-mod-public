# R22 read-only arm-drive findings

Status: geometry and endpoint/bridge evidence only. These measurements are not
author approval, clinical limits, or a certification of final rendered motion.
No source, R21 builder, animation authority, or game install was written.

## Why R21 reads as a body pump

The approved p14 right elbow is bent 137.914 degrees (0 means straight). Its
shoulder-to-wrist distance is 0.166843 m, with upper/forearm lengths
0.226916/0.237002 m. The left elbow is already almost straight: 20.911 degrees,
0.473809 m reach out of 0.481809 m total. The two full hand matrices must remain
fixed to the rigid shovel; the left arm has little simple translation room.

| Quantity | p14 | R21 contact 0.86 s | R21 insertion 1.16 s |
|---|---:|---:|---:|
| Right elbow flexion | 137.914 deg | 129.037 deg | 130.203 deg |
| Right shoulder-wrist distance | 0.166843 m | 0.199794 m | 0.195529 m |
| Pelvis vertical displacement | 0 m | -0.167020 m | -0.249926 m |
| Spine_02 rotation change from p14 | 0 deg | 26.264 deg | 23.965 deg |
| Right wrist world displacement | 0 m | 0.390442 m | 0.443674 m |
| Right wrist arm residual after torso carriage | 0 m | 0.059314 m | 0.041642 m |

The residual subtracts the p14 wrist carried by the current spine_02 world
transform. It is a geometric decomposition, not a motion attribution percentage.
At insertion, the torso-carried wrist travels 0.448416 m while the actual wrist
travels 0.443674 m. Right elbow extension is only 7.711 degrees. Elbow swivel
changes cannot increase extension: flexion is fixed by shoulder-wrist distance.
The original R21 shaft pitch changes only about 47 to 52 degrees, so the fixed
low left contact forces most lowering into torso and hip movement.

## Fixed-contact recipe A

A broad length/anatomy scan found gentler viable endpoints after the initial
pitch70/roll15 endpoint. All hand_rel matrices and fingers remain exactly p14.
Recipe A uses no axial tool roll:

```
tip = (0.15, -0.78, 0.015)
pitch = 60 deg; yaw = 18 deg; roll = 0 deg
extra lean = 16 deg; pelvis drop = 0.13 m; forward = -0.02 m
left clavicle protraction = 10 deg; left clavicle drop = 20 deg
right clavicle protraction/drop = 0 deg; shift/turn = 0
```

The existing R21 `body` convention applies these *additional* angles to p14.
This is a candidate recipe, not a recommendation to expose these parameters in
the game. The target keeps underhand/overhand palm signs: left palm_up +0.2615,
right -0.5439. The source frozen thumb-to-blade measures remain +0.8641/+0.9787.

A connected read-only test used the existing p14-to-R21-prep path at 20 steps,
then scalar smoothstep interpolation from that prep to A at 60 steps. It passed
the original source-derived arm bounds and torso/shield centerline minimums of
0.02/0.05 m. At the endpoint:

| Quantity | Left | Right |
|---|---:|---:|
| Elbow flexion | 18.795 deg | 110.510 deg |
| Supination | 87.070 deg | -32.451 deg |
| Wrist extension | 15.156 deg | -10.213 deg |
| Radial deviation | -19.100 deg | -27.754 deg |
| Arm residual relative to p14 torso carriage | 0.094669 m | 0.130471 m |
| Torso centerline clearance | 0.083148 m | 0.143906 m |
| Shield centerline clearance | 0.377966 m | 0.182255 m |

Source-to-endpoint right extension is 27.404 degrees, compared with R21
insertion's 7.711 degrees. The continuous elbow branch gives left supination
87.070 degrees; an isolated endpoint fit had selected the 95-degree bound.
Endpoint-only fitting therefore overstated the left wrist constraint.
Maximum sampled native upper-arm steps across this connected test are
1.189 degrees left and 1.934 degrees right. No saved animation was created by
this script; final timing, half-frame reopening, and evaluated meshes still need
the root builder's checks.

## Remaining motion caveat

The known R21 preparation already extends the right elbow from 137.914 to about
105.8 degrees. Prep-to-A then slightly refolds it to 110.510 degrees while the
left elbow extends from about 61 to 18.795 degrees. Thus A proves a feasible
fixed-grasp branch and improves source-relative arm motion, but that particular
bridge must not be presented as a completed right-arm-driven downstroke. A
gentler preparation (less backward shoulder translation/drop) can leave more
right extension for the actual descent, or a later target can reduce right
flexion further. The root owns those trajectory choices and the visual review.

## Evidence and reproducibility

- `r21_world_relative_audit.json`: reopened R21 world and torso-relative values,
  approved-source/R21 hashes, and complete sampled points/matrices.
- `audit_r21.py`: reproducible read-only source/R21 measurement.
- `fixed_contact_endpoint_feasibility.json`: initial soft 12-degree/10 cm target
  enumeration. Its top100 tests failed wrist anatomy; this was a restricted
  target search, not a global infeasibility proof.
- `soft_body_first_pass.json`: first pitch70/yaw18/roll15 endpoint. Supination
  and deviation proximity make it less useful than the later no-roll recipe.
- `soft_body_all_passes.json`: gentler endpoint recipes and frozen-bound fits.
- `prep_bridge_results.json`: the successful connected A branch and all steps.
- `a_margin_neighbours.json`: small A neighbourhood with an additional
  left-supination cap of 92 degrees. It is endpoint-only supplemental evidence.

The existing KayKit reference receipt shows original Digging uses about 6.7 cm
hip-height range and 2.9–15.0 degrees torso lean, with much larger arm channels
than the R21 right-arm residual. This is consistent with coordinated arms and
body rather than a 25 cm squat. Its different contacts and stylized lateral
sweep prevent directly copying its path onto p14.
