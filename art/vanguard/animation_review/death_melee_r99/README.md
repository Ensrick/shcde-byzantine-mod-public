# Vanguard melee/forward death R99: 3-javelin kit (javelin3)

Author, 2026-10-05 (for the deaths): "We'll need a javelin in hand version with the same motion for when he dies while
having 3 javelins because the third is always in hand. He also holds them with the shield hand." Kit javelin3
(art/vanguard/gear/kits.py): javelin in the right hand, spares B and C in the shield hand, sword sheathed. Built on the
R98 straps scene (approved 2026-10-06, then its boot-toe and ankle fixes, so the feet match R98), as R97 was built on R95/R96.

## Motion

Every bone keeps R98's keys except the right arm (clavicle_r, upperarm_r, lowerarm_r, hand_r) before frame 12, which
blends from the approved R84/R85 javelin-ready hold (R85 frame 1) into R98's own arm with smooth(0,12). `verify.py`
evaluates both actions' F-curves at all 449 keys: every other channel, and the right arm from frame 12, differ by 0. The
left hand keeps R85's straight wrist (0.09 deg), so R85's spare fit sits in the fist unchanged. R98's strapped shield,
blood and scabbard are unchanged. Spare and javelin meshes are checked against R85's own mesh data before use.

## Equipment

- Released at frame 4 (the blow): each prop follows the hand over frames 2-4 and gains its throw over the last frame
  (a 4 deg outward tip about the javelin's centre or the shared fist centre, plus the throw speed), then Blender 4.4
  Bullet at 4x time resolution, 20 substeps per quarter frame, 100 iterations. Spares tip 25 deg about the R85 fist
  centre by frame 3 (R97). No post-impact settle.
- Solid world: the floor, R98's shield path as an animated mesh collider, and his body as one kinematic convex hull per
  bone (22 hulls from the visible body meshes' vertices nearest each bone, shrunk 3%), keyed to the bones every
  simulated quarter frame. The fist and forearm holding a shaft collide with it only from frames 6-9 (grown in from 5%).
- Throws chosen in two passes: 19 candidates alone (each in its own collision group), then the best 3 javelin and 6 spare
  throws paired in one world (18 pairings) so javelin and spares also collide; the first pairing with no surface
  intersection with the body, the shield or each other, at every whole frame and every native sprite frame, is used
  (`manifest.json` `throw_scan`, `pair_scan`). Result: the javelin thrown forward and a little to his right at 2.2 m/s
  (75 deg forward of his right), the spares dropped back past his legs at 1.1 m/s (105 deg back from his left). The chosen trajectories are
  saved with the scene (`equipment_trajectory.json` in the output folder).
- One floor clamp (props at least 1 mm above the floor) for the scan and the baked keys.
- Sheathed sword follows R98's floor-fitted scabbard copy (R97 method).

## Rejected passes (kept as lessons)

1. R85's ready hold carries the javelin diagonally across the front of his legs (butt by the left boot). With only floor
   and shield solid, every sideways throw fell through his thighs and skirt as he knelt (frames 5-14).
2. R97's scripted 3-frame release swung the shaft's rear into the rising thigh before physics could act; separate floor
   clamps per spare shifted one spare into the other.
3. Deforming triangle-mesh copies of the body: animated by the real rig they ran 4x ahead of the props (the physics
   clock runs 4 scene frames per animation frame); retimed, they behaved as hollow shells (a shaft the knee stepped past
   stayed inside) and took 25 min.
4. Hulls with the holding fist and forearm excluded for the whole drop: his left arm later fell through the spares.
5. Javelin and spares from separate groups passed through each other at frame 26; R97's flat settle (thinnest axis to
   vertical) swung the round javelin into the shield and a spare. Re-simulating only the chosen pairing gave a different
   result (Bullet depends on the world's contents), so the shipped trajectories are the two-pass build's own.
6. Scanned at whole frames only, a pairing clean there touched at native sprite frame 26.05; the scan now includes the
   native frames. A 4 mm floor clamp applied only after the scan lifted a spare lying under his hip into the armour
   skirt (frames 60-82); scan and bake now share one 1 mm clamp.

## Checks (saved_checks.json, preservation.json)

Same motion as R98 (above); floor minimum 1.5 mm over 169 half-frame samples; finger error 0; corpse hold 4.2e-7. No
surface intersections of javelin, spares or shield with torso, helmet, legs, feet, arms or each other at native phases
from frame 7; before that only the shafts inside the gripping fists. Sheathed-sword contacts reported, not gated.
Original meshes/materials/images/hierarchy and native rest rig equal R90. Not a continuous-collision certificate.
Diagnostics: `held_probe.py` (held-frame intersections), `peek.py` (quick Workbench look).

## Reproduce

From the repository root with `../victory_dig_r70/run.ps1` (or detached; the two-pass build takes about 20 min while
other jobs share the CPU): `build.py` on the R98 straps scene, `verify.py` and `render.py` on the saved R99 scene, then
`py -3 compose.py`. Output: `D:/Codex-art-work/shcde-byzantine-mod/vanguard-melee-death-r99/`.

State: PROPOSED, author review pending; not exported or installed.
