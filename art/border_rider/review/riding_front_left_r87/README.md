# Border Rider R87 — shooting front-left while riding

Status: verified native candidate ready for author playback review. Not installed.
No export or installation. Following R86 approval (“That's good, next!”), this
candidate aims +45 degrees, front-left relative to the horse: the eighth aim.

## Source and allowed change

Preserve the complete R80 action, string-reachable R67 draw and R79 rotation
curves, with the original independent 0.8-second horse/gait/seat clock. Adapt
the checked R86 direction recipe to a 45-degree connected trunk turn. The
native upper chain, wrists, original local fingers and bow/arrow targets follow
the chest together. Zero extra arm aim means no paired-arm refit or axial
correction is run. Slung spear follows the chest; reins stay saddle-side.

Bottom/middle/top spine share 15/45/40 percent. Preserve the exact R74 shield
fitting [13, .010, -4, .004, .002] on the evaluated forearm and protected mesh,
UV, weights and production materials. No mirroring or mesh deformation.

Timing is 3.6 seconds plus 0.4 seconds settled recovery at 30fps. Turn ramps
from 0.82 to 1.82 seconds, holds to 2.20 and returns by 3.0. Release is at 2.05.
These are review timings; native game release/cadence remains to be bound.

Installed UAL1/UAL2/KayKit discovery has no mounted bow donor. This adapts
existing local motion, not human motion capture. Inherited human-authored
body/horse/bow provenance and actual dependency hashes remain recorded.

## Checks and review

Evaluate 120 complete primary poses plus 15 phases at each of three extra gait
offsets and five fresh loop/seam samples. Check connected seat, rigid upper
transport, native lengths, original fists/fingers, wrist targets, calibrated
hinge/bend/twist, nonempty elbow skin/body checks, physical bow string/length/
grip, shield/equipment contacts and adjacent continuity. Enforce 0–45-degree
trunk yaw, zero extra arm aim and zero common reach translation.

Compare shield/torso observations to matched R80 source poses. Disclose
inherited entry/rest fitting; any turn-phase torso crossing fails. Earlier
scoped acceptance of slung-spear overlap is retained, not newly certified.

Render 240 native full-horse side/game frames through production Cycles
materials/lighting. Inspect complete phase banks, matched R86/R87 phases and
native full-draw stills before showing looping playback. These finite local
checks do not certify continuous contact or universal human anatomy. Author
playback, occluded anatomy, cloth, horse facings, loadouts, transitions, export
and game integration remain pending. See ../../ANIMATION_CHECKLIST.md.

## Reproduce

```powershell
& art/varangian/gear/run_blender.ps1 `
  -Blend art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend `
  -Script art/border_rider/candidates/shared_mount/render_riding_front_left_r87.py `
  -Tag border_rider_r87_review -TimeoutSec 1800
& art/varangian/gear/run_blender.ps1 `
  -Blend art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend `
  -Script art/border_rider/candidates/shared_mount/probe_riding_loop_r87.py `
  -Tag border_rider_r87_loop -TimeoutSec 1800
$taskPython = 'C:/Users/danjo/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe'
& $taskPython art/border_rider/candidates/shared_mount/compose_riding_front_left_r87.py
& $taskPython art/border_rider/candidates/shared_mount/verify_riding_front_left_r87.py
```

After native-image inspection, record the review using
`finalize_riding_front_left_r87.py`, then run `compose_riding_overview_r87.py`.
The latter verifies the eight rounds' native frame hashes and timing, reads
scoped approvals from CURRENT_ART and labels the last direction as pending.

## Labelled moving overview

[Eight aims playing together](eight_riding_aims.mp4) and
[matched full-draw still](eight_riding_aims_full_draw.jpg) show one fixed horse
heading/gait clock, with the eight relative rider aims. R80–R86 are accepted;
R87 awaits author review. This composes existing verified native frames and
does not constitute new physical checks, all-facing sprite coverage, cloth
integration or installation. The full-draw overview was inspected for labels,
framing and distinct headings. Actual combined playback remains for the author.

## Completed evidence

All165 equipped samples and five fresh seam samples pass. All240 native
672-pixel RGBA frames, frozen source hashes and media hashes verify. Maximum
actual wrist target matrix error is 4.77e-07;
original finger-local error is 7.21e-07.
Maximum torso turn is 45.00 degrees. The paired
grips were reachable without any common translation (maximum measured reach
correction 0m).

Seat position error is 0.00049mm;
maximum adjacent native step is 16.21 degrees.
Sampled shield/bow, string, arrow and horse contacts are zero. Inherited
shield-torso observations remain at 94 pairs
in entry/rest; every matched R87 sample is no greater than its R80 baseline.
The verifier freezes that baseline's path/hash separately. Slung-spear
clearance is not newly certified. Loop matrix error is
1.55e-06, immediate seam step
2.75 degrees.

Complete phase banks, matched R86/R87 views and native full-draw side/game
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

2026-10-04: “Didn't we do this one? Good, next! All 8 look good!” R87 and the
complete combined R80–R87 riding-aim overview are accepted. Keep this bank;
do not restart individual direction reviews. Original media labels/receipts
retain their generation-time pending status; CURRENT_ART and this verdict
record subsequent approval. Other horse facings, stationary assembly, mantle,
transitions, timing, sprite export and installation remain pending.
