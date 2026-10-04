# Border Rider R78 â€” continuous rear-shot candidate

The author rejected R77 for choppy motion. Its torso slowdown left abrupt retrieval/recovery arm changes; its local checks were not visual approval. See DESIGN.md and the retained R77 verdict.

## Motion

Rear aim still turns through the rider's left. Seven other directions are unchanged. Ten coordinated full-action key poses from the existing R76 source are interpolated with time-aware spherical cubic quaternion curves on the connected native skeleton. Adjacent segments share angular tangents; first/last velocities are zero. This removes the abrupt velocity changes at individual linear pose segments. The complete action includes retrieval, nocking, drawing, release, return and a closed loop. It is 108 evaluated native poses at 30fps (3.6 seconds), with no generated bitmap intermediates.

The lower/middle/upper spine shares are 15/45/40 percent. A smooth startup reaches its peak early, then decelerates into the rear aim; return also starts and stops smoothly. Source yaw is removed once when caching coordinated keys, then the new yaw is added once. An intermediate R78 draft mistakenly removed it again in apply; that draft was rejected before final images. These controls are artistic motion parameters, not a torque simulation or clinical human ranges.

Arm chains are rebuilt around their own connected spline targets using the original calibrated elbow axes and native lengths. Fingers retain their original local pose; weapons/nock follow the actual palms. Horse, seat and legs remain unchanged. The exact R74 shield fitting is applied after body/bow evaluation, retaining the original arm-solver mount. Original geometry, UVs, material signatures and source paths are checked unchanged. The established production Cycles lighting/materials are used, with two fixed 512-pixel cameras and 8 samples.

## Review

`rear_continuous_two_views.mp4` is the primary preview: two native 512-pixel views, true 30fps, three complete repetitions. Both GIFs preserve the same action length but their delays quantize to 10ms. Both phase sheets contain every output pose, including recovery. Check the whole sequence rather than its first GIF frame. Local numeric bounds do not establish visually natural motion.

The previous R74 fitting approval is retained only for that fitting. New rear bow/shield contact observations remain diagnostic and pending; they are not relabelled as accepted or zero. No cape or moving horse shooting is included. This is one relative rear heading, one stationary horse facing, not a certified complete 8-by-8 bank. Runtime timing/release events, other equipment/coats, mantle cloth, transitions, exports and installation remain pending.

## Sources

This corrects the existing procedural complete action. Inherited human-authored model/equipment source paths and hashes are in the receipt; local UAL1/UAL2/KayKit discovery contains no mounted bow donor. The previously inspected World Archery Level 2 pages 203â€“204 concern unmounted draw/recovery, not mounted rear-turn technique. No new human-mounted donor or universal automatic animator is claimed.

## Reproduce

Run headless Blender via `art/varangian/gear/run_blender.ps1` with the shared uniform-scale candidate blend, `render_rear_continuous_r78.py`, and a unique log tag. The renderer checks the entire candidate before producing final PNGs. Then run `compose_rear_continuous_r78.py` and `verify_rear_continuous_r78.py` with the bundled Python. The composer uses `imageio-ffmpeg==0.6.0` installed with pip `--no-deps --no-cache-dir --no-compile --target art/border_rider/review/rear_smooth_r78/_tools`; this folder and native scratch PNGs are ignored. It runs the bundled encoder hidden and verifies decoding. No desktop or game is launched.

Process lesson: slowing the torso or adding frames cannot fix abrupt arm motion inherited from a piecewise pose map. Inspect rotation continuity across the complete connected action, preserve grips/lengths, audit actual intermediate skin contacts, and review both complete camera sequences. Never double-apply/remove a directional transform when transferring cached full poses into a new time curve.

Status: new candidate for author review; not approved, exported or installed. Final measured coverage and contact correction are recorded below when verification completes.

## Rejected intermediate checks

`initial_contact_diagnosis.json` and `second_contact_diagnosis.json` preserve early spline drafts with a right elbow-sleeve/chest crossing; no final images were emitted. Correcting the duplicate yaw removal produced a further draft with crossings at native poses 52 and 63 (source phases 17.28 and 21.133); `third_contact_diagnosis.json` retains both. Their actual elbow triangle sets were nonempty and wrist/length/palm checks were not relaxed.

`pole_trials.json` tests the calibrated right elbow bend plane about a fixed shoulder-to-hand axis. Although small rotations cleared the two original offending samples, eased 6- and 12-degree trials shifted the crossing into poses 51 and 50. `fourth_contact_diagnosis.json` and `fifth_contact_diagnosis.json` preserve those failures. Both pole-only trials were rejected without final images.

The next candidate removes those pole pulses. It instead uses a smooth coupled draw-arm corridor: a maximum 40mm outward target change over source phases 14–24.8, with zero influence and slope at the boundaries. The entire calibrated arm solves that target with native lengths; the evaluated palm carries the nock/arrow and drives the fixed-length bow string. It does not shift a detached wrist or deform fingers. This changes the local draw path slightly; it does not claim exact old draw-palm coordinates. Full geometry and wrist/continuity checks must pass again.

```powershell
& art/varangian/gear/run_blender.ps1 `
  -Blend art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend `
  -Script art/border_rider/candidates/shared_mount/render_rear_continuous_r78.py `
  -Tag border_rider_continuous_r78_review -TimeoutSec 1800
$taskPython = 'C:\Users\danjo\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe'
& $taskPython -m pip install --no-cache-dir --no-deps --no-compile --target art/border_rider/review/rear_smooth_r78/_tools imageio-ffmpeg==0.6.0
& $taskPython art/border_rider/candidates/shared_mount/compose_rear_continuous_r78.py
& $taskPython art/border_rider/candidates/shared_mount/verify_rear_continuous_r78.py
```

The intermediate diagnostic JSON files record rejected observations rather than frozen runnable candidate snapshots. Reproduce the final candidate using its receipt's exact script/source hashes; do not rerun the trial helper against a later adapter and label that the original experiment.

## Final measured coverage and visual inspection

All 108 sampled native poses pass the retained checks; 216 nonempty RGBA 512-pixel PNGs match the frozen receipt. No weighted elbow-sleeve/chest triangle crossings occur in those samples. Minimum conservative elbow margins are left 62.73mm and right 20.30mm. Maximum local wrist bends are left 34.95 degrees and right 25.78 degrees; source-fist error is 2.35 micrometres, actual transported palm error 0.48 micrometres, and loop matrix error 2.51e-6. Original geometry/material signatures and frozen script/source hashes remain unchanged.

Peak sampled right upper-arm/forearm/hand angular speeds are about 433/458/490 degrees per second, versus 892/946/868 in rejected R77. Speed comparisons normalize the different sample intervals (R77 50ms; R78 1/30s). Maximum native per-frame step is 16.32 degrees. The 18-degree local step gate catches large discontinuities; it is not a human anatomical limit or a visual-quality certificate. Commanded outward torso increments decrease after the early speed peak to 0.00099 degrees in the final outgoing sampled interval.

Both complete 108-pose phase sheets were inspected, along with native close views of the draw and recovery. The evaluated torso stays connected to the seated rider; arms, wrists and equipment follow the motion coherently in these views. Actual playback remains for author review. The native MP4 decodes all 324 frames at 30fps and 1024x548; GIF duration is 3600ms per loop. No synthetic bitmap intermediates are used.

Rear shield contact maxima remain bow 684, string 37 and torso 94; arrow and horse are zero in this sample set. Those are diagnostic pair counts, not physical penetration depth. They remain pending, separate from the author's earlier R74 fitting approval. This candidate is not installed or approved.

## Author verdict, 2026-10-04

Rejected: the turning arm twists flat and deforms, while its shield rotates into the bow/body. Earlier numeric passes measured elbow hinge and wrist bend, but omitted axial forearm roll and hand-relative wrist twist. Preserve this checkpoint as rejected. R79 (`../shoot_forearm_r79/README.md`) corrects that arm orientation and adds the missing gates, matched anatomical proofs and equipped contact checks. R78 is not the current rear-shot review candidate.
