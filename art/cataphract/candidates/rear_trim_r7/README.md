# Rear armor edge trim R7

The author requested a roughly 15% wider saddle opening, taken from the rear
section. The front panel is held exactly fixed. Source: the immutable R6 scene
and hash in `contract.json`; horse forward is -Y and up is +Z.

The copied hind armor retains its original mesh, every UV layer, material and
bone weight. Only its existing curved keep-mask changes: move the boundary
31.436 mm toward the rump (+Y) at each height. This is a fixed rest-space trim,
not a frame-dependent collision mask. Preserve the old R6 hind object hidden.

The evaluated lower opening changes from **209.573 to 241.040 mm (+15.015%)**.
The new selection has 2,068 base vertices above the keep threshold and 848 in
the smooth transition. No front section, saddle geometry, blanket team shader,
rider pose, equipment or horse skin is edited.

## Reproduce

Run from the repository root, with Blender 4.4 and Python/Pillow. All Blender
operations are background jobs through the existing hidden runner.

```powershell
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend art/cataphract/review/saddle_fit_r6/_work/cataphract_curved_saddle_narrow_gap_r6.blend -Script art/cataphract/candidates/rear_trim_r7/build.py -Tag cat_rear_trim_r7_build
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend art/cataphract/review/rear_trim_r7/_work/cataphract_rear_edge_trim_r7.blend -Script art/cataphract/candidates/rear_trim_r7/verify.py -Tag cat_rear_trim_r7_verify
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend art/cataphract/review/rear_trim_r7/_work/cataphract_rear_edge_trim_r7.blend -Script art/cataphract/candidates/rear_trim_r7/render.py -Tag cat_rear_trim_r7_render
python art/cataphract/candidates/rear_trim_r7/compose.py
```

The render helper reuses the R6 production Cycles cameras/lights; before and
after share framing. Source model licences/provenance remain those of R6.
Original downloaded models and the saved scene are private ignored inputs.

Fresh saved checks preserve 61 source meshes, all source rigs/materials and
assignments. Twenty-eight unchanged visible meshes, including the front panel,
have zero world-coordinate drift. The changed hind panel has zero static
triangle intersections with the nine named surrounding blockers. Rear/tail hem
extrema remain fixed; inspect the rendered tail parting independently.

Coverage is one mounted rest. The inherited seat/rider and blanket/rider contacts
remain, and the old cloak collider needs updating before a future rebake.
These checks do not establish complete collision-free seating, cloth or motion
quality. Author review is pending; no sprite export or game installation.
