# Border Rider R73 — another two degrees inward at the upper edge

Author direction, 2026-10-04: “Try another 2”. Comparison baseline is the shown R72 fitting, 14-degree total forearm shaft roll, -4-degree face yaw and 11 mm distal slide. R71 remains the earlier explicitly accepted checkpoint. R73 is a separate review candidate; no sprite export or installation.

The candidate increases total shaft roll to **16 degrees**, keeping the R72 face yaw and the entire shooting body/horse/weapon pose unchanged. A bounded rigid fitting explores 9–15 mm distal positions, 0–6 mm outward board-normal clearance and 0–6 mm upward board-direction clearance. These are attachment translations only, applied after the complete pose evaluation; `s.mount` stays untouched as the outward-arm solver proxy. Board and rear handle remain one rigid assembly. Original fists, arm/wrist rig basis, mesh geometry, UVs and materials are protected. Attachment proximity still requires visual inspection; a zero surface-crossing result is not a strap-fit certification.

Selected fit: **another two degrees inward at the top**, total shaft roll 16 degrees; face yaw stays -4 degrees. Distal slide is 10 mm (1 mm nearer the elbow than R72), with **4 mm outward and 2 mm upward** rigid clearance adjustments. The upper-direction witness moves about **8.9 mm inward relative to the board centre**; this is not absolute rim displacement. All 256 sampled phase/aim slots have zero shield crossings. `verification_metrics.json` records the exact recipe. The legacy `chosen_tilt_deg` tuple stores `[additional_pitch_over_R69_deg, distal_m, face_yaw_deg, outward_m, upper_m]`. Upper-rim inward travel is measured relative to the board centre against **R72**, independently of fitting translations. Before/after poses, cameras and lighting are identical; the edge camera is fixed to the R72 board frame.

## Checks and scope

Known tight rest, forward draw and rear draw/release poses first prune fittings. `rejected_outward_only_preflight.json` records the first failed fit family: survivors of rearward bow checks still intersected the horse in the forward draw, so none was promoted. The additional upward fit is evaluated in the second `preflight.json`; every failed probe is retained. Up to four survivors undergo 32 phases × eight relative aim headings, with one stationary horse facing. Selection requires no sampled shield crossings with the bow, string, visible arrow, upper garment or horse, greater upper-edge inward displacement, unchanged posed body/rig and unchanged protected source geometry/materials. Identical zero-turn poses reuse exact measured geometry and are marked. Shield trees are rebuilt per fit; targets are cached only within the same unchanged pose.

The complete forward cycle includes retrieval, release and recovery, rendered from two close cameras. Eight aim headings have full-draw stills. These are sampled triangle surface checks, not continuous collision certification or a claim about all anatomy. R68 directional turn/recovery timing, moving shooting, other actions/equipment combinations and all horse-facing combinations remain pending. The saved waist-length mantle and chest clasp are preserved separately; integrating and baking its cloth across corrected actions remains pending.

## Reproduce

```powershell
& art/varangian/gear/run_blender.ps1 `
  -Blend art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend `
  -Script art/border_rider/candidates/shared_mount/render_shield_top_r73.py `
  -Tag border_rider_shield_top_r73_height_fit -TimeoutSec 1800
& 'C:\Users\danjo\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe' art/border_rider/candidates/shared_mount/compose_shield_top_r73.py
& 'C:\Users\danjo\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe' art/border_rider/candidates/shared_mount/verify_shield_top_r73.py
```

Apply `shield_top_r73.apply(s, frame, *recipe)` after unchanged R68 body/bow evaluation, deriving anew from the original mount every frame. Source provenance is inherited from R67–R72: human-authored rider, horse, bow and Sentinel shield; private inputs remain local and recorded dependencies are hashed. Native pixels only, with no synthesized motion inbetweens. Author review is pending.

Process refinement: a requested extra edge tilt can create different contacts in forward and rearward poses. Keep failed families, identify the contacting object explicitly, and evaluate a bounded rigid attachment clearance adjustment before changing approved anatomy or deforming a hand. Never describe the centre-relative rim metric as absolute rim travel when the fitting also translated.
