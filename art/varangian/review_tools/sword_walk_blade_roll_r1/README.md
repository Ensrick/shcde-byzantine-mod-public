# Walking sword blade roll: still R3

PROPOSED STILL ONLY, author verdict pending. Request: "Rotate the blade in his hand so it's not flat side out and up".

Source is the protected sword walk R2, frame15. `preview_r3.py` preserves the proposed shield space/top-out position and rolls the complete sword90degrees around its local grip axis. The origin, blade direction, mesh/materials and original right arm/fingers are retained. Front shows the edge; side shows the upright broad face. No source scene is rewritten or new walk loop applied.

![Front](../../review/sword_walk_blade_roll_r1/r3/blade_edge_front.png)
![Side](../../review/sword_walk_blade_roll_r1/r3/blade_edge_side.png)
![Quarter](../../review/sword_walk_blade_roll_r1/r3/blade_edge_quarter.png)
![Grip](../../review/sword_walk_blade_roll_r1/r3/blade_edge_grip.png)

All four600px native stills were self-inspected. Whole-body silhouettes fit inside the image; grip view intentionally crops. Source/hash, local blade-axis measurements, actual surface pairs and render provenance are pinned in REVIEW_RECEIPT.json. Actual named torso/backing/head/shield surface pairs are zero and the sword remains above ground in this pose. Arms are **not contact-free**: original has565 handle pairs; the roll has540 handle and70 pommel-rim pairs confined to closed right-hand/finger skin. Blade/crossguard/non-grip arm contacts fail the narrow classifier. See INCIDENT.md for the preserved overly broad gate failures and actual region audit.

Coverage: one still pose, original wrist/fingers, selected actual surfaces. This does not certify full containment, anatomical quality, full-motion clearance, source cloak fitting or a new cloth solve. Earlier approved action scenes remain untouched. Source and previous shield report hashes verified after rendering. Counts stay7/9; both shield position and sword roll await author verdict before complete sword/axe walk review. No sprite export/install/runtime/game/desktop changes.

Reproduce headlessly with Blender4.4,2threads, `--python preview_r3.py`; output folder must be isolated/empty of a prior report. Preserve this candidate and use a new folder for subsequent changes.
