# Sentinel R53 horizontal axe swing: 3D-APPROVED 2026-10-05

Author: "Excellent! I like it. That should cover melee then." Receipt: [approval.json](approval.json).

Author, 2026-10-05: "now a horizontal swing, we have done this too for the vanguard".
This is the Sentinel's second melee attack (the Archer carrier has primary and
alternate melee blocks); R51's overhead chop is the first (3D-approved).

## What it is

The Vanguard's horizontal cut `Vanguard_Longer_Accelerating_Cut_R69` (scene
`art/reference_workflow/cases/vanguard-passing-cut-r69/candidate_v2.blend`, SHA-256
a097e22a...; DESIGN.md: "Preserve the accepted R69 model and attack work"), on the
Sentinel with the same method as R51:

- **Transfer.** R69's rig adds five right-arm guard controls that drive the arm through
  constraints, so `extract.py` rebuilds each standard bone's local pose from the
  evaluated matrices (rebuild error 8e-7 m) at 65 even times over frames 1-67 (2.2 s:
  wind-up, accelerating cut, follow-through, recovery, passing step). The 65 deforming
  bones match the Sentinel's rest within 6e-8 m.
- **Axe.** The author's smaller axe (75%, `belt_axe_r52/axe_scale.py`), rolled -55 deg so
  the bit leads the cut (peak bit speed 12.7 m/s; within 10 deg of the motion across the
  haft at keys 24-28, the middle of the cut, and 18-29 deg at its ends, keys 22-23 and 29).
  R69's sword line in the hand equals the axe socket.
- **Shield, fists, floor.** Round shield where R69's kite faces (same forearm relation as
  R53), the stored original fists, one constant 5.6 mm body lift (lowest sole 1.0-2.6 mm).
- **Right arm eased off the cuirass**, as in R51: abduction up to 4.7 deg plus a 32 deg
  elbow swing out, hand kept in its world orientation. Plain transfer kept as
  `fitted_transfer.json`.

## Checks

| Check | Result |
|---|---|
| Fitted keys, plain transfer | 11-1,044 arm/body pairs; arm into the hip quiver at keys 9-17 |
| Fitted keys, eased arm (`corr_contacts.json`) | 0-56 arm/body pairs; axe, shield and quiver 0 |
| Native build | new action added to the R48 checkpoint, 192 earlier actions preserved |
| Fresh reopen, 65 keys | pose 7.7e-7, fingers 1.1e-6, scale/length exact, loop 8.3e-7 |
| Largest key step | **33.1 deg** (right forearm, key 29), over the 25 deg locomotion heuristic in `locomotion_r40/native.py`; R69 itself has 32.0 deg at the same key, so it is the accepted cut's speed, not a transfer defect |
| Saved action, 129 samples | `audit.json` |
| Right wrist bend | up to 49 deg (R69's own wrist bend at the cut) |

Not done: sprite mapping, export, install, game test.

## Media (D:/CodexArtReviews/sentinel_axe_sweep_r53/)

`sentinel_axe_sweep_r53.gif` (front + right), per-view GIFs (front, right, left, rear,
quarter, game), `sentinel_vs_vanguard_r53.gif`, decoded sheets in `out/`.

## Reproduce (headless)

```
blender -b -t 2 <R69 candidate_v2.blend> --python-exit-code 1 --python extract.py
blender -b -t 2 --python-exit-code 1 --python r53.py -- fit
blender -b -t 2 --python-exit-code 1 --python r53.py -- check
blender -b -t 2 --python-exit-code 1 --python r53.py -- grid2
blender -b -t 2 --python-exit-code 1 --python r53.py -- correct
blender -b -t 2 --python-exit-code 1 --python r53.py -- check_corr
blender -b -t 2 --python-exit-code 1 --python r53.py -- build
blender -b -t 2 --python-exit-code 1 --python r53.py -- fresh   (asserts on the 25 deg step; values are written first)
blender -b -t 2 --python-exit-code 1 --python r53.py -- audit
blender -b -t 2 --python-exit-code 1 --python r53.py -- clips
py -3 compose.py
```
