# Smaller ranged-death arrow candidate

This offline candidate uses the complete B3 backward ranged-death fall and the
original B2 arrow geometry: **14 mm diameter, 0.70 m long**, with **0.58 m
visible** after embedding. B3 enlarged the arrow to 44 mm diameter and 1.0 m
long. The B2 shape, fletching and material are reused exactly, not scaled from
the B3 mesh. The B3 body, B3 right-hand grip, spear and shield drops, blood
pool, 24 phases, and timing remain unchanged. Nothing is installed in-game.

Review the [contact sheet](../review/b4_arrow_death_back_arrow_sheet.png) and
[40 fps preview](../review/b4_arrow_death_back_arrow_game_timing_40fps.mp4).
The native lighting sample is under ignored
`../_work/b4_arrow/sprite_raw/death_back_arrow/`.

From the repository root, build and check it using headless Blender 4.4:

```powershell
$blenderExe = 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe'
$base = 'art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend'
& $blenderExe --background -t 2 --factory-startup --python-exit-code 1 $base --python art/hoplite/actions/b4_arrow_death.py -- back_arrow
py -3 art/hoplite/actions/b1_sheet.py death_back_arrow b4_arrow
& $blenderExe --background -t 2 --factory-startup --python-exit-code 1 --python art/hoplite/actions/b4_arrow/render_sprite_sample.py -- --blocks death_back_arrow --keys death_back_arrow_p01_f1 death_back_arrow_p01_f3 death_back_arrow_p12_f3 death_back_arrow_p24_f3 --samples 16
& $blenderExe --background -t 2 --factory-startup --python-exit-code 1 --python art/hoplite/actions/b4_arrow/render_sprite_sample.py -- --out art/hoplite/actions/_work/b4_arrow/sprite_geometry --blocks death_back_arrow --geometry-only
py -3 art/hoplite/actions/b4_arrow/verify_candidate.py
```

`render_sprite_sample.py` selects the B3 digit grip, writes a temporary copy of
the stock sprite configuration with just the ranged-death source changed, and
keeps outputs inside `_work/b4_arrow/`. It never edits the stock configuration.
For the garment/team-colour candidate, pass
`--base-config art/hoplite/sprites/candidates/team_colour/sprite_config.candidate.json`
and `--out runtime/preview/out/hoplite_team_colour/raw`. The wrapper then writes
its derived configuration next to `raw/` and changes only the arrow block. The
larger B3 arrow raw frames should be backed up first; the precise commands and
atlas checks are in `runtime/preview/HOPLITE_TEAM_COLOUR.md`.
The sample uses the established game camera and lighting at 57.37 px/m. The
geometry pass checked **all 24 × 8 = 192** frames: none exceeded the 384 px
canvas (minimum horizontal margin 20 px). The candidate and B3 action keys and
prop transforms match exactly; no arrow-to-prop overlaps were reported.

The original diameter is about 0.8 rendered pixel at native sprite size, so
it may be subtle at some facings, especially while the shield obscures it.
Review it in-game before promoting the candidate to the sprite source. The
existing B3 data, installed preview and packed sprites are untouched.
