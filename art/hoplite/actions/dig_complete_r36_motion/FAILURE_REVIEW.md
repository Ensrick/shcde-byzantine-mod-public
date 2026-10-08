# R36 complete-dig failure review

The author authorized completing the motion after the small initial left-elbow
correction. The fixed full left and right hand-to-shovel matrices, original
fingers, original bind hinge and original physical joint policy remain protected.
No failed fit is saved as a complete animation or installed in the game.

| Observation | Diagnosis and response | Evidence |
|---|---|---|
| Early axial press refused the right wrist/shoulder | Fine connected pole search distinguishes a narrow feasible interval from an actually impossible target; original physical caps retained | `out/probe_b_fine_rescue.json`, `out/fine_rescue_native_regression.json` |
| Moving the torso alone appeared to create arm reserve | Independent actual meshes exposed left forearm enclosure and right arm/shield crossings; these checkpoints are refused | `out/independent_checkpoint_f031_v2.json`, `out/independent_checkpoint_f052_v2.json` |
| Red patch appeared to be missing skin or an arm gap | Original donor arm clothing emerges through padding; native ray/material witnesses establish overlap, not an empty hole | `out/garment_diagnostic.json` |
| Whole entry followed body descent | Separate airborne approach into brace from ground pressure; hold shoulder/body height during actual penetration | `out/probe_o.json`, `out/recipe_o.json` |
| Eighteen-degree lever exceeded right wrist margin | Reduce actual handle-down/blade-up rotation to twelve degrees about the unchanged lower-hand pivot | `out/probe_o.json`, `out/probe_q.json` |
| Lowered shovel alone did not establish the requested strong right-elbow thrust | Measure shoulder-relative elbow movement and flexion during ground contact to burial; Q/O right elbow stays high and flexion increases, so large down/front extension remains open | Independent ground-pressure metrics and endpoint pole audit |
| Q loaded lift exceeded left wrist/clearance limits | Continue fitting lift, toss and recovery with whole-body accommodation; no complete native scene is claimed from its valid prefix | `out/probe_q.json` |
| Right arm retained a projected-world-Z hinge inherited from the legacy solver | Independent untouched-bind measurements find a 70.7736-degree mismatch from its actual bent rest hinge; stop old-axis motion fitting and derive BOTH hinge axes from immutable source geometry, retaining all physical cap values | `out/independent_original_bind_hinges.json` |
| Z reached an exact full-key loop but interpolation loosened the grasp | Reopening all full and half frames found 32 RH and 9 LH half-frame errors; author native half-frame poses at 120 Hz while retaining the 60 fps timeline | `out/independent_z_mechanical.json`, `out/recipe_aa.json` |
| AA retained contacts but exceeded recovery joint speed slightly | Moving-parent native joint rotation is distinct from world rotation. Add an immutable motion-only overlay checking the same 4-degree/60 Hz limit on native matrix_basis, with a conservative selection margin; keep physical source policy and old helper bytes unchanged | `reference/native_both_motion_solver.py`, `out/native_both_motion_helper_checks.json`, `out/independent_aa_mechanical.json` |
| Z centreline clearance did not clear actual evaluated equipment meshes | Independent all-full-frame geometry finds added left arm/cuirass crossings and right arm/shield crossings, including skin-textured donor faces. Material witnesses distinguish skin, clothing and padding; none is dismissed by a joint pass | `out/independent_z_geometry.json`, `out/independent_z_collision_classification_v2.json` |
| Pure elbow-pole changes cannot produce the requested extension at fixed shoulder/hand positions | The fixed-length shoulder-to-wrist triangle determines flexion. Use a coupled body workspace; a 15-degree distributed spine bank is milder than the rejected-looking 25-degree endpoint and clears the four scoped endpoint pairs | `out/rh_pressure_lateral_15.json`, native four-direction endpoint renders |
| AB refused the airborne brace at 0.725 s | The unchanged right wrist ellipse remains a hard refusal. A bounded 2-degree whole-tool preparation roll is being tested; it preserves both entire grasps and returns to zero at the initial, buried and loop poses | `out/build_ab.json`, `out/recipe_ac.json` |
| AC's preparation roll did not establish a complete connected route | At 0.75 s the left torso-clearance/continuous-rotation gates refuse all connected poles. The endpoint itself passing does not establish that it is reachable along this motion; adapt the preparation route rather than changing the cap or resetting elbow history | `out/build_ac.json` |
| AF completes the strict original-workspace loop, but repeats the weak press and equipment defects | All 709 independently reopened full/half samples pass mechanical/contact/soil/loop protection. Actual all-355-frame equipment geometry still refuses added left coat contacts and right shield crossings. Keep it as the mechanically valid comparison, not an accepted dig | `out/independent_af_mechanical.json`, `out/independent_af_geometry_summary.json` |
| AI crosses the connected preparation route but hits a numerical native wrist boundary during pressure | Actual ellipse 1.0000105 exceeds the unchanged limit plus numerical tolerance. A separately pinned selection overlay rejects predicted ellipse above 0.9999; original guards and older helper bytes remain unchanged | `out/build_ai.json`, the new selection-overlay regression |
| AJ completes stronger pressure before its lever refusal | Actual blade depth is 8 cm; right elbow drops 12.25 cm relative to the shoulder and finishes 1.37 cm below it, with flexion 65.35 to 53.01 degrees. Lever subsequently refuses wrist/continuity at 2.5333 s. Keep the valid stroke and change only the lever workspace; no complete AJ scene is claimed | `out/build_aj.json` |
| A twelve-degree lever is unreachable in the stronger pressure workspace | Its required shoulder-to-wrist distance exceeds the unchanged total right arm length. Preserve the successful pressure stroke, use a six-degree lower-hand-pivot pry and a small two-centimeter body follow, then lift and turn coherently | `out/recipe_ao.json`, `out/build_ao.json` |
| AO saves the complete stronger cycle with both entire grasps and original physical limits intact | Independent reopening passes all 709 full/half samples. Ground contact to burial extends RH flexion from 65.017 to 53.010 degrees and lowers its elbow 11.706 cm relative to the shoulder; the blade enters 8 cm. The original caps, native speed limit, feet, fingers, rest geometry, soil trajectory and exact pose seam remain protected | `out/independent_ao_mechanical.json`, `out/independent_ao_mechanical_summary.json` |
| A complete mechanical pass still leaves actual equipment contacts | AO is a four-direction full-motion review draft, not accepted or game-ready. Keep inherited source coat contacts, additional evaluated surface crossings and any visible sleeve/shield defects open; the native surfaces and production pixels have their own independent reports | `out/independent_ao_geometry.json`, `out/pages_ao/motion_pixel_review.md`, `review_ao/publication_manifest.json` in the motion review directory |
| Private-index packaging encountered ignored output directory pathspecs | No shared index or HEAD mutation had occurred. Enumerate only the owned tracked/nonignored paths with Git, then add the explicitly pinned reconstruction outputs separately | `dig_elbow_outward_r36/commit_review.py` and retained local private indexes |
| Git's default blank-at-EOF check rejected the frozen media assembler | Its exact published bytes must remain unchanged. Explicitly disable only blank-at-EOF while retaining trailing whitespace, space-before-tab and CR checks; rerun the same scoped production check | `dig_elbow_outward_r36/commit_review.py`; selected renderer/assembler SHA pins remain unchanged |

Original skinning, cloth overlaps and physical motion checks are separate
findings. A native joint pass alone cannot clear a forearm disappearing into the
coat. Likewise, fixed hand matrices cannot certify correct elbow drive. All
rendered directions and the saved full and half frames must be independently
reviewed before proposing a full action for author review.

This is a live development record. No action, shared-bank approval, sprite export,
installation or issue closure follows from the failed receipts above.

Exploratory receipts and intermediate native scenes are retained locally. The
committed package selects the original calibration inputs, frozen guard/solver
proofs, one exact final review scene and its independently checked production
media; it does not include every local trial named in this development ledger.
