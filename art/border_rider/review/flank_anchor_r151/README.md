# R151: raised carry with horse-right lower anchor

Author correction, 2026-10-10: R150 is too low and its lower end sweeps
sideways. Lower end must remain on the horse's anatomical RIGHT flank; the
upper end can shift between rear shoulders as necessary, chiefly on a right
turn to shoot. Preserve full canonical lance, rider/horse animation, original
hands, materials, shield, bow and cloth. Source review only, not installed.

Anatomical right is -X in the protected R147 reference. Lower anchor must
follow the measured horse/saddle frame rather than the rider's torso. Native
source clock must also drive the fitted props, including the loop wrap.

R150 source trials and receipts are immutable FAILED source-review evidence;
no sprite or runtime install occurred. The new trial rebuilds from R147.

The proposed A sources are complete forward and rear standing shots. The butt
is raised to 1m and held at (-0.40, 0.65, 1.00) in the measured saddle reference,
beside the right hind flank. The full 2.76m lance stays rigid. Its upper leather
support slides on the rear shoulder garment rather than dragging the butt
around with the torso. Rest tilt is about 34 degrees; height/contact and the
naturalness of the carry are for the author to judge in the previews.

Reopened native checks cover all 481 quarter-frame samples per shot. Actual
R150 fails the new height/right-flank regression; both new sources pass the
sampled shaft-clearance, fixed lower-anchor and rigid-geometry checks. Original
209 mesh/UV/key datasets, hosts, 80 materials/texture bytes, 35 actions and nine
evaluated original-body poses per source are preserved. Native 4s loops show
three fixed cameras; all 60 decoded frames of each view were inspected.

`review_manifest.json` binds scenes, audit, media and source-only state.
`backup_receipt.json` records verified independent source copies. This remains
PROPOSED, not author-approved or installed. Six other stationary directions,
all riding shots, independent horse/upper clocks and export/game coverage remain
open. No actor pose, finger, horse, bow, shield or cloth changes were made.

Reproduction uses protected R147 scene hashes and the R144 canonical lance /
R146 torso-reference caches. Run `inspect.py`, `search_c.py` (use a 420s runner
limit), `choose_c.py`, `build.py`, `validate.py`, `render.py`, `compose.py` and
`finish.py` in a new isolated output folder. Original failed trial files are
refused or retained; do not overwrite them. The local hidden headless runner is
`../rested_carry_r149/run_local.ps1`. Wait for its actual exit before dependent
steps. Search A/B are retained unsuccessful probes; C's original 300s timeout
was resumed only for the missing rear record, preserving the completed forward
row. `build_resume.py` added rear without rebuilding forward. Final validation
reuses the exact completed forward audit by source SHA and reopens rear anew.
