# R94 offline death checker scope incident

OPEN author review; no model change or game installation. Reviewer: Codex self-audit.

Contract: produce four complete scale-mail action reviews while preserving the
approved body/horse motion, original fists/grips, cloth, shield and weapon drop.
Checks must distinguish actual coverage from a standing-rest fixture.

Observed failure: the first death checker stopped after its frame65 progress
message with `ValueError: Empty/unverified chest core`. Exact failed script/logs
and hash-verified native candidate backup are frozen under
`_work/failed_death_standing_envelope`. No installed assets or live log were touched.

Root cause: `right_arm_guard_r1/guard.py` explicitly describes a rest-specific
fixture. Its chest envelope filters source torso vertices by WORLD Z between
hip+.08 and shoulder-.015. That interval ceases to identify the chest when the
rider lies horizontally. The unchanged original approved R72 scene reproduces
this failure in `rest_scope_regression.json`; the native limb control/constraint
structure is still valid. This is a checker-scope defect, not evidence of a new
pose or skinning change. Confidence: direct source/code reproduction.

Narrow correction: retain `controls.validate` at every reopened integer pose,
source rig/weapon/cloth fidelity checks and actual sampled equipped surfaces.
For fallen/death clips mark the standing REST envelope NOT_APPLICABLE; never
report an empty selection as a successful containment test. No guard thresholds,
rig, controls, geometry, animation, material or scene bytes are changed. The rest
helper remains an observation on the two standing attacks, including its raised
elbow style flags. Original failed logs are not overwritten.

Regression evidence: actual untouched source RED; corrected death and arrow
complete checks in their scoped receipts GREEN for stated fidelity/native control
coverage only. This does not provide a general moving-body containment solver,
continuous collision proof or author acceptance. Full decoded equipped movies and
opposite phases still need agent self-review and then the author's verdict.
No deployment is authorized by an offline checker pass.
