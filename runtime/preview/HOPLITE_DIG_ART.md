# Hoplite private B4 dig art

`art/hoplite/actions/b4_dig/dig.json` is an authored 15-phase, eight-facing
correction to the Hoplite's digging action. Its source verifier confirms both
hands grip the shovel lower (maximum contact miss 3.8 mm), soil is carried on
the blade in phases 1–11 and tossed as clods in phases 12–13, the spear is
hidden, and the shield stays upright on the back without a reported mesh
intersection. The B3 dig source and approved main `body_pikeman` atlas remain
untouched.

The private `body_pikeman_dig-0..119` slots allow the corrected art to be
reviewed without replacing the main atlas. The renderer uses the existing B3
shovel/geometry adapter because the B4 source retains its prop names. The
base config is the checked team-colour candidate: six garment/shield team
regions, brown padded-linen short outer skirt, fixed 384×384 camera and
ground pivot, 64 atlas PPU. The packer attenuates the red team mask to 0.76
and sets the game-world scale to 0.90 by PPU metadata without resampling
the source pixels.

Run from the repository root. Check that SHCDE is not running and coordinate
the Blender render lane first. Blender 4.4 runs headlessly, hidden,
BelowNormal, with one render thread. These commands stage art under the
ignored `runtime/preview/out/` directory; they do not launch or install
anything in the game.

```powershell
py -3.13 -B art\hoplite\actions\b4_dig\verify_candidate.py
$outRoot = 'runtime\preview\out\hoplite_team_colour_dig'
New-Item -ItemType Directory -Force $outRoot | Out-Null
$baseConfig = (Resolve-Path 'art\hoplite\sprites\candidates\team_colour\sprite_config.candidate.json').Path
$blenderExe = 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe'
$renderArgs = @('--background','-t','1','--factory-startup','--python-exit-code','1',
  '--python','runtime\preview\tools\render_hoplite_dig.py','--',
  '--out',$outRoot,'--base-config',$baseConfig,'--render-threads','1','--resume')
$process = Start-Process -FilePath $blenderExe -ArgumentList $renderArgs `
  -WorkingDirectory (Get-Location).Path -WindowStyle Hidden -PassThru `
  -RedirectStandardOutput "$outRoot\render.log" -RedirectStandardError "$outRoot\render.err"
try { $process.PriorityClass = 'BelowNormal' } catch {}
$process.WaitForExit()
if ($process.ExitCode -ne 0) { throw "B4 dig render failed: $($process.ExitCode)" }

py -3.13 -B art\hoplite\sprites\finish_sprites.py `
  --raw "$outRoot\raw" --out "$outRoot\frames" --groups dig_private
py -3.13 -B runtime\preview\tools\build_preview_assets.py `
  --unit Hoplite --replace "$outRoot\frames" --max-slot 119 `
  --preserve-team-colour --team-mask-strength 0.76 --sprite-scale 0.9 `
  --out "$outRoot\units"
py -3.13 -B runtime\preview\tools\check_hoplite_dig_atlas.py `
  --root $outRoot --contact-sheet
py -3.13 -B runtime\preview\tools\preview_hoplite_team_colour.py `
  --root $outRoot --file body_pikeman_dig `
  --group dig_private --key dig_private_p01_f3
```

The strict checker pins the B4 action hash, hand/shovel clearance, exact
soil and shield phases, all 120 slot IDs and eight facings, the approved
model and six team regions, fixed camera/ground pivot, colour/mask alpha,
positive tint in every frame, 0.76 mask strength, 0.90 scale, page hashes,
and exact packed crop round trips. It writes
`dig_all_facing_native_size.png` at one source pixel per sheet pixel for
visual QA. The optional exact-tag runtime route is compiled but not installed;
the B3/main dig stays active until an explicit QA install. The routing
contract is in [HOPLITE_DIG_RUNTIME_ROUTE.md](HOPLITE_DIG_RUNTIME_ROUTE.md).

The 2026-09-26 staged export passed this check: 120 normal frames in all
eight facings, 189,530 positive team-mask pixels, 0.76 mask strength,
0.90 sprite scale, and at least 99 source pixels of canvas margin. The
finished private package is
`runtime/preview/out/hoplite_team_colour_dig/units/Hoplite/body_pikeman_dig/`.
Review sheets are `runtime/preview/out/hoplite_team_colour_dig/dig_all_facing_native_size.png`
and `dig_private_p01_f3_all_palette_native.png` in the same output root. This
export is **not installed**; live dig/fill timing and reverse playback still
need an author-run game check. A hash-identical copy is staged at
`runtime/preview/out/units/Hoplite/body_pikeman_dig/` so offline checks can
parse its full table. `install.ps1` omits it unless `-HopliteTracks Dig` is
explicitly selected for that separate QA pass.

## 2026-09-27 colour-compatible dig candidate

The earlier B4 export above used a 0.76 team mask. The installed Hoplite main
and alert atlases now use a **1.0** mask and 0.90 world scale, with team-painted
RGB darkened by 10%. The older private dig atlas must not be installed beside
them: the installer correctly rejects its mask mismatch. A derived candidate
at `runtime/preview/out/hoplite_darker_colour_dig_candidate/units/Hoplite/body_pikeman_dig/`
matches the current main and alert. It keeps all 120 B4 action frames, masks,
alpha, silhouette, lighting, pivots, and prop timing. Only team-painted RGB is
darkened by the same formula as the installed Hoplite art.

To rebuild without rerendering or touching the game, use the checked
`runtime/preview/out/hoplite_team_colour_dig/frames/` source and new, empty
output directories for each stage:

```powershell
$base = 'runtime/preview/out/hoplite_full_mask_dig'
$darker = 'runtime/preview/out/hoplite_darker_colour_dig_candidate'
New-Item -ItemType Directory -Path $base | Out-Null
Copy-Item -LiteralPath runtime/preview/out/hoplite_team_colour_dig/frames -Destination "$base/frames" -Recurse
py -3.13 -B runtime/preview/tools/build_preview_assets.py --unit Hoplite `
  --replace "$base/frames" --max-slot 119 --preserve-team-colour `
  --team-mask-strength 1.0 --sprite-scale 0.9 --out "$base/units"
py -3.13 -B runtime/preview/tools/check_hoplite_dig_atlas.py --root $base `
  --raw-root runtime/preview/out/hoplite_team_colour_dig --expect-strength 1.0
py -3.13 -B art/hoplite/sprites/candidates/darker_colour/make_candidate.py `
  --source $base --out $darker --file body_pikeman_dig --expected-frames 120
py -3.13 -B runtime/preview/tools/build_preview_assets.py --unit Hoplite `
  --replace "$darker/frames" --max-slot 119 --preserve-team-colour `
  --team-mask-strength 1.0 --sprite-scale 0.9 --out "$darker/units"
py -3.13 -B art/hoplite/sprites/candidates/darker_colour/check_candidate.py `
  --source $base --candidate $darker --file body_pikeman_dig
py -3.13 -B runtime/preview/tools/check_hoplite_dig_atlas.py --root $darker `
  --raw-root runtime/preview/out/hoplite_team_colour_dig `
  --expect-strength 1.0 --contact-sheet
```

The 1.0-mask and darker candidates passed the strict 120-frame/eight-facing
atlas audit. The darker pass changed 110,152 team-painted RGB pixels while
leaving every non-team pixel, mask, alpha value, and action record unchanged.
The source guard still confirms two shovel contacts within 3.8 mm, soil on
the blade in phases 1–11, clods in phases 12–13, and a back shield within
11.8° of upright. The new atlas remains **not installed** until a dig-only
install and an author-run dig/fill game check; reverse playback and state
selection cannot be proven from offline renders alone.
