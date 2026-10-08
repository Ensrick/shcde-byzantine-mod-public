# Border Rider target-facing head, R130

Author: “He's headbanging, can you keep his head looking at the target while he
does it. The speed is looking better”. The R129 one-second timing is retained.

The medium, high and low attacks now counterrotate the neck and head against the
torso movement, keeping the face directed toward the corresponding target.
The torso still winds up, leans and recovers. The shoulder, arm, original fists,
spear trajectory, shield, horse and cased bow remain unchanged.

The correction is made in the editable native action, using a fixed target five
meters ahead along the attack's aim. Neck and skull share the counterrotation;
their local translations and scales are preserved. The final equipped scene's
rendered body is a frozen shape-key capture, not the dormant skeleton. Measured
native head-skin changes are transferred into the two actual rider display
meshes after checking their captured source coordinates match exactly.
This is a 3D pose correction, not image painting.

## Complete review

- [Medium](medium_steady_gaze_r130.mp4)
- [High](high_steady_gaze_r130.mp4)
- [Low](low_steady_gaze_r130.mp4)

Each video repeats the whole one-second attack four times at 40 fps, with a side
view, front quarter and head close-up. Native Cycles renders use the atlas lights
and original production materials. Whole-cycle sheets cover the same views.
Fresh saved-file checks sample 121 native phases and nine equipped phases.
They reproduce the original gaze deviation of roughly 49–58 degrees and reduce
the corrected maximum below 0.8 degrees, including between keyed phases.
All non-head bone matrices, neck/head translations and scales, native geometry,
materials and unchanged equipped visible vertices match their sources.

The cloak retains its existing fitted cache. Shoulder/body motion is unchanged;
this is not a new cloth simulation or continuous collision certificate. The
inherited armor crossings remain documented in R129. Original anatomy guards
are retained; the additional neck/head rotation caps are scoped correction
bounds, not clinical human limits. Static complete-action images are inspected
and video streams decoded; real-time playback and the author's verdict remain
separate. No sprite export, game install, gameplay or audio changes.

## Reproduce

From the repository root, with protected R127/R128/R129 local scenes present:

```powershell
& art/varangian/gear/run_blender.ps1 -Script art/border_rider/candidates/shared_mount/head_target_r130.py -Tag border_rider_head_target_r130
& art/varangian/gear/run_blender.ps1 -Script art/border_rider/candidates/shared_mount/verify_head_target_r130.py -Tag border_rider_head_target_r130_saved_audit
& art/varangian/gear/run_blender.ps1 -Script art/border_rider/candidates/shared_mount/render_head_target_r130.py -Tag border_rider_head_target_r130_keys
& art/varangian/gear/run_blender.ps1 -Script art/border_rider/candidates/shared_mount/render_head_target_r130.py -ScriptArgs '--full' -Tag border_rider_head_target_r130_full
python art/border_rider/candidates/shared_mount/compose_head_target_r130.py
```

Use the project's configured Python with Pillow/imageio-ffmpeg. Raw scenes and
frames remain private in ignored `_work/`. The correction retains the underlying
Quaternius UAL1 `Punch_Cross` CC0 adaptation and its limitations recorded by R127;
it does not claim mounted-combat mocap or replace the approved body mechanics.

## Reusable safeguards

Identify the actual render driver before editing. A frozen body's dormant rig can
pass bone checks while none of its rendered vertices change. Bind source motion,
native capture and final rendered geometry to their hashes and compare matched
phases. Select a head by its exact owning armature: both horse and rider have a
`Head` bone. Bone-name matching alone is insufficient. Target tracking rotates
the joint hierarchy; it must not translate the skull or alter the hands to hide
a fitting problem. Test the visible production path as well as the rig.


## Later author approval

Author 2026-10-07: “Good! Next?” The shown complete medium/high/low R130 attacks
are 3D-APPROVED, including the one-second timing and target-facing head correction.
`approval.json` binds the exact candidate scenes, manifest and three videos.
Generation-time receipts remain unchanged. Transitions, other facings/variants,
final native export and game installation remain pending.
