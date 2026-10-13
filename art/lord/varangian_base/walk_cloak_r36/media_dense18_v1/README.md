# R36 dense18 media fork

This is a new fork of the frozen GPU v2 media recipes. It keeps the wool shader,
red/blue palette, original actor, protected purple/gold, production lights,
cameras, resolutions, timing, CUDA/OPTIX setup and bounded H264 transport.
Only dense native authority/default destinations, pixel refusal, and an optional
stills-only inspection path change. Original GPU/repair banks remain untouched.

The future candidate is
`C:/CodexArtBackups/lord-varangian/walk_cloak_r36/native_dense18_v2/Lord_R36_Cloaked_Walk.blend`.
The renderer verifies its actual build/candidate/source/raw/setup hashes, full
native profile, 1554 vertices, 1476 quads and 121 exact replay phases. Actual raw
sample count may vary from 121 to 601 because native frames 0..600 are inclusive.
The selected raw review is exactly 121 stored samples; no generated closure or
post-processing is accepted. Replay remains original actor frames 240..360.

Root must freeze the native candidate and complete the fit/contact checks before
render dispatch. From the repository root, inspect side then rear-quarter stills:

```powershell
$media = Join-Path (Get-Location).Path 'art/lord/varangian_base/walk_cloak_r36/media_dense18_v1'
$blender = Join-Path $env:ProgramFiles 'Blender Foundation/Blender 4.4/blender.exe'
$candidate = 'C:/CodexArtBackups/lord-varangian/walk_cloak_r36/native_dense18_v2/Lord_R36_Cloaked_Walk.blend'
& $blender --factory-startup -b $candidate -t 2 --python-exit-code 1 --python (Join-Path $media 'render.py') -- --candidate $candidate --view right_side --stills-only
& $blender --factory-startup -b $candidate -t 2 --python-exit-code 1 --python (Join-Path $media 'render.py') -- --candidate $candidate --view rear_quarter --stills-only --resume
```

After reviewing those stills, complete the serial bank and package:

```powershell
& $blender --factory-startup -b $candidate -t 2 --python-exit-code 1 --python (Join-Path $media 'render.py') -- --candidate $candidate --view all --samples 8 --still-samples 16 --resume
py -3 -B (Join-Path $media 'package_video.py') --bank media_dense18_v1
py -3 -B (Join-Path $media 'compose_overview.py')
```

External bank: `C:/CodexArtBackups/lord-varangian/walk_cloak_r36/media_dense18_v1`.
Fresh account delivery: `Downloads/Lord_Cloak_Walk_R36_Dense18`. A stills-only run
receipts its images and leaves the full walk pending; its exact settings must
match the later resume. Use `--resume` after interruption. Changed native source,
recipes, samples or lighting require a fresh bank. Native saves remain zero.

The eighth production module, `pixel_guard.py`, inspects one bounded RGB buffer
at a time. Native capture uses actual `bpy.data.images.load(...).pixels` and
removes only its private image datablock. Refusal happens before an image receipt
or final-image publication; rejected pending PNGs and a unique JSON diagnostic
remain preserved. The guard also checks partial/completed native resume images,
all packaging source frames/stills, every decoded component frame, and every
overview quadrant. It requires finite values, mean RGB above 0.005, RGB standard
deviation above 0.01 and maximum RGB above 0.1. These reject empty/black images;
they do not establish anatomy, cloth clearance or naturality.

`check_pixel_guard.py` is an image-only regression helper, separate from the eight
production recipe hashes. It uses the preserved actual black PNG and actual
native frame354 rerender, requiring RED and GREEN respectively. It opens no
native scene, performs no render/solve/save and pins its Blender/Python/NumPy/
Pillow availability profile. System Python/Pillow uses the same pinned packaging
runtime. Their immutable external receipts and final fork hashes are recorded
in `FREEZE.json`. No module edits are permitted after final FREEZE/dispatch.

Delivery remains four 60-frame, 30fps, two-second MP4s, a full 2x2 overview, five
stills including blue rear and twelve decoded all-frame JPG sheets. Every file
is below 5 MB. Full pixel inspection, cloth contacts, measured loop seam, actual
player playback and author acceptance remain separate from transport/refusal.
