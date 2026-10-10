# U-VAR-01: further inward sword turn / wrist fitting

2026-10-10 Sol/Codex self-audit, no independent review. Author: "rotate it about30degrees more from the topside toward him". Contract: further inward30degree blade orientation, connected grasp, protected source/meshes/materials/fingers/shield carry, one pose only. No installation involved. Author acceptance pending; previous pose is a checkpoint, not approval.

Failed independent roll: native source to60degrees, correct inward sign,46 torso and37 backing pairs,23 unexpected pommel/hand pairs. Gate stopped before rendering; failure_record, helper, native pair report, worker and log archived under failed_inward_roll. Actual region audit finds gold pommel at local z[-.069740,-.048607] / world.900-.922m, rather than blade penetration. The named torso/backing meshes include arm/cuff fittings.

Carry-fit trial0..3degrees: same pair counts; dependency probe confirms actual hand moves19.5mm at3degrees. A frozen-action carry trial moves22.4mm but contacts still unchanged. Thus whole-arm movement cannot resolve pommel against its accompanying cuff. Earlier hypothesis of animation resets as sole cause is not established. Both failed candidate/helper/log/worker/trial sets archived. That trial also explored .94 pommel finger weighting after the23 extra pairs measured.948382 minimum; this classification relaxation is NOT used by selected wrist R4.

Wrist R3: rotates the complete right hand/sword30degrees around actual wrist using the blade axis, keeping previous R3 grasp. Candidate stopped at desired-versus-evaluated wrist matrix1e-6 gate. Failed helper/log/worker archived. Native inventory: hand QUATERNION, no constraints; rig no drivers; action frozen only in static memory. Actual residual2.235e-6 (float32 quaternion/matrix conversion), not native clamping. Desired and actual pose agree; remaining concern was numerical tolerance. Actual probe retained. Selected R4 uses5e-6 for computed wrist/grip conversion, source/finger preservation remains1e-6; no native limits/constraints weakened.

Regression: independent-roll baseline fails actual pommel/cuff contacts; wrist R4 with exact same original .95 grip classifier passes torso/backing/head/shield0 and unexpected hand pairs0 (540 handle,68 pommel rim). Actual hand/finger grasp relation preserved to2.06e-6. Wrist pivot error4.77e-8m, blade-axis error1.88e-7; sword grip origin travels47.75mm about wrist instead of disconnecting from hand. No shoulder carry change retained. Geometry hash unchanged; source/prior report hashes stable. Complete front/side/quarter/grip native stills visually self-inspected, full-body margins checked and media hashed. All logs archived after owned process exit; no live/installed logs overwritten or concurrent workers terminated.

| Acceptance | Actual evidence |
|---|---|
| Further30degrees topside toward body | Signed upper edge direction check, native views; author pending |
| Keep grasp coherent | Wrist+sword transported together, fixed wrist pivot and actual matrix check |
| Preserve fingers/source geometry/earlier scenes | Basis/mesh/source hashes stable; no source scene save |
| Avoid unsafe sword/cuff/body contact | Actual named surfaces and original grip region gate pass at frame15 |
| Full action/cloth/export/runtime | Open, outside this still correction |

Bounds: no clinical anatomy certification, full containment, all-frame or fresh cloth test. No explicit hand-skin/cuff contact audit beyond visual close-up; sword/cuff surfaces covered by named kit meshes. All failed outputs retained; final action pending author verdict. Rollback is protected source and previous R3 still, byte-identical. Self-audit against ENGINEERING_REVIEW.md / FAILED_CHANGE_REVIEW.md; U-VAR-01 remains open.
