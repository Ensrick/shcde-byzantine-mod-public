# Lord R18 idle cloak contact/animation correction

IN PROGRESS, 2026-10-10. Author: "His left arm appears to break the cloak, is it attached in segments or something"; then "Ok, let's get back to animation".

## Scope and protected source

Use the R17 neck/chest guard candidate containing the approved R16 head and
static cloak shape. Original approved idle body remains the whole-action source:
`C:/CodexArtBackups/lord-varangian/neck_guard_r17/v2/Lord_Neck_Guard_R17.blend`,
SHA256 `68d7d26878dc8403acedd355b2e8d1c3803426d9ef7018e42d16518dbf83daa8`.
Timeline660-840,60fps; active rig action is
`Lord R10 cloth clock Varangian_Danish_Alert_Idle_R1`.
The route tool's old R43/old-rig entry is stale; the Oct7 Claude handoff and
Oct9 original R13 idle approval establish the current body, not that entry.
The R17 neck guard is being carried into motion review, not described as
separately author-approved/all-action-ready. No additional pose, joint, finger,
grip, original animation, helmet, armor or material change is authorized here.
NativeGuard is not being used to generate new poses: none are authored.

## Actual construction

R16 is one connected 29x37 mesh, fixed to spine_03 for static display. Its
left shoulder folds are a fitting problem, not separately attached segments.
This candidate keeps its topology/UV layout and replaces only the visible
cloth with a derived native replay. The folded upper six rows are smoothed
locally; the lower hanging sheet is retained in the initial pattern. The
upper nine rows are fitted radially outside actual equipped surfaces,
including the new collar. Radial clearance at vertices is not a guarantee
of triangle/shell clearance.

Actual animated collision copies include both original arms, torso, padding,
head/throat, leg/skirt, belt, new collar and lower helmet curtain. Collision
is enabled on the copies only, with the complete original modifier stacks
and original rig driving them. Do not rely on hidden/disabled original
collision modifiers. The native solver uses37 neckline pins, fitted3D
cloth rest, gravity/no wind/no noise, self-collision and2mm display thickness.
Idle intentionally has no movement/attack headwind; that separate request
continues to apply when those actions are revisited.

## Retained failure and correction

`native_v1.py` directly updated target-key and collider mesh data inside the
simulation loop in an isolated scene. It took one early19.44mm step, then
stopped advancing; every one of181 review samples was identical. Rejected,
not a physics pass or finished animation. Exact raw samples, source, model,
recipe and logs retained in `C:/CodexArtBackups/lord-varangian/idle_cloak_r18/native_v1`
and `art/varangian/_scratch/logs/Lord_Idle_R18_native_v1.*`.
The exact dependency/cache cause has not been independently isolated; do not
claim direct-update physics is a validated route. The new run removes all
hot-loop mesh/key-data edits, uses original animated collision objects and
pre-keyed pin targets on the original frame clock300-840. Its early movement
check requires the failed no-motion condition to change. New review-interval
motion and saved replay checks are still required, not inferred from a warmup.

## Required checks before author review

- Preserve source original actions and body/equipment at seven distributed frames.
- Reopened native replay matches181 actual native samples; no static substitution.
- Whole-loop contact and sampled self-contact observations, thick shell included.
- Review maximum step and first/last position gap; disclose any remaining defect.
- Complete two-angle production Cycles preview at30fps from every second actual
  60Hz sample, with OIDN, source textures and team tint; no generated video frames.
- Inspect all phases including the offending left shoulder, rear neckline and
  recovery/wrap. Raw sample/render coverage is not continuous-time certification.

No source/game/desktop changes, sprite export or installation. Whole-Lord and
all-action cloak issues remain open. Do not promote a numerically moving but
visually defective candidate or substitute a frozen cloth display for physics.

## Later bounded trials

V2 source actions/body are preserved and the replay matches native samples,
but the full review fails idle continuity:54.686mm wrap and22.427mm maximum
60Hz step, plus sampled nonadjacent fabric self-contacts. Rejected. Complete
audit and13 front-left diagnostic frames are retained; the remaining rejected
render was intentionally stopped to avoid spending more CPU on that trial.
V3 was superseded during warmup after identifying a source left free-edge
reversal. Its partial native progress/setup/logs remain retained; no final
quality or all-contact claim. V4 repairs16 left-edge neighborhood vertices,
refits those points on actual source surfaces, uses fitted3D rest lengths,
20 native substeps/10 collision substeps,180 warmup frames on480-660 then
all181 original review samples660-840. Source body/actions untouched.
See PROCESS_LESSON.md and edge_fit.json for the reproduced edge defect and
exact local correction. V4 review remains pending until the saved gates and
full two-angle image sequence have been inspected.


## Selected complete idle review, 2026-10-10

PROPOSED, not author-approved. Both complete front-left/rear-left sequences
are saved:91 rendered samples per view,520x560,30fps, original660-840 clock.
All ten contact pages inspected; actor and full mace remain in frame.
The cloth is one continuous simulated garment, with deliberately subtle idle
motion. A small upper-left free-edge flap remains visible for author judgment.
Selected saved candidate and exact hashes: PROPOSED_REVIEW.json.

Saved audit preserves182 original actions and28 visible original body/equipment
meshes at seven distributed frames. Replay error0.062micrometres. All181
sampled frames show zero triangle intersections with either arm, body/head,
padding, chest armor or new collar. Lower helmet curtain has up to44
triangle-pair contacts; thirteen base-cloth self audits show up to3 pairs.
These are retained open defects/limits, not a universal collision-free pass.

Native V4 motion14.43mm, raw wrap5.9997mm. The displayed replay explicitly
closes position over804-840 with a quintic weight, maximum5.9997mm adjustment.
660-804 and every neckline pin remain unchanged. Final positional wrap0;
maximum displayed60Hz step8.503mm. No velocity/C1 or continuous-time guarantee.
Native samples remain intact; LOOP_DERIVATION.json records exact derivation.
Final replay has baked shape keys, not a live cloth modifier. Physics setup
is separately saved; changing the action requires a fresh native solve/review.

The original review renderer completed and receipted front-left, then was
intentionally stopped while an independent identical-candidate rear render
finished. No partial front/rear movie was substituted. Initial MP4 encoding
failed solely on unavailable PIL in Blender; bpy native image dimensions
replace that dependency and both H264 encodes completed without installs.

## Reproduction / continuation

Protected source R17 SHA and source path are above. Runtime: Blender4.4,
headless2threads using art/lord/animation_review/run_review.ps1. All scripts
assert the selected source; keep source/body/action hashes intact. Scripts
currently retain explicit workspace/archive paths. For a fresh reproduction,
copy the scripts to a new work root and update only those output/archive paths;
do not overwrite the frozen trials. Copy committed edge_initial.npz to the
new edge_v4/initial.npz. It captures the exact measured pattern including the
16-vertex edge correction; edge_fit.json records before/after coordinates.
native_v4.py refits those vertices against actual equipped source surfaces.

1. Run native_v4.py on the protected R17 source via runner (Mode native).
2. Run close_small_loop.py on the newly saved native candidate (Mode closure).
3. Run review.py on the derived candidate (Mode a fresh output directory).
   It reopens the protected source and asserts saved action/body preservation.
4. Run package_review.py with bundled Python/Pillow on the review output.
5. Run encode_review.py via runner with Mode the review output directory.
6. Inspect every contact page and the full two-angle loop, record author verdict.

Selected immutable archives: native_v4/, loop_v4/, review_loop_v4/ under
C:/CodexArtBackups/lord-varangian/idle_cloak_r18. Downloads/Lord_Idle_R18
contains GIF/MP4 previews and first-frame stills. Saved simulation receipts,
raw arrays and failed variants retained. U-LORD-02/03 remain open for other
actions, remaining helmet seam/self fit, and explicit author animation review.
No sprites/export/install/game/desktop changes.
