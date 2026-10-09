# Heater Orientation Review

Issue X-ORDERS-03, self-audit by Codex, 2026-10-08. No game installation changed.

Author: "Well, actually all of it, it looks very tiny" and "The heater shield
from what I can see is practically backwards?" The earlier "Fantastic" is
positive feedback with these corrections, not complete equipment approval.

| Requirement | Protected Behavior | Rejection Condition |
| --- | --- | --- |
| Entire sword visibly larger | Same D pommel, materials and physical fist | Partial-only scaling or altered body/fingers |
| Heater painted face outward | Actual wooden grip remains in the palm | Back outward, hand/arm through board, floating rivets |
| Reviewable evidence | Same source/frame/camera/lights | Cropped whole weapon or individually normalized comparison |

## Reproduction And Cause

R4 fit.py negates the old board's Y axis when forming the target frame, despite
the new paint being on the opposite donor face. Painted face and rear hardware
confirm the source side independently. Actual saved R4 paint normal points
against character forward (dot -0.99714). At frame270, actual board/body test
finds280 triangle pairs, dominated by the left hand and forearm. Prior R4 audit
only tested right-hand metal clearance; it did not establish this heater fit.

First R5 trial A rotates around the board's long silhouette axis. That differs
from the authored wood grip axis, changing handle direction and leaving up to143
board/body pairs over16 phases. The complete trial, audit and five views remain
private and unchanged. Its whole-character render also crops the enlarged blade
at the old camera scale, so it is not a deliverable.

Fresh evaluated-hardware inspection finds the copied Studs Mirror modifier still
references the old R4 board. Its mirror duplicates float outside the new outline.
Copying an object/mesh preserves this object reference; it does not remap it.
The final B recipe explicitly remaps that reference to the copied board.

## Correction

Use the actual wood grip axis and center, not shield outline PCA, for the turn.
The same-axis stand-off scan fails at0/0.025/0.05 scene units and first reaches
zero board-body pairs at0.075 in six ready-idle phases. B uses0.085 and adds short
metal supports while retaining the authored grip and strap geometry. Source and
new copied geometry/UV signatures remain unchanged. New support geometry is
separate; the old scene is the rollback checkpoint.

Five body views use a wider fixed camera; baseline and corrected equipment are
rendered at this same scale. Isolated sword comparison uses one fixed transform,
so the requested25% enlargement is not silently undone by normalization.

Read ENGINEERING_REVIEW.md and FAILED_CHANGE_REVIEW.md before this correction.
Fresh-open audit and final inspected images are recorded in manifest.json.
Numeric passing evidence remains PROPOSED until the author's rendered verdict;
complete actions, strap compression, fresh cloth and other shield fits are not
certified. No runtime/dependency/install/log writes or game launch occurred.
