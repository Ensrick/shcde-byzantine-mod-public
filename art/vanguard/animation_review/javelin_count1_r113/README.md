# R113: last-javelin throw

Source: author-approved complete R112 two-javelin throw, scene hash
`13aec4c893c4d39b3aea46bb51fc4257dc8e548972c06508265f7ea2a42a4709`.
Author: "Ok good, next" (2026-10-07); exact approval in R112/approval.json.

Hide only spare B using a separate copy of its existing visibility action.
Spare C stays hidden as approved in R112. Keep original B action with a fake-user
storage flag; preserve all transform curves, body motion, equipment, fingertips,
meshes, weights, UVs and materials. No new grasp/pose or donor changes.
Full-body motion provenance remains the Quaternius CC0 UAL2 OverhandThrow
adaptation reviewed and approved in R111; see its frozen original references.

Build with `build.py` from the exact R112 scene. Run `verify.py` headlessly;
it independently opens both scenes and compares active curves, complete
original action-name inventory, object/rig/mesh/material data and 801 evaluated
phases. Inactive curve values are not all rehashed. With identical transforms
and fewer visible props, contact limitations are inherited from R111 rather
than described as a new anatomical or physics test.

Render `render.py` with `front_quarter` and `sword_side` using the R70 runner.
Compose with bundled Python; inspect all four complete phase sheets before
sealing the review. Fixed cameras and production lighting match R112.
No native migration, ammo handoff, sprite export, installation or game launch.
