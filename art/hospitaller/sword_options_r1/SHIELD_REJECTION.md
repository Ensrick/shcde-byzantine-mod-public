# X-ORDERS-03 shield rejection, 2026-10-08

Author report: "The shield is tilted so far down on the forearm it's clipping
with his body. I also want a different one-handed sword model. Can you show me
previews from downloads"

Failed baseline: foot sword/shield R1, commit e0b6e49cbf, frozen scene SHA256
86c9876f022bf9a3a7439f0bbf0fd574d286c5f743a67ed5ec3c4a591e978fb3.
Preserved original GIF SHA256
daaebcfb0c89674569a51c6592ec0ed88483aad2cd34ad9af1505c386d0f3181
and sheet 44cbc781b3d66d3541de17c27e379f8ed3485d6f73940212de9b7031da112ceb.
This is source-preview rejection, not an installed game incident. No game logs,
dependencies or installed files changed by this trial.

## Observed And Missing Checks

- P1, observed author-rejected fit: board tilts into torso in the equipped preview.
  Existing R1 full four-view still reopened; source remains unchanged.
- P1, reproduced audit coverage defect: `foot_sword_shield_r1/audit.py:73`
  evaluates shield triangles but checks only shield/garment, not shield/torso.
  A rigid hand-frame pass cannot establish the board clears the body.
- Hypothesis, not established cause: `foot_sword_shield_r1/build.py:139` imports
  mounted R20 hand-relative offsets, while lines192-195 restore standing original
  hand locals. Their combination preserves a transform without validating the
  actual shield posture. Any correction must fit the whole coupled hand/forearm
  assembly, rather than rotate the board away from its handle/fingers.

## Acceptance Matrix

| Requirement | State / Verification Needed |
| --- | --- |
| Different one-handed sword | Type XIV selected; brown grip requested; fitting pending |
| Shield more upright, outside torso | OPEN; add nonempty actual shield/torso surface check, baseline RED then candidate comparison |
| Handle stays in hand | Preserve closed fingers, evaluate actual handle/contact and wrist/forearm mechanics; transform equality alone is insufficient |
| Cloak/mantle kept | Preserve existing assets; changes to collision movement require fresh motion/cloth review |
| Equipment visibility/size | Fixed multi-angle equipped and close-up renders, author verdict pending |
| Complete actions, seamless cloth, export/game | Not completed; existing scope stays OPEN, no deployment |

No shield correction is certified by the isolated sword previews. Baseline
shield/torso diagnostics and a separately saved fitted candidate remain next.
Review is single-agent self-review, not independent acceptance.
