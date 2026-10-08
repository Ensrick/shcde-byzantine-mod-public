# R36 review of the remaining inward elbow direction

Author evidence: "His elbow is oddly pointing too far in now, just a bit" and
"Same issue, just much less severe." The later instruction "While you're at it,
try to complete the dig animation now" authorizes a separate complete-motion
branch. It supersedes the earlier initial-pose-only restriction for that branch.

| Requirement | Static result | Evidence |
|---|---|---|
| Small elbow movement away from chest | Applied15-degree elbow-circle swivel; actual elbow slightly outward/down | `out/initial_elbow_outward.json`, four-direction pixels |
| Preserve hand and shovel positions | Exact complete matrices retained | `out/reopened.json` |
| Preserve other initial controls | Fixed head/body/right arm/feet/fingers/source assets | Independent reopening |
| Correct original left native hinge | Original bind-plane guard passes; unchanged physical policy | R35 source-only guard and reversal proof retained |
| Clean shoulder and sleeve surface | REFUSED: nine new arm-mesh/coat identities,148 combined pairs | Actual production pixels; motion branch garment diagnostic |
| Complete action and recovery | Separate development branch; static result certifies no motion | `../dig_complete_r36_motion/` |
| Author/game acceptance | Pending; installed B4 preserved | `../DIG_CURRENT.json` |

The correction moves the elbow itself, rather than rolling the forearm or
changing the fist. Independent visual review confirms a subtle outward/downward
change and coherent grasp. It does not infer anatomical correctness from the
garment crease. The red sleeve patch is underlying MI_Peasant clothing emerging
through padding; ray/material witnesses distinguish it from bare skin or a
proven empty shoulder hole. Reclassification leaves the visible overlap open.

Reviewers: Sol independently reopened the saved scene and viewed all nine raw
production images; arm_motion_review independently viewed all nine images;
grip_kinematics_audit examined native garment/material and pixel-ray witnesses.
Original checkpoints, failed checks and their source hashes are preserved.
No sprite export, installation or issue closure follows from this packet.
