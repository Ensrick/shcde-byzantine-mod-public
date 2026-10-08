# R58: rear-shot slung-lance clearance

Codex owns this offline art investigation (2026-10-07). No installation or
author live verdict exists. The R57 complete stationary bank exposed contacts
missed by the seven initial important-phase probes: rear shot frame 48 (1.6 s),
42 lance/bow triangle pairs; frame 75 (2.5 s), 28 lance/string pairs. All eight
standing motions were rendered; the original carry is rejected for export.
The interrupted bank log and `design_r57/rejected_carry_receipt.json` preserve
the failure. Numeric contact results are not an author rejection of appearance.

Contract: preserve the full approved donor action, original hands, body,
horse gait, R51j/R52 cloth and R56 fitted underlap. Adjust only the rigid slung
lance mount. It must clear bow/string/arrow and back shield across the complete
sampled action bank. Keep its original shape and length. Review corrected
complete actions before exporting sprites or deploying.

Observed cause: the R50 carry was only shown in a forward shot; a static full
draw has clearance, but the longer Mameluke lance intersects the moving bow in
rearward windup/recovery. This is an equipment-fit defect, not a finger/IK
target defect. Do not solve it by changing the human motion or shortening the
lance. The initial selection did not sample frames 48 or 75, explaining the
missed failure. Use every third native frame and the additional critical phases
in the corrected bank; report the finite sampling limit.

Use the R57 stationary full-pose cache to preserve the already generated whole
action and derive the riding version through the existing lower-body/carry
composition. Validate cached replay against original source poses and reproduce
the two actual failed contacts before choosing a bounded mounting correction.
The comparisons now pass; results are retained in `replay_and_red.json`.

Self-review by Codex; no independent reviewer or in-game acceptance is claimed.
Status: corrected complete native review bank finished; author review pending. Source scripts, diagnosis and correction results
belong here. Keep historical receipts unchanged; do not mark old media corrected.

Replay setup failure: the first cached adapter call omitted its direction-only
diagnostic fields (`aim_yaw_deg`, etc.) and stopped before any mounting edit.
All eight source `combine` wrappers were inspected: they call R80's unchanged
core composition and then copy diagnostic fields; they do not alter geometry.
The replay path now calls that core composition directly, with full per-aim
original-vs-cached matrix/mesh comparison still required. The historical script
and `codex_mameluke_r58_complete_mount.err` retain this failure. Do not label it
an anatomy or visual success. All 16 full-draw comparisons now pass: maximum
bone-matrix and evaluated glove/armor coordinate difference is below 2 micrometres
(matrix error is numerical, not a distance). The original 42 bow and 28 string
triangle-pair contacts were reproduced before correcting the mount.

The bounded search selected a 2 cm outward and 2 cm sideways shift, plus -10
degrees of rigid yaw about the mounting pivot. Staff length, shape, human motion
and shield carry remain unchanged. `mount_fit.json` stores the actual transform;
do not recreate it by guessing world-space offsets. The search covers the union
of all sampled standing bow, string and visible-arrow meshes, then the corrected
standing and riding bank is checked independently. Neither test certifies all
unsampled instants or contact with every body/horse surface.

Final execution exited successfully with 736 equipped checks and 640 native
animation frames. All sampled donor guards and lance/bow/string/visible-arrow
and lance/back-shield tests passed in both modes and all eight aims. The full
four-second previews include recovery. No sprite export, installation, game
test or independent/author acceptance has occurred.
