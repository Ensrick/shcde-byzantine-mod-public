# R43 deep team-colour lamellar preview, 2026-10-05

Author request: give the lamellar finish a deep, subdued, dark team-coloured
look and preview it in every team colour, shield and helmet included, using
the game's RGB values. Preview only: no scene is saved and nothing is
installed. Base is the R42 gold-trim scene (lance, sheathed sabre); its hash
is checked before and after rendering.

## What changes, at render time

The eleven ruddy armour constants from R37 move to the team colour: rider
lamellar (`Original_Plate_Detail_Helmet_Dark_Metal_R8`), horse barding
(`Helmet_Nongold_Palette_R8`, three materials), bracers and greaves (`Limb
plates deep ruddy red R35`), the helmet's base-metal bands (`Matching helmet
steel R33`) and the shield field (`Shield plate deep ruddy red R35`). The four
existing team-cloth tints follow the same palette: `SHCDE_Team_Color` (sash,
turban, torso and trouser ground), horse blanket `R6_Team_Tint` and bridle
`R10_Team_Tint`. Gold trim, eagles, crown ornaments, sabre, scabbard, bow kit,
textures, roughness, metallic and normals are untouched.

## Game colour model (`team_tint.py`)

The eight player palettes are the installed `spriteLoader.defaultColours`
values already used by `runtime/preview/tools/preview_hoplite_team_colour.py`
(palettes 1-8; 0 and 9 are not player colours). The TeamColour shader
multiplies a sprite pixel by `(1 - m) + m x palette` in sRGB; `m = 0.76`, the
strength of the mod's other team cloth. Each constant gets ONE neutral grey,
solved so the red team keeps the approved darker-ruddy luminance; every other
team reuses that grey, as a single sprite does in game. Check: the existing red
cloth `(.32,.045,.065)` comes back as `(.324,.043,.068)` under palette 1, so
the cloth was already game red.

Consequence of the game's multiply: yellow, light blue and green plates render
2.5 to 3.5 times brighter than red, purple and grey. Yellow plates read as gold
and swallow the gold trim and shield eagles.

## Reproduce

    pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/mameluke/design_r43/render.py -Tag mameluke_r43_render
    py -3 art/mameluke/design_r43/compose.py

Boards: `D:/CodexArt/shcde-mameluke-design/design_r43/team_colours_mounted.jpg`
and `team_colours_upper.jpg`; tiles and hashes in `render_receipt.json`.
Author review pending.
