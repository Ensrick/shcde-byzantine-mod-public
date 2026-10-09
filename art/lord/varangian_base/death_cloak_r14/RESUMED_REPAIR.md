# Resumed death-cloak repair

Author: **"ok, do it"** after the failed death-cloak checkpoint.

Scope: repair and review the death cloak; preserve the approved original death
body, fists, mace, armour, materials and action. Headless Blender only. No
sprites, game, desktop, export or installation. A complete action and its
multi-angle review are required before proposing a correction. Original R13
rest idle and prior approved attacks remain protected.

## Diagnostic correction, separate from garment performance

The retained BMesh head-envelope diagnostic fails an additional convexity test:
211 saved face planes exclude some of the envelope's own vertices by more than
2 micrometres. Flipping three inward planes does not correct the construction.
The largest self-containment residual is approximately0.154 local units after
that attempted orientation correction. This is a reproduced invalid proxy,
not evidence that the actual head or cloak has those dimensions of penetration.

`export_head_core_cloud_v2.py` gathers the unchanged actual used head surfaces,
Head-bone transforms and actual120 fixed targets at649 times. It retains the
failed script without executing its hull stage. `build_head_core_qhull_v2.py`
uses an isolated SciPy1.17.1 analysis dependency outside the shared runtime;
explicit index mapping, outward face orientation, closed-edge counts and a
complete all-source-point containment check. The new envelope has829 vertices,
1654 triangles and maximum containment error9.2723e-8 local units. This passes
the containment criterion, but `audit_head_core_qhull_v2.py` finds2654 unsafe
target samples under the unchanged5mm clearance/inside criterion. Therefore
this proxy is rejected before insertion or simulation. It does not fix cloth.

The independent audit's scopes are explicit: a mathematically valid envelope
does not imply compatible attachments or successful cloth collision. The new
three-stage helpers do not alter any original object or scene file. External
receipts remain under the private `head_core_qhull_v2` analysis directory.

## Controlled garment-mass trial

`native_garment_mass_v1.py` retains the rejected single-outward V2 recipe and
changes only `ClothSettings.mass`:0.05 to0.001kg per vertex, over2580 vertices
(129 to2.58kg total). This is an explicit lighter-garment hypothesis; calibrated
wool properties or a proven root cause are not claimed. Blender cloth mass is
per vertex; the original donor cloak builder also records it that way.

No collision response, padding, solver quality, self/object exclusion, goals,
rest geometry, body motion, wind, noise, smoothing or projection changes.
The already audited target fixture is exactly equivalent. Startup verifies
the actual mass and writes `mass_setup.json`. A fresh output directory and
45-minute, hidden two-thread runner preserve earlier trials and logs.

The first saved-setting audit fails before a result because string RNA
properties have no `is_array` field. Its bytes and log remain frozen.
`audit_garment_mass_setup_v2.py` fixes only that inspection API handling.
Reopened baseline and candidate agree on all writable cloth/contact/effector
and active private-collider properties except mass. Complete target shape-key
arrays and the rest rig are exact. This verifies the intended controlled
experiment, not actual garment quality.

**State at this record:** native solve in progress; no complete candidate or
author proposal. Full saved cloak/body/equipment/floor/structure/preservation
audits and actual complete two-angle visual review are still required. Safe
early standing frames do not establish a corrected fall or corpse hold.
