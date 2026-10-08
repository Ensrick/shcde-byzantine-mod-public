# Hoplite R29: backswing and buried shove finish

**PROPOSED_AUTHOR_PENDING. Two static poses only.** No animation, interpolation,
recovery, approved shared bank, export or installation.
Installed B4 remains unchanged; the full dig/fill issue U-HOP-02 stays open.

Backswing: exact approved [p14.blend](../dig_r20/out/key/p14.blend), SHA-256 `98390e30dbe4043e30546b18d0efdf3801647f59e2879d8fc5d239fdd17fa2e4`.
Finish: `out/hoplite_end_pose_r29.blend`, SHA-256 `837db2acd124a0f1cb2ab0648ef0174a403ead97f3e91f1cd173271c7c8a2611`.
Source approval does not approve the finish or movement between these poses.

The finish places the nominal tip 8 cm below ground; actual blade bottom is 9.6 cm below it.
The right elbow retains a shallow down-facing bend:
25.000058 degrees flexion, projected-down pole alignment +0.10453.
Shaft pitch remains 45 degrees. [FAILURE_REVIEW.md](../../review/dig_end_pose_r29/FAILURE_REVIEW.md) retains R28's failed surface-contact burial gate.

R28 C's upper body and tool move together by (0.067364, -0.043152, -0.08) m.
Total authored hip support is 13 cm down with 10 degrees extra working lean.
The body fitting preference admits that drop; original hard arm/knee bounds remain unchanged.
The finish is visibly more crouched. LH retains C's 34.608284 cm conditional axial station.
Full RH grasp, both palm/radial orientations, all fingers, assets, rests, lengths,
scales, source feet and back-shield mount remain protected.

Independent saved-pose inspection has zero failures and all four scoped
skin+sleeve/cuirass/shield pairs are clear. Knees measure 74.0 degrees left,
67.7 right, bend forward within the original 4–135 degree guard and retain
the source knee hinge. Hip/ankle cones and longitudinal roll are not certified.
The distal mesh selector excludes proximal 65% of upper arms and intended joins;
these results do not establish complete anatomy or full-body collision freedom.

C surface contact to buried finish is 11.31 cm along the shaft, transverse
error below 1 micrometre, with no tool rotation. The overall p14-to-finish chord
still has 18.7 cm transverse movement: neither a full axial stroke nor animation
is proven. Burial reads clearest from the side; other views can resemble contact.

Review [side/oblique](../../review/dig_end_pose_r29/backswing_and_shove_side_oblique.png)
and [front/left](../../review/dig_end_pose_r29/backswing_and_shove_front_left.png).
Eight actual CPU images were reviewed; only the right diagnostic hides the shield.
The matching `saved_pose_checks.json`, `leg_pose_checks.json`, `lockout_check.json`,
`shaft_pitch_check.json`, insertion RED/GREEN receipts, `static_pixel_review.md`
and `manifest.json` are in that review folder. The author's pose verdict is pending.

Reproduce from the repository root in a separate workspace with headless Blender 4.4; preserve the source and captured `out/` evidence:

```text
blender -b art/hoplite/actions/dig_r20/out/key/p14.blend -t 2 --python-exit-code 1 -P art/hoplite/actions/dig_end_pose_r29/build_pose.py -- --params art/hoplite/actions/dig_end_pose_r29/end_pose.json --out art/hoplite/actions/dig_end_pose_r29/out/hoplite_end_pose_r29.blend
blender -b art/hoplite/actions/dig_end_pose_r29/out/hoplite_end_pose_r29.blend -t 2 --python-exit-code 1 -P art/hoplite/actions/dig_end_pose_r29/reference/inspect_static.py -- --params art/hoplite/actions/dig_end_pose_r29/end_pose.json --out art/hoplite/actions/dig_end_pose_r29/out/inspect_reproduction.json
blender -b art/hoplite/actions/dig_end_pose_r29/out/hoplite_end_pose_r29.blend -t 2 --python-exit-code 1 -P art/hoplite/actions/dig_end_pose_r29/reference/leg_pose_check.py -- --out art/hoplite/actions/dig_end_pose_r29/out/legs_reproduction.json
blender -b art/hoplite/actions/dig_end_pose_r29/out/hoplite_end_pose_r29.blend -t 2 --python-exit-code 1 -P art/hoplite/actions/dig_end_pose_r29/reference/insertion_regression.py -- --out art/hoplite/actions/dig_end_pose_r29/out/insertion_reproduction.json
```

Render with `--device CPU` after the preserved OptiX/CUDA failure; that fallback
changes no native pose. Earlier lighter-body failures remain in the review's
`bounded_probe_summary.json`; no general feasibility or motion-quality proof is claimed.
