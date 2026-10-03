# Author direction

- "The strap looks better": retain R18 strap refinement.
- Shooting posture remains rejected: model contortion and arms clipping into the body must be corrected.
- Do not infer complete model/animation approval from the strap feedback.

# Diagnosis and correction

R18 used the old shield-oriented left wrist reference in the bow arm. The left
rest forearm-to-MCP direction was 116.43 degrees, compared with 13.27 degrees on
the right. Mirroring a right-hand pose quaternion did not undo the left rest
orientation. R19 aligns the left wrist reference to its actual MCP landmarks
through a pose channel; the rest skeleton, finger channels and palm socket stay
protected.

A bend-only wrist measure also missed 140–165 degrees of hand-axis rotation in
loading. The final correction must measure full hand rotation and physical
longitudinal twist separately. Forearm roll belongs in the forearm; move the
whole shoulder/elbow/wrist chain coherently through loading, drawing and return.
An isolated fist target can put its elbow or forearm in the chest, and a clear
final pose does not establish clear transitions.

The current implementation samples the actual modifier-stack skin, shirt,
padded sleeves, torso, cuirass, shoulder covers, head and helmet/drape. Body
clavicle-weighted shirt panels are arm-owned clothing rather than chest obstacles.
Non-bone metadata weights must be excluded and deform weights normalized before
anatomical selection. The cuff and hand have no collision exemptions.

The skin/short shirt beneath the matching shoulder cover is an intentional
clothing junction. `residual_cover_contacts.json` records its actual source
vertices (up to 169 mm from the shoulder, 96.5–100% upperarm weights). Its named
pair-specific limits do not apply to the chest, opposite cover, face or forearm.
For triangles that straddle a seam boundary, the checker maps actual intersection
points back to source coordinates. An outlying triangle corner is not evidence
that the crossing itself lies outside the seam. Uncertain/coplanar cases fail.
Containment remains a separate three-ray majority test on verified closed volumes;
derived boundary caps are never used as surface-crossing evidence.

# References and limits

Original human-authored Quaternius source rig/clips provide the underlying body,
hand and stance reference. The downloaded Archer FBX was independently inspected:
it has no armature/action and supplies no usable shooting donor. Original UAL
inventory did not identify an archery clip. This is a bounded correction against
human shooting reference, not a claim to have adapted a source archery animation.
[World Archery recurve description](https://www.worldarchery.sport/sport/equipment/recurve)
supports the raise, face draw and follow-through relationship; it is not evidence
for our numerical solver. Prior AI motion is retained as a rejected control.

Reproduce the finalized cache with `validate.py`, then `package.py -- build`,
`package.py -- fresh`, `package.py -- clips`, `compose.py`, and
`encode.py -- close|front|side|game`. `frames.json` is the exact final pose/prop
checkpoint. Construction and diagnostic recipes (`correct.py`, `refine.py`,
`coherent.py` and probes) record the failed stages and corrective method; they
do not supply a general animator or certify a newly generated cache automatically.
Blender runs headlessly. R18's dressing adapter drops the saved strap before the
helmet drape fit and reinstalls the unchanged strap recipe afterward. Borrowed
bow/arrow/helmet geometry is loaded only into memory for review.

The local posture profile prevents extreme wrist twist, arm reach/stretch,
forearm roll and elbow collapse. It is not a general anatomy certificate.
Actual full-loop multi-angle visual review and author feedback remain necessary.
Only the level shot is covered; other actions and sprite/runtime readiness are
separate work. No sprite export or installation is included here.

A second failure probe exposed accumulated lower-arm rotation: `aim()` preserved
an earlier arm solve's roll when the same pose was used as a body input. Both
natural-arm and whole-chain interpolation now reset upperarm/lowerarm/hand from
the current clavicle and original rest relationship before solving. Metadata
roll values alone are insufficient; the validator independently reconstructs
the pure hinge and measures actual axial rotation. Wrist half-turn and actual
intrusion controls must fail.

Loading joins raising and the beginning of drawing: the right string hand moves
halfway toward its final draw point at the loaded phase. It is not forced to an
unreachable static brace while the bow hand moves independently. Subsequent
phases carry both complete arms to the level aiming posture with natural wrists.
