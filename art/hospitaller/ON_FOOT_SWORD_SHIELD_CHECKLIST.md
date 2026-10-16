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
| Thrust | R31/R32/R33 AUTHOR REJECTED, preserved. R34 8afe88ed PROPOSED body-guided low-elbow thrust. R33 W AUTHOR REJECTED; frozen scene6a336230/commit9e03263866 retained. Coordinated pelvis/torso/shoulder, explicit flex65.000->8.000deg, reach0.997593, torso-relative outward0.212405, elbow above shoulder-0.464042; forward0.905027, wrist rail error4.91512e-07, actual handle arc0.068909. 289 saved native equipped phases, contact failures0; movement PASS guided low-elbow near-lock stroke, equipped FAIL equipped motion. Conservative half-frame speed12.998484deg, mount3.8147e-06, ready return0. Protected raw controls0, source foot1.5630089e-05 against unchanged2e-5. Original native bounds/fingers/physical grasp/assets retained; three actual native rejection fixtures, R33 movement RED/current GREEN and four classifier-only synthetic negatives verified. Dense analytic controller replay, diagnostic baked input traces, all37 phases/six native RGB chronological views and GIF readback verified. Author verdict, fresh garments, complete contact/foot quality, joins/variants/full bank/export/game remain OPEN; NOT EXPORTABLE. art/hospitaller/body_thrust_r34/checkpoint.json. No runtime/install/game/desktop/Downloads changes. | Author body/straight-thrust and elbow/timing review; fresh cloth, surface/foot/joins/variants/full bank/game OPEN; NOT EXPORTABLE |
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
