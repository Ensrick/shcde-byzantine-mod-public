# Hoplite private jog atlas

The B3 jog is already authored in `art/hoplite/actions/b3/jog.json`. Its two
16-phase tracks have eight facings each: 128 primary and 128 in-between `x`
frames. The Pikeman carrier has no jog slots, so this atlas is a **private**
`body_pikeman_jog` file for exact-tagged Hoplites only. It does not replace
`body_pikeman` or the approved slower walk. Rendering and packing the atlas
do not enable a jog in the game; `HOPLITE_JOG_SPEED_ROUTE.md` records the
runtime movement gate and speed QA that remain.

Use the same base candidate as the checked Hoplite body, alert, and rest
atlases: shield/cloth team regions, 0.61 shield neutral albedo, 0.67 cloth
neutral albedo, brown padded-linen short outer skirt, 384×384 source canvas
at 57.37 px/m and 64 atlas PPU, 30-degree camera, 0.76 team-mask strength,
and 0.90 game-world scale. The
packer changes only PPU, so source pixels stay crisp.

From the repository root, run headless Blender 4.4 with a hidden BelowNormal
one-thread process. Coordinate with other renders and wait if SHCDE is running
for the author's test. All outputs below are ignored staged art. No game or
desktop process is launched.

```powershell
$outRoot = 'runtime\preview\out\hoplite_team_colour_jog'
New-Item -ItemType Directory -Force $outRoot | Out-Null
$baseConfig = (Resolve-Path 'art\hoplite\sprites\candidates\team_colour\sprite_config.candidate.json').Path
$blenderExe = 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe'
$renderArgs = @('--background','-t','1','--factory-startup','--python-exit-code','1',
  '--python','runtime\preview\tools\render_hoplite_jog.py','--',
  '--out',$outRoot,'--base-config',$baseConfig,'--render-threads','1','--resume')
$process = Start-Process -FilePath $blenderExe -ArgumentList $renderArgs `
  -WorkingDirectory (Get-Location).Path -WindowStyle Hidden -PassThru `
  -RedirectStandardOutput "$outRoot\render.log" -RedirectStandardError "$outRoot\render.err"
try { $process.PriorityClass = 'BelowNormal' } catch {}
$process.WaitForExit()
if ($process.ExitCode -ne 0) { throw "Jog render failed: $($process.ExitCode)" }

py -3.13 -B art\hoplite\sprites\finish_sprites.py `
  --raw "$outRoot\raw" --out "$outRoot\frames" `
  --groups jog_private jog_private_x
py -3.13 -B runtime\preview\tools\build_preview_assets.py `
  --unit Hoplite --replace "$outRoot\frames" --max-slot 127 `
  --preserve-team-colour --team-mask-strength 0.76 --sprite-scale 0.9 `
  --out "$outRoot\units"
py -3.13 -B runtime\preview\tools\check_hoplite_jog_atlas.py `
  --root $outRoot --contact-sheet
py -3.13 -B runtime\preview\tools\preview_hoplite_team_colour.py `
  --root $outRoot --file body_pikeman_jog `
  --group jog_private --key jog_private_p04_f3
```

The strict checker requires all 256 private slots, the approved base-model
hash, both exact B3 jog action tracks, the six team regions and padded skirt,
64-sample frames, matching colour/mask alpha, positive team tint in every
frame, the original fixed ground pivot, 0.76 mask attenuation, 0.90 PPU scale,
page hashes, and pixel-exact packed crop round trips. The checker writes
`jog_all_facing_native_size.png` using one source pixel per image pixel,
with fixed ground anchors across both tracks and eight facings. Inspect that
sheet and the full gait loop before runtime wiring. The existing walk
remains the safe fallback.

## Checked staged result (2026-09-26)

The complete candidate is at
`runtime/preview/out/hoplite_team_colour_jog/units/Hoplite/body_pikeman_jog/`.
Both 128-frame tracks rendered at 64 samples with no clipped frame. The
private atlas packed onto one page and the strict checker passed: 256 unique
slots, 436,362 nonzero red-mask pixels at 0.76 strength, 0.90 world scale
(71.111 PPU), all source/page hashes, exact crop and mask round trips, and a
minimum finished-canvas edge margin of 65 px. The base model, team regions,
short-skirt treatment, and B3 power-grip action source matched the approved
main Hoplite candidate.

`runtime/preview/out/hoplite_team_colour_jog/jog_all_facing_native_size.png`
shows both tracks at all eight facings and eight representative phases with
one source pixel per sheet pixel. The shader-equation palette previews are
`jog_private_p04_f3_all_palette_native.png` and
`jog_private_x_p04_f3_all_palette_native.png` in the same output root.
This staged art is **not installed**. Gameplay travel intent, speed
scheduling, gait switching, and in-game QA remain separate runtime work.
