# Original sword hand/wrist restored

Author correction2026-10-10: "Return his hand back to the way it was before any of this nonsense you idiot". Original sword Walk R2 source300906a0, frame15, complete right arm/hand/finger pose restored. Both rejected wrist-turn previews abandoned. Earlier blade-only90degree checkpoint and proposed shield setting retained; further sword orientation fitting deferred with hand/wrist fixed. No new arm pose or full action authored.

![Hand](../../review/sword_walk_hand_restore_r1/restored/restored_hand_grip.png)
![Front](../../review/sword_walk_hand_restore_r1/restored/restored_hand_front.png)
![Side](../../review/sword_walk_hand_restore_r1/restored/restored_hand_side.png)
![Quarter](../../review/sword_walk_hand_restore_r1/restored/restored_hand_quarter.png)

Actual1005 evaluated original right-hand/finger skin vertices compare to source with0m displacement. Hand world matrix residual2.38e-7 and basis5.96e-8, right arm/finger basis preserved1e-6, wrist roll0. No hand_r mutation in final helper. Actual physical sword/grip gates retained. All four native views self-inspected, full-body margins positive. Source scenes and all rejected helpers/media/receipts preserved unchanged. Separate author rejection receipt supersedes old pending states; no automatic author acceptance. Approvals7/9 unchanged, U-VAR-01 open. One still only; no fresh cloth, loop edits, export/install/runtime/game/desktop changes.

See INCIDENT.md for the failure and restoration. Exact source/helper/media/check hashes in REVIEW_RECEIPT.json. Reproduce using headless Blender4.4,2threads, --python restore_r2.py with a fresh owned output folder.
