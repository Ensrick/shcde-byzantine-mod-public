# Border Rider: bounded right-arm control rig R44

**R43 is rejected. Attack work is paused.** The author found the elbow twisted
unnaturally. Its collision/length tests did not establish anatomical validity.

## Actual fault found

The old wrist test explicitly removed axial twist before reporting its angle.
The rejected action therefore passed with 144–163 degrees of wrist axial roll
relative to the original baked hand frame. Its analytic elbow solve also forced
bone-local X onto the bend plane; the source's actual hinge is 8.615 degrees
away from that axis. The elbow/lower-arm relative rotation had about 7.6–8.7
degrees of off-hinge swing. These are measurements of the rejected rig, not
universal human limits. `rejected_audit.json` retains all 145 samples.

## Implemented foundation

A **separate native Blender rig candidate** adds four named right-arm controls:

| Control | Intended operation | Starting profile |
|---|---|---|
| `ANAT_R44_R_Shoulder` | Shoulder swing and upper-arm axial rotation | X -60 to 80, Y -60 to 60, Z -45 to 45 degrees relative to the calibrated source frame |
| `ANAT_R44_R_Elbow_Hinge` | Bend the elbow on its source hinge | Total elbow flexion 5–130 degrees; other rotation axes locked |
| `ANAT_R44_R_Forearm_Twist` | Pronation/supination along the forearm | -70 to 70 degrees; other axes locked |
| `ANAT_R44_R_Wrist` | Wrist flexion and deviation | X ±35, Z ±15 degrees; axial Y rotation locked |

The helper axes come from the actual shoulder/elbow/wrist and knuckle positions,
not the old deform bones' guessed XYZ axes. Rest elbow flexion is 58.128 degrees;
the native elbow channel is an offset from that rest angle. The public
`set_pose(..., elbow_flex=...)` interface accepts total flexion instead.

The original upper-arm, lower-arm and hand bones retain their rest matrices,
geometry, UVs and all finger poses. They are adapters with native rotation,
translation and scale constraints; animation must use the new controls.
`set_pose` rejects requests outside its profile before applying them. It also
rejects missing, disabled or widened native control limits. Native constraints
additionally clamp raw-channel edits that bypass the interface. These safeguards
were exercised on the evaluated rig, not inferred from UI lock flags.

Forearm rotation has its own helper/skin group. Existing lower-arm weights are
split smoothly onto it between 25% and 80% of forearm length. Proximal elbow skin
stays on the hinge bone, while distal sleeve/skin and the hand can turn together.
The neutral evaluated shape remains within 1 micrometre of the pre-control
assembly. All original vertex coordinates, polygons, UVs and shader values stay
unchanged. Right-fist coordinates in hand space are checked separately.

The old drape renderer also produced static outfit copies. Those were unsuitable
for playback of a native rig: the sleeve could stay behind when the hand moved.
This candidate binds derived visible copies with the source's actual skin weights
and an inverse linear-skinning transform at the neutral pose. The authored source
outfit remains unchanged; the derived copies preserve the neutral visible shape
within 5 micrometres and then follow the controls. Fresh-open checks select actual
visible forearm vertices and require movement during the hinge test.

## Scope and review

This is a **right-arm foundation**, not a replacement attack, a proven universal
anatomical solver, or game-ready animation. Left-arm and leg authoring still use
the existing assembly; their limits are not covered by this candidate. Bounds
are a conservative starting art profile, not a medical range-of-motion model.
Whole-body coordination, all combinations of shoulder motion, continuous body
contacts and action-specific speed limits require separate work. Do not describe
a numeric pass as visual approval. Author review is pending.

The included 2.4-second movement is a controlled **hinge test**:
45-degree flexion to 90 degrees and back, source fist unchanged. It is neither
a unit attack nor a human-authored motion clip. The seated body and horse stay
still. Review the shoulder/elbow/wrist from front, side and three-quarter views.

- `border_rider_hinge_test_side_r44.gif`
- `border_rider_hinge_test_threequarter_r44.gif`
- `border_rider_hinge_test_front_r44.gif`
- `border_rider_hinge_test_game_r44.gif`
- `border_rider_hinge_test_two_views_r44.gif`
- `hinge_test_angles_r44.jpg`
- `forearm_rotation_r44.jpg`
- `unobstructed_joint_views_r44.jpg` (shield hidden in front/side only)
- `_work/Border_Rider_Arm_Controls_R44.blend` (local native rig candidate)
- `rig_checks.json`, `saved_checks.json`, `forearm_proofs.json`

## Verification

Build tests include low/high legal flexion, forearm roll, out-of-range API
requests, raw-control edits with backward bends/twist/translation/stretch,
and writes to the original deformation bones. The saved action is checked at
49 keyed/half-frame samples. Fresh reopen verifies native constraint structure,
mesh and referenced shader/image-content fingerprints, hinge plane, limb lengths
and the evaluated original fist. All 145 known rejected R43 samples must fail
the hinge/axial-wrist diagnostics. Disabled and widened guards must be detected.
The diagnostic also has a sampled rotation-speed/loop-closure check; its 80-degree
per-second ceiling is specific to this simple fixture, not a human motion limit.

Blender's Save As remaps relative texture paths and drops unreferenced material
datablocks. Fresh-save checks use shader values/links plus actual image-content
hashes for every referenced material; raw path strings are only compared inside
the build. No missing texture is accepted as a material-preservation pass.

`saved_checks.json` records the Blender version and hashes of loaded repository
Python dependencies as well as the builder/control recipes. `--checks-only` on
the fresh-open verifier repeats validation and receipts without rendering again.

## Reproduce (headless only)

```powershell
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend -Script art/border_rider/candidates/shared_mount/arm_joint_audit_r44.py -Tag br_arm_audit_r44
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend -Script art/border_rider/candidates/shared_mount/build_arm_controls_r44.py -Tag br_arm_build_r44
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend art/border_rider/review/arm_controls_r44/_work/Border_Rider_Arm_Controls_R44.blend -Script art/border_rider/candidates/shared_mount/verify_saved_arm_r44.py -Tag br_arm_reopen_r44
python art/border_rider/candidates/shared_mount/compose_arm_controls_r44.py
```

`--no-render` on the builder repeats the rig/mesh/constraint tests and saves the
candidate without re-rendering. Use one Blender process at a time. No source
`.blend`, installed unit, runtime script or atlas is modified.

## AI authoring rules for this candidate

1. Use the named controls/API. Do not write free matrices to the original arm
   bones or use the old unlimited elbow-pole/wrist solver on this rig.
2. Keep the original fingers rigid in their original hand-local pose.
3. Preserve the elbow hinge; put axial hand turn in `Forearm_Twist`, not `Wrist`.
4. Reject infeasible targets. Do not spin the shoulder/wrist or widen bounds just
   to fit a weapon transform. Refit the target/attachment with visual evidence.
5. For an actual action, start from a suitable whole-body authored clip and
   adapt it. This diagnostic is not an animation donor or proof of choreography.
6. Test the saved evaluated result and known rejected poses before rendering.
   Show complete limb/skin views and report precisely which limbs are protected.

## References and provenance

The calibrated geometry is the existing Quaternius-derived baked uniform-scale
body, whose scene hash is recorded in the reports. It supplies source shape and
rest-joint landmarks, not a certified human action. Existing horse/rider and
outfit provenance stays unchanged; this pass adds no downloaded assets.

Local bone frames are essential to describe joint motion consistently. The
[ISB joint-coordinate recommendation](https://pubmed.ncbi.nlm.nih.gov/15844264/)
describes standard local axes for shoulder/elbow/wrist reporting; our simplified
rig uses calibrated source landmarks, not a full implementation of that clinical
standard. [Zwerus et al.](https://pubmed.ncbi.nlm.nih.gov/31210794/) report adult
mean active elbow flexion 146 degrees, pronation 80 and supination 87; these are
averages, not universal safe maxima or our specific pose profile.

[Blender's IK documentation](https://docs.blender.org/manual/en/4.4/animation/constraints/tracking/ik_solver.html)
separates IK limits from ordinary rotation constraints. This candidate uses
native FK parents/constraints, with evaluated post-checks; it does not attach
limit checkboxes to the old unconstrained analytic solver and assume protection.
