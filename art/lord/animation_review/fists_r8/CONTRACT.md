# Restore the original fists — R8

Author: "By default the model makes a fist and there's no reason to change that.
... Fix the fists back to how they were so he grips the weapon right."

Read-only inspection confirms both original Quaternius fists are still present,
with their original curled geometry and unchanged finger poses. The R12 imported
Nordwar open-glove shells covered them; the visible replacement followed the hand
as a whole and never used the native finger shape. Restore the native fists rather
than curling or deforming the replacement's individual fingers.

Preserve immutable R7, original finger poses/bind frames, all mesh coordinates,
UVs, materials, body, armor, mace geometry/scale/rotation/gold.
Allowed: expose the existing native fist surfaces, and hide only the distal open
parts of the replacement gloves with nondestructive face masks. Keep their
textured cuffs/straps. No desktop, game, animation or sprite work in this pass.

Check nonempty hand/cuff selections, original hand surface identity, native
fist/shaft contact and wrist clearance from both sides. Render front/side/full
chain and both hands. A cuff mask or a contact number does not certify a grip.

The visibility-only candidate is a negative grip case: its shaft crosses the
native knuckle row at 87 degrees because R5/R7 fitted the open replacement.
Correct both arm chains using isolated controls, positive elbow hinges and
unchanged native fist shape. Preserve all original actions; use a new static
pose action. Transfer existing right forearm weights with exact conservation
and neutral-bind identity, as for the existing left forearm helper.

Forearm roll is isolated from wrist bend (up to 90 degrees either way). The
right source-calibrated controller frame is not symmetric to the left frame:
its local shoulder box is X -25..60, Y -50..50, Z -25..25. Both retain actual
body-relative upper-arm elevation <=55 degrees, elbow below shoulder >=130mm,
outside torso 25..150mm, forward -30..160mm, signed flex 5..120 degrees,
elbow-plane identity, native fist-forward/forearm bend <=8 degrees, no joint
translation/stretch, and the original fixed hand scale. These are candidate
guard-pose restrictions, not medical or full-animation certification.

Calibrate the handle channel from the actual native fist surface. Native MCP
stagger means a knuckle-row vector alone is not the channel axis; record their
measured difference. Do not weaken finger enclosure checks to pass a row-angle
proxy. Default fist geometry and finger transforms must remain unchanged.
Require signed occupancy: radial rays from inside the solid palm are a rejected
negative case, not evidence of an empty channel. Move the mace 40mm toward the
body and slide the upper grip 100mm down its shaft (still 500mm spacing), because
the old open-glove targets cannot seat the closed fists within the actual arm
profile. Change the prop target instead of loosening the anatomical guard.
