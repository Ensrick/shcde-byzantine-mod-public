# Sentinel R69 Varangian overhead transfer

Author direction, 2026-10-07: "The swing attack was updated on the Varangian for
the vertical attack, use that animation instead."

This replaces the pending R68 vertical source with the author-approved Varangian
R4 `Varangian_R4_Deep_Overhead_Backswing`. The source is the one-handed overhead
from `art/varangian/review/sword_backswing_r4/Varangian_Sword_Backswing_R4.blend`,
SHA-256 `707b84f5308e1f185429ed7f2dfbbb414fd630c16aba7a010019fb3c0739a045`.
Varangian approval is recorded in its `APPROVALS.md` ("Great! Next?", 2026-10-07).
It derives from UAL2 OverhandThrow body motion and TreeChopping arm reference,
with the approved R4 deeper backswing and accelerating delivery.

The complete active interval is frames 25-73 at 30 fps, 1.6 seconds. Frames 1-24
are static setup/cloth warmup and are excluded exactly as in the approved R4
previews. Rest bone matrices match exactly. All non-finger body controls retain
the donor's local motion, apart from a constant pelvis floor offset and native
unit-scale matrix decomposition. Original Sentinel finger poses remain intact.
The fitted rigid axe rolls its bit into the cut, and the existing round shield
is seated on the forearm. No donor equipment, meshes or materials are copied.
All protected Sentinel mesh vertex hashes remain unchanged; its current 75% axe,
deep team palette, pale gold Chi-Rho and 85% world size remain in the review.

`extract.py` reads the approved donor; `transfer.py` builds a separate scene.
Both are headless Blender scripts with no arguments. `run.ps1 -PythonPath PATH`
audits the saved candidate, renders 64 phases in four native facings, finishes
masks/shadows, and runs `review.py`. External outputs are in
`D:/CodexArtReviews/sentinel_axe_varangian_r69`; helpers and approved scenes are
read-only. Run extraction/transfer first when rebuilding the scene.

The full GIF uses the existing compiled R68 selector's 64 forward chop phases,
with alternating 20/30 ms GIF delays, exactly 1.6 seconds at an aggregate 40 fps.
Every phase is available in front/side/quarter/rear inspection sheets. Native
render checks verify the evaluated rig, alpha equality, visible team pixels and
canvas bounds. The saved-action audit checks 65 keys, original fingers, equipped
surfaces, boots and wrists; recorded intersections are diagnostic findings, not
a clean anatomy certificate or author approval. The historical contact module's
separate mesh cache is bypassed so each pose is evaluated afresh.

Blender's imported legacy action slot is bound explicitly. The renderer compares
every phase against a separate saved-action evaluation and rejects a static
attack arm. This addresses the static checkpoint export caught in the first
pixel phase sheets; matching a render to its own cache alone missed that error.

This Sentinel transfer is pending author review and is not installed. R53
horizontal remains selected. R68's frozen package cannot release this changed
source: regenerate both guard transitions and freeze the new source before a
complete eight-facing/seven-pattern export and scoped deployment checks.
Walking at Crossbowman pace, stats and existing axe kill audio are untouched.
