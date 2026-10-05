# R46 team-coloured lance ornaments, first static pass, 2026-10-05

Author: "I need a team colored ornament or pennons on the spear of some sort
that's Arabic, maybe more than one different kind we can use for variants."
Mamluk lancers carried pennons for identification and signalling
([Seven Swords, Mamluk cavalry](https://sevenswords.uk/mamluk-cavalry-elite-horsemen-of-the-islamic-world/));
the shapes here are original, not copies of a specific surviving pennon.

Three render-time variants on the R42 gold-trim lance (`pennons.py`), every one
below the lower socket collar (local z 2.565):

- **A swallow-tailed pennon** 0.30 x 0.62 m: team field, ivory hoist band with
  four gold eight-point stars (khatam), gold edge line, two gold shaft bindings.
- **B long streamer** 0.26 x 1.00 m, straight top edge tapering to a point: team
  field, ivory centre stripe of gold lozenges, gold hoist binding.
- **C silk tassel** 0.19 m: team strands under a gold knop and wrap on a cord.

Team colour is an RGB node `Pennon_Team_Color` starting at the costume red, so
`../design_r43/team_tint.py` tints it like the cloth (0.76, game palettes).
Ivory and gold thread are the costume's R18 accents; the fabric carries the
packed R17 weave. Shapes were procedural waves, not simulated.

Author on these: "Excellent, I like both. Make them a bit bigger, especially
the tassel one, and they must have cloth physics." Superseded by R47.

Boards on D: `design_r46/{A_swallowtail,B_streamer,C_tassel}_all_palettes.jpg`
and `ornaments_mounted_red.jpg`. No scene saved, nothing installed.
