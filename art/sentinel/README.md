# Sentinel action placeholder

**Handed to Codex (2026-10-07):** [Codex hand-off](CODEX_HANDOFF_2026-10-07.md). Basically done:
all approved in 3D except dig / fill, which waits on the shared Hoplite dig; export waits for the dig.
Earlier: [Claude handoff](HANDOFF_TO_CLAUDE_2026-10-05.md) (2026-10-05).

**Current action approvals and remaining work:** [ANIMATION_CHECKLIST.md](ANIMATION_CHECKLIST.md),
reconciled 2026-10-05 from the measured Archer list and author receipts. The
placeholder implementation below is historical. Next required review: axe swing.
The author excludes stab and ladder fall; deaths are melee and arrow, fire shared.
The out-of-scope R49 hit reaction is archived.

`Sentinel_Actions.blend` starts from `art/outfits/outfit_sentinel.blend`, retaining
the Hoplite appearance. The new editable props are a bow and string, a thick
review arrow, a right-hip quiver, a small round shield in back and forearm
placements, and a beaked hand axe. `attachment_frames_sentinel.json` names the
new local sockets. The B3 finger grip is copied into `grip/`; shared sources
remain untouched.

The body motion comes from CC0 Quaternius UAL1/UAL2 actions, retargeted with
`anim_cookbook.retarget_action` and layered onto the uniform-scale rig. The bow
draw adds authored arm targets and a string shape key. The Archer carrier
requests a draw of eight phases (slots 256–319), one level aim phase
(320–327), and eight release phases (384–447). The review plays its exact
table entries at three 40 Hz updates each. The game arrow leaves on release
phase 6 (action phase 15); the held arrow disappears then. The source game
projectile supplies the arrow in flight.

The melee action fills phases 1–12 (slots 792–887). The carrier uses phases
1–6 for the point-first axe stab and phases 1, 10–12 for the alternate swing,
with sounds at phases 5 and 11. Both reviews repeat their carrier tables at
four updates per entry. The shield is on the back for shooting and in the left
forearm for melee. Bow and axe visibility follows the action loadout in
`render_sentinel.py`.

Review files: `review/shoot_sheet.png` and `shoot_game_timing_40fps.mp4`,
`melee_stab_sheet.png` and `melee_stab_game_timing_40fps.mp4`, and
`melee_swing_sheet.png` and `melee_swing_game_timing_40fps.mp4`. Each sheet
has game facings 1 and 3 at 57.37 px/m and a three-quarter view.
`hand_grip_sheet.png` checks the new bow and arrow grips. Technical measures
and carrier mapping are in `sentinel_report.json`.

Scope choice: only the level shot is authored tonight. Archer up/down aim and
release slots need pitched variants in a later pass. The carrier has no gear
change transition between ranged and melee states, so the bow/shield loadout
change will be abrupt unless runtime blending is added. This is action art,
not sprite output; the game was not launched.

Fifth-list carry correction: `Sentinel_Walk` and `Sentinel_Run` use the separate
`Sentinel_Bow_Low_Carry` and `Sentinel_Bowstring_Low_Carry` objects. The left
hand holds their centre at hip height, with the bow upright beside the leg and
a small cyclic arm swing. The older carry pair remains for the idle and death
states. `render_core.py` selects the low pair for walk and run; its sheets and
movies in `review/` replace the fourth-list walk and run reviews.

The author's gear (2026-09-27): every render script here, `b3/build_shot.py`
and the shared dig, ladder and fall dress the Sentinel at render time with the
author's recurve bow and arrows, iedalton's hand axe and a steel helmet
(`gear/sentinel_gear.py`; `gear/NOTES.md`). The bows Sol held on the older B2
palm socket are turned onto the B3 fist there. `Sentinel_Actions.blend` itself
is unchanged, and `SENTINEL_GEAR=procedural` renders Sol's props.
