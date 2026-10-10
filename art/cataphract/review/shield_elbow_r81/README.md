# R81: shield elbow correction

**Shown static pose 3D-APPROVED, 2026-10-10:** author "Much better, what do we need to do next?" See `author_approval.json`. Shield fitting and affected-animation transfer remain open. The upper arm now hangs down with the elbow away from the torso, and the forearm bends forward instead of remaining almost straight. The actual hand/finger shape, neutral wrist basis, mesh coordinates, weights, UVs, materials and other body joints stay unchanged.

The source is the exact R72 opening pose shown in R80. `baseline_and_reference.json` pins it and the actual human-authored CC0 Quaternius UAL2 `Idle_Shield_Loop` frame12 reference. Its bone frames calibrate the physical elbow hinge; this is one reference pose, not a complete mounted animation retarget. Discovery doctor/source checks passed; the old Cataphract route was unresolved and was overridden explicitly by the R72/R80 evidence and current author direction.

`build.py` fits a fixed-length shoulder/elbow/wrist chain with a 66.39-degree bend, compared with the source's 10.44 degrees. It calibrates the upper-arm hinge from the authored reference, then turns the forearm about its long axis to keep the palm inward. The wrist and fingers are not independently turned. Shoulder position, native bone lengths and local joint translations/scales are preserved. A conservative forearm capsule is tested against the actual equipped torso's closed convex core.

The original shield follows by a rigid forearm delta; its existing hand/handle offset remains unchanged. Cutaways retain the actual original round grip while hiding the board and rim. The death arrow is hidden. Do not interpret these images as a repaired handle contact or new shield mounting geometry.

The static candidate removes only the rig/carrier animation assignments to freeze this review pose, retaining source action datablocks. It does not replace any original action scene. Cape, plume, horse and all other equipment remain at the source opening phase; no fresh cloth solve or animation-transfer claim.

All source shader and action datablocks, including unused duplicates, receive fake users before saving to preserve storage lifetime. Their shader values stay unchanged. The reopened check compares the full original material inventory and action keyframes, not just visible materials.

`scene_receipt.json` records the candidate, bone matrices, geometry/material preservation, source RED, candidate checks and native reversed-frame negative. `saved_checks.json` independently reopens both files and verifies the original rigid fist in its moving hand frame, unchanged mesh/skin/UV/material/rest data, neutral wrist and other bone bases. Original vertex IDs require temporarily disabling MASK during diagnostic fist evaluation; the original masks are restored immediately and retained in all renders.

`render_receipt.json` pins seven static native images and exact reopened pose/visibility checks. `elbow_review.jpg` shows the old outer-side arm, the new outer-side arm and two additional corrected angles. `shield_on.png`, `mounted.png` and `hand.png` supply equipped, complete-model and glove proofs. Composition adds only labels/background; no image generation or retouching. See `INCIDENT.md` for failed helper/log evidence and the limits of earlier checks.

## Reproduce

Run headlessly from the repository root, one owned Blender job at a time:

```powershell
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/cataphract/review/shield_elbow_r81/probe.py -Tag cat_r81_probe
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/cataphract/review/shield_elbow_r81/build.py -Tag cat_r81_build
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/cataphract/review/shield_elbow_r81/check.py -Tag cat_r81_check
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/cataphract/review/shield_elbow_r81/render.py -Tag cat_r81_render
py -3 art/cataphract/review/shield_elbow_r81/compose.py
```

## Next after author review

Carry the accepted joint calibration into each affected current action, preserving its whole motion/cloth and recovery; do not copy this frozen static rig over an animation. Recheck full equipped motion and attachment coverage. Restore the requested triangular shield family in current assembly/catalog work, then freeze export inputs. No sprite export, runtime edits, installation or game launch belongs to this round.

Process lesson: check actual elbow bend and the physical hinge direction separately from endpoint, wrist-roll or zero-crossing checks. A parent-only roll also rotates its descendants; a reversed-hinge negative must hold the forearm frame fixed to represent the specific fault. These are implemented local checks, not universal clinical joint limits or proof every future action is natural.
