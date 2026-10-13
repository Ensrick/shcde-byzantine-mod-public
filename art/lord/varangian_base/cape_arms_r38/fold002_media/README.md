# R38 fold-damping diagnostic stills

This fresh fork reads only the completed `pattern_fold002_v1` candidate and
captures rear240, right-side240 and rear-quarter300. Mass4 and earlier pattern
media remain immutable rejected diagnostics. No full bank is enabled.

The native trial retains the V5 planar rest/input, corrected Arm V2 source,
eight bindings, topology, timing, headwind2 and solver mass scale4. Only
bending damping changes from0.02 to0.002. The comparison is against the actual
frozen mass4 setup, including float32 storage of the new parameter. The native
recipe is compared exactly with mass4 after reversing the one declared damping
substitution. The restored baseline source/fit/protection receipt dependencies
are also required through `mass_recipe_guard`.

`FREEZE.json` binds these diagnostic recipes before first pixels. After native
completion, `bind_candidate.py --expect-sha256 ACTUAL_COMPLETED_HASH` writes the
separate immutable D: `NATIVE_INPUTS.json`, binding candidate/build/raw/setup/
source/actor/input/gate/dispatch hashes. It refuses incomplete or drifted inputs.

The same640x720 orthographic cameras, target, production lights, red wool PBR,
protected gold/purple slots, Cycles16, CUDA3080Ti, OPTIX GPU denoise, seed0 and
two threads are retained. Actual saved actor121, raw cape121, connectivity121
integer plus120 half phases, UV and material checks run before any pixels.
Actual saved `Scene.use_gravity`, gravity vector and `frame_map_old/new` are
observed in `SCENE_OPENING.json` before preview changes. Saved observations do
not alone prove the live native solver controls used during simulation.

Every still passes the unchanged native pixel guard before receipt/final
publication and on resume. Refused pending PNGs/logs remain preserved. Image
receipts, still manifests and source SHA checks prevent silent replacement.

After native completion and when the shared GPU slot is free:

```powershell
py -3 -B ./art/lord/varangian_base/cape_arms_r38/fold002_media/bind_candidate.py --expect-sha256 ACTUAL_COMPLETED_HASH
$env:PYTHONDONTWRITEBYTECODE='1'
& ./art/varangian/gear/run_blender.ps1 -Script 'C:/Users/danjo/source/repos/shcde-byzantine-mod/art/lord/varangian_base/cape_arms_r38/fold002_media/render.py' -Blend 'C:/CodexArtBackups/lord-varangian/cape_arms_r38/pattern_fold002_v1/Lord_R38_Tailored_Cape_Walk.blend' -Tag 'lord-r38-fold002-diagnostics-v1' -TimeoutSec 900 -ScriptArgs @('--diagnostic-stills','--bank','media_fold002_v1','--still-samples','16')
```

The900-second wrapper allowance includes scene load and complete preflight;
rendering is restricted to the three requested16-sample stills. All outputs
live under `D:/CodexArtWork/Lord_Cape_Arms_R38/fold002_media`, in
`media_fold002_v1_diagnostics/review__VIEW/VIEW_sceneFRAME.png` and adjacent
receipts. Downloads is not scratch storage. An interrupted own job may use
`--resume` with identical settings and proven stale PID lock; no image or
existing binding is overwritten.

Three stills do not establish walking naturalness, temporal/body/self contact,
loop closure or author acceptance. The actual endpoint gap remains OPEN unless
its independent native evidence proves otherwise. No native saves/solves,
model/source changes, game/Desktop, GIF, ZIP, raster retouch or full video bank.
