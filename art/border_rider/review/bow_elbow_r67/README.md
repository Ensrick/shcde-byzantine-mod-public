# Border Rider R67 — early shooting elbow clearance

Author correction, 2026-10-03: “When he initially draws the bow, his bow arm
elbow ends up clipping into his body.” This is a separate review over R66.
The author accepted the shown stationary loop on 2026-10-03: “Good!”
Acceptance covers this one relative-aim cycle. No sprite export, installation
or game launch. The frozen render receipt's pending author-review field records
its pre-approval generation state; this note and `CURRENT_ART.json` record the
subsequent verdict without changing the hashed render evidence.

## Scope and preservation

Correct the connected elbow paths during retrieval/early draw and their matching
return to rest. Both arms are inspected: the largest rejected penetration is the
right, arrow-retrieval arm. The left elbow receives a small clearance adjustment.
Preserve the left hand's complete matrix, both real palm targets, bow/nock/arrow
placement, R65 bow recipe, R64 arrowhead, source fist/finger geometry and local
digit poses, other body/horse poses, mesh/UV/material source data and timing.
The right fist may rotate rigidly to relax wrist bend; fingers are not edited.
The full 39-entry native playback table still takes 1.95 seconds.

Inputs are resolved separately from appearance through `CURRENT_ART.json` and
R66's frozen action receipt. Exact dependencies and source hashes are recorded
in `review_receipt.json`. The original action is procedural, not a human motion
donor. The Quaternius source supplies the humanoid rig and original hands. Private
warrior/bow source provenance remains in R66's README and dependency builders;
private source models/textures are not included in this review commit.

Human reference remains the inspected [World Archery Level 2 manual](https://extranet.worldarchery.sport/documents/index.php/Coaches/Accreditation/Coaching_Levels/Coaching_Manual_Level2.pdf),
PDF pages 203–204, Recurve Bow Shooting Form 16–17. It informs coherent draw and
recovery; it is a modern unmounted reference, not a mounted animation donor or
historical proof. UAL library discovery found no Bow/Ranged-name match. R66 is
a preservation checkpoint, not evidence that its elbow paths were correct.

## Correction and rejected trials

The old bracer-only check missed the visible sleeve/elbow penetration. The new
audit selects actual weighted elbow surface triangles on the displayed outfit,
separately for each arm, against the padded torso. It requires nonempty regions
and repeats the rejected R66 clip as a negative regression before every review.
Shoulder attachment triangles are excluded explicitly; this is an elbow check,
not certification of the entire arm/shoulder skin.

A fixed forward elbow guide cleared the body but distorted the shoulder sleeve
and forced roughly 61–64 degrees of physical wrist bend. It was rejected. A
constant rearward guide then failed during nocking. The final path keeps the
retrieval elbow beside/behind the torso, moves it smoothly forward for nocking,
and fades out before full draw. The source-calibrated two-bone fit maintains
connected, fixed-length limbs. A rigid whole-fist rotation and complete arm refit
retain the palm target while relaxing the right wrist to the local 28-degree
control threshold. That threshold is not a clinical anatomical certification.
The matching return guide begins easing in before the final four phases, avoiding
a concentrated elbow-plane turn at the end of recovery.

A nearest-triangle normal also incorrectly classified phase 25's elbow as
inside the torso: its nearest point lies at an open, concave neck rim, about
20 cm away. The fixed-camera image shows the elbow outside. Rather than ignore
that frame, the audit now builds a temporary closed convex envelope of the
actual posed padded torso. The 50 mm elbow-center margin is measured against
its outward support planes. This supplements actual surface intersection tests
conservatively and does not change source geometry. Raw nearest-face signed
distance is retained in the receipt as diagnostic history, not the pass gate.

Historical exploratory probes/scans and failed receipts are ignored. They used
earlier guides/selection masks and are not the current result. Use only the final
`review_receipt.json` plus its matching `media_receipt.json` for this review.

## Review coverage

The final renderer samples all 32 native phases, including early reach, nocking,
draw, release and recovery, with production materials. Five fixed cameras are
front, left, left rear, right and game angle; two additional before/after phases
have three matching cameras. The resulting 166 PNGs are native Blender renders.
GIFs replay those native samples at original timing, without raster inbetweens.

The final receipt checks actual elbow/torso triangle crossings, a conservative
50 mm elbow-center envelope, shield vs bow/string/arrow/upper garment/horse,
non-arm pose preservation, original fists, six protected geometry fingerprints
and node-material signatures. It records wrist bend, joint steps, palm errors,
source-calibrated hinge measurements and full arm basis matrices. Read the
receipt's `checks_pass`; a numerical pass alone does not establish good motion.

Final measured result (`verification_metrics.json`):

- Zero elbow/torso and shield contact pairs across all 32 phases. The rejected
  R66 checkpoints reproduce 13 right elbow/torso pairs at phase 4 and 73 at phase 8.
- Minimum margin beyond the 50 mm elbow envelope is 62.7 mm left and 20.3 mm right.
- Maximum physical wrist bend is 29.7 degrees left and 26.2 right. These are
  local geometric measurements, not clinical range-of-motion certification.
- Maximum right upper/lower-arm step is 40.2/39.9 degrees. Starting the return
  earlier reduces the first trial's concentrated 52.8/54.2-degree recovery turn.
- Actual palm error is below 1.81 micrometres; original fist replay error below
  2.98 micrometres; left hand matrix error below 0.72 microunits; non-arm pose
  matrices unchanged. The first/last arm-basis difference is below 2.64 microunits.
  Protected source geometry and node-material signatures are unchanged.

All five complete phase sheets were inspected, with close native frames at
retrieval, nocking and recovery. The region and source-hash checks pass. Visual
acceptance of the shown stationary loop was received on 2026-10-03: “Good!”

Remaining work: independent relative aim headings and moving
shooting; transition into this corrected rest from other actions; mantle motion;
sprite bake and installation. Five cameras of one stationary aim are not the
full 8×8 aim bank. Sampled elbow tests are not continuous full-body collision.

## Reproduce

From the repository root, headlessly:

```powershell
& art/varangian/gear/run_blender.ps1 `
  -Blend art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend `
  -Script art/border_rider/candidates/shared_mount/render_bow_elbow_r67.py `
  -Tag br_r67_review -TimeoutSec 1800
```

Then run `compose_bow_elbow_r67.py` with the bundled Python/Pillow runtime. It
requires a passing receipt and verifies every native frame hash before composing.
`verify_bow_elbow_r67.py` checks source/frame/media hashes, nonempty regions,
negative benchmarks and preservation results, then writes the metric summary.
`check_bow_elbow_r67.py` is a faster native-only diagnostic; it does not replace
the complete render. `audit_body_normal_r67.py` reproduces the open-neck sign
problem without editing the model. Later integration uses `bow_elbow_r67.setup()`
and `apply(state, phase_index, approved_R63_rows)`, not isolated hand matrices.

Review media: `front_right.gif`, `game.gif`, `left.gif`, `left_rear.gif`,
`elbow_comparison.jpg` and five full-cycle phase sheets.
