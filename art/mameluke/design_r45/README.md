# R45 rare fire-gilded armour, 2026-10-05

Author, after rejecting the R44 team-coloured armour: keep the existing armour
finishes, let the team-coloured cloth contrast with them, and vary gold/silver
trim at recruitment. New finish: "a brassy gold variant for fire-gilded armor
that's somewhat rare like we do for cataphracts", "a bit desaturated so the
gold lining still stands out". The Cataphract's gold lamellar is one in seven
(8 of its 56-card cycle); the Mameluke's rarity is not yet set.

Render-time preview on the R42 gold-trim scene (lance, sheathed sabre). Ten
of the eleven armour constants R43 identified (rider lamellar, horse barding,
limb plates, helmet base-metal bands) take one fixed gilded palette, the same
for every team. The shield field keeps the base darker ruddy, as the
Cataphract's gold leaves its shield alone, so the gold eagles stay readable.
Team cloth keeps R43's game-palette tint at 0.76, so all eight palettes show.

| Plate constant | sRGB |
|---|---|
| dark (R8 pair input 1) | (.44, .407, .308) |
| light (R8 pair input 2) | (.62, .576, .446) |
| single-value nodes | (.53, .49, .376) |

Saturation about .29 at a hue of about 45 degrees (brassier), against the
R41 trim gold's .65 to .75 at about 40 degrees; light plate value .62 below
the trim's .79, and brighter than the R36 muted brass (light about
(.46, .43, .36)). A first try at saturation .49 (.66, .58, .34 light) was
stopped after its first tile: metal reflections pushed the plates to a
saturated gold, and the chest trim and shield eagles blended in. Linear
values are in `render_receipt.json`. Gold trim, eagles, crown ornaments,
sabre and kit are unchanged. Silver trim on gilded plates is not rendered yet.

Reproduce:

    pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/mameluke/design_r45/render.py -Tag mameluke_r45_render
    py -3 art/mameluke/design_r45/compose.py

Board: `D:/CodexArt/shcde-mameluke-design/design_r45/gilded_team_colours_upper.jpg`.
No scene saved, nothing installed; R42 hash re-checked. Review pending.
