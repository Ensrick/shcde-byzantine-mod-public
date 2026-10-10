# Local visual rejection C

The bounded-yaw proposal was rejected in native proof views: it leaves the shaft
in front of the torso during a forward shot. The complete eight-aim coarse
search also rejected it for side-shot arm/body contacts. Four experimental
forward/rear files were made solely for diagnosis; none was exported/installed.

Corrected identification: the horse faces -Y, not +Y. The reference torso at
standing_aim_0/frame691 begins turned to +X, then rotates about -74 degrees
for the forward shot. Carry anchors and lean directions must be specified in
that measured reference frame. Guessing horse-forward axes for a sideways
reference torso caused the first forward-leaning fittings and the wrong bounded
yaw correction. Numeric clearance could not establish "behind the shoulder".

The next fitting retains the actual torso frame, with a rearward (-reference X)
and inward (+reference Y) top lean: its lower end projects outward, clearing
the mount without a long suspension span. Existing rider shooting and fist data
remain protected. Actual saved equipped clearance and complete native motion
review are still required.
