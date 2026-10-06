# R15: Close Seated Skirt

Author correction, 2026-10-06: "Looks like you ballooned out his skirt so much
it clips with the spear and looks like a ball gown."

R14's skirt fit is rejected. Its zero thigh crossings did not establish a natural
drape, and its audit omitted skirt/lance contact. The broad circular envelope is
not a quality reference. Preserve it for comparison and rollback.

Source: R14 packed static candidate, SHA-256
`56ef9481ecdd5f55b1413b47630d474d96647e8266c9e2e0c8de7283872ff9f6`,
commit `8186c925`. Allowed: derived tabard and mail-skirt geometry, with
unchanged topology, materials, UVs and skin weights. Protect the belt transition,
rider pose except a bounded right-forearm axial carry roll, legs/boots, original
finger poses, horse, barding, lance geometry, heater and all other gear.
The source probe found 107 lance/leg, 46 lance/mail and 50 lance/tabard triangle
crossings. A small dependent lance-angle correction follows the forearm/hand,
keeping the palm grip, wrist bend and elbow/wrist positions fixed. This is an
explicit scope expansion to resolve the actual obstruction, not a score-only
hidden pose change. No upper-arm, torso or leg pose edits are allowed.
Use the original purchased tabard as the proportion/material reference, not R14's
inflated silhouette. This is a static correction, not new cloth physics or a gait.

Review the full mounted silhouette and both sides of the skirt at matched cameras.
Require nonempty leg, tabard, mail and lance selectors; test tabard/mail against
legs, lance, shield, cape and adjoining layers. Contact counts alone are not a
visual approval or moving-cloth certification.
