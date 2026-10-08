# Mounting Cloth R29

Author verdict, 2026-10-07: 3D-REJECTED (rigid potato-chip cape, no visible cloth
motion). Historical receipts below remain preserved, not current approval.
See ../mount_cloth_r30/FAILURE_REVIEW.md; do not advance to dismount or export.

State: PROPOSED, mounting only. R28 resting shield fit and R26 sword angle remain
separate scoped approvals. This pass does not approve the complete action,
dismount, all shield variants, sprites, installation or game timing.

`DESIGN.md` records the immutable R28 C input and allowed cloth-only scope.
`FAILURE_REVIEW.md` distinguishes source contacts, interrupted/failed trials,
published Blender setup facts and local assumptions. Private binaries/cache/media
remain outside Git and inherit the paid-rider / CC BY-NC-SA-horse restrictions.

## Selected Method

Native detailed mantle, 1,425 points, 55 sewn neckline points and .40 panel
shaping. Original cape grid, 1,353 points, 41 sewn edge points and .30 panel
shaping; detailed cape reconstructed in moving triangle frames with 2 mm bounded
normal detail. Existing UV/material-coordinate attributes move with the garments.
No shader, texture, body pose, rig control, shield size/path or sword/lance edit.
Both garments retain the actual current R28 display thickness.

48 preroll frames, 24 native quality steps, 16 collision steps, low .05 contact
friction, .0015 m self distance. Actual equipped surface copies preserve their
polygons and half-frame moving vertex coordinates. One isolated steady +Y
headwind (horse faces -Y), strength 12, cloth response .06, noise zero. These
parameters are local assumptions, not calibrated real fabric properties.
Simulation order is mantle, then cape against the actual frozen moving mantle.
Raw native samples are retained separately from reconstructed display geometry.
Frozen render inputs have every Cloth/Collision modifier disabled.

## Replay

Use Blender 5.2 and fresh private output directories; supply paths rather than
embedding personal locations. Preserve the source and all private checkpoints.
For the recorded interrupted B setup, `cape.py` has exact setup/sample hash
defaults. For a fresh rebuild use the integrity-bound prepare receipt:

```powershell
& $Blender -b -t 2 --python-exit-code 1 --python art/hospitaller/mount_cloth_r29/build.py -- --scene $R28C --out $Prepared --prepare-cape
& $Blender -b -t 2 --python-exit-code 1 --python art/hospitaller/mount_cloth_r29/cape.py -- --setup "$Prepared/native_setup.blend" --mantle-samples "$Prepared/native_samples.npz" --prepare-receipt "$Prepared/prepare.json" --out $Selected
```

That first weak-support trial was rejected, not selected. To replay E from the
recorded immutable D checkpoint and remove the obsolete mantle before review:

```powershell
& $Blender -b -t 2 --python-exit-code 1 --python art/hospitaller/mount_cloth_r29/guided.py -- --scene $RecordedD --out $Guided
& $Blender -b -t 2 --python-exit-code 1 --python art/hospitaller/mount_cloth_r29/visibility.py -- --scene "$Guided/crusader_mount_cloth_r29.blend" --receipt "$Guided/build.json" --out $Selected
Copy-Item -LiteralPath "$Guided/native_samples.npz" -Destination "$Selected/native_samples.npz"
& $Blender -b -t 2 --python-exit-code 1 --python art/hospitaller/mount_cloth_r29/preflight.py -- --baseline $R28C --setup "$Guided/native_setup.blend" --out "$Selected/preflight.json"
& $Blender -b -t 2 --python-exit-code 1 --python art/hospitaller/mount_cloth_r29/audit.py -- --source $R28C --candidate "$Selected/crusader_mount_cloth_r29.blend" --samples "$Selected/native_samples.npz" --receipt "$Selected/build.json" --out "$Selected/audit.json"
& $Blender -b -t 2 --python-exit-code 1 --python art/hospitaller/mount_clearance_r27/assets.py -- --source $R28C --candidate "$Selected/crusader_mount_cloth_r29.blend" --out "$Selected/assets.json"
& $Blender -b -t 4 --python-exit-code 1 --python art/hospitaller/mount_clearance_r27/render.py -- --scene "$Selected/crusader_mount_cloth_r29.blend" --out "$Selected/review-raw" --step 3 --views front_left left back_left right --device CPU --samples 16
& $Python art/hospitaller/mount_clearance_r27/compose.py --raw "$Selected/review-raw" --out "$Selected/review" --palette $Palette --font $Font --revision R29
```

First render complaint-focused pickup/entry/end stills; only then the complete
four-angle animation. Reopen and measure original assets/actions/rest rig,
native half-frame poses, prop transforms, nonempty neckline selections,
actual collision copy correspondence, raw/display playback and surface contacts.
The preflight checks setup rejection, not animation quality. A successful native
bake or sampled crossing test is not a continuous-contact or author certificate.
Inspect every decoded review frame; record remaining contacts/folds explicitly.
The source 24 fps is review timing, not a verified native game carrier mapping.

## Measured Result

Selected F is visibility-filtered E; only the obsolete prototype mantle is
hidden. Original 196 meshes, 81 actions, 78-bone rest rig, all 287 half-frame
pose samples and prop transforms are unchanged. All 209 materials and 47 packed
images are preserved. Frozen garment playback matches its native/display data
within 1.775 micrometres; sewn neckline error is below .121 micrometres.
Actual equipped collision-copy correspondence was checked at frames 1, 95,
111 and 144; those checks do not certify continuous solver substeps.

The 61 sampled contact phases still include cloth-layer surface crossings.
Body contacts occur near the start and frame 64; mantle/helmet contacts recur
around the end of shield pickup (including frame 111). A successful bake is not
a clean-contact verdict. Raw final-12-frame RMS speeds are .314 / .384 m/s for
mantle/cape, including carrier motion, so no fully settled endpoint is claimed.
The review freezes frame 144 for one second, then resets to frame 1; the reset
is not dismounting. Author cloth review and subsequent cleanup remain open.
