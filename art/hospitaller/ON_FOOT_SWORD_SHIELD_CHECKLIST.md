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
| Descending/overhead cut | R37 f596a2ea 3D BODY PREVIEW APPROVED2026-10-16: author_verdict_20261016.json; shown Heater1 whole-arm body/equipment cut and ready return credited, exact scene/GIFs preserved. R36 rejection retained | R46 first baked mantle and cape accepted as sufficient to continue. Hilt, body and cloth-layer clearance and joins remain open. whole_arm_overhead_r37/cloth_checkpoint.json. Other fits/full bank/export/game OPEN |
| Opposite diagonal cut | R38 fda32e65 3D BODY PREVIEW APPROVED2026-10-17: author_verdict_20261017.json; shown Heater1 left-to-right body/equipment cut and ready recovery, exact scene/GIF preserved | R47 first baked cloth preview. Clearance and visual review open. diagonal_left_r38/cloth_checkpoint.json. Other fits, joins/full bank/export/game OPEN |
| Thrust | R35 3D BODY PREVIEW APPROVED2026-10-16: author_verdict_20261016.json. Exact8cdaa32c scene and shown GIFs preserved; body/equipment motion and original grip credited. Native details: deep_thrust_r35/checkpoint.json. R31-R34 rejections remain historical. | R45 weighted cape accepted as the working version. Cape-to-mantle fit and joins deferred. thrust_cloth_r39/weight_checkpoint.json. Inherited donor-foot precision gate, joins, variants/full bank/export/game OPEN; NOT EXPORTABLE |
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
