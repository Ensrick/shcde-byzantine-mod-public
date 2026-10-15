# Rawhide 1–48, game-scale screenshot mockup

> **Rejected review:** The author correctly pointed out that this floats goods
> on bare ground. Native resource art includes a Stockpile-square base. Use
> [`r10`](../r10/README.md) for the corrected one-square-per-pile review.

This shows **all 48 counts** using the latest accepted art direction, in a real
SHCDE screenshot for visual scale. It is a screenshot composite, not an
installed or captured Rawhide Stockpile. The game does not yet have this
count-to-sprite mapping, good-5 tile assignment, or verified pivots.

The script reads the actual screenshot in the parent `worldpile` folder,
three distinct loose-hide sources in `r8`, and the approved light-tan wrapped
four-hide parcel in `r4`. The locked-in first hide is SHA-256 checked. Each
single hide is proposed at 16 pixels wide; parcels are 24 pixels wide. The
placement occupies approximately the span of four native 64×32 resource
cells. The pile is placed in clear terrain above the existing flag so that
none of the screenshot's native stockpile goods are painted over.

Quantity proposal:

- 1–3: one, two, or three loose hides with distinct edge/texture variants.
- 4–36: each complete group of four becomes one tied parcel, building a neat
  projected 3×3 base of nine parcels; the next 1–3 hides remain loose.
- 37–48: keep nine parcels as the base and heap the extra 1–12 *loose* hides
  above them, as requested. No tenth parcel is introduced.

Files to review:

- `rawhide_1_to_48_closeup.gif`: all 48 transitions, screenshot pixels enlarged
  four times for inspection; the art itself remains at game scale.
- `rawhide_1_to_48_game_mockup.gif`: all 48 transitions at screenshot scale.
- `counts_01_to_24.png` and `counts_25_to_48.png`: numbered contact sheets of
  every step, screenshot crop enlarged twice.
- `game_mockup_01.png`, `04`, `36`, and `48`: useful full-context stills; the
  other numbered stills are intermediate QA checkpoints.

Run `py -3 preview_1_to_48.py` from this directory to regenerate. Adjacent
counts were checked to produce distinct proposed pile pixels. The native
quartet-to-tile layout, good-5 world rendering, shadows, count mapping, and
final in-game legibility require implementation and a game test. This script
does not launch or alter the game or shared installation.
