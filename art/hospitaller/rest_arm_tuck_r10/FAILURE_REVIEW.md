# R10 Tooling Trials

No game or installed bytes were touched. The exact R9 source remains protected.

## Candidate A: Receipt Assumption

The first run stopped before editing the rig:

```text
KeyError: 'r8_sword_axis'
build.py: guard = native.RestGuard(rig, receipt['r8_sword_axis'])
```

R9's final shield receipt is not an inherited R8 pose receipt. The correction
reads the actual R8 physical sword-axis receipt, binds it to the unchanged R8
scene hash, and initializes the guard on the exact R9 pose before editing.
No candidate scene or render was produced by A.

## Candidate B: Preservation Memory

The aggregate source snapshot retained the whole donor bank in memory. The owned
Blender build (PID46212, command path verified as `rest_arm_tuck_r10/build.py`)
was stopped after its source seal, before it saved a candidate:

```text
SOURCE SEALED {'meshes': 126, 'materials': 41, 'images': 82,
               'object_hierarchy': 139, 'rig': 4}
```

No other chat's Blender process was stopped. The replacement hashes one mesh,
material or image at a time, preserving weights, UVs, shape keys, material graphs,
packed pixels and rest-bone data without retaining the complete donor bank.
Unchanged non-sword mesh matrices and original sword-to-hand mounts are also
checked after reopening. A whole-bank action hash is computed once per scene,
not once for each action.

## Inherited Warning

Blender reports an existing dependency-graph warning for
`Standing R6 | low smooth breeze` and `RIGIDBODY_REBUILD`. It is present on
opening the untouched source. This static review neither enables nor retunes the
old live simulation. The warning is not evidence of a completed physics bake.

## Candidate C: World-Space Collider Assertion

The scene saved and its asset/action/constraint comparisons passed, but the first
reopened phase stopped on the non-sword mesh matrix assertion. It incorrectly
expected three native right-arm collision hulls to remain fixed in world space
while the arm moved. It also compared old animated hidden gear at fractional
frames to frame270 instead of its matching source phase.

`diagnose.py` reproduces both expectations read-only against the unchanged source
and C. `candidate_c/matrix_diagnosis.json` binds C SHA256
`430e921871cc96f841d3c469d41c2cf6c80d38a5c6f7f3df41e9a5bd9e4e1882`.
At matching phases only the three bone-parented collision hulls differ (maximum
matrix component changes0.121279,0.119664,0.161582). The old one-handed sword's
fractional-frame differences are already in the source. No mantle, cape, board,
support or other phase-matched mesh transform changed.

The first diagnostic invocation stopped before opening either scene because
Blender does not automatically put the script directory on `sys.path`;
`ModuleNotFoundError: No module named 'build'`. The helper now resolves its own
directory explicitly.

The separate D build does not change the tuck to compensate for this checker
error. It verifies the collision hulls' original bone-relative mounts, parenting
and render exclusion, then compares every other non-sword mesh to the same source
phase. It does not delete, freeze, disable or resize collision hulls. The corrected
reopened gate and previews must pass before publication; C remains unapproved.

## Regression Boundaries

D passed reopened assets/actions/limits and its first complete static phase, then
stopped on the next transform comparison. A read-only source/D reproduction with
the same four-shield selection sequence shows only the expected three right-arm
hulls differing at all five phases. Hidden alternate shields had deferred
transforms; the source snapshot had not activated them but the candidate contact
loop had. `candidate_d/matrix_diagnosis.json` binds D SHA256
`a66ef64aef3442dba6aa365cf5912f6e306b5d43cc0282ff640df66f820405d2`.

The separate E build warms all four choices on both scenes and uses matching
selection sequences before comparing phase transforms. It restores the default
heater before saving. No art, attachment, local object transform or visibility
policy is changed to suppress the check. D remains retained as an incomplete
receipt run, not an approved result. A failed multi-file patch was atomic and
made no partial source edits; the verified smaller patch applied the correction.

The receipt gate rejects stale hashes, missing phases, empty arm selections,
sword/cloth collision, weakened constraints, excessive wrist bend, missing shield
coverage and unframed previews. Source assets and old actions must match after
reopening. Passing those tests does not approve the appearance or full motion.
