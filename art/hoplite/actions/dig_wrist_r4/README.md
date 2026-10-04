# Dig/fill R4 right wrist and forearm correction

Author correction (2026-10-03): "You're breaking his right hand wrist, it's flipping upside down."
R3 is rejected for that defect. Its lower grip/chest clearance is a checkpoint,
not approval of its arm motion. R4 is a complete review candidate, not installed.

Source: `../dig_grip_r3/dig.json`, `SharedHuman_Dig_R3_Phases`. Appearance is the
actual scalloped-star Hoplite used by the installed sprite renderer. Quaternius
CC0 UAL2 `Farm_Harvest` remains the human-authored source of the inherited core
and legs; our prior fitted arms are not a human-motion quality reference.

The old bend-only check ignored axial rotation. Independent evaluation also
shows the R3 hand's full local wrist rotation stayed below22.883degrees: this
was not a measured180degree hand-channel discontinuity. Its complete arm fit
held the distal forearm at88.0–94.7degrees of axial turn. Do not describe the
bend-only pass as certification of the author's visible wrist complaint.

R4 refits both arm chains and tilts the shaft about the left grip, with small
forward/down adjustment where required. Right forearm axial turn is bounded
at70degrees; full relative wrist rotation at25degrees. A closed-loop selection
includes recovery and the15→1 join. These bounds are local fitting choices,
not universal clinical limits. Body core/legs, original fingers, corrected left
knee, R2 fixed shield mount, geometry/weights/material sources and native phases
are preserved. Palms remain28cm left/50cm right from the handle top. Shovel and
carried soil follow the new frame; free soil keeps R3 relative flight/scatter
and timing with one release translation. R3 `tool_fit` is the prior fitting
record; `right_wrist_fit` records R4's additional tilts/translations.

Discarded offline probes: holding the R3 shaft fixed while bounding forearm turn
failed later stroke reach/wrist fitting; reversing the grip required at least
58.786degrees wrist rotation in phase1. Neither was rendered as a final candidate
or installed. The final builder uses coordinated fitting rather than flipping
the hand in isolation. The bounded candidate and close previews, not those
failed probes, are the current review package.

Checks:
- Independent evaluated elbow-plane/forearm axial rotation: R3 maximum94.678degrees,
  R4 maximum69.919degrees. Known R3 quarter-turn fixture fails the local bound.
- R4 full right wrist maximum24.770degrees; maximum held-pose hand step including
  loop join47.802degrees (R3:57.043). This is not a continuous-motion guarantee.
- Both real palm stations checked through all15 phases; fresh saved scene maximum
 0.005358mm error. Actual distal arm/hand/finger/sleeve selections2966left/2990right
  faces have0 sampled chest crossings; shield/body/helmet/shovel crossings0.
  Upperarm shoulder seams excluded; crossings do not detect full containment.
- Fresh saved scene375body/135prop matrices,21source meshes/UV/weights,65rest bones,
 9original actions retained. Knee direction and shield fixed local matrix retained.
- All15 close front/side and full game/side/front/rear phases opened. Full/reversed
  GIFs preserve15×100ms native timing; decoded pixels and full alpha bounds checked.
- Fresh Vanguard matching-rest body transfer375matrices; equipment QA remains separate.

Reproduction from repo root with headless Blender4.4 and bundled Python:
1. Open `art/hoplite/buckle_metal_candidate/hoplite_buckle_metal.blend` and run
   `--python art/hoplite/actions/dig_wrist_r4/fit.py`, then Python `soil_flight.py`.
2. Run Blender `wrist_check.py` and `contact_check.py` on that plain source scene.
3. Run Blender `render.py` on the scalloped-star appearance scene; it saves
   `out/hoplite_dig_wrist_r4.blend`. Run `close.py` to reproduce both matched close raw sets.
   Existing derived raw files may be overwritten only inside this case's `out/`.
4. Python `compose.py` and `compose_close.py` create the native review movies/sheets.
5. Export `art/shared_motions/banks/dig_r4.json` with `export_human_phase_bank.py`,
   `--source .../dig_wrist_r4/dig.json --action SharedHuman_Dig_R4_Phases --id dig_r4`.
   Fresh-open the saved scene with `verify.py`; run the documented matching-rest
   Vanguard body transfer into a new output with `apply_human_phase_bank.py`.
6. Python `freeze.py` verifies protected tracks and hashes, publishes the catalog
   entry and records pending author review. No runtime/sprite install or game launch.

Review: `art/hoplite/review/dig_wrist_r4_2026-10-03/`. Reusable source and commands:
`art/shared_motions/HUMAN_MOTION_HANDOFF.md`. The receipt's numeric checks and
opened contact sheets establish their stated coverage; the author judges the motion.
