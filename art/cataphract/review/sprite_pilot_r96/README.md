# Cataphract R96: approved sources and eight-facing sprite pilot

The author approved the shown R95 scale cheers and mace deaths on October 11.
Future animation previews use a single armor finish; gold/steel do not need
duplicate motion reviews. The eleven exact approved scale action inputs are
frozen in `approved_sources.json`. R95 approval remains separate from sprite
export, other equipment combinations and game acceptance.

This isolated pilot renders the approved R92 walking clip, steel armor, darker
Black horse and white-floral small round shield. It uses the established 30°
sprite camera, 57.37 pixels/metre, 384-pixel canvas and fixed ground-origin pivot.
No pose-dependent reframing or model shrinking. Sixteen primary phases plus
sixteen intermediate x phases cover each of eight native Knight facings. Samples
are native frames 0,4,...124 of the original 128-frame/40-fps loop. These cover a
3.2-second source cycle; actual game cadence and bank assignments remain separate.

The approved native scene is read-only. Evaluated mesh snapshots preserve actual
native skin deformation, cloth/plume samples, UVs, normals, materials and face
attributes before facing rotation. This avoids the 6.284mm throat-armor drift
found when turning a live modifier hierarchy (see `INCIDENT.md`). The regression
reproduces that failed route and checks 1,184 snapshot/phase/facing surfaces:
maximum rigid-facing numerical error 0.314 micrometres. The production pilot
checks all 256 sprite poses and refuses changed geometry or clipped bounds.

Team masks originate on the 3D model. Existing shield eligibility keeps fixed
white flower artwork independent from team paint. Tagged cloak/plume, blanket
and bridle faces carry team attributes. Render-only neutral shaders keep original
texture variation and the approved 0.56 depth factor. Mask strength/neutral
brightness are proposed export settings, not an in-game calibration verdict.
Ground shadow is the triangle-union silhouette projected with the established
shear and opacity, composited beneath the body; shadow-only pixels are not tinted.
No outline, image-generation, manual bitmap masks, new motion or physics solve.

Reproduce headlessly with Blender 4.4:

```powershell
& art/cataphract/review/sprite_pilot_r96/run.ps1 -Stage facing_regression
& art/cataphract/review/sprite_pilot_r96/run.ps1 -Stage render -LogSuffix _fresh
py -3 art/cataphract/review/sprite_pilot_r96/finish.py
```

The runner refuses reused logs and renderer refuses existing image outputs.
Preserve failed artifacts before retrying with separate candidate output paths.
`setup.py` creates the authority records once; do not repeat it over current
approvals. `progress.json` records the current stage and owned job. The heartbeat
must inspect the actual command line/logs before starting another job.

Next gaps: fit approved gentle/rare head-shake sources to the current outfit;
verify remaining lance/shield combinations; complete carrier timing/routing,
variant pools and mask/shadow/atlas exports. No runtime or game files changed.

`routing_audit.json` checks the actual phase-major Knight movement order against
the original pilot labels. Finished candidate metadata uses `phase*8+facing`;
raw face-major labels are retained solely as failure evidence. Runtime source
currently supports four coats, steel/gold and mace/lance; scale/lamellar and
shield axes plus the newer coat catalog still need explicit save/atlas routing.

Read-only timing probes identify a 32-frame horse/rider gait inside the
128-frame review. Thirty-five of 37 sampled surfaces repeat at that offset;
cloak and plume retain the longer secondary-motion loop. The pilot's full-loop
sampling is diagnostic only and must not become a native movement bank as-is.
See `NEXT_ACTIONS.md` for the cadence/secondary-motion seam gate.
