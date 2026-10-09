# R73 complete-action clock regression

Self-review, 2026-10-09, Sol. No author/game acceptance or installation occurred.
Requirement: one complete 180-frame mounted cheer, actual source-guided keys,
full recovery to the original resting pose; protected fists, joints and equipment.

Final five-angle review exposed the raised arm at the end, and repeated early
gestures. Failed scene SHA `1ab7c5d2c040461dda3ab2905036362f991b256d2d817eb5757d2065fff3cfaa`,
all code/receipts/media, frozen scene/poses, captured inputs, physics caches and
render/reopen logs are retained in `_work/period_failure/`. They are rejected
timing evidence. Earlier checkpoint actions and game bytes are untouched.

Root cause is reproduced, high confidence: functions imported by `exec` retain
their defining namespace. Changing the outer module's `FRAMES` to 180 did not
change the borrowed R55 `catmull` function's global period of 72. The horse clock
had been explicitly replaced in that namespace; the interpolation clock had not.
Guard/contact tests correctly checked the resulting poses, and persisted pose
checks correctly matched that driver. None independently required the semantic
source keys or final return to rest. Their passes did not establish timing.

`period_regression.py` extracts the exact production helper from its AST and
runs the retained source-key table with both periods. RED: 75.01609 degree
maximum key/endpoint error at period72. GREEN: zero at period180. This is a
bounded production-helper regression, not a mesh/anatomy proof. The correction
sets the actual defining namespace's FRAMES/FPS, asserts exact key/endpoint
control equality, and requires original local bone and prop recovery in the
native preflight. Reopen also requires the saved endpoint matrix closure.

Keep the key targets, native limits, source body/horse timing, fingers, meshes,
materials and physics settings unchanged. Capture and cape collision fields are
regenerated for the corrected equipped motion; plume reuse is allowed only if
all its driver and collider arrays compare exactly to the retained capture.
Inspect the complete corrected media before proposing it. Full unit acceptance,
other loadouts, sprite export, carrier cadence and game remain open.
