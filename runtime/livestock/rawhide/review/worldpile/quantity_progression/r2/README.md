# Rawhide quantity art proposal, second review

The author rejected the prior sheet because one Rawhide occupied too much of
the four-tile Stockpile footprint. This review preserves that attempt in the
parent directory and makes the new version separately. Nothing here is
installed in the game.

## Quantity language

- 1–3: loose, identical folded raw hides. Each added hide overlaps the others.
  At three, the visible width is 21 native pixels, just shy of the 24-pixel
  wrapped parcel.
- 4: four hides form one thick parcel, fully wrapped on all sides in a lighter
  tan hide and bound with twine. The contents are concealed by the wrapper.
- 5–36: one new parcel for each complete group of four; any 1–3 remainder
  remains loose. Nine parcels at 36 form a neat 3×3 projected arrangement.
- 37–48: retain nine tidy parcels, then heap the extra 1–12 untied hides on
  top. This is deliberately less orderly than the base.

`folded_hide_token.png` is the loose-hide source. `four_hide_parcel_tan.png` is
the wrapped parcel source. Both came from built-in image generation, with the
parcel edited from the loose-hide source; they are **new art proposals**, not
native Firefly goods. `build_four_tile_review.py` downscales them to 16×12 and
24×19 native pixels, composes the above quantities, and checks that the width
of three loose hides is within four pixels of the bundle but remains smaller.

The review artifacts are [`rawhide_1_to_4.png`](rawhide_1_to_4.png) for the
early handoff and [`rawhide_progression_review.png`](rawhide_progression_review.png)
for counts 1–48 at twice native display size. The diamond in the latter is a
**technical four-tile guide**, not Stockpile floor art. Generate both with:

```powershell
py -3 runtime/livestock/rawhide/review/worldpile/quantity_progression/r2/build_four_tile_review.py `
  --out runtime/livestock/rawhide/review/worldpile/quantity_progression/r2/rawhide_progression_review.png
```

The earlier native-comparison layout is withdrawn. `tile_goods` entries appear
in groups of four, and one image alone does not establish the rendered pile.
The atlas group-to-tile placement, count-to-frame mapping, good-5 world format,
pivots, shadows and in-game visual fit all still require verification before
this concept can be converted to production sprites. The source is committed
for repeatable review; no game assets or Stockpile logic have been changed.
