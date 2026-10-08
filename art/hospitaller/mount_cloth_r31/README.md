# Mounting Cape R31

PROPOSED D, not approved. Author rejects R30 F: "From the moment he
starts getting up his cape is messed up". Preserve fb6bd9e0's R30 scene,
native samples and Downloads media. See FAILURE_REVIEW.md.

Scope: hanging cape during the complete mounting action. Protect the exact
R28 C rider/hands/equipment, R26 sword angle, horse, materials and original
finger poses. The R29 mantle remains unchanged and unapproved. No dismount,
sprite export, game launch, installation or public publication.

## Correction

Starting native collapse and the later climb collision failure were reproduced
separately. Cotton alone (A) and a sewn upper yoke alone (B) failed. Exact
collision-surface copies with contact-vector response instead of forced
collider-normal response remove the large lift collapse (C). D keeps that
change, retains self contact on the sewn cloth and hides collision-only copies.
The lower1107 points remain free;205 upper points sewn and41 soft transition.
Original pose, materials, equipment and wind are unchanged.

Fresh audits preserve242 meshes,106 actions,78 bones,287 half-frame poses,
209 materials and47 packed images. No live render physics; native/frozen
playback agrees within1.775 micrometres. All144 native frames measured.
This is not a collision-free certificate: residual native/detail pairs and
inherited mantle contacts are disclosed in changes.md and FAILURE_REVIEW.md.

## Reproduction

Exact scene/native hashes, failed diagnostics, selected setup, checks and
review media are bound in manifest.json. The heavy local source/bake/raw
artifacts are private and are not committed. Use fresh output directories.
No installed package or atlas is changed.

```powershell
& $Blender -b -t 2 --python-exit-code 1 --python art/hospitaller/mount_cloth_r31/build.py -- --scene $RejectedR30 --samples $RejectedNative --preset $InstalledCottonPreset --out $FreshPrivateOutput --exclude-sewn-contacts --sewn-yoke-rows 5 --contact-vector-response --collide-sewn-yoke-self
```

Use probe.py with --all-frames and focused actual contacts, then the existing
mount_cloth_r29/audit.py and mount_clearance_r27/assets.py saved-source checks.
Render the complete action with mount_clearance_r27/render.py; compose using
the native palette and compose.py. decode.py exposes every encoded GIF frame
for visual review; compare.py produces matched rear/side before-after phases.
record.py binds evidence only after a separate actual page-coverage record.
Numerical preservation, self-review and author acceptance are separate stages.
