# R36 fixed-triangle media fork

This fresh fork preserves the frozen dense18 cameras, production lights, wool
shader/tints, fixed purple/gold protections, CUDA/OPTIX setup, image refusal,
resolutions, playback timing and H264 transport. Native authority is now 4380
vertices, 4248 base quads, 8496 prescribed fixed triangles and 121 replay phases.
The actual sample count may vary from 121 to 961; the build selects an exact
121-sample raw review slice. Synthetic closure and resimulation remain refused.

Candidate/build/raw/setup/original-actor authority stays under the original
`C:/CodexArtBackups/lord-varangian/walk_cloak_r36` source root. Generated media
banks are allowed only under the separately authorized
`D:/CodexArtWork/Lord_Cloak_Walk_R36_Fixed` bank root. No old evidence is moved
or deleted. Downloads is already redirected to D: on this host.

The source profile/build and every raw native sample must record the same fixed
corner0-to2 connectivity. The renderer verifies the actual saved TRIANGULATE
FIXED modifier before the two-millimetre SOLIDIFY shell. It evaluates oriented
base-sheet triangle connectivity at all 121 integer replay frames and all 120
half frames with the frozen external `fixed_triangle_connectivity.py`. The shell
is disabled only for that read-only in-memory inspection, then restored even on
refusal. No native scene save is permitted. Connectivity is separate from
clearance, continuous contact, natural drape or loop closure.

After root freezes the candidate and explicitly authorizes appearance inspection,
render the three matched diagnostics in one serial process:

```powershell
$media = Join-Path (Get-Location).Path 'art/lord/varangian_base/walk_cloak_r36/media_bilinear_fixed_v1'
$blender = Join-Path $env:ProgramFiles 'Blender Foundation/Blender 4.4/blender.exe'
$candidate = 'C:/CodexArtBackups/lord-varangian/walk_cloak_r36/native_bilinear_fixed_v1/Lord_R36_Cloaked_Walk.blend'
& $blender --factory-startup -b $candidate -t 2 --python-exit-code 1 --python (Join-Path $media 'render.py') -- --candidate $candidate --diagnostic-stills --still-samples 16
```

This writes only rear/right-side scene 330 and rear-quarter scene 282 at 640x720,
16 samples under `D:/CodexArtWork/Lord_Cloak_Walk_R36_Fixed/media_bilinear_fixed_v1_diagnostics`.
Receipts map saved scene/actor frames to actual raw simulation frames from the
new build window. These diagnostics cannot be packaged as a full walk bank.

Only when root finds the result meaningful and authorizes a complete bank:

```powershell
& $blender --factory-startup -b $candidate -t 2 --python-exit-code 1 --python (Join-Path $media 'render.py') -- --candidate $candidate --view all --samples 8 --still-samples 16
py -3 -B (Join-Path $media 'package_video.py')
py -3 -B (Join-Path $media 'compose_overview.py')
```

All three tools default `--root` to the exact D: bank root. The full bank is
`media_bilinear_fixed_v1`; fresh delivery is `Downloads/Lord_Cloak_Walk_R36_Fixed`.
Use `--resume` for existing renderer/package banks after interruption. Recipes,
candidate, native profile, lights, camera and samples must stay frozen across
resumes. Changed inputs/settings require a fresh bank. No GIFs, ZIPs, game or
desktop writes are produced.

The inherited bounded pixel guard refuses nonfinite/black images before native
receipt publication, preserves failed pending PNGs and unique diagnostics, and
checks partial/completed resume images, packaging source/stills, all decoded
component frames and every overview quadrant. The prior actual Blender image
loader regression and pinned system Python/Pillow RED/GREEN evidence apply to
the unchanged guard. `FREEZE.json` binds this new fork, native/runtime defaults,
external fixed checker/gate and actual input connectivity/storage probes.

Future delivery remains four 60-frame 30fps two-second MP4s, a full 2x2 overview,
five stills including blue rear and twelve decoded full-frame JPG sheets. Every
file is below 5 MB. Fixed connectivity/pixel transport does not imply contact or
appearance acceptance; final contacts and measured seam remain unknown until
the new native candidate is audited. No source edits after final FREEZE/dispatch.
