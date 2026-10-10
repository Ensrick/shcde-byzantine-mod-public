# Saved-walk validation bookkeeping failure,2026-10-10

Reviewer: Sol/Codex, self-audit. No independent review or game test is claimed.

Contract: show the complete sword/shield walk with the accepted weapon-only
axial orientation, preserving original right hand/wrist/fingers and body motion.
Protected approved scenes and game state must not change. Angle acceptance is
separate from fitting and full-action acceptance.

Observed failure: `build.py` successfully saved the isolated candidate, reopened
it, then accessed `rig.name` through the old invalid Blender Object reference.
Blender raised `ReferenceError: StructRNA of type Object has been removed`.
The earliest failed stage was post-save reference lookup, not scene construction.
The original construction path lacked a successful reopen audit and therefore
could not be reported as validated from its exit status.

Before correction, failed helper/log/worker record were frozen in output
`failed_reopen_bookkeeping`, with candidate and source-pose snapshot hashes in
`failure_record.json`. Original builder is retained. No installed bytes or game
logs exist for this preview-only failure; no installation occurred.

RED evidence: original production builder log and exit1 retain the precise failed
lookup. Correction reacquires objects by literal names and captures the source
action name before reopening, avoiding stale RNA references. `build_r2.py` carries
that narrow correction; the full corrected builder has not been rerun.

GREEN evidence: `validate_saved.py` reopened the exact already saved candidate,
reacquired valid native objects, compared121 half-frame samples against captured
original source data, and exited0. Its output manifest pins the candidate. This
executes the corrected lookup and actual saved-scene verification boundary; it
does not establish reproducibility of a complete new build with `build_r2.py`.

Preservation: original hand skin1005 vertices/sample has zero displacement;
unchanged original bone poses have zero error. Source bone seam is within1e-5.
Weapon origin/longitudinal axis and shield forearm mounting are verified within
the recorded tolerances. Constraint name/type/mute/influence inventories match;
this is not a complete numerical-bound or clinical anatomy audit.

Open fitting findings: named sword/backing triangle contacts reach29pairs;
shield contacts reach147torso/144backing pairs. They are not waived or proven
intentional. Source baked cloak is inherited, not freshly simulated. Preview
rendering and complete native-frame self-review are separate evidence in the
review receipt. Author's full walk verdict, fitting correction and game review
remain pending. Rollback is the unchanged protected original scene.
