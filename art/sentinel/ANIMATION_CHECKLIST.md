# Sentinel animation checklist

**R51 axe chop PROPOSED, author review pending** ([round](review/axe_chop_r51/README.md)): the author-approved
Vanguard R53 overhead cut on the Sentinel with his axe and round shield. Codex's R50 failed-fit trial is kept
as evidence; see [the Claude handoff](HANDOFF_TO_CLAUDE_2026-10-05.md).

Author scope updated 2026-10-05. [Machine-readable queue](ANIMATION_CHECKLIST.json) and [approval receipts](CURRENT_REVIEW.json).

**Next: axe swing. Two unit-specific deaths: melee and arrow.**

| Animation | Status | Version / evidence |
|---|---|---|
| Walk | Author-approved in 3D | Sentinel_Walk_R48 |
| Sprint (future faster-speed variant) | Author-approved in 3D | Sentinel_Sprint_R45 |
| Level draw / aim / release | Author-approved in 3D | Sentinel_Rear_Foot_Bow_R27 |
| Upward draw / aim / release | Author-approved in 3D | Sentinel_Direct_Up_Bow_R31 |
| Downward draw / aim / release | Author-approved in 3D | Sentinel_Direct_Down_Bow_R31 |
| Alert idle (bow up) | Author-approved in 3D | Sentinel_Alert_Idle_R38 |
| Relaxed idle (bow down) | Author-approved in 3D | Sentinel_Alert_Idle_R39 |
| Hand-axe swing (primary / alternate carrier blocks) | PROPOSED R51, author review pending | Sentinel_Axe_Chop_R51 |
| Standing rest / settle and return (sit/rest block) | Current Sentinel review pending | art/sentinel/standing_rest_report.json |
| Celebration | Current Sentinel review pending | art/sentinel/celebrate_report.json |
| Ladder climb up | Current Sentinel review pending | art/shared_motions/README.md |
| Ladder climb down (reverse climb) | Current Sentinel review pending | art/shared_motions/README.md |
| Dig moat | Current Sentinel review pending | art/shared_motions/HUMAN_MOTION_HANDOFF.md |
| Fill moat (reverse dig) | Current Sentinel review pending | art/shared_motions/HUMAN_MOTION_HANDOFF.md |
| Arrow death | Current Sentinel review pending | art/sentinel/deaths_report.json |
| Melee death | Current Sentinel review pending | art/sentinel/deaths_report.json |

Seven approved groups remain intact. Nine entries remain for current Sentinel review;
climb/down and dig/fill share motions. Earlier versions exist, but are not current-look approvals.

**Excluded by current author instruction:** axe stab, ladder fall, separate backward death.
R49 hit remains archived: the Archer has no hit/flinch state. R32 ready-to-shoot idle remains optional.
Fire death is shared for everyone and is outside new Sentinel-specific motion work.

The bloodless death may be disease-related, but that attribution is **unconfirmed**.
The existing Pikeman research documents a clean bloodless collapse also used by some melee
and siege causes. Preserve that finding without treating it as a confirmed disease animation.

Default movement uses walk at Crossbowman speed; approved sprint is for the faster-speed add-on.
Approved level shot R27 retains separately approved R29 recurve deformation; up/down are R31.
The carrier sit/rest block has a standing-rest replacement separate from relaxed idle.

After 3D approvals: freeze inputs, map carrier timing/facings/shared slots, render and validate
sprites, then deployment and author in-game acceptance. Carrier data may expose additional
states; it does not override the author's selected animation scope.
