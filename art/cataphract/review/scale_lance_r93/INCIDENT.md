# R93 local build failures

Import trial failed before native save: Blender replaces the library-load object
list strings with Object references on context exit. An alias of the name list
was passed instead of a copy. The exact failed script and stderr/log are retained
in `_work/build_import_failure.py` and `_work/logs/build_walk_import_failed.*`.
Sources were opened read-only and hash-verified; none were saved/installed.
Correction restores R92's explicit `list(names)` copy. Candidate build and fresh
reopen/render checks must pass before sharing it. Read shared failed-change and
engineering procedures; no game/runtime consequences, no source rollback needed.

First full reopen detected lance/sleeve crossings atready/late recovery (max26pairs)
and82cape/tail-closure pairs atframe86. Exact initial report, script, logs and native
scene retained. Native contact frames were rendered and inspected: lance butt
crosses the expanded scale sleeve. Bounded native forearm-roll probe finds6degrees
outward atready clears that one pose; this did not generalize to the complete
action.6degree profile failed29/29.5 and late recovery;7degree trial stopped
after seeing the same coverage issue. Failed scripts/partial logs/trials preserved,
no fitted scene saved. Do not change accepted motion towork around a bind defect.

Tail crossings reproduce exactly onthe original R66 cloak atthe samephase:82pairs.
The fitted root rows are distant fromthose free cape/tail triangles. Preserve the
approved original physical motion and report this inherited contact explicitly,
requiring unchanged source counts atall51review phases. Not a tail-clearance pass.

Root cause reproduced by `inspect_weights.py`: the imported scale sleeve has
no vertex group for the native deforming forearm twist. Original gloves received
it when `controls.install` ran; later imported armor did not. Applying that same
rest-frame blend to the imported sleeve clears all eight previously problematic
integer/fractional probe poses with no motion change.289selected/84redistributed
vertices; source coordinate arrays remain exactly equal and influence totals
within2.98e-8. `bind_guarded_sleeve.py` makes a separate native checkpoint and
updates only that current candidate's sleeve weights. Original actor/source
meshes and all materials remain unchanged. Full reopened/fractional/render gates
and author verdict still required; the probe alone is not complete acceptance.
