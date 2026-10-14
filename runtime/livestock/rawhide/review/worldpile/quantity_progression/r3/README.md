# Rawhide quantities 1–4, lighter review

This is the author's requested visual handoff: one, two, and three *loose*
folded hides; the fourth hide completes one wrapped, twine-tied parcel. All
four sources have been lightened. The 2- and 3-hide views now use separate
source images so the loose layers can be counted, instead of repeatedly
overlaying the same tiny sprite.

- `rawhide_1_to_4_detail.png`: clear source-art comparison at proportional
  sizes. Use this to review the count, material, and wrapping.
- `rawhide_1_to_4.png`: the same four states downsampled to proposed native
  widths of 16, 18, 21, and 24 px, then nearest-neighbor magnified. The
  four-hide rope is faint at this size and still needs in-game review.
- `rawhide_progression_review.png`: speculative 1–48 arrangement on the same
  technical four-tile guide used in `r2`. This is not a verified in-game
  Stockpile rendering.

The four transparent PNG sources in this folder were edited/generated with
the built-in image tool from the `r2` loose hide and approved tan parcel.
Prompt intent: preserve the pale, textured rawhide and 3/4 isometric angle;
show exactly 1/2/3 untied, distinguishable hides; preserve wrapping and twine
only for the four-hide parcel. `build_four_tile_review.py` merely lays out and
downsamples these sources for review. Rebuild with:

```powershell
py -3 runtime/livestock/rawhide/review/worldpile/quantity_progression/r3/build_four_tile_review.py `
  --out runtime/livestock/rawhide/review/worldpile/quantity_progression/r3/rawhide_progression_review.png
```

Nothing here is installed. Native quartet placement, count mapping, pivots,
shadows, and game-scale visual fit remain unverified.
