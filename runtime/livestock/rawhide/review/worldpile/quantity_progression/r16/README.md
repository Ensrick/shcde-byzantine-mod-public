# Rawhide Stockpile contact correction, r16

**Status: offline visual candidate; author review pending.** The author
rejected r15 because its hides looked as though they floated above the
Stockpile. No r15 sprites were installed, so there is no installed version or
game-session log to preserve. The exact r15 source script remains in the
repository; the new comparison reconstructs that baseline in
`contact_before_after.png` in the disposable review directory.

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
only the author's visual review can decide whether the pile now looks grounded.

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
