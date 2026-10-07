# R119 — middle/low-target lance thrust

PROPOSED work in progress, 2026-10-07. The author authorized continuing Claude's
hand-off. New action only; R117/R118 are protected, not replaced.

Reuse the complete R46 donor action (Quaternius CC0 UAL1 Punch_Cross with mounted
seat/legs anchored) and approved R118 full-body adaptation; this donor is not
mounted spear mocap. Keep native shoulder/elbow/wrist bounds, original fists,
connected spine, materials and horse. Shallower shaft and longer straight travel
are the allowed changes. No runtime/atlas/install work in this round.

Use the protected R46 source scene from its build_receipt.json; key probe first,
then build_middle_low_stab_r119.py, original round shield adapter, cape action,
fresh-file audit, and complete multi-angle review. Reachability and appearance
must be measured; numerical passes do not establish author approval.

## Generation-time motion checks

97 half-frame equipped samples passed. Shaft pitch −13.08 to −12.72 degrees;
forward hand travel 61.28 cm and downward hand travel 9.19 cm. Maximum straight-path
deviation: grip 6.34 cm, tip 5.64 cm. 3,038 protected bone comparisons are exact,
including original fingers, seat and legs. Maximum added spine rotation 6.64
degrees per joint; no spine translation or scale change. Joint speed peaks at
386.38 degrees/second against the inherited fixture ceiling of 700; that ceiling
is not a universal human limit or proof of smoothness. Loop pose closes exactly.
Maximum target-fitting residual 6.70 cm is disclosed; no joint bounds widened.

The R46 full-body donor and R118 adaptation are retained as a preservation/source
record, not claimed to be mounted spear mocap. Shield and cape are being fitted in
`../cape_middle_r119/`. Review timing remains approximately two seconds and has
not changed any gameplay attack rate or selected the native 18-phase attack pair.

## Fresh-file evidence and proof views

`saved_motion_audit.json` verifies 50 protected meshes (vertices/topology/UVs/weights/
material slots), 65 used networks, 97 half-frame arm/weapon checks, and 3,038 untouched
bone samples against the protected R46 source. `M_Joints` and `M_Main` each had zero
users and were dropped by Blender on save; their diagnostic is retained in `_work`.
This is why used/fake-user networks and every actual mesh slot are audited separately
from orphan donor datablocks. No model texture was changed to satisfy the audit.

[Close side proof](arm_proof_side.jpg), [front](arm_proof_front.jpg),
[quarter](arm_proof_quarter.jpg) cover 12 phases each, including pullback, thrust,
follow-through and recovery. The shield is hidden only for these diagnostic renders;
the source is the pre-cape scene. Complete equipped playback is in
[the cape review](../cape_middle_r119/README.md).

The initial key-target trial wanted 14.8 cm beyond the available wind-up reach.
It was rejected before full bake; `diagnosis/rejected_initial_targets.json` keeps
that evidence. The final target has maximum 6.70 cm fitting residual and no widened
limits. Do not use the first trial as a pose source.
