# Sentinel R16 — current-look level shooting draft

Requested preview: take an arrow from the hip quiver and shoot. The level
shooting checkpoint is replayed on the current accepted body/helmet/round-shield
assembly. This is a **draft awaiting author review**, with a known string-fitting
issue. It is not a sprite-export freeze or a claim that shooting is finished.

- `sentinel_shoot_close_r16.gif` / `.mp4`: close three-quarter loop.
- `sentinel_shoot_game_r16.gif` / `.mp4`: exact sprite camera, enlarged 4× nearest.
- `out/key_poses.png`: retrieve, withdraw, nock, draw, loose and recover.
- `out/full_draw_views.png`: front, side, three-quarter and unobstructed arm views.
- `SHOOTING_REQUIREMENTS.md`: carrier phase/slot/timing research and human references.

The model is the immutable R15 diamond-ring scene, SHA-256
`407f55fb2f3dbfba910de23b39e1f896afb09f25b394c9db7b43b07123df4d0e`.
The exact baseline, protected scope and provenance are in `contract.json`.
The old B3 adapter hides later Sentinel attachments; only the accepted back
shield visibility and collision selection are restored here. No saved body,
rest skeleton, old action, approved pattern, shared helper or runtime edit.
Borrowed gear is dressed in memory. No dressed scene is saved or distributed.

## Coverage and limitations

Fresh reopen verifies clean source mesh/UV/weights/attachment fingerprints,
rest-bone matrices and saved-action keys against `baseline_state.json`.
The review reopens and replays `frames.json` rather than relying on a live
solver's unsaved state. All 17 level phases render in two views with atlas
Cycles lights, materials and red team tint; nine key-pose views render separately.
All 23 evaluated selected meshes are nonempty. The original B3 finger-local
poses are retained (maximum matrix-entry error under 0.000001).

The measured quiver-top target is within 0.001 mm of the right grip in draw 1;
the largest sampled right-hand target error is about 0.001 mm. These are target
checks, not an independent anatomical grip calibration. Held-arrow visibility
switches off exactly on release 6. The engine's flying projectile is not part
of the unit review. No new live-game timing or state-transition test is claimed.

Bow/body checks found zero triangle pairs outside the named 12 cm grip-contact
exclusions at 17 unique poses and 16 interpolated half-phase samples.
**String/body checks did not pass**: current shoulder/chest/sleeve crossings
remain during drawing and release. `string_contacts.json` localizes the raw
pairs. The cant and chest-turn probes (`cant_probe.json`, `chest_probe.json`)
did not establish a consistently clear correction, so none is adopted.
`frames.json` retains the initial motion unchanged.

Raw arrow-body pairs are recorded, with a metric limitation: centroid-based
grip exclusion cannot fully isolate intended endpoint contacts on long shaft
triangles. These counts are not certified penetration measurements. Rotation
steps are recorded as diagnostics; neither continuity nor complete anatomical
quality is certified. Full arm/body contacts and continuous collision freedom
are untested. These limitations are explicit review items, not passes.

The 40 fps MP4 duplicates each carrier table entry for three updates, 129
frames / 3.225 seconds. GIF events are rounded to 10 ms, totaling 3.220 seconds.
There is no smoothing or added pause; this is the discrete game phase cadence.
The game camera is enlarged for viewing only. No atlas was generated/installed.

All seven shield patterns remain approved in the R15 registry. This preview
uses the diamond version as a sample and does not select a permanent default.
Up/down shooting exists in B3 but is **pending current-look review**. Existing
animation approvals are not upgraded or revoked by this level-shot preview.

## Reproduce

Use headless Blender 4.4 with `--factory-startup -t 2 --python-exit-code 1
--python art/sentinel/review/shot_r16/review.py -- <stage>`.
Stages: `solve`, then `poses`, inspect key frames, then `clips`, then `audit`.
The optional `contacts`, `probe_cant`, `probe_chest` stages are diagnostic only.
Run `compose.py` with the workspace Python/Pillow; `encode.py -- close` and
`encode.py -- game` run in Blender and use its bundled video encoder.
Use one fresh Blender process per stage. Shared imported scripts, local gear
files and settings are hashed in the audit and final manifest. Media stays local
and ignored; source/records/scripts are versioned.
