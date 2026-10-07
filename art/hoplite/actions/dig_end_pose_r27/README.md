# Hoplite R27: static end-of-shove destination

**PROPOSED, not author-approved. One pose only.** The latest author explicitly
asked to return to the working stance and settle the destination before
animating anything between the poses. No interpolation, recovery, loaded dig,
shared bank, sprite export or installation is included. Installed B4 remains
unchanged and U-HOP-02 stays open.

Start: exact approved R20 p14 (`hoplite-dig-primed-v14`), SHA256
`98390e30dbe4043e30546b18d0efdf3801647f59e2879d8fc5d239fdd17fa2e4`.
Destination: `out/hoplite_end_pose_r27.blend`, SHA256
`8f34d30de732535a5e3130b997acf3e6c3fa17df2a605e33ec695f6a74f0d979`.
See [matching static comparison](../../review/dig_end_pose_r27/start_and_end.png)
and [failed-change review](../../review/dig_end_pose_r27/FAILURE_REVIEW.md).

The original shaft slant is retained: actual pitch45 degrees versus p14's
47.01 and rejected R26's55. The blade tip touches the ground plane; it is not
deeply buried. The right elbow moves down/front from its rear head-high source
position. Modest10-degree extra working lean and5cm hip support accommodate
the arms while both feet retain their source world transforms. The full RH
grasp and both contact orientations/radial offsets/finger bases are unchanged.
The LH moves28cm toward the handle, using the prior conditionally authorized
axial-only slide; grasp spacing remains about41.2cm. This is a proposed endpoint
choice, not approval of that slide or a path between hand stations.

The saved scene is reopened independently. One-pose checks pass original
hard wrist/elbow limits, unchanged meshes/rest/lengths/scales, source feet,
back-shield mount, complete contacts/fingers and actual distal skin+sleeves
against cuirass/shield. All four scoped mesh pairs have zero crossing counts.
Proximal65percent of upper arms and intentional shoulder joins are outside
the mesh selection; nesting/penetration depth, materials and full-body
collision freedom are not certified. Pure FK records arm/girdle versus
body contribution separately; this is not motion dynamics.

All six production PNGs were opened: front, true right side and front34 for
both poses. Only the right diagnostic hides the shield during rendering.
Other views are fully equipped. The independent pixel review finds the
destination presentable for a pose verdict, with normal-looking visible
grips/sleeves and a slanted tool. Front projection foreshortens the shaft.
Numeric and agent review passes do not replace the author's verdict.

Preferred35–40degree static targets were not achieved by the bounded sampled
cases; their diagnostics remain local/ignored and are summarized in the review.
This is not a general impossibility proof. The feasible45degree destination
was selected instead of steepening the tool or widening anatomical caps.

Build reproducibly in headless Blender4.4 on the exact p14 source:

```text
blender -b art/hoplite/actions/dig_r20/out/key/p14.blend -t 2 --python-exit-code 1 -P art/hoplite/actions/dig_end_pose_r27/build_pose.py -- --params art/hoplite/actions/dig_end_pose_r27/end_pose.json --out art/hoplite/actions/dig_end_pose_r27/out/hoplite_end_pose_r27.blend
```

`build_pose.py` reuses the original native body/FK and bounded elbow fitter;
its trajectory/pose(t) are never called. `render_static.py` accepts only one
pose and uses the existing production material/mask recipe. `inspect_static.py`
reads the saved scene independently and refuses changed protected assets or
unsafe targets. Raw receipts stay in ignored `out`; review copies only normalize
repository paths and preserve capture hashes. All current source approval,
R26 rejection and prior failed evidence remain in `DIG_CURRENT.json`.
