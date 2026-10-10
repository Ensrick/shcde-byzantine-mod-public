# Weapon-only axial angle preview

DIAGNOSTIC ANGLE ONLY: physical clearance unresolved, author review pending. Author: "Rotate THE WEAPON in his grip about it's long axis". Applies earlier requested two30degree inward turns to sword alone:60degrees inward from restored90degree blade checkpoint,30degrees total from source. Complete sword object rotates about localZ through its grip-center origin; origin and blade direction fixed. No right-arm/hand/wrist/finger bone or skin/mesh changes.

![Hand and weapon](../../review/sword_walk_weapon_only_r1/candidate/weapon_only_grip.png)
![Front](../../review/sword_walk_weapon_only_r1/candidate/weapon_only_front.png)
![Side](../../review/sword_walk_weapon_only_r1/candidate/weapon_only_side.png)
![Quarter](../../review/sword_walk_weapon_only_r1/candidate/weapon_only_quarter.png)

Native1005 actual hand/finger vertices match original0m; wrist roll0, hand world matrix2.38e-7, weapon origin0m and axis3.82e-7. Original fingers/hand/arm basis preserved1e-6. Sword mesh/materials unchanged. All four native600px stills self-inspected; whole-body silhouettes fit inside frames.

Physical clearance gate is FALSE and remains a failure:24 actual gold pommel/Varangian_Armour_BG triangle pairs at local sword z[-.068336,-.060901], world z[.910158,.915343], contacted backing weights lowerarm_r. Torso/head/shield contacts0;497 intentional handle/hand pairs, unexpected hand pairs0. This is not a fit or complete-motion pass. Angle diagnostic deliberately reports contact instead of moving/deforming the hand to conceal it. Native contact_audit.py and kit_contact_audit.json pin actual regions; pose, source/media and original checks in REVIEW_RECEIPT.json.

Original hand/wrist restoration and all earlier failed wrist previews remain unchanged. Source scene never rewritten. One still only, old cloak sampled without fresh cloth; no all-frame, containment or clinical anatomy claim. Author orientation verdict pending, fitting open, approvals7/9 unchanged. No export/install/runtime/game/desktop changes. Reproduce headlessly with Blender4.4,2threads, --python preview.py in a fresh owned output path.
