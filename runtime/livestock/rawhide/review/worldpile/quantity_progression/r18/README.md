# Rawhide Stockpile full-quarter, no-added-shadow trial, r18

**Status: superseded after author color feedback.** The author said this
no-added-shadow layout is better, but its hides look too bright and washed
out; they need contrast like stark desert sunlight. The color-only trial is
in `../r19/`. The author
found r17's stacked shadow unlike the native resources, and said the hides
should use more of their stockpile quarters. This trial removes **all**
synthetic shadow pixels. Every tile is composited only from its untouched
native floor sprite and hide art. It keeps r17's per-quarter centering and
contact height.

Individual hides are resized **directly from the preserved high-resolution
sources** to 58 x 29 pixels, versus r17's 44 x 23. Their width is 90.6% of
the native 64-pixel tile, leaving only a narrow natural edge. The layer
stagger can take a stacked hide to 60 pixels. A 60-pixel source was rejected
by the centered-tile bounds guard. Unlike Pitch pots, broad flat
hides should use nearly the whole tile surface, as wood, stone and iron do.

The script verifies all 48 quantities, four tile widths, visible centering
within 0.5 pixel, and 192 individual tile composites that equal native floor
plus hide art **with no other painted pixels**. The source and floor hashes
are in `receipt.json`. These checks are not visual approval or game integration.

After required art-review retention and free-space preflight, run from the
repository root with Python, Pillow and NumPy:

```powershell
python runtime/livestock/rawhide/review/worldpile/quantity_progression/r18/no_added_shadow_full_quarters.py
```

Two disposable PNGs are written under
`C:\CodexArtReviews\shcde-byzantine-rawhide-full-r18`:

- `full_quarters_1_to_48.png`: native and 3x views of six quantities beside
  native wood, stone, iron and pitch.
- `larger_no_shadow_before_after.png`: r17/r18 comparison at four and 48 hides.

This is an offline appearance proposal. The art still requires the author's
visual verdict and an in-game import path before it could be used in SHCDE.
