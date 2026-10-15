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
| Thrust | R31 AUTHOR REJECTED folded/sideways elbow, preserved. R32 a6c5f01f PROPOSED elbow/extension body trial. peak elbow27.99996deg versus rejected R31111.24, reach0.970660, elbow below hand0.386987/drive outward max0.300000, full-drive forward blade min0.708596 FAIL. 145 actual saved native phases: scoped equipment/upper-forearm torso contacts0, speed6.090337deg/half-frame, mount3.8147e-06, return1.15857e-06; original native bounds/fingers/grasp/assets protected. Original C body controls at the documented clock differ0; 3 native rejection fixtures and37 phases/six native RGB chronological views/GIF hash-duration readbacks verified. Complete equipped gate FAIL donor foot2.0879521e-05 above unchanged2e-5; author motion/wrist/timing, blade refinement, fresh cloak/mantle, common-ready joins, other fits/full bank/export/game OPEN. NOT EXPORTABLE. art/hospitaller/icon_thrust_r32/checkpoint.json. No runtime/install/game/desktop/Downloads changes. | Author motion/wrist-comfort/timing verdict; blade path, numerical foot gate, fresh cloth, joins/variants/full bank/game OPEN; NOT EXPORTABLE |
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
