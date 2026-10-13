# Rawhide world pile (review candidate)

`stacked_hide_source_v2.png` is a transparent, freestanding stack of folded hides. It has no pallet, planks or other base. The stack and its contact shadow are the whole sprite.

`render_worldpile.py` crops the source's transparent margins and makes a 64 × 40 game-scale candidate. The ground footprint is one 64 × 32 Stockpile cell; the extra eight pixels show the height of the pile. `stacked_hide_tile_v2.png` is the candidate sprite. The cluster and comparison PNGs are **previews only**, using read-only native `tile_goods` references. Native references are deliberately not copied into this directory.

To regenerate the candidate and previews from the frozen source:

```powershell
py -3 runtime/livestock/rawhide/review/worldpile/render_worldpile.py --native art/medium_armor/_native/armory
```

The native reference directory is produced locally by `art/medium_armor/extract_armory.py`. This art is not yet assigned to a game goods tile or installed; the stockpile render hook and its pivot need separate verification. The previous pallet version was rejected by the author and is excluded from this candidate.
