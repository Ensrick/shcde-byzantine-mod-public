# Attentive mounted lance idle — R77

Separate candidate from the exact approved R74 relaxed lance loop. The complete
horse Idle, rider saddle transport, hip/legs and original fist poses remain.
Local additive posture adjustments run on the complete existing mounted loop;
this is not a human captured rider animation. Lance and shield move with their
whole guarded forearm chains. Native meshes, materials, bind and joint limits
must match after saving and reopening. R74 and R76 files are immutable inputs.

Guard coverage is explicit: the inherited right-arm chest/skin test uses original
donor geometry as a diagnostic proxy. The additional shield test uses the actual
visible Mameluke chest and horse. Production arm views are inspected separately;
these samples do not certify every visible skin/garment contact or human anatomy.

The lance version is the only loadout in this review. Saber attentive idle,
cheer, remaining palettes/loadouts, sprite banks, integration and game acceptance
remain separate. No desktop/game, runtime or installation changes.

## Reproduce locally

Use Blender 4.4 with the existing private asset/cache dependencies and Python
with Pillow/NumPy. Read `intake.json`; it pins the source scene and approval
records. Do not re-run `setup.py` over an existing output. For another run,
copy this round to a new directory and set a new output in its intake.

1. Run `motion.py` with the shared hidden headless wrapper; inspect its front,
   side and game proof PNGs and `probe.json`.
2. Run `bake.py` only after the probe passes. It captures 289 half phases and
   audits the actual reopened native file, including 73 equipped sample phases.
   Run `shield_check.py` on both loops using the visible Mameluke armor. The
   old hidden torso name is only the inherited diagnostic envelope; see INCIDENT.md.
3. Run `render.py` through the same wrapper. It checks the private detailed bow
   in memory and renders 72 complete phases per game/side/front view, plus two
   unobstructed arm diagnostic views. The detailed licensed bow is not saved or
   distributed in the native scene.
4. Run `compose.py` with Python. It checks framing and creates the full 3.6s GIF
   and exact-camera approved relaxed/alert comparison; no motion is painted.
5. Inspect every timeline sheet, native arm diagnostics and decoded GIF phases
   before writing the visual review. Numerical gates do not certify posture.

Example headless invocation from the owning repository:

```powershell
& '../shcde-byzantine-mod/art/varangian/gear/run_blender.ps1' `
  -Script "$PWD/art/mameluke/design_r77/motion.py" -Tag mam_r77_probe -TimeoutSec 1800
```

Change the script/tag for baking and rendering. One owned Blender writer at a time. Source scenes and
previous evidence remain untouched; this review does not authorize public asset
redistribution or claim a standalone asset package.
