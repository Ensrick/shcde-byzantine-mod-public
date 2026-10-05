# Border Rider R84 — straight-rear shooting while riding

Status: verified native candidate ready for author playback review.
No export or installation. The author accepted the shown R83 rear-right riding
shot on 2026-10-04 (“Good! Next!”). This next action turns through the rider's
left, preserving the earlier accepted R79 stationary rear turn.

## Source and allowed changes

Reconstruct the exact complete R79 stationary rear action from its original
rear keys, native rotation curves, connected thoracic turn, calibrated arm
hinges and grip-consistent forearm correction. Carry that entire upper body,
hands, bow, arrow and slung spear onto R80's connected galloping pelvis/legs
and independent 0.8-second horse clock. Preserve actual original finger poses
and mesh/UV/material data. Reins stay saddle-side, outside the shooting hands.

Do not reuse straight R67 keys or rotate R83 farther right. Do not reapply the
rejected world-space outward forearm fit after the rear turn. The shield uses
the exact accepted R74 fitting [13, .010, -4, .004, .002] once on the evaluated
moving forearm. No separate shield counter-rotation. Torso turns left by at most
120 degrees; inherited arm motion supplies the remaining rearward aim.

Shot timing remains 3.6 seconds plus 0.4 seconds settled recovery, at 30fps.
The complete turn ramps from 0.82 to 1.82 seconds, holds to 2.20 and returns by
3.0; release remains 2.05 seconds. Runtime rate/release integration is separate.

Installed UAL1/UAL2/KayKit source discovery has no mounted bow donor. This is a
local adaptation, not a new human motion capture. Existing human-authored
body, horse and gear dependencies retain their provenance and hashes.

## Checks and review

Evaluate 120 primary frames and 15 samples at each of three additional gait
offsets, plus five fresh loop neighbors/endpoints. Check actual evaluated seat,
native bone lengths, complete upper-body rigid transport, original fist,
calibrated hinge/bend/twist, nonempty elbow skin/torso contacts, physical bow
length/string/grip, shield/equipment contacts and continuity. Compare torso
crossings to the matched R79 stationary sample; report inherited entry/rest
contacts rather than relabel them zero. Reject any shield-torso crossing during
the turn. Slung-spear overlap remains the separately accepted known limitation.

Render every native frame from fixed full-horse side and game cameras with
production Cycles materials/lighting. Review complete phase banks and critical
draw poses before sending the native MP4. Numerical limits are local regression
guards, not clinical anatomy or continuous-collision proof. Playback acceptance,
mantle/cloth, remaining directions/horse facings, coats/loadouts, native layer
composition, sprite export and runtime installation remain pending.

## Reproduce

```powershell
& art/varangian/gear/run_blender.ps1 `
  -Blend art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend `
  -Script art/border_rider/candidates/shared_mount/render_riding_rear_r84.py `
  -Tag border_rider_r84_review -TimeoutSec 1800
& art/varangian/gear/run_blender.ps1 `
  -Blend art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend `
  -Script art/border_rider/candidates/shared_mount/probe_riding_loop_r84.py `
  -Tag border_rider_r84_loop -TimeoutSec 1800
$taskPython = 'C:\Users\danjo\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe'
& $taskPython art/border_rider/candidates/shared_mount/compose_riding_rear_r84.py
& $taskPython art/border_rider/candidates/shared_mount/verify_riding_rear_r84.py
```

Uses the existing scoped R78 encoder. Here, ignored `_frames` is a junction to
`D:\CodexArtReviews\border_rider_review_scratch\r84_frames`; ordinary ignored
directories work elsewhere. No desktop or game launch.

## Evaluation trap found in this adapter

The first native trial stopped after frame 1 with `KeyError: ('Idle', 0.0)`.
R80's equipped application replaces the live horse-sample registry with its
single moving frame. Re-evaluating R79 afterward must install that source frame's
own native horse sample first, then let R80 install the composed moving sample.
This fixes a stale evaluation lookup, without changing horse or rider motion.
The failed first trial produced no finished preview or passing receipt.

## Completed evidence

All165 equipped samples and five fresh loop samples pass. All240 native
672-pixel RGBA frames, frozen source hashes and media hashes verify. Maximum
source-fist geometry error is 2.8e-06m; upper-body
rigid transport matrix error is 1.67e-06. The
maximum leftward torso turn remains 120.00 degrees.

Seat position error is 0.00049mm; maximum adjacent
native step is 16.21 degrees. Shield/bow, string, arrow
and horse contacts are zero at sampled poses. Entry/rest shield-torso observations
remain at up to 94 pairs, with no increase over
each matched R79 phase and no turn-phase crossing. Slung-spear clearance is not
newly certified. Loop pose matrix error is 2.38e-06; immediate
seam step is 2.75 degrees.

Complete side/game phase banks, matched preceding-direction views and native
full-draw stills were inspected. The full horse and connected seated body remain
visible through entry, leftward turn, draw, release and recovery. Actual playback
and hidden anatomy remain for author review. MP4 decodes360 native frames at30fps,
three complete four-second repetitions. GIFs preserve four seconds; no bitmap
motion interpolation. This is a scoped local adaptation, not a universal solver.

## Author approval

2026-10-04: “Excellent! Next”. The shown R84 straight-rear riding shot,
turning through the left, is accepted. Other aims/horse facings, cloth, export
and runtime integration remain pending. Generation-time receipts retain their
earlier pending status; this verdict and CURRENT_ART record subsequent approval.
