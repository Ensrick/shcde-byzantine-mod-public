# R98 — native single-gait walk sampling study

**DIAGNOSTIC, not a production animation bank or installation.** The approved
R92 steel/full-scale, mace, darker Black, small round floral shield assembly is
unchanged. R96's original pilot and R97's pending rest fitting remain preserved.
One armor finish is sufficient for this motion study.

R96 samples0,4,...124 of a128-frame/40fps native loop. That is four repetitions
of the32-frame horse/rider gait. R98 samples every native frame0..31, yielding
16 primary and16 intermediate samples per facing, with phase-major slot labels
`(phase//2)*8+facing`. This diagnoses the appropriate single-gait phase coverage;
it does not silently speed four gaits through one movement cycle.

## Native seam result

The actual approved source was evaluated at all129 integer phases, across all37
visible surfaces and all native bone bases. The four32-frame windows have exact
zero bone-basis endpoint error;35 body/horse/equipment surfaces repeat. The cape
and plume are intentionally on the longer native secondary-motion loop. Every
visible surface closes within4micrometres over the full128-frame loop.

The first gait's cape/plume endpoint displacements are29.04/36.26mm, reaching
1.66/2.07pixels at the frozen sprite camera over eight facings. Other gait windows
are worse (plume up to9.55pixels). `seam_receipt.json` records per-object/per-facing
measurements, ordinary adjacent-frame travel and every endpoint. These are
actual geometric observations, not anatomy, collision or game-timing approval.

**Do not promote the one-gait pilot as a seamless whole actor.** Preserve the
original physics. A later production route must either preserve all four source
gaits/secondary timing with an explicit bank-selection clock, or obtain review
for a newly solved one-gait secondary loop. Neither is implemented here; no
runtime or dependency changes are authorized by this art study.

## Reproduce

`recipe_sources.json` pins the exact parent scripts/config/approved source.
`prepare.py` creates isolated copies once and refuses reinitialization.

```powershell
& art/cataphract/review/walk_cycle_r98/run.ps1 -Script seam.py -Tag fresh_seam
& art/cataphract/review/walk_cycle_r98/run.ps1 -Script render.py -Tag fresh_render
py -3 art/cataphract/review/walk_cycle_r98/finish.py
```

Use only headless Blender4.4, twoCPUthreads and one scoped OptiX GPU; no package
installation. Check `_work/job.json` and the actual owned process before launching.
Existing logs/outputs refuse reuse. Preserve failed artifacts before any repair.
Never rotate the live modifier hierarchy: freeze actual evaluated meshes with
their original UVs/normals/materials/face attributes, then turn snapshots only.
Original files are never saved. Team eligibility stays on3D surfaces; shadows
are the native posed-surface triangle projection. No new outline or image edits.
For the Python finishing/composition steps set OPENBLAS_NUM_THREADS=1 and
OMP_NUM_THREADS=2; bound the owned process to at most twoCPUcores. R98's actual
finisher was restricted to two cores with BelowNormal priority; other sessions'
processes were not touched.

Review GIF timing is800ms total, alternating20/30ms to preserve40fps duration
within GIF's10ms resolution. This is source tempo, not a game cadence verdict.
Whole-phase fixed-crop contact sheets are diagnostic media, not output reframing.
Source assembly contact limitations are inherited unchanged; no general positive
grip or collision-free claim. Whole eight-facing visual self-review must be
recorded separately after the actual render finishes. Author/game acceptance,
complete variants/atlas and production routing remain open.

## Completed diagnostic review

`self_review.json` records the actual four full-phase contact sheets opened at
original resolution (256 sprite poses), the32-view continuation/reset sheet,
and the static native3D mask/tint diagnostic. Every body/mask render and facing
snapshot was checked; labels are directly phase-major, without the old R96
face-major intermediate labels. GIF readback verifies32frames/800ms. No fresh
contact solver or physics correction was attempted; source collision/positive
grip limitations remain. The long secondary-motion seam is still blocked.

Continue with independent coverage/routing preparation, preserving the exact
128-frame physics. Do not repeat this diagnostic render or promote it as a
production bank. R97 author fitting/contact/idle-physics review is separate.
