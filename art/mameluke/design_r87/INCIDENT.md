# R87 full Nordwar outfit and neck correction

Author rejects R86c scope and neck loss. Original failed native, media, recipes and verified ZIP remain unchanged under design_r86, commit1af4f1b5. No game installed; no game logs relevant to this native-only rejection.

Confirmed scope: entire completed Nordwar Torso/boots set excluding donor Helm; preserve the current rider head and neck, original fist geometry/grips/actions, equipment and horse. Inspect and correct real component visibility/orientation rather than assuming object presence establishes armor coverage. Source-mask and per-object donor orientation investigation underway. Remaining gaps: fit through full motion and all finishes/team/loadout propagation. No installation.

## Findings and causal checks

Confirmed: R86 retained only4251 of5994 Torso vertices, excluding belt/straps/medallion. Source boots point+Y, and the source helmet face opening/nasal guard is on+Y (original H9_A camera and frozen component33 bounds); R86 assumed-Y and fitted the shin protection backwards. The untouched original body was hidden under armor, while its copied head alone did not provide the same neckline coverage. Existing preservation/finite-size tests did not check garment completeness, feature facing or actual adjoining neck coverage.

R87 takes every Torso component, rotates the entire donor from+Y to-Y before fitting, and recomputes component bounds. R87b restores a 62-face neck continuation from31 actual original head boundary points, using the unchanged head skin material and source skin weights. The source head/fists/rig/actions and original model data remain unchanged. The donor helmet is not imported. The original sash/equipment/horse remain. Original hand grips take precedence over the donor's static open fingertips; cuff/forearm armor remains.

The first recipe-generation command failed before producing build.py because its insertion marker assumed a blank line. The subsequent missing-script wrapper call created no native. Exact wrapper log is retained; the durable prepare_recipe.py uses the actual frozen file marker. No failed native was overwritten or promoted.

Self-review and saved native scope/orientation checks are separate from author acceptance. No live-game claim, all-animation-fit guarantee or all-palette/team propagation. Body fitting refinements can proceed after author inspection of this complete set.

## Regression-coordinate failure

The first audit failed its candidate toe-direction assertion. Actual saved-native diagnostics reproduced full Torso5994/5994,215 neckline faces and mean toe bind Y0.033869. The test mistakenly compared toe Y with world/rest origin0 instead of the actual foot ankle atY0.087500. The physical feature is53.63mm ahead of that ankle (-Y), while rejected R86 was92.44mm behind (+Y). Preserve the failing audit and exact logs. verify_cached_scope.py guards both saved-native hashes, the exact committed source bone inventory and source/current rig preservation before applying the physical-anchor gate to the actual diagnostic measurements. audit_anchored.py supplies the full fresh-load equivalent; it has not been run this round. No model, camera, tolerance or source geometry was changed for this audit correction. Cached arithmetic is explicitly distinguished from the actual Blender measurements and visual acceptance.

## Neck selection failure and current correction

Detailed native front/side/back self-review exposed the first continuation as a rectangular tunic collar painted with skin. A body-region name and neck weights had not established anatomical skin geometry. The failed first native, 12-frame PNGs and exact receipts/compositions are preserved; its 215-face neck count is historical, not evidence of the current correction.

R87b instead derives three contour rings from the original head's lower boundary, 31 unique points, with unchanged source skin UV/material and blended source deform weights. The 62-face surface joins the original boundary with zero position error. The wrong collar is hidden; original head geometry is untouched. Current saved/reopened scope guards protect126 meshes,138 materials,24 actions and original humanoid rest/pose state. These prove static preservation, not all-action garment clearance.

The first correction attempt failed before save because an unused source-head vertex shared a boundary position but had no face-loop UV. The corrected selection uses only vertices referenced by source loops. A second unsaved own job was canceled to fix a predicted Blender reopen hazard: retain immutable object names, not RNA references, across open_mainfile. Only that task's process was stopped; other sessions and their Blender jobs were left alone. Failed/canceled recipes and logs are retained.

A composition attempted before the earlier renderer wrote its final receipt failed without altering the native. The review wrapper now awaits actual render completion before composition. The current four-frame review separately covers mounted quarter plus rider front/side/back; no claim of current eight-direction, all-finish or motion acceptance is made.
