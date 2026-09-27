# Hoplite colour correction: Archer comparison candidate

The installed Hoplite's 0.76 red team-mask strength leaves its shield bright
but its owner hue washed out. An eight-facing, 1:1 comparison with the extracted
vanilla Archer showed that the Hoplite's non-team material was already near the
Archer's brightness (median raw luma 66.73 versus 67.98). Only the painted
shield was disproportionately bright. This candidate restores full mask red
strength **1.0** and multiplies **only the shield's painted team surface RGB by
0.64**. It keeps the 0.90 world scale. All other body and background RGB, all
alpha/shadow pixels, all mask channels, animation frames, slots, pivots, and
pixels-per-unit are preserved.

`recolour_frames.py` uses the saved raw mask's G channel, which identifies the
shield paint, intersected with the finished team mask's R channel to retain
antialiasing. For each color channel it writes
`round(source * (1 - 0.36 * rawG/255 * finishedR/255))`. The old 0.76 atlas
strength is applied only at packing, so these source masks have full 255 red
and must **not** be divided by 0.76. The script makes a new isolated output;
it never edits the installed atlas or approved source frames. Its comparison
with Archer was used to select the numbers, but the source-only build itself
needs no Firefly extraction.

The ignored candidate is at
`runtime/preview/out/hoplite_archer_colour_candidate/`. Its atlas is
`units/Hoplite/body_pikeman/`. The packed checker passed **1,270 unique native
carrier slots**: 1,142 normal and 128 alternate; all 12 action blocks have team
coverage. The independent source checker passed all 1,270 frames and found
832,343 changed shield RGB pixels, with no non-shield RGB, alpha, mask, or
metadata changes. Pack page, `frames.tsv`, pivot, scale, and source crop hashes
were checked. This candidate was installed as the **main Hoplite atlas only** on
2026-09-26 after 95 offline preview checks passed; the game was not launched by
the installer. Its in-game appearance has not yet been reviewed.
The native-size comparison sheet is
`runtime/preview/out/hoplite_archer_colour_candidate/review/archer_hoplite_red_blue_yellow_green_native.png`.
Its pixel shader approximation uses the actual candidate frames. Median team
luma across eight walk facings is:

| Team | Vanilla Archer | Installed Hoplite | Candidate |
|---|---:|---:|---:|
| Red | 35.94 | 83.42 | 35.57 |
| Blue | 63.13 | 114.22 | 64.07 |
| Yellow | 103.61 | 161.24 | 107.32 |
| Green | 86.01 | 140.55 | 88.40 |

## Rebuild from tracked source

The existing baseline output is ignored. If absent, recreate it first from
tracked model, action, lighting, and mask config as documented in
[`runtime/preview/HOPLITE_TEAM_COLOUR.md`](../../../../../runtime/preview/HOPLITE_TEAM_COLOUR.md).
That procedure runs **headless** Blender 4.4 with a hidden, BelowNormal,
one-at-a-time process, renders all 12 B3 blocks into
`runtime/preview/out/hoplite_team_colour/raw/`, replaces the ranged-death
block with the tracked B2-size arrow source, and finishes all 1,270 frames into
`runtime/preview/out/hoplite_team_colour/frames/`. In particular, use its
`art/hoplite/sprites/candidates/team_colour/sprite_config.candidate.json`,
`runtime/preview/tools/render_hoplite_b3.py`,
`art/hoplite/actions/b4_arrow/render_sprite_sample.py`, and
`art/hoplite/sprites/finish_sprites.py` commands in that order. Run its
`check_hoplite_team_colour_atlas.py --root
runtime/preview/out/hoplite_team_colour` command to confirm the saved source
before recolouring. Never run Blender while Crusader DE is active.

Then, from the repository root, create and check this isolated candidate:

```powershell
$baseline = 'runtime/preview/out/hoplite_team_colour'
$candidate = 'runtime/preview/out/hoplite_archer_colour_candidate'
py -3.13 -B art/hoplite/sprites/candidates/archer_colour/recolour_frames.py `
  --source $baseline --out $candidate --expected-frames 1270
py -3.13 -B runtime/preview/tools/build_preview_assets.py `
  --unit Hoplite --replace "$candidate/frames" --max-slot 1177 `
  --preserve-team-colour --team-mask-strength 1.0 --sprite-scale 0.9 `
  --out "$candidate/units"
py -3.13 -B runtime/preview/tools/check_hoplite_team_colour_atlas.py `
  --root $candidate `
  --reference "$baseline/units/Hoplite/body_pikeman/frames.tsv" `
  --expect-strength 1.0
py -3.13 -B art/hoplite/sprites/candidates/archer_colour/check_recolour.py `
  --source $baseline --candidate $candidate --expected-frames 1270
```

The candidate directory must be new; choose another isolated name when
repeating the run. `make_comparison.py --candidate $candidate` can additionally
rebuild the 1:1 Archer sheet if the locally extracted Archer source and the
manifest-identical installed baseline are available. It validates its walk
sample against the actual candidate before drawing.

The separately staged B4 **alert, rest, and dig** tracks still have strength
0.76. They are uninstalled and incompatible with this candidate's 1.0 mask
contract; do not select them together until each is recoloured/repacked and
strictly checked at 1.0. The private jog atlas is also a separate uninstalled
candidate and should be harmonized before use. The current B3/main dig stays
in this complete 1,270-slot atlas. This is one Hoplite colour candidate for
author QA, with no new runtime wiring.
