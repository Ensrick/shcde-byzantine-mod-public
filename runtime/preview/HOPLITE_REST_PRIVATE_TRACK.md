# Hoplite B4 relaxed shield clearance (source only)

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

This track is **not installed and not in-game tested**. Its isolated output is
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
