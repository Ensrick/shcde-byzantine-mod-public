# Border Rider R75 — directional shooting review with approved shield

Author direction, 2026-10-04: “Shield clearance is fine now. Let's review directional shooting.” The R74 shown shield angle and visible clearance are accepted (record `9e8cb860`); preserve them. This review pairs that fitting with the existing **unchanged R68 directional motion** over the accepted R67 shooting cycle. It does not introduce new motion, retime the shot, change equipment or simulate the cape.

## What to review

The horse stays facing forward while the rider aims forward, forward-right, right, rear-right, rear, rear-left, left and forward-left. Every direction contains all 32 native phases, including arrow retrieval, turn, draw, release, return and the loop join. The original 39-entry/50 ms playback table remains 1.95 seconds; no generated intermediate frames or slowed GIF disguise the timing. Each individual GIF shows two fixed close camera views. The two grouped GIFs show four directions each from the front-left camera.

This is the stationary relative-aim review, not eight horse facings times eight firing directions, and not shooting while riding. R68 turn/recovery timing remains a draft: large rearward turns/returns are compressed into the current phase budget. Review those transitions directly before any smoothing change.

- [Forward/right group](forward_and_right.gif)
- [Rear/left group](rear_and_left.gif)
- [Forward, two views](forward.gif)
- [Forward-right, two views](forward_right.gif)
- [Right, two views](right.gif)
- [Rear-right, two views](rear_right.gif)
- [Rear, two views](rear.gif)
- [Rear-left, two views](rear_left.gif)
- [Left, two views](left.gif)
- [Forward-left, two views](forward_left.gif)

## Sources and checks

Action authority: `shoot_directions_r68.py`, connected spine and complete calibrated arms over `bow_elbow_r67.py`. Fitting authority: `shield_top_r74.apply(s, frame, 13, .010, -4, .004, .002)` after body and bow evaluation, never changing the arm solver's original mount. Human-authored rider, horse, bow and Sentinel shield provenance remains inherited from R67/R74; private source assets stay local. This is an existing procedural action review, not a newly retargeted mounted library donor. Local source discovery found no Bow actions in the installed UAL/KayKit libraries; it does not justify substituting unrelated motion for the accepted shot.

All 256 relative-aim/phase slots are checked; two cameras produce 512 native PNG slots. Mathematically identical zero-turn poses reuse exact measurements and images with explicit markers, not synthetic interpolation. Checks retain actual palm attachment, original fist coordinates, limb lengths, lower-body preservation, both weighted elbow sleeves against padded torso, conservative torso envelope, local wrist bends, loop closure and world-space inter-frame rotation steps. These are finite local checks, not universal clinical joint limits or continuous collision certification. All non-shield motion checks must pass before the review receipt is emitted.

The R74 shield contact observations are retained separately from those motion checks; the author accepted its visible clearance. They are not silently erased, relaxed or rewritten as numerical zeroes, and do not trigger another unsolicited clearance correction. `source_shield_contacts` is the previous R68 mount diagnostic; `shield_contacts`/`shield_fit` describe the actually displayed approved R74 fitting. Source meshes, original fists, horse, UVs and materials are protected by hashes/signatures. Native renders use the established Cycles sprite lighting and materials, 8 samples, two fixed 512-pixel close views. GIFs include original-speed full cycles, and every direction has complete phase sheets from both cameras for local visual inspection.

Author review of directional motion is pending. Moving shots, all horse facings, action transitions, cloak/cloth integration, equipment/coat combinations, sprite export and installation remain separate. No desktop control or game launch occurs.

## Reproduce

```powershell
& art/varangian/gear/run_blender.ps1 `
  -Blend art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend `
  -Script art/border_rider/candidates/shared_mount/render_shoot_directions_r75.py `
  -Tag border_rider_directions_r75 -TimeoutSec 1800
& 'C:\Users\danjo\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe' art/border_rider/candidates/shared_mount/compose_shoot_directions_r75.py
& 'C:\Users\danjo\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe' art/border_rider/candidates/shared_mount/verify_shoot_directions_r75.py
```

Process: when the author accepts visible fitting despite retained numerical observations, record both facts without treating the numbers as approval or repeatedly reopening the same visual issue. Review unchanged directional motion with current approved equipment before making the next motion correction.
