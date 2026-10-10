# U-VAR-01: weapon-only fitting diagnostic

Sol/Codex self-audit,2026-10-10, not independent. Contract from author: rotate weapon around its longitudinal axis in the grip; original hand/wrist must stay fixed. Failed wrist rotations already rejected and restored in sword_walk_hand_restore_r1. Scope now angle audition, no pose/mesh fitting or installed changes.

Actual production object transform: source weapon localZ roll30degrees (two requested inward30degree increments from90degree restoration checkpoint). Origin and longitudinal axis preserved. Original native right-hand/wrist/finger bases and1005 evaluated actual skinned vertices match source. Thus new original-hand gate passes; there is no hand_r assignment.

Physical fitting RED:24 actual gold pommel triangle contacts with right forearm backing. Actual contact_audit.py maps these to local z[-.068336,-.060901], world.910-.915m and lowerarm_r skinning. The diagnostic does not waive these contacts or label them passed; physical_clearance_passed=false and DIAGNOSTIC_ANGLE_ONLY_CONTACTS_PENDING. Raw pairs, hashes, worker identity and completed logs retained, collected after owned workers exited. No prior helper/scene/receipt replaced.

Four complete native front/side/quarter/grip stills visually self-inspected; native media hashes and source unchanged after render. Numeric and visual checks establish fixed original hand and actual requested object-axis rotation only, not a completed fit or animation. Closed grip contacts497 intentional; other named torso/head/shield surfaces0. Source cloth/anatomy remain inherited and unapproved by this record. Source file is untouched, rollback original restoration checkpoint.

Engineering self-review follows ENGINEERING_REVIEW.md / FAILED_CHANGE_REVIEW.md. Author angle verdict pending, physical fitting open, U-VAR-01 open and7/9 approvals unchanged. No installation/export/runtime/game/desktop use, no more wrist-turn approach.
