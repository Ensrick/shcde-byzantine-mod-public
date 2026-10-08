# R61 rejected: lance not diagonal across the back

Author: "That's a bad spot for the lance, diagonally, on the back under the shield".
**Failed native 3D review**, not a live game report. R61 source is commit 5ddbc0d2;
original scene, receipts, media and verified Downloads archive remain unchanged.
Nothing was installed. R60 bow-case approval and R58 motion approval remain valid.

Observed cause: R61 removed the donor lance's outward component. Almost all its
old tilt was outward, so the resulting shaft was only 3.34 degrees from the spine.
Its guard checked fixed attachment/visibility but did not require a diagonal.
Additionally, the fitted plane used projected global back instead of the actual
shield normal; that did not fully express "under the shield" as it turns.

R62 changes only rigid lance mounting. Use verified shield-local X/right,
Z/up and -Y/out axes. Tilt 45 degrees in that plane through the shield center,
9 mm under its inward surface. Do not use outward offset, shorten/warp the weapon,
edit joints, shift the shield, or change the approved case/horse/body/motion.
Keep lance/sabre conditional visibility; Border Rider unchanged.

Regression: audit real evaluated mounts against shield axes. Require 35–55 degrees
from shield up and negligible normal component. Run it on the actual saved R61
scene first (RED), then R62 (GREEN); numerical pass still needs visual review.
Review a fast native multi-angle proof and then complete standing/riding actions.
Disclose actual contacts rather than imposing a collision-free floating mount.
All source approvals and runtime work remain separate; no export/deployment.

Reviewer: Codex self-audit, no independent reviewer. R62 placement acceptance
remains pending until the author's verdict. Full-unit work item stays open.

Setup note: first quick preview stopped at import before any edit; wrong ancestor
path for `art/tools`. Resolve the existing `gear_kit.py` and assert it exists.
First failed log remains at `codex_mameluke_r62_diagonal_first.log`; retry has
a separate tag. No model or receipt was overwritten by the failed setup.

## Native matrix guard stop and bounded reproduction

The first complete R62 motion run stopped at stationary forward phase 39 with
`Carry is drifting`; it was not installed. The failed adapter/inputs are retained
as `review_failed_matrix_guard.py` and `failed_recipe_inputs.json`. Its original
`codex_mameluke_r62_diagonal_motion` log remains unchanged.

`diagnose_precision.py` replayed that exact production adapter at all 208 intended
pose samples without motion renders. Four samples fail the inherited unitless
2e-6 relative-matrix coefficient guard: standing/riding forward phases 39 and 72.
The largest coefficient error is 4.0531e-6. Recorded world landmarks move at most
0.01842 mm from the requested matrix. Actual-object replay of all recorded matrices
in `probe_rotation_storage.py` reproduces the discrepancy with both XYZ and
quaternion storage (0.01843 / 0.01764 mm maximum mesh-vertex error). Changing the
object's rotation mode is therefore not a correction; the source mode is retained.
At the worst recorded sample the expected basis Gram matrix has an off-diagonal
term of -8.7363e-6 (tiny residual shear), while the actual stored TRS basis has
approximately orthogonal axes (-1.4724e-8). Native TRS decomposition projects the
slightly sheared expected matrix onto an object transform; the old inverse-matrix
coefficient test also amplifies that tiny difference. This is a reproducible
representation limit, not evidence that the pole is visibly moving off its mount.

The corrected guard measures **all original lance/shield mesh vertices in world
meters**, allowing at most 0.05 mm fitting precision. This is a stated physical
limit rather than an arbitrary increase to an inverse-matrix coefficient.
The diagonal/plane guard and strict loadout-only visibility tests remain separate.
Inject an actual 1 mm translation and a 1-degree rotation: both must fail this
guard before the motion run proceeds. On an unexpected failure, persist one
bounded pose/object/error record and stop; progress logs are limited to 32-sample
intervals. The lance fit, meshes, original motion and source rotation mode are
unchanged by this diagnostic correction. Full native rerun and author verdict
remain required; these numerical observations are not visual acceptance.

Final native rerun: 208/208 finite attachment/loadout/diagonal checks, 160 frames,
91 protected source hashes unchanged. Physical maximum 0.0184292 mm. Both deliberate
drifts rejected. Codex self-review inspected all 40 phases of each side/back
forward loop, multi-angle proof and loadout comparison; no independent reviewer.
Other shooting aims were sampled numerically, not newly rendered as full loops.
Horse/armor/barding intersections remain recorded in the receipt and README;
no continuous clearance or universal small-contact claim. New author verdict
pending, no export or installation, whole-unit work item remains open.
