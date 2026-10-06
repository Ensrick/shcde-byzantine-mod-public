# R13: Helm And Bridle Review

State: **PROPOSED**, not 3D-approved or installed. Builds on the private R12 option
bank recorded in DESIGN.md. No sprite export, runtime/UI edit, game launch or
image generator was used. The author's latest request corrects R12's decorations;
it is not approval of the complete mounted rig.

## Changed

The derived helmet retains its original 216 vertices and 197 faces. Only its gold
Base Color mask changes: the central face trim reaches the actual lower edge,
and two eight-edge front eye-opening loops receive an 8 mm rim. Eye openings are
not filled. Original metal, roughness, normal maps and steel option remain intact.

The 14 R12 diamonds are retained as hidden checkpoints but removed from every
selectable look. Four shallow round 14 mm fittings sit at the existing brow and
cheek/nose-band junctions, two on each side. Each inherits the source strap
vertex's weights and horse armature, rather than floating in world coordinates.
The five original neck clasps keep their shape and position. No hanging rein
ornaments were added. The legacy `ornaments` selection flag now controls only
these round fittings, in steel or gold.

## Checks And Review

- Fresh-open preservation: all 90 source meshes exact, including UVs, weights and
  color attributes; source/evaluated world and rig deltas 0. Only the existing
  neck-clasp material slot changes from steel to the selected gold option.
- All 108 appearance selections keep the diamonds hidden, preserve the old
  helmet checkpoint and select exactly one shield. New fittings can be disabled.
- All 48 eye-edge endpoint/midpoint mask samples and the base stem sample are 1;
  all 111 non-front faces are excluded from gilding. Stud centers remain 2.75 mm
  from their corresponding posed source vertices, with exact source skin weights.
- Eleven static beauty/mask pairs use inherited Cycles lights, Standard/None,
  exposure 0, 32 CPU samples. Native red/blue RGB tint has zero formula, alpha or
  zero-mask errors. Matched R12 helmet/neck comparison cameras are unchanged.
- Four isolated helmet renders at the inherited 57.37 pixels/metre show the
  unaltered 1x pixels and 4x nearest enlargement. Steel pixels are identical
  before/after; gold has one opaque pixel with a channel at 250 or more, no
  opaque near-white blocks. This is a static density proof, not a full atlas.

All four Downloads sheets were opened and inspected: `Crusader_Helm_Trim_R13.png`,
`Crusader_Bridle_Junctions_R13.png`, `Crusader_Mounted_Fittings_R13.png` and
`Crusader_Helm_Native_R13.png`. Full images/receipts and the packed candidate stay
in private scratch; hashes are in manifest.json. No licensed scene is committed.

## Deferred

Riding anatomy, saddle/stirrup/boot and garment contacts, reins/hand contact,
shield grip/fit and cloth motion are not certified. All three shields and the
riding pose are preserved. R12's static shield report remains historical evidence,
not a fresh contact test or permission to call the current shield finished.
New fittings' movement still needs gait review. Original black and the shared
colored dye 0.32 are preserved in the baseline; black was not recolored anew.
Inherited purchased/NC asset rights do not authorize public binary redistribution.

## Reproduce

Run headless Blender with `build.py -- SOURCE.blend FRESH_OUTPUT`, then
`verify.py -- SOURCE.blend CANDIDATE.blend REPORT.json`. Run
`render.py -- CANDIDATE.blend FRESH_REVIEW_OUTPUT details` and `native` separately;
use the same native render recipe for SOURCE.blend. `compose.py` takes candidate
output, R12 details output, native palette JSON, destination and font as arguments.
The compositor expects `review`, `native_before_final` and `native_after` folders.
No user paths are hardcoded. Run `test_eye_rims.py` outside Blender as a focused
closed-rim regression test.

## Local Lesson

The helmet's inset eye walls are not mesh boundary edges; its boundary edges
describe the neck opening. Bounds alone admitted 30 candidate edges including
branched inset-wall edges. The build stopped. Closed-component topology isolates
the two actual anterior eight-edge rims; missing or extra closed loops still stop
the build. This is verified for this particular source, not a universal helmet
detector. Preserve earlier trials and inspect the actual openings from multiple
angles rather than broadening a painted horizontal stripe.
