# R46 blade orientation and full body/arm motion

R45 source is frozen at commit d3d3c388873abcc284b37ad7915d6407817bf29c. Author: "I just realized he's holding the shovel upside the animation needs more motion"; then "Bend the knees more lean over, move the arms more".

Superseded task styles: fixed R43/R44 hips/legs and small chest accommodation. Latest direction permits and requests knee flexion and forward body hinge. Preserve original native character anatomy/rests/40 finger poses, left underhand/right overhand grips, level T crossbar and planted soles. Correct the actual downloaded tool's cupped blade orientation without turning either hand upside down. Complete stroke and recovery review remains required; no sprite/game promotion.

R45 checks measured socket roles and crossbar orientation but lacked the real blade scoop-side direction. Diagnose source curvature first; measure it in world space at lift. Increase knees/lean and reachable arm excursions together. Native hard arm limits remain immutable; action preference changes are not a limit bypass. Actual costume/grasp surfaces and author verdict remain open. No game writes or new deployment, installed B4 unchanged.

| Failure / requirement | Evidence and correction | State |
| --- | --- | --- |
| R45 upside-down blade | `out/prop_orientation_before.json`: original cup points local -Y. `check_preservation.py` proves actual tool rolled180degrees, unchanged character; `check_scoop.py` measures actual corrected curvature and all49 lever/lift frames. | Corrected native proposal; author verdict pending |
| Insufficient knees, forward body and arm movement | `body.py` retains feet/lengths and forward knee hinges; measured knees up to56.1deg,7cm hip descent, greater shoulder-relative hand motion on both arms, larger elbow/blade travel. | Complete native trial and recovery rendered |
| A endpoint fits cannot prove feasible in-betweens | Fixed interpolated grasp-axis angles refuse LEFT native wrist at frame71. `out/refusal_a.json`, `out/knots_a.json`, `out/build_a.log` retained. | Failed evidence preserved |
| B narrow elbow-orbit search traps RIGHT branch | B refuses at frame27; `out/refusal_b.json`, `out/build_b.log`. C searches limited contact tilt/roll through original full connected elbow solver, without altering source limits. | C289 poses plus577 saved full/half poses pass |
| Native scalar checks cannot certify clothes or grasp surfaces |25 actual equipped samples and actual multi-angle closeups; LEFT coat overlaps increase under the larger lift. `out/geometry_comparison.json`. | Open; no equipment-pass promotion |
| Recovery/shield/fingers and inherited approvals | Source preservation, actual saved loop, spine-relative mount, all40 finger bases, planted soles; separate equipped review. | Mechanical scope passes; no new full-action approval |
| Source bank/export/game |65-bone trial bank is marked unapproved; installed B4 unchanged. | Full loaded dig/fill and live acceptance open |

The failed A fixed-angle recipe is reproducible with `adapt_build.py` followed by the saved knots; B uses the preserved bounded orbit fitter. Successful C uses `connected_contact.py`. No source profile, clinical hard arm cap or anatomical calibration was regenerated from a trial. No installed/log failure evidence was overwritten: this correction is local native art only.
