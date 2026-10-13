# R36 complete walk media

GPU v2 is the final serial rendering recipe. The original bank and packaged media
require complete visual inspection before author acceptance.
The recorded native cycle is actual frames 240..360 from 361 samples. Its
34.1369906 mm seam remains OPEN. Media cannot certify cloth contact or loop closure.

From the repository root, render one serial Blender process:

```powershell
$media = Join-Path (Get-Location).Path 'art/lord/varangian_base/walk_cloak_r36/media_gpu_v2'
$blender = Join-Path $env:ProgramFiles 'Blender Foundation/Blender 4.4/blender.exe'
$candidate = 'C:/CodexArtBackups/lord-varangian/walk_cloak_r36/recovered_v1/Lord_R36_Cloaked_Walk.blend'
& $blender --factory-startup -b $candidate -t 2 --python-exit-code 1 --python (Join-Path $media 'render.py') -- --candidate $candidate --bank media_gpu_v2 --view all --samples 8 --still-samples 16 --resume
py -3 -B (Join-Path $media 'package_video.py') --bank media_gpu_v2 --resume
py -3 -B (Join-Path $media 'compose_overview.py')
```

`--view` accepts `all`, `quarter`, `right_side`, `rear_quarter`, or `rear`.
`--samples` and `--still-samples` accept 8 or 16. Keep candidate, bank, recipes,
dependencies and settings frozen across resumes. A changed candidate or recipe
requires a fresh `media_*` bank. The package destination is the requested account's
`Downloads/Lord_Cloak_Walk_R36`, derived from LOCALAPPDATA rather than this host's
redirected USERPROFILE.

The original CPU recipes remain frozen. Root copied those recipes into GPU v1,
then copied GPU v1 into GPU v2 and changed only rendering device/cache/denoiser
setup and its explicit intent metadata. All copies keep the same original actor,
recovered candidate, raw samples, cameras, production lights and scoped wool tint.
Each bank retains its own recipe hashes and receipts; never combine their frames.

| Recipe folder | External bank | Device/cache/denoiser | State |
| --- | --- | --- | --- |
| `media_review` | `media_v1` | CPU, no persistent data, original CPU denoising | Root stopped its own process; partial receipts preserved |
| `media_gpu_v1` | `media_gpu_v1` | RTX 3080 Ti CUDA, persistent data, CPU denoising | Root stopped its own process; partial receipts preserved |
| `media_gpu_v2` | `media_gpu_v2` | RTX 3080 Ti CUDA, persistent data, GPU OPTIX denoising | Final serial delivery render |

Only GPU v2 supplies the final package commands above. Changing devices or
denoisers changes the rendering intent; resuming a prior bank with another
recipe is refused. This README is documentation and is excluded from frozen
recipe hashes. No frozen Python recipe was changed for this documentation update.

Each view produces 60 native frames 240,242,...358 at 480x576. Playback is 30 fps,
exactly 2 seconds. Stills are 640x720 at frame 240. The rear view additionally renders
blue cape cloth. Cameras match R35. The production `hoplite-b` key/fill/world are
created by the pinned atlas setup. GPU v2 retains the two-thread process limit and
fixed seed while using only the verified RTX 3080 Ti CUDA device, persistent data,
and GPU OPTIX denoising. The exact R36 cape uses a private copied
wool shader; its original DATA slots are restored before only the private clone's
inherited fake user is cleared. Existing purple/gold slots are checked unchanged.
There are no native saves, game writes, desktop calls, GIFs, native copies or ZIPs.

Raw frames and all per-image receipts live under the external R36 `media_gpu_v2` bank.
The renderer creates an immutable image receipt, finalizes the PNG without
overwriting, then atomically updates `checkpoint.json` after every image. Resume
validates hashes, CRCs, dimensions, candidate/frame/camera/sample metadata and
the immutable view intent. A receipted pending image can be finalized. An
unreceipted final image is preserved and refused. A bank-wide PID lock prevents
concurrent render processes; a stale lock is preserved before replacing it only
when its PID is demonstrably absent.

The packager verifies every frame and still before producing four individual
H264 MP4s, five unchanged stills, and twelve JPG contact sheets. Each sheet has
twenty complete 480x576 decoded frames; the sheets cover all 240 frames for actual
visual inspection. Every video is probed and every frame decoded; decoded pixels
must have mean absolute RGB error below 3 and every frame below 5 versus PNG input.
The overview is 960x1152, a full-size 2x2 MP4. Every quadrant of all 60 overview frames
is compared against its component MP4 with the same transport bounds. Decoder
buffers are streamed, and all delivered files must be below 5,000,000 bytes.

`MEDIA.json`, `OVERVIEW.json`, artifact receipts and source/build/raw hashes provide
provenance. Executable hashes pin Blender 4.4, FFmpeg and FFprobe. Dependency hashes
pin the rendering helpers/config and packaging Python/NumPy/Pillow entry points.
These are transport/provenance checks; preservation/contact audit, complete visual
inspection, actual player playback and author approval remain separate.
