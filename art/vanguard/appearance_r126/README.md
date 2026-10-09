# Vanguard shield review R126 — first small batch

2026-10-09. **Three proposed 3D previews, not exported or installed.** R125 and
its source/review evidence remain immutable. This is a paint/boss correction;
body, accepted stance, equipment mounts and animation actions stay unchanged.

## Current author direction and approval boundaries

| Pattern | Current direction |
|---|---|
| White/gold chevrons and diagonal stripes | R125 paint approved as-is; keep boss and texture unchanged |
| Crescent/star | R125 paint approved; remove boss as requested for all non-stripes |
| Four-B cross | Original reference, undistorted glyphs; proposed R126 preview |
| Four-disc cross | Original circular discs, no tall-oval stretch; proposed R126 preview |
| Chi-Rho | Gold only, original image proportions/direction; proposed boss-free preview |
| Flower | Retained, boss-free; separate later review, not included in this batch |
| White Chi-Rho, diamonds, eight-point/scalloped-star | Excluded from current selection |
| Bottom-row tetragrammatic/four-disc aliases | Duplicate designs, rejected stretched mapping; use the two corrected originals only |

There are nine retained entries, not fourteen. These recorded partial pattern
approvals do not approve new geometry filtering or the whole installed unit.

## Original sources and physical mapping

The four-B design came from the author's **unmodified `images4.jpg`**, traced by
the original Hoplite R2/R3 recipes. Its exact SHA-256 is
`d6cc0169f059fdc7504ab03e1baf563f2a897d8b43724dd2ae40e1585469bd38`.
The original four-disc vector is `art/shared_gear/shield_icons/four_discs_cross.svg`,
SHA-256 `fd7a13a38f559649b3ea8b80e2f6c66d0f685e962bdbee61b8c7467851506d2d`.
Both original files are frozen byte-for-byte in `references/`; preparation no
longer requires the Downloads JPEG. The gold Chi-Rho reuses the frozen original
author PNG from R125. Source attribution/license records are inherited, not new.

**Reproduced mapping defect:** R125's bottom cross variants map a square
round-shield texture to the 0.5210 × 1.1637 m kite face, stretching glyphs/discs
about 2.23× vertically. Their round-rim artwork also belongs to the wrong shape.
They are not separate requested designs.

`prepare.py` traces the original B ink without changing its outlines, with
0.0015 m per source pixel on both axes, then translates each glyph into a kite
quarter. Cross bars extend to the native face edges independently. Discs retain
circular shape with the previously accepted R25 35.28 mm radius, 50 mm cross width
and 118 mm quarter offsets. Their positions can change without distorting shapes.
Both use one physical X/Z scale; bitmap density differs by only rounding
(less than 0.1%). `layout_checks.json` records measurements and the rejected case.

R125's existing shield paint UV has local X increasing toward viewer-left on
this donor's +Y front face. Original directional glyphs require a horizontal
UV reversal on that outside face. R126 corrects the two crosses and Chi-Rho;
approved stripes and crescent/star are deliberately unchanged. A close front
review caught the mirrored Rho, so the corrected preview is inspected against
the original PNG, not just numerical bounds.

The Chi-Rho's exact ink silhouette is checked against actual leather-face edges,
requiring at least 8 mm clearance. This disproved a visual suspicion of clipping:
the original uniform 0.70 m image placement at Z=-0.18 m fits with about 28 mm
minimum clearance. Its original size/position are retained, correcting only
orientation and boss removal. The rejected smaller-size trial/failed assumed-RED
assertion log remain in the diagnostic history; no clipping defect is claimed.

## Boss removal without damaging the shield

`adapter.py` wraps the immutable R125 shader adapter. A named Geometry Nodes
modifier removes only faces with boss material index zero for non-stripes.
For stripes, it passes the original mesh through. The unmodified base mesh,
material indices, UVs, skinning, mount, back pad, straps and rim remain available.

The donor leather albedo contains a pale untextured circular island beneath the
boss. Simply hiding the metal leaves that mark. An isolated material-ID render
proved it is still the leather face, not a hole or exposed padding. R126 patches
that island **in the 3D shader**, using the original leather UV and nearby grain,
before tint/paint. No source texture or rendered sprite pixels are edited.
The patch is disabled for the approved stripes.

Geometry checks on all nine retained patterns require zero evaluated boss faces
for every non-stripe, the original boss for all four stripes, and unchanged
front/back/rim/pad/strap face counts. The corrected 3D mask round trip preserves
original polygon material indices. Saved-pose body geometry, rigs and original
source materials/source file bytes are checked unchanged. These checks do not
claim complete-bank or live palette acceptance.

## Evidence and reproduction

- `review/crosses_and_gold_chi_review.png`: first three patterns, direct shield
  views above the current equipped-body three-quarter views.
- `evidence/review_receipt.json`: exact source/hash, all nine boss tests,
  source-preservation checks and six final render hashes.
- `evidence/review_history.json`: preserved R125 rejected/approved boundaries,
  intermediate under-boss and direction findings and current author-review state.
- `C:/CodexArtReviews/vanguard-r126/diagnostic/`: original extracted packed
  textures, material-ID proof and rejected intermediate images/receipts.

Use Python `prepare.py`, then Blender 4.4 headless:

```powershell
& 'C:/Program Files/Blender Foundation/Blender 4.4/blender.exe' --factory-startup -b -t 2 --python-exit-code 1 --python art/vanguard/appearance_r126/render.py
& 'C:/Users/danjo/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe' art/vanguard/appearance_r126/compose.py
```

CUDA/current Hoplite lighting/current approved R105 equipped rest are reused.
Outputs go to C: review scratch, never the live game. A production exporter must
use this adapter, call `set_pattern()` per retained entry and preserve the
existing in-place mask renderer; no obsolete R125 duplicate or white Chi-Rho
selection is allowed. Material/boss previews need the author's review before a
complete atlas/variant allocator/export/install. Existing walk/sprint candidate
and other unfinished Vanguard work remain separate and unchanged.
