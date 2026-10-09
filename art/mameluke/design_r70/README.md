# R70: Mameluke ordinary mounted death, in progress

The author reports that the corrected Cataphract death is in place, releasing
the prior hold. Actual donor authority is the R72 approved shared shield-drop
scene and its author_approval.json, not the older R69 death assessment. Exact
source paths/hashes, 70 equal shared rest bones, 50 horse bones and source
provenance are recorded in intake.json. The current recipient is the protected
R69 saber scene, with 75 rider bones and five extra Mameluke left-arm controls.

Scope: first ordinary saber/shield death in native 3D. Preserve original fists,
native right/left joint constraints, body proportions, armor finish and team
cloth. Reuse the complete source fall, not isolated joint keys. Lance and arrow
death coverage remain separate work; no sprite/export/runtime/game installation.

The approved donor horse uses the CC0 Quaternius Death clip; its rider fall and
gear are existing local physics adaptations, not human mounted motion capture.
The source is a preservation/action reference with limited author approval,
not proof of universal anatomical or equipment compatibility.

Stages, sequential through the existing headless Blender wrapper:

1. intake.py: exact source/recipient inventory and complete transform capture.
2. capture_gear.py: approved donor cloth control positions and rider matrices.
3. build_body.py: source-relative body motion, original guarded left arm and
   fists, own-kit floor fitting, matching horse cloth control topology/UVs with
   original Mameluke materials. Preserve the riding underlap; derive a separately
   named falling underlap. Save a draft and inspect native multi-angle probes.
4. verify_body.py: reopen; verify donor capture against actual unmodified source,
   native arm profiles, original assets/materials/fists and dense body motion.
   Verify actual control topology, UVs and material indices, not vertex count alone.
5. simulate_props.py: independent Mameluke Bullet shield/saber release, actual
   geometry and centered mass, hollow grip cells, nonempty visible weighted-body
   collision selection. Gravity only; no attachment collider left inside shield.
6. finalize.py: rigid prop bake, blood pool and a one-second held corpse pose.
   Extend terminal cloth keys explicitly; do not fade back to standing geometry.
7. Actual saved complete equipped contact/floor/hold checks and full native
   multi-angle Cycles material review are required before calling it review ready.

The executed initial body required a separate material-only correction; use
restore_material_bindings.py and retain its RED/GREEN receipt. The hardened
builder was edited afterwards and has not independently been rerun end-to-end.
Current subsequent stage is adapt_kit_pose.py: a complete bounded five-control
right-arm transition for the saber, plus rendered whole-rider hip-kit floor fit.
It derives a new scene; neither original body draft is overwritten. verify_body.py
compares that explicit arm adaptation and the untouched remainder independently.

simulate_props.py's first physical result is rejected and retained. An independent
cube confirmed floor collision; a one-variable old-body glove-envelope control
isolated the launch to filled expanded grip hulls. Current simulation enables
those convex hand envelopes from20, after release15. This does not remove the
visible hands or certify them clear. Actual surface crossings and the complete
native fall, including the hand/prop separation, still require review. See
physics_diagnostic.json, release_inspection.json and grip_envelope_diagnostic.json.

Dense first-equipped checks then found the larger recipient helmet-wrap and
stowed-bow contacts plus subframe shield/floor penetration. The current own
physics includes those native equipment envelopes. fit_prop_floor.py derives
another separate scene using only bounded rigid Z corrections, leaving shape,
orientation, XY and body unchanged (maximum11.323mm, hard stop30mm). The sparse
probe did not certify these intervening poses; retain the rejected full465 receipt.
check_render_bow.py additionally checks465 phases with the exact licensed local
render-only bow against the released props/floor. The model is not embedded in
saved scenes or archives. Its local helper/data hashes are verified by render.py.

Original sources and donor captures stay on D:. That drive is full. Only new
R70 scenes/renders are written under
C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r70/.
Do not delete or move another session's files. See INCIDENT.md for development
failures, unchanged asset gate, retained recipes/logs and output-drive correction.

Physics envelopes and discrete crossings do not certify continuous clearance,
unseen containment or natural motion. Native candidate checks, author 3D review
and in-game acceptance are separate. The full Mameluke remains open.
