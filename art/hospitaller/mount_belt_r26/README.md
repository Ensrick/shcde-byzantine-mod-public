# Standing Angle Transfer R26

Angle: 3D-APPROVED by the author on 2026-10-07: "Good enough, what's next?"
This applies only to the standing-relative sword/scabbard angle in the seated
comparison. See angle_approval.json. Preserve that angle in subsequent fitting.
Whole-action state: PROPOSED. No complete action is selected or approved.
R24 L remains a protected motion checkpoint, not a clearance certificate.
R25 F is author-rejected. This case does not install or export anything.

The standing R10 scabbard and mounting carrier use the same native hip/rest frame
and 29-vertex sheath. Direct angle transfer is possible. Trial A copies that
rotation, removes R25's forward clearance offset, and retains R24's lateral belt
fitting. It leaves all other geometry, actions, materials and parenting unchanged.
The lateral position is not an exact copy of the standing position. No new belt
suspension straps are modeled; do not describe this as a finished belt attachment.

The comparison uses R10 frame 241 and C2's seated frame 144 with cameras aligned
to each hip. Cloth, shields and horse are hidden only in that diagnostic. C2 uses
the same transferred angle with a small left elbow-pole correction at the endpoint.
It is not evidence that the rest of C2's mounting sequence is ready. The reference
sheath is empty; the original standing sword is held, not seated in the sheath.

## Failed Trials

- A restores the angle but the assembly crosses the left arm and seated skirt
  during parts of the action. Numeric angle equivalence is not clearance.
- B tests smooth suspension pivots and partial hip correction. A fresh sampled
  audit still fails on body, stored shield and strap contacts. Do not use B.
- C's stronger pelvis correction alone is infeasible at native limb lengths; the
  build stops rather than stretching the limbs. C2 adds a torso-led reach and
  preserves original palm/foot targets, but the bounded suspension screen still
  fails during ascent and the shield pickup. Do not promote its best endpoint.
- Independent phase minima require large angle reversals and cannot establish a
  fluid, collision-free action. A dynamic-programming score is not approval.

## Repeatable Lessons

Keep the source hip-relative angle separate from positional fitting. Diagnose
actual garment, limb and stored-equipment contacts before adding offsets. Check
intermediate phases, including shield takeover, rather than selecting an endpoint.
Reset unkeyed pose fields from a pristine snapshot before each fitting trial;
assigning matrix_basis repeatedly can otherwise accumulate scale-rounding drift.
Retain original actions separately and maintain quaternion hemispheres when baking.
Those safeguards are implemented in motion_fit.py; the motion is still unapproved.

The CPU Cycles proof uses real materials, inherited lights, Standard/None, 16
samples and the native palette tint. CPU was explicit: other sessions saturated
GPU memory, so only this case's GPU renderer was stopped. No other jobs were touched.
No full encoded candidate animation was produced or approved in R26. Paid rider
and horse CC BY-NC-SA restrictions remain; scene binaries and raw media stay private.

Scripts are diagnostics, not a new production route. Supply the exact sources,
private output directories, native palette and font as CLI arguments. Use fresh
output folders. The manifest identifies distinct trials and failed checks.
