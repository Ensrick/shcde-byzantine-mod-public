# R67 process notes

Local findings from this adaptation; these are not a universal animation solution.

1. Inspect the actual donor action clock. The approved R118 human rig action is 1–49 at 24 fps; its cloth video shows three repeats. Use the native action and compare the full first cycle. The underlying human-authored UAL1 Punch_Cross reference and the local spear adaptation are distinct provenance layers.
2. Preserve the accepted original palm attachment independently of the donor. R67 keeps R66's station exactly 1.375 m on the unchanged Cataphract shaft, with original finger poses.
3. A forward-only local arm solve can enter a bad recovery branch. R67 trial 1 returned a 0.376 m target error at the same source return pose. Add the known feasible first/rest controls to multi-start fitting, and reuse the checked first control branch for the source-identical hold. Do not force a previously wrong branch into the endpoint.
4. Check actual recipient sleeves. The thinner donor's starting arm arrangement did not clear the Cataphract's evaluated forearm in trial 2, despite clear weapon triangles. The unchanged hull-containment guard now selects the smallest additional outward adjustment (15 mm at ready/late recovery) before accepting each key. All intermediate native poses are checked separately.
5. Geometry guards cannot run on the solver's hidden-mesh speed path: the chest selection becomes empty. Restore deforming meshes and update the native controls before inspecting actual geometry, then resume the speed path. An empty selection is an error, never a pass.
6. Keep motion fitting, complete equipped contact checks, raw cape settling, explicit loop fitting, saved-scene checks and author approval separate. Preserve failed trial data; do not relax gates to get a green result. The local helper is reused through an isolated round, never by overwriting the approved R66 action.

Implementation: melee.py; evidence: keys_trial1.json, trial1_feedback.json, preflight_trial2.json, trial2_feedback.json, keys.json, geometry_preflight.json and motion_regression.json. Final cloth/media verification is recorded only when those outputs exist.
## Cape convergence, 2026-10-07

The first four periodic shooting cycles did not satisfy the existing 50 mm raw
loop-drift gate: 257.18, 88.67, 58.90 and 61.33 mm. Stretch and pinned roots
passed, but that does not make the unfinished loop reviewable. Preserve
`cycle_selection_trial1.json` and the scratch `soft7_trial1` cache. Continue the
same physical profile for eight cycles from the same soft6 warm state; do not
increase stiffness, relax the gate or conceal excess drift with closure fitting.
The cycle selector and final equipped contact checks remain the production gates.
This is an offline settling failure, not an installed or author-reviewed change.

The eight-cycle continuation selected the earliest passing complete physical
period, cycle 5 (27.064 mm raw drift, P95 stretch 1.01504, maximum 1.12836).
Later cycles fluctuate; selection is a bounded gate, not proof of monotonic
convergence or an exact physical periodic orbit. Final recovery closure and
contacts are checked separately. The selector keeps the terminal-run metrics in
a labeled nested field instead of attributing final-cycle measurements to the
selected fifth cycle.

## Visual-review evidence gate

Sealing requires `visual_review.json` with the exact current GIF hashes, complete
decoded timeline coverage and critical actual rendered phases 12/34/64/98. The
20 fps previews render even native frames; do not record an unrendered frame 65
as inspected. `reproduce.ps1 -Render` composes the actual media and stops before
sealing so an agent must inspect it. This does not constitute author approval.

