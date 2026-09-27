# Hoplite optional tracks with the Archer-matched team colour

The **main** 1,270-frame Hoplite atlas is installed for author QA. Its installed
manifest is byte-identical to
`runtime/preview/out/hoplite_archer_colour_candidate/units/Hoplite/body_pikeman/manifest.json`:
team-mask strength **1.0**, sprite scale **0.90**. This work does not alter it.

The separate B4 alert, B4 relaxed rest, B4 dig, and B3 jog atlases were finished
earlier with a 0.76 packed mask. All four original atlases passed their own
strict source/packed checks immediately before recolouring. Their saved raw
mask green channel identifies the shield's painted team surface. Applying the
same [`recolour_frames.py`](recolour_frames.py) formula as the installed main
atlas changes *only* shield-painted finished RGB by up to 0.64×, and packing
the untouched finished red team mask at **1.0** restores the owner hue. It does
not alter the model, pose, animation timing, lighting, camera, shadow, alpha,
cutaway mask, slot, pivot, or world scale.

| Track | Isolated candidate | Frames | Shield RGB pixels changed | Team-mask pixels |
| --- | --- | ---: | ---: | ---: |
| B4 alert | `runtime/preview/out/hoplite_archer_colour_alert/` | 240 | 132,315 | 404,171 |
| B4 rest | `runtime/preview/out/hoplite_archer_colour_rest/` | 32 | 37,542 | 77,584 |
| B4 dig | `runtime/preview/out/hoplite_archer_colour_dig/` | 120 | 59,536 | 189,530 |
| B3 jog | `runtime/preview/out/hoplite_archer_colour_jog/` | 256 (128 normal + 128 `x`) | 149,613 | 436,362 |

Every candidate manifest reports `teamMaskStrength: 1.0` and `spriteScale:
0.9`, matching the installed main atlas. All **648** source frames passed the
independent [`check_recolour.py`](check_recolour.py) audit: the exact shield-only
formula, unchanged non-shield RGB, and unchanged alpha, masks, and frame
metadata. [`check_optional_track.py`](check_optional_track.py) then checked each
packed candidate against its 0.76 predecessor: complete native carrier slots,
identical TSV placement/pivots/PPU, exact page hashes, page-to-source colour and
mask crops, full-strength red coverage, and minimum canvas margins of 86, 98,
99, and 65 pixels respectively.

The [native-size red/blue continuity sheet](../../../../../runtime/preview/out/hoplite_archer_colour_optional_review.png)
uses actual finished PNGs from the installed main candidate and the four
optional candidates, applying the preview shader's multiplicative RGB
equation. It is a **simulated shader review**, not an in-game screenshot. Each
figure has one output pixel per nominal game pixel at 0.90 world scale. The
shield red/blue value and hue remain consistent as the Hoplite changes from
idle into alert, rest, dig, or jog in the sampled facing. Rebuild it with:

```powershell
py -3.13 -B art/hoplite/sprites/candidates/archer_colour/review_optional_tracks.py
```

## Rebuild the isolated candidates

All inputs are saved under ignored `runtime/preview/out/hoplite_team_colour_*`.
If absent, use the source/render instructions in `HOPLITE_TEAM_COLOUR.md`,
`HOPLITE_DIG_ART.md`, and `HOPLITE_JOG_ART.md`; Blender is needed only for
rebuilding missing raw/finished inputs. Existing candidate output directories
must not be overwritten. Choose a new distinct output path for a repeat run.

For one track, set `$track` and `$maxSlot` from this table: alert/239, rest/31,
dig/119, jog/127. For example, to recreate Alert in a **new** directory:

```powershell
$track = 'alert'
$maxSlot = 239
$count = 240
$source = "runtime/preview/out/hoplite_team_colour_$track"
$candidate = 'runtime/preview/out/hoplite_archer_colour_alert_v2'
py -3.13 -B art/hoplite/sprites/candidates/archer_colour/recolour_frames.py `
  --source $source --out $candidate --expected-frames $count
py -3.13 -B runtime/preview/tools/build_preview_assets.py `
  --unit Hoplite --replace "$candidate/frames" --max-slot $maxSlot `
  --preserve-team-colour --team-mask-strength 1.0 --sprite-scale 0.9 `
  --out "$candidate/units"
py -3.13 -B art/hoplite/sprites/candidates/archer_colour/check_recolour.py `
  --source $source --candidate $candidate --expected-frames $count
py -3.13 -B art/hoplite/sprites/candidates/archer_colour/check_optional_track.py `
  --track $track --source $source --candidate $candidate
```

Run the legacy `check_hoplite_<track>_atlas.py --root $source` check on each
original first. It intentionally expects the old **0.76** packed output and
should not be pointed at the new 1.0 candidate. The new independent checker
and exact-source checker above are the acceptance checks for the candidate.

## Stage one reviewed track in the preview output, without game installation

Only after the author has reviewed that track, repack it from the isolated
finished candidate into the preview staging directory. The packer preserves
any previous staging directory under `runtime/preview/out/old/Hoplite/` before
writing the new one. This command touches **staged output only**; it does not
write to the Crusader DE install. Example for Alert:

```powershell
$track = 'alert'
$maxSlot = 239
$candidate = "runtime/preview/out/hoplite_archer_colour_$track"
py -3.13 -B runtime/preview/tools/build_preview_assets.py `
  --unit Hoplite --replace "$candidate/frames" --max-slot $maxSlot `
  --preserve-team-colour --team-mask-strength 1.0 --sprite-scale 0.9 `
  --out runtime/preview/out/units
$name = "body_pikeman_$track"
$expected = "$candidate/units/Hoplite/$name"
$staged = "runtime/preview/out/units/Hoplite/$name"
foreach ($file in Get-ChildItem -LiteralPath $expected -File) {
  $actual = Join-Path $staged $file.Name
  if ((Get-FileHash -LiteralPath $file.FullName -Algorithm SHA256).Hash -ne `
      (Get-FileHash -LiteralPath $actual -Algorithm SHA256).Hash) {
    throw "Staged file differs: $($file.Name)"
  }
}
```

Use rest/31, dig/119, or jog/127 for the other tracks. The B4 optional runtime
routes and the jog travel gate have separate acceptance conditions; these
art-only candidates are **not installed, enabled, or live-tested**. Promote one
track at a time after the author has judged its game-size appearance, timing,
and team colour. Ordinary Pikeman assets and routing stay untouched.
