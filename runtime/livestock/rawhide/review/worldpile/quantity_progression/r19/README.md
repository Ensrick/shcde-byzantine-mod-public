# Rawhide desert-sun tone trial, r19

**Status: provisionally accepted for the offline prototype.** On 2026-12-09,
after seeing the r19 review, the author said, "that'll do for now." This is
approval to carry this look into the next prototype step, not approval of
in-game pixels or a completed import. The author
accepted that r18's larger, centered, no-added-shadow layout is better, but
found the hides bright and washed out. This r19 trial changes **only the
color grade of the four hide sources** at 58 x 29 pixels. It darkens
midtones and texture creases, retains direct upper-left highlights, increases
local contrast and restores a little warm color. The native floor, source
alpha silhouettes, 2x2 positions, quantity rule and no-shadow tile composite
are unchanged.

`desert_sun_grade.py` records the seven grade parameters and each source's
alpha-weighted luminance mean and standard deviation before/after in
`receipt.json`. It rejects a source whose visible alpha changes, whose mean
brightness fails to decrease or whose texture contrast fails to increase.
The r18 geometry verification still checks all 48 quantities and 192 native
floor-plus-hide tile composites. These checks show the edit's scope, not
visual acceptance.

After the required art-review retention and free-space preflight, run from
the repository root with Python, Pillow and NumPy:

```powershell
python runtime/livestock/rawhide/review/worldpile/quantity_progression/r19/desert_sun_grade.py
```

The two disposable review images go under
`C:\CodexArtReviews\shcde-byzantine-rawhide-sun-r19`:

- `desert_sun_1_to_48.png`: six quantities beside unaltered native goods.
- `tone_before_after.png`: r18/r19 at four and 48 hides.

No game asset or runtime is changed. In-game import, native-scale comparison
inside SHCDE and final author visual approval remain open.
