# R6 Right Elbow Rejection

Owner/reviewer: Sol (Codex), self-audit, 2026-10-09. X-ORDERS-03 OPEN.

Author report, preserved verbatim:

> I thought we had some IK/FK constraints, angle limits and degrees of freedom restrictions to not allow the elbow to become inverted like it is on the right arm. Other than that, the model is looking ok at fist glance

R6 is rejected for right-arm anatomy. The latter sentence is not whole-model,
motion or garment acceptance. No game installation was changed. The failed
scene/media/receipt remain intact, source commit `3d3cd48807`, scene SHA256
`7ffa7d6dba4d97ab0e6cb83669ee2174199b5a1039a059ac16fab6bb1f21602d`.
Collection is a read-only static file inspection, not live-game evidence; all
final reports bind actual source hashes and refuse overwrite.

## Acceptance Matrix

| Condition | Evidence/Status |
|---|---|
| Explain why existing safeguards missed inversion | Actual native constraint/IK inventory plus R6 FK helper review; reproduced |
| Reject the failed right arm before saving keys | Pinned R6 fails rest-calibrated guard for upper/forearm axial twist and hinge error |
| Correct right elbow with source anatomy intact | Native-rest coupled chain; independent reopened checks and front/side/oblique pixels; author pending |
| Preserve other accepted relationships | Source mesh/weights/rest/fingers/action curves, torso/legs/left shield/sword size checked separately |
| Sword remains down, clear of body and floor | Actual equipped triangles, lowest point and all-angle render; not only a hand-origin check |
| Enforce FK and native IK/DOF boundaries | Active local hinge limits plus pre-key raw/evaluated guard; original obsolete IK remains muted |
| Reject bypass and restore failed fits | Actual native negative mutations, repeated exact rollback and widened-limit reinitialization refusal |
| Do not imply completed actions or clean cloth | Static-only proposal; inherited garment contacts and full actions remain OPEN |

## Findings

**P1, reproduced, high confidence:** `rest_pose_r6/build.py` calls the older
`mounted_posture_r14/fit.py:limb` directly; its calibration uses the current
posed bend. The lower segment's direction-only transport and socket/wrist checks
leave axial roll unbounded. The R6 path never invokes an anatomical guard.
Remediation: rest-bone calibration, coupled hand/weapon fit, pre-key rejection.

**P1, reproduced, high confidence:** native RightArm/RightForeArm have no active
rotation constraints and all their IK angle limits are off. The old hand IK
constraints are muted. They cannot constrain direct quaternion authoring.
Remediation: explicit native elbow hinge/pronation settings in the separate
candidate; raw author values are rejected as well as evaluated output.

**P2, reproduced:** the prior audit's zero socket gap, unchanged lengths and
small wrist-axis angle all pass R6 despite the author's visible inversion.
Those checks remain useful, but are not anatomical proof. The new gate records
signed flex, off-hinge rotation and axial twist separately, and reopens the
saved file. Visual approval is still necessary.

## Retained Trials

- Probe A hit an RNA metadata serialization error before writing a report;
  corrected read-only probe B succeeds. Source unchanged.
- Fit A refuses a 77-degree wrist bend while preserving the old hand world pose.
- Fit B refuses a missing inherited sword-axis receipt key; the actual current
  blade principal axis is measured instead.
- Fit C corrects hinge roll but makes the sword too horizontal and intersects
  the body with the pommel. Actual R6 contact audit fails (356 pommel/body pairs).
- Fit D clears equipment contacts but fans the sword sideways; front pixels
  reveal clipping despite the acceptable side view. Not delivered.
- Fit E exposes a bad negative-test assumption: adding +100 degrees to -60
  degrees is legal +40, not excessive pronation. Correct the test's signed
  injection, not the limits. Fit F uses the same pose parameters and passes.
- Final G adds native limits without materially changing evaluation, then
  exercises actual raw native rejection/rollback and independent reopen checks.

## Open Risks / Review

Local trial bounds do not certify shoulder physiology or clinical pronation.
The fitted upper and wrist twist are near their trial boundaries and need
ordinary visual scrutiny. The native constraint is a safety backstop, not a
replacement for the pre-key guard or equipped contact tests. R6 garments retain
body/helmet contact debt; no new cloth simulation or complete-motion clearance
claim is made. Original source actions are retained unchanged, not reapproved
under this new rest-only constraint profile. No sprites, install, launch, focus
change, or independent reviewer. Author review of the final exact preview is
pending; preserve the R6 checkpoint for rollback.
