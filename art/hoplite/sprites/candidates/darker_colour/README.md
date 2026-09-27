# Hoplite darker team paint: isolated QA candidate

The installed main and alert atlases have a full **1.0 red team mask** and
0.90 world scale. The author found their in-game team-painted areas too bright.
This candidate multiplies RGB by **0.90 at fully masked pixels**, blended by
each pixel's red mask value. It keeps the full-strength mask, preserving the
clear owner hue rather than making it grey. It changes only team-painted RGB:
the shield face, longer underskirt, and sleeves/shoulders. The short brown
outer skirt, cuirass, metal, spear, skin, shadows, all alpha, masks, geometry,
action frames, pivots, and world scale are unchanged. No model or Blender
render is edited.

The source is the byte-identical installed 1.0-mask main and alert atlases,
respectively. On 2026-09-27, the 6 main atlas and 4 alert atlas files (manifest,
TSV and pages) matched their installed copies by SHA-256. Outputs are isolated:

| Track | Candidate atlas | Frames | Changed team RGB pixels |
|---|---|---:|---:|
| Main | `runtime/preview/out/hoplite_darker_colour_candidate/units/Hoplite/body_pikeman/` | 1,270 | 1,475,626 |
| Alert | `runtime/preview/out/hoplite_darker_colour_alert_candidate/units/Hoplite/body_pikeman_alert/` | 240 | 232,873 |

Both atlases retain `teamMaskStrength: 1.0` and `spriteScale: 0.9`; every
source mask is copied byte-for-byte. The main checker passed 1,142 normal plus
128 alternate native carrier slots, all 12 action blocks, packed page hashes,
frame crops, pivots and the B2-size ranged-death arrow. The alert checker
passed 240 slots, all frame crops, hashes and pivots. Separate source audits
checked the exact multiplier at every pixel and proved no change to non-team
RGB, alpha, mask or animation metadata.

Native-size, one-output-pixel-per-game-pixel red/blue comparisons against
extracted vanilla Archer frames:

- `runtime/preview/out/hoplite_darker_colour_candidate/review/archer_current_darker_walk_red_blue_native.png`
- `runtime/preview/out/hoplite_darker_colour_alert_candidate/review/archer_current_darker_alert_private_red_blue_native.png`

Across all eight walking facings, the median team-painted luma for **vanilla
Archer / installed Hoplite / darker candidate** is red **35.94 / 35.57 /
31.80** and blue **63.13 / 64.07 / 58.06**. This is an offline rendering of
the game's `Unlit/TeamColour` RGB equation with the extracted team palette;
the author still needs to judge the actual game scene. The candidate is **not
installed**. If promoted, install main and alert together to avoid a colour
jump when the private alert starts.

## Rebuild and verify

Run from the repository root with Python 3.13, NumPy and Pillow. The source
atlases are produced from tracked Blender art as described in
`runtime/preview/HOPLITE_TEAM_COLOUR.md` and
`art/hoplite/sprites/candidates/archer_colour/README.md`. No Blender run is
needed for this 2-D colour pass. Each output directory must be new; the
builder refuses to overwrite an existing candidate.

```powershell
$mainSource = 'runtime/preview/out/hoplite_archer_colour_candidate'
$mainOut = 'runtime/preview/out/hoplite_darker_colour_candidate'
py -3.13 -B art/hoplite/sprites/candidates/darker_colour/make_candidate.py `
  --source $mainSource --out $mainOut --expected-frames 1270
py -3.13 -B runtime/preview/tools/build_preview_assets.py `
  --unit Hoplite --replace "$mainOut/frames" --max-slot 1177 `
  --preserve-team-colour --team-mask-strength 1.0 --sprite-scale 0.9 `
  --out "$mainOut/units"
py -3.13 -B runtime/preview/tools/check_hoplite_team_colour_atlas.py `
  --root $mainOut `
  --reference "$mainSource/units/Hoplite/body_pikeman/frames.tsv" `
  --expect-strength 1.0
py -3.13 -B art/hoplite/sprites/candidates/darker_colour/check_candidate.py `
  --source $mainSource --candidate $mainOut

$alertSource = 'runtime/preview/out/hoplite_archer_colour_alert'
$alertOut = 'runtime/preview/out/hoplite_darker_colour_alert_candidate'
py -3.13 -B art/hoplite/sprites/candidates/darker_colour/make_candidate.py `
  --source $alertSource --out $alertOut `
  --file body_pikeman_alert --expected-frames 240
py -3.13 -B runtime/preview/tools/build_preview_assets.py `
  --unit Hoplite --replace "$alertOut/frames" --max-slot 239 `
  --preserve-team-colour --team-mask-strength 1.0 --sprite-scale 0.9 `
  --out "$alertOut/units"
py -3.13 -B art/hoplite/sprites/candidates/darker_colour/check_candidate.py `
  --source $alertSource --candidate $alertOut --file body_pikeman_alert
# The existing alert checker also needs the original raw renders for its
# geometry/clipping audit; copy them only into this ignored candidate root.
Copy-Item -LiteralPath runtime/preview/out/hoplite_team_colour_alert/raw `
  -Destination "$alertOut/raw" -Recurse
py -3.13 -B runtime/preview/tools/check_hoplite_alert_atlas.py `
  --root $alertOut --contact-sheet

$archer = '../ranger-sprite-prototype/output/color-detail-review/native-military'
py -3.13 -B art/hoplite/sprites/candidates/darker_colour/review_candidate.py `
  --archer $archer --current $mainSource --candidate $mainOut `
  --out "$mainOut/review"
py -3.13 -B art/hoplite/sprites/candidates/darker_colour/review_candidate.py `
  --archer $archer --current $alertSource --candidate $alertOut `
  --out "$alertOut/review" --group alert_private --phase alert_private_p01
```

The Archer extraction is optional for the build and audit; only the comparison
sheet requires it. The old alert checker's `--require-team-candidate` flag is
specific to the earlier 0.76 mask and must not be used for these 1.0-mask
atlases. Its normal mode still performs the packed per-frame crop audit.
