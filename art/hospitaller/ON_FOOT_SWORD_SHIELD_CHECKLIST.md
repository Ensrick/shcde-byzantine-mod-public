# On-Foot Sword And Shield Action Bank

X-ORDERS-03 remains OPEN. Review each action with cloak/mantle ON and OFF.
Existing two-handed actions are a separate loadout, not completed shield actions.

## Current Direction

2026-10-10 author: "I don't recall major clipping issues, we'll fix them as
they arise. Let's resume building all the animations we'll need on foot for
sword+shield". Continue motion work; retain known R17 cloth observations as
deferred review items, not a cloth pass or blanket animation approval.

Preserve R11 equipment proportions/grips and approved R16 colour. Four shield
shapes and independent cross/pattern choices remain part of the eventual set.
The current action audition uses Heater1; other moving fits remain unchecked.

## Coverage

| Action | Current evidence | Remaining |
|---|---|---|
| Quiet relaxed idle | R14/R16 shown | Current motion/cloth verdict and loop join |
| Sword-inspection idle | R13 shown motion credited; R14 catch correction | Current cloth verdict and idle join |
| Relaxed-to-ready entry | R17 complete review | Author motion verdict; reverse/exit join |
| Combat-ready idle | R23 scoped mantle contact correction PROPOSED; R21 body/gear/wind/cloak retained, complete native close-up and six-angle ON/OFF; alert_mantle_run_head_r23/manifest.json; R17 historical entry/cut preserved | Author verdict; other cloth contacts/periodic seam; entry/exit and attack joins |
| First cut and recovery | R17 rising cut | Author verdict; attack-bank joins |
| Walk | R19 shown revised complete ON/OFF walk 3D-APPROVED2026-10-11; exact verdict in foot_run_alert_r20/author_verdict_r19.json | Remaining left/back cloth contacts and periodic seam; runtime travel/joins |
| Run/sprint | R26 3D PREVIEW ACCEPTED FOR NOW2026-10-14 (author_verdict_20261014.json): R23 gait/head/gear and R16 colours protected. Exact1921 input scope and C0/M0/C1 native961/carrier1921 PASS. Final frozen481+480 readback and961 quarter actual surfaces/17 fixtures PASS, no live physics. Six-angle ON/OFF GIFs and all42 sheets reviewed by parent/reviewer; no sampled slip/bunch/snag blocker. run_cloth_r26/INCIDENT.md | Deferred loop cleanup (raw garment endpoints differ, not waived); other combinations and game joins |
| Descending/overhead cut | R27 AUTHOR REJECTED2026-10-15: No good. Exact scenes/media/cloth failures preserved. R28 Varangian R4 source inspected; A/C2 retarget fails original joint/continuity bounds, B fails speed/fidelity; foot_byzantine_attacks_r28/README.md | Correct complete body transfer and author verdict; fresh cloth, joins/full bank/game; NOT exportable |
| Opposite diagonal cut | Missing for this loadout | Full-body cut, supported shield, recovery |
| Thrust | R31/R32/R33/R34 AUTHOR REJECTED, preserved. R35 8cdaa32c PROPOSED deep-chamber thrust. R34 AUTHOR REJECTED short windup/travel, fa38de46d3/8afe88ed preserved. Actual handle draw-back0.957934 world/0.957934 hip-relative; actual tip draw-back0.843292; drive handle2.124568 world/1.612393 hip-relative, tip2.124568. Elbow105.556->8.000deg, outward0.211482, reach0.997594. 289 saved equipped samples, contact failures0; movement PASS deep prepared low-elbow thrust, equipped FAIL equipped motion. Original grasp/fingers/anatomy/assets retained; mount3.8147e-06, ready return0. Explicit retimed source-foot error1.2097394e-05; earlier donor-target error5.7583154e-05 against unchanged2e-5. Reproduced native R34 travel RED/current GREEN; three native negatives and five classifier-only fixtures checked. Moving directional elbow guide is a soft preference, not a loosened anatomical constraint; full native step/low-elbow guards stay hard. All37 phases/six native RGB chronological views, same-camera fixed-crop comparison and GIF readbacks reviewed. Author verdict, fresh cloth/joins/variants/full bank/export/game remain OPEN; NOT EXPORTABLE. art/hospitaller/deep_thrust_r35/checkpoint.json. No runtime/install/game/desktop/Downloads changes. | Author preparation/blade travel/body/elbow/timing review; fresh garments, foot/surface/joins/variants/full bank/game OPEN; NOT EXPORTABLE |
| Shield defense/reaction | Unassigned | Determine native routing; review if used |
| Melee death | Missing for this loadout | Fall, released/supporting gear, blood/corpse hold |
| Arrow death | Missing for this loadout | Backward fall, arrow, blood/corpse hold |
| Victory | Missing for this loadout | Complete motion and return/join |
| Movement/idle/attack connectors | Missing | Exact equipped endpoints and clock/cloth joins |
| All shield and cosmetic fits | Static evidence only | Moving contacts and team/mask proof |
| Final native action mapping | Pending | Confirm required runtime banks/timing before export |

Digging and ladders were excluded for the order unit by the author. Native
Swordsman replacement coverage must be audited separately before its release;
do not infer that this exclusion changes ordinary Swordsman behavior.
Mount/dismount and mounted attacks are tracked separately in X-ORDERS-01/04/05.

## Per-Action Gates

- [ ] Human source inspected across preparation/action/recovery or full cycle.
- [ ] Protected mesh/material/UV/weights/rest/fists/native limits preserved.
- [ ] Saved fractional motion, connected chains, actual grips and equipment checked.
- [ ] Actual soles, support/step/root assumptions and complete return/loop checked.
- [ ] Cloth sampled natively, frozen with exact clock; live physics disabled.
- [ ] Native Cycles lighting and game RGB; complete multi-angle ON/OFF media inspected.
- [ ] Visible defects and excluded checks recorded; Downloads copies read back.
- [ ] Author review recorded for the exact candidate; no inferred full-bank approval.
- [ ] Final mapping/export/install and in-game acceptance, only after source review.

Each action's receipt fills these gates independently. No whole-bank completion
from a single preview or a numeric pass. R17's separate contact failures remain
in combat_ready_slash_r17/FAILURE_REVIEW.md; do not overwrite that evidence.
