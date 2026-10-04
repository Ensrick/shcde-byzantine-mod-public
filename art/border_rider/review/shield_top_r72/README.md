# Border Rider R72 — more upper-rim inclination

Author request, 2026-10-04: “the shield position needs to be turned inward a bit more at the top”. R71 is the accepted comparison checkpoint. R72 is a separate native fitting candidate, pending visual review; no sprite export or game installation.

The upper rim is tipped toward the forearm using the elbow-to-wrist shaft axis, after the unchanged R68 body and bow evaluation. The original `s.mount` remains the outward-arm solver proxy. The fitting is derived anew from that original mount on every frame; nothing accumulates. The board, rear handle, arm, wrist, original fists, bow, arrow, horse and materials are preserved. A bounded face yaw and longitudinal attachment slide are tested to retain clearance at rearward aim. No radial offset or weapon/hand deformation is used.

Selected fitting: **two degrees more upper-edge pitch than accepted R71**, total shaft roll 14 degrees; face yaw -4 degrees (one degree less cant), distal slide 11 mm (one millimetre nearer the elbow). The board-local upper witness moves about **8.9 mm farther inward relative to centre**. All 256 sampled slots have zero shield crossings. `verification.json` and `verification_metrics.json` record the exact recipe. `chosen_tilt_deg` stores `[additional_pitch_over_R69_deg, distal_slide_m, face_yaw_deg]`. The actual upper-edge witness is measured relative to the board centre against **R71**, not the older R70 orientation. Before/after native renders use identical poses, lighting and cameras; the side camera is fixed to the R71 board frame.

## Checks and limits

Preflight tests increased pitches of 8/6 degrees over R69 (4/2 degrees more than R71), bounded face yaw and 6–15 mm distal slides at known tight rest/draw/rear release poses. Every rejected test is retained. Up to eight survivors undergo all 32 phases × eight relative aims with one stationary horse facing. Identical zero-turn poses reuse measured geometry with explicit records. Fresh shield trees are compared with unchanged target geometry for each fitting. Selection requires zero sampled shield surface crossings with bow, string, visible arrow, upper garment and horse, positive upper-edge inward travel compared with R71, and unchanged rig/body/source geometry/materials.

These are sampled triangle surface tests, not a continuous collision guarantee, anatomical certification or proof of strap contact. Inspect the fixed side comparison and the full forward shooting cycle. All eight relative aim headings have full-draw stills. This correction does not resolve R68 directional turn/recovery timing, other horse facings, moving shots, other actions or gear combinations. The saved waist-length mantle remains separate, pending integration and cloth baking across the corrected actions.

## Reproduce

```powershell
& art/varangian/gear/run_blender.ps1 `
  -Blend art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend `
  -Script art/border_rider/candidates/shared_mount/render_shield_top_r72.py `
  -Tag border_rider_shield_top_r72 -TimeoutSec 1800
& 'C:\Users\danjo\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe' art/border_rider/candidates/shared_mount/compose_shield_top_r72.py
& 'C:\Users\danjo\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe' art/border_rider/candidates/shared_mount/verify_shield_top_r72.py
```

Apply `shield_top_r72.apply(s, frame, *recipe)` after complete unchanged R68 pose/weapon evaluation. Human-authored rider, horse, bow and Sentinel shield provenance is inherited from R67–R71; private assets remain local. The original source dependencies and protected geometry are hashed in the review receipt. Native render pixels are used directly in the media with no generated inbetweens.

Process lesson: when increasing a requested edge tilt, compare that **edge's** travel against the immediately accepted checkpoint. Separate a small rigid clearance fit from body motion; preflight measured tight poses before recomputing the complete bank, and still require the complete sweep and visual review.
