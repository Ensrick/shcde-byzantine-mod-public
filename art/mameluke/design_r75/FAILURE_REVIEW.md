# R75 native gait clock mismatch, 2026-10-09

Contract: full-speed lance carried forward with an intact original hand; complete
existing horse stride, rider seat and accepted barding remain synchronized.
Preserve R74 relaxed loops and appearance. No sprite/game/desktop work.

The first probe used `Horse_Gallop_Phases` as if its native key index were the
complete 32-sample gait index. Four guard/contact phases passed, but the full
capture's original torso equivalence gate rejected it before any scene was saved.
Actual maximum torso matrix coefficient error: 0.2187653258. The carriage was
not ready. This is a reproduced local source selection defect, not live feedback.

Failed `gallop.py`, `bake.py`, raw stdout/stderr and source hashes are retained
in local `design_r75/failure_gait_clock/`; first probe images remain under
`design_r75/probe/`. Historical R74 approvals are unchanged. Both main
ENGINEERING_REVIEW.md and FAILED_CHANGE_REVIEW.md were read before correction.

The original `horse_gaits.py` states that `Horse_Gallop` is the complete 0..32
cycle. `Horse_Gallop_Phases` holds only the carrier primary phases, with a
different timeline. `gait_clock.py` reproduces both against the actual 32-phase
armor capture using the current native horse. RED primary-only clip fails;
GREEN complete `Horse_Gallop` maximum error is 2.384185791e-7, below the unchanged
2e-5 gate. This is source-clock evidence, not natural-motion approval.

Correction: select the complete existing native action, preserve its sampling
and make that selection depend on the actual hashed RED/GREEN receipt. Repeat
full equipped and reopened checks. Freeze source/helpers and inspect the entire
saved multi-angle loop; the author's verdict remains pending. No widened
constraints, moved fingers, remapped frame scaling, new cloth simulation or
flattened horse geometry. Authoring self-review is not independent review.

## Original unused material retention

The corrected gait candidate passed65 saved pose/equipped/exact horse-surface
phases, but the final preservation audit found the original unused
`Mameluke_R42_gold_Lance_Fittings.001` absent after native saving. The complete
failed native file remains unchanged under its original R75 filename; exact
failed programs/logs are retained in local `failure_material_orphan/`.
Both mandatory review documents were reread before correction. No installation.

The original shader hashes remain the contract, including unused original
materials. `repair_material_retention.py` reproduces the actual missing material
in that native file (RED), restores only missing original shaders from the
approved source, gives every protected original material a native fake user,
saves a new separate MaterialsPreserved scene, then verifies all shaders and
complete65 pose/contact/source-surface phases (GREEN). It uses the exact earlier
baked full-pose samples; it does not re-author animation or reshape the model.
Future `gallop.prepare()` also marks all original shaders for native retention.
Shader hashes exclude the storage ownership flag but still check nodes, links,
image bindings and values. This explicit fix is not permission to omit a failed
shader-preservation check. Material/pose/image evidence is bound to the final
new scene hash; native human verdict and game integration remain pending.

The first recovery and its diagnostic also caught a native library API trap:
passing the caller's original `missing`/`names` list to `dst.materials` let the
context manager replace its strings with loaded Material RNA objects in place.
That caused the comparison to test a string against a Material, not a changed
shader. These exact failed programs/logs remain under `failure_material_import`
and `failure_material_diagnostic`. Pass a separate `list(names)` to the library;
the corrected actual semantic diagnostic finds no changed shader fields in any
of the four restored source materials. Do not attribute caller alias mutation
to asset corruption, or weaken the semantic hash gate to work around it.
### Documentation encoding failure

The final metadata writer used Windows default cp1252 when reading UTF-8
DESIGN.md and rejected byte 0x9d. The native scene and review were unaffected.
The exact failed writer is retained at the local R75 output's
finish_failed_default_encoding.py. Explicit UTF-8 reads preserve the existing
Unicode text; rerunning the writer is the regression against the actual file.
No author or installation verdict changes.
