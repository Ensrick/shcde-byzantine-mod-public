# R112 - cape + round shield, victory cheer (lance salute)

The approved cape on the accepted R53 lance-salute cheer. R53 exists only as a
saved scene with a baked action (`review/victory_head_r53/_work/...R53_DRAFT.blend`,
97 frames at 24 fps = 4.0 s), so `candidates/shared_mount/capture_baked_r112.py`
samples it at 30 fps (120 samples, chest loop closure exact) and writes the same
capture the refit loads: keyed display copies of every visible mesh (the R44 live
armour aliased to the display armour name) and the R60 cape carried by the chest
from the shot-setup reference (`review/cape_baked_r112/cape_reference.json`).
Built with `run_cape_action.ps1 -Shot cheer_shot -Folder cape_cheer_r112 -Baked
<R53 scene> -SpearInHand -FitLimit 0.13` (shield clearance 0.02 m).
**3D-APPROVED, author 2026-10-06: "Excellent!"** Not exported or installed.

- `-SpearInHand`: the lance is in the right hand, so the R60 slung-spear carry
  allowance is not applied (`refit_saved_mantle_r89.SPEAR_CARRY`).
- `-FitLimit 0.13`: the cheer starts with the lance arm drawn back, so the cape
  must start draped over it; the pre-physics fit reached 123 mm against the
  shots' 90 mm limit (`refit_saved_mantle_r89.FIT_LIMIT_M`, recorded in
  `saved_segmented_input_fit.json`). The neckline limit (50 mm) is unchanged.

Equipment and shield placement are the R53 scene's own (R51 Sentinel mount).
Loop from cycle 3 (`loop_cycle_probe.json`): shield/arms/horse/quiver/spear 0,
armour peak 24, deviation 51 mm. Fresh-file audits pass (21 protected displays).
