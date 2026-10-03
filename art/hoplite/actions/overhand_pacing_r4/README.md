# Overhead jab pacing R4

Author accepts the R3 cycle but says the overhead jab is a little fast.
Preserve the accepted low/high double pokes, spatial paths and source look.
The only change is overhead time mapping: preparation remains 5 updates, drive
increases from 4 to 5 (100 to 125 ms), contact moves from 9 to 10, and the direct
recovery takes 11 updates instead of 12. The overhead still occupies 21 updates;
the complete proposed native cycle remains 132 updates / 3.3 seconds.

R3 source commit: `9c51df6`. Build creates three new overhead actions and retains
all 27 existing actions. Saved-file checks cover 129 half-tick poses and 66
integer-tick contact samples. All preserved mesh/material/finger/rest/scale/action
checks pass, source-pose playback agrees with the JSON, and sampled weapon/body,
weapon/shield and selected forearm/cuirass crossings are zero. These checks do
not replace the author's judgment of the motion.

Use Blender 4.4 headlessly for `build.py`, then `audit.py`. Render the overhead
with `render.py -- --variant overhand --pitch level` (also up/down). Cameras are
locked to the accepted R3 clips. `compose.py` reuses the unchanged low/high
renders and decodes each full-cycle GIF to check 3.3-second playback.

This speed adjustment remains pending author review. No atlas export, runtime
change, audio change, installation or game launch. After approval, the proposed
additional overhead sound would move from motif update54 to55; native damage
timing stays protected.
