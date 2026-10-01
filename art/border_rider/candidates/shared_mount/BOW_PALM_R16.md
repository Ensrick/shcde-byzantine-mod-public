# Border Rider R16: bowstring beside the inner forearm

Author's correction: "I can't see a difference, keep turning the bow in his
hand until the string is near his inner forearm." R15 is not accepted. R14's
torso-directed proxy is not reused as an anatomical label or artistic target.

## Visible change

Replay the same R13 rider/kit. Turn the bow +100 degrees from R13 (160 degrees
away from R15 B's -60-degree setting), then incline it 12 degrees about its
local X axis. These are candidate settings pending author review. The small
rigid tilt clears the sleeve and horse while the grip centre stays fixed.
No wrist, elbow, shoulder or finger is moved. Geometry, original textures,
materials, quiver, saddle and horse remain unchanged. The string and paired
rein-end orientation follow the bow. The previously hidden shield stays hidden.

The request's "inner forearm" is interpreted as the palm-facing/volar surface.
Actual wrist/knuckle landmarks establish the palm normal, checked independently
against the unchanged finger curves. A ray hits the actual evaluated sleeve
surface on that side. The transient scene and JSON expose explicit semantic
landmarks rather than a vaguely named torso-directed point. See
[attachment-facing procedure](ATTACHMENT_FACING_REVIEW.md).

## Evidence and limits

- Three matched close before/after angles: top, true left and front-left;
  whole-rider context; separate labelled anatomical diagnostic. All are genuine
  Cycles renders using the sprite configuration's lights/materials.
- 32 existing idle poses: zero bow/string triangle pairs with outfit, horse,
  saddle/tack, quiver or spear; zero string/hand pairs; zero bow/hand pairs
  outside the 60 mm grip region. Expected wood/hand contacts inside that region
  reach 282 triangle pairs; they are not claimed to establish perfect pressure
  or absence of every small grip penetration.
- String nearest to the sampled volar sleeve patch: about 32.65 mm. This is
  distance to one calibrated patch, not a global continuous clearance bound.
- Separate fresh-load verification reproduces these measurements and checks
  all 32 poses: original/equipped bone matrices, evaluated visible hand vertices
  and grip centre have zero measured delta. Stored mesh/material/input hashes
  match. The palm/curl helper is separately hash-checked by this verification.
- The initial +100/10-degree static fit grazed the horse in some idle poses;
  it is preserved under `static_trial/`. +103/10 and +106/10 also failed motion
  clearance. The final +100/12 trial clears the sampled idle.

Facing/naturalness still await author review. No full loop re-render, new clip,
shooting/riding verification, private source scene save, sprites or installation.
Inherited shield fitting and other actions remain separate work.

## Reproduce

From the repository root, run each Blender script headlessly with
`art/varangian/gear/run_blender.ps1`, using the original
`art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend`.
Give every step a unique `-Tag`. Scripts are in this directory.

1. `bow_palm_r16.py -ScriptArgs fit`: bounded initial static search.
2. `bow_palm_r16.py -ScriptArgs proof`: initial trial and matched baseline images.
3. `bow_motion_fit_r16.py`: refine against all 32 idle poses.
4. `bow_palm_proof_r16.py`: render the checked candidate and export semantic anchors.
5. `verify_bow_palm_r16.py`: fresh-load preservation/contact reproduction.
6. Run `compose_bow_palm_r16.py` with the workspace Python/Pillow runtime:
   diagnostic labels/layout only, not painted unit art. It records the review
   file hashes and verification in `bow_palm_r16_receipt.json`.

Output: `art/border_rider/review/bow_palm_r16/`. `before_after.jpg` is the close
top comparison; `left_comparison.jpg` and `front_left_comparison.jpg` show other
views. `anatomy_diagnostic.jpg` labels the resolved anatomy and string. The
tracked receipt contains source hashes, exact settings and measurement coverage.

**Author review:** "Great"; continue with this string-side correction, then
straighten the bow. R16's facing is accepted for continuation, not approval of
all Border Rider actions. [R17 upright review](BOW_UPRIGHT_R17.md) preserves this
checkpoint and changes the rigid bow inclination about its existing grip.
