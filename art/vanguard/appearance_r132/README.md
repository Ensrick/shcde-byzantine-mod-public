# R132: flower and moon/star border shape correction

**PROPOSED red-player 3D preview, author verdict pending. No export/install.**

Author rejects the flower outline and then the moon outline in the R128 sheet.
Those two borders originated on the accepted Cataphract teardrop artwork; R125
mapped the whole image by rectangular bounds onto the differently shaped
Vanguard shield. The original R39 design approval does not approve this transfer.
The rejected R128 images and original source art remain unchanged for comparison.

R132 replaces **only the two borders** with an inset derived from the current
Vanguard front-leather edge. It retains the exact original flower, crescent and
star color/alpha sources, size, position and shape. Original texture hashes are
checked. Original connected paint components separate border from central symbols;
174941 flower and184353 crescent/star source-alpha pixels are retained. No symbol
is redrawn, resized or skewed, and no sprite pixels are edited.

`extract_boundary.py` reads the frozen R129 front-leather mesh:48 outer edges.
`boundary.json` retains those actual coordinates/provenance. `prepare.py` produces
data fields for the **3D shader**: original-symbol membership in red and the new
border coverage in green. The new band is10–30mm inside the physical front-edge
silhouette in shield-local X/Z coordinates, rather than the donor-image outline.
These data images are not unit sprites or replacement paint artwork. The shader
samples the original art for the central motif, substitutes only the border,
multiplies paint by original leather grain and updates the 3D team-color mask from
the composed paint alpha. Flower border stays warm white; moon border stays dark.

`pattern_adapter.py` wraps R127 and acts only for `flower_border` and
`crescent_star`. Other seven designs pass straight through. Non-stripe bosses
stay absent. The inherited tests check all9 boss cases,512 leather faces, other
shield-face counts, body/rig/original-material/index preservation and mask-slot
roundtrip. Four actual Cycles images were inspected, then composed into the
equipped red-player review. Mesh geometry, shield straps/placement, poses, roughness
and normal maps are unchanged. This is a static review, not all-action/live QA.

Reproduce headlessly from repository root:

```powershell
& $blender --factory-startup -b -t 2 --python-exit-code 1 --python art/vanguard/appearance_r132/extract_boundary.py -- --inputs art/vanguard/spathion_r130/inputs.json --out $boundaryPath
python art/vanguard/appearance_r132/prepare.py $boundaryPath
& $blender --factory-startup -b -t 2 --python-exit-code 1 --python art/vanguard/appearance_r132/render.py -- --out $reviewDir
python art/vanguard/appearance_r132/compose.py $reviewDir art/vanguard/appearance_r132/review/two_borders.png
```

The first renderer run stopped before images because the wrapper did not expose
the inherited `original` helper. Its failed log remains in the local R132 folder;
the corrected wrapper exposes that helper and projection without changing their
logic. Final source/check hashes are in `review_receipt.json`. Adoption into the
current complete-action export is pending the author's appearance verdict.
