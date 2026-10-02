# Border Rider independent shooting directions

2026-10-01 — correction following the author's clarification. Required coverage
is **eight horse headings times eight independent rider aim directions**, for
64 combinations while standing and another 64 while riding. R36 rendered only
the eight aligned standing combinations; it does not fulfill that requirement.

## Verified native mechanism

Rechecked the decompiled native `FUN_180180BE0` and managed `GameMap.cs`
second-layer renderer against the baseline described in
[CARRIER_HORSE_ARCHER.md](../hoplite/CARRIER_HORSE_ARCHER.md).
This is static analysis of the recorded baseline, not a new live-game trace.

- Lower layer: GM 199, `body_horse_archer`, horse/saddle/rider legs, selected
  using horse heading and the horse's own animation clock.
- Upper layer: GM 194, `body_horse_archer_top`, aiming torso/head/arms/bow,
  selected using target direction and shot phase. Its zero-based slot is
  `272 + 8 * (phase - 1) + aimFacing`, phases 1–32.
- Standing lower slots are `944 + 8 * horsePhase + horseFacing`, phases 0–31.
  Moving-shot lower slots are 272–399 plus the native alternate gait frames.
- Target facing is saved separately; calculating aim does not overwrite the
  mount's stored movement direction. Both layers share a world pivot.
- Therefore 64 displayed combinations do **not** require 64 separately stored
  whole-body shot loops. The native game combines eight upper aim directions
  with eight independently facing lower layers, for both movement states.
- The same routine selects no high/low pose variant: its upper slot depends
  only on phase and horizontal aim. Target height enters the projectile
  calculation separately. The author confirmed keeping this native coverage
  for now rather than adding an elevation extension.

The local native reference sheet produced by `review_native_split.py` was also
inspected: one held-draw upper pose in eight directions over eight horse
directions. That confirms the sprite-layer convention visually, not the
frequency of particular pairings in gameplay. Native pixels remain local in
ignored `_work/`; do not package that sheet with mod assets.

## Required next review

1. Use the current fitted rider/horse/equipment, not the old private atlas's
   rough model, and preserve the accepted idle, movement and original hands.
2. Separate current upper/lower render content around a verified seated join.
   Do not rotate the entire horse-and-rider actor to simulate independent aim.
3. Hold each horse heading fixed and show all eight target directions. First
   inspect the full-draw 8×8 sheet, then every draw/release/recovery loop.
4. Repeat with the moving horse, testing the independent shot/gait clocks,
   waist alignment, equipment occlusion and shots at 90°, 135° and 180°.
   Inspect anatomy in 3D as well as composites; a numeric slot pass or a
   disconnected rotated torso cannot certify a convincing saddle turn.
5. Correct the already recorded arrow/string contacts. Author review precedes
   sprite packing or deployment.

If eight reusable upper views cannot look convincing over every lower view,
pair-specific upper art will need additional private slots and explicit routing
using both horse heading and aim heading. The native upper slot formula has no
horse-heading input, so producing 64 whole-actor renders alone does not wire
that alternative into the game. This remains a conditional approach, not an
implemented fix.

## Rejected R37 preview

[R37](candidates/shared_mount/SHOOT_SPLIT_R37.md) now provides current-kit
independent layer previews for 64 standing and 64 moving combinations, with
all 32 upper phases and 32 lower samples for each movement state. Review files
are indexed in [the preview package](review/shoot_split_r37/README.md).
Source hands/meshes/materials are preserved. R36 arrow/string contacts remain
failures, severe torso turns and the seam need author review, and shield fit
is still pending. No production atlas or installed unit was changed.

The author rejected R37 for torso detachment. Its rotation applied translation
in the wrong order and its upper layer did not follow the lower layer's animated
seat. [R38](candidates/shared_mount/SHOOT_ANCHOR_R38.md) corrects those attachment
errors using actual shared mesh seam anchors. Equivalent per-frame upper offset
routing is required before these compensated previews can be reproduced in-game.
It is not part of the native slot formula and is not yet implemented.
