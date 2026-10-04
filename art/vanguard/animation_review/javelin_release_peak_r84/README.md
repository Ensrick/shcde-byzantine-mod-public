# Vanguard: peak speed at javelin release, R84

Request: R83 looks as though it decelerates near the end. The instant the javelin
leaves his hand must be the fastest part of the movement. This case changes
coordinated timing only, preserving the pose/grip path and original appearance.
No game or sprite writes.

## Diagnosis and correction

The old check examined only world-space hand speed before frame 58. It missed
the entire release join and lowering: world speed dropped immediately after
release, then peaked later at about 2.86m/s (frame 64), above release's 2.52m/s.
Chest-relative hand movement also peaked later, about 2.77m/s at frame 68 versus
1.06m/s at release. `source_diagnosis.json` observes the saved rejected R83 scene.
The retiming check passing was not proof of the requested complete timing.

A separate read-only later-release audition preserved the fist/socket and found
the shaft would point 35 degrees off the throw trajectory by frame 63. It was
not used; moving the event to that later fast lowering would not fix the throw.
`release_probe.py/json` are diagnostics, not an approved new grip or release.

R84 keeps the release pose and event at frame 58. Its forward phase traverses
the exact existing world-space palm path with distance fraction
`0.1*u + 0.9*u**3`: a deliberate start and a stronger finish into release.
**All** review-rig channels follow the same source-time mapping, including the
forward step, chest, hips and shield. The fist, hand socket and joint paths do
not change. The brief entry raise is eased over 21 instead of 17 frame intervals.

The postrelease lowering follows a second arc table, whose increments are the
maximum of world and chest-relative palm movement. This prevents the root/step
from concealing a fast local arm movement. Its distance fraction
`1.3*u - 0.3*u**2` slows progressively; it lasts one second instead of 0.425s.
Recovery then follows the same original return poses. The complete loop lasts
3.0s (121 endpoint poses at 40fps). A long calm recovery is intentional; its
speed must remain below the actual release, with no second fast lowering burst.

The held javelin uses an explicit named palm-socket Empty parented to the original
right-hand bone, with its original grip offset. `mount.py` calibrates the actual
bone-parent transform, then applies world-space Copy Transforms until frame 58.
At release that constraint switches off using a constant event track; the
independent baked flight takes over. This avoids the small attachment drift that
appeared when resampling the prop's separate transforms at inverse-mapped keys.
The 0.1mm grip threshold rejected that trial; it was not relaxed. No hand or
finger deformation is used. The original short preview flight and frame-62 hide
event remain separate from body retiming. Flight is illustration, not game logic.
R82's accepted joint-roll fix remains the pose baseline through R83. The human
motion reference is the original CC0 Quaternius UAL2 OverhandThrow, inspected in
the earlier case; its provenance is retained. No new independent joint poses.

## Reproduction and actual checks

Use headless Blender 4.4 via `../victory_dig_r70/run.ps1`. Run `build.py` on the
R83 scene recorded in the manifest. Outputs stay in
`D:/Codex-art-work/shcde-byzantine-mod/vanguard-javelin-r84`.

Reopen that saved candidate for `verify_retiming.py`, `audit.py`,
`arm_contact_check.py`, and `check_render.py` (default contact mode).
`timing.py` is the explicit monotonic phase map. The independent verifier reopens
source/candidate and compares all evaluated review bones at 1/32-frame intervals
against their mapped source poses. Original fingers, rotation modes, grip, loop,
local elbow/wrist bounds and cumulative shoulder roll must remain preserved.

Speed observations cover the **entire** candidate, at quarter frames in world
and chest coordinates. The global maximum of each must coincide with release
frame 58; postrelease peaks must be lower. This catches the actual rejected R83
condition that the previous pre-release quarter averages did not inspect.
Appearance/native-bind/native-guard preservation and 241 half-frame samples of
actual visible hand/forearm, held shaft and named gear/body contacts are checked.
Empty anatomical selections fail. Surface checks are not continuous collision,
containment or clinical certification. Numerical checks do not approve the art.

The first uniform 1/8-frame timing bake missed a fast source-curve corner in the
left shoulder, producing a 0.168-degree mapped-pose mismatch. It was rejected
under the unchanged 0.1-degree limit. The corrected bake uses 1/16-frame keys
**and inverse-mapped original source-key times**. Verification includes the
intervening half steps, instead of checking only its own baked sample grid.

Run `render_batch.py` with `@('quarter')` and `@('throw_side')`; these cover the
complete loop, with every frame 38-74 through release and early recovery, plus
hand/arm close-ups at 53,57,59,65. Run `compose.py gif quarter throw_side` with
Python. GIF durations preserve the actual 3.0s cycle, with 20/30ms ticks in the
frame-by-frame portion and 50ms elsewhere. Inspect all sheets and close-ups,
then `finalize.py` seals current scene/media receipts. Author review of R84 is
pending; native migration, sprite export and installation remain later work.

`speed_probe.py/json` are a quick exploratory speed audition before the final
mount. Their scene hash differs from the final scene. Only the fresh full
`retiming_checks.json`, contact/appearance audits and final camera receipts are
acceptance evidence for the current saved candidate.
