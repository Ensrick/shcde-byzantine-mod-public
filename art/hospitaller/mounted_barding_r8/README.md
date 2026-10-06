# R8: Remove Harness Over the Rear Barding

**PROPOSED. Static appearance review; author verdict pending.** Implements
[DESIGN.md](DESIGN.md), not animation, sprite or installation acceptance.

Baseline commit: `8a87bbfe969ed267572312e68ec3359c5ee6703a`.
Private scratch sources remain untouched:

| Logical scratch source | SHA-256 |
|---|---|
| `hospitaller-mounted-barding-r7/templar-e/templar_rear_wrap_r7.blend` | `0305e60450501c318fa2f744aeabcf182eb0862977cba9edc7cd644c8f58a0b5` |
| `hospitaller-mounted-barding-r7/jerusalem-e/jerusalem_rear_wrap_r7.blend` | `148138d545f3ffcfd2e5724b8b100f3feb0b2f5f1d4fc0cf0493712f526add15` |

Candidates are under logical scratch root
`hospitaller-mounted-barding-r8/{templar-a,jerusalem-a}/`, each with Blend,
build receipt, fresh-open verification and seven Cycles views. Source/candidate
and Downloads review-sheet hashes are in `manifest.json`. No model binaries are
committed. Existing human-authored horse/tack and purchased rider provenance
remains as documented in [R7](../mounted_barding_r7/README.md) and linked rounds.
The private restricted horse composite is not all-CC0 or release-cleared.
No new downloaded assets, generated images or textures were used.

## Identified Edit

Horse frame: forward -Y, left +X, up Z. The visible
`Crusader R5 | retained neck and breast tack` combines the bridle, reins, girth,
stirrup straps and rear harness in one skinned object. Hiding the whole object
would incorrectly remove the riding tack. Its 7,488 points and 8,620 faces were
inspected by bounds and coincident-seam-connected islands.

`settings.json` identifies eleven actual rear islands: two rump bands, a crupper
loop, four connecting straps and four buckle parts. They contain 978 points,
all behind Y 0.14 m and above Z 1.09 m. The selection was rendered in orange from
side and rear and inspected before building; diagnostic materials were not saved.

A derived copy, `Crusader R8 | bridle reins girth and stirrups only`, removes
only the 1,080 faces on these islands. It retains all 7,488 control points,
coordinates, deform weights, vertex groups and 7,540 surviving faces/UVs/material
assignments. Loose unused checkpoint points do not render. The original complete
tack remains hidden and unchanged. This is stable face-only geometry, not a live
Boolean, transparent paint-over or blanket deletion of all leather materials.

The saddle, blanket, stirrups, bridle/bit/reins and concealed girth remain.
All cloth, tail opening, front clasps, horse/rider anatomy, weapons, materials,
deep dyes and rig pose are unchanged. The small floating metal part in previous
rider-hidden views was `Belt_Buckle`, a rider accessory, not horse harness.
The new construction renderer hides it with the rider; saved scenes and mounted
views retain it. Matched R7 baseline views use that same visibility correction.

## Actual Checks

Both styles freshly reopened against their R7 source:

| Check | Both styles |
|---|---|
| Original mesh coordinates, faces, UVs, weights and material fingerprints exact | 61 |
| Original world-transform / rig rest-pose-scale delta | 0 / 0 |
| Unrelated visible objects / evaluated coordinate drift | 26 / 0 |
| Derived tack control points, weights, groups exact | All 7,488 |
| Surviving face indices, UVs, material assignments and evaluated triangles exact | All 7,540 faces |
| Evaluated retained tack coordinate drift | 0 |
| Removed-region rendered faces | 0 |
| Retained tack / rear cloth triangle pairs, before -> after | 348 -> 0 |
| Front/rear cloth and mail vs horse, blanket and fitted saddle | All 12 counts 0 |
| Front/rear cloth vs own lining | Both 0 |
| Retained tack / forepart; retained tack / hood | 316; 773, unchanged and unresolved |

This does not certify containment, self-intersection or physical contact. R6's
hood/forepart and saddle/blanket contacts were not remeasured here; the inherited
accessory issues are not a complete layered-tack pass. R7's cloth remains a
single Back-bone parent, without gait rebinding or native cloth bake. No motion,
sprite export, deployment, game or desktop actions occurred.

## Review and Reproduction

Headless Blender 5.2, Cycles CUDA 64 samples, inherited sprite lighting and
material flags, Standard/None exposure 0, transparent PNG. Seven views per style:
two full mounted quarters, front, both sides, rear and rear quarter. Seven fresh
matched baseline views and two separate diagnostic selection renders were also
produced. No source scene was overwritten. Four Downloads sheets were opened
and inspected; composition only arranges native renders and labels:

- `Mounted_Crusader_Barding_R8_Clean_Barding.png`: both styles, side/rear quarter.
- `Mounted_Crusader_Barding_R8_Comparison.png`: matched R7/R8 side/rear.
- `Mounted_Crusader_Barding_R8_Turnaround.png`: front/opposite side/rear.
- `Mounted_Crusader_Barding_R8_Mounted.png`: rider and weapons retained.

```powershell
& $Blender --background --factory-startup -t 2 --python-exit-code 1 --python art/hospitaller/mounted_barding_r8/inspect.py -- $R7Source $NewInspectionReport
& $Blender --background --factory-startup -t 2 --python-exit-code 1 --python art/hospitaller/mounted_barding_r8/render.py -- $R7Source $NewSelectionOutput --selection
& $Blender --background --factory-startup -t 2 --python-exit-code 1 --python art/hospitaller/mounted_barding_r8/build.py -- $R7Source $NewOutput templar
& $Blender --background --factory-startup -t 2 --python-exit-code 1 --python art/hospitaller/mounted_barding_r8/verify.py -- $R7Source $Candidate $Report
& $Blender --background --factory-startup -t 2 --python-exit-code 1 --python art/hospitaller/mounted_barding_r8/render.py -- $Candidate $NewRenderOutput
& $Blender --background --factory-startup -t 2 --python-exit-code 1 --python art/hospitaller/mounted_barding_r8/render.py -- $R7Source $NewBaselineOutput
& $Python art/hospitaller/mounted_barding_r8/compose.py $R8Scratch $Downloads $Font
```

Use `jerusalem` with its corresponding source. Build/render/inspection outputs
must be new. Composition expects the final `templar-a`/`jerusalem-a` render
folders and `baseline` under the supplied scratch root.

Local lesson: inspect actual tack islands before removing a combined object.
Preserve source and retained face/UV/skin data, then recheck the saved dependency
result. Also hide all rider-only accessories in construction views so diagnostic
floating parts are not mistaken for bad horse tack. Static checks do not prove
movement. No failed geometry trials occurred in this round.
