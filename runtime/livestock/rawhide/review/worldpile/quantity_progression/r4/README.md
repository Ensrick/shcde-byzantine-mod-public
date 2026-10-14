# Rawhide 1–4: distinct loose hides

This revises the two- and three-hide sources after the author noted that the
previous layers looked like carbon copies, and that three could read as one
large folded hide. The approved single hide and four-hide tied parcel are
unchanged from `r3`.

The new two-hide stack has separate top and lower shapes and different fold
patterns. The new three-hide stack staggers top, middle, and bottom, with
their own visible near edges and creases. Both remain untied. Only the
four-hide parcel has a wrapper and twine.

- `rawhide_1_to_4_detail.png`: high-resolution comparison at proportional
  sizes; use this to judge the distinct pieces.
- `rawhide_1_to_4.png`: proposed 16/18/21/24-pixel width game-scale views,
  magnified with nearest-neighbor filtering.
- `rawhide_progression_review.png`: speculative quantity progression on a
  technical four-tile guide, not a verified game rendering.

The transparent source PNGs were generated/edited with the built-in image
tool using the preceding iteration as reference. `build_four_tile_review.py`
only crops, downsamples, and arranges them for review. Rebuild with:

```powershell
py -3 runtime/livestock/rawhide/review/worldpile/quantity_progression/r4/build_four_tile_review.py `
  --out runtime/livestock/rawhide/review/worldpile/quantity_progression/r4/rawhide_progression_review.png
```

No game assets are installed. Native Stockpile positioning, count mapping,
pivots, shadows, and readability in the game remain unverified.
