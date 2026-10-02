# Fire Siphoner: two floating armor fittings

2026-10-02. Author spotted two tiny floating pieces beside the waist during
relaxed idle and asked whether they had come off the siphon.

They belong to `FS_Fantasy_Scaled_Torso_Skirt`, not `Sol_Hand_Siphon`.
`r1/selection.png` marks both real armor fittings in red; `inspection.json`
records their evaluated positions and mesh components. Each fitting comprises
five disconnected surface islands (74 vertices); there are two visible pieces.
Do not delete all small armor components: many others are legitimate plates.

## Scope and source

The immutable source is `../cheer_candidate/r1/fire_siphoner_cheer_r1.blend`
from checkpoint 1cb2241. Its accepted cheer and the existing relaxed/alert,
walk, run and melee action keys remain intact. The new local candidate is
`r1/fire_siphoner_clean_model_r1.blend`. See `r1/receipt.json` for scene hashes.

Only the two detached armor fittings are removed: 148 vertices and 132 faces.
The original checkpoint remains unchanged. Cleanup is a new model candidate;
it does not overwrite or rescind animation approvals. There is no sprite export
or game installation. Idle/fidget review remains the next animation task.

`r1/selection.json` records original donor vertex IDs through the persistent
`FS_Scaled_Source_Vertex` attribute. Its left/right vertex fields are negative
and positive world-X buckets at relaxed frame 1, **not anatomical side labels**.
The deletion uses their union. The builder verifies the isolated selection,
renders a diagnostic, reopens the unchanged source, then deletes only those
components. New source-index attributes make retained-surface verification
explicit. A source-hash gate prevents applying the deletion twice.

This cleaned candidate contains the current idle and accepted cheer actions.
The separately approved R2 death scenes are still immutable originals. When
combining/exporting them, carry this same cosmetic delta onto their identical
armor mesh using the recorded donor IDs, and verify the mesh before doing so.
Do not revert to the old floating-fittings mesh while assembling an export.

## Saved-file checks

`r1/fresh_audit.json` verifies:

- All 2,841 retained armor vertices, 4,036 faces, UVs, weights and attributes
  match their original source elements.
- Retained armor corner normals have exactly zero change; smooth flags and
  custom-normal presence are preserved. Metal/cloth shading was not rebuilt.
- All 50 other meshes match, including every siphon part and original gloves.
- All 349 actions, 75 materials and 40 packed images match.
- Rig bind, saved pose, object transforms, parenting, visibility and modifiers
  match. No grips or animation keys are edited.

This is a preservation audit, not a new validation of animation quality or
complete motion contacts. Matched waist, whole-body, side and rear stills were
inspected before rerendering the unchanged relaxed loop.

## Reproduce

From the repository root, headless Blender only, one job at a time:

```powershell
$src = 'art/fire_siphoner/cheer_candidate/r1/fire_siphoner_cheer_r1.blend'
$dir = 'art/fire_siphoner/artifact_cleanup'
$new = "$dir/r1/fire_siphoner_clean_model_r1.blend"
& ./art/fire_siphoner/run_blender.ps1 -Blend $src -Script "$dir/inspect.py" -Tag fs_float_inspect
& ./art/fire_siphoner/run_blender.ps1 -Blend $src -Script "$dir/build.py" -Tag fs_float_build
& ./art/fire_siphoner/run_blender.ps1 -Blend $new -Script "$dir/audit.py" -Tag fs_float_audit
& ./art/fire_siphoner/run_blender.ps1 -Blend $new -Script "$dir/render.py" -Tag fs_float_stills -ScriptArgs @('--stills')
python "$dir/compose.py"
# Inspect the matching stills, then render the unchanged full loop:
& ./art/fire_siphoner/run_blender.ps1 -Blend $new -Script "$dir/render.py" -Tag fs_float_loops -ScriptArgs @('--loop-only')
python "$dir/compose.py"
```

Pillow is required by the compositor. It only arranges actual rendered pixels.
Author review files: `r1/comparison_waist.jpg`, `r1/relaxed_three_quarter.gif`
and `r1/relaxed_side.gif`. Cosmetic cleanup review pending.

2026-10-02 follow-up: the author rejects the upward relaxed pose already in
this source. The cleanup itself did not change the pose. Current corrected
relaxed review: ../idle_candidate/downward_r2/README.md. Its model includes
this exact cosmetic cleanup; keep these original cleanup checkpoints intact.
