# R40 bow elevation and scabbard roll

The author accepted R39's flat flank placement, requesting slightly more
upward bow angle and correction of a scabbard approximately 90 degrees off.
Start from the frozen R39 candidate and preserve it. Raise the complete
bow/case/string/lip assembly from 25 to 35 degrees above horizontal, without
changing its broad plane or grip height/fore-aft position. The first pure
rotation caused case/thigh crossings; bounded actual-surface probes show a
20 mm outward offset is the smallest clear position on the 5 mm search
grid at 35 degrees. Final grip origin is (0.475, 0.02, 1.38 m). Explicitly
map native bow Z to (0, cos(35 degrees), sin(35 degrees)), native X to world
X, using both named axes in `gear_kit.frame`. Refit only the two case strap
endpoint/midpoint sets; sash anchors stay exact.

The downloaded matching sabre scabbard's length axis is local X, not Z.
Postmultiply its accepted world matrix by a -90 degree local X rotation.
This preserves mouth position, length direction and uniform .96 scale,
while displaying the broad curved face along the horse flank. Apply the
same world delta to both original suspension rings. The original scabbard
mesh/material and held sabre are unchanged. Do not rotate around a generic
world axis, deform the blade/case or modify rider joints to fit equipment.

`verify.py` independently reopens source/candidate and requires exact mesh,
UV, skin, normals, rig/rest/pose/fingers, object set, materials, packed
images, visibility, parents and bindings. Only seven rigid prop transforms
and six points on two straps may change. Check bow normal/elevation/origin,
scabbard roll/mouth/length/scale and shared ring delta independently. Initial
rejected scene and its contact/verification receipts remain preserved.

`contacts.py` loads the actual private Border Rider bow in memory and checks
actual static surface crossings with torso, shield and front/hind barding.
Intentional case enclosure and sash attachments are excluded; this does not
certify animation clearance. `render.py` uses the same native bow injection
and matching R39 camera/lighting for native side/rear/mounted views. No
pixel repaint, anatomy changes, game launch or deployment.

Reproduce sequentially using the hidden headless Blender wrapper:
`build.py`, `verify.py`, `contacts.py`, `render.py`. Run `compose.py` with
bundled Python to label the side/rear images and create a CRC/SHA-verified
private backup. Exact scene/image/archive paths and hashes are in receipts.
Large files stay on D:. Saved scene contains the procedural bow proxy;
the private native bow source must be injected for actual renders. Preserve
all previous checkpoints and follow R38/shared recurve source provenance.

Final candidate passed reopened preservation and all 16 static prop/target
surface tests with zero crossings. Actual native side/rear previews were
inspected: higher aft bow and broad scabbard face visible, original curved
shape retained. Await author review before propagation or sprite export.
