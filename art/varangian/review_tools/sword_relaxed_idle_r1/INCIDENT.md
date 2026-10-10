# Evaluated-hand vertex indexing,2026-10-10

Reviewer: Sol/Codex, self-audit; no independent review or author verdict claimed.

Contract: build complete relaxed idle with accepted hand/wrist/fingers and weapon
orientation, current outfit, planted feet and unchanged native leg guards. Approved
scenes and runtime/game state remain untouched. Correct numerical bookkeeping
without deforming the model to satisfy a validator.

RED: `check.py` read3315original arm vertices for its selected hand indices, then
indexed an evaluated2032vertex arm surface. The source's
`Varangian_Armour_Shown_Only` Mask modifier removes vertices. A source-stage
`IndexError` stopped the audit before candidate checks. The actual candidate
had already been saved; this failure did not modify its geometry or motion.

Before repair, helper, exited worker record and log were frozen under output
`failures/check_base_index_r1` with SHA256s and collection time. No game state,
installation or game-session log exists for this preview-only failure.

Root cause: original vertex numbering is not preserved across a Mask modifier.
The original check failed to account for production evaluated topology. It was
an indexing defect, not proof of missing fingers or distorted geometry.

`check_r2.py` selects the1005actual evaluated hand vertices using original
vertex-group names and evaluated weights, then compares their positions in the
hand frame. The same source/candidate and same remaining gates are retained.
The failed helper is kept intact. The corrected source path prints original,
evaluated and selected counts with actual modifier names before checking.
Saved-check log and manifest record actual progress/results; this document does
not turn an incomplete audit into a pass.

GREEN: the corrected validator exited0 on the same saved candidate. It checked
181half-frame poses,1005evaluated hand vertices per pose, original local arm/
wrist/digit transforms, prop mounts, actual soles and unchanged leg guards.
Maximum hand-frame skin difference is0.000000502m; sole minima remain between
-0.451and-0.424mm. The fitted cloak has zero sampled named body/gear crossings.
Existing24pommel/backing and57torso/144backing shield pairs remain open findings,
not passing physical-fitting results. The corrected check changes no scene bytes.

Remaining limits: accepted carry can retain pommel/backing contacts; shield and
cloak/body fitting are separate named surface checks. Source fitted rest cloak
is carried kinematically, with no fresh Cloth solve. Image pixel/shader payload,
continuous collision and containment checks are absent. Full native multi-angle
visual review and the author's verdict remain separate gates. No installation.
