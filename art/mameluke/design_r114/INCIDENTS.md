# R114 offline preparation

## Cache receipt schema, 2026-10-15

The first fit runner stopped before posing or saving: `KeyError:
cache_sha256`. The preserved native R112 embedded cache record uses `sha256`,
whereas its external review entry uses `cache_sha256`. Failure log and exact
script snapshot: `fit_scale_standing1.err`, `run_inputs/fit_scale_standing1`.
No donor, approved native, game or installation was written.

Read ENGINEERING_REVIEW.md and FAILED_CHANGE_REVIEW.md before correction.
The actual native loader now accepts the two explicit historical receipt field
names, requires a nonempty expected hash and verifies actual cache bytes.
The next native job exercises that same loader; author review remains pending.

## Superseded render performance probe

The first two standing render workers redundantly reassigned every body and
horse vertex for each camera/loadout view of the same sample. Their partial
native PNGs, readback receipts, logs and source snapshots are preserved. Only
the two command-line-matched R114 standing render processes were stopped
(`render_optimization_stop.json`); no other Blender or app was touched.

The selected renderer uses a fresh `frames_optimized` namespace and separate
receipts. `common.apply` caches only identical action-object references, index
and mounting offset. A changed pose still runs the complete original native
solver/readbacks; duplicate camera/loadout comparisons only change visibility.
Full native readbacks/crossing checks and image coverage remain unchanged.
