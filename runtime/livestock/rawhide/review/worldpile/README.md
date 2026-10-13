# Rawhide world pile (review candidates)

## Current candidate: v3

`stacked_hide_source_v3.png` contains five thick, squared folded animal hides. The matte brown surfaces have natural streaked patterning rather than cow spots, with modest frayed and torn edges. The source has no personal pallet or loose planks. `stacked_hide_tile_v3.png` is the 64 × 40 game-scale sprite with a one-cell 64 × 32 ground footprint.

`stockpile_broad_v3_review.png` shows four rawhide piles forming a 2 × 2 square within a larger 6 × 4 Stockpile. Every neighboring resource tile and the shared Stockpile floor come from locally extracted native `tile_goods` sprites. This is a hand-arranged visual comparison using native cells, **not** a screenshot or verified game placement. The native images remain in their ignored extraction directory and are not shipped here.

To reproduce the current tile and preview:

```powershell
py -3 runtime/livestock/rawhide/review/worldpile/render_stockpile_v3.py --native art/medium_armor/_native/armory
```

The v3 art is review-only. Game goods-tile assignment, count-based growth, pivot and occlusion still need runtime verification. No game files were installed for this preview.

## Earlier v2 comparison

`stacked_hide_source_v2.png` is a transparent, freestanding stack of folded hides. It has no pallet, planks or other base. The stack and its contact shadow are the whole sprite.

`render_worldpile.py` crops the source's transparent margins and makes a 64 × 40 game-scale candidate. The ground footprint is one 64 × 32 Stockpile cell; the extra eight pixels show the height of the pile. `stacked_hide_tile_v2.png` is the candidate sprite. The cluster and comparison PNGs are **previews only**, using read-only native `tile_goods` references. Native references are deliberately not copied into this directory.

To regenerate the candidate and previews from the frozen source:

```powershell
py -3 runtime/livestock/rawhide/review/worldpile/render_worldpile.py --native art/medium_armor/_native/armory
```

The native reference directory is produced locally by `art/medium_armor/extract_armory.py`. This art is not yet assigned to a game goods tile or installed; the stockpile render hook and its pivot need separate verification. The previous pallet version was rejected by the author and is excluded from this candidate.
