# R35 complete cloth-walk media tools

These scripts are prepared for the R35 native solve; writing them does not prove
native art quality or author acceptance. They do not launch the game or desktop.
Render-only tint copies are never saved into the native candidate.

`render.py` receives the new output folder as its last argument through the
checked headless Blender runner. Use exactly these output directories below
`C:/CodexArtBackups/lord-varangian/walk_cloak_r35`:

- `review__quarter`
- `review__right_side`
- `review__rear_quarter`
- `review__rear`

The candidate must belong to that root and match its adjacent `build.json` and
raw native-sample hash. The unchanged actor is pinned to approved R34 SHA256.
Only newly added cloak replay is shown; every unflagged material slot, including
fixed R33 purple and R34 gold, is protected during all rendering.

All four views render native 240..358 step2: sixty 480x576 PNG frames at16 fixed
Cycles samples, then a 30fps two-second MP4. First-frame stills use640x720/64
samples; rear also gets a blue-team cloak still. Production lights are used.
The old general team helper runs first; cloak slots are restored to their native
DATA shader before the scoped R35 preview helper applies red/blue. Wool bump,
weave, roughness and sheen routes remain intact. Other team-flagged pieces remain
red for the blue cloak comparison; that still tests the cloak specifically.

After all native preservation/material/cloth audits and all four renders exist,
run bundled Python on `package_video.py`. It validates source hashes and every
frame before creating `C:/Users/danjo/Downloads/Lord_Cloak_Walk_R35`. Installed
FFmpeg7.1 and FFprobe6.1 bytes are pinned to the verified R34 transport hashes.
The encoder is H264/CRF18/yuv420p/BT709. Each MP4 is probed and all60frames decoded
in memory, with meanRGB transport error bounded. Each decoded frame appears once
on a native-resolution contact sheet,20perpage,3pages perview. Twelve sheets and
five stills are retained alongside the four MP4s. No GIF or pixel recoloring.

Review every sheet and still. The root owner records the actual `VISUAL_REVIEW.json`
in the R35 main folder, including status, candidate SHA,240decoded frames,
4views,12sheets, native240..358step2, and the inspected still/sheet hashes from
`MEDIA.json`. Source and candidate remain immutable and separate from this review.

`prune_intermediates.py` is gated on that completed review and the retained media
hashes. Default invocation only writes a prevalidated plan. Only explicit
`--execute` unlinks the exact240new PNG intermediates after validating all paths
and hashes before any deletion. No recursive deletion. It preserves original
R34, the R35 native candidate/raw samples, recipes/logs/receipts, videos, stills
and sheets. Do not dispatch render, encoding or cleanup without root go-ahead.

Native replay continuity, cloth/body collisions and raw simulation agreement are
separate native audits. The2second video excludes endpoint360 to avoid a duplicated
actor pose; the native audit still includes360 and measures the actual cloak seam.
No synthetic loop closure, smoothing, interpolation or altered actor motion is
performed by this media pipeline. MP4 is lossy and opaque, not a game-sprite asset.

## Optional single-video overview

After the package and native/visual checks, root may run `compose_overview.py`
with bundled Python. It consumes only the four current MP4 hashes recorded in
`MEDIA.json` and preserves that manifest and every original component. It creates
`all_angles_walk.mp4`: 960x1152, with quarter/right-side across the top and
rear-quarter/rear across the bottom. Each quadrant retains its original480x576
pixels;60frames at30fps/2seconds, H264/CRF18/BT709. No labels or image resizing.

All60overview frames are decoded and each of the240component quadrants is compared
with the corresponding decoded source, with bounded additional lossy transport.
Separate `OVERVIEW.json` records input/media/recipe/instruction/output hashes,
literal encoding/decode arguments, probe output and per-frame component errors.
Do not run it before root go-ahead or overwrite an earlier output after failure.
The overview supplements the four full-resolution views; it does not replace
their visual-review gates. It remains outside the original MEDIA/pruning scope,
and needs its own actual visual inspection before embedding as the final preview.

## Stopped-render recovery branch

The later recovered native candidate is separate from the original failed solve.
Its frozen `render_recovered.py` jobs produced partial PNGs before three900second
timeouts; rear produced all60redframes and then failed preview-clone cleanup.
Original completion receipts, logs, dispatch snapshots and PNGs remain retained.

`resume_render.py` reuses only the frozen original initialization and record
schema, not the original folder-creation/full-render loop. It checks exact source,
build, raw samples, original/common/dependency hashes and dispatch snapshot, plus
each inherited PNG's CRC, dimensions, File, Frame, Camera and samples. Original
workers must be absent. A separate rerender of inherited000 is checked before
accepting any partial sequence; only absent indices may be rendered. Right-side
passed exact decoded pixels and completed8missing frames in this first branch.

The other views' first probes differed sparsely by1LSB, so the separate
`resume_render_v2.py` uses the disclosed precision gate documented in
`RESUME_PROBE_PRECISION.md`. It preserves the first probe/failure evidence and
refuses to run concurrently with the prior exact view's resume PID. All source,
native geometry and material inputs remain exactly held. No pixel edits.

The original cloth helper remains frozen. `RESUME_DEPENDENCIES.json` pins the
separate `material_review/cloth_preview_resume.py`, which restores private OBJECT
override ownership before switching to DATA. Actual right-side receipt found
source fake-user=true but preview clone fake-user=false, then zero users after
restoration. Fake-user inheritance is not established as the failure cause.
Source shader and flags remain unchanged; preview tint/PBR is identical.

Completed `render.json` retains the original recovered recipe as the underlying
recipe hash, and additionally records actual resume recipe/helper hashes, stop
receipt, original snapshot, inherited file hashes, probe precision, only missing
indices rendered and cleanup ownership counts. The frozen recovered packager
consumes this original schema. Root owns packaging and visual/native approval;
resume jobs save no native scenes and do not imply cloth-loop or collision quality.

## Actual recovered R35 branch

The original361-frame recipe above is frozen evidence, not the selected output.
The actual solve checkpoint contains301 samples0..300. Selected native cloth
120..240 maps exactly to the approved periodic actor240..360. Use
`render_recovered.py` and `package_video_recovered.py` for this candidate, not
the original render/package scripts. The full60-frame display window remains
240..358step2; the actual cloth sample window is120..238step2. Endpoints are
audited separately. The cape's283mm end-to-start gap is unfinished and no
synthetic closure is applied. This is a motion review, not a game-ready loop.

The first four original jobs are retained in
`C:/CodexArtBackups/lord-varangian/walk_cloak_r35/ORIGINAL_RENDER_COMPLETION.json`.
Three reached the15minute runner bound; rear completed all60 red frames before
its private preview-material cleanup failed. Resume evidence must retain those
outcomes and validate inherited frames against immutable source/recipe hashes,
Blender PNG metadata and a deterministic rerender. Missing frames are rendered
from the same native candidate. No source/candidate material is changed or saved.
