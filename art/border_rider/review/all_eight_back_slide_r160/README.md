# Border Rider: all eight standing aiming directions

Author, 2026-10-13: "Good, let's keep that. Let's review all 8".
The exact shown R159D far-right carried-lance approval is recorded in
[approval_R159.json](approval_R159.json). Existing R157C forward and R158D
rear-left motion approvals remain scoped and preserved. None is game acceptance.

This review compares eight **relative aiming directions** while the horse keeps
its facing: forward, forward-right, right, rear-right, rear via the left turn,
rear-left, left, forward-left. Each card plays the complete original four-second
draw, turn, release and recovery. These are distinct actions, not camera facings.

The three approved source scenes and their native pixels are reused exactly.
Five separate R147 actor copies use a carried-lance contact curve derived from
the appropriate approved reference. Original bodies, horse, hands/fingers,
shield, bow, cape, UVs, material bindings, visibility and actions are preserved.
The fixed bearing remains on the right saddle side, with lower shaft length
along the flank. No source approval is extended automatically to a new direction.

## Reference and measurement limits

The clasp supplies an actual attachment frame, but its projected Euler yaw is
not a universal anatomical turn parameter: the rear source spans only-57..48
degrees despite its visual rear aim. The initial read-only diagnostic is kept.
The new matching parameter uses2052 corresponded torso-weighted surface vertices,
excluding arms/cape, fitted against the static source. This surface is not rigid;
its fit residual is recorded. Native full-motion geometry and pixel review are
still required. Reference contact curves are grouped by measured turn and
interpolated only for new directions; approved actions remain unmodified.

Each new source captures239 valid half phases and checks477 reopened quarter
phases691..810. Frame811 is the original reset sentinel and is excluded. The
rigid Geometry Nodes lance is checked against every visible original mesh, with
ten named body/horse/bow parts as hard guards. Other shaft contacts remain explicit;
complete sling/cuff contact audits for the five new fits are still pending.
Rigidity is measured by full-vertex rigid registration instead of allocating a
quadratic pairwise distance matrix. All original actor hosts/meshes/materials/
actions and nine complete evaluated actor poses are checked before/after saving.

The sling is a fitted geometric drape, not free physics. Full sling/cuff/cape
collision cleanup, independent horse/upper clocks, variants, layer/transition
joins, sprite export, native assignment, installation and live QA remain open.
Claude retains general unit ownership; Sol owns this author-directed preview.

## Review media

- [Full horse overview](eight_full_front_quarter.gif)
- [Close front-quarter overview](eight_close_front_quarter.gif)
- [Close rear overview](eight_close_rear.gif)

All cards use original native Cycles materials and the same existing sprite
lighting/cameras. No AI painting or sprite retouch. Decoded40-frame sheets for
each direction/view support complete playback review rather than first-frame
inspection. New directions remain PROPOSED pending the author's verdict.

## Replay

Use a fresh sibling folder at the same depth, with scripts and frozen inputs.
Run `capture_references.py`, then `capture_surface_references.py` headlessly.
Run `build_remaining.py` and wait for its complete saved-source checks. Preserve
any failed scene/audit before correcting it; do not weaken a guard or change an
approved actor to make the fitting pass. Run `render_all.py` only with the intended
recorded sources, then `compose_all.py`. Reused approved PNGs are verified by
their existing native manifests. Inspect every complete decoded view before
sharing the bank. Original source scenes, manifests and approval evidence are
never overwritten. There is no game/desktop/sprite/runtime write in this round.
