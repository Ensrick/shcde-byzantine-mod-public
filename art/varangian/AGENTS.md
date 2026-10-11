# Varangian pose and joint protection

Read [POSE_CONTROLS.md](POSE_CONTROLS.md) before arm pose or animation work.
Author correction2026-10-11: repeated warped/tucked elbows are unacceptable;
use enforced joint limits and explicit arm controls, not direct deform-bone
rotation followed by incomplete checks. Original wrists/fingers must stay normal.

The current action-specific rig proof is
[guarded alert R3](review_tools/sword_alert_arm_guard_r3/README.md). Its native
shoulder swing/twist, hinge controls and refusal tests are implemented for the
sword arm in a new candidate. This does not certify other limbs/actions or grant
approval. Never transplant alert-style bounds blindly onto a sword strike.

Before changing a limb, inventory its actual saved constraints/drivers/control
curves. An unguarded arm must receive a calibrated candidate-only control path
with negative tests before fitting/keying. Use the protected source bind and
joint frames; do not expand/reinitialize bounds on a failed pose to admit it.
Do not write deform-arm rotations directly except restoring a frozen source or
an explicitly checked rig migration. An untouched arm may remain frozen to the
exact source action, with saved-pose preservation checks; do not pose it until
its own control path exists. Preserve all scoped fitting and animation approvals.

Pre-key acceptance must include the coupled chain, fixed joint anchors/segment
lengths, original hands/grasp, calibrated bend plane, shoulder swing/axial twist,
elbow position in the torso frame and actual equipped mixed elbow/upper-arm
skin. Forearm-only skin and triangle crossings cannot establish elbow clearance,
containment or natural deformation. Recheck saved intermediate motion and open
full equipped clips plus unobstructed elbow close-ups before author review.

Keep failed scenes/logs/helper versions and receipts. Record clinical/reference
limits honestly: local production bounds and source preservation are not a
universal anatomical certificate. No automatic author approval, sprite export,
installation or game/desktop interaction follows from these checks.
