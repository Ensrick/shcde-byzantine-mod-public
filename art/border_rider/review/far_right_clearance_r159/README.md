# Border Rider: greater far-right lance clearance

Author, 2026-10-13: "The lance should move out of the way of his rear far-right
shot more. It's looking good on the rear shot from the left".

Only `standing_aim_3` (+135-degree/rear-right shot) is changed. The approved
R157C forward and shown R158D rear-left sources and media remain frozen.
The rear-left verdict is recorded in `rear_left_approval.json`; it approves
the shown carried-lance placement/sliding motion, not export or game readiness.
Claude remains the general unit owner. This is a narrow author-directed preview.

## Proposed D motion

The lance slides farther across the back throughout the torso's turn and
returns along the same continuous control during recovery. At the upper guide
reference, the whole-turn rearward control rises from0.15 to0.34m and adds0.38m
lateral travel. Both use the same smooth torso-turn weight; there are no
per-frame alternate angles or elbow-driven escape branches. The right saddle
side remains the lower bearing; the extra lower length pivots along the flank.
The shaft stays rigid, preserving its UVs/materials; its native Geometry Nodes
attachment normalizes the interpolated two-point guide direction.

The complete original rider, fists/fingers, horse, shield, bow, cape, materials
and action records are preserved. The sling is a fitted geometric drape, not
a free rigid-body/cloth simulation. `review_manifest.json` binds the actual
source, reopened checks, native pixels and verified private backup. New D
visual approval and recorded sling/cape/gear contacts remain open.

- [Complete close motion](standing_aim_3_close_D.gif)
- [Complete full-horse motion](standing_aim_3_full_D.gif)
- [Saved audit](saved_audit_D.json)
- [Baseline and self-rejected A](FAILURE_A.json)

## Failure and process correction

R158J's25 sampled sleeve crossings reproduce in the actual rigid attachment.
Trial A clears all nine body/horse guards but causes40 crossings with the
moving equipped bow. Its source, native diagnostic loops and failed result are
preserved. B/C probes included those failed quarters and neighbors plus regular
phases, but the saved C audit still found four bow contacts at751.25..752.0.
That failed scene/check is retained in `FAILURE_C.json`. D replaces the sparse
pre-key probe with all477 quarter phases: C reproduces RED and D clears the
actual bow plus body/horse guards before saving. These tests adjust global
motion controls, not the rider's joints.

The completed saved audit must include the actual bow as a tenth hard part,
covering all477 valid quarter phases; body-only clearance cannot promote a
shooting clip. Other visible source meshes are also audited, with all sling,
cape, saddle and gear contacts explicitly retained. A geometric clearance pass
does not certify physical motion, visual quality or game integration.

The source's120 valid poses are691..810. Frame811 is a reset sentinel and must
not enter the smoothed path, between-frame checks or sprite export. The same
protected clocks drive the239 captured half-phase gear keys. Native author
review is40 frames/4seconds, three views at both full-horse and close scale,
with the existing Cycles sprite lighting and original materials.

## Reproduce without overwriting history

Copy `build_D.py`, `audit_D.py`, `render_D.py`, `compose_D.py` and
`selection_D.json` to a fresh sibling review folder at the same depth. Keep
the frozen R147, R155, canonical lance and referenced helpers unchanged.
Run the builder headlessly, wait for its successful exit, then audit the saved
scene. Require zero hard rider/horse/bow crossings before the native renderer.
Run `compose_D.py D standing_aim_3` after rendering completes. Open every decoded
view sheet and phase proof before sending the complete loop to the author.
Never import a builder merely for discovery: it executes its scene edits.

The raw material snapshots contain original host image paths and stay in the
private hashed backup. Portable records retain all mesh/host/action/pose
fingerprints and material names. The auditor rechecks actual source materials
directly when using portable evidence.

No active bank, sprite, runtime, game install or desktop change is part of this
round. Other aims/riding, independent clocks, variants, layers, joins, export,
assignment and author live QA remain separate open gates.
