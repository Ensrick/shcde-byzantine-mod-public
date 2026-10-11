# R100 current Cataphract shield packages

All sixteen selected shield appearances now have isolated gear-only libraries
and an explicit loader for this review directory. This addresses R99's missing
nine packages without replacing the historical production catalog or loader.
The approved actor, outfit, motions, physics and source scenes are unchanged.
No game files were written.

## What was preserved and checked

The exact R77 native mounted shield master is pinned in `catalog.json`.
Each library contains only an anchor and the evaluated visible shield parts:
two parts for each teardrop, three for each small round shield. Actor meshes,
armatures, animation actions, constraints and live modifiers are excluded.

The evaluated mesh stays in its original native local frame. Each part retains
its exact carrier-relative matrix rather than baking transforms into the mesh.
This avoids the corner-normal discrepancy found in trial B. Fresh library loads
have zero corner-normal error versus the native evaluated source, exact UV and
mesh/shader signatures, and zero measured error under a nonidentity carrier
transform. Source team/material properties and texture-coordinate frames are
retained. Native source image data is packed into each library; no new texture
pixels or procedural paint were generated.

All39 actual shield surfaces were compared in the original whole128-frame R77
walk, at257 integer/half-frame phases:10,023 surface samples, maximum local
position error0.379 micrometres. Six material coordinate-reference objects were
also checked against the carrier frame at every phase. Original mesh/material
signatures and the source scene file hash remain exact. This verifies rigid gear
preservation in its source action, not current actor compatibility or grip.

Every library was actually appended into a fresh Blender scene and appended
again with duplicate names. Both loads have exactly the expected gear objects,
no actor/armature/action dependencies, correct parent attachment, DATA material
slots, unchanged shader values and preserved coordinate references.

All48 front/quarter/back renders were inspected at original resolution through
`views_1.png` ... `views_4.png`. These keep original source materials and one
finish. The textured team surfaces, selected motifs, small-round wooden backs
and boss/no-boss choices remain visible. Standalone source red is not the current
rider's subdued team-color calibration. No new motion previews were needed.

## Reproduce or use in an isolated export job

`package.py` / `run.ps1` produce the trial C libraries, original-motion check and
catalog. `verify.py` / `verify.ps1` reload every library, compare native mesh
normals/UVs/shaders/team tags and render the three standalone views. Each runner
uses two owned CPU cores, two threads, BelowNormal priority, hidden headless
Blender4.4 and a bounded timeout. Verification renders use existing OptiX with20
samples. Existing logs/output libraries are refused; preserve them and choose a
fresh owned trial path before rerunning. No dependency installation is needed.

`load.append_variant(key, carrier)` reads this directory's catalog explicitly,
checks the exact library hash and expected object directory, and returns
`anchor`, `parts`, `entry`. It copies the requested names immutably before append,
so Blender's name suffixes cannot scramble the mapping. Do not import this by
the ambiguous module name `load` in production; use an explicit module spec/path
and include it and the catalog/libraries in the export recipe's frozen inputs.
Do not call the older two-part board/paint loader for these three-part rounds.

The target carrier must be the intended current shield frame. Do not unhide its
legacy board or keep the old shield parts visible alongside the appended gear.
The caller owns visibility and native action/release routing. Before export,
verify the actual current shield-arm fit and all contacts for the complete
selected action. Apply facing turns to native evaluated-mesh snapshots. Never
rotate a live rig/cloth hierarchy, stretch a hand, or import R77's obsolete rider.

No current actor scene was saved with these shields. Current R92/R93/R94/R95
combinations, transparent artwork/mask eligibility in every team color, current
body/grip clearance, death release routing, scale/lamellar/shield variant axes,
production bank timing and author/game acceptance remain open. R97 rest fitting
and the R98 secondary-motion loop decision are unaffected. Do not declare the
unit complete or game-ready from this package check.

## Evidence

- `catalog.json`: all16 current keys, exact library paths/hashes, native mesh and
  shader signatures, texture packing and source identity.
- `package_receipt.json`: whole original-source shield motion/coordinate checks.
- `verify_receipt.json`: fresh/duplicate append, UV/normal/material/carrier checks
  and all48 native rendered-image hashes.
- `self_review.json`: actual48-view review and its limits.
- `INCIDENT.md`: failed A/B assumptions, preserved logs and corrected method.
- `_work/trial_c`: final libraries and completed package job.
- `_work/verify_c`: completed fresh verification job and original native renders.
- `_work/failed_a`, `_work/failed_b`, earlier trial outputs: failure evidence.

The verified local backup includes libraries, exact recipes, evidence, review
sheets and all preserved trials. No source assets were uploaded or installed.
