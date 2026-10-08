# Hoplite R28: static near-lockout destination

**PROPOSED; author approval pending. One pose only.** No animation,
interpolation, recovery, loaded dig, shared bank, sprite export or installation.
Installed B4 remains unchanged and U-HOP-02 stays open.

Start: exact approved [p14.blend](../dig_r20/out/key/p14.blend), SHA-256
`98390e30dbe4043e30546b18d0efdf3801647f59e2879d8fc5d239fdd17fa2e4`.
Destination: `out/hoplite_end_pose_r28_c.blend`, SHA-256
`8ea336d58857e63a61745cdf48639f1c35fcb56db484890693358bf5abc7ffdf`.
The source approval covers the starting stance, not this destination.

R27 was rejected for its upward, deeply folded right elbow. C measures
25.000086 degrees right elbow flexion versus R27's 94.19 degrees; zero means
straight. Its bend pole aligns toward projected down (+0.10453). The shaft
measures 45.000009 degrees versus p14's 47.010156 degrees. The blade tip touches
the ground plane; no deep burial or loaded movement is demonstrated.

The complete RH contact, both palm orientations/radial offsets and all fingers
remain p14. The conditionally authorized LH axial station is 34.61 cm toward the
handle, about 6 mm farther than trial A. C includes 10 degrees extra working
lean and 5 cm hip support while feet and the back-shield mount retain source
transforms. Original assets, rests, lengths, scales and hard bounds remain.

`end_pose.json` freezes C's exact elbow positions. The builder applies these
positions directly through the native solver, which rejects reach, segment
length and original wrist/elbow violations. It clears animation data and saves
only frame 1; it never calls a trajectory or interpolates between poses.

Independent `out/inspect_c_independent.json` passes protected pose checks and
finds zero skin or sleeve crossings in all four audited arm/cuirass and
arm/shield pairs. Trial A failed with three right sleeve/cuirass crossings;
[FAILURE_REVIEW.md](../../review/dig_end_pose_r28/FAILURE_REVIEW.md) retains that stage.
The distal selector excludes proximal 65% of upper arms and intentional joins;
nesting, penetration depth, full-body collisions and motion quality are unproven.

Review: [source/destination](../../review/dig_end_pose_r28/start_and_end.png),
[elbow comparison](../../review/dig_end_pose_r28/elbow_before_after.png),
[pixel review](../../review/dig_end_pose_r28/static_pixel_review.md), and pinned
`saved_pose_checks.json`, `lockout_check.json`, `shaft_pitch_check.json` and
`manifest.json` in the same review folder. Only the right diagnostic hides the
back shield; front/front34 remain equipped. Agent checks do not grant author approval.

Run from the repository root in a separate reproduction workspace; preserve
captured evidence in `out/` and the protected p14 source. Use headless Blender 4.4:

```text
blender -b art/hoplite/actions/dig_r20/out/key/p14.blend -t 2 --python-exit-code 1 -P art/hoplite/actions/dig_end_pose_r28/build_pose.py -- --params art/hoplite/actions/dig_end_pose_r28/end_pose.json --out art/hoplite/actions/dig_end_pose_r28/out/hoplite_end_pose_r28_c.blend
blender -b art/hoplite/actions/dig_end_pose_r28/out/hoplite_end_pose_r28_c.blend -t 2 --python-exit-code 1 -P art/hoplite/actions/dig_end_pose_r28/reference/inspect_static.py -- --params art/hoplite/actions/dig_end_pose_r28/end_pose.json --out art/hoplite/actions/dig_end_pose_r28/out/inspect_reproduction.json
blender -b art/hoplite/actions/dig_end_pose_r28/out/hoplite_end_pose_r28_c.blend -t 2 --python-exit-code 1 -P art/hoplite/actions/dig_end_pose_r28/reference/lockout_regression.py -- --out art/hoplite/actions/dig_end_pose_r28/out/lockout_reproduction.json
blender -b art/hoplite/actions/dig_end_pose_r28/out/hoplite_end_pose_r28_c.blend -t 2 --python-exit-code 1 -P art/hoplite/actions/dig_end_pose_r28/reference/shaft_pitch_regression.py -- --frame 1 --out art/hoplite/actions/dig_end_pose_r28/out/pitch_reproduction.json
blender -b art/hoplite/actions/dig_r20/out/key/p14.blend -t 2 --python-exit-code 1 -P art/hoplite/actions/dig_end_pose_r28/render_static.py -- --recipe-json art/hoplite/actions/dig_end_pose_r28/case.json --out art/hoplite/actions/dig_end_pose_r28/out/start_review_c --frames 1 --views right,front34,front --size 480 --samples 12 --soil-preview --diagnostic-clear-right
blender -b art/hoplite/actions/dig_end_pose_r28/out/hoplite_end_pose_r28_c.blend -t 2 --python-exit-code 1 -P art/hoplite/actions/dig_end_pose_r28/render_static.py -- --recipe-json art/hoplite/actions/dig_end_pose_r28/case.json --out art/hoplite/actions/dig_end_pose_r28/out/end_review_c --frames 1 --views right,front34,front --size 480 --samples 12 --soil-preview --diagnostic-clear-right
python art/hoplite/actions/dig_end_pose_r28/assemble_static.py
```

Human reference remains the previously viewed KayKit Tools `Digging` material
and the author's p14 stance, as recorded in `case.json` and the retained R21
research receipt. R27 history remains immutable in `DIG_CURRENT.json`.
