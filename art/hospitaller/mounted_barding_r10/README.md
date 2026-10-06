# R10: Equal Larger Barding Crosses

**3D-APPROVED, shown static barding/print layout only.** The author, 2026-10-06:
"That seems very good." This does not approve riding anatomy, contacts or motion;
the missing Hospitaller palette is addressed separately in R11.
The PROPOSED history below implements [DESIGN.md](DESIGN.md)
from R9 commit `68f849826dac62a6f5fa09ef8f4ff10cc23b2f83`. No sprites or install.

## Source and Scope

Private protected inputs:

| Logical scratch source | SHA-256 |
|---|---|
| `hospitaller-mounted-barding-r9/templar-b/templar_stirrups_prints_r9.blend` | `9a5fd742f59267f1447978dee3dfc7b0ec7e7acbcb3ccf0a8ad5cb94700d01d9` |
| `hospitaller-mounted-barding-r9/jerusalem-b/jerusalem_stirrups_prints_r9.blend` | `f7b643870b7f3bb45848b2ed607a055ca3047b740ca85a7e161445494b91c03f` |

Final private candidates and probes are under logical scratch directories
`hospitaller-mounted-barding-r10/{templar-c,jerusalem-c}/`. Full input/output
hashes are in `manifest.json`. Earlier A/B candidates remain private checkpoints.
No original scene is overwritten or committed.

Frame: forward -Y, left +X, up Z, metres. New front/rear cloth copies retain
6,798/4,806 points and all original shape, weights, faces, materials and Fabric UV.
Only their Emblem UV and dependent Jerusalem quarter-map centers change.
All 2,016 added back-wrap faces remain outside the emblem. The R9 stirrup irons,
leathers, saddle, blanket, horse, rider and rig remain unchanged.

## Equal Visible Size

One shared `glyph_max_extent_m = 0.36` replaces separate front/rear sizes.
The packed mask's foreground bounds (max RGB > 0.5) determine its actual ink span;
the equal-axis UV projection divides the target extent by that span. Thus empty
texture margins do not make the Jerusalem crosses smaller. No image repaint,
aspect-ratio distortion, fabric retexture or dye changes.

| Style | Front and rear actual projected width / height | Equal UV box axes |
|---|---|---|
| Templar | 0.360 / 0.357372 m | 0.360 m |
| Jerusalem | 0.360 / 0.360 m | 0.480 m |

The tiny Templar height difference is the original glyph's aspect ratio, retained
rather than stretched. Both front and rear widths are identical within each
style and across styles. All are larger than R9. These dimensions are proposed
fitting choices, not author-approved measurements.

Centers: front Y -0.615 m (15 mm toward the saddle from R9), rear Y 0.3975 m
(22.5 mm forward); both Z 0.865 m. Minor center changes keep the larger visible
ink on the supported cloth. Quarter-map centers follow the crosses; their
0.72/0.49 m widths and 1.2 m height are unchanged.

## Actual Checks and Limits

`verify.py` freshly opens both files and reuses only function definitions from
R9's independent surface probe, through an AST selection. Its R9 entry point
and iron-rotation checks are not executed or falsely reported as fresh R10 tests.

| Measured check | Both styles |
|---|---|
| Original mesh coordinate/face/UV/weight/material fingerprints exact | 65 |
| Original world-transform maximum delta | 0.0000001192 m, allowed <0.000001 m |
| Rig rest/pose/scale delta | 0 |
| Other visible objects / evaluated drift | 25 / 0 |
| New cloth control coordinates, weights, faces and Fabric UV | Exact |
| New evaluated cloth geometry drift | 0 |
| Front/rear ink extent equality | Exact |

Both flanks of both garments are checked: 3,678 samples per Templar emblem,
3,443 per Jerusalem emblem, sampled every fourth foreground pixel. Missing
surface samples and side-ray kit occlusion are all zero. Maximum Y/Z projection
error is 0.000233 mm Templar / 0.000251 mm Jerusalem. Minimum sampled ink-to-kit
distance is 33.549 mm / 31.979 mm respectively. This is limited static evidence,
not exhaustive antialiased-edge, physical contact, all-camera or motion proof.

Whole-garment intersections, boot enclosure and gait/cloth behavior were not
remeasured. R9's unresolved boot/iron contacts remain deferred, not waived.
No game launch, desktop control, sprite export or installation. Existing private
source provenance/restrictions remain as in [R9](../mounted_barding_r9/README.md)
and its linked source rounds; the composite is not all-CC0 or release-cleared.

## Review and Reproduction

Blender 5.2, Cycles CUDA 64 samples, inherited sprite key/fill, material flags
and deep native red/blue dyes, Standard/None exposure 0, transparent PNG.
Eight matched views per style: full mounted quarters, front, both sides, back,
rear quarter and true side print detail. Construction views hide rider-only
accessories; mounted views retain cape/mantle. No change to the saved scene.
Four Downloads sheets: `Mounted_Crusader_Barding_R10_` followed by `Barding.png`,
`Comparison.png`, `Turnaround.png`, `Mounted.png`. R9 comparison images are the
previous native renders from its final B candidates, with identical cameras.
All four sheets were opened and visually inspected before sharing.

```powershell
& $Blender --background --factory-startup -t 2 --python-exit-code 1 --python art/hospitaller/mounted_barding_r10/build.py -- $R9Source $NewOutput templar
& $Blender --background --factory-startup -t 2 --python-exit-code 1 --python art/hospitaller/mounted_barding_r10/verify.py -- $R9Source $Candidate $NewReport
& $Blender --background --factory-startup -t 2 --python-exit-code 1 --python art/hospitaller/mounted_barding_r10/render.py -- $Candidate $NewRenderOutput
& $Python art/hospitaller/mounted_barding_r10/compose.py $R10Scratch $R9Scratch $Downloads $Font
```

Use `jerusalem` and its corresponding source. New output paths required;
composition expects final C render folders and original R9 B render folders.

Trial A: 0.38 m UV boxes at rear Y 0.420 m lost 247 Templar surface samples per
flank at the tailward edge. B: a shared 0.36 m box at rear Y 0.3975 m passed
support, but retained smaller Jerusalem ink because of its 25% empty margin.
C uses foreground-bound normalization: 0.36 m visible width for both styles,
with the original image aspect ratio retained; all sampled checks pass.

Local lesson: equal texture rectangles are not equal visible emblems. Measure
actual foreground bounds and supported cloth span before calling sizes matched.
These checks are local probes, not newly validated universal modeling gates.
