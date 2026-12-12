# R10 — restored shoulders and camera comparison

Author: “Put the shoulders back on and return it to normal FOV, maybe try using
just vertical FOV increase to 90”.

Both original symmetric shoulder meshes are visible again. Chest, shoulders,
topology, UVs, materials and the R8 source scene are preserved. Retain the lowered
6-degree camera and 30-degree turn, center the full silhouette, and fit it to
75.05% of the square canvas (95% of the previous 79% shoulder-inclusive framing).

The original GUI projection was orthographic; it had no perspective FOV. Three
variants are provided without stretching or cropping:

- Original orthographic projection, with the current low camera and turn.
- Normal perspective: 50 mm lens on 36 mm horizontal sensor; actual scene FOV
  39.598 degrees on both axes.
- 90-degree vertical FOV test: actual scene horizontal FOV is also 90 degrees
  because the output is square with square pixels.

Read `gui_r10_render_receipt.json` for frustum-derived FOV, geometry/UV preservation,
centered projected bounds and source hashes. All 400px source renders retain
clear alpha margins. Each full canvas is reduced to 100px without cropping.

Button framing uses the actual native blank N017/N018 images found in R9.
Production hover equals normal. The selected contour is authored to match the
native thin warm-white outline and soft glow. The comparison includes the
unmodified native N001/N002 sword buttons so the distinction is reviewable.

Local preview: `../../_native/gui_r10/camera_comparison.png`. Visually checked
enlarged and at 57px. Three separate Blender checkpoints are under local_blends.
Awaiting author choice; none of these variants is installed or marked approved.

## Author choice and installation

Author: “36.9 is good, let's use that and those look good. We'll see it in-game”.
This selects the normal 50mm column labeled 39.6 degrees; the transposition was
acknowledged to the author and the approved preview was retained exactly.
Orthographic and vertical-90 variants remain unselected comparisons.

The normal-50mm artwork and corrected Heavy/Medium buttons are now installed.
The nine image files and attribution text changed; runtime DLL and info.json
are identical to the prior installation. All 12 installed file hashes verified,
the previous plugin backed up, and the game left closed. Live verdict pending.
See `gui/r10/manifest.json` and `runtime/economy/armorer_ui_installed.json`.
