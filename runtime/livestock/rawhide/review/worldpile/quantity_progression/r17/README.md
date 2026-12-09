# Rawhide Stockpile quarter-centering trial, r17

**Status: superseded after author feedback.** The author found that the added
shadow beneath stacked hides did not match the native goods, and that the
individual hides left too much of each Stockpile quarter uncovered. The
no-extra-shadow, larger-hide trial is in `../r18/`. The author
rejected r16's appearance, then specifically noted that some hides were not
centered on their Stockpile quarters and asked for a correction. r17 preserves
the r15 hide sources and r16 native floor/contact height. It centers the
visible alpha mass of each hide or stack on its **own** native tile center:
back 64, left 32, right 96, front 64 in the four-tile composite. r16 placed
the side piles at 41 and 87, nine pixels inward. r17 also omits the added
shadow when a tile holds just one hide, as the author requested.

The script checks all 48 quantities, the four 64-pixel sprite widths,
per-tile visible centroid placement and exact native-floor-plus-hide pixels
for each single-hide tile. It records source and floor hashes in `receipt.json`.
These are geometry and reproducibility checks, **not visual approval**. No
game asset or runtime has been changed or installed.

After the repository's required retention and free-space preflight, reproduce
from its root with Python, Pillow and NumPy:

```powershell
python runtime/livestock/rawhide/review/worldpile/quantity_progression/r17/center_on_native_quarters.py
```

The only generated PNGs go to disposable
`C:\CodexArtReviews\shcde-byzantine-rawhide-centered-r17`:

- `centered_1_to_48.png`: six quantities at native and 3x size beside native
  wood, stone, iron and pitch.
- `placement_before_after.png`: r16 against r17 at 4 and 48 hides.

The images expire under the 24-hour art-review rule. The source and receipt
remain in Git. Even if the placement is approved, the earlier criticisms of
hide clarity, lighting and Stockpile integration remain open until separately
reviewed in-game.
