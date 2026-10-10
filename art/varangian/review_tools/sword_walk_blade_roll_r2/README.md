# Walking sword: another30degrees inward, wrist R4

PROPOSED STILL ONLY; author verdict pending. Request: "rotate it about30degrees more from the topside toward him".

Uses protected sword walk R2 frame15 and the preceding blade still R3. Axial roll is30degrees inward relative to that still,60degrees total from the source sword. The sign is checked from the upper blade-width edge moving toward the body (+X from his right-hand carry). Right wrist and sword turn together about the wrist; original finger poses, elbow/upper arm, sword geometry/materials and blade direction retained. Sword grip origin naturally travels47.75mm around the wrist; wrist pivot stays fixed. Original proposed shield matrix remains. No scene/full loop rewritten.

![Front](../../review/sword_walk_blade_roll_r2/wrist_r4/blade_edge_front.png)
![Side](../../review/sword_walk_blade_roll_r2/wrist_r4/blade_edge_side.png)
![Quarter](../../review/sword_walk_blade_roll_r2/wrist_r4/blade_edge_quarter.png)
![Grip](../../review/sword_walk_blade_roll_r2/wrist_r4/blade_edge_grip.png)

All four native600px stills visually self-reviewed. Actual named sword/torso/backing/head/shield pairs0; preserved original grasp has540 handle and68 pommel-rim hand/finger pairs, unexpected0 under the original strict classifier. Hand is not claimed contact-free. Blade axis error1.9e-7; wrist pivot error4.8e-8m; hand-relative grip matrix residual2.06e-6. Float32 conversion check5e-6, source preservation1e-6. Only left upper arm (prior shield proposal) and right hand basis change; original fingers/local elbow/shoulder remain. In-memory action frozen at frame15, constraints/drivers not removed or widened. Source/prior shield report and prior still remain unchanged, hashes pinned in REVIEW_RECEIPT.json.

INCIDENT.md retains failed independent blade turn, ineffective shoulder trials and overly strict float matrix check. Final wrist R4 uses the original .95 hand/finger contact classifier, not the relaxed .94 classification trial. Whole-body views uncropped; grip intentionally cropped. One-pose surface checks do not certify containment, clinical anatomy, all-frame clearance, hand/cuff skin contacts or cloak fit. Source walk cloak sampled without a fresh solve. Author review pending,7/9 action approvals unchanged; complete walk correction remains open. No export/install/runtime/game/desktop changes.

Reproduce: headless Blender4.4,2threads, --python preview_wrist_r4.py; create a fresh owned output path because selected output is immutable.
