# R5: shorter right-thigh quiver

Author request: shorten the quiver a bit and hang it lower beside the leg,
at approximately the thigh's angle, so the long arrows are easier to retrieve.
Keep the quiver on the rider's right, bow left, with the restored R3 hold and
R4 original textures. This is an attachment/prop correction, not an arm solve.

Baseline is the R4 assembly from the unchanged R1 input hashes. The local
quiver is `BR_Quiver`: mouth at zero, leather down -Z, arrow shafts/fletchings
above the mouth. It is parented to the pelvis in the original kit.

- Only material-slot-0 leather vertices are shortened on local Z: .58 m to
  .4176 m (72%). The disjoint shaft/fletching vertices keep their coordinates.
- Quiver mouth lies .14 m along the posed right hip-to-knee segment, with a
  .20 m offset toward character-right and .015 m toward character-back.
- Quiver down axis follows the actual thigh direction. `quiver_fit_r5.fit`
  takes the offset explicitly; the **final candidate uses .20**, while the
  earlier .18 probe intersected the outfit. Do not reuse .18 as the final fit.
- Actor directions come from the actor turntable, not assumed pelvis-local
  bone axes. This avoids reversing left/right from an unfamiliar bone roll.
- No bow, wrist, elbow, fingers, rider pose, horse, texture or other kit edits.

The .18/.20/.22/.24/.26 m offset probe tested 32 idle phases at each setting.
.18 gave up to 11 quiver/outfit triangle crossings; .20 and above gave zero.
Use the smallest tested clear fit. The review driver separately checks the
actual visible masked hand geometry, preserving the source finger poses.

Run `quiver_review_r5.py` through the hidden Blender runner on the uniform-scale
base, then `compose_quiver_r5.py` with Pillow. Results under
`art/border_rider/review/quiver_r5/`: matched before/after right, front-right
and back-right stills plus a whole-rider view, source hashes and per-phase
checks. The protected geometry/pose/material-assignment fingerprint excludes
only the quiver and is checked before/after each attachment change. Arrow
coordinates are independently checked unchanged.

Coverage is sampled idle only; no continuous collision proof, arrow retrieval,
shooting, gait or complete game-layer review. Existing belt suspension has no
separate visible strap mesh: its final support fitting remains pending. No new
arm-shield fit in this review; shield stays hidden. Author approval pending.
No raw third-party asset, blend, atlas or installed game art is rewritten.
