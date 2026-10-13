# R109 retained preparation failures

No game/runtime files or protected native sources were changed.

1. The first runner invocation reused `TaskArgs` as a case-insensitive local
   command-array name. It concatenated the script path and `--`; Blender did
   not execute the inventory. `_work/run_failed_01.ps1`, `runner_failure_01.txt`
   and the first inventory logs retain the actual failure. The command array
   now has a distinct `taskArguments` name; the second invocation successfully
   inventoried both pinned sources.
2. The first shader-preservation capture assumed every original material had
   a node tree. A legacy non-node material triggered a `None` error before any
   edit/save. `_work/native_failed_01.py`, `shader_failure_01.txt` and
   `setup_turn_a` logs retain the failure. The fingerprint now explicitly
   records non-node material properties and empty graphs rather than omitting
   those original materials. `setup_turn_b` completed with the unchanged full
   preservation selection.

The engineering and failed-change guides were reread before both repairs.
These corrections cover runner/material discovery only, not successful cloth,
animation, export or game behavior. Preserve any later failed native bake,
contact report and render evidence before changing its recipe.

The first native settling probe was stopped after two measured loop gaps of
1.403m and0.329m, far above the unchanged4mm threshold. Its original recipe,
setup, source pins and logs are retained in `_work/failed_simulation_A` and
`cloth_probe_A_failure.json`. No completed raw cache was produced; the first
recipe only saved on completion. The exact owned process was checked before
termination. This is an incomplete physics probe, not a failed installed unit.

Setup B keeps the actual collider meshes, input motion, mass, stiffness, pins,
wind and noise. It raises air damping and reduces simulation substeps, while
disabling unused presentation meshes only in the isolated simulation file.
Each completed native cycle is checkpointed. The same endpoint, final rendered
surface, preservation and visual gates remain. B has not passed those gates
merely because its setup or code exists.

Probe B remained bunched and unconverged through three completed cycles
(0.751m,0.736m,0.486m endpoint differences). Its raw checkpoints and setup are
retained. Auditing the original R90/R97 cloth path found an actual recipe
defect: R109's first setup cleared `Tailored_flat_rest_pattern` and selected
`rest_shape_key=None`. The original cloth procedure explicitly warns against
using compressed display folds as spring rest lengths. Damping addressed the
symptom and did not repair that omission.

`restore_tailoring_c.py` restores the exact existing R97 physical rest pattern
on a separate simulated clone. `tailoring_regression.json` records baseline
RED (no pattern) and candidate GREEN (285 exact points,536 matching edges and
original UVs,1.17m pattern length). Display-edge lengths range from0.167 to
3.180 times the physical pattern lengths. C changes only the selected physical
rest pattern relative to B. Its simulator validates the source-pattern hash
before stepping. These setup measurements do not themselves prove successful
cloth, contact or visual fidelity; the complete output gates remain required.

An attempted shell string rewrite for the C simulator failed PowerShell
parsing before execution. `_work/shell_codegen_failure.txt` records the tool
output boundary; no script/model/native file was changed by that command.
The simulator was then written directly with `apply_patch` and parsed normally.

## October13 resume — effectiveness, not only a selected property

No owned job was running when the author reported interrupted work. A–H source
setups, logs and available raw samples remain unchanged; none was installed.
The stale progress pointer to C is superseded by the actual job receipt.

C and D produced unchanged output despite a selected pattern. E's new-mesh
comparison changed output but was invalidated before long baking: weights were
written before switching the object's mesh, leaving the fresh cage without
pins. `fresh_mesh_E_invalidated.json` retains that distinction. F initially
refused a missing group; the corrected F explicitly recreates original group
names/locks on new mesh data and verifies every weight and the actual15 pinned
points. Its failure scripts/logs remain under `_work/failed_mesh_F`.

The early F/G on/off comparison was also invalid: Blender4.4's RNA setter keeps
the current key for a missing pointer. Assigning `None` did not disable it.
H uses explicit Basis index0 and verifies both selected indices before sampling.
With an identity Triangulate stage that legitimate comparison was still
unchanged. Do not describe C–H property checks as effective rest-length proof.

I's identity Decimate ratio1 stage preserves all285 vertices, original quad
polygons and UVs. With the same verified original weights and an explicit
physical-pattern/index0 baseline, native output differs by0.318m within five
frames while15 collar pins agree within0.000000098m. This is the first effective
native pattern test (`rest_passthrough_I_regression.json`), not a whole-action
or visual pass. Full I stepping guards the actual pin positions at every frame.

Primary implementation references: Blender4.4
[RNA key index setter](https://raw.githubusercontent.com/blender/blender/v4.4.0/source/blender/makesrna/intern/rna_key.cc),
[mesh evaluation](https://raw.githubusercontent.com/blender/blender/v4.4.0/source/blender/blenkernel/intern/mesh_data_update.cc)
and [cloth initialization](https://raw.githubusercontent.com/blender/blender/v4.4.0/source/blender/blenkernel/intern/cloth.cc).
The leading-deformer path lacks the cloth-rest-coordinate setup used by the
constructive path. Identity Decimate is the locally tested workaround; the
Triangulate alternative is rejected by actual output. No Blender version or
shared environment was changed. Further version/stack combinations need their
own effectiveness comparison.

## 2026-10-13: stopping unsuccessful fresh simulation, inspecting actual output

Author report: "Looks like you got stuck and stopped working again." No complete
R109 idle candidate or review package existed at that point. Source actions,
approved helmet and all failed setups were still intact; nothing was installed.

The effective-rest I trial did not converge. K's single exterior surfaces and
native cantle remained unconverged after ten cycles (597mm endpoint difference).
L restored the R90 pin-only rest parameters but failed after ten cycles (81mm).
M restored the missing initial exterior placement as well; it moved the seed by
only3.583mm and failed after ten cycles (459mm). All completed raw cycles, native
setups, scripts and logs remain in `_work`. None is a finished cloak. The positive
five-frame rest-key regression establishes only effective initialization.

Actual native failed-solve views are recorded in
`failed_solve_visual_diagnostic.json`. Rear and side views of L/M show the cape
bunched/raised behind the helmet, independently confirming the rejected shape.
No cause for that instability has been established. Do not add another full bake
just by increasing its warmup or guessing damping.

The N proposal changes method explicitly: fit the author-approved R90 static
cloth drape through the current chest frame, retaining the full original R46/R48
idle's chest-local cloth displacement. Keep the sewn15 vertices unchanged and
transition the next15. This is adaptation of an existing secondary cache, not a
new converged native solve. The recorded displacement and loop equivalence are
guards, not appearance acceptance. Reopened actual rendered-surface contacts and
complete multi-angle visual review still decide whether the fit is usable.

Contact policy distinguishes the exact R90 rendered torso-seam triangle set from
new or free-cape intersections. The original static approved fold contains217
triangle pairs. The proposed action may not introduce other contact triangles or
contacts with horse/armor/saddle/hands/shield/weapon/reins. The gate is not a
zero-contact claim and does not silently expand a distance tolerance.

The first N check refused exact triangle-index equality before any contact
verdict. Its exact script/log remain `_work/check_exact_triangles_failed_N.py`
and `check_fitted_turn_n.*`. Native quad triangulation changes diagonal with the
deformed positions. The correction verifies identical evaluated polygon topology
and uses the original approved source seam polygons for stable region identity.
Both actual surfaces are still checked with their native triangle geometry;
other surfaces retain zero-contact requirements. The final report records every
phase with a changed triangulation. No expanded distance/height allowance is used.

The complete N native check then passed preservation/all289 poses but the exact
static seam comparison found85 pairs on28 additional torso-contact polygons.
All fifteen other actual surfaces reported0 throughout; total torso maximum193
was below the static reference217. These counts alone were not treated as a pass.
`head_turn_saved_checks_N_exact_static_seam_FAILED.json` and its exact recipe/log
remain unchanged. Eight actual closeups at frame0 and the worst phase7.5 were
inspected; no armor poke-through was visible at the shoulder fold.

The independent native source-zone probe reads the original R90
`R90 Sewn Contact Exclusion` group: exactly the first30 cage vertices have weight1,
all other255 weight0. Only evaluated polygons whose every vertex retains exact
weight1 qualify. All28 additional torso-contact polygons lie entirely in that
original sewn zone (minimum and maximum weight1). The static contact subset was
an overly narrow identity for a moving sewn fold, not evidence of free-cape
intersection. `classify_seam.py` records this separate classification against
the unchanged full native observations; it retains193 torso pairs, the static
RED evidence, all289 phases and all sixteen actual target selections. It does
not erase or rename the contacts as zero. No expanded coordinate/distance/height
tolerance is used. Render authorization requires both native preservation and
zero contact outside the actual authored zone; author verdict remains pending.
