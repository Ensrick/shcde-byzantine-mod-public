# R36 complete walk media

State: tools prepared; root dispatch and complete visual inspection pending.
The recorded native cycle is actual frames240..360 from361 samples. Its
34.1369906mm seam remains OPEN. Media cannot certify cloth contact or loop closure.

From the repository root, render one serial Blender process:

```powershell
$media = Join-Path (Get-Location).Path 'art/lord/varangian_base/walk_cloak_r36/media_review'
$blender = Join-Path $env:ProgramFiles 'Blender Foundation/Blender 4.4/blender.exe'
$candidate = 'C:/CodexArtBackups/lord-varangian/walk_cloak_r36/recovered_v1/Lord_R36_Cloaked_Walk.blend'
& $blender --factory-startup -b $candidate -t 2 --python-exit-code 1 --python (Join-Path $media 'render.py') -- --candidate $candidate --bank media_v1 --view all --samples 8 --still-samples 16 --resume
py -3 -B (Join-Path $media 'package_video.py') --bank media_v1 --resume
py -3 -B (Join-Path $media 'compose_overview.py')
```

`--view` accepts `all`, `quarter`, `right_side`, `rear_quarter`, or `rear`.
`--samples` and `--still-samples` accept8 or16. Keep candidate, bank, recipes,
dependencies and settings frozen across resumes. A changed candidate or recipe
requires a fresh `media_*` bank. The package destination is the requested account's
`Downloads/Lord_Cloak_Walk_R36`, derived from LOCALAPPDATA rather than this host's
redirected USERPROFILE.

Each view produces60 native frames240,242,...358 at480x576. Playback is30fps,
exactly2seconds. Stills are640x720 at frame240. The rear view additionally renders
blue cape cloth. Cameras match R35. The production `hoplite-b` key/fill/world are
created by the pinned atlas setup. CPU Cycles uses two threads, a fixed seed,
denoising and no persistent render data. The exact R36 cape uses a private copied
wool shader; its original DATA slots are restored before only the private clone's
inherited fake user is cleared. Existing purple/gold slots are checked unchanged.
There are no native saves, game writes, desktop calls, GIFs, native copies or ZIPs.

Raw frames and all per-image receipts live under the external R36 `media_v1` bank.
The renderer creates an immutable image receipt, finalizes the PNG without
overwriting, then atomically updates `checkpoint.json` after every image. Resume
validates hashes, CRCs, dimensions, candidate/frame/camera/sample metadata and
the immutable view intent. A receipted pending image can be finalized. An
unreceipted final image is preserved and refused. A bank-wide PID lock prevents
concurrent render processes; a stale lock is preserved before replacing it only
when its PID is demonstrably absent.

The packager verifies every frame and still before producing four individual
H264 MP4s, five unchanged stills, and twelve JPG contact sheets. Each sheet has
twenty complete480x576 decoded frames; the sheets cover all240 frames for actual
visual inspection. Every video is probed and every frame decoded; decoded pixels
must have mean absolute RGB error below3 and every frame below5 versus PNG input.
The overview is960x1152, a full-size2x2 MP4. Every quadrant of all60 overview frames
is compared against its component MP4 with the same transport bounds. Decoder
buffers are streamed, and all delivered files must be below5,000,000bytes.

`MEDIA.json`, `OVERVIEW.json`, artifact receipts and source/build/raw hashes provide
provenance. Executable hashes pin Blender4.4, FFmpeg and FFprobe. Dependency hashes
pin the rendering helpers/config and packaging Python/NumPy/Pillow entry points.
These are transport/provenance checks; preservation/contact audit, complete visual
inspection, actual player playback and author approval remain separate.
