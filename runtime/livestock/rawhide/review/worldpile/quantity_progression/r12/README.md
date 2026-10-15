# Rawhide stockpile preview r12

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
