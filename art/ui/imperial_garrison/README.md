# Imperial Garrison recruitment strip concept

`imperial_garrison_recruitment_strip.png` is the author's accepted placeholder,
an original, transparent-edge RGBA image for **only** the troop recruitment strip. It is **1124 × 390 px** at the
native UI art scale. The eight troop openings use the Bedouin panel's **140 px
pitch**, with centers at **x = 70, 210, 350, 490, 630, 770, 910, 1050**. A
single recessed equipment compartment sits directly below each troop opening;
the pockets are blank so game-drawn weapon, armour, horse, gold, or resource
icons can be placed over them.

The upper troop recesses occupy approximately **y = 63–280**. The dividing
cornice is at **y = 275–290**. The lower equipment row runs from **y = 291–389**.
Outside the crenellations above y = 38 the PNG is transparent; the masonry and
recesses are opaque. The right edge at **x = 1124** is the handoff to the game's
existing detail / AIV / player-render area. Use the PNG as an overlay for the
left strip only; leave all surrounding GUI elements, positions, controls, and
the right window as drawn by the game.

When overlaying the Bedouin host panel, mask or clip the host frame's **left
562 logical pixels** while the Imperial Garrison is selected. Otherwise its
tent art will show through the transparent gaps between these crenellations.
Preserve its right 238 logical pixels and restore the original clip afterward.

`draw_recruitment_strip.py` deterministically generates every pixel with
Pillow. It does not read or embed native game images. Run it with:

```powershell
py -3 art/ui/imperial_garrison/draw_recruitment_strip.py
```

The script also writes `recruitment_strip_800x195_review.png`, an 800 × 195
logical-scale preview with this strip occupying the left 562 × 195 px and the
right region transparent. The full-size PNG is the 1:1 preview and source art.
This art is a placeholder; runtime UI placement is the next step. Preserve the
surrounding native GUI and replace only this left recruitment strip.
