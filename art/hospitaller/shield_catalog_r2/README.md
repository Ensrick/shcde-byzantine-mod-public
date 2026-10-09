# Downloaded Shield Catalogue R2

2026-10-08, local source review only. The author requested previews of downloaded
3D shields and then identified the latest two downloads as heater candidates.
No shield choice, fitting, repaint, unit approval or game acceptance is recorded.

## Delivery

- `Crusader_New_Heater_Shields_R2_Review.png`: the latest `templar-shield.zip`
  and `medieval-shield.zip`, actual front/back/profile/oblique source renders.
- `Crusader_All_Other_Shields_R2.png`: twelve other shields, front/back.
- `manifest.json`: fourteen model selections, all 56 view hashes and unclipped
  alpha bounds, source/copy hashes, supplied-map notes and publication hashes.

Both sheets are in the author's Downloads. All full-resolution views, packed
evaluation scenes, archive intake and unsuccessful trials remain in the private
`hospitaller-shield-catalog-r2` scratch directory. Raw model and texture files
are not committed, redistributed or uploaded. New-source license verification
remains required before production use or redistribution.

The Templar cross is a separate mesh, so later replacement need not erase it
from the shield board. The other new heater has heraldry in its supplied albedo.
Those observations are source inspection, not a completed repaint or hand fit.

## Scope And Preservation

Recursive metadata inventory includes ZIP/RAR/7Z contents. Alternate FBX/OBJ/
DAE exports are not counted as different shields. The purchased Crusader source
and the shield joined to `Weapon.obj` are included. For that joined file, only
entire disconnected shield components were retained; an edge-boundary assertion
prevents cutting through source geometry. Source UVs and coordinates remain.

This is not a claim to have converted every shield from unrelated game mods:
Neverwinter Nights HAK/MDL archives need a separate conversion pipeline. Existing
project review archives repeat equipment and were not counted again. Ambiguous
character/armor packs were inspected; no guessed garment or armor region was
presented as an extracted shield. See manifest exclusions.

Blends open with embedded scripts and source UI loading disabled. Original
world matrices are captured before parent removal and compared afterward. The
original Crusader shield's private display copy freezes its source transform
channels to prevent the source's deltas from being applied twice. Original
files, unit scenes, fists, rig, cloth, sprites, runtime and game remain untouched.

## Rendering And Checks

Cycles 32-sample transparent renders use the native `hoplite-b` light recipe,
scaled for isolated objects. Lights rotate with the review camera so the rear
grips are illuminated; this is a source catalogue, **not** a game-lighting pass.
Display scale is normalized, not an intended in-game equipment size. The new
heater detail sheet is more closely framed than the compact comparison sheet.

Original Blender shaders and packed maps are retained where supplied. Missing
external links are restored from the matching archive. FBX/OBJ shader rebuilds
and gloss inversion are explicitly identified. Angular kite has AO/normal only;
Warrior kite is neutral geometry only. Neither is a finished colored asset.

Every used texture is read, validated and packed before the output scene is
saved. Vertex-coordinate hashes are checked before/after display transforms.
All 56 actual images pass nonblank and image-edge clipping checks. Archive and
direct-source hashes are compared with intake/inventory. Both complete sheets
were visually inspected by the primary agent; no independent review is claimed.
The author still chooses and reviews the actual future equipment fitting.

`checks.py` exercised the production sheet composer against the retained cropped
round-shield baseline (expected RED rejection) and corrected four-view source
(GREEN output), plus a ZIP traversal fixture rejected before any outside write.
Python compilation and the repository privacy pattern passed for this owned
catalogue folder. These checks do not test equipment fitting or game rendering.

## Retained Failures And Lessons

1. Initial 7-Zip listing used the Windows default encoding and failed on a
   filename. UTF-8 output/decoding is now explicit; failed intake is retained.
2. The first camera-relative lighting attempt captured newly created light
   matrices before dependency-graph update, placing them at an invalid origin.
   Its split-lit sheet is retained but superseded by the `_Review` sheet.
   Update the view layer before copying world matrices, including new lights.
3. The narrow portrait camera cropped round shields. The publication gate
   rejects any alpha bounding box touching a canvas edge. Wider final framing
   passes all 56 images; the cropped source trials are retained.
4. FBX shader reconstruction left unused images pointing to missing author-drive
   paths, causing `pack_all` to fail. Recursively purge only orphan data in the
   isolated review copy before final packing; used-source texture checks remain.
5. The original Crusader source's delta transforms changed its world frame after
   isolation. The matrix assertion caught it. Freeze only that private static
   review copy's channels; the corrected copied frame passes the same assertion.
6. Rounded-kite material names include spaces; supplied maps use underscores.
   The failed lookup is retained. Explicit normalized source-name mappings now
   match the actual filenames. Blender calls use `--python-exit-code 1` so script
   exceptions cannot masquerade as successful process exit codes.

No live game test, installed-file write or shared dependency change occurred.
These source reviews do not close `X-ORDERS-03` or resolve the prior hand-fit issue.

## Reproduction

All commands take explicit source/output paths and refuse output overwrites.
Use fresh private directories for each trial. The job JSONs in the private
scratch directory retain exact source/object/map selections. Run `inventory.py`,
`intake.py`, `probe.py`, then headless Blender `render.py`; `resume.py` creates a
fresh subset if needed. Compose with `compose.py`/`overview.py`, then `record.py`
validates every final view and emits the sanitized manifest.
