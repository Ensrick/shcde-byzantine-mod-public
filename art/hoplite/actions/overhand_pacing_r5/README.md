# Overhead strike pacing R5

Author still finds the R4 overhead jab too fast. Increase the striking stroke
from 125 to 200 milliseconds (5 to 8 native updates). Preparation stays 5 updates,
contact moves to update13, and the direct recovery occupies the remaining 8.
The overhead still takes 21 updates and the complete proposed native cycle stays
132 updates / 3.3 seconds. Approved low/high double pokes and their timing remain
unchanged. This is a time remap of the original R3 path; no new spatial motion.

R4 checkpoint: `51e07ff`. R3 approved double-poke source: `9c51df6`. All 30 R4
actions remain in the scene; R5 adds three overhead aim actions. `build.py` records
the exact baseline SHA and allowed/protected scope before generating them.

Run Blender 4.4 headlessly for `build.py`, then `audit.py`. The fresh-file audit
checks 129 half-tick poses and 66 integer-tick contact samples, with nonempty
anatomical selections, explicit action slots and authored-pose comparisons.
Scope includes source geometry/materials/fingers/rest/scales/actions, wrist/arm
continuity, feet, spear ground clearance and sampled weapon/body/shield and
selected forearm/cuirass crossings. It does not certify natural acting.

Render the three aims with `render.py -- --variant overhand --pitch level`
(also up/down). Cameras match R3. `compose.py` retains the approved double-poke
renders and checks each decoded full-cycle GIF totals 3.3 seconds.

R5 speed and shortened recovery need author visual review. No sprite export,
runtime/audio edit, installation or game launch. The proposed extra overhead
impact would occur at motif update58 after approval; native damage is protected.
