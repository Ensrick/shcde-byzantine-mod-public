# Sentinel digging equipment R79

State: PROPOSED, author review pending. No sprite export or installation.

Author: “No need to show the bow, his shield is floating.”

The frozen R48 Sentinel receiver carries the approved R47 3.2-second motion.
This isolated candidate hides only `Sentinel_Bow` and `Sentinel_B3_String` and
repositions the existing three round-shield meshes against his upper back.
The arrow was already hidden. Shield geometry, dimensions, materials and pattern,
body, fingers, quiver, belt axe, shovel and dirt are preserved.

The source handle was below the cuirass; inward translation at that height
cannot produce a correct back contact. The corrected spine mount moves upward
30 cm and inward 9 cm in its fixed bone coordinates. Its actual inner handle
sits within 8.2 mm of the evaluated cuirass. The rigid shield follows the spine
without changing the approved motion or bending the shield.

## Evidence

- `case.json` freezes exact source/hash and authorized scope.
- `out/fit_checks.json`: all 769 whole/half-frame body and shovel/dirt matrices
  preserved; 97 evaluated equipped-body samples have no detected shield
  triangle crossings. All visible body meshes, armor, quiver and belt axe are
  selected, rather than only the rig's centerline.
- `out/saved_checks.json`: source and candidate reopened independently; all
  meshes, UVs, material slots and weights match, all protected action assignments
  match, body/tool/dirt error is zero, shield mount error below 0.000005.
- `out/contact_regression.json`: identical actual armor/handle measurement on
  baseline and candidate. Baseline fails the declared 1 cm contact tolerance
  (maximum 18.46 cm); candidate passes (maximum 8.17 mm), at 12 named phases.
- `out/proof/proof_board.png`: native Cycles side, rear and game-angle views
  at start, press and recovery. Agent inspected the pixels: shield seated,
  bow absent; no visible gap like the prior preview.
- `out/loop/render_manifest.json` and `out/review_media.json`: complete native
  three-view loop with 97 sample times, including exact recovery endpoint.
  GIF contains 96 frames at nominal 30 fps with exact 3.2-second playback.

The complete-loop pixel review receipt is `out/visual_review.json`.
These numerical/surface and agent visual checks do not constitute author approval.
Reverse fill, other shield-pattern banks, sprite slots/facings and in-game QA
remain separate work. Installed dig/fill placeholders are unchanged.

## Reproduce

Run Blender headlessly on the frozen source with `build_fit.py` for a new,
absent candidate path. Run `verify_saved.py` and `contact_regression.py` with
factory startup. Render the saved candidate using `render_review.py`:
`--unit sentinel --rig Shared_Humanoid_CC0_Rig --out <case>/out/loop`
`--views right,back,game --frames 1:385:4 --size 480 --samples 8 --device CPU`.
Run `assemble_review.py` using Python with Pillow. Existing outputs are pinned;
do not overwrite the source or approved motion.
