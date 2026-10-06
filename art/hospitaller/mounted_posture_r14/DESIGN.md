# R14: Mounted Posture And Equipment Fit

Author direction, 2026-10-06:

1. Enlarge the round horse fittings; "Nothing smaller than a quarter basically"
   and inspect their actual sprite-density readability, not just a zoomed head.
2. "Work on a better mounted posture and some other fixes too for the next review."
3. "A larger heater shield fixed better to his forearm."
4. "Make sure when mounted his spear arm isn't clipping through the mantle."
5. "His leg when mounted also clips through his outfit."

Baseline: the packed R13 candidate from the preceding review, SHA-256
`e1390a7c5b146c3efea04e566cd29f21e72379ea84b3d9ab7ad1971b3401e796`,
recorded by commits `c58590d675f615ba2a26276b0ae376eb576450d8` and
`341a85d21a59026bbbe9db3888b4c4daec1876fc`. This is a preservation checkpoint,
not complete riding-pose approval. The R13 helmet appearance stays fixed.

Allowed: larger round fitting copies; bounded native rider pose corrections with
unchanged bone lengths and original fingers; coupled lance/shield attachments;
derived enlarged heater board, actual forearm straps; localized mounted garment
fit where pose alone cannot clear the skirt/mantle. Preserve source objects as
hidden checkpoints and keep nine cloth choices and the original materials/UVs.
Horse anatomy, horse rig pose, neck/head barding, saddle, other shield geometry,
helm trim, cross colors and five horse-neck clasps remain protected.
The final color review exposed inherited cloth-mask spill on the shield glove.
Derived body materials may exclude actual glove regions from that cloth branch,
retaining the original leather texture, UVs and all source materials.

This round is a static mounted fit first, not a new riding animation, a cloth
simulation, an atlas or an installation. Pose-specific contact checks and
front/side/rear/three-quarter, equipped/cutaway and native-density evidence are
required. Original grips, leg support and garment placement must be inspected;
an empty selection or a small attachment error does not certify the whole rider.
