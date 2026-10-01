# R20: a slight inward wrist tilt

Author accepted the restored R19 source fist for continuation and requested a
slight inward wrist turn so the bow is no longer completely vertical.

The candidate turns `hand_l` and its entire finger subtree 8 degrees toward the
posed torso. The wrist joint location remains fixed. The elbow, shoulder and
all other body bones are unchanged. The source fist stays rigid in hand-local
coordinates; no individual finger pose, mesh, weight or rest-bone edits.
The bow, string and grip move together with the hand, and dependent rein ends
are rebuilt from the same grip and horse-bit anchors.

R19's former B3 bow socket remains unapproved after fist recovery. A separate bounded
mount search seeds the actual restored finger cup from its four finger curves,
rather than mirroring an unrelated old standing socket. Only the bow mount's
translation was tested; its existing string-side roll and initial upright axis
were retained. The search failed the fitting checks, so its proposed translation
is rejected and the R19 mount remains for this wrist-only comparison. Both
sides of the review comparison use this same retained mount, so the
visible difference between them is the wrist tilt alone. Exact fitting status
and sampled contact evidence are recorded in `wrist_inward_r20_receipt.json`.
A contact score is a rejection aid, not a secure-grasp certificate.

## Review and checks

32 idle samples compare the 1,018 fully hand/digit-weighted fist-core vertices
against the independent R19 source reference. Non-hand-subtree world matrices
must remain unchanged; all original local finger channels remain neutral.
The wrist pivot is fixed. This checks the requested wrist/shape correction,
not shooting, attacks, riding gaits or continuous collision freedom.
Mount contact search checks the first idle pose only; complete moving equipment
clearance remains a separate action-review task.

Headless reproduction with the uniform-scale source scene:

1. `wrist_inward_r20.py` through `art/varangian/gear/run_blender.ps1`.
2. `compose_wrist_inward_r20.py` with workspace Python/Pillow.

Output: `art/border_rider/review/wrist_inward_r20/`. Matched front, left and
three-quarter shoulder-to-hand views, plus a close grip, all real Cycles renders
with the sprite lighting and actual materials. Author review pending. No
sprites, private assembly save, installation, game launch or desktop control.
