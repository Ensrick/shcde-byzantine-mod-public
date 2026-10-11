# Sentinel digging: detached belt axe (U-SEN-03)

Author report, 2026-10-10: “I just realized the axe isn't moving with him. It's not attached during this animation.”

Status: OPEN. R80 / Units 0.1.60.3 remains installed; candidate not installed.
R79 body/shield approval remains historical evidence, not acceptance of the axe.
Installed art, DLL, metadata, configurations and log captured read-only before
modification. `baseline_receipt.json` records hashes and collection time; no file
changed during capture. Full private copy of affected art and log is local.
Non-dig texture pages are hashed in place, not duplicated. No game restarted.

## Findings

- P2 / reproduced: visible `Sentinel_Belt_Axe` is parented to `Review_Turntable`, with no action,
  constraints or skin modifier. It therefore follows the turntable, not the belt.
  Source: frozen R79 scene; `inspection.json`. High confidence. Exact installed
  author acceptance remains the verification gap after the source correction.
- R48 receiver transfer baked shield/bow mounts but never rebound the belt axe.
  R79 preservation and R80 export faithfully retained that omission. Previous
  checks verified unchanged equipment, not its belt-relative attachment. This
  is an attachment coverage failure, rather than a new body animation defect.
- The original R61 mount calibration identifies the actual belt surface. A rigid
  torso-following trial and a downward-hanging trial both crossed the unchanged
  right arm. Their reports are retained as rejected trials. Heading and tangent
  auditions also failed, rather than bypassing the contact check.
- Candidate v3 uses the rear-left belt triangle `[14,15,63]`, calibrated on the
  unchanged rest mesh from the R61 reference, and bakes its skin-following pivot.
  The axe hangs down with a twelve-degree outward lean. This moves the stowed axe
  to the free hip for digging; it is a visible fitting change for author review.
  Only axe rigid transforms are baked. All other equipment and movement are protected.

## Acceptance

| Condition | Required evidence | State |
| --- | --- | --- |
| Axe follows belt throughout dig and reverse fill | Same evaluated belt-pivot regression on R79 and reopened candidate | Offline pass: 769 half-times plus all64 actual export times, maximum pivot error0.0016mm; exact loop join |
| Axe stays clear of moving limbs, skirt, shield and shovel | Actual evaluated mesh sampling plus complete multi-angle Cycles review | 97 actual surface samples clear; all13 complete97-time three-view sheets inspected by primary agent |
| Approved body, shovel, dirt, shield, quiver and hidden bow unchanged | Reopened 769-time preservation and geometry/UV/weight/material/visibility inventory | Pass:65 bones and every protected object transform unchanged; geometry/UV/weights/material slots/visibility/actions equal |
| Complete action is reviewable | Full motion/game view, close view and matched before/after | Ready:96-frame3.2s Cycles GIFs; author verdict pending |
| Installed fix works in game | Author verdict on corrected installed bytes | Open; no installation in this round |

Runtime source, routing, statistics, audio and dependencies are outside this art
correction. No new hooks or native ABI changes are required. Export, closed-game
guarded atlas installation and rollback remain after the author's 3D review.
Offline measurements and the agent's own visual audit do not close live QA.

`native_guard.py` checks actual 64-phase export times, independent belt-pivot and
gravity/outward-shaft predicates, and loop continuity. R79 remains RED: no axe
world motion and up to29.8cm error at its original R61 slot. At the new v3 slot,
baseline maximum error is51.4cm; that includes the deliberate socket relocation.
Candidate maximum error at the same new slot is0.0013mm. Neither number certifies
anatomy or every unsampled collision. `export_gate.py` blocks stale source/check
hashes, failed contacts, missing full review or missing exact-source author approval.
