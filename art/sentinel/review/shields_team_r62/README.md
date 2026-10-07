# Current Sentinel shield and team-color preview R62

Author, 2026-10-07: "Before we do that, I want to preview all the shield variants he can spawn with and see how he looks with team color."

Seven selected options from `shield_patterns_r15/APPROVED_PATTERNS.json`:
Chi-Rho, flower/border, crescent/star, tetragrammatic cross, cross/four discs,
eight-point star and diamond ring. The registry is the approved art inventory;
the runtime spawn selector and sprite-bank integration remain export work.

The current approved R48 checkpoint is dressed with the approved R61 belt axe
and posed at the start of R39 relaxed idle. Shield donors supply their exact
saved geometry, UVs, paint shaders and packed artwork; geometry/topology identity
is asserted before replacing the shield data in RAM. Body pose bases are checked
unchanged. No source scene or motion is saved or modified.

Cycles uses inherited sprite lighting and existing red/blue review tint values.
These are 3D review previews, not a native game-palette or installed-mask test.
Each design has matching rear three-quarter and shield-close red/blue renders,
plus two front body views: 30 stills. `checks.json` records source and media hashes.

Media: `D:/CodexArtReviews/sentinel_shields_team_r62/`.
Run Blender 4.4 headlessly with `-b -t 2 --python-exit-code 1 --python render.py --`,
then run `compose.py` with Python/Pillow. No native saves, sprites or installation.

## Revised export sequence

The author's latest request supersedes the October 6 export hold: first preview
shields/team color, then prepare approved actions for in-game checking with
dig/fill temporarily represented by a stationary placeholder. Keep all required
carrier slots populated; "null" means no motion, not missing/transparent sprites.
The approved shared Hoplite dig can replace just those slots later, with fit review.
The existing `runtime/preview/tools/build_preview_assets.py --replace` route
supports replacement groups; preserve unrelated crops, pivots, masks and slots.
No export or installation is performed by this preview round.
