# Rawhide Stockpile-square review, quantities 1–48

> **Rejected review:** The author correctly identified that this treated the
> four native tile images as alternatives instead of adjoining pieces of one
> pile. Use [`r11`](../r11/README.md), which builds the whole pile and cuts it
> into four interlocking tile sprites.

This replaces the rejected `r9` bare-ground mockup. Each proposed quantity is
now **one resource sprite on one native Stockpile-square base**, following the
structure visible in extracted `tile_goods` sprites. It is an art and layout
preview, not an installed game render or a verified native count-to-frame map.

The 1–3 loose hides come from the approved `r8` forms. The approved first hide
is SHA-256 checked. The tied four-hide parcel is the approved light-tan `r4`
source. At game size, loose hides are 32 pixels wide, the parcel 38 pixels;
the former `r9` preview used 16 and 24 pixels. Color detail is sharpened after
downscaling, while alpha/frayed edges remain unchanged. Complete bundles of
four build a compact layered pile through 36; 37–48 add loose hides on top.

`preview_stockpile_tiles.py` reads native bases `tile_goods 005`–`008` only
from the local extraction. It generates review images in the ignored
`_work/rawhide-stockpile-r10/` folder; Firefly sprite pixels are not committed
as project art. Run from the repository root:

```powershell
py -3 runtime/livestock/rawhide/review/worldpile/quantity_progression/r10/preview_stockpile_tiles.py
```

Review `rawhide_stockpile_1_to_48.gif`, both `stockpile_counts_*.png` sheets,
and `native_base_variants.png`. `screenshot_mockup_01/04/36/48.png` places the
proposed tile near existing goods in a real SHCDE screenshot for scale. It does
not demonstrate the actual game choosing that placement. Four different base
shapes are visible in `native_base_variants.png`; exact per-square usage,
sprite pivots and the game's quantity mapping remain to be verified before
exporting an atlas or installing anything.
