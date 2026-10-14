# R112 upright-carry lance walking

Status: **SELF-REVIEWED native candidate — author verdict pending.**

Next missing source in the tracked Cataphract coverage is lance walking.
This isolated case keeps the author's approved R92 complete gait and fits the
existing lance to the existing original fist. One steel/full-scale finish,
small round white flower shield and darker Black horse are used for motion
review. Additional metal/coat/shield previews do not prove more animation work.

Sources are frozen in `source_inventory.json`. The walk is the exact approved
R92 native `154b09929f7dfc724ac8083ad03e8ad60ff185a8ac02fd08c2ed38a77b3353fe`.
The original Quaternius CC0 horse Walk was fitted to the existing Kenchoo horse;
the model and source animation have separate provenance in `art/horse/SOURCES.md`
and the earlier mounted-source records. This is an equipment fitting on the
approved full action, not a new one-limb gait or a foot-combat retarget.

The rigid lance mount comes from the approved R93 source and its R66 proportional
grip: 41.6667% along the existing 3.3m shaft, matching the calibrated original
mace handle grip. Palm origins alone are not a grasp check. Native closeups must
show the fist channel, shaft angle and sleeve opening through the action.

The R111 original wrist visibility and two cuff-layer fittings may transfer only
after exact complete original mesh/UV/weight matches and the actual right-hand
rest-bind signature pass. No finger, fist, limb pose, deform weight, shaft mesh,
shield mount or cloth changes are allowed. The original R108 brighter textured
helmet OBJECT-slot graphs are imported exactly; UV/normal/wear detail is retained.

The native loop remains 128 frames at 40fps, 3.2 seconds/four gait cycles. Its
cape/plume have a longer loop than the 32-frame horse gait. **Do not truncate
cloth, snap a one-cycle seam or speed four strides into one native walk cycle.**
Production cadence is a separate open item in the R96 NEXT_ACTIONS record.

Reproduction uses `run.ps1` with fresh tags/output paths, one hidden bounded
Blender4.4 job at a time: `probe.py`, `build.py`, `render.py` with `-TaskArgs proof`,
`check.py`, then `render.py` without arguments. `compose.py` lays out only actual
native pixels and decodes complete media for inspection. Retain original failed
files before correction; the scripts refuse existing native/frame destinations.
Approval is restricted to what the author sees. Full loadout propagation,
single-gait export, masks/atlas routing and game acceptance are separate.

## Completed review package

**SELF-REVIEWED; AUTHOR VERDICT PENDING.** The saved candidate and grip/fit authority are in `scene_receipt.json`; whole-action checks are in `saved_checks_A.json`. `agent_visual_review.json` identifies the actual opened proofs and all decoded phases. The full walking clip, separate close wrist loop and 30° game-camera view retain source128-frame/40fps speed. Front, true side, quarter and unsaved unobstructed arm views were inspected at phases0/64/126. No sprites/install or whole-unit approval.

Author verdict2026-10-13: **3D-APPROVED shown lance walking**, “Great”. Exact quote, candidate and shown media are pinned in `author_approval.json`. This approval does not complete canter/rest, attack coverage/native routing, other loadouts or sprite/game acceptance.
