# R7: Rear Wrap and Tail Parting

**PROPOSED. Static fitting review; author verdict pending.** Implements the
direction in [DESIGN.md](DESIGN.md). This is not animation or install acceptance.
R6 remains a protected checkpoint, not evidence that the whole assembly is correct.

## Protected Inputs

Baseline commit: `49ef6c3bd1bb0f348eef1c55ca044013c9857567`.
Private scratch inputs are never overwritten or committed:

| Logical scratch source | SHA-256 |
|---|---|
| `hospitaller-mounted-barding-r6/templar-j/templar_saddle_rear_fit_r6.blend` | `57b73006ae07314cbb164ba958f742c866d7ab9304c1e82be2c6ad86e6c02820` |
| `hospitaller-mounted-barding-r6/jerusalem-j/jerusalem_saddle_rear_fit_r6.blend` | `a0e70afacc610c7e66c6c4d52338168750260990e4a190268d713534851e3878` |

Candidates: logical scratch root
`hospitaller-mounted-barding-r7/{templar-e,jerusalem-e}/`.
Each contains the candidate Blend, build receipt, fresh-open verification and
thirteen Cycles views. Candidate and review-sheet hashes are in `manifest.json`.
All 59 original mesh datablocks remain as preservation checkpoints. Copies
replace only the visible rear cloth and dependent mail hem. The front closure,
hood, saddle, blanket, rider, weapons, material nodes and deep dyes are retained.

Human-authored source provenance remains as documented in
[R6](../mounted_barding_r6/README.md) and its linked R5/R4 records. The Kenchoo
horse is restricted CC BY-NC-SA; this private composite is not all-CC0 or
release-cleared. No new downloaded assets, generated images or textures were used.
The author's Cataphract request was evaluated against
`art/cataphract/review/barding_r3/cataphract_tail_split_r3.jpg` and the
`tail_closure_r13` records: a coverage comparator only, not an animation-quality
benchmark. No Cataphract armor geometry or materials were imported.

## Identified Parts and Edit

Metre frame: forward -Y, left +X, up Z. Muzzle/eyes and actual tail independently
confirm orientation. `inspect.py` locates the native tail hair island: 382 points,
bounds X +/-0.042949 m, Y 0.581358..0.700779 m, Z 0.498045..1.207056 m.
Its dominant weight is Back, not a presumed Tail bone. Fit the actual surface.

- Source: `Crusader R6 | rump-fitted rear cloth`, 2,793 control points. Its final
  57-point arch/side boundary (indices 2736..2792) is verified present on the used
  mesh, not selected from a camera label or an empty anatomical group.
- Derived cloth: `Crusader R7 | wrapped tail-parted rear cloth`. Two 36-row halves
  extend that actual boundary, sharing its vertices and the upper centre vertices.
  There are 2,016 new faces; the used garment remains one connected component,
  rather than a separate overlapping back slab. The original 2,793 coordinates
  remain exact. Recalculated normals and thickness evaluation can change the
  derived surface near the join; the entire evaluated rear is not claimed fixed.
- The back closes above the tail and opens continuously to the lower hem. The
  proposed profile apex is Z 1.245 m, opening half-width 50 mm and inner hem Z
  0.50 m. These are implementation settings, not author-approved measurements.
  Sampled aperture checks, rather than the nominal apex, are reported below.
- Rear ray fitting includes the complete horse, tail and separate haunch islands.
  Proposed clearance is 22 mm above Z 0.80 m, smoothly increasing to 40 mm by
  Z 0.60 m. Shallow vertical folds add at most 3 mm. Maximum evaluated rear Y is
  0.701963 m; side width remains X +/-0.282772 m. No horse/rider/global scaling.
- Derived lining: `Crusader R7 | wrapped rear mail hem`. Its 224 added lower-strip
  faces continue behind the cloth, 7 mm forward, with up to 4 mm inward side tuck.
  They start 12 mm above the cloth hem and end 50 mm below it. These are dependent
  lining strips; a single connected lining or simulated seam is not certified.
- Existing fabric/emblem UVs on old faces are retained. New back faces exclude
  emblems; Jerusalem quarter UVs continue the existing world Y/Z scheme. No
  duplicate back cross, material recolour or paint-over. The new region is tagged
  `R7 connected back wrap`. The original single Back-bone parent is retained;
  no gait rebinding or cloth simulation has occurred.

## Actual Verification

Both saved styles are freshly reopened against their R6 source. `verify.py`
asserts preservation, connected topology, scoped zero crossings and the aperture.

| Check | Both styles |
|---|---|
| Original mesh coordinate/index/UV/weight fingerprints exact | 59 |
| Original world-transform maximum delta | 0.0000001192 m, allowed <0.000001 m |
| Rig rest/pose/scale delta | 0 |
| Unrelated visible objects / evaluated coordinate drift | 25 / 0 |
| Original rear control points / coordinate delta | 2,793 / 0 |
| Used cloth components / edges incident to more than two faces | 1 / 0 |
| Shared attachment points / independent open tail lip pairs | 57 / 33 |
| Sampled open-lip width | 55.805..100.000 mm |
| Centre rear rays at Z 1.31, 1.28, 1.26 m | Covered |
| Centre rear rays at Z 1.20, 1.10, 0.80, 0.60, 0.52 m | Open |
| Cloth vs full horse, blanket, fitted saddle | 0 / 0 / 0 |
| Mail vs full horse, blanket, fitted saddle | 0 / 0 / 0 |
| Cloth vs mail | 0 |

Triangle overlap is not full containment, self-intersection or physical-contact
validation. R6 retained hood/tack and saddle/blanket contacts remain unresolved;
they were not remeasured in this round. No complete layered-tack pass is claimed.
No walk/run/tail motion, native cloth bake, sprite export or in-game check occurred.
Static fit does not certify movement. No Steam or desktop actions were used.

## Review and Reproduction

Headless Blender 5.2, Cycles CUDA 64 samples, inherited sprite scene/materials,
Standard/None colour management, exposure 0, transparent PNG. `render.py` reuses
R6's eleven matched views and adds rear-quarter and tail close-ups. Rider/lance
are hidden only in construction renders, not saved candidate scenes. Mounted
quarter views retain the full rider. All three Downloads sheets were opened:

- `Mounted_Crusader_Barding_R7_Rear_Wrap.png`: both styles, rear and rear quarter.
- `Mounted_Crusader_Barding_R7_Comparison.png`: matched R6/R7 rear and side.
- `Mounted_Crusader_Barding_R7_Turnaround.png`: both styles, front/side/rear.

Composition only arranges native renders and labels; no image or colour edits.

```powershell
& $Blender --background --factory-startup -t 2 --python-exit-code 1 --python art/hospitaller/mounted_barding_r7/inspect.py -- $R6Source $InspectionReport
& $Blender --background --factory-startup -t 2 --python-exit-code 1 --python art/hospitaller/mounted_barding_r7/build.py -- $R6Source $NewOutput templar
& $Blender --background --factory-startup -t 2 --python-exit-code 1 --python art/hospitaller/mounted_barding_r7/verify.py -- $R6Source $Candidate $Report
& $Blender --background --factory-startup -t 2 --python-exit-code 1 --python art/hospitaller/mounted_barding_r7/render.py -- $Candidate $NewRenderOutput
& $Python art/hospitaller/mounted_barding_r7/compose.py $R7Scratch $R6BaselineRender $Downloads $Font
```

Use `jerusalem` with its corresponding hashed source. Build/render outputs must
be new. The composition recipe expects the final `templar-e`/`jerusalem-e`
folders and R6's matched Templar baseline renders.

## Failed Trials and Repeatable Lessons

- A invalidated the BMesh lookup table after adding the first half. It stopped
  before saving; refresh lookup tables before referring to original vertex IDs.
- B eased the rear surface clearance in too slowly: cloth/body 110, mail/body 34,
  cloth/mail 98. A pleasing rear view did not establish collision-free haunches.
- C used the actual rear ray surface directly: cloth/body 28 at lower haunches;
  mail/body 178 with a 9 mm inward tuck; cloth/mail 0. A larger inward lining tuck
  can push it into the leg, even while resolving cloth/lining intersections.
- D increased lower clearance to 40 mm and reduced inward tuck to 4 mm: scoped
  counts all 0. Its lining started 10 mm below the cloth, risking a detached hem.
- E restores the 12 mm lining underlap while retaining all seven scoped zero
  counts. Rear, oblique, close-up and turnaround renders were then inspected.

Local lesson: extend the identified garment boundary and fit the full covered
anatomy; test aperture and lining overlap separately from collision counts.
Neither a numeric pass nor a static natural-looking drape proves a gait bake.
