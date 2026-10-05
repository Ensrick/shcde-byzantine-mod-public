# Vanguard R86 — relaxed sword walk

Next action after the author approved R85's shield wrist and spare fitting.
This is a separate sword-and-shield walking review, not a change to the approved
throw, not the javelin carry variant, and not a sprite export or game installation.
Author rejected this walk's lowered shield and fixed sword arm. See R87 for the
shield-up carry and source-driven arm swing correction. This saved scene remains
an immutable diagnostic checkpoint. Digging remains deferred to the Hoplite correction.

## Sources and allowed adaptation

Current appearance and original fists: the SHA-verified R85 saved scene, which
retains R69's scale armor, helmet, sleeves, scabbard, materials and original native
guard rig. The relaxed equipped upper body comes from R37 frame 1, previously
reviewed in this conversation. Actual evaluated pose matrices are captured,
including the native R55 arm solution; do not copy its raw control channels onto
the different original-motion review rig.

The complete pelvis/leg gait is the existing `Byzantine_Walk_Carry` action in
`Vanguard_Actions.blend`, derived from the Quaternius UAL1 upright walk (CC0).
`source_capture.json` freezes both scene hashes, every captured pose and the
specific action identities. The current outfit is not imported from that older
source scene. The installed UAL1 asset and license were checked by the animation
workbench doctor/source discovery; the dated R68 route does not identify this walk.

All source pelvis/leg channels remain equivalent at the captured times. Spine
relative motion is reduced to 35%, clavicle motion to 10%, around the relaxed
carry. Arms retain that carry in the moving torso frame. No finger articulation,
mesh reshaping, weight edits or material edits. The fitted shield hand uses the
R85 wrist-to-middle-knuckle anatomical alignment. Shield and sword retain their
R37 fittings and follow their original body parents. Other weapon kits are hidden
for this action only. A nine-degree outward shield-shoulder adaptation clears the
actual padded forearm from the newer scale cuirass; arm and shield move together.

The preview is frames 1–81 at 60 fps, a 1.333-second cycle. Three complete
40-image views omit only the duplicate closing endpoint. GIF timing alternates
30/40 ms to approximate 30 fps, totaling 1,330 ms. Native carrier timing and
migration into the guarded control rig remain separate future work.

## Verification and process corrections

Read `saved_checks.json`, `leg_contact_checks.json`, `scoped_preservation.json`,
the workbench case's diagnostic preservation report, the three camera receipts and
`media_review.json` for actual completed coverage. Numeric checks do not establish
author acceptance. Review every phase and the loop seam in the complete equipped
front-quarter, side and rear-quarter previews.

The early `rejected_close_arm_checks.json`, `rejected_parent_evaluation_checks.json`
and `rejected_actual_relaxed_checks.json` are invalid contact evidence: they
selected original low-poly vertex indices against subdivided
triangles. The corrected verifier selects the **evaluated mesh's weights and
indices together** and requires nonempty actual hand/forearm coverage. The
skin-only probe does not certify the larger clothed forearm. The entry `cloth_contact_entry_probe.json` and peak
`contact_probe.json` check that padded sleeve: the inherited carry intersects
the newer cuirass. The entry calibration clears at five degrees, but the six-degree trial still clips
during the second step. The peak calibration clears at eight degrees; the complete
candidate uses nine degrees for a small motion margin and checks every
half-frame. Preserve the invalid original-index reports to explain the false
alarm; `rejected_cloth_contacts.json` records the separate real sleeve contact.

When setting global pose matrices on a different hierarchy, update the dependency
graph after each parent before setting its child's global matrix. A bulk global
assignment can use a stale parent and produce a different limb. This case captures
evaluated native poses, installs them in parent order with updates, and separately
compares the complete source lower-body matrices in the reopened saved scene.

## Reproduce headlessly

Run from the repository root with `victory_dig_r70/run.ps1` only as a generic
hidden Blender runner; none of R70's rejected motion is used:

1. `-Script ../walk_r86/capture.py -Tag r86_capture` (read-only source capture).
2. `-Script ../walk_r86/build.py -Blend` the R85 scene in its manifest.
3. `-Script ../walk_r86/checked_render.py -Blend` the R86 saved scene, with
   `-TimeoutSec 1800`. Complete reopened checks must pass before rendering.
4. Run `compose.py` with the bundled Python/Pillow runtime. It verifies every
   decoded GIF image and duration and writes full-cycle contact sheets.
5. Run `finish_checks.py` with the saved R86 scene after the render process ends.
   It adds 161 sampled actual pants/leg contacts and compares the protected
   authored categories with the workbench snapshotter, resetting Blender between
   scenes to limit RAM. It excludes only the generated Render Result buffer and
   explicitly permits the action-specific prop-transform differences. It does
   not claim the full generic comparator passed.
6. The workbench `preserve` diagnostic uses R85 as source, R86 as candidate,
   `Shared_Humanoid_CC0_Rig` as protected native armature and a new report path
   under `art/reference_workflow/cases/vanguard-walk-r86/`. Do not label its full
   comparator passed when it flags intentionally changed hidden-prop tracks,
   the relaxed sword fitting, or the unhashable generated Render Result buffer.
   Compare protected mesh/material/asset-image/native-rig categories explicitly.
7. Inspect the actual contact sheets and record the result before showing them.

Heavy scenes and raw renders are on D: under
`D:/Codex-art-work/shcde-byzantine-mod/vanguard-walk-r86`; the repository contains
the recipe, source snapshots, checks, complete review GIFs and scoped status.
