# R126 deeper draw — no usable animation produced

**NOT READY. Failed isolated fitting trials; no complete candidate, sprites or
installation. R124 and the four R122 attack baselines are preserved.**

The author requested an animation after reviewing R125's 30 cm additional
rearward hand target. The marker was a proposed spatial target, not a fitted
pose. Its reach should have been tested before proposing the distance.

## What was actually tested

Start from the immutable native R46 source, using R124's original palm socket,
fixed spear alignment and unchanged R44 native shoulder, elbow, forearm and
wrist guards. Original fingers, bone lengths, geometry and material networks
are not edited. Keep all trials isolated under ignored `_work`.

1. Existing arm fitting with several connected torso turns/leans: target errors
   22.7–28.1 cm. These are missed targets, not completed draws.
2. Closed-form two-link reach and elbow-circle analysis. In the R124 recoil
   posture, the six sampled palm-down shaft rolls require wrist distances
   50.0–51.8 cm; upper arm plus forearm measures 46.39 cm. This proves those
   sampled configurations cannot reach the target without changing the shoulder
   frame or limb length. It does not prove all possible human poses impossible.
3. Other connected torso states, modest shoulder-girdle rotations and side
   lean: some length tests pass, but no sampled endpoint passes the unchanged
   native shoulder/wrist bounds, original grasp and shaft orientation together.
4. A coupled torso/girdle/arm fitter, with FK independently compared against
   actual Blender parent transforms. A further isolated hip-rock diagnostic
   keeps the pelvis origin fixed and counterrotates the thigh roots. This is
   not incorporated into an accepted action or a shared rig.
5. Native side, front, quarter and rear renders of the closest trial. The
   rider leans backwards excessively, as if falling. This is visually rejected
   even though its shaft angle is close to level. It is not suitable for baking.

Latest coupled trials miss the target by 11.8–13.6 cm, with several parameters
on their bounds. Trial0 has a 12.09 cm position error, its hand is 5.59 cm below
the target, and its hinge style angle exceeds the earlier 30-degree guide.
No saved intermediate trial is a passing anatomy/contact result. No complete
action or recovery was built; no full equipped motion check was claimed.

## Review and next step

Current author-approved spear alignment remains intact. Do not promote these
trials, loosen joint guards, stretch the arm or detach the wrist to reach R125.
The 30 cm target is not supported by this fitting attempt. Establish a genuinely
reachable windup in the equipped shoulder/hand frame before attempting the full
action. A closer target or a properly reviewed shoulder/grasp calibration is
needed; neither has been silently substituted for the author's requested draw.

Process correction: an isolated palm marker is not a reach proof. Future target
proposals must include fixed-length reach, grip orientation, native bound checks
and an actual equipped pose before inviting distance approval.

Recipe: `art/border_rider/candidates/shared_mount/deeper_draw_r126.py`. Modes
`--analytic`, `--girdle`, `--side`, `--coupled` and `--endpoint` are diagnostics,
not an animation builder. Use the existing headless wrapper on the R46 native
source; reports and diagnostic images stay in `_work`. Structured summary and
preservation hashes are recorded in `attempt_receipt.json`.
