# R148 left-shoulder lance carry trial

Author direction, 2026-10-10: try a lance almost upright behind the left shoulder,
then naturally diagonal across the back during a rightward shooting turn; keep it
clear of the horse. The author also suggested collision physics if necessary.

This is a separate source prototype. R147's hidden-lance bow bank is preserved as
the fallback. Rejected R144/R146 sources and evidence remain unchanged. This
does not change installed sprites, runtime behavior, stats, horse/shield variants
or any other rider. Author approval of this fitting is pending.

## Actual method

The original bow shots and all rider/horse/fist/cloth motion are retained. These
sources contain captured mesh animation; their original bone poses are static.
The captured chest clasp supplies the measured torso transform. The reference
rider's left is +X, forward is -Y and back is +Y. The carry initially lies on the
rider's left side of the horse; its lower end sweeps across the back as the torso
turns. This does not establish that the butt rests on the horse's anatomical right
flank in every pose.

The full 2.76 m textured canonical lance is retained. Native geometry nodes keep
the lance rigid while a two-point guide follows the original upper-body clock.
The intended upright/diagonal response is smooth and derived from the existing
torso turn, with a small leather collar/tab connecting to the garment. D raises
the butt 0.22 m through that collar compared with C; it does not shorten the pole.
E retains those exact forward scenes and changes the rearward shots' upper lean
to stay farther behind the rider, rotating their collars to match the shaft.
F refines the moving rearward lean to 0.04 after a separate 15-option equipped
motion audition; this avoids the moving cape while retaining the bow clearance.

This is **collision-checked fitting, not a rigid-body physics simulation**.
Actual evaluated mesh intersections determine whether the trial passes. The
bounded angular audition and persistent shoulder-surface diagnostic are retained
as experiments; they are not the final motion recipe. In particular, no free
physics, weapon bending, rider pose change or custom Blender driver namespace is
used to hide an intersection. Blender's [rigid-body constraints documentation](https://docs.blender.org/manual/en/4.4/physics/rigid_body/constraints/introduction.html)
is background for a future spring-mounted physical experiment, not evidence that
one was implemented here.

## Reproduction

Use headless Blender 4.4 and the existing source scenes from
`../bow_invisible_r147/inputs.json`. Source hashes are bound in the four receipts.
The read-only R146 helpers supply the exact captured torso calibration, native
canonical lance and rigid geometry-node attachment. Their `.npz` calibration
inputs and the canonical `.blend` are local source prerequisites, not assets
generated from the preview images. Rendered previews cannot rebuild the model.

1. Use `chosen.json` with `below` restored to 0.90 to reconstruct trial C.
2. Set `R148_TRIAL=R148C` and `R148_FIXED=1`; run `build.py` through
   `art/varangian/gear/run_blender.ps1`, with a unique log tag. It refuses an
   existing destination. Retain original sources and earlier trial files.
3. Run `raise_butt.py` once on C to make D. It changes only the new guide's
   sampled endpoints; the original meshes/actions remain protected.
4. Retain D's failed report as `failed_audit_d.json`, then run `rear_lean.py` to
   make E's rearward scenes. D's unchanged forward scenes remain in the bank.
5. Run `moving_probe.py`, then `moving_fit.py` to make the final moving rearward
   F scene. Retain the E smoke report. Other three candidates stay unchanged.
6. Run `audit.py` on the reopened final bank. It reuses the completed forward
   audit only when the exact unchanged candidate hash and previous pass match.
   Inspect its actual failures; do not
   infer clearance from filenames or a successful save.
7. Set `R148_TRIAL=R148F`, `R148_FULL=1`; run `render.py`, then `compose.py`.
   Cycles uses the source's `hoplite-b` production lighting/materials, 16 samples,
   OPTIX, 560 x 760 frames and fixed front/side/rear/game cameras. Full loops are
   four seconds at native timing. Layout operations add labels/backing only.
8. Run `inspect_gifs.py` to decode all sixty GIF phases into the three-view
   contact sheets. Inspect every phase through draw, release and recovery. Author review
   remains separate from numeric checks. See `review_manifest.json` for the exact
   audited candidate and final coverage, including any unresolved failures.

This four-action trial is not a complete corrected 19-state bow bank. All other
aims/idles, independent layered sprite clocks, every variant/facing, export,
installation and author live acceptance remain open. Reuse for other riders is
a later possibility, not an approval or automatic implementation.
