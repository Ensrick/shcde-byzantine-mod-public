# Hoplite dig/fill grip R3 — 2026-10-03

Author: "His arm placement is off, it's sinking into his chest and too far up
the shovel." Source is R2 complete15-phase candidate; R1 fixed knee and R2 back
mount are preservation checkpoints, without new author approval.

Allowed: whole left/right arm chains and corresponding shovel/soil fitting.
Protected: core, legs, corrected knee, shield mount/board, outfit geometry,
original fingers, native phase order/visibility/timing. Human-authored source
context remains Quaternius CC0 UAL2 `Farm_Harvest` used for the inherited dig
body; the prior AI fitting is a checkpoint, not quality evidence.

`probe.py` reads actual palm stations and current evaluated assembly. R2 hands
were14cm/42cm from the handle top. R3 uses28cm/50cm, retaining22cm separation.
Simply lowering hands with the old shaft line failed reach and wrist checks.
A close fixed tool offset still caused wrist folding and chest contacts. Those
trials are discarded; `fit.py` fits both arm chains and shaft together over the
whole loop, with hard reach/wrist bounds and a closed path continuity cost.
`seed.json`/`seed_checks.json` freeze the initial R3 fit: its first nine digging
poses passed actual mesh clearance, while its toss/recovery still had contacts.
`fit.py` preserves those first nine poses and refits the remaining complete
motion. The seed is a diagnostic checkpoint, not an approved source to ship.

Clearance uses explicit forearm capsule probes against a conservative closed
hull of the actual posed cuirass and board. The cuirass's open seams/quilting
cannot supply reliable containment signs from nearest triangle normals. Actual
evaluated distal arm/sleeve triangles are also checked against the actual cuirass,
using propagated lowerarm/hand/finger weights to select a nonempty face set;
source modifier topology is not mistaken for evaluated topology.
Remaining arm candidates also pass actual distal triangle checks during fitting;
fresh independent whole-cycle checks must pass before this version is published.

Blade height during digging is retained. Shaft angle/horizontal position adapt
to both hands; the toss may lower to keep hands/elbows below shoulder height and
clear the preserved shield. Carried soil follows the fitted tool. `soil_flight.py`
translates the original free-clod scatter/flight as one unit to the refitted
release, retaining its original relative trajectories/orientations/timing rather
than rotating the later cloud with the held shovel. The review camera includes
the complete airborne soil; alpha bounds are checked on every pose/view.
These are15 held native poses; sampled checks do not certify continuous contact
or every possible receiving outfit. Author review and installation are pending.

Reproduce: original plain buckle scene with `fit.py`, then bundled Python
`soil_flight.py`, then the same plain scene with `contact_check.py`;
original star appearance scene with `render.py`; bundled Python `compose.py`;
export bank via `art/shared_motions/export_human_phase_bank.py --source .../dig.json
--action SharedHuman_Dig_R3_Phases --id dig_r3 --out .../banks/dig_r3.json` from
the original plain65-bone scene; fresh saved output scene with `verify.py`.

Review path: `art/hoplite/review/dig_grip_r3_2026-10-03/`. No sprite export,
installation, runtime edits or game launch.
