# Current Cataphract resting idle — R44

Author requests the first animation in recommended order, from close angles. Start from the approved R43 darker-Black mace/small-round white-flower assembly, which retains R35 hand/forearm fitting, R36 deeper team colors and current equipment. Its humanoid action is unassigned; its horse carries native `Idle`. The old full rider loop uses older equipment, so showing that old scene would lose accepted corrections.

This separate preview adapter preserves the corrected limb bases, controls, original fists, weapon socket and all source geometry/materials. Apply the inherited 12-phase spine/head relative motion from the full `cat_idle.py` samples to the current stance. The rider's seated root follows the native horse `Torso2` delta; the shield follows the measured forearm mount, mace the existing palm socket, helmet its native head parent, plume the head delta and brooch the chest delta. Do not copy the old arm transforms or deform fingers. Native horse `Idle` frames 0–30 are eased out/back over the existing 1.8-second cycle.

The cloak replays the original native Blender bake (`native_cloak_idle_raw.npz`) only after verifying that the current fitted drape equals its first sample. This is inherited simulation output, **not** a new solve with current equipment. Horse barding is skinned and shrinkwrapped; its new heavy-cloth simulation remains pending. The plume follows the head rigidly here. Record current cape contacts and native right-arm guard results every sampled phase, without treating numerical checks as visual acceptance or complete collision freedom.

Outputs: two four-angle close GIFs, eight individual larger loops, four-phase timeline sheets, a full-horse quarter-view loop and eight full-horse stills. Cycles/hoplite-b production lighting, unchanged red team colors, 12 samples. No game or desktop interaction; no source scene overwrite, sprites or deployment. This round covers the mace/round-shield family only; lance and alternate shield fittings follow after the first stance/motion review.

```powershell
& art/varangian/gear/run_blender.ps1 -Script art/cataphract/review/rest_current_r44/extract_motion.py -Tag cat_rest_r44_source
& art/varangian/gear/run_blender.ps1 -Script art/cataphract/review/rest_current_r44/render.py -ScriptArgs '--probe' -Tag cat_rest_r44_probe -TimeoutSec 900
# Inspect the quarter-cycle proofs, then render the entire loop:
& art/varangian/gear/run_blender.ps1 -Script art/cataphract/review/rest_current_r44/render.py -Tag cat_rest_r44_full -TimeoutSec 1800
& art/varangian/gear/run_blender.ps1 -Script art/cataphract/review/rest_current_r44/render.py -ScriptArgs '--fullhorse-only' -Tag cat_rest_r44_mount -TimeoutSec 600
python art/cataphract/review/rest_current_r44/compose.py
python art/cataphract/review/rest_current_r44/inspect_all_phases.py
python art/cataphract/review/rest_current_r44/compact_receipts.py
```

Inputs/hashes and actual per-phase coverage are in `manifest.json`; packaging in `media_receipt.json`. Local derived scenes/images follow the shared horse's ignored-file policy. Author motion verdict pending. The appearance approval remains separate from this animation review.

## Current observations

All twelve sampled native right-arm guards pass, with zero changes to protected limb/finger local bases. The cape has 10 surface-triangle pairs with the torso at phase 9 and 14 at phase 10, rather than a collision-free result. Its sampled contacts with the horse body, hind barding and current shield are zero. This is a targeted overlap check, not exhaustive proximity/containment or continuous collision validation. The inherited cloth bake also records a 15.16 mm raw loop join; a new solve against the current assembly is still needed. Review the actual full timeline and all close angles before accepting stance, movement or timing.

`rest_mapping_check.json` independently verifies zero rest-frame difference for the five migrated spine/head bones on the actual frozen source and current rigs. Future renders require that mapping in their extracted input. The protected arm controls are not replaced by the older rig's hierarchy. Rear diagonals use a 2.06 m camera center rather than 1.91 m to include the plume; `framing_manifest.json` records that camera-only repair. Historical cropped frames remain in ignored `_work/cropped_diagonals`.

Process lesson: separate a saved fitting pose from an assigned action. The presence of an old idle in a data-block list does not make it the current equipped rider's animation. Transfer compatible source motion into a separate review adapter, retain calibrated limb/prop frames, and treat old cloth samples as inherited evidence requiring renewed contacts or a fresh bake after equipment changes.
