# Border Rider R76 - rear shot through the other side

Author request, 2026-10-04: "For the rear, have him turn the other way."

Only the straight-rear firing direction changes: -180 degrees through the rider's right becomes +180 degrees through his left. The seven other aims delegate to the protected R68 action unchanged. R75 remains the previous complete eight-direction review checkpoint. No retiming, finger changes, horse/lower-body changes, equipment changes, cloak integration, sprite export or installation.

The initial positive rear turn produced a 36.38-degree left physical wrist bend at phase 17, above the existing 35-degree bound. Its failed-phase evidence is retained in `initial_turn_diagnosis.json`. The adapter searches a small connected left-elbow pole correction (at most 20 degrees) only when that rear pose needs it. It keeps the exact left hand matrix and bow target fixed, uses the original calibrated upper/lower arm hinge frames, retains the original fist and complete arm lengths, and reevaluates actual elbow contacts. This is a local corrective fitting, not a new human motion donor or universal anatomical safeguard.

Final local refinement: [(17, 14, 32.86689419176345)]. All 32 non-shield pose checks pass. Both complete phase sheets were visually inspected. The rear turn creates new bow/shield overlap (674 sampled bow/board pairs and 20 string/board pairs at their maxima); these are not covered by the earlier fitting approval. They remain explicit review issues for this rear action. No shield remount or contact-tolerance change is hidden in this round.

The displayed shield keeps the accepted R74 recipe `shield_top_r74.apply(s, frame, 13, .010, -4, .004, .002)` after complete pose evaluation. The arm solver's original mount stays untouched. Shield measurements remain diagnostic alongside the author's accepted visible clearance.

## Review and coverage

- `rear_left_turn.gif`: complete corrected rear shot from both fixed R75 close cameras.
- `before_after.gif`: same front-left camera, R75 rightward turn versus R76 leftward turn. Before images come from the verified R75 native image bank; after images are newly rendered.
- `front_left_phases.jpg` and `rear_left_phases.jpg`: every phase, including recovery and loop join.
- `full_draw.jpg`: both views at full draw.

The render covers 32 rear aim/phase poses from one stationary horse facing, producing 64 new 512-pixel native PNGs. All seven other directions retain their R75 sources; this round does not claim 256 newly checked poses or eight horse facings. Original 39-entry/50 ms playback is 1.95 seconds, with no synthetic inbetweens or slowed playback. Turn/recovery timing remains a draft. Source geometry/material/UV signatures, original fist coordinates, exact hand attachment, lower body, limb lengths, actual weighted elbow/torso selections, local wrist bends and loop closure are checked. Finite local checks are not continuous collision or clinical anatomy certification. Review status is pending the author viewing this correction.

The established Cycles sprite lighting and R75 cameras are unchanged. Human-authored source provenance and the inspected stationary archery reference remain inherited from the R67/R68 records. No suitable mounted/bow donor was found in the installed UAL/KayKit libraries during this round's source discovery. No game launch or desktop control occurs.

## Reproduce

```powershell
& art/varangian/gear/run_blender.ps1 `
  -Blend art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend `
  -Script art/border_rider/candidates/shared_mount/render_rear_turn_r76.py `
  -Tag border_rider_rear_r76 -TimeoutSec 1800
& 'C:\Users\danjo\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe' art/border_rider/candidates/shared_mount/compose_rear_turn_r76.py
& 'C:\Users\danjo\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe' art/border_rider/candidates/shared_mount/verify_rear_turn_r76.py
```

Process lesson: opposite aim signs reach the same rearward direction but do not guarantee the same connected-arm feasibility. Check every native phase after changing the turn path, preserve the actual weapon socket, and adjust the complete arm rather than deforming or independently moving the hand.
