# R102: current walking actor with packaged shields

This isolated study mounts the sixteen gear-only R100 shields on the exact
approved R92 scale-armored mace walk. It keeps the corrected R81 shield arm,
original fists, rider/horse motion, current armor/helmet and existing native
cape/plume/horse-armor dynamics. The original native file and libraries remain
read-only. No new pose, cloth solve, coat pool, atlas, runtime or installation.

R92 shown walk approval remains limited to its original darker-Black horse,
mace and white-floral small-round shield. These additional combinations need
author review; this package does not extend that approval.

`checks.json` measures all sixteen shields against all 34 visible actor,
horse, equipment and cloth surfaces at 257 integer/half phases of the complete
128-frame walk. The original visible round shield supplies a separate baseline.
There are 4,112 appearance samples and 10,023 individual shield-surface samples.
No sampled narrow-phase triangle crossings were found in either baseline or
packaged variants. All actor surface/topology signatures, both rig poses and
the carrier/mace/lance matrices match the untouched source exactly. The source-
calibrated left elbow hinge remains above 0.99999989; the maximum absolute
forearm-carrier matrix-entry difference is 3.576e-7 (matrix entries mix rotation
and translation units). Packaged shields' maximum world-coordinate difference
from the current scene's hidden counterparts is 0.252 micrometres.

This is sampled surface evidence. It cannot certify continuous collision,
containment, physical strap tension or a positive palm/handle grasp. No arm or
shield was moved to erase contacts. Separate saved-native checks and visual
review are recorded in `saved_verification.json` and `self_review.json`.

Motion previews use one steel finish. White-chevron teardrop and white-floral
small round represent the two shape families in three fixed cameras over the
entire 3.2-second source loop. Sampling native frames 0,4,...124 gives 32 frames
at 10 fps; it does not shorten the source or accelerate its 128-frame cloth
loop. All sixteen styles also have native current-actor quarter/rear stills,
plus two phases of close front/side/rear arm views for both representative
shapes. The 236 actual native images are read back by hash and placed in twelve
review sheets. Both GIFs are decoded and timed at 3,200 ms.
Small MP4 copies retain all 32 frames and the same duration; their decoder logs
and hashes are in `media_receipt.json` (about 1.25 MB each).

Native Cycles uses the sprite-config key/fill/world, 16 samples, fixed framing
and original source/library shaders. No image generation or bitmap repaint.
Source shader team depth is retained; the R96 neutral-mask depth calibration
and R101 mask adapter are separate preparations. This study does not silently
recolor the original shield materials. No live rig hierarchy is turned: cameras
move around the unturned native scene. Sprite-facing exports must continue to
use R96 evaluated-mesh snapshots.

Reproduce into a fresh owned review folder, preserving prior logs/files:

```powershell
& art/cataphract/review/current_shield_walk_r102/run.ps1 -Script inventory.py -Tag inventory
& art/cataphract/review/current_shield_walk_r102/run.ps1 -Script check.py -Tag check -TimeoutSec 1200
& art/cataphract/review/current_shield_walk_r102/run.ps1 -Script render.py -Tag render -TimeoutSec 1200
& art/cataphract/review/current_shield_walk_r102/run.ps1 -Script verify_saved.py -Tag saved -TimeoutSec 1200
py -3 art/cataphract/review/current_shield_walk_r102/finish.py
py -3 art/cataphract/review/current_shield_walk_r102/media.py
```

The runner refuses existing logs and duplicate owned jobs; image/native writers
refuse overwriting outputs. Current authority is the exact R96 manifest's R92
walk, not the obsolete early workbench `cataphract_unresolved` route or an old
R77 rider. R100 imports gear only. `recipe_manifest.json` pins review inputs;
`backup_manifest.json` preserves exact original and isolated native files with
complete ZIP entry readback, plus a verified reference to the R100 libraries'
separate backup. Use that native archive for exact-byte reconstruction; Git's
text filters can normalize recipe line endings.
The small metadata supplement corrects that matrix/coordinate unit distinction;
native sources, geometry, images and measurements are identical to the main ZIP.

Pending: author review of additional current-actor combinations, positive grip
and all other actions/weapon/outfit coverage, native gait/secondary-motion seam
routing (R98), current idle fitting/physics decisions (R97), all-facing masks,
complete variants/atlas assignment and author game acceptance. No separate
triangular shape is invented from legacy hidden geometry.
