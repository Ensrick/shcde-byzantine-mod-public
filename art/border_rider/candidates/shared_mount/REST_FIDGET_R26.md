# R26: subtle movement around the approved resting pose

Author follow-up: too subtle at game size; increase motion and keep it in sync
with the horse. [R27](REST_FIDGET_R27.md) doubles motion amplitude and adds
evaluated world-space saddle position/orientation checks and native-scale comparison.

Author accepted R25's rest position, commit `f7d0cdb`, and requested slight
movement and fidgeting. Preserve that pose at neutral; damp the existing
coordinated full-body mounted idle to 25 percent of its rider motion. This gives
small breathing/shoulder settling, a modest glance and bow-arm movement, with
the existing carrier's pauses. Do not create a fresh one-joint oscillation.

The motion baseline is the local procedural mounted idle, not a human-authored
rider clip. Horse motion keeps the existing Quaternius CC0 Idle/Idle_Headlow
clips and current retarget; these do not certify the rider motion. This is an
adaptation of the current idle around an author-approved pose, not a new
whole-body donor claim or a research-proven automatic animator.

Blend existing local body motion against the R25 neutral pose. Keep both wrists
and all digit local transforms fixed to neutral; the hands/bow follow their
forearms. Soften the existing whole horse clip to the same 25-percent amplitude
and derive pelvis translation from its candidate saddle anchor, keeping the
rider seated. Preserve bow/hand socket, outfit/materials, gear geometry and absent reins.
The slung spear follows the torso change and its strap is rebuilt against the
current attachment anchors. No finger shaping or independent bow movement.

Check 32 poses against the independent source fist; segment lengths, joint
connections, fixed local wrist/digit matrices, pelvis translation and sampled
arm/body/equipment contacts. Check every transition in the 71-entry carrier
table, including its return to phase 1. These samples do not establish continuous
collision freedom. Hidden saddle-fit issues and source bow-mount fitting remain
pending, as do shooting/gaits and full eight-facing loop review.

Render all 24 distinct phases actually used by that table in two views: a
30-degree sprite camera, and a closer three-quarter view. Use Cycles with the
existing sprite lights/materials and red team tint. GIFs reproduce the current
71 entries at 150 ms each, 10.65 seconds total. Timing comes from the existing
static carrier analysis, not a fresh live-game measurement. Shared palettes
prevent review GIF palette flicker; the renders themselves are unedited.
Review playback starts at the first moving entry instead of the initial long
hold, by rotating the same cyclic table. The native table itself is unchanged.

Reproduce headlessly from the uniform-scale source with
`art/varangian/gear/run_blender.ps1 -Script .../rest_fidget_r26.py`, then run
`compose_rest_fidget_r26.py` with workspace Python/Pillow.
Outputs: `art/border_rider/review/rest_fidget_r26/`.
No private assembled `.blend`, sprites, install, game launch or desktop control.
Author animation review pending.

Implementation lesson: the original generic blend helper produced accumulated
small scale drift (a 2.36-micrometre forearm length change at phase 4), caught by
the strict rigid-length check before any renders. This candidate uses normalized
quaternion inputs and normalized slerp results before building rotation matrices;
it does not relax the preservation tolerance or change the shared helper.

The second probe caught a 47.7 mm single-entry hand/head translation inherited
from the full retargeted horse nod's moving saddle. Damping just the rider's
local rotations while preserving that translation did not make a subtle idle.
The final candidate softens the coordinated horse clip too and recomputes the
seat anchor. Horse samples are overridden only in this Blender process, and
evaluated matrices are checked against the planned samples. Source horse actions
remain untouched. Saddle surface contact and horse hoof locking are untested.

Horse seat planning uses Blender's evaluated bones after applying the blended
basis, then verifies that reapplying produces the same evaluated matrices. The
simple humanoid FK planner did not exactly reproduce this horse rig (the first
diagnostic differed by 3.37e-5 in BackShoulder.L); it is not used as the horse
evaluation authority. The seat is computed from actual horse evaluation.

Completed local review: all 32 poses pass rigid source-fist, fixed local wrists,
arm length/connection and sampled non-grip equipment/forearm-body checks. The
71-entry carrier sequence has a zero hand/head/bow discontinuity at the return
from phase 12 to 1. Maximum adjacent hand translation is 11.90 mm and maximum
head rotation step is 0.88 degrees; these bound the sampled motion, not continuous
contact or naturalness. All 24 visible poses were inspected in two contact sheets;
the approved lower hand and original fist remain visible. Both GIFs have a
verified 10,650 ms total duration; sprite-camera GIF is 0.70 MB and close GIF
2.46 MB. Animation verdict pending. No installation has occurred.
