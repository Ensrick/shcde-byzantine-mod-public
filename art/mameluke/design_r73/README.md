# R73 Mameluke lance-equipped arrow death

The author approves the shown R72 lance death ("Excellent! What's next?") and
requests its arrow counterpart ("Do it"). Exact R72 scene/GIF approval is
recorded separately; historical proposal receipts stay unchanged.

Append the already approved R71 original-sized horse-front-flank arrow to the
exact approved R72 lance-equipped fall. Its rigid mesh, materials and 929
quarter-frame native attachment keys are reused unchanged. It begins after
impact, as in R71; no incoming projectile or rider-chest arrow is introduced.
Preserve the entire original R72 appearance, body/horse/cloth/blood/shield/lance
physics, stowed saber/hip kit and final one-second hold. No new simulation.
The source horse Death is Quaternius CC0; the rider fitting and prop dynamics
are local adaptations, not human mounted-death mocap.

Headless reproduction from shcde-byzantine-mod using
`art/varangian/gear/run_blender.ps1 -Script <absolute script> -Tag mam_r73_<stage>`:
intake.py (bundled Python, once) → prepare.py (bundled Python) → build.py →
verify.py (wrapper `-ScriptArgs probe`) → check_arrow_donor.py →
check_whole_arrow_floor.py → check_render_bow.py → verify.py → render.py →
compose.py (bundled Python). Wait for each writer to
complete before its readers; bind every report to the actual saved scene hash.
The 8.5 m fixed native review cameras retain the full released lance. The
composition gate rejects visible geometry on the PNG boundary.

verify.py compares original raw meshes/UVs/weights/shape keys, rest rigs,
materials/bindings and action keys; checks actual equipped source/candidate
geometry and rig poses at 465 half phases; then checks new-arrow attachment,
actual surface crossings, exposed floor and hold at 929 quarter phases. Native
host-shell/horse entry only within 25 mm outward is deliberately embedded;
other actor/kit contacts are never exempted. The independent whole-arrow floor
check includes all rigid vertices/face endpoints at 929 phases. Actual local
licensed render-only bow is substituted in memory for 465 contact/floor phases
and rendering, never saved or included as a source model in the archive.

Numeric passes do not establish continuous clearance, natural motion, other
loadouts/palettes or game acceptance. Inspect the full native phase bank and
three-view GIF before author review. Native verdict, sprites and installation
are separate states. Shared tracking writes are limited to X-MAMELUKE-01
evidence and append-only WORK_LOG; all board statuses stay open. No runtime,
game/desktop control or deployment. New large artifacts are on owned C: paths;
never delete another chat's assets. Keep failed inputs/logs before correcting.

After actual visual inspection, write visual_review.json, run finish.py, then
package.py using bundled Python. Stage and commit only the owning worktree's
R73 files, the R72 approval record, TRACKER and hand-off. Run update_tracking.py
with the new private commit ID to append only the owned shared evidence and
regenerate/validate the board. Do not push or mark the unit/game work complete.
