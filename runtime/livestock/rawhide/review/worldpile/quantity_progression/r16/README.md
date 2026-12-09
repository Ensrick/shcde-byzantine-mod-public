# Rawhide Stockpile contact correction, r16

**Status: rejected by the author on 2026-12-09.** The author said the r16
result "looks bad" and that a shadow beneath an unstacked hide is unnecessary.
The author also found that some hides are not centered within their individual
Stockpile quarters. The left and right hide image centers are 9 pixels inward
from their native tile centers; see the linked investigation for the measured
coordinates. This is a source-placement defect, not merely a lighting issue.
The earlier r15 also looked as though the hides floated above the Stockpile.
Neither r15 nor r16 was installed, so there is no installed version or game
session log for these trials. The source scripts and receipts remain frozen as
reproducible failed candidates; do not promote or regenerate them as the next
art direction. The alternative workflow investigation is in
[XCARA_RESOURCE_ART_RESEARCH_2026-12-09.md](../../XCARA_RESOURCE_ART_RESEARCH_2026-12-09.md).

The r15 script set each sheet's front tip 8/10/10/13 pixels above the native
back/left/right/front sprite's bottom pivot. A broad oval shadow sat mostly
behind the opaque canvas, making the canvas look like a raised separate slab.
This r16 trial moves those tips to 5/5/5/6 pixels above the pivot, at the
visually inspected front lip of the native tile. It paints a one- to two-pixel
shadow from the **actual canvas silhouette** immediately behind the sheet,
including its irregular edges. This is a targeted visual hypothesis, not a
measured in-game ground height.

The four `hide_*.png` sources, their r15 grading, the four independent native
tile sprites, depth order, 64-pixel width, bottom pivots and four-stacks-of-12
quantity rule are unchanged. No native Stockpile art is edited. The script
checks that all 48 quantities differ and that each tile keeps its native
width. The [receipt](receipt.json) records source and floor hashes plus the
old/new pivot clearances. These checks establish repeatability and geometry;
only the author's visual review can decide whether the pile looks grounded. The
author rejected this visual result, so these numerical checks did not establish
acceptable art.

Reproduce from the repository root with a local Python environment containing
Pillow and NumPy, after the required storage maintenance preflight:

```powershell
python runtime/livestock/rawhide/review/worldpile/quantity_progression/r16/contact_on_native_floor.py
```

The script writes only two disposable PNGs to
`C:\CodexArtReviews\shcde-byzantine-rawhide-contact-r16`:

- `contact_1_to_48.png` — six quantities at native and 3x size beside native
  wood, stone, iron and pitch.
- `contact_before_after.png` — r15 and r16 at four and 48 hides.

Those PNGs expire under the 24-hour review-retention rule. The script and
receipt remain in the repository so they can be regenerated. This candidate
does not establish the game's quantity-to-stage mapping or import path and
has not been installed or tested in-game.
