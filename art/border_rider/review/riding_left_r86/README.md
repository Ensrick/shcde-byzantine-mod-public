# Border Rider R86 — shooting directly left while riding

Status: verified native candidate ready for author playback review. Not installed.
No export or installation. Following the author's R85 approval (“Good, next!”),
this candidate changes the relative aim to +90 degrees, directly left of the
horse. It is direction seven in the eight-direction riding-shot checklist.

## Source and allowed change

R80 complete continuous shooting action and string-reachable draw, using the
existing independent 0.8-second horse/gait/seat clock. Reuse the R85 native
direction adapter with torso and aim both +90 degrees. There is zero additional
arm aim, so the adapter's extra-arm refit and forearm correction are not run.
The whole native upper chain, real wrists, original local fingers and bow/arrow
targets follow the connected chest turn. Slung spear follows the same chest;
reins stay saddle-side. No image mirroring or mesh deformation.

Bottom/middle/top spine share 15/45/40 percent. Keep exact R74 shield fitting
[13, .010, -4, .004, .002] on the evaluated forearm. Preserve protected mesh,
UV, weights and production materials. Do not rerun world-space outward roll or
counter-rotate the shield independently. Prior approved actions stay separate.

Timing remains 3.6 seconds plus 0.4 seconds settled recovery at 30fps. The turn
ramps from 0.82 to 1.82 seconds, holds to 2.20 and returns by 3.0. Release is at
2.05 seconds. These preview timings do not set unit stats/runtime event timing.

Installed UAL1/UAL2/KayKit discovery has no mounted bow donor. This is adaptation
of existing local motion, not new human motion capture. Inherited human-authored
body/horse/bow provenance and actual source/dependency hashes are preserved.

## Checks and review

Evaluate 120 complete primary poses and 15 phases each at three other gait
offsets, plus five fresh seam/endpoints. Check connected seat, upper-chain rigid
transport, native lengths, original fists/fingers, real wrist targets,
calibrated hinge/bend/twist, nonempty elbow skin/body contacts, physical bow
string/length/grip, shield/equipment contacts and adjacent continuity. Enforce
a 0–90 degree trunk envelope and zero extra arm rotation. Compare shield/torso
contacts to matched R80 source poses; entry/rest observations stay disclosed,
and any turn-phase torso crossing fails. Slung-spear overlap retains its earlier
scoped acceptance; it is not newly certified.

Render 240 native full-horse side/game frames using production Cycles materials
and lighting. Inspect complete phase banks, matched R85/R86 phases and native
full-draw stills before sending a looping native MP4. Numerical bounds are local
guards, not clinical ROM or continuous collision proof. Playback and occluded
anatomy remain for author review. Mantle/cloth, remaining directions/horse facings,
coats/loadouts, transitions, sprite export and runtime integration remain pending.

## Reproduce

```powershell
& art/varangian/gear/run_blender.ps1 `
  -Blend art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend `
  -Script art/border_rider/candidates/shared_mount/render_riding_left_r86.py `
  -Tag border_rider_r86_review -TimeoutSec 1800
& art/varangian/gear/run_blender.ps1 `
  -Blend art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend `
  -Script art/border_rider/candidates/shared_mount/probe_riding_loop_r86.py `
  -Tag border_rider_r86_loop -TimeoutSec 1800
$taskPython = 'C:\Users\danjo\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe'
& $taskPython art/border_rider/candidates/shared_mount/compose_riding_left_r86.py
& $taskPython art/border_rider/candidates/shared_mount/verify_riding_left_r86.py
```

Uses the existing scoped R78 encoder. Here ignored `_frames` is a junction to
`D:\CodexArtReviews\border_rider_review_scratch\r86_frames`; ordinary ignored
directories work elsewhere. All Blender work is headless.

## Completed evidence

All165 equipped samples and five fresh seam samples pass. All240 native
672-pixel RGBA frames, frozen source hashes and media hashes verify. Maximum
actual wrist target matrix error is 4.77e-07;
original finger-local error is 7.57e-07.
Maximum torso turn is 90.00 degrees. The paired
grips were reachable without any common translation (maximum measured reach
correction 0m).

Seat position error is 0.00049mm;
maximum adjacent native step is 16.21 degrees.
Sampled shield/bow, string, arrow and horse contacts are zero. Inherited
shield-torso observations remain at 94 pairs
in entry/rest; every matched R86 sample is no greater than its R80 baseline.
The verifier freezes that baseline's path/hash separately. Slung-spear
clearance is not newly certified. Loop matrix error is
1.55e-06, immediate seam step
2.75 degrees.

Complete phase banks, matched R85/R86 views and native full-draw side/game
frames were inspected. Horse framing and connected seated body are retained
through entry, draw, release, turn and recovery. Occluded anatomy and actual
playback remain for author review. MP4 decodes360 frames at30fps, three complete
four-second repetitions; GIFs preserve four seconds. No generated intermediates.

Process lesson: when the requested side aim fits the native trunk turn, carry
the entire upper chain without adding another arm refit or axial correction.
Independently verify both wrists, original finger bases, native lengths,
twist/bend, actual skin contacts, zero extra arm aim and complete recovery.
The added matched shield/torso regression distinguishes inherited entry/rest
fitting from new interference; a maximum contact count alone cannot do that.
This is a limited local result, not a universal human-motion solver.

## Author approval

2026-10-04: “That's good, next!” The shown R86 directly-left riding shot is
accepted. Final front-left aim, horse facings, cloth, transitions, export and
runtime integration remain pending. Generation-time receipts retain their
earlier pending status; this verdict and CURRENT_ART record subsequent approval.
