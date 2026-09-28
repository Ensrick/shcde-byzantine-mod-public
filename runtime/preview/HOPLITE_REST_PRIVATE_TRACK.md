# Hoplite B4 relaxed shield clearance and directional rest

The 32-frame B4 rest atlas was installed on 2026-09-27. Its shield-clearance
fix works, but the author saw the Hoplite facing forward whenever he rests.
That is a source/runtime limitation, not a direction setting in the game:
native Pikeman sit slots 222–253 have only one facing, and our original
private atlas also held only one facing. The legacy 32-frame recipe below is
kept to reproduce that version; do not redeploy it as the directional fix.

The replacement route in `HopliteRestSequence.cs` uses the same native 32
phases and timing, but selects one of eight separately rendered directions
from the live, exact-tagged unit's `r_Direction`. Its private atlas must have
**256 normal slots**, `8 * (nativeSlot - 222) + facing` for facing 0–7. It
rejects a partial atlas before loading, yields to Cheer, and returns to the
native sprite when the identity or AI state ceases to match. A refresh also
repaints the rest frame when the facing changes without a native phase change.
Ordinary Pikemen and all game orders/animation counters remain untouched.

The 256-frame candidate is rendered by `render_hoplite_rest.py --all-facings`
into an isolated output root; its full atlas checker is
`check_hoplite_rest_8f_atlas.py`. Install the new plugin DLL and 256-frame atlas
**together**: the new loader deliberately rejects the installed 32-frame art.
Until an in-game test, the directional result remains offline-only.

### Rebuild the eight-facing candidate

Run from the repository root. The three output roots below are deliberately
separate; the 2-D colour passes refuse to overwrite existing candidates.
The original front-facing source remains available for exact-pixel comparison.

```powershell
$blenderExe = 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe'
$rawRoot = 'runtime/preview/out/hoplite_rest_8f_darker'
$archerRoot = 'runtime/preview/out/hoplite_rest_8f_archer_colour'
$darkRoot = 'runtime/preview/out/hoplite_rest_8f_darker_candidate'
& $blenderExe --background -t 2 --factory-startup --python-exit-code 1 `
  --python runtime/preview/tools/render_hoplite_rest.py -- `
  --out $rawRoot `
  --base-config art/hoplite/sprites/candidates/team_colour/sprite_config.candidate.json `
  --all-facings --resume
py -3.13 -B art/hoplite/sprites/finish_sprites.py `
  --raw "$rawRoot/raw" --out "$rawRoot/frames" --groups rest_private
py -3.13 -B art/hoplite/sprites/candidates/archer_colour/recolour_frames.py `
  --source $rawRoot --out $archerRoot --expected-frames 256
py -3.13 -B runtime/preview/tools/build_preview_assets.py `
  --unit Hoplite --replace "$archerRoot/frames" --max-slot 255 `
  --preserve-team-colour --team-mask-strength 1.0 --sprite-scale 0.9 `
  --out "$archerRoot/units"
py -3.13 -B art/hoplite/sprites/candidates/darker_colour/make_candidate.py `
  --source $archerRoot --out $darkRoot `
  --file body_pikeman_rest --expected-frames 256
py -3.13 -B runtime/preview/tools/build_preview_assets.py `
  --unit Hoplite --replace "$darkRoot/frames" --max-slot 255 `
  --preserve-team-colour --team-mask-strength 1.0 --sprite-scale 0.9 `
  --out "$darkRoot/units"
py -3.13 -B art/hoplite/sprites/candidates/darker_colour/check_candidate.py `
  --source $archerRoot --candidate $darkRoot --file body_pikeman_rest
Copy-Item -LiteralPath "$rawRoot/raw" -Destination "$darkRoot/raw" -Recurse
py -3.13 -B runtime/preview/tools/check_hoplite_rest_8f_atlas.py `
  --root $darkRoot `
  --front-reference runtime/preview/out/hoplite_darker_colour_rest_candidate `
  --review
```

The final candidate is `$darkRoot/units/Hoplite/body_pikeman_rest` (four
files). Deploy that atlas and the Release `ByzantinePreview.dll` together; do
not use the full preview installer for this one animation during concurrent
unit-art work. Recheck the game installation receipt and back up both replaced
pieces first. The author should then place a Hoplite facing all eight
directions and verify that the relaxed shield motion remains aligned with the
body and the team colour does not flash between alert and rest.

On 2026-09-27 the verified candidate was repacked into the default staging
folder `runtime/preview/out/units/Hoplite/body_pikeman_rest/`. Its four files
are SHA-256-identical to the candidate above. The prior 32-frame staging
folder was preserved at `runtime/preview/out/old/Hoplite/body_pikeman_rest.bak.v1/`.
The full offline `PreviewChecks` suite then passed, including the 256-slot
rest inventory and exact native phase/facing mapping. Staging is ignored by
Git; the scripts and source-action recipe are committed and the candidate is
kept locally for the selective installer.

## Legacy 32-frame shield-clearance candidate

The approved B3 relaxed body motion sometimes put the left hand through the
shield as it was set down. `art/hoplite/actions/b4_rest_shield/rest.json` keeps
all 32 B3 body poses and the approved spear grip. It changes only the shield's
per-phase transform: the shield tilts away from the hand during the transition,
then rests on the ground from phase 12. The B4 source geometry check finds no
hand/shield intersections and at least 3.9 mm of clearance from phase 8 onward.

The candidate lives in a **private** `body_pikeman_rest` atlas, with slots
`0..31` corresponding to native Pikeman sit slots `222..253`. It uses the native
sit timing and front-facing art. The preview loads it only when all 32 normal
slots exist exactly once. At draw time, it requires an exact-tagged live
Hoplite (Pikeman carrier, AI state 0 or 1). Cheer takes precedence. Missing or
incomplete private art leaves B3 in place, and a renderer losing its Hoplite
identity receives its last native frame before reuse. Ordinary Pikemen are
unchanged. No game order, animation counter, or save data is changed.

This track was installed, and its shield clearance worked in-game; its
front-facing-only rest was rejected by the author. Its isolated output is
`runtime/preview/out/hoplite_rest/`. The native-size comparison sheet is
`rest_b3_b4_native_size.png`, and the 4x pixel detail is
`rest_b3_b4_detail_4x.png`. The packer preserved the red team-colour mask.

To reproduce from the repository root, run one hidden headless Blender process
at BelowNormal priority. Do not render this concurrently with another Blender
job; do not open the game for this offline step.

```powershell
$blenderExe = 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe'
$outRoot = 'runtime\preview\out\hoplite_rest'
New-Item -ItemType Directory -Force -Path $outRoot | Out-Null
$args = @('--background','-t','2','--factory-startup','--python-exit-code','1',
  '--python','runtime\preview\tools\render_hoplite_rest.py','--',
  '--out',$outRoot)
$p = Start-Process -FilePath $blenderExe -ArgumentList $args `
  -WorkingDirectory (Get-Location).Path -WindowStyle Hidden -PassThru `
  -RedirectStandardOutput "$outRoot\render.log" -RedirectStandardError "$outRoot\render.err"
try { $p.PriorityClass = 'BelowNormal' } catch {}
$p.WaitForExit()
if ($p.ExitCode -ne 0) { throw "Headless Blender failed: $($p.ExitCode)" }
py -3.13 -B art\hoplite\sprites\finish_sprites.py `
  --raw "$outRoot\raw" --out "$outRoot\frames" --groups rest_private
py -3.13 -B runtime\preview\tools\build_preview_assets.py `
  --unit Hoplite --replace "$outRoot\frames" --max-slot 31 `
  --preserve-team-colour --out "$outRoot\units"
py -3.13 -B runtime\preview\tools\check_hoplite_rest_atlas.py `
  --root $outRoot
dotnet build runtime\preview\ByzantinePreview.csproj -c Release
dotnet run --project runtime\preview\checks\PreviewChecks.csproj -c Release
```

The atlas checker verifies 32 unique normal slots, aligned alpha and mask,
source and page hashes, pivots, exact crop round trips, preserved team mask,
and no canvas clipping. This candidate passed those checks and the Release
build/offline preview checks. Only in-game QA can confirm the playback and
shield's final position in the game.
