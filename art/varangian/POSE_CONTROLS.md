# Native arm-control routing

The rejected point-up R2 A had zero constraints on both arms and wrists, no
control shapes and no enabled IK limits. Its builder directly rotated the
upper-arm deform bone; its checker selected forearm-dominant triangles and
omitted blended elbow skin. The author rejected the result despite those
checks passing. Exact evidence:
[R3 incident](review_tools/sword_alert_arm_guard_r3/INCIDENT.md) and
[actual saved rig audit](review/sword_alert_arm_guard_r3/audit.json).

The separate R3 candidate adds nondeforming right shoulder/elbow controls and
three output bones, retaining original bind/parents/weights/fingers. Native
expression drivers cap combined shoulder swing on an80-degree cone and axial
turn at40degrees; the native elbow constraint permits one calibrated hinge
axis, with side rotation blocked. Controls freeze inherited joint positions
and scale; the sword follows its original palm mount. The alert pre-key gate
requires45–100degree elbow flex, an outward elbow and actual mixed skin/chest
clearance. These are documented local guard values, not general human ROM.

The helper is [arm_controls.py](review_tools/sword_alert_arm_guard_r3/arm_controls.py).
It validates the exact native drivers/constraint signatures and frozen profile,
refuses unsafe requests before mutation, and requires the complete equipped
pose to pass before keying. The saved-rig
[regression](review/sword_alert_arm_guard_r3/regression_b.json) deliberately
attempts cone/twist bypass, off-axis elbow bend, excessive flex, stretch,
disabled guards, widened bounds and changed drivers. Its negative fixtures
establish enforcement only; author visual quality stays separate.

For further work, inspect the current action's authorities and source appearance
first. Reuse this guarded chain only when its calibration and style envelope
fit that action; otherwise derive a separate frozen action profile from the
protected source and appropriate human reference, before trials. Keep original
fists/wrist orientation independent from weapon-only axial orientation. Do not
install a bounding constraint on a deform bone whose inherited bind axes were
never measured, or infer an anatomical axis from a bone name.

The left arm in this correction remains unchanged and checked against its
complete source timeline. It is not advertised as receiving the new right-arm
controls. Any future left-arm change must first implement and test its own
calibrated constrained chain. Approved prior scenes are preserved unchanged.
All new controls and changed source motion need complete saved native checks,
full multi-angle inspection, explicit pending/approved author evidence and the
normal 3D review gate before any sprites or installation.
