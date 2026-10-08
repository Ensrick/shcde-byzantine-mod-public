# Hoplite R33: near-body initial digging hold

**PROPOSED_NEAR_BODY_INITIAL_AUTHOR_PENDING.** Review one initial/primed hold.
No new finish, pair, connecting animation, full bank, export or installation.
Author approval remains pending; B4 is unchanged and U-HOP-02 stays open.
The initial-request contract in `case.json` intentionally retains its original
development status; it is a frozen inspector input, not an approval record.

Selected native: `out/initial_pose.blend`, parameters `out/initial_pose.json`.
SHA-256: `e3194cb2bb30b8a9c236e3cb65798406533683e6f580eaaade517c04b220bf4c`.
Return to protected p14's initial body and contact/anatomy calibration, rather
than R31's extended start or R32's closer finish. p14 remains immutable:
`98390e30dbe4043e30546b18d0efdf3801647f59e2879d8fc5d239fdd17fa2e4`.

The p14 body has zero added lean/drop/forward/shift/turn. Clavicle protraction/
depression is L 15°/15°, R 15°/−15°. Rigid tool pitch/yaw/roll is 45°/60°/−60°,
tip (0.574662, −0.121739, 0.276507) m. LH axial offset stays 0.255 m; full RH/LH
source contact orientation and fingers are preserved, with no new hand travel.
Original physical bounds, 23 protected assets/rests, limb lengths/scales,
all 40 source finger bones, planted feet and back-shield mount pass inspection.

Independent `out/inspect_initial_independent.json` passes original mechanical,
near-body and arm-comfort checks with no failures. Report SHA-256:
`a3a4cddda5443a978d854c14ba974c658c248f2a690aa591dc1159d1dbe4d5a9`.
The actual working octagonal wood has a minimum torso gap of 2.53985 cm:
21 of 33 sampled rings are within 5 cm over about 29 cm of shaft length.
The maximum measured gap is 11.4779 cm; the lower haft angles outward.
The entire working span is not claimed to remain 2.5 cm from the body.
L/R elbow flexion is 86.3762°/92.0444°, reach fraction 0.729113/0.694556.
LH remains underhand (palm Z +0.5284), RH overhand (−0.1651). Original-bound
wrist reserves are L 5.9953° and R 1.7975°; bounds were not widened.

All four selected actual distal skin+sleeve/equipment pairs are clear.
Actual wood/cuirass crossings, overlaps and touches are zero; 561 samples
have no points inside the closed cuirass hull. These scoped checks exclude
proximal upper arms/intended garment joins and do not certify universal
penetration freedom, complete anatomy, balance or safe future interpolation.

The completed [independent pixel review](../../review/dig_initial_pose_r33/static_pixel_review.md)
covers four native views, both boards and the [grip close-up](../../review/dig_initial_pose_r33/initial_grips_close.png).
It confirms visibly bent arms and the working haft beside the waist. The
close-up shows LH fingers under the lower haft and RH around the upper haft,
without an obvious exposed cuff disconnection. The sleeve conceals the back
of the LH hand, and folded joins/shield occlusion limit visibility. The bowed
head, compact hold and broadside blade remain style choices for the author.
The [R31 comparison](../../review/dig_initial_pose_r33/initial_hold_before_after.png)
has different soil context: the new pose has no preview soil. Treat it as a
hold comparison, not a digging-contact or soil-interaction comparison.

Read-only inspector reproduction from the repository root with Blender 4.4.
Choose a fresh output under this action's `out`; overwrites are refused and
no scene is saved. Keep the current case and protected inputs unchanged:

```text
blender -b -t 2 --python-exit-code 1 -P art/hoplite/actions/dig_initial_pose_r33/reference/inspect_initial_pose.py -- --scene art/hoplite/actions/dig_initial_pose_r33/out/initial_pose.blend --params art/hoplite/actions/dig_initial_pose_r33/out/initial_pose.json --scene-sha e3194cb2bb30b8a9c236e3cb65798406533683e6f580eaaade517c04b220bf4c --case art/hoplite/actions/dig_initial_pose_r33/case.json --out art/hoplite/actions/dig_initial_pose_r33/out/inspect_initial_reproduction_NEW.json
```

[FAILURE_REVIEW.md](FAILURE_REVIEW.md) records the wrong-pose scope and failed
frontal fit. This initial hold does not prove a forceful shove, soil entry,
a destination, continuous motion, recovery or a complete digging cycle.
