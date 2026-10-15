# Rawhide world pile (review candidates)

**Native layout authority:** [native_four_tile_method/README.md](native_four_tile_method/README.md)
reconstructs unaltered Wood/Stone/Iron/Pitch four-sprite groups and checks Wood
and Stone against the actual game screenshot at native scale. Use its four
tile roles, anchors and depth order for new Rawhide art. The later r11/r12
quantity mockups were rejected and are not native layout references.

## Current art candidate: v3

`stacked_hide_source_v3.png` contains five thick, squared folded animal hides. The matte brown surfaces have natural streaked patterning rather than cow spots, with modest frayed and torn edges. The source has no personal pallet or loose planks. `stacked_hide_tile_v3.png` is the 64 × 40 game-scale sprite with a one-cell 64 × 32 ground footprint.

**Do not use `stockpile_broad_v3_review.png` or `stockpile_broad_v3_game_scale.png` as game references.** The author rejected that synthetic layout. It incorrectly treated native `tile_goods 005` (a resource graphic) as an empty Stockpile floor and arranged resource sprites as a flat tiled platform. The earlier v2 cluster/comparison images are similarly only sprite samples, not actual Stockpile layouts.

`actual_shcde_stockpile_reference_20260924.png` is cropped from the author's existing SHCDE Steam screenshot `20260924124215_1.jpg`, pixels 1550,810 to 2290,1230. It shows the real nearby stone, wood, baskets, barrels and other goods piled upward on the terrain. Use this as the visual reference for height, spacing and occlusion. It does **not** show rawhide in-game.

To reproduce the standalone v3 rawhide tile:

```powershell
py -3 runtime/livestock/rawhide/review/worldpile/render_stockpile_v3.py
```

The v3 art is review-only. It is not currently an accurate in-context preview. Game goods-tile assignment, count-based growth, pivot, occlusion and its correct scale against those tall native resource stacks still need runtime verification. No game files were installed for this preview.

## Earlier v2 comparison

`stacked_hide_source_v2.png` is a transparent, freestanding stack of folded hides. It has no pallet, planks or other base. The stack and its contact shadow are the whole sprite.

`render_worldpile.py` crops the source's transparent margins and makes a 64 × 40 game-scale candidate. The ground footprint is one 64 × 32 Stockpile cell; the extra eight pixels show the height of the pile. `stacked_hide_tile_v2.png` is the candidate sprite. The cluster and comparison PNGs are **previews only**, using read-only native `tile_goods` references. Native references are deliberately not copied into this directory.

To regenerate the candidate and previews from the frozen source:

```powershell
py -3 runtime/livestock/rawhide/review/worldpile/render_worldpile.py --native art/medium_armor/_native/armory
```

The native reference directory is produced locally by `art/medium_armor/extract_armory.py`. This art is not yet assigned to a game goods tile or installed; the stockpile render hook and its pivot need separate verification. The previous pallet version was rejected by the author and is excluded from this candidate.
