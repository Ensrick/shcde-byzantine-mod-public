# Dark Background And Small Red Lift R16

X-ORDERS-03 OPEN. Shown R16 colour/material appearance 3D-APPROVED2026-10-10.
Author: "Ok, that's good. What's next?" Exact candidate and media hashes:
author_verdict_r16.json. This does not approve motion/cloth/full-bank/game work.
The original proposal manifest and source/media remain unchanged.

## Controlled Change

Exact R15 quiet scene from commit7cfc5998ac, separate material-only copy. Four
current team-masked slots (coat, mantle, cloak, selected Heater1 paint): absolute
linear red gain1.25 to1.40. R15 outer balance1.12 unchanged. Actual RGB selection
keeps every non-red gain and historical0.13 black dye policy. No new palette,
texture repaint, exposure/world/light change, image generator or cloth bake.
Original R15 shader copies remain saved for one-step rollback. White print and
other noncloth source inputs are unchanged.

Private root: `C:/Users/danjo/AppData/Local/Temp/hospitaller-cloth-colour-r16-20261010`.
`quiet_a/cloth_colour_r16.blend` is the new proposal. Exact source/candidate hashes
are in manifest.json. The R15 inspection scene and all old GIFs remain unchanged;
this is a quiet-scene static material proposal, not a new full animation bank.

Native source snapshot matches the existing R15 protected digest. Actual fresh
save/reopen compares143 meshes/UVs/weights/raw shape keys,138 action-curve sets,
144 object records,6 cloth-driver sets,82 image records and41 original shader
records. Separately verifies all four R15 material hashes survive and only the
declared gain output differs in the four copied graphs. No live Cloth/Collision.
This is not a new complete rig-rest/constraint or clinical anatomical audit.

## Native Review

40 fresh Cycles renders: both R15/R16 neutral red, five views, ON/OFF, with new
team/garment-role masks. Same native atlas lighting recipe, camera, pose, exposure
and shader flags. The charcoal background is applied behind transparent renders
only: RGB36/40/42, not lighting. Background changes do not brighten model pixels.

`compose.py` verifies all file hashes, native palette, nonblank/crop, alpha and
R15/R16 team/role masks. Fresh R15 neutral render is checked against the previous
native cache (maximum two encoded channel levels allowed); all per-view actual
differences are recorded. Unchanged non-red/black images reuse hash-verified R15
native renders, recoloured with their own exact native RGB as before and composited
onto charcoal. Native candidate shader RGB-profile cases are also exercised.
Measured red lift excludes occluded garment regions; numbers are not acceptance.

Four PNG sheets in Downloads, prefix `Crusader_Cloth_Colour_R16_Dark_`: comparison
(R15 above/R16 below), cloak/mantle ON/OFF, eight native teams, game-camera
readability. The96px strip is a reduced proof, not an exported/installed sprite.
Actual opened visual review is recorded separately. Approved colours must still
be propagated/reviewed through all actions/material choices before export.
No sprites/runtime/config/install/game launch/desktop. Existing cloth/loop debt
and full-bank/game acceptance stay OPEN.
