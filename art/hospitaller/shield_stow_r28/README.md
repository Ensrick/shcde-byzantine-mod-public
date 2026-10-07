# Supported Shield Storage R28

State: PROPOSED correction of the R27 floating storage. Author review pending.
This is not whole mounting/dismounting, cloth-clearance or in-game approval.
Only the selected triangular kite look is fitted. R26's seated belt-angle
approval remains unchanged; no other action authority is promoted.

## What Changed

R27 tied the parked shield to a pickup forearm transform without checking horse
support. R28 seats the unchanged board plus its original back fittings against
the actual front-left horse/barding/saddle surfaces. The nearest sampled support
gap drops from 306.28 mm to 5.43 mm, and the top lowers from 2.3548 to 1.7500 m.
The fittings, not every point on the curved board, touch the horse.

The shield remains stationary through frame 101. A fitted left-hand upper-rim
approach begins after the original saddle support ends. The pickup then transfers
continuously to the original held assembly and original left arm by frame 111.
Only three left-arm rotations change in frames 84-110. The 134-vertex/20-face
original palm calibration, original fingers, native lengths/scales, whole-body
action, sword/scabbard, lance, materials and frozen garments remain protected.
This is kinematic contact authoring, not a simulated grasp or storage strap.

## Retained Failures And Checks

Private trial A recovered the original endpoint with a 57.84-degree half-frame
arm snap. B's linearly interpolated guide crossed its bend-circle axis and
flipped at frame 105, reaching 77.25 degrees. Neither is selected. After these
two failures the actual native bend plane was reinspected: C uses angular guide
interpolation about the current shoulder/wrist axis, anchored to the original
upper/lower-arm hinge, rather than passing a guide point through the axis.
C's largest pickup-window half-frame native rotation step is 20.40 degrees.
The original R27 window reaches 9.68 degrees. These are continuity diagnostics,
not clinical limits or proof that the movement looks natural.

Fresh C audit preserves 196 meshes including frozen keys, 65 original actions,
78 rest bones, 209 semantic materials and 47 packed images. Its 287 half-frame
pose samples retain protected bases within 6.3e-7, fingers within 1.2e-7,
sword world matrices within 6e-8, unchanged lance matrices and the held shield
endpoint within 1.2e-7. Stored stationarity and native connection gaps are zero.
The 144 integer board/body samples still report crossings in 22 pickup phases,
including unclassified hand contact and seven phases against the frozen mantle.
Complete contact clearance therefore remains unresolved, not a passing gate.

The first preservation audit hid animated reference props, leaving their world
matrices stale. Its failed diagnostics are retained. Corrected reference props
stay evaluated; explicit first/last movement checks refuse that invalid fixture.
Reports now save measured values before failing assertions. No candidate was
promoted from the invalid comparison.

`support_check.py` independently reopens the real baseline/candidate and also
injects a 0.20 m floating gap. It must reject both floating cases. `audit.py`
compares saved assets, original actions, frozen keys and native half-frame poses,
and reports integer board/body surface crossings without hiding intended hand
contact. `assets.py` from the protected R27 case separately compares semantic
materials and packed images. Actual detailed results and hashes are in the
manifest/private receipts, not inferred from a successful build.

Inherited clothing contacts/folds, early grey appearance, other two shield
storage fits, dismount adaptation and game timing are unresolved. No new cloth
bake, sprite export, install, game launch or desktop control occurs. Full-action
review uses the saved Cycles lighting/materials and native post-render team tint;
it does not replace the later sprite/game timing gate. See FAILURE_REVIEW.md.
Human mounting reference provenance and private-release restrictions remain
inherited from R21; installed UAL/KayKit sources have no Mount clip.

## Replay

Use Blender 5.2, the exact R27 E input, R24 L palm receipt, native palette and
fresh private output directories. Preserve both original inputs.

```powershell
& $Blender -b -t 2 --python-exit-code 1 --python art/hospitaller/shield_stow_r28/storage.py -- --scene $R27E --out $Storage
& $Blender -b -t 2 --python-exit-code 1 --python art/hospitaller/shield_stow_r28/pickup.py -- --scene "$Storage/crusader_shield_storage_r28.blend" --calibration $R24LPalmReceipt --out $Pickup
& $Blender -b -t 2 --python-exit-code 1 --python art/hospitaller/shield_stow_r28/audit.py -- --source $R27E --candidate "$Pickup/crusader_supported_shield_mount_r28.blend" --pickup "$Pickup/pickup.json" --out "$Pickup/audit.json"
& $Blender -b -t 2 --python-exit-code 1 --python art/hospitaller/shield_stow_r28/support_check.py -- --source $R27E --candidate "$Pickup/crusader_supported_shield_mount_r28.blend" --out "$Pickup/support-check.json"
& $Blender -b -t 2 --python-exit-code 1 --python art/hospitaller/mount_clearance_r27/assets.py -- --source $R27E --candidate "$Pickup/crusader_supported_shield_mount_r28.blend" --out "$Pickup/assets.json"
& $Blender -b -t 4 --python-exit-code 1 --python art/hospitaller/mount_clearance_r27/render.py -- --scene "$Pickup/crusader_supported_shield_mount_r28.blend" --out "$Pickup/review-raw" --step 3 --views front_left left back_left right --device CPU --samples 16
& $Python art/hospitaller/mount_clearance_r27/compose.py --raw "$Pickup/review-raw" --out "$Pickup/review" --palette $Palette --font $Font --revision R28
```
