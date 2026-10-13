# R37 cape-weight media fork

Draft only. The author rejected R36 because the cape is too bouncy and lacks
weight. Root owns the native damping/mass investigation; this fork changes no
native motion, body, garment geometry, attachments, equipment or animation.
R34 remains protected; all R36 native and media evidence remains immutable.
Do not render until root freezes the actual R37 native candidate and authorizes
media dispatch. A completed render is separate from natural cloth or acceptance.

This fresh recipe fork preserves R36's production cameras/lights, wool shader,
red/blue tint, resolutions, 30 fps playback, H264 transport and all-frame bounded
pixel refusal. Its only initial code changes are the R37 artifact identities,
source/bank/Downloads paths, default bank and explicit reuse of the unchanged
R36 fixed-connectivity checker. Existing dependencies remain hash pinned.

Proposed authority (root must confirm before final FREEZE):

- Source root: `C:/CodexArtBackups/lord-varangian/walk_cloak_r37`.
- Candidate: `damped_v1/Lord_R37_Cloaked_Walk.blend`.
- Replay object: `Lord_R37_Native_Cape_Replay`.
- Physical sheet: 4,380 vertices, 4,248 quads, 8,496 fixed oriented triangles.
- Raw native result: 121..961 actual samples; one exact 121-sample review slice.
- Saved replay: scene 240..360, native actor 60 fps, no invented loop closure.
- Writable media root: `D:/CodexArtWork/Lord_Cloak_Weight_R37` only.
- Fresh review output: `C:/Users/danjo/Downloads/Lord_Cloak_Weight_R37`.

The saved Triangulate FIXED modifier must precede the intact 2 mm Solidify.
Before rendering, the recipe checks raw/native build hashes, original R34 actor
hashes and exact finite raw slice; fixed oriented triangles at all 121 integer
and 120 half-frame saved replay samples; protected purple/gold material slots;
Blender/runtime dependencies and pinned GPU/device settings. Connectivity and
pixel transport do not establish body/self-contact, loop closure or naturality.
The native setup/profile receipt is retained in the render manifest without
asserting that damping has been tuned successfully.

After root final-freezes inputs and authorizes the matched diagnostic triplet:

```powershell
$media = Join-Path (Get-Location).Path 'art/lord/varangian_base/walk_cloak_r37/media_v1'
$blender = Join-Path $env:ProgramFiles 'Blender Foundation/Blender 4.4/blender.exe'
$candidate = 'C:/CodexArtBackups/lord-varangian/walk_cloak_r37/damped_v1/Lord_R37_Cloaked_Walk.blend'
& $blender --factory-startup -b $candidate -t 2 --python-exit-code 1 --python (Join-Path $media 'render.py') -- --candidate $candidate --diagnostic-stills --still-samples 16
```

This produces only rear/right-side scene 330 and rear-quarter scene 282 at
640x720 under `media_v1_diagnostics`, with exact actual raw frame mapping.
It does not produce a complete walking bank or prove the cape has less bounce.

After root authorizes the complete four-view review:

```powershell
& $blender --factory-startup -b $candidate -t 2 --python-exit-code 1 --python (Join-Path $media 'render.py') -- --candidate $candidate --view all --samples 8 --still-samples 16
py -3 -B (Join-Path $media 'package_video.py')
py -3 -B (Join-Path $media 'compose_overview.py')
```

Dispatches are serial. `--resume` reuses only pinned native/recipe/sample inputs
and receipted images after interruptions; changed settings require a fresh bank.
Full delivery is four 60-frame, two-second MP4s, a 2x2 overview, five stills
(including blue rear), and twelve decoded full-frame JPG sheets. Each delivery
file stays below 5 MB. No native saves, edits to frozen historical files, GIFs,
ZIPs, game writes, desktop use, sprites or deployment are produced.

Before final dispatch write a fresh `FREEZE.json` binding the actual native
recipe, candidate/setup/build/raw hashes, these eight production recipes,
README, unchanged dependencies and real input/storage probes. Do not inherit
R36's freeze as though it proves new inputs. After freeze no recipe edits are
allowed; put observations and review receipts in separate new files.

## Same-speed weight comparison

After all four R37 videos are packaged, `compare_side.py` can assemble the
existing verified R36 and R37 right-side MP4s side by side. R36 is left;
R37 is right. It does not rerender or save a native scene. It requires the same
actor source/phases, camera, lights, wool tint, render sampling, duration and
playback rate, and pins the exact historical R36 MEDIA, package, render and
side-video hashes. All 60 output pairs are decoded and both halves pixel-guarded
and compared to the actual source videos with bounded H264 loss. Three new JPG
sheets cover the 60 actual decoded pairs. `SIDE_COMPARISON.json` is separate from
the immutable original MEDIA/OVERVIEW transport receipts. Actual native loop
reset values remain reported; no artificial closure or retiming is allowed.

```powershell
py -3 -B (Join-Path $media 'compare_side.py')
```

Before the R37 candidate is ready, the read-only command
`py -3 -B .../compare_side.py --old-only-preflight` verifies the frozen historical
inputs, codec/runtime and all 60 real decoded R36 right-side frames. It writes
no output and is not a R37 appearance/weight check. The comparison tool's own
hash must be included separately in the new FINAL FREEZE before dispatch.
