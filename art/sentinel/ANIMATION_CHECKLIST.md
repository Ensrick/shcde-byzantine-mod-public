# Sentinel animation checklist

**2026-10-07 playback correction:** the author rejected R67 melee as choppy,
sparse and apparently repeating vertical chops. R67 / 0.1.48 remains installed;
its earlier source-motion approvals do not approve that native playback.
[R68](game_ready_r68/README.md) is a dense 64-frame overhead / 88-frame horizontal
candidate at 40 fps, with complete recovery and a compiled-selector review trace.
Playback review is pending; no replacement installation has occurred. New
release checks reject reversed/sparse/accelerated actions and require explicit
playback approval plus full eight-facing/seven-pattern coverage.

**Current installation:** R67 / 0.1.48 is installed: 15% smaller across all
seven shield banks, WALK at live Crossbowman pace, six forward entries for the
second axe attack, and axe kill cues. The approved R51/R53 source motions and
R65 colours are retained. All 404 production checks passed; current native
melee timing and live movement still need author review.
[Receipt](game_ready_r67/install_receipt.json). Dig/fill remains the visible placeholder.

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
| Hand-axe swing (primary / alternate carrier blocks) | R69 vertical replacement pending review; R53 horizontal approved in 3D | Sentinel_Varangian_R4_Overhead_R69, Sentinel_Axe_Sweep_R53 |
| Rest (sit/rest block 704-718) | Reuses approved R39 relaxed idle (author 2026-10-05) | Sentinel_Alert_Idle_R39 |
| Celebration | Author-approved in 3D | celebrate R54 (fit2) |
| Ladder climb up | Author-approved in 3D | ladder R56 (Hoplite method, bow in hand, 30 deg lean) |
| Ladder climb down | Not required (author: "They only go up") | - |
| Dig moat | R79 body/shield approved; R81 axe preview pending; R80 installed attachment failure | review/dig_belt_axe_r81/README.md |
| Fill moat (reverse dig) | R81 axe correction also applies to reverse; approval/export pending | review/dig_belt_axe_r81/README.md |
| Arrow death | Author-approved in 3D | deaths R57 (bow in hand, Hoplite R2) |
| Melee death | Author-approved in 3D | deaths R57 (axe and shield in hand, Hoplite R4) |

All selected motions except the R69 vertical replacement and final dig/fill are author-approved in 3D.
R67 retains those approved sources; native playback review and live-game acceptance remain separate.

**Excluded by current author instruction:** axe stab, ladder fall, separate backward death.

**Disease death (author, 2026-10-06):** every unit needs a disease death, the melee death without the blood splatter; no unit needs a ladder fall (DESIGN.md).
R49 hit remains archived: the Archer has no hit/flinch state. R32 ready-to-shoot idle remains optional.
Fire death is shared for everyone and is outside new Sentinel-specific motion work.

The bloodless death may be disease-related, but that attribution is **unconfirmed**.
The existing Pikeman research documents a clean bloodless collapse also used by some melee
and siege causes. Preserve that finding without treating it as a confirmed disease animation.

R67 enforces walking at the live Crossbowman base; the approved sprint source is reserved for a separately authorized faster-speed add-on.
Approved level shot R27 retains separately approved R29 recurve deformation; up/down are R31.
The carrier sit/rest block reuses the approved R39 relaxed idle; no separate rest motion (author 2026-10-05).

After 3D approvals: freeze inputs, map carrier timing/facings/shared slots, render and validate
sprites, then deployment and author in-game acceptance. Carrier data may expose additional
states; it does not override the author's selected animation scope.

Current vertical replacement (2026-10-07): the author selected the updated Varangian R4 overhead. R69 transfers that complete 1.6-second action to Sentinel with 64 native frames at 40 Hz. Sentinel transfer/playback approval is pending. Original R51 approval remains historical; R53 horizontal is retained. R68 source freeze and both guard transitions must be refreshed before release. No new installation. See review/axe_varangian_r69/README.md.

2026-10-07: author approved R69 vertical ("Much better, next?") and requested in-game review. R70 full eight-facing/seven-pattern dense melee export is in progress; live/paired acceptance remains pending.

R70 / 0.1.50 installed from 24c26a2c for requested in-game review. Complete dense axe pair, seven shields/eight facings; retained walking/85% scale/stats/axe kill cues. Live acceptance pending; actual shared dig transfer remains open. See game_ready_r70/install_receipt.json and INCIDENT.md.


2026-10-07 R73: author live firing snap/front-only idle reported on actual 0.1.53/R70. Previous R27/R31/R38/R39 source approvals retained. Complete current-look level recovery and all-eight-direction idle bank preview await author verdict; no new installation. See review/shooting_recovery_r73/README.md.


2026-10-07 R74: R73 preview rejected for idle speed and sweeping return. R74 complete relaxed-entry level shot and eight-direction idle at original eight-second source pace pending author verdict. Historical R27/R31/R38/R39 approvals retained; no corrected integration installed.


2026-10-07 R75: R74 recovery rejected because the left foot lagged the turning hips. R75 complete level shot couples left-foot lift/placement/turn with pelvis after rear landing, pending author and uninstalled. R74 calm eight-second directional idle remains separate; historical source approvals retained.


2026-10-08 R76: author requests successive shots from existing archery pose, superseding per-shot relaxed recovery. Complete level two-shot chain in four views pending author, uninstalled. Historical R27/R31 approvals retained; native combat-ready lifecycle/other heights and corrected in-game acceptance remain open.


2026-10-08 R76 level chain approved, export/install authorized. R77 full production export/native lifecycle is underway; historical action approvals retained and live acceptance pending.


2026-10-08 R76 level chain approved, export/install authorized. R77 full production export/native lifecycle is underway; historical action approvals retained and live acceptance pending.

2026-10-08 R77 installed for review in 0.1.57: all three shooting heights/seven shield banks/eight directions, ready inter-shot hold and original eight-second directional idle, plus approved R72 accelerated melee. Exact-version author acceptance pending; shared dig/fill remains placeholder.
2026-10-09 R79 Sentinel dig equipment PROPOSED: hide bow/string and seat original round shield on actual back; approved R47 complete3.2s body/fingers/shovel/dirt unchanged at769 reopened times. 97 equipped surface samples zero shield crossings; old mount fails/new passes actual back-contact regression. Full native side/rear/game loop awaits author appearance verdict; reverse fill, other shield variants/eight facings and sprites remain open. Installed stationary placeholder unchanged. See review/dig_back_shield_r79/README.md.
2026-10-10 R79 complete equipped digging AUTHOR-APPROVED: "Excellent. Now I think it's ready for the game". Frozen source and approval in game_ready_r80/approval.json. R80 full seven-paint/eight-facing native dense dig/reverse fill export and guarded installation underway; in-game verdict remains pending.
2026-10-10 R80 dig/fill INSTALLED for author game review in Units0.1.60.3. R79 source/equipment approval retained;64 native poses, seven paints/eight directions, hidden bow and seated shield; fill reverses the same complete action. All old actions/85% scale/crossbow walking/stats/audio policy retained. Installed scope/routing andwhole26-assembly ABI PASS; actual moat work/playback and author verdict pending. See game_ready_r80/install_receipt.json.
2026-10-10 R81 OPEN: author reports installed R80 dig belt axe detached. Preserve R79 body/shield approval, reopen equipped dig/fill attachment acceptance. Frozen baseline is static-turntable axe; candidate and complete review pending. See review/dig_belt_axe_r81/INCIDENT.md.
