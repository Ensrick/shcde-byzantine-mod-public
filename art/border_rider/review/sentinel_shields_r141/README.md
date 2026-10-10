# Current Border Rider: seven Sentinel shield patterns

Author request, 2026-10-09: preview every shield variant, matching Sentinel.

The exact approved inventory is Sentinel's
`art/sentinel/shield_patterns_r15/APPROVED_PATTERNS.json`: Chi-Rho, flower border,
crescent and star, tetragrammatic cross, cross with four discs, eight-point star
and diamond ring. There is no teardrop/kite shield in this round; the current
Border Rider shape remains the round shield.

`all_seven_current_rider.jpg` shows every design on the same current R137
equipped, upright relaxed idle, with red and blue close details. These are native
Cycles renders of real 3D material graphs; composition only crops, scales and
labels the original frames. No symbols are painted onto screenshots.

## Reproduce

From the repository root, with Blender 4.4 and the existing pinned source assets:

```powershell
& ./art/varangian/gear/run_blender.ps1 -Script art/border_rider/review/sentinel_shields_r141/render_preview.py -Tag br_r141_review
python art/border_rider/review/sentinel_shields_r141/compose_preview.py
```

The renderer follows the native sprite lighting (`hoplite-b`, Cycles64, OPTIX)
and the same full-rider camera as R140. Each donor is hash-verified. The receiving
board's 211 vertices, 292 faces and 178 outward painted faces match the donors.
The board keeps its current geometry, UVs for timber/metal/wear, mount, skinning,
shape keys and original surface materials. Only a copied pattern material and
that material's explicitly named pattern UV are bound for each temporary view.
`material_variants.py` is import-safe and can supply the same binding to a later
export; it does not load or change scenes at import.

`manifest.json` records the actual geometry/pose/material preservation coverage,
donor and recipe hashes and all 21 output hashes. `comparison_manifest.json`
records the shared crops, scales and labelled output. This is static appearance
coverage; it does not certify all animated shield contacts or live variant pools.

## Preserved failures and open work

Two pre-render scripting errors are retained locally under `_work`: the Blender
4.4 render-UV flag is per UV layer, not on the collection; a `Vector` sum needs a
`Vector()` initial value. Both stopped before rendering or editing source files.
The corrected native run asserts exactly one original render UV, nonzero paint
surface, and the original source UV after binding and restoring each variant.

The installed R138 art remains failed: doubled/flickering shooting layers,
stowed spear/horse clipping and missing complete horse/shield variant export and
independent pool/save routing. The separately installed MountedHybrid0.1.2
controller is still awaiting author gameplay review. This preview changes none
of those installed files and closes none of those issues.

New spear direction is tracked separately in
`art/border_rider/review/spear_movement_transition_r142/BRIEF.md`: both idles and
slow carry upright; lower smoothly entering gallop, raise when stopping. This
supersedes the old attentive level-lance stance only. No transition is claimed
implemented or installed in this shield-only round.

Status: **PROPOSED current-model shield appearance; author review pending.**
