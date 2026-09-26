# Imperial Garrison recruitment strip concept

`imperial_garrison_recruitment_strip.png` is the author's accepted placeholder,
an original, transparent-edge RGBA image for **only** the troop recruitment strip. It is **1124 × 390 px** at the
native UI art scale. The eight troop openings use the Bedouin panel's **140 px
pitch**, with centers at **x = 70, 210, 350, 490, 630, 770, 910, 1050**. A
single recessed equipment compartment sits directly below each troop opening;
the pockets are blank so game-drawn physical-goods icons can be placed over them.
Gold remains in the native top cost text, not in this equipment row.

The upper troop recesses occupy approximately **y = 63–280**. The dividing
cornice is at **y = 275–290**. The lower equipment row runs from **y = 291–389**.
Outside the crenellations above y = 38 the PNG is transparent; the masonry and
recesses are opaque. The right edge at **x = 1124** is the handoff to the game's
existing detail / AIV / player-render area. Use the PNG as an overlay for the
left strip only; leave all surrounding GUI elements, positions, controls, and
the right window as drawn by the game.

The runtime implementation overlays the European Crusader **Barracks** host
(`HUD_Buildings.RefBarracksPanel`, `UI-HUD 005`) at **562 × 195 logical pixels**.
It borrows Bedouin's eight-bay spacing while preserving the Barracks' right
238 logical pixels, which differ from the Bedouin right panel. It temporarily
clips the original Barracks frame to x = 562–800, so native art cannot show
through the transparent crenel gaps, then restores its original clip.

`runtime/preview/src/ImperialGarrisonLayout.cs` defines the eight slot keys,
order, hitboxes, and physical-goods requirements. Changing a slot's order or
provisional cost affects this catalog, not the PNG. Only Hoplite, Cataphract,
and Border Rider physical-goods requirements are settled; the remaining
requirements are provisional. The runtime resolves bow, spear, sword, mace,
leather, heavy armour, horse, and pitch through native Noesis resources. A
missing resource leaves only that icon blank.

`runtime/preview/src/ImperialGarrisonStrip.cs` stays dormant until the building
implementation calls `ImperialGarrisonUiBridge.Register` with an **exact live
Garrison ID predicate**, `canRecruit`, `recruit`, and `hover` callbacks. Its
optional portrait callback supplies team-aware unit portraits; empty arches
remain blank until supplied. Call `Clear` on teardown. Callbacks run on the
Unity/Noesis update thread. The building route must present the normal native
Barracks HUD; the strip does not force panel visibility or change its text,
help command, or right detail. The route should use the `hover` callback to
populate the native top cost/name text and `canRecruit`/`recruit` for actual
payments and unit creation. Deselection, HUD rebuild, or bridge replacement
sends one hover-leave callback and clears cached portraits. The preview
installer stages this PNG beside the plugin at
`ui/imperial_garrison_recruitment_strip.png`; its whole-directory
rollback includes the asset. The source change is not installed yet.

The sibling `RangerHudAdapter` treats every `STRUCT_BARRACKS_STONE` as a Ranger
Barracks and can overlay this same native panel. Integration must either use
a distinct building carrier/type for the Imperial Garrison or explicitly
exclude exact Garrison identities from the Ranger adapter before registering
this bridge. This strip does not alter or arbitrate the Ranger adapter.

While active, the decorator hides the seven native recruit buttons, seven
portraits, and seven rally buttons; it disables hit testing on the recruit and
rally buttons and eighteen native goods images, then raises the native help
button above its art. It
restores every changed property when selection changes or the HUD rebuilds.
Native goods/count Opacity bindings and all top text/help/right children stay
intact. Runtime compositing and game interactions still need in-game QA once
the exact building route is ready; no game has been launched for this scaffold.

`draw_recruitment_strip.py` deterministically generates every pixel with
Pillow. It does not read or embed native game images. Run it with:

```powershell
py -3 art/ui/imperial_garrison/draw_recruitment_strip.py
```

The script also writes `recruitment_strip_800x195_review.png`, an 800 × 195
logical-scale preview with this strip occupying the left 562 × 195 px and the
right region transparent. The full-size PNG is the 1:1 preview and source art.
This art is the accepted placeholder; runtime behavior is prepared for the
separate building and recruitment integration.
