# Rawhide stockpile preview r12

> **Rejected after review.** The four artificial pieces do not form a
> coherent stockpile image, and the loose hides still read as floating or
> indistinct. Do not use this preview or its script as a native stockpile
> layout reference or as game-ready art. Refer instead to the actual SHCDE
> screenshot at `../../actual_shcde_stockpile_reference_20260924.png`.

This revision addresses the r11 review: the loose hides appeared to hover,
and the four-hide parcels merged into a pale, indistinct surface.

The full pile is composed on the same four native Stockpile tile positions as
r11 and is cut into four seam-matching 64-pixel sprites only after composition.
The approved first hide and tied four-hide parcel sources are unchanged.

Changes:

- Loose hides above quantity 36 are painted *after* the parcels, seated lower,
  and given stronger contact shadows. A rendering assertion requires each to
  overlap the pile beneath it by at least ten opaque pixels.
- The parcel's midtone folds and lower sidewalls are darker, while its tan
  highlights remain. Warmth is increased so the bundles read against the
  pale stockpile stones at native game size.
- All 48 quantities must remain visually distinct. The four cut sprites must
  reassemble pixel-for-pixel into the original whole pile.

Run from the repository root:

```powershell
py -3 runtime/livestock/rawhide/review/worldpile/quantity_progression/r12/preview_grounded_stack.py
```

The script writes the GIF, contact sheets, and cut-and-join proofs to ignored
`_work/rawhide-stockpile-r12/`. This is an **offline art preview**; no game
assets are installed and the game's exact frame and quantity mapping still
need verification before an atlas can be shipped.
