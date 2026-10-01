# Identifying an attachment's facing from ordinary-language direction

The author directs the visible result. The agent identifies anatomy, actual
surfaces and prop features; the author does not need bone names or solver values.
This is a bounded fitting procedure, not an automatic animation system.

## Why the Border Rider's bow reviews failed

R14 called a torso-directed point the "inner forearm." That was an unverified
substitution for a real anatomical surface. R15 reversed the turn but its wide
camera views hid the relationship. Passing intersection checks proved neither
the desired facing nor a visible improvement. Both failures remain recorded.

For R16, "inner forearm" is interpreted as the palm-facing/volar surface. This
interpretation is made explicit in a labelled render, awaiting author review.
It is distinct from "medial/toward the torso," "back of the hand/dorsal," and
"thumb side/radial." Do not use these terms interchangeably.

## What is implemented for this assembly

`bow_palm_r16.anatomy` starts with the posed wrist and four first finger joints
on the actual Quaternius-derived left hand. `grip_enclosure._hand_frame` defines
the knuckle row and palm normal. An independent check requires the unchanged
source finger curls to point toward that normal. The palm direction projected
across the actual elbow-to-wrist axis identifies the forearm's volar side.
A BVH ray must hit the current evaluated sleeve surface; missing landmarks,
contradictory curl direction or a missing surface stop the diagnostic.

The transient review scene has named, render-hidden semantic anchors for:

- left wrist, elbow and existing grip centre;
- the sampled volar sleeve surface and palm-normal endpoint;
- the nearest point on the actual bowstring.

The bow's original model frame supplies grip origin, +Z handle axis and -Y
string side. R16 changes that rigid attachment only. It exports the calibrated
points and camera projections to JSON; labelled images show what these terms
mean on this particular rider. The original model names and files remain intact.

## Use the same discipline on the next attachment

1. Locate the feature on the real prop and the corresponding anatomy. Verify
   the region exists on the evaluated model, not just in a bone/group name.
2. Establish the surface's facing from independent landmarks. For hands,
   distinguish palm, back, thumb side and knuckle row. For other gear, calibrate
   the relevant frame independently; the hand method does not generalize by name.
3. Give the semantic anchor a descriptive name and store its source, pose and
   coordinate frame. Do not rename production meshes/bones or assume the same
   anatomical normal after a rig or hand-shape change.
4. Make a visibly distinct static correction. Show the actual attachment from
   close perpendicular views, with matched before/after cameras. A view along
   the handle exposes a bow-plane change that the frontal silhouette can hide.
5. Check facing and fit separately. Proximity does not establish naturalness;
   a zero contact count does not establish facing. Handle contact is expected
   and must be reported separately from string/body or blade/body intersections.
6. Keep the protected hand/arm unchanged for an attachment-only request. If a
   pure roll cannot clear the equipment, test a bounded rigid prop tilt about
   the same grip and report it explicitly. Do not solve it by warping fingers.
7. Test the candidate across relevant existing motion before claiming clearance.
   State sampled phases, excluded grip region and coverage limits. Render only
   the close proof until the author accepts the intended facing.

Reusable production sockets and general anatomical region calibration remain
future work. R16 proves only its recorded measurements on this assembly and
sampled idle. Shooting, riding and other actions need their own checks.
