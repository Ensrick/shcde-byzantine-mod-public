# Cloth Colour R15

X-ORDERS-03 OPEN. PROPOSED material-only response to the author's darker-red and
outer-cloth feedback. Author colour verdict pending. R14 motion/cloth is not
approved by this colour report; previous scoped source approvals stand.

## Controlled Change

The actual current coat, mantle, cloak and selected Heater1 paint use private
shader copies. A removable native-team-mask layer lifts red dye by 1.25 in linear
shading, with an additional 1.12 outer-cloth balance on cloak/mantle. These are
shader gains, not a promise of 25%/12% more visible brightness. White cross print,
unpainted metal and other noncloth regions retain their original inputs. Native
game RGB values are unchanged. The black profile retains the historical 0.13 dye;
other coloured profiles start from 0.32. The red adjustment selects actual RGB,
not the player slot, and is disabled for other colours.

Original materials are retained with fake users; restoring the recorded source
slots removes the change. No texture repaint, geometry, UV, equipment, rig,
animation, live physics, image generator, sprite export or install changes.

## Review And Coverage

Private output root:
`C:/Users/danjo/AppData/Local/Temp/hospitaller-cloth-colour-r15-20261010`.
`quiet_b/cloth_colour_r15.blend` and `inspection_b/cloth_colour_r15.blend` are
separate material-only copies of the actual R14 frozen actions. Manifest records
their exact source/candidate hashes. Saved and reopened protection compares all
mesh positions, faces, UVs, weights and raw shape keys; action curves/handles;
object parent/local matrix/visibility/modifier flags; cloth drivers; packed image
bytes; and original shader nodes/links. This is not a new full clinical joint,
rig-rest/constraint or complete action-bank audit.

`render.py` uses Cycles and the existing native atlas lighting helpers with
matched cameras, pose, exposure and shader flags. Before/after five-angle ON/OFF
neutral/mask/garment-role renders total 100 native PNGs. Red, blue and black have
separate neutral shader renders; other coloured teams share the same non-red dye
profile and use their own extracted native RGB. `compose.py` applies the existing
encoded-RGB team tint. Exact team/role masks and alpha, zero-mask tint preservation,
crop/nonblank checks and measured visible cloth regions are in the receipts.
An occluded/empty cloth region is not a measurement or pass.

Five still sheets are published in `C:/Users/danjo/Downloads`, names beginning
`Crusader_Cloth_Colour_R15_`: red before/after, ON/OFF angles, all eight native team
colours, blue/black before/after, and game-camera readability. The reduced 96px
preview is not an exported sprite or measured installed scale. See manifest and
visual_review.md for actual opened outputs and review limits. Old R14 GIFs remain
unchanged; they do not show R15 colour.

`record.py` seals actual receipts/media hashes; `test_record.py` verifies the
actual receipt plus rejection of missing protection, empty material coverage,
candidate mismatch and mask drift. See FAILURE_REVIEW.md for the preserved failed
quiet A save and corrected fresh-open rollback protection. All export, alternate
material combinations, body/cloth/loop debt and game acceptance remain OPEN.
