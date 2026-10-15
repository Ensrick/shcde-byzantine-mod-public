# Isolated Stockpile quantity comparison

**For actual four-tile assembly, see**
[`../native_four_tile_method/README.md`](../native_four_tile_method/README.md).
The r11/r12 Rawhide constructions were rejected; they do not reproduce the
native piles. The count-to-visual-stage mapping remains unverified.

> **Rejected review v1 (2026-10-14):** This page and `build_review.py` preserve
> the original source/attempt for diagnosis. The author rejected its occupancy:
> a single hide filled far too much of the four-tile Stockpile footprint.
> It also displayed only the fourth sprite of each native four-sprite group,
> which is **not a verified complete world pile**. Do not use its sheet as a
> native layout reference. The corrected Rawhide-only proposal is in
> [`r2/README.md`](r2/README.md).

This is a **PROPOSED art review**, not an installed Stockpile render. It shows the
goods themselves on a neutral background, without a fabricated Stockpile floor.
`rawhide_density_source.png` is an image-edited six-stage continuation of the
approved direction in `../stacked_hide_source_v3.png`; neither image proves how
native good 5 (cow hides/Rawhide) is drawn in the game world.

The extracted native `tile_goods` atlas has four sprites per visual level. For
this isolated comparison, the script takes the fourth, whole-pile sprite and
orders the levels from sparse to full. The source spans are Wood 009–200 (48
levels), Stone 265–456 (48), Iron 713–904 (48), and Pitch 201–260 (15). The
[community storage guide](https://steamcommunity.com/sharedfiles/filedetails/?id=3542689162)
reports 48 units per Wood, Stone, Iron and Pitch pile. The 48-step Wood/Stone/Iron
atlas sequence is consistent with that count, but the precise **game
count-to-sprite mapping has not been verified**. Pitch has only 15 distinct atlas
levels: `build_review.py` interpolates them across the 1–48 labels solely to
compare appearance, not as a claim about the game's actual change thresholds.

Rawhide uses six deliberately proposed density ranges: 1–2, 3–5, 6–10, 11–20,
21–40 and 41–48. These are art review labels, not final inventory rules. The
single-hide image is narrower in height than the full pile while each remains a
64-pixel-wide sprite. The source sheet contains no pallets, ground or numbers.

Regenerate the private contact sheets from the local native extraction:

```powershell
py -3 runtime/livestock/rawhide/review/worldpile/quantity_progression/build_review.py `
  --native art/medium_armor/_native/armory `
  --out _work/rawhide-stockpile-quantity
```

This writes `quantity_overview.png` plus four complete native-level sheets to an
ignored work folder. Native game images are read locally and are not added to
this repository. No game assets, Stockpile placement logic or shared installation
are changed. The next production gate is to verify the amount-to-sprite map and
good-5 world representation in the author's game, then prepare the Rawhide
levels in the exact native format/pivot if the art is accepted.
