# R95 - cape + round shield, riding shot front-right (R81 aim)

The approved R92 cape on the accepted R81 front-right riding aim. Built with
`run_cape_action.ps1 -Shot riding_shot -Folder cape_front_right_r95 -Aim riding_diagonal_r81`.
**3D-APPROVED, author 2026-10-06: "That's good".** Not exported or installed.

The first bake (round shield at the R92 default collision thickness) let the
cape's left edge touch the inner face of the shield at rest and in recovery, in
the raw bake and every loop cycle. Re-baked with the shield's collision
thickness at 0.02 m (`BR_SHIELD_CLEARANCE`, shield only; everything else as
R92). Raw bake: shield/arms/horse/quiver/spear 0, seam 88 mm, armour peak 305.
Loop from cycle 4 (`loop_cycle_probe.json`; cycles 1-2 touch the shield):
shield/arms/horse/quiver/spear 0, armour peak 229, deviation 141 mm.
Fresh-file audits pass (raw and loop, 22 protected displays).
