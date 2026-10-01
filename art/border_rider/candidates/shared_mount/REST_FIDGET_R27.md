# R27: stronger coordinated resting idle

Author: increase movement so it reads on small distant sprites, and ensure
the rider moves in sync with the horse. Baseline R26: `121421b`. Approved rest
position remains R25 (`f7d0cdb`). Double coordinated rider and horse amplitude
from 25 to 50 percent; keep the 10.65-second cycle, pauses and source phases.
Increase amplitude, not playback speed. No geometry, texture or grip changes.

Reuse the normalized blend and actual horse evaluation helpers unchanged.
The .50 parameter override exists only within this candidate's build call and
is restored afterwards. Source scripts/scenes/clips remain immutable. Following
the evaluated saddle must cover orientation as well as translation: derive the
pelvis transform from the actual horse's saddle anchor, using both rigs' world
frames, and carry the dependent chest/arms/bow/spear through it. The accepted
wrist and digit local poses and original fist stay fixed. Verify actual rendered
pelvis-to-saddle world position and rotation in each sample, not just planned
matrices or a claim of synchronization by construction.

Both old and new amplitudes are rendered directly at 57.37 pixels/metre with
the 30-degree sprite camera, same facing, canvas, framing, Cycles lighting and
materials. The comparison is a native-size art preview, not an installed game
capture. The closer loop shows the stronger idle. Review playback starts at
the first moving entry, rotating the same native cyclic sequence.
The native GIF uses one fixed crop covering the union of all 48 old/new rendered
silhouettes, removing transparent margins without rescaling or recentering any
frame. It preserves the native pixel size and position changes.

Coverage: 32 poses, source fist and fixed local wrist/digit profiles, joint
connections and lengths, evaluated world saddle sync, sampled equipment/body
contacts, and all 71 carrier transitions. Because the requested motion doubles,
the hand-step bound doubles from 15 to 30 mm; rotational and seam bounds are
unchanged. These sampled limits do not certify naturalness, saddle surface fit,
horse hoof locking, continuous contacts or other actions/facings. The motion
source remains the existing local coordinated rider idle with authored
Quaternius horse clips on the current retarget; no human rider donor claim.

Run `rest_fidget_r27.py` headlessly through the established runner and uniform
source; compose with `compose_rest_fidget_r27.py`. Outputs:
`art/border_rider/review/rest_fidget_r27/`. No assembled private `.blend`, sprite
export/install, game launch or desktop control. Author review pending.

Completed local evidence: 32 poses pass source-fist, joint and sampled non-grip
equipment/forearm-body checks. Evaluated pelvis tracks the saddle with maximum
world-position error 0.000363 mm and reported rotation error 0 degrees. The
71-entry sequence returns to neutral with zero measured hand/head/bow jump.
Maximum adjacent hand movement is 23.80 mm (R26: 11.90 mm); head rotation step
1.75 degrees (R26: 0.88). Speed and pause timing remain unchanged. Both amplitudes
were rendered at 57.37 px/m, and all visible poses inspected in the comparison
and close contact sheets. Both GIFs verify 10,650 ms duration. Author verdict
pending; no sprite export or installation.


Author verdict: still no visible difference. Superseded for motion review by
[R28](REST_FIDGET_R28.md). R27 remains the preserved synchronized baseline;
R28 addresses the almost-fixed bow silhouette instead of further multiplying
seat motion.
