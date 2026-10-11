# R106 scope and retained failures

Author feedback: R105 shield fitting is better; the forward thrust is low,
and the helmet appears darker than the body armor. R105 scenes/media remain
untouched. This round raises the complete authored right-arm chain by five
degrees during delivery and compares the original steel armor options. It
does not recolor the helmet or imply source/game acceptance.

The first comparison helper failed before rendering: assigning its Python
horse-name list directly to Blender's library-loader output allowed the loader
to replace list members with loaded objects. The resulting dictionary had
object keys rather than names. Original helper and exact stdout/stderr are
retained in `_work/render_comparison_failed_01.py`, `comparison.log` and
`comparison.err`. No source scene was saved and no game asset was changed.

Correction: give the library loader a separate list copy. Resolve actual
object-level material slots, not only mesh datablock materials, for the
lamellar/scale comparison. Every saved source hash is checked before opening.
Native original textures, shaders, mesh data and helmet are preserved. The
repeat uses new logs; successful complete images remain subject to visual
review. Self-review only; no independent reviewer or author verdict invented.

CPU scheduling: the initial two-core, two-thread BelowNormal build was starved
by concurrent normal-priority jobs (all cores were busy). Only this owned
process was moved to Normal, retaining its two-core affinity and thread cap.
Subsequent owned jobs use the same bounded allocation. Foreign processes and
shared runtimes/dependencies were untouched.

The first equipped checker stopped on the original source at a return-type
error: the existing `crossing_pairs` helper returns a count, not a list.
The saved scene was not touched. Original checker and logs remain in
`_work/check_failed_01.py`, `check.log`, `check.err`. The corrected checker
uses integer counts consistently, including the broad-phase zero and shield
sum; new logs are separate. No numerical clearance is claimed from the failed
run. This is helper correction, not a weakened contact gate or source repair.

The completed second audit found two incorrectly classified preservation
surfaces: the lance intentionally moves, and the imported boots-named mesh also
contains the moving right arm bracer. All other measured surface signatures,
horse poses, left shield and protected local joint/finger bases match exactly.
The first audit also listed the lance as its own blocker (100 self-crossing
pairs); the contact helper now explicitly excludes the weapon itself.
Actual equipped-body and shield crossings, and actual forearm/chest crossings,
were zero in both measured actions. Failed checker/summary remain preserved.
The independent component audit measures all 201 poses of the native bracer
mesh: only points weighted to the moving right-arm chain may move; the legs
and left bracer must stay bit-exact. This is a semantic-selection correction,
not a geometry repair, tolerance expansion or animation change.

A commentary update incorrectly called the overall check passed before the
final preservation gate completed. That claim was promptly corrected. The
final report must use the resolved saved check and actual visual review only.
