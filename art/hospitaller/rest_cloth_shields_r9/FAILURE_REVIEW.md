# Mantle Failure Review R9

Author report: arms pass through the mantle in the clothed variants. Preserve
the approved R8B body/wrist/sword rest and original cloth; do not repair clothing
by undoing the pose, hiding the arms or painting rendered pixels.

## Reproduction And Trials

- Exact original scene: right/left upper-arm selections 125/118 vertices,
  225/214 triangles, actual mantle intersections 267/254. Whole body 812,
  helmet 36. Both selection masks are nonempty; zero is not an empty test.
- A, coarse surface radial fit: right/left 198/210, whole body 705, helmet 48.
  Rejected, original source and A scene/receipt retained.
- B, evaluated surface and local arm fit: arms zero, but torso 182 and helmet
  34 remain. The newly separated garment also meets the old held board at
  210 surface pairs. Not promoted as a complete equipped fit.
- C, same original surface/material with body and collar included: both arms,
  body and helmet zero. Original board overlap still 210, so the board requires
  a separate rigid stand-off adjustment and real connecting supports.
- Final four board fits clear body, helmet, fitted mantle and unchanged cloak.
  Hand/forearm mounts do not move. Actual board-ray endpoints, saved selection
  membership and fractional static samples are recorded separately.

Small tooling failures were bounded: the first probe used the wrong helper
argument form and exited without writing a candidate; the first bank append
allowed Blender's library loader to replace the caller's name list with object
IDs. A copied loader list fixes that error. Neither was a successful art result.
The first preservation audit redundantly recomputed the complete 105-action
signature dictionary once per action. Only that owned audit process was stopped,
its unfinished output directory retained, and the script corrected to hash the
saved dictionary once. The fresh audit uses a different output directory. No
scene, pose, limit, check threshold or rendered pixel changed for this repair.

## Process Lesson

Standing cloth frozen at a torso bone is not an equipped-pose fit. Check the
actual smoothed/thickened rendered surface against both upper arms, chest,
helmet and each selected shield. Fixing only the arms can transfer the contact
to the chest or board. Keep corrections on derived garment/gear copies, protect
the authored pose and grip, and inspect opposite views before proposing it.

The final proposal only covers this static rest. The untouched cape's existing
contact debt and full one-handed motions need their own native fit/bake and
complete multi-angle review. Do not call this a completed cloth-physics fix or
close X-ORDERS-03 without the author's verdict and its remaining required work.
