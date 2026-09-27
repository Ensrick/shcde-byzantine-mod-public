# Hoplite team colour: isolated full-atlas candidate

The previously staged Hoplite preview atlas has no owner tint because its packed
`body_pikeman` manifest says `teamColour: none (mask red zeroed)`. As of
2026-09-26, preview 0.1.3 was rolled back and `runtime/preview/installed.json`
was false. The packer
cleared the sprite mask's red channel by default. The runtime already uses the
game's `Unlit/TeamColour` shader, binds each mask page to `_TeamMask`, and calls
native `SetBodySprite` first so that the renderer retains the owner's colour.
When installed, its Hoplite route is restricted to an exact saved Hoplite identity; ordinary
Pikemen continue using stock art. No global game atlas needs replacement.

The full candidate uses the existing face-selected garment mask: long underskirt,
arm sleeves, padded shoulders, and shield face. The short outer skirt keeps its
brown padded-linen look; the cuirass, mail, spear, skin and ground shadow are not
team tinted. The base model and action poses are not modified. The candidate
does include the previously requested brown outer-skirt treatment: it remaps
exactly 1,577 short-skirt faces to the existing padded-linen material while
rendering. The helmet-shine treatment remains a separate unrendered atlas
candidate in `art/hoplite/sprites/candidates/helmet_shine/`; this atlas keeps the
approved helmet material (metallic 0.70, roughness 0.48).
The candidate
neutral albedo is 0.67 for the cloth and 0.61 for the shield, down from the
current shield's 0.70. On export, the mask's red value is multiplied by **0.76**.
That reduces colour saturation without making the diffuse art itself dark.
Mask green (wall/feet cutaway), blue and alpha remain unchanged. The factor
is recorded in each atlas manifest.

The author also judged the live Hoplite about 10% too large. The render remains
at the approved 64 px/unit source resolution. The packer sets world scale to
**0.90** by writing 71.1111 pixels per unit for every packed frame. Unity uses
that metadata in `Sprite.Create`; image pixels and the normalized ground pivot
are unchanged, and the runtime texture filter is Point. This is reversible by
repacking at default 1.0 scale. The native-size comparison is
`runtime/preview/out/hoplite_team_colour/scale_100_vs_90_native.png`.
The all-facing Point-filter proof is
`runtime/preview/out/hoplite_team_colour/scale_all_facings_point_native.png`;
each image uses the same ground pivot.

The initial eight-facing, native-size palette proof
`runtime/preview/out/hoplite_team_colour/mask_strength_076_vs_084_native.png`
compares 0.76 and 0.84 across native red, blue and yellow. The **0.76** variant
was chosen because the shield remains clear but less saturated. A wider palette
proof is `runtime/preview/out/hoplite_team_colour/native_palette_proof.png`; it
uses the 0.84 option as an upper comparison. Both sheets preview
the installed shader equation with actual red, blue and yellow palette values
extracted earlier from the game, at one image pixel per game pixel. That sheet
uses the prior static idle sample solely to judge tone; the full B3 atlas below
is the runtime candidate. The eight-facing sample's mean mask intensity over
opaque body pixels is about 0.283 after 0.76 attenuation, close to the extracted
vanilla Archer sample's 0.298. Coverage is about 40% versus Archer's 34%; the
units have different garments, so these are checks on scale, not a required
pixel match. Read-only extraction of eight native Pikeman walking pairs found
about 21% tinted area and mean red-mask intensity 0.175; the Hoplite's much
larger coloured shield explains its higher coverage. The fixed-ground-anchor
comparison is `runtime/preview/out/hoplite_team_colour/native_units_comparison.png`.

From the repository root, use headless Blender 4.4 with a hidden BelowNormal
process and at most two threads. Run one Blender render at a time. The commands
below stage only under the ignored `runtime/preview/out/` directory:

```powershell
$outRoot = 'runtime\preview\out\hoplite_team_colour'
New-Item -ItemType Directory -Force $outRoot | Out-Null
$baseConfig = (Resolve-Path 'art\hoplite\sprites\candidates\team_colour\sprite_config.candidate.json').Path
$blenderExe = 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe'
$renderArgs = @('--background','-t','2','--factory-startup','--python-exit-code','1',
  '--python','runtime\preview\tools\render_hoplite_b3.py','--',
  '--out',$outRoot,'--blocks','idle','walk','walk_x',
  'melee_up','melee_level','melee_down','celebrate','sit','dig',
  'death_back','death_back_arrow','death_forward',
  '--base-config',$baseConfig,'--resume')
$process = Start-Process -FilePath $blenderExe -ArgumentList $renderArgs `
  -WorkingDirectory (Get-Location).Path -WindowStyle Hidden -PassThru `
  -RedirectStandardOutput "$outRoot\render.log" -RedirectStandardError "$outRoot\render.err"
try { $process.PriorityClass = 'BelowNormal' } catch {}
$process.WaitForExit()
if ($process.ExitCode -ne 0) { throw "Blender render failed: $($process.ExitCode)" }

py -3.13 -B art\hoplite\sprites\finish_sprites.py `
  --raw "$outRoot\raw" --out "$outRoot\frames_b3_review" `
  --groups death_back_arrow
New-Item -ItemType Directory -Force "$outRoot\raw_b3_review" | Out-Null
Copy-Item -LiteralPath "$outRoot\raw\death_back_arrow" `
  -Destination "$outRoot\raw_b3_review" -Recurse

$arrowArgs = @('--background','-t','2','--factory-startup','--python-exit-code','1',
  '--python','art\hoplite\actions\b4_arrow\render_sprite_sample.py','--',
  '--base-config',$baseConfig,'--out',"$outRoot\raw",'--blocks','death_back_arrow')
$arrow = Start-Process -FilePath $blenderExe -ArgumentList $arrowArgs `
  -WorkingDirectory (Get-Location).Path -WindowStyle Hidden -PassThru `
  -RedirectStandardOutput "$outRoot\arrow.log" -RedirectStandardError "$outRoot\arrow.err"
try { $arrow.PriorityClass = 'BelowNormal' } catch {}
$arrow.WaitForExit()
if ($arrow.ExitCode -ne 0) { throw "B2-size arrow render failed: $($arrow.ExitCode)" }

py -3.13 -B art\hoplite\sprites\finish_sprites.py `
  --raw "$outRoot\raw" --out "$outRoot\frames" `
  --groups idle walk walk_x melee_up melee_level melee_down celebrate sit dig `
           death_back death_back_arrow death_forward
py -3.13 -B runtime\preview\tools\build_preview_assets.py `
  --unit Hoplite --replace "$outRoot\frames" --max-slot 1177 `
  --preserve-team-colour --team-mask-strength 0.76 --sprite-scale 0.9 `
  --out "$outRoot\units"
py -3.13 -B runtime\preview\tools\check_hoplite_team_colour_atlas.py `
  --root $outRoot
py -3.13 -B runtime\preview\tools\preview_hoplite_team_colour.py `
  --root $outRoot --group walk --key walk_p01_f3
```

The checker requires the exact existing 1,270 carrier slot identities (1,142
normal plus 128 walk alternates), all 12 B3 action blocks, positive red mask
coverage in every frame and block, alignment of mask and beauty alpha, no tint on the
transparent background, and pixel-perfect colour and attenuated-mask crops in
the packed pages. It pins the approved base-model hash and the exact six team
regions/outer-skirt override, 0.76 mask strength, 0.90 world scale and B2-size
ranged-death arrow source, so the old shield-only or oversize-arrow artwork
cannot pass. The
atlas is staged, not installed; in-game owner colour,
cutaway and readability still need author QA. The palette preview reproduces
the installed shader's colour-multiplication equation at native pixel size;
the game must still be checked for actual ownership and GPU rendering.

After the full B3 render, the ranged-death block is rerendered with
`art/hoplite/actions/b4_arrow/death_back_arrow.json`. That verified source
retains the B3 fall but restores the smaller B2 arrow the author preferred.
The ignored `sprite_config_b4_arrow.json` changes only that block's source.
Use `art/hoplite/actions/b4_arrow/render_sprite_sample.py` with the same output
root and `--blocks death_back_arrow` so that the B2 arrow mesh is built. The
wrapper's `--base-config` argument applies the garment/lighting candidate and
changes only the arrow block source. Then finish all groups and pack. A
different renderer would retain the enlarged B3
mesh even if given the B2 dimensions.
Before the replacement, the commands finish the original B3 arrow into
`frames_b3_review/` and copy its raw render under `raw_b3_review/` within the
ignored output root. This preserves the complete original B3 render as a
reversible fallback; the final raw and finished group then both come from B4.
An independently checked intermediate atlas with the original enlarged arrow
is kept at `runtime/preview/out/hoplite_team_colour/b3_review/`. Its 1,270
finished frames and packed pages can be rechecked with
`check_hoplite_team_colour_atlas.py --root .../b3_review --allow-large-arrow-review`.
The normal checker deliberately rejects that interim arrow; do not promote the
B3 review atlas for play.

The optional private B4 alert and rest tracks are likewise uninstalled. Their
existing atlases preserve only the old shield mask. Rerender each into a new
isolated root using its wrapper's `--base-config $baseConfig`, finish, and pack
with `--preserve-team-colour --team-mask-strength 0.76 --sprite-scale 0.9`.
Run their atlas checkers with `--require-team-candidate`; this pins the same
six regions, approved base model, 0.76 mask and 0.90 world scale. The main and
private atlases must be promoted together to avoid visible colour or size pops
during alert/rest.

```powershell
# Use the $blenderExe and $baseConfig paths from the earlier example.
# Run each process separately to avoid CPU contention with other renders.
$alertRoot = 'runtime\preview\out\hoplite_team_colour_alert'
New-Item -ItemType Directory -Force $alertRoot | Out-Null
$alertArgs = @('--background','-t','2','--factory-startup','--python-exit-code','1',
  '--python','runtime\preview\tools\render_hoplite_alert.py','--',
  '--out',$alertRoot,'--base-config',$baseConfig,'--resume')
$alert = Start-Process -FilePath $blenderExe -ArgumentList $alertArgs `
  -WorkingDirectory (Get-Location).Path -WindowStyle Hidden -PassThru `
  -RedirectStandardOutput "$alertRoot\render.log" -RedirectStandardError "$alertRoot\render.err"
try { $alert.PriorityClass = 'BelowNormal' } catch {}
$alert.WaitForExit()
if ($alert.ExitCode -ne 0) { throw "Alert render failed: $($alert.ExitCode)" }
py -3.13 -B art\hoplite\sprites\finish_sprites.py `
  --raw "$alertRoot\raw" --out "$alertRoot\frames" --groups alert_private
py -3.13 -B runtime\preview\tools\build_preview_assets.py `
  --unit Hoplite --replace "$alertRoot\frames" --max-slot 239 `
  --preserve-team-colour --team-mask-strength 0.76 --sprite-scale 0.9 `
  --out "$alertRoot\units"
py -3.13 -B runtime\preview\tools\check_hoplite_alert_atlas.py `
  --root $alertRoot --require-team-candidate --contact-sheet
py -3.13 -B runtime\preview\tools\preview_hoplite_team_colour.py `
  --root $alertRoot --file body_pikeman_alert `
  --group alert_private --key alert_private_p11_f3

$restRoot = 'runtime\preview\out\hoplite_team_colour_rest'
New-Item -ItemType Directory -Force $restRoot | Out-Null
$restArgs = @('--background','-t','2','--factory-startup','--python-exit-code','1',
  '--python','runtime\preview\tools\render_hoplite_rest.py','--',
  '--out',$restRoot,'--base-config',$baseConfig,'--resume')
$rest = Start-Process -FilePath $blenderExe -ArgumentList $restArgs `
  -WorkingDirectory (Get-Location).Path -WindowStyle Hidden -PassThru `
  -RedirectStandardOutput "$restRoot\render.log" -RedirectStandardError "$restRoot\render.err"
try { $rest.PriorityClass = 'BelowNormal' } catch {}
$rest.WaitForExit()
if ($rest.ExitCode -ne 0) { throw "Rest render failed: $($rest.ExitCode)" }
py -3.13 -B art\hoplite\sprites\finish_sprites.py `
  --raw "$restRoot\raw" --out "$restRoot\frames" --groups rest_private
py -3.13 -B runtime\preview\tools\build_preview_assets.py `
  --unit Hoplite --replace "$restRoot\frames" --max-slot 31 `
  --preserve-team-colour --team-mask-strength 0.76 --sprite-scale 0.9 `
  --out "$restRoot\units"
py -3.13 -B runtime\preview\tools\check_hoplite_rest_atlas.py `
  --root $restRoot --require-team-candidate --contact-sheet
py -3.13 -B runtime\preview\tools\preview_hoplite_team_colour.py `
  --root $restRoot --file body_pikeman_rest `
  --group rest_private --key rest_private_p22_f3
```
