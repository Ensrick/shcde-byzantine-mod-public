# Lord left shoulder R24

Author report 2026-10-10: "There's some strange clipping on the left shoulder".
R23's proposed carry motion is retained; its shoulder appearance is rejected.
This correction is a separate, headless 3D review, not sprite export or installation.

## Frozen failure

Commit `81cdc6b020`; saved scene
`C:/CodexArtBackups/lord-varangian/compact_walk_r23/candidate_v4/Lord_Compact_Carry_Walk_R23.blend`.
SHA256 `2c9563a8f0f5feae3830516c7693c1b439a5099dd18ecedea16167dc458c8882`.
Original receipts, renders and logs remain immutable. Nothing was installed, so
there is no new game log or installed binary relevant to this 3D failure.

## Reproduction and correction

At actual walking frame257, isolate the cape, chest armor and donor upper sleeve.
Character left is +X, forward is -Y. Five real closeups and a surface inventory
are in the external `shoulder_r24/diagnosis_v1` archive. The brown original
Quaternius jacket sleeve intersects the red Varangian donor sleeve. Removing
only the brown sleeve leaves the red donor sleeve crossing the gold chest plates.
This is directly visible in trial A; a cape-only adjustment would not fix it.

Trial B uses the original jacket's upper sleeve instead of the duplicate donor
upper sleeve. Hide585 previously visible padded donor faces through its existing
`lord_hidden` face attribute; assign the existing `Varangian_Padded_Team` shader
to1630 original shoulder/upper-sleeve faces. The selection includes weighted
clavicle shoulder transitions, so those keep the same cloth color at the seam.
It applies symmetrically to avoid leaving the same overlapping layers on the
other arm. Original sleeves, restored R21 elbows/forearms, fists and skinning
remain geometrically unchanged. No live Boolean, new anatomy, joint adjustment,
UV change, weight edit or material parameter change is involved.

Both meshes are copied before edits: their older shared datablocks and historical
colliders must not change. Trial A and its failure stay archived. This is a
specific local layer correction, not a universal solution to garment collisions.

| Requirement | Check and review |
| --- | --- |
| No visible shoulder interpenetration | Actual front, left quarter, side and rear closeups; complete quarter/side walking renders |
| Preserve compact carry and full-body walk | All bones, actions, constraints/rest and weapon compared with R23 at241 half-native samples |
| Keep continuous original arm/elbow/fists | Original raw geometry/weights/UV and evaluated arm surface hashes match R23 exactly |
| Preserve unrelated look and cloth | All other mesh/material assignments protected; native cape replay compared exactly |
| Retain remaining cloth defects honestly |121-frame cape contact inventory; this is not full garment clearance or author approval |

## Repeatable recipes

Use `art/lord/animation_review/run_review.ps1` with fresh external outputs:

- `diagnose.py`: frozen failed closeups with individual layers hidden in memory.
- `mesh_inventory.py`: named visible surfaces and per-face skin weights/materials.
- `fit_layers.py`: two independent stable layer candidates, both frozen/hash-pinned.
- `audit.py`: reopen candidate/source and compare complete equipped walking cycle.
- `layer_regression.py`: reproduce actual duplicate left-sleeve crossings on R23,
 then test the saved candidate at every121 native walking frame.
- `render.py`: saved candidate stills, or complete30fps quarter/side loops.
- `package.py`: actual rendered pixels, GIFs/all-frame sheets and review receipt.
- `prepare_commit.py`: only owned records and exact Lord ledger rows.

External root: `C:/CodexArtBackups/lord-varangian/shoulder_r24`.
Fresh candidate: `layers_v1/B_native_continuous_sleeves.blend`.
Review: `C:/Users/danjo/Downloads/Lord_Left_Shoulder_R24`.
Author review pending; all other Lord actions and game integration remain open.

The expanded cape inventory also includes the original jacket, which the R23
cape inventory omitted:611 maximum triangle contacts. Its raw geometry, weights,
all bone poses and cape replay are unchanged, so it is not a new geometric cape
fix. Bracer/background contacts still peak at97. Donor sleeve/cape contacts are
now0. These remaining crossings require separate assessment; no whole garment
clearance is claimed by the duplicate shoulder layer regression.
