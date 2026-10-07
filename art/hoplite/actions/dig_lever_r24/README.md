# Hoplite digging R24

State: **PROPOSED**, pending the author's review of the complete action. R23 was
rejected for squatting and insufficient right-arm drive; its history is preserved
at `e4d1527c`. Installed dig/fill remains B4. R24 has no approved shared motion
bank, sprite export or installation.

The source is `../dig_r20/out/key/p14.blend`, the approved primed pose. Both full
hand-to-shovel transforms, finger bases, source meshes, UVs, weights and rest
matrices are protected. The loop restores the exact source pose. There is no
regrip or widened anatomical limit; the solver's preference for a two-degree
wrist margin is a soft cost inside the unchanged hard bounds. The solver unwraps
the projected total arm twist against the preceding sample before sharing half
with the forearm. This keeps the native forearm/hand rotations on a connected
branch and removes the former counter-twist at fractional samples near frames
126 and 145.

The motion reference is the inspected CC0 Kay Lousberg KayKit `Dig` frame sequence
and contact sheets, described in [reference/arm_motion_plan.md](reference/arm_motion_plan.md)
and the retained [R21 research receipt](../dig_motion_r21/reference/research_receipt.json).
Its fitted shovel is a diagnostic attachment, not a creator-authored grasp.

## Motion

The 3.2-second cycle is baked at 60 fps, with 193 native samples. The right elbow
advances about 42 cm during the shove and its bend falls from 137.91 to 74.46
degrees. Additional hip drop reaches 8 cm and stays constant through the shove,
lever and side toss. Feet remain planted while shoulders and torso accommodate.

`cycle.json` selects the `lower_socket` controller. Monotone cubic Hermite
channels hold the lower hand's support point from 0.88 to 1.36 seconds: the upper
hand moves down about 22 cm while the blade rises about 15 cm. The sideways toss
peaks at 1.78 seconds with the blade-tip target at 0.290581 m above the ground,
then the tool returns empty to p14. The separate dirt prop loads from 0.81 to
1.25 seconds and releases at 1.57 seconds with a measured launch speed of about
0.944 m/s. It stops its full flight trajectory at
ground impact. It is hidden for the last 0.10 seconds before the exact source
reset. At the 2.57-second recovery knot, the torso moves 6 cm farther backward
than E to give the forearms room beside the armor.

## Checks and review

Final G passed 385 reopened samples with no failures: every full and half frame.
`out/reopened_G.json` checks complete grips, finger bases, protected asset
fingerprints, limb lengths/scales, ankles, knee direction, shield mount and exact
endpoints. Its saved-scene SHA-256 is
`33b6e8f6c3547f1290d8f71758a582770917ab9358e6abcf2f077fc6e3f532aa`.
[reference/r24_saved_motion_audit.json](reference/r24_saved_motion_audit.json)
independently checks all 193 native and 192 half frames, including fixed grips,
fingers, endpoints and the stationary grounded dirt trajectory.

Mechanical passes do not establish visible grip quality, natural motion or a
collision-free equipped action. The [native mesh audit](reference/r24_native_mesh_audit.json)
checks all 193 integer frames. G removes all 13 additional skin triangle identities
from C/E, leaving none beyond the recorded R23 set. Remaining left skin contacts
use p14 source faces 8/202/203 and R23 neighbors 24/25 during early preparation.
Left arm/cuirass crossings total 4,852 pairs: 4,625 sleeve and 227 skin. Right
arm/cuirass and both arm/shield pairings have zero crossings in this selection.

The audit leaves `ready_for_review` false; it does not grant visual or author
approval. It excludes the proximal 65 percent of upper-arm
surfaces and intended shoulder/sleeve joins; it has no half-frame mesh, penetration
depth or visibility test. This is not a universal sleeve/contact-free claim.
Pixel review is tracked in [reference/motion_review_r24.md](reference/motion_review_r24.md);
the author's full-action verdict remains pending.

The review packet is in [../../review/dig_lever_r24/](../../review/dig_lever_r24/):
[loop](../../review/dig_lever_r24/dig_lever_r24_multiview.gif),
[phase sheet](../../review/dig_lever_r24/dig_lever_r24_phases.png),
[hand strips](../../review/dig_lever_r24/dig_lever_r24_hand_strips.png) and
`media_manifest.json`. Packet pins must match G's scene and the final report hashes.

## Reproduce

Run from the repository root with Blender 4.4 available as `blender`:

```text
blender -b art/hoplite/actions/dig_r20/out/key/p14.blend -t 2 --python-exit-code 1 -P art/hoplite/actions/dig_lever_r24/build_cycle.py -- --build
blender -b art/hoplite/actions/dig_lever_r24/out/hoplite_lever_r24.blend -t 2 --python-exit-code 1 -P art/hoplite/actions/dig_lever_r24/validate_cycle.py -- --out out/reopened_G.json
blender -b art/hoplite/actions/dig_lever_r24/out/hoplite_lever_r24.blend -t 2 --python-exit-code 1 -P art/hoplite/actions/dig_lever_r24/render_review.py -- --recipe-json art/hoplite/actions/dig_lever_r24/cycle.json --out art/hoplite/actions/dig_lever_r24/out/review_G --views front34,right,front,game --step 4 --soil-preview
blender -b art/hoplite/actions/dig_lever_r24/out/hoplite_lever_r24.blend -t 2 --python-exit-code 1 -P art/hoplite/actions/dig_lever_r24/render_review.py -- --recipe-json art/hoplite/actions/dig_lever_r24/cycle.json --out art/hoplite/actions/dig_lever_r24/out/diagnostic_G --views front34,right,front --frames 1,33,54,70,83,95,109,155,177,189,193 --soil-preview --diagnostic-hide-shield
```

The validator's relative output is resolved under `dig_lever_r24`; the renderer's
relative output and `--recipe-json` are resolved from the working directory.
`--soil-preview` adds a review-only ground patch and the diagnostic flag hides the
shield only for rendering. Neither renderer saves the scene. Generated scenes,
reports and frames stay in ignored `out/`, with raw views in `review_G`,
`diagnostic_G` and `inspection_G`; selected evidence and matching hashes
belong in `../../review/dig_lever_r24/`.
