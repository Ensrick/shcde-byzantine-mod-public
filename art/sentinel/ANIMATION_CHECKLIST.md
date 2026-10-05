# Sentinel animation checklist

Reconciled 2026-10-05 against [the measured Archer carrier](../hoplite/CARRIER_ARCHER.md),
[the Sentinel guidance](../ANIMATION_PLAYBOOK.md#63-sentinel-runs-on-the-archer),
and the author receipts in [CURRENT_REVIEW.json](CURRENT_REVIEW.json).

**Next required review: hand-axe stab, then hand-axe swing.**

Seven animation groups are approved in 3D. Twelve remaining entries have earlier drafts;
they need review with the current Sentinel and his equipment. Climb/down and dig/fill
share motions, so these entries are not twelve independent new clips.

| Animation | Current status | Approved version or earlier evidence |
|---|---|---|
| Walk | Author-approved in 3D | [Sentinel_Walk_R48](review/walk_free_swing_r48/) |
| Sprint (future faster-speed variant) | Author-approved in 3D | [Sentinel_Sprint_R45](review/sprint_smooth_swing_r45/) |
| Level draw / aim / release | Author-approved in 3D | [Sentinel_Rear_Foot_Bow_R27](review/rear_foot_r27/) |
| Upward draw / aim / release | Author-approved in 3D | [Sentinel_Direct_Up_Bow_R31](review/direct_up_r31/) |
| Downward draw / aim / release | Author-approved in 3D | [Sentinel_Direct_Down_Bow_R31](review/direct_down_r31/) |
| Alert idle (bow up) | Author-approved in 3D | [Sentinel_Alert_Idle_R38](review/alert_side_carry_r38/) |
| Relaxed idle (bow down) | Author-approved in 3D | [Sentinel_Alert_Idle_R39](review/alert_elbow_open_r39/) |
| Hand-axe stab / primary melee (also building attack) | Current Sentinel review pending | [Earlier draft](../sentinel/melee_b3_report.json) |
| Hand-axe swing / alternate melee | Current Sentinel review pending | [Earlier draft](../sentinel/melee_b3_report.json) |
| Standing rest / settle and return (sit/rest block) | Current Sentinel review pending | [Earlier draft](../sentinel/standing_rest_report.json) |
| Celebration | Current Sentinel review pending | [Earlier draft](../sentinel/celebrate_report.json) |
| Ladder climb up | Current Sentinel review pending | [Earlier draft](../shared_motions/README.md) |
| Ladder climb down (reverse climb) | Current Sentinel review pending | [Earlier draft](../shared_motions/README.md) |
| Ladder fall | Current Sentinel review pending | [Earlier draft](../shared_motions/README.md) |
| Dig moat | Current Sentinel review pending | [Earlier draft](../shared_motions/HUMAN_MOTION_HANDOFF.md) |
| Fill moat (reverse dig) | Current Sentinel review pending | [Earlier draft](../shared_motions/HUMAN_MOTION_HANDOFF.md) |
| Arrow death | Current Sentinel review pending | [Earlier draft](../sentinel/deaths_report.json) |
| Forward death | Current Sentinel review pending | [Earlier draft](../sentinel/deaths_report.json) |
| Backward death | Current Sentinel review pending | [Earlier draft](../sentinel/deaths_report.json) |

Level shooting retains the approved R27 motion with the separately approved R29
recurve deformation; direct up/down shooting retains R31. R38 and R39 retain
the author-assigned alert and relaxed roles. Default speed is Crossbowman speed;
walk is used normally, and sprint is prepared for the future faster-speed add-on.

The sit/rest carrier block has an existing **standing-rest** replacement. This is
separate from the approved relaxed idle. Existing Hoplite/shared-motion approvals
remain valid; they do not establish fit for the current Sentinel loadout.

**Excluded:** R49 hit reaction. The Archer has no hit/flinch state. It is archived
as out of scope, with [the correction receipt](review/scope_correction_2026_10_05/disposition.json).
R32 ready-to-shoot idle remains optional and is outside the required queue.

After all required 3D reviews: freeze inputs, resolve carrier timing/facings and
shared slots, render/validate sprites, then deployment and in-game acceptance.
Earlier art installations are historical receipts; they do not mark the new
current-look actions rendered, installed, or accepted in game.
