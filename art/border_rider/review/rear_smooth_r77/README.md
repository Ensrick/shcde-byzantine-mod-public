# Border Rider R77 - decelerating rear turn

The request is recorded in `DESIGN.md`. This is a rear-only native animation draft over the protected R76 leftward rear shot. It is not a new human-authored mounted donor and does not certify a general automatic animator.

## Change

The complete rear action is retimed and interpolated on the connected native rig. The trunk begins turning at 0.55 seconds. After a short acceleration, its angular speed diminishes toward full rearward twist at 1.75 seconds. The remaining arm/shoulder turn then eases into the rear aim; draw, release, return and the loop join remain complete. Return uses a smooth start/stop curve rather than a few large pose jumps. The new action contains 83 newly evaluated native poses at 50 ms, lasting 4.15 seconds versus the earlier 1.95-second loop. This is an actual animation/time-map change, not slowed playback of the old frames or bitmap interpolation.

The previous lower/middle/upper spine allocation was 30/35/35 percent. The new allocation is 15/45/40 percent, keeping the same total turn and seated lower body while reducing the lower-trunk rotation. These are local artistic controls responding to the author's direction, not clinical human range-of-motion limits or a torque simulation. The entire connected upper body and its equipment are transported coherently; individual hands are not moved independently. Source fist/finger geometry is untouched.

A full intermediate check found one right sleeve/chest triangle crossing at output pose 39 (source phase 17.334). `initial_intermediate_contact.json` retains that rejected pose's measurements. A small smooth outward elbow guide over source phases 16.5-18.5 refits the complete right arm to its unchanged actual hand target. The source-calibrated hinge frame and arm lengths are retained. No collision tolerances or wrist bounds are relaxed.

An earlier direct-turn trial moved newly rotated bow targets against fractional forward poses. It failed elbow contact checks and then a bounded left-wrist fit before completing the action. It was rejected; this candidate instead retimes the complete R76 rear pose sequence. Do not repeat the independent-target trial as the current authority.

## Review

`rear_smooth_front.gif` and `rear_smooth_rear.gif` show the complete new action from the two fixed R75 close cameras. Separate clips preserve close-view detail while keeping each below 5 MiB. `before_r76.gif` is an exact hash-verified copy of the old 1.95-second preview at its original speed; the files keep their distinct real timings. `front_left_phases.jpg` and `rear_left_phases.jpg` show every new native pose, including recovery. All images use the established Cycles sprite lighting/materials, 8 samples, 512-pixel native renders.

The R74 shield fitting is preserved exactly. The previously noted rear bow/shield overlap remains pending; this timing correction does not claim to clear it or expand the author's earlier shield-fitting approval to this rear action. Cape integration is still separate. Seven other aims retain their R75/R76 motions and timing; this renderer is explicitly for the rear override, not an all-directions export adapter.

## Measured result

All 83 sampled rear poses passed the retained local pose checks. Largest upper-trunk world rotation per 50 ms is 13.01 degrees versus 56.18 in R76. Commanded outward trunk increments decay after acceleration from a maximum 13.28 degrees to 0.01184 degrees on the last outgoing interval. Maximum wrist bends: left 32.99 degrees, right 26.21 degrees; palm error 0.75 micrometres; source-fist coordinate error 2.24 micrometres. Both final complete phase sheets were visually inspected.

Remaining abrupt source arm motion is explicitly measured: right upper/lower arm maxima 44.61/47.30 degrees during late quiver recovery (3.90 seconds); right hand maximum 43.39 degrees during initial retrieval. The trunk correction does not certify those source gestures as finished. Rear shield observations remain bow 684/string 30 sampled pairs at their maxima; no arrow or horse contacts.

## Checks and reproduction

`review_receipt.json` freezes source paths/hashes, unchanged geometry/material signatures, 83 pose checks and 166 native image hashes. The verifier checks original fists, actual palm attachment, limb lengths, unchanged lower body, actual weighted elbow sleeves against padded torso, conservative torso envelope, local wrist bends, loop closure, source preservation, media timings and measured decrease in trunk speed after acceleration. `verification_metrics.json` records actual numbers and R76 comparison. These are finite sampled local checks; no clinical shoulder profile, continuous cloth/contact simulation or complete 8-by-8 bank is certified.

Source model/equipment provenance and the inspected World Archery Level 2 manual (PDF pages 203-204) remain inherited from R67/R68. The manual is an unmounted draw/recovery reference, not evidence for this mounted rear-turn technique. Workbench source discovery found no installed Turn donor in UAL1/UAL2/KayKit; no unrelated donor was substituted for the current complete action.

```powershell
& art/varangian/gear/run_blender.ps1 `
  -Blend art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend `
  -Script art/border_rider/candidates/shared_mount/render_rear_smooth_r77.py `
  -Tag border_rider_smooth_r77 -TimeoutSec 1800
& 'C:\Users\danjo\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe' art/border_rider/candidates/shared_mount/compose_rear_smooth_r77.py
& 'C:\Users\danjo\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe' art/border_rider/candidates/shared_mount/verify_rear_smooth_r77.py
```

Status: author review pending; no sprite export, game installation, desktop control or game launch. Before eventual export, wire the longer rear action and its release event into the runtime timing; the old 39-entry table cannot simply index this candidate. Preserve unchanged timing of other directions.

Process lesson: retime a complete connected action before changing isolated weapon targets. Previously valid sampled endpoints do not establish valid intermediate skin contacts. Native pose interpolation must still be audited on the equipped rendered geometry, with rejected poses retained, actual grips protected and both complete camera sequences reviewed.

## Author verdict, 2026-10-04

Rejected for motion quality: "It's not smooth now". The original receipts remain numerical evidence for that candidate, not approval. R78 is the separate follow-up review; R77 must not be exported as an approved rear action.
