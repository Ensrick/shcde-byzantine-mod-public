# R42 Mameluke lance and sheathed sabre — 2026-10-05

Author approved R41 trim matching. New direction: add an Arabic-style lance,
put the sword in its matching scabbard, then discuss the design. Melee weapon
families will be 50% sabre, 50% lance. Record an independent two-item shuffle
bag: random first choice, choose remaining weapon next, refill only after both
appear. Keep weapon choice separate from finish, horse and shield pools.
This art prototype does not implement runtime spawning, stats or attacks.

Two first-review scenes use the approved darker ruddy armor, gold and silver
trim. Preserve all ten R41 designs. Do not propagate the lance to every finish
or bake actions until the lance and sheathed placement have been reviewed.

## Original lance design

Reference: [The Met, Mamluk lance head 14.25.474](https://www.metmuseum.org/art/collection/search/22212),
Syrian or Egyptian, ca.1500, steel/gold, 67 cm head. Its characteristic fluted
socket and long narrow head inform an original simplified procedural lance.
This is loose later-period inspiration, not a period-exact reconstruction.
No museum image or third-party mesh is used as a texture or packed asset.

Authored length 3.20 m, wooden shaft tapering toward a fluted steel socket,
narrow three-sided point, matching gold/silver socket collars, dark leather
grip and steel butt. Longitudinal grain is a 3D wood shader. Grip is local
(0,0,.65) m, tip axis local +Z. Frame explicitly names primary Z and secondary
X. Reuse the former sword's exact world grip point from the R2 native grip
manifest and its longitudinal +X direction; no hand, wrist or arm changes.
Parent lance to hand_r. This reviews equipment in the current approved pose;
an upright carry/rest stance and future attacks remain separate pose work.

## Sheathed sabre

Keep the exact native sabre geometry and R41 hilt shader. Parent it to pelvis
and align it with the actual matching scabbard world matrix. Native sword and
scabbard share local +X length and XZ curvature. Withdraw sword 28 mm along
local X to put guard just outside the mouth; preserve uniform .96 size and
the accepted scabbard roll/placement. Do not rotate the sheath or reshape the
blade merely to fit. Gold/silver hilt and scabbard still match armor trim.

The native case and full blade have internal triangle intersections despite
bounded native seating probes. Preserve those first candidates and contact
receipts. Use a stowed-only Geometry Nodes display modifier on the active
sabre: delete only faces whose existing R41 hilt attribute is below .5.
Original native blade data remains intact; disable the modifier and return
the sabre to hand_r for drawn-sword actions. This is a 3D loadout state, not
painted sprites or a new blade shape. Guard/pommel/collar remain visible and
clear the case; mouth withdrawal remains 28 mm. The visible hilt at the old
mouth location overlapped the left arm and torso. A bounded actual-surface
probe found the first clear position at 60 mm outward on a 20 mm grid.
Rigidly shift case and both rings together; refit only suspension strap 1,
retaining its sash anchor. The case's angle, shape, roll and all body joints
stay exact. Final scenes end `Clear_Sheathed_Hilt`.

## Reproduce and review

Use the hidden headless Blender wrapper sequentially for `build.py`,
`verify.py`, `render.py`; bundled Python for `compose.py`. Exact scene paths,
hashes and review output are in manifest/receipts, with large files on D:.
`inspect.py` records native matching sword/case and former hand-grip frames.
Independent verification reopens both source/candidate pairs: original
geometry, UV, normals, skin, semantic/team attributes, packed maps, shader
graphs and all joints/pose must remain exact. Active sabre transform/parent,
rigid case/ring offset and one suspension strap may change; active sword
gains one stowed display modifier;
lance is a new mesh. Measure lance grip drift and actual
visible mesh contact counts; report local fist enclosure separately rather
than deforming fingers. Native sword enclosed in its case also requires a
close-up visual review. No claim of complete animation collision clearance.

Render actual full horse and full lance, weapon side, sheath close-up and
lance head detail. Private native bow is injected only at render time; proxy
remains in saved scenes. Reload recurve helper between scene opens to avoid
invalid cached Blender mesh pointers. No desktop/game launch or deployment.

Both saved gold/silver candidates passed independent preservation and
visible sword/case clearance. Lance contacts only the existing gloved fist;
contacted hand triangle vertices remain within 50.25 mm of the grip. The
additional `contact_detail.py` audit injects the actual native bow and finds
zero visible hilt contacts with any body, armor, shield or equipment. Use
`render_hilt.py` for a rear-quarter hilt close-up behind the shield.
