# Sentinel animation checklist

**Current installation:** R66 / 0.1.47 is installed with seven shield banks and
R65 deeper colors. All selected approved motions are present; dig/fill uses the
visible standing placeholder. All 401 offline checks passed; author game
acceptance remains pending. [Receipt](game_ready_r66/install_receipt.json).

**Latest sequence (author, 2026-10-07):** preview the seven approved shield variants
and team colors first ([R62](review/shields_team_r62/README.md)), then prepare the
approved animations for game review with a stationary dig/fill placeholder.
The finished approved Hoplite dig replaces those slots later. This supersedes the
October 6 export hold below; existing approvals remain intact.

**R51 axe chop author-approved in 3D** (2026-10-05, "axe chop is good, what's next?"; [round](review/axe_chop_r51/README.md)).
Rest block reuses the approved R39 relaxed idle (author: "We already have a rest idle. He just holds it down by his side").
Deaths (R57) and belt axe (R61) approved. Final dig / fill waits on the shared Hoplite dig; the current staged export uses the authorized stationary placeholder. See [the Claude handoff](HANDOFF_TO_CLAUDE_2026-10-05.md) for history.

Author scope updated 2026-10-05. [Machine-readable queue](ANIMATION_CHECKLIST.json) and [approval receipts](CURRENT_REVIEW.json).

**Historical October 6 hold:** "No wait for the dig actually" deferred export. The author superseded it on October 7 with staged installation using a stationary dig/fill placeholder.

| Animation | Status | Version / evidence |
|---|---|---|
| Walk | Author-approved in 3D | Sentinel_Walk_R48 |
| Sprint (future faster-speed variant) | Author-approved in 3D | Sentinel_Sprint_R45 |
| Level draw / aim / release | Author-approved in 3D | Sentinel_Rear_Foot_Bow_R27 |
| Upward draw / aim / release | Author-approved in 3D | Sentinel_Direct_Up_Bow_R31 |
| Downward draw / aim / release | Author-approved in 3D | Sentinel_Direct_Down_Bow_R31 |
| Alert idle (bow up) | Author-approved in 3D | Sentinel_Alert_Idle_R38 |
| Relaxed idle (bow down) | Author-approved in 3D | Sentinel_Alert_Idle_R39 |
| Hand-axe swing (primary / alternate carrier blocks) | Author-approved in 3D (both) | Sentinel_Axe_Chop_R51, Sentinel_Axe_Sweep_R53 |
| Rest (sit/rest block 704-718) | Reuses approved R39 relaxed idle (author 2026-10-05) | Sentinel_Alert_Idle_R39 |
| Celebration | Author-approved in 3D | celebrate R54 (fit2) |
| Ladder climb up | Author-approved in 3D | ladder R56 (Hoplite method, bow in hand, 30 deg lean) |
| Ladder climb down | Not required (author: "They only go up") | - |
| Dig moat | Current Sentinel review pending | art/shared_motions/HUMAN_MOTION_HANDOFF.md |
| Fill moat (reverse dig) | Current Sentinel review pending | art/shared_motions/HUMAN_MOTION_HANDOFF.md |
| Arrow death | Author-approved in 3D | deaths R57 (bow in hand, Hoplite R2) |
| Melee death | Author-approved in 3D | deaths R57 (axe and shield in hand, Hoplite R4) |

All selected motions except the final dig/fill are author-approved in 3D.
R66 exports those approved versions; live-game acceptance remains separate.

**Excluded by current author instruction:** axe stab, ladder fall, separate backward death.

**Disease death (author, 2026-10-06):** every unit needs a disease death, the melee death without the blood splatter; no unit needs a ladder fall (DESIGN.md).
R49 hit remains archived: the Archer has no hit/flinch state. R32 ready-to-shoot idle remains optional.
Fire death is shared for everyone and is outside new Sentinel-specific motion work.

The bloodless death may be disease-related, but that attribution is **unconfirmed**.
The existing Pikeman research documents a clean bloodless collapse also used by some melee
and siege causes. Preserve that finding without treating it as a confirmed disease animation.

Default movement uses walk at Crossbowman speed; approved sprint is for the faster-speed add-on.
Approved level shot R27 retains separately approved R29 recurve deformation; up/down are R31.
The carrier sit/rest block reuses the approved R39 relaxed idle; no separate rest motion (author 2026-10-05).

After 3D approvals: freeze inputs, map carrier timing/facings/shared slots, render and validate
sprites, then deployment and author in-game acceptance. Carrier data may expose additional
states; it does not override the author's selected animation scope.
