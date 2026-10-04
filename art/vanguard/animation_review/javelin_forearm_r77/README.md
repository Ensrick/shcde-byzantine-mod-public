# Vanguard javelin shoulder correction, R77

R76 was rejected: only frame 57 looked close, and earlier poses twisted the
whole arm at the shoulder. Frame 57 is a limited pose guide, not approval of
R76 or anatomical ground truth. R77 is a separate offline complete-action
candidate; there are no sprite exports, installs or game changes.

## Changed approach

R76 fixed every axis of the hand frame. Its solver then chose an elbow position
that turned the upper arm to meet that frame. A small wrist error and a
180-degree grip-polarity measurement did not detect the resulting shoulder
fault. The first R77 probe also failed when it tried to retain the earlier
withdrawal endpoint under an explicit shoulder-roll constraint. That failure
is evidence that the endpoint/path needed to change, not a reason to relax
the constraint or distort the hand.

R77 derives the loaded hand target and upper-arm reference from R76 frame 57,
transferred into the current torso pose. It retains the R75 backward step,
hips/torso motion, shield arm and full duration. The cylindrical shaft keeps
its position and forward trajectory but can turn around its own length.
Forearm rotation and a modest wrist adjustment can now satisfy the grip
without forcing the shoulder onto the former branch.

The loaded interval, frames 18–57, explicitly limits:

- extra upper-arm axial roll to 15 degrees relative to the transferred pose;
- total upper-arm departure to 30 degrees;
- wrist deviation to 25 degrees and elbow bend to 8–135 degrees;
- elbow position to at least 25 mm below the wrist.

The first two distinguish the bone's change in direction from rotation around
its own length. The reference frame is transported by the shortest rotation
to the candidate upper-arm direction before axial roll is measured. These are
local art constraints, not clinical limits or a generally validated animator.
All original finger poses, hands, mesh geometry, materials and native bind
bones remain unchanged. The derived grip socket is still the original socket
with its channel reversed; no local 180-degree wrist bend is imposed.

Entry blends into the loaded pose. After release, a small whole-arm motion
layer comes from the original human-authored Quaternius UAL2 `OverhandThrow`
frames 12–18, then returns completely to the initial carry pose. The donor
is CC0, source hash and action provenance are inherited in the manifest;
its original complete reference is inspected at
`art/reference_workflow/cases/vanguard-javelin-r74-donor`. It is a generic throw,
not independent verification of an equipped javelin technique.

## Reproduce and review

Use `../victory_dig_r70/run.ps1` with hidden background Blender, two CPU threads:

1. Run `build.py` on the frozen R76 blend. It reads R76 entry/frame-57 poses,
   then reopens frozen R75 for the protected full-body action and outfit.
2. Run `audit.py` and `check_render.py check` on the saved R77 blend.
3. Run `verify_shoulder.py` for a separate actual-pose shoulder measurement.
4. Run `check_render.py grip 30 40 57` and
   `check_render.py grip_front 30 40 57` for close-ups.
5. Run `check_render.py quarter` and `check_render.py throw_side`, then bundled
   Python/Pillow `compose.py gif quarter throw_side` for the complete action.

Fresh-file checks cover 79 mesh signatures, 85 material signatures and 70
native bind bones, all 40 finger poses, 193 held-weapon surface samples and
97 separate equipment/body samples. The named checks found no intersections;
they do not prove continuous collision freedom. The loop closes exactly.
Visual review of the full action and arm close-ups remains distinct from these
checks and from author acceptance.

`probe.py` and `probe.json` are diagnostic records for selected poses, not a
production entry. Use `build.py` to regenerate the complete action.

## Repeatable lesson

Do not solve a grip by fixing its entire world frame and letting the shoulder
absorb every error. A round shaft does not fix hand roll around the cylinder.
Measure shoulder axial turn independently of arm elevation, inspect the
elbow-to-wrist relationship, and adjust an infeasible hand path. Check the
actual saved poses separately; original fingers and a low wrist-angle error
alone cannot establish a natural arm.

Next: author reviews the loaded poses and complete throw. Native-control
migration and eight-facing sprite/event export remain separate later work.

The loaded arm now stays near the frame-57 shape while the torso and rear step
supply the withdrawal. This isolates the shoulder correction for review. It
does not establish a powerful finished throw: forward arm drive and release
timing need a further pass after the loaded pose is accepted. Do not mark this
action game-ready because its geometry or shoulder checks pass.
