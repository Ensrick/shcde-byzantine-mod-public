# Arm V2 complete carry-walk review

Original-speed, cape-absent review of the corrected Arm V2 source only. This
renderer does not modify poses, geometry, skinning, fingers, original materials
or native scene bytes. The selected actor is
`C:/CodexArtBackups/lord-varangian/cape_arms_r38/arm_fit_v2/Lord_R38_Arm_Cloth_Fit.blend`,
SHA256 `33d6584de44f34f1c5f1a95ccf9d529340d73b5240117ac257d48156e84d1c04`.

One headless Blender 4.4 process with two CPU threads streams three views in
order: front, right quarter and rear quarter. Production lights, orthographic
scale 2.05, fixed seed, eight Cycles samples and GPU OptiX denoising match the
existing review setup. Each captures source frames 240..358 every two frames:
60 frames, 30 fps and two seconds. No animation is slowed or resampled beyond
that original-speed render cadence. Known old cape objects are hidden only in
disposable memory and inventoried; no cape physics runs here.

Each actual rendered pose is compared to the existing original source's
evaluated geometry and rig hash. Fixed purple and gold material slots are
protected before every capture. Source bytes, recipes, helpers and executables
are frozen and checked. Each PNG records and validates source file, camera,
phase, dimensions and sample count, with finite/nonblack RGB checks. The first
visible proof can be inspected promptly; completion requires all 121 original
source phases in `BODY_PHASES.json` before packaging.

All outputs remain in `D:/CodexArtWork/Lord_Cape_Arms_R38/arm_media`. No Downloads
scratch, native source save, cloth solve, game changes or desktop use occurs.
The package creates three H264 component movies and a horizontal three-view
overview, with all 180 decoded frames compared to their actual source PNGs.
Nine JPEG sheets cover every decoded frame for inspection. Overview component
regions are compared over all 60 frames; bounded decoder watchdogs kill only
their own FFmpeg processes on a stall. Existing unreceipted bytes cause refusal.

The exact source pose and faithful movie do not prove that all contacts, other
actions, physical motion or the author's acceptance are correct. The separate
Arm V2 geometry/coverage audits remain root-owned. Rejected V5 cape artifacts
and their frozen media stay preserved; this review makes no cape correction or
unit-completion claim.
