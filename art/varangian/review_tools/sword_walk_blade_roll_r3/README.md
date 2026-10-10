# Walking sword: second inward30degree turn

PROPOSED STILL ONLY. Author: "Try another30then". Uses sword walk R2 source300906a0, frame15, retaining proposed shield carry. Rotates wrist and sword another30degrees toward the body relative to preceding wrist R4. Measured incremental turn29.999953degrees; total wrist roll-60degrees from original pose and blade roll30degrees from original weapon. Original fingers, elbow/upper arm and sword geometry/materials preserved. Wrist stays fixed, grip travels around it naturally, blade direction stays fixed. Prior preview remains unchanged.

![Front](../../review/sword_walk_blade_roll_r3/candidate/blade_edge_front.png)
![Side](../../review/sword_walk_blade_roll_r3/candidate/blade_edge_side.png)
![Quarter](../../review/sword_walk_blade_roll_r3/candidate/blade_edge_quarter.png)
![Grip](../../review/sword_walk_blade_roll_r3/candidate/blade_edge_grip.png)

All four600px native stills self-inspected, full-body margins checked. Contact classifier and5e-6 computed wrist/grip tolerance unchanged from preceding R4; finger/source preservation1e-6. Actual named sword/torso/backing/head/shield contacts0 and unexpected hand contacts0. Intentional grasp pairs remain explicitly counted in REVIEW_RECEIPT.json. No full containment, clinical anatomy, all-frame or hand-skin/cuff contact certification. Old walk cloak sampled without a fresh solve. Source and prior reports remain unchanged, hash-pinned. No scene/full loop/export/install/runtime/game/desktop changes. Author review pending, approvals7/9 unchanged.

The original broad-face-elevation gate is superseded by the explicit successive30degree author instructions. It is replaced by actual30degree relative orientation and signed topside-toward-body checks; physical-contact and grip gates are unchanged. No failed candidate in this round. Prior failures and investigation retained in sword_walk_blade_roll_r1/r2.

Reproduce headlessly with Blender4.4,2threads, --python preview.py; selected output folder is immutable and a rerun requires a new owned path.
