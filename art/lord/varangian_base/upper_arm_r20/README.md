# Lord upper arms R20 — author-reported geometry loss

2026-10-10. Author: **"His biceps are missing"**, reviewing R19 armed walk.
OPEN appearance defect; original motion/grip and earlier scoped approvals
remain protected. No installation exists. Do not change historical proposed
receipts into approvals or use unchanged geometry as evidence of completeness.

Failed baseline commit796a82b72f, actual scene
`C:/CodexArtBackups/lord-varangian/walk_cloak_r19/replay_v1/Lord_Armed_Walk_R19_REVIEW.blend`,
SHA c4081bdd9ce03fe1bbb6f45e558018757c49a2e9b32d2ec6aa42849a6492be60.
Original full movies and source retained. Read-only baseline views/inventory
are in `C:/CodexArtBackups/lord-varangian/upper_arm_r20/baseline_v1`.

## Findings and narrow correction

- **Observed/reproduced, high confidence:** gaps between shoulder padding and
  forearm armour in exact saved baseline front/quarter views. This is not new
  animation motion, a desktop cache or missing image-file load.
- **Inherited visibility, high confidence:** `Male_Peasant_Arms` retains its
  original upper-arm vertices, but `Varangian_Armour_Shown_Only` masks surfaces
  formerly covered by the donor armour. `Varangian_Armour_Torso` also has the
  later `Lord_R15_Covered_Chest_Padding` mask. Preservation tests matched this
  incomplete model; they did not establish continuous anatomical coverage.
- Padding-only V1 restores136 excluded vertices from523 original padded
  upper-arm faces, preserving the plate/skirt hide node. Insufficient alone.
- V2 tried original *tunic* sleeves; this is a retained diagnostic, not the
  selected source. It does not supply the missing underlying biceps.
- V3 starts from V1, restores the original *arm* faces under those short sleeves
  and gives only those surfaces the existing `Varangian_Padded_Team` material.
  Selected921 arm faces/592 vertices. Original raw geometry, UVs, deform weights,
  original keep groups, hands/fingers, rig, full walk, mace and native cape remain
  intact. New additive keep groups leave the original masks recoverable. No
  changes from V2 are included. Not new joint posing, stretching or fabricated
  arm geometry; original human-authored Quaternius surfaces remain the reference.

## Acceptance and checks

1. Both original biceps remain visible beneath the short padded sleeves.
2. Restored surfaces keep original skinning and original joint/fist motion.
3. Hands, weapon/grip, cape, helmet, torso armour, legs and material graphs stay
   unchanged. Only selected arm-face slot assignments and additive keep-mask
   membership may change; the original padded shader is reused.
4. Reopen both sources and compare121 native walking poses. Trace actual
   original face IDs through the Mask/skin/node pipeline: old baseline must
   fail missing-face coverage, candidate must retain every selected donor face.
   Compare raw topology/positions/deform weights/UVs and all action keys; exact
   cape/mace at121 times and other actual visible surfaces at13 times.
5. Check restored arm/padding against the unchanged thick cape through all121
   times. Report contacts; do not silently replace the approved cape or hide a
   failed collider check by removing the new arms.
6. Review complete two-angle walk and front/quarter/rear upper-body views.
   Author verdict remains required; no sprite export or game install.

All sources/failures remain under the new external R20 folder. Initial inspect
import failed before any edits because its module path missed the Lord helpers;
exact failed recipe/log/error are retained in `import_failure`. A shell quoting
failure prevented the first V3 recipe copy; no output/candidate was produced,
and its runner log remains distinct. The corrected copy/retry uses a separate tag.

## Process hardening

Matching a prior model or keeping vertex counts stable cannot prove a requested
body part exists. Before a motion proposal, identify nonempty original donor
faces for each exposed limb region and check their *evaluated visibility*, not
only raw vertices/weights. For fixed clothing removals, preserve named original
keep groups and make any repair additive/reversible. Chest trimming must not
erase mixed sleeve/armhole faces simply because they lie inside the chest's
world-space bounds in one pose. Use the actual limb weights and inspect both
sides through the complete action; face-presence tests do not certify universal
anatomy, correct cloth fit, or a natural silhouette.

## Headless reproduction

Use `art/lord/animation_review/run_review.ps1`, unique `-Tag`, and new external
output folders in `-Mode`. `inspect.py` on R19 reproduces the missing surfaces.
`restore.py` on R19 ->V1 padding restore; `restore_arms_v3.py` on V1 ->selected
arm coverage candidate. `audit.py` on selected saved scene checks against R19.
`render_motion.py` ->31 samples/view at15fps over the unchanged two-second walk;
this lower review sampling rate is declared and not a motion-smoothness claim.
Bundled Python `package.py OUTPUT_FOLDER` copies exact renders/GIFs to
`C:/Users/danjo/Downloads/Lord_Upperarms_R20` for author model review.
The recipes pin this case's protected external paths and hashes; other units
require their own source selection. No game/runtime/desktop changes.

## Reopened results

The same121-time production face-ID audit fails on the old baseline:0/921
selected original upper-arm faces visible,283/523 padded faces visible. The
selected saved V3 retains921/921 and523/523 at every sampled time. Restored
arms and padding have0 cape triangle intersections throughout these samples.
Whole original bone matrices error0;186 saved action records preserved; raw
positions/topology/UVs/deform weights unchanged; exact cape and mace surfaces
at121 times and every other visible surface at13 distributed times unchanged.
This proves sampled recovery/preservation, not author aesthetic acceptance or
whole-Lord completion. The original R19 native wrap/covered helmet/self-contact
limits remain unchanged; other action files have not yet received this correction.
