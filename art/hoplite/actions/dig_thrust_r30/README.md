# Hoplite R30: connecting approach and buried shove

**IN_DEVELOPMENT — saved-scene checks and sampled pixel review complete; author review pending.** The author's
go-ahead authorizes trying the connection from exact p14 to the R29 finish.
It does not approve this stroke, a full dig or installation. Installed B4
remains unchanged; lift, toss, recovery, export and an approved full bank are open.

`case.json` sets 60 fps over 1.2 seconds: approach to contact at 0.9 seconds,
then the axial contact-to-burial segment ending at the saved R29 pose.
Candidate A failed the independent 145 full/half-frame check with 23 failures.
Candidate B is `out/hoplite_thrust_r30_b.blend`, 73 native poses, SHA-256
`28935bec30b1607f41f6123978d8cdb57bbf8d2330c83871958c90456cddc578`.
Its independent 145-sample saved-scene inspection passes with zero failures.
Render coverage and independent sampled pixel review are complete. No exterior break was found in the rendered selection; motion forcefulness remains for the author to judge.

Protected source is [p14.blend](../dig_r20/out/key/p14.blend), SHA-256
`98390e30dbe4043e30546b18d0efdf3801647f59e2879d8fc5d239fdd17fa2e4`.
The endpoint is [R29](../dig_end_pose_r29/out/hoplite_end_pose_r29.blend), SHA-256
`837db2acd124a0f1cb2ab0648ef0174a403ead97f3e91f1cd173271c7c8a2611`.
Reopened checks confirm those exact native endpoints. The RH source contact
stays fixed. LH translation varies only along the
shaft from 0 to 0.34608284 m, preserving source palm/radial orientation and all
fingers. Original source assets, rests, lengths, scales and arm/knee bounds remain.

The initial shared-progress path added left skin identities 24/25 near the
source join. `soft_dep` changes left shoulder depression timing within the
existing pose workspace; its 21 sparse samples passed the local screen, but A
still added left skin contacts at frames 10–19 and turned too sharply near contact.
B uses 4 degrees of depression relief and a gradual final elbow-pole blend after
approach progress 0.75. Original guards/contacts remain unchanged. See
[FAILURE_REVIEW.md](FAILURE_REVIEW.md) and the archived failed A receipts.

`out/inspect_b_independent.json` checks 73 native and 72 half-frame samples;
matching review copy: `../../review/dig_thrust_r30/saved_motion_checks.json`.
There are no new left skin identities; the other three audited skin+sleeve pairs
are clear. Forty original fingers, contacts, assets/rests/lengths/scales, source
feet/shield, endpoints and original arm/knee guards pass their scope. Maximum
rotation step is 2.7164 degrees against 8; anatomy-angle step is 3.6315 against 6.
Sampled contact residuals reach 0.09539 mm / 0.01057 degrees. After contact the
tip enters monotonically along the shaft to 8 cm nominal burial. This is numerical
evidence, not a pixel or human-quality verdict.

The CPU preview contains 37 frames (1–73, step 2) in right, front34 and left
views: 111 native 480 px PNGs. The review folder contains
[three-angle playback](../../review/dig_thrust_r30/connected_thrust_three_angles.gif),
three all-frame boards and three phase-detail boards. Main review of the six
boards found no obvious grasp inversion, sleeve gap or knee inversion. Independent
review is still examining early left garment overlap and the decoded GIF;
independent sampled pixel review found no exterior break; author verdict remains pending.

The case's rotation, displacement and wrist-step thresholds are predeclared
continuity review targets, not new physical anatomy bounds. Hip/ankle cones,
full-body collision freedom, cloth quality, arm-dominant force and natural
motion are not certified by the sparse fit. The R29 finish is more crouched;
the whole backswing-to-finish trajectory is not an axial-only translation.

Reproduce from the repository root in a separate workspace using headless
Blender 4.4. Preserve the protected sources and captured `out/` receipts:

```text
blender -b art/hoplite/actions/dig_r20/out/key/p14.blend -t 2 --python-exit-code 1 -P art/hoplite/actions/dig_thrust_r30/build_thrust.py -- --params art/hoplite/actions/dig_thrust_r30/case.json --out art/hoplite/actions/dig_thrust_r30/out/hoplite_thrust_r30_b.blend
blender -b art/hoplite/actions/dig_thrust_r30/out/hoplite_thrust_r30_b.blend -t 2 --python-exit-code 1 -P art/hoplite/actions/dig_thrust_r30/reference/inspect_motion.py -- --params art/hoplite/actions/dig_thrust_r30/case.json --out art/hoplite/actions/dig_thrust_r30/out/inspect_reproduction.json
```

Human reference remains the previously viewed KayKit Tools `Digging` material
and the author's protected stance, recorded in `case.json`. Source approval,
R29 static receipts and the go-ahead do not replace a verdict on actual R30 motion.
