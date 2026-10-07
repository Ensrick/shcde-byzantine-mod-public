# R114 - cape + round shield, ordinary death (one-shot)

The approved cape on the accepted R56 ordinary death (shared horse ragdoll
fall, settled spear): 113 frames at 40 fps = 2.8 s, sampled at 30 fps every
frame once (85 samples) by `capture_baked_r112.py`. Built with
`run_cape_action.ps1 -Shot death_shot -Folder cape_death_r114 -Baked <R56
ordinary scene> -SpearInHand -FitLimit 0.13 -OneShotHold 60` (shield
clearance 0.02 m). **3D-APPROVED, author 2026-10-06: "Excellent!"** Not exported or installed.

One-shot mode (`refit_saved_mantle_r89.ONE_SHOT_HOLD`): 90 settling frames on
the first pose, the death once, then the last pose held 60 frames so the cape
settles on the corpse; a ground plane at the standing hooves is an enabled
collider. No loop or cycle probe. Review frames use a wide ground-level
camera (`render_wide_r114.py`, `mantle_motion_r89.CAM`) centred between the
seated and fallen chest, so the fall stays in view.

Raw contacts over the death and hold: horse/quiver/spear/shield 0; the fast
fall leaves armour (peak 818) and arm (peak 132) crossings. Fresh-file audit
passes (22 protected displays).
