# R66 replay preservation failure

Owner: Codex Mameluke art chat. Stage: offline native replay; no deployment or
author-rejected installation exists. Protected donor and Mameluke scenes remain
read-only, and the accepted saber actions remain separate.

The initial probe stopped after frame 20 at a combined grip/finger/left-control
preservation assertion before it wrote a complete check report or rendered any
review footage. `initial_probe_failure.py.txt`, `.log`, `.err` and
`startup_failure.json` preserve the exact failed entry point and exited process
logs. No successful pose or candidate is inferred from partial stdout.

First correction is diagnostic only: persist the exact failing row before
raising, including frame, fixed grip distance, finger/left-control basis errors,
source basis equality, finite status and native limit/contact observations.
None of the preservation, anatomical or collision thresholds is relaxed.
Reproduce the original failure, identify the causal transform, then rerun the
same complete check and inspect the full native action. Numerical results are
separate from author visual approval.

Acceptance: complete coupled mounted attack and recovery; original fist shape
and source-native bounded controls; fixed calibrated palm/haft attachment;
unchanged protected gear/mesh/material/rest data; complete selected geometry
checks; saved/reopened replay; native multi-angle inspection; no game changes.
The reproduced member is fixed-grip drift at frame28.5: 0.011152 mm against the
unchanged 0.01 mm threshold. Fingers and left controls remain within 6e-8 basis
error; native guard and selected surface crossings are clear at that sample.
Blender object TRS decomposition discards inherited matrix shear when assigning
the hand-to-lance world transform. The correction re-seats the intact prop's
station at the original fixed palm after that decomposition. It does not move
the hand, alter fingers, adjust the arm, or widen any threshold. The original
failed row is retained in `initial_grip_failure.json`. `regression.py` reproduces
the original station error and rejects a deliberate 25 mm attachment drift.
The complete corrected cycle, rendered motion and saved-scene checks remain
independent gates; this tiny numerical fitting correction is not visual approval.

The first matrix-based re-seat brought drift below the original 10 micrometre
gate but missed the regression's stricter 1 micrometre target (1.134 micrometres).
It is preserved as `matrix_reseat_trial.py.txt` / `.err`. Assigning the complete
matrix a second time decomposed orientation again. The final re-seat changes
only the unparented prop's location component, preserving its already evaluated
rotation/scale rather than decomposing them again. All thresholds remain fixed.
