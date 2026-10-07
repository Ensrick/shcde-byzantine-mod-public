# R55c cape feedback and comparison — 2026-10-07

## Author verdict and retained baseline

After Codex displayed Claude's existing `right_c.gif`, `rear_right_c.gif` and
`front_c.gif`, the author said:

> Um, but Claude had these right and I thought with cape physics. It looks like cape physics have been removed.

**R55c is REVISE. R55b remains the approved baseline.** The earlier approved
cache and media were preserved, not overwritten or regenerated. No model,
animation, cache or game asset was edited for this comparison. R56f is a
different approved action; this feedback does not automatically revoke it.

Sources relative to the existing D: Cataphract scratch root:

- Approved: `mace_swing_r55/cloth_loop_b.npz`,
  `mace_swing_r55/review/{right,rear_right,front}_closer.gif`.
- Shown R55c: `mace_swing_r55/cloth_loop_c.npz`,
  `mace_swing_r55/review/{right,rear_right,front}_c.gif`.
- R55b recipe/results: `mace_swing_r55/cape_r55b_f6g3/cape_metrics.json`.
- R55c recipe/results: `mace_swing_r55/cape_r55c/cape_metrics.json`.

## Read-only diagnosis

Both caches contain 72 distinct animated cape phases, not a static mesh.
Both GIF versions encode 36 frames over 1.8 seconds, so playback duration is
unchanged. No missing-cache substitution was found in this comparison.

The custom position-based solver retains gravity, wind/air drag, distance
constraints and sampled equipment collision. In R55c, however, `goal_frame=0`
pulls the lower cape toward one fixed drape, and `goal_rows=1` makes that pull
strongest toward the hem. The contact friction is 0.6 in both versions. This
changed the visible result substantially:

| Recorded measure | Approved R55b | Shown R55c |
|---|---:|---:|
| Hem angle from vertical | 34.92–57.76 degrees | 46.71–47.71 degrees |
| Solver RMS per-frame vertex step | 23.27 mm | 9.14 mm |
| Cache per-vertex movement extent, median | 265.83 mm | 109.35 mm |
| Cache per-vertex movement extent, maximum | 685.75 mm | 289.47 mm |
| Maximum recorded structural-edge stretch | 1.10 × rest | 1.41 × rest |

Movement extent here is the length of each vertex's XYZ bounding-box diagonal
over all 72 phases in world space. It includes shoulder/rider transport and is
not a pure flutter measure. Hem angle and the images show the lower cape's
motion is much more suppressed. These numbers explain the apparent loss of
motion; they do not prove natural cloth behavior in either candidate.

Codex inspected the complete right/front/rear-right sheets of R55c and the
complete right/rear-right R55b sheets, plus the before/after rear-quarter close
comparison. Interactive animated playback was not observed by the agent.
The recorded R55c full checks contain 72 frames, no guard failures and no
checked mace/hand/cape contacts; those geometric checks do not resolve the
author's visual objection. They were read, not rerun in Blender this turn.

## Rule for subsequent corrections

Preserve approved R55b and show its original media to re-establish the intended
motion. Do not promote R55c because its collision checks pass. A later cape
revision must retain visible inertia/folding rather than nearly fix its hem
to a world-space rest target, while still checking cloth strain, neckline
attachments, body/equipment contact and the complete loop. Compare side by
side with the protected approved version before presenting it as an improvement.
