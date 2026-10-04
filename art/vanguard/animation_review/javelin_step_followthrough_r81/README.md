# Vanguard forward throwing step and shoulder follow-through, R81

Author correction: the shoulder turns unnaturally as the arm comes down, and
the backward loading step must be followed by a forward step for the throw.
R80 is a preservation input, not an approved complete action. Its source SHA,
the original CC0 OverhandThrow provenance and the current appearance source are
recorded in the manifest. No game export, deployment or desktop interaction.

## Correction

Preserve the entire R80 windup, frames 1-38, and the held right-arm rotations
through release at 58. Move the withdrawn right foot forward 40 cm over frames
39-56, lifting it through the middle of its travel. It lands two frames before
release and stays planted through frame 74. Translate the existing body drive
another 7 cm forward while the other foot remains planted. The existing torso
lean/yaw remains; return to the exact initial pose by frame 97. Both knees use
the calibrated fixed-length leg hinge solve. Compensate the solver target for
the tiny error introduced by restoring the protected native bone locations,
then independently check the saved foot positions rather than loosening the
plant tolerance.

After release, stop solving an imaginary shaft orientation. Carry the release
upper-arm frame through a minimum rotation toward a downward/forward arm path,
relative to the moving chest, with no added shoulder axial roll. Continue the
elbow around its calibrated hinge and ease the release forearm twist and wrist
toward neutral. Recovery interpolates the upper-arm frame and elbow flexion,
not three unrelated local bone rotations. Retain the source forearm axial
orientation at each endpoint so release/recovery do not snap. Original fingers,
hand socket, shield, equipment, meshes, textures and materials remain unchanged.

The source UAL2 OverhandThrow was reinspected at windup, release, downstroke and
recovery. Its full-body step and forward/downward throwing action are the human
reference. The adapted shield-bearing motion still requires author review.

## Checks and reproduction

Run `build.py` on the R80 blend using `../victory_dig_r70/run.ps1`, headless
Blender 4.4. Large output is currently under
`D:/Codex-art-work/shcde-byzantine-mod/vanguard-javelin-r81`; OUT is explicit in
the builder for reproduction on another machine. Reopen the saved output for
`audit.py`, `motion_check.py`, `arm_contact_check.py` and `check_render.py` with
`-ScriptArgs @('check')`. Read every report; audit/contact reports are observations
and not all assert zero contacts themselves. Do not promote a contact-bearing
candidate because a script exited successfully.

`motion_check.py` checks the exact complete windup, protected curves, endpoint,
front-foot plant, 40 cm forward step, landing before release, held grip, actual
elbow plane and postrelease shoulder continuity. The new forearm surface check
uses visible, evaluated triangles strongly weighted to the right forearm and
the visible right-hand mesh against torso, helmet, shield and spare javelins.
It explicitly fails empty anatomical coverage. Original
appearance/native-bind and gear contacts are checked separately. These sampled
checks are not clinical joint certification or continuous collision detection.

Render `render_batch.py` with `@('quarter')` and `@('throw_side')`, then run
`compose.py gif quarter throw_side` in Python. Each full view covers 48 poses
through the 2.4-second action; close-ups cover release and lowering at 58, 63,
69 and 75. Inspect every sheet and close-up before `finalize.py`. Cached images
may be reused only when the previous camera receipt matches the current scene
hash, preventing rejected-trial renders from silently appearing in a new review.

## Process regression caught during this correction

The first trial misread the helper's basis columns: `_basis` stores the arm axis
in column 0 and hinge in column 1, not column 2. It also discarded the source
forearm twist at release. The complete motion check caught a 102-degree join.
That scene/receipts are retained in `rejected_hinge_basis` under the D: output
root. They are not review output. The corrected profile uses the actual helper
convention and preserves forearm twist at both endpoints. Actual saved checks
cover continuity through release and recovery, not just a clean middle pose.

Quaternion differences must measure the shorter rotation (`min(angle,360-angle)`)
to avoid treating equivalent quaternion signs as a full revolution. This fixes
measurement only; the actual join was corrected independently. The initial
source windup contains tiny front-ankle variation; exact source preservation is
checked there, while the newly authored throwing step has a strict planted-foot
check. Author review remains pending; no sprites or runtime changes are included.
