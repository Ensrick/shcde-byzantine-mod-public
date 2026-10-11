# R91 rejection / R92 complete assembly audit

Author: “head is detached from his body and neck”, “armor looks messed up too
around the shoulders”, “You broke more than the head”, and “position of the
lamellar body is different than the scale mail body”. R91 remains frozen and
rejected; prior receipts describe preservation checks, not accepted anatomy.
R89 is the unraised reconstruction baseline, not an accepted complete fit.

| Condition | Evidence and remaining limit |
|---|---|
| Original Cataphract full body setup | Raw donor geometry exact; actual source carrier matrices and evaluated torso compared, not just compatible bind matrices |
| Connected exposed head/neck/collar | Actual face-bearing surface selected; existing lower neck extended; unobscured same-camera source and candidate render; author verdict pending |
| Shoulder armor undeformed | All original Torso/boots coordinates, topology, UVs and weights unchanged; whole-body source carrier retained |
| Face, helmet, fingers and unrelated design preserved | Fixed original head vertices, all other mesh signatures, 40 original finger bases, palm/forearm mounts; source-protection checks repeated after save/reopen |
| Existing appearances retained | Original shader/image signatures and ten original binding sets checked after reopen |
| Complete animations remain usable | Original motion banks preserved, but not retargeted/validated on this separate static carrier; OPEN |
| Author acceptance / game integration | Pending native review; uninstalled; no sprite export |

F1: visible high-severity assembly defect. Compatible bind frames did not make
the recipient's arm-control deformation equivalent to the donor. Source R89 has
1,529 torso vertices displaced more than 2 mm; R92 tests the actual evaluated
source surface and refuses a different carrier. This is a reproduced geometric
discrepancy; its importance to the final appearance still requires the author's
review.

F2: high-severity exposed-neck gap reproduced in original unobstructed side
render. Neck cut was not continued into the garment; the donor's helmet concealed
the interface. Original head preservation alone did not establish connected fit.
R92 changes only existing actual lower-neck skin, retaining face and scalp.

F3: earlier anatomical bounds included vertices that no rendered polygon uses.
R92's mapped face-bearing anatomy avoids that misleading data. Future selection
must record evaluated polygon coverage and correspondence to original vertices.

The first R92 trial stopped at the generic bind guard without saving/rendering.
The diagnostic retry identified `MAM_R19_ARM_L_Twist`, a genuine weighted bone
missing from the imported donor, including on the visible Mameluke gloves. Both
failed logs are retained. The correction preserves that exact bind/control
relation and leaves hidden original garments attached to their original rig;
it does not drop weights, change fists or relax the 2-micrometer bind/body gates.

Two save attempts also stopped before writing a candidate. The detailed state
report found tiny local-transform changes (maximum 8.57e-8) caused by needless
matrix decomposition/recomposition during reparenting, plus an expectation that
the deliberately unparented shield would retain BONE parent metadata. Original
TRS are now kept by changing only the parent pointer. The two held props have
explicit unparenting metadata in the allowed scope and retain separately checked
palm/forearm-relative mounts. Exact protection gates are retained; failed scripts,
logs and the state report are preserved.

Do not compound another fit onto R91 or conceal the gap with a collar patch.
The isolated native candidate is for static review before adapting the original
Mameluke motion. Source hash/geometry checks prove preservation within their
scope, not natural motion, collision clearance or author approval.

Reviewer: Sol, single-agent self-review, 2026-10-10. No independent reviewer.
