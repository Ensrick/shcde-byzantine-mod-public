# Border Rider R147: lance invisible during bow use

Author, 2026-10-10: "That's the dumbest thing I've ever seen. Make it invisible
when the bow is out." The R146 shoulder sling is AUTHOR REJECTED. Its scenes,
media and review manifest remain frozen as failure evidence.

## Correction

`visibility.py` hides the carried lance and its support in all nineteen bow-state
sources: eight stationary aims, eight riding aims, bow riding, relaxed bow idle
and selected bow idle. Ten other source actions, including spear idle, riding
and attacks, remain byte-identical. There is no carrying or weapon-swap animation.

`build.py` starts from the frozen R138/R136 equipped inputs, not the rejected
sling scenes. It saves separate visibility-only scene copies under `_work`.
Original mesh/UV/material/shape-key data and original action curves are checked
before and after saving. Animated visibility controllers are removed only from
private hidden-gear object-action copies, leaving all original actions intact.
The hidden objects cannot reappear when the source clock advances. Their
geometry is excluded from the exporter active pool, including shadows.

`inputs.json` is the corrected complete 29-action source bank for the next export;
it keeps the existing source phases, pivots, facings and slot assignments. Use
these candidate paths and hashes instead of the historical R138 input paths.
Old raw sprite caches are stale for the changed bow inputs and cannot be reused.
This round does not render/install sprites or repair native gameplay routing.

## Verification and proof

`audit.json` records the failed visible-lance baseline, saved whole/half-frame
visibility checks, preservation counts and real export-layer adapter probes for
each bow source. `review_manifest.json` binds actual coverage and source/media
hashes. The numeric results verify this visibility correction, not complete
unit acceptance. `render_manifest.json` binds native Cycles/hoplite-b proof views.

No pose, weapon grip, cloth, horse, shield, texture or shader edits. Source review,
all coat/shield/facing sprite exports, native compositor/assignment, installation
and author live acceptance remain separate. U-BOR-01 stays OPEN.

## Reproduce

Run `build.py`, then `render_proof.py`, through
`art/varangian/gear/run_blender.ps1` with unique log tags and headless Blender4.4.
Use a separate output copy for reruns; scripts refuse existing saved destinations.
Run `compose.py` with bundled Python/Pillow for native frame layout only. No AI
image editing or painted removal is used.
