# R38 mass-four cape diagnostic stills

This is a new, diagnostic-only fork of frozen `pattern_media`. It reads only the
completed `pattern_mass4_v1/Lord_R38_Tailored_Cape_Walk.blend` and produces three
actual stills: rear at saved scene240, right side at240, rear-quarter at300.
No full bank, video, native solve/save, model edit, source recapture, raster
retouch, Downloads scratch, game, desktop, GIF or ZIP is part of this recipe.

The solver mass scale is4 relative to the frozen V5 baseline. It is a Blender
parameter, not a calibrated literal wool mass. The recorded baseline setup is
compared field by field: only mass and the declared trial identity metadata may
differ. Pattern, corrected Arm V2 source, eight bindings, topology, rest,
clock, wind and damping remain bound to their actual frozen authorities.

Recipe `FREEZE.json` is created before native completion. After completion,
`bind_candidate.py --expect-sha256 ACTUAL_COMPLETED_HASH` publishes a separate
immutable `D:/CodexArtWork/Lord_Cape_Arms_R38/mass4_media/NATIVE_INPUTS.json`.
It binds candidate/build/raw/setup/input/source/dispatch/actor receipt hashes
before any pixels. Existing bindings and images are never overwritten.

The renderer retains the frozen640x720 orthographic views, target, production
lights, red wool shader and protected gold/purple slots. Cycles16/CUDA3080Ti,
OPTIX GPU denoise, fixed seed0, two threads and one serial process are used.
Before pixels it checks actual saved replay keys,121 actor poses,121 integer
plus120 half-phase oriented connectivity, actual UV coordinates and material
ownership. It also records actual saved `Scene.use_gravity`, the gravity
vector, and `render.frame_map_old/new` before preview changes. Those values are
observations, not inferred from the native builder's gravity vector assignment.

The existing native pixel guard remains byte-identical. Every image is checked
for finite, nonblack, varied RGB before its image receipt/final publication and
again on resume. Refused pending PNG/log evidence is preserved.

From the repository root, after native completion and an actual hash binding:

```powershell
py -3 -B ./art/lord/varangian_base/cape_arms_r38/mass4_media/bind_candidate.py --expect-sha256 ACTUAL_COMPLETED_HASH
$env:PYTHONDONTWRITEBYTECODE='1'
& ./art/varangian/gear/run_blender.ps1 -Script 'C:/Users/danjo/source/repos/shcde-byzantine-mod/art/lord/varangian_base/cape_arms_r38/mass4_media/render.py' -Blend 'C:/CodexArtBackups/lord-varangian/cape_arms_r38/pattern_mass4_v1/Lord_R38_Tailored_Cape_Walk.blend' -Tag 'lord-r38-mass4-diagnostics-v1' -TimeoutSec 300 -ScriptArgs @('--diagnostic-stills','--bank','media_mass4_v1','--still-samples','16')
```

Outputs live only under the owned D: root, in
`media_mass4_v1_diagnostics/review__VIEW/VIEW_sceneFRAME.png`, with per-image
receipts/checkpoints and per-view `stills.json`. `SCENE_OPENING.json` precedes
the first image. For an interrupted own job, preserve its log and add
`--resume` with identical inputs/settings. The bank lock refuses a live or
unknown PID; only its proven stale lock can be moved into retained evidence.

Stills allow a bounded drape comparison, not complete walking, contact,
temporal/self collision, natural weight, loop closure or author acceptance.
The real native endpoint gap remains reported without replacing either end.
Old V5 diagnostics remain rejected historical evidence and are unchanged.
