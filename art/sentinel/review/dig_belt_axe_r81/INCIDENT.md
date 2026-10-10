# Sentinel digging: detached belt axe (U-SEN-03)

Author report, 2026-10-10: “I just realized the axe isn't moving with him. It's not attached during this animation.”

Status: OPEN. R80 / Units 0.1.60.3 remains installed; candidate not installed.
R79 body/shield approval remains historical evidence, not acceptance of the axe.
Installed art, DLL, metadata, configurations and log captured read-only before
modification. `baseline_receipt.json` records hashes and collection time; no file
changed during capture. Full private copy of affected art and log is local.
Non-dig texture pages are hashed in place, not duplicated. No game restarted.

## Findings

- Visible `Sentinel_Belt_Axe` is parented to `Review_Turntable`, with no action,
  constraints or skin modifier. It therefore follows the turntable, not the belt.
  Source: frozen R79 scene; `inspection.json`. High confidence, reproduced defect.
- R48 receiver transfer baked shield/bow mounts but never rebound the belt axe.
  R79 preservation and R80 export faithfully retained that omission. Previous
  checks verified unchanged equipment, not its belt-relative attachment. This
  is an attachment coverage failure, rather than a new body animation defect.
- Correction uses the original approved R61 belt triangle on the actual evaluated
  cuirass, after checking its undeformed vertex identity. Only axe rigid transforms
  are baked; mesh, outfit, material, body, fingers and other equipment are protected.

## Acceptance

| Condition | Required evidence | State |
| --- | --- | --- |
| Axe follows belt throughout dig and reverse fill | Same evaluated belt-pivot regression on R79 and reopened candidate | Pending |
| Axe stays clear of moving limbs, skirt, shield and shovel | Actual evaluated mesh sampling plus complete multi-angle Cycles review | Pending |
| Approved body, shovel, dirt, shield, quiver and hidden bow unchanged | Reopened 769-time preservation and geometry/UV/weight/material/visibility inventory | Pending |
| Complete action is reviewable | Full motion/game view, close view and matched before/after | Pending |
| Installed fix works in game | Author verdict on corrected installed bytes | Open; no installation in this round |

Runtime source, routing, statistics, audio and dependencies are outside this art
correction. No new hooks or native ABI changes are required. Export, closed-game
guarded atlas installation and rollback remain after the author's 3D review.
Offline measurements and the agent's own visual audit do not close live QA.
