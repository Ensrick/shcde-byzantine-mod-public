# Icon Bearer R96: team colours on the 3D model

Author 2026-10-06 on the R95 sprite preview: "When black looks like grey the colors are way to bright for black. We
want the team-colored portions of the outfit to match the in-game RGB range you'd see for the general team colored
parts on existing troops ... The Black has to be BLACK. The blue looks like Sky Blue." Then: "It was too light in 3D
probably as well ... I should've viewed the colors on his 3D model first."

Measured (`tools/team_luma_r96.py`, Rec.709 luma of sRGB bytes, alpha >= 250, mask red >= 128, after the game's
multiply): R95 team cloth median base luma 169 at mask 0.94 vs stock Bedouin healer 105, spearman 104, maceman 98,
pikeman 89, archer 127; native masks are full strength. Change: every team material x0.374 in linear albedo, mask
1.0. Result on the idle (8 facings): red/blue/yellow/green/black 30/55/90/75/49 vs healer 34/54/87/73/50.

Board `icon_bearer_team_colours_3d_r96.png` (`tools/render_team_board_r96.py`): the approved R89 idle in all eight
player colours, quarter and rear, review lights, linear albedo x 0.374 x linear(player colour) = the game multiply at
mask 1.0. Author verdict pending; the sprites are re-rendered at this setting but nothing is installed.
