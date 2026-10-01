# Border Rider R10: remove the leftover left-hip box

Author: "He has a leftover box quiver on his left hip."

The legacy prop is `kit['case']`, the empty rectangular bow case created by
`build_mounted.build_kit` at the left hip. The fitted right-hip arrow quiver is
the separate `kit['quiver']`. Remove only the legacy left-hand item from this
candidate's appearance and visible export list.

Baseline: R9 (`51d2648`), including the thicker sleeves, R8 wrist, R6 matte
armor and right arm, original maps, R5 quiver and shared Kenchoo horse.
`remove_left_case_r10.py` rebuilds that baseline without changing its poses,
geometry, textures or materials. `retire_case(stage)` hides the case and removes
it from `kit['objects']`; it keeps the keyed bookkeeping reference so old helper
code does not fail. The original builder and preservation checkpoints stay intact.

For later action reviews and final sprite/shadow export, use this loadout cleanup
after ordinary pose application. Do not reintroduce the box through a raw call
to the older builder or export the unfiltered `kit['objects']` list.
The right quiver stays visible. Shield fitting remains a separate pending task.

The review checks that the actual box geometry is on actor-left (+X), the right
quiver is a different object, all other visibility states/materials are unchanged,
and ordinary application of all 32 idle phases does not resurrect the item.
No new collision testing or full-loop render is warranted for removing a hidden
prop without changing any remaining geometry or motion. R9's sampled contact
results remain the previous coverage, not new collision measurements here.

```powershell
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend -Script art/border_rider/candidates/shared_mount/remove_left_case_r10.py -Tag border_remove_left_case_r10
python art/border_rider/candidates/shared_mount/compose_left_case_r10.py
```

Outputs: `art/border_rider/review/remove_left_case_r10/`.
Matched R9-before/R10-after stills and a whole-rider view; author review pending.
No production sprites exported or installed.
