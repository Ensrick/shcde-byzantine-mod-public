# R113 - cape + round shield, low lance thrust (R47)

> **Correction 2026-10-06:** the R51 scene holds only the R47 second (low) jab,
> 2.0 s; the first (upper) attack is the separate R40 action, which has no cape
> yet. Earlier records calling this "both attacks" were wrong. Superseded for
> the low thrust by R117 (author asked for more recoil and a shoulder turn).

The approved cape on the melee loop from the R51 Sentinel-shield scene (the
R47 straight-low-second-jab review action, which keeps the first attack:
49 frames at 24 fps = 2.0 s, sampled at 30 fps = 60 samples). One loop holds
both attacks, so this covers both tracker rows. Built with
`run_cape_action.ps1 -Shot melee_shot -Folder cape_melee_r113 -Baked
<R51 scene> -SpearInHand -FitLimit 0.13` (shield clearance 0.02 m), same as
the cheer. Author review pending; not exported or installed.

Loop from cycle 3 (`loop_cycle_probe.json`): shield/arms/horse/quiver/spear 0,
armour peak 320, deviation 83 mm. Fresh-file audits pass (21 protected
displays). No GIF (cycle not 120 samples); the MP4 plays the loop three times.

## Six-angle review (R116, 2026-10-06)

Author asked to see the melee attack from several angles.
`render_views_r116.py` renders the R113 loop from front, front-right, right
(lance side), back, left (shield side) and front-left; `compose_views_r116.py`
makes [melee_loop_six_views.mp4](melee_loop_six_views.mp4) (loop x3) and a
still. Review only; the loop itself is unchanged.
