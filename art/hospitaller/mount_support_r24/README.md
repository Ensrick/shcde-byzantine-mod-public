# Saddle Palms And Belt Sword R24

State: PROPOSED. Current mounting correction only, not finalized cloth or game
animation. The source is the R23 draft shown to the author, not the static R20
browser gallery. DESIGN.md records the source hash and latest correction.

## What Changed

The carrier was already parented to `Templar / mixamorig:Hips`. Its hip-relative
matrix stayed fixed through the source mounting action: it was not attached to
the horse. The incorrect orientation was a 90-degree roll around the sheath's
length. R24 rolls the complete carrier and its child blade/grip/guard/pommel
without moving the mouth or changing the blade axis. This is a rigid belt/hip
attachment; it does not claim newly modeled physical suspension straps.

R21 supplied wrist positions but no palm-facing saddle constraint. R24 identifies
actual open-palm faces in each 134-vertex hand region, calibrates their centroid
and plane in the native hand frame, and measures saddle contact patches on the
visible raised padding. The left palm starts on the reachable outer patch, then
slides 10 cm inward along the real surface during frames 24-42. Forearm roll and
hand orientation replace the knife-hand pose. The right hand releases the rear
support and moves to the front support;
neither hand keeps supporting the saddle during its later equipment pickup.

The fixed torso could not reach those actual supports with the native arm lengths.
A 22-degree extra forward lean is added during the ascent and recovers by frame
91. Native clavicle correction is bounded to 30 degrees. Hips, legs, original
local finger poses, source geometry, materials and all transfer-prop trajectories
remain protected. The complete
original seated rig pose returns before the shield/lance handoffs.

R23 frozen cloth folds are carried by the source-to-new chest matrix at each
frame. This preserves intrinsic folds at the integer samples, not identical
world-space cloth coordinates. New absolute keys use linear interpolation; no
live simulation is enabled. Original garment checkpoints stay in the scene.
Known source cloth/body/layer defects remain, and changed arm motion can affect
clearance. No new comprehensive cloth-contact or physics certificate is claimed.

## Verification And Lessons

The saved-scene audit hashes every old mesh, action, packed image and rest bone,
then samples 287 half-frame poses for fixed-length chain connections, scale,
protected poses, original fingers, belt attachment and pickup recovery. It checks
the palm centroid/normal throughout full support windows and actual weighted
palm-face centroids/normals at selected integer phases. These do not prove full
finger/saddle contact, clinical ROM or dynamic balance. Exact measurements live
in manifest.json. Source collision copies are retained disabled checkpoints, not
validated moving colliders for this revised motion.

Retained L preserves 194 source meshes, 45 actions, 47 packed images and 78 rest
bones. At 287 half-frame phases the chain connection error is zero, protected
hip/leg and local finger pose differences are zero, recovery differs by at most
4.8e-7 in the matrix entries, and hip-relative sword attachment differs by at
most 9.3e-7. The blade-axis change is zero. Actual weighted palm-face samples
have maximum centroid error 0.512 mm left / 0.402 mm right and plane differences
0.243 / 0.109 degrees. Full-support half-frame long-axis maxima are 67.07 / 33.91
degrees; these are limited geometric diagnostics, not a full anatomy certificate.

Trials A/B failed reach when using the lower outboard saddle edge. C/D tested
raised contacts and bounded clavicles but still failed with the fixed/insufficient
torso contribution. Failures stopped before accepting stretched limbs. E completed
the motion, but its saved file dropped the original inactive rig action: Blender
had no remaining user for it. F explicitly gives the source action a fake user;
the reopened preservation audit remains strict. All failed private trials remain.

F initially oriented the palm from the original elbow. Its target-facing palm
passed a plane check while the revised elbow made the left wrist over-bend: the
forearm-to-palm long-axis diagnostic reached 106.7 degrees. G's fixed-point
refitting oscillated and made that diagnostic worse (110.2 degrees), so its full
render was stopped. H/I searched palm rotation and bounded elbow guides but
rejected the outer contact's remaining 76.2-degree bend. J/K tested the flatter
inboard contact from the beginning, which was unreachable during the approach.
L retains the reachable first contact, then slides inward as the body rises.
It searches the free palm rotation and elbow-guide alternatives, refits the native
chain for each candidate and measures the solved result. Full integer support
phases keep that long-axis angle below 70 degrees (left maximum 67.1, right 33.9).
This is a limited support diagnostic, not a calibrated clinical wrist/deviation model.
A contact-plane measurement alone is not an anatomical approval.

An early audit hid the sheath carrier to speed evaluation. Blender then left its
world matrix stale while the hip moved, falsely suggesting a loose attachment.
The corrected audit keeps that carrier visible and evaluates its actual parent
transform. It does not waive the attachment or blade-axis thresholds.

Full production Cycles/native-palette GIFs show all four views, including pickup
and seated recovery. Separate before/after close-ups hide cloth and transfer
shields only to expose palms and the belt sword; they cannot approve the outfit.
Both encoded GIFs must be decoded and inspected, not judged from their first frame.
The author has not reviewed L. There is no dismount pass, sprite export or install.

## Replay

Supply Blender 5.2, bundled Python, the exact R23 source, a fresh output directory,
native palette JSON and font. Keep one GPU renderer active at a time.

```powershell
& $Blender -b --python-exit-code 1 --python art/hospitaller/mount_support_r24/build.py -- --source $R23 --out $Out --align-support-wrist --support-front-x 0.08
& $Blender -b --python-exit-code 1 --python art/hospitaller/mount_support_r24/audit.py -- --source $R23 --candidate "$Out/crusader_mount_support_r24.blend" --build "$Out/build.json" --out "$Out/audit.json"
& $Blender -b --python-exit-code 1 --python art/hospitaller/mount_dismount_r21/render.py -- --scene "$Out/crusader_mount_support_r24.blend" --out "$Out/review_raw" --step 2 --views front_left left back_left right
& $Python art/hospitaller/mount_support_r24/compose.py --raw "$Out/review_raw" --out "$Out/review" --palette $Palette --font $Font --before $R23ReviewRaw
& $Python art/hospitaller/mount_support_r24/inspect_media.py --review "$Out/review" --out "$Out/inspection" --font $Font
& $Blender -b --python-exit-code 1 --python art/hospitaller/mount_support_r24/render_detail.py -- --scene "$Out/crusader_mount_support_r24.blend" --out "$Out/detail_raw"
& $Python art/hospitaller/mount_support_r24/compose_detail.py --before $R23Detail --after "$Out/detail_raw" --out "$Out/detail_review" --palette $Palette --font $Font
& $Python art/hospitaller/mount_support_r24/record.py --out $Out --source $R23 --palette $Palette --download-folder Crusader_Mount_R24_Updated
```

The original WSU mounted-transfer reference and existing paid-model/horse licences
remain inherited. No donor or new asset was acquired. In particular the horse's
object name containing CC0 is not its licence; CC BY-NC-SA still restricts release.
