# Vanguard arrow death R97: 3-javelin kit (javelin3)

Author, 2026-10-05: "We'll need a javelin in hand version with the same motion for when he
dies while having 3 javelins because the third is always in hand. He also holds them with
the shield hand." Kit javelin3 (art/vanguard/gear/kits.py): javelin in the right hand,
spares B and C in the shield hand, sword sheathed. Built on R96 (R95 approved motion + blood).

## Motion

Every bone keeps R95's keys except the right arm (clavicle_r, upperarm_r, lowerarm_r,
hand_r) before frame 12, which blends from the approved R84/R85 javelin-ready hold (R85
frame 1) into the same source fall with R95's own smooth(0,12) blend. `verify.py` evaluates
both actions' F-curves at all 449 keys: every other channel and the right arm from frame 12
differ by 0. The left arm stays R95's: its hand_l rotation already equals R85's straight wrist
(probe), so R85's approved spare fit sits in the fist unchanged, and R95's shield drop is
unchanged. Spare and javelin meshes are checked against R85's own mesh data before use.

## Equipment

- Javelin: R85's palm fit on hand_r, held to frame 4, released outward at 1.4 m/s (R95's sword
  method), then R95's flat settle (frames 24-44).
- Spares B/C: R85's fit on hand_l. From the hit the fist opens and both tip together 25 deg about
  the R85 fist centre, top away from the helmet (frames 0-3), released outward at 1.9 m/s.
  Bullet only, no settle, low spin damping so they topple rather than stand on their butts.
- Physics: Blender 4.4 Bullet at 4x time resolution (time_scale 1/4, every quarter-frame key is
  simulated); javelin and spares collide with each other, the floor and R95's shield path as an
  animated triangle-mesh collider.
- Sheathed sword follows R95's floor-fitted scabbard copy using the two objects' belt-local fit.

## Rejected passes (kept as lessons)

1. Copies inherited the originals' viewport-hidden flag, so the viewport depsgraph never moved
   them; checks then measured props at the origin. Copies are now unhidden and the verifier
   requires `visible_get()`.
2. Separate collision groups let the spares pass through each other and the javelin.
3. A post-hoc +0.3 m spare guide and a guided topple each crossed R95's moving shield.
4. Whole-frame physics records, interpolated to native phase 11 (frame 23.68), slid spare B
   through the shield; clean at frames 23 and 24. Fixed by the 4x time resolution.
5. Release at 0.9 m/s left the javelin's inner end on a foot at phase 11.

## Checks (saved_checks.json, preservation.json)

Floor minimum 2.5 mm over 169 half-frame samples; finger error 0; corpse hold 5.4e-7. No
surface intersections of javelin, spares or shield with torso, helmet, legs, feet, arms or each
other at native phases 4-24. Phases 1-3: only the shafts inside the gripping fists. The sheathed
blade crosses the armour skirt and, late, the legs exactly where R95's approved scabbard does;
reported, not gated. Original meshes/materials/images/hierarchy and native rest rig equal R90.
Not a continuous-collision certificate.

## Reproduce

From the repository root with `../victory_dig_r70/run.ps1`: `probe.py` (no blend), `build.py`
on the R96 scene, `verify.py` and `render.py` on the saved R97 scene, then `py -3 compose.py`.
Output: `D:/Codex-art-work/shcde-byzantine-mod/vanguard-arrow-death-r97/`.

State: PROPOSED, author review pending; not exported or installed.
