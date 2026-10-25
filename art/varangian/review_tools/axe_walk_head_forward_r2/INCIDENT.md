# Axe walk axial orientation: author review failed, October25

Observed author report: "The orientation of the axe in his hand is wrong" and
"Head of the axe shouldn't be sticking out to the side". Rejected checkpoint
is R1 E, SHA2560d84d87d27a5a3cc5b9f9f41bccc8205d349db7fd05c46b603e687932df58fa0,
from helper commit ae31943190. No sprite/export/install or live-game stage is
involved. Its original scene, complete clips, checks and receipts are preserved;
FAILED_R1_E.json records their hashes. The verdict remains rejected even though
the earlier preservation and shield checks passed.

| Contract | Evidence and result |
| --- | --- |
| Head faces forward rather than laterally | Complete241 quarter-frame direction regression: E forward dot never exceeds0.388; its edge lateral component is at least0.953. Saved R2 forward dot is at least0.922, lateral component at most0.206. |
| Rotate the weapon in the fixed grip | Existing displayed axe quaternion spline and handles right-multiplied by constant -90degree localZ rotation. Grip origin unchanged; shaft vector error below0.00000054. |
| Preserve normal hand, wrist, fingers and complete walk | All73 bone world matrices exactly match E over241 samples.31 other visible mesh transforms and cloth values match exactly.64 original native mesh payloads and173 original action payloads preserved. |
| Preserve equipped clearance |121 actual saved axe surface comparisons against named arm/body/armor/cloak/head meshes find no crossings outside intentional pure right-fist contact; axe remains above the floor. Sampled surfaces are not universal containment or continuous collision. |
| Review complete action and orientation | Fresh3-view full loop, matched front/quarter/side orientation proofs and unobstructed right arm/grip proofs. Actual opened images and limits recorded in VISUAL_REVIEW.json. Author verdict pending. |

Production path audit: the displayed mesh is Varangian_SharedRest_OneHand_Axe,
parented to Shared_Humanoid_Height with its own separate quaternion action.
It is not the hidden Varangian_Core_one_hand_axe_Weapon. An initial read-only
probe picked that hidden historical object; all helper/report/log evidence was
preserved before correcting the selection from manifest_e.weapon. No geometry
or animation edit used the hidden object. The walk's visible mesh has6743 head
vertices at localZ above0.4m and its blade extends in local-Y, opposite the hidden
Core's local+Y. This sign is measured, not inferred from the old mount helper.

Root cause, high confidence: R1 preserved the older walk's weapon matrix without
testing the orientation of its actual blade. Its preservation gate therefore
protected the reported defect. The corrected gate is separate from hand/stride
preservation and fails the rejected scene first. Rotating the right wrist would
violate the protected behavior and was not performed.

Correction: a new axe action is copied from the existing action. Synchronized
quaternion curve values and Bezier handles receive the same constant axial
quaternion. Original curves remain stored unchanged. The corrected scene is
saved separately, then reopened and checked against source241 quarter-frame
samples, including closure. Maximum full expected-axe matrix error is0.00000209;
closure error is0.00000006. No source scene or old receipt is rewritten.

Sol's formal self-audit under ENGINEERING_REVIEW.md and FAILED_CHANGE_REVIEW.md:
failed checkpoint and exact reports preserved, actual selected visible object
audited, directional baseline RED reproduced, isolated rigid-prop correction
made, saved complete regression GREEN and fresh multi-angle images inspected.
This is a same-agent audit; no independent review or real-time playback claim.
Original gait/sole/floor/crossfade and kinematic cloth limitations remain.
No shader/modifier-universality or clinical anatomy certificate is claimed.
Current author review is pending; this incident is not closed by numeric passes.
