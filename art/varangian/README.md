# Varangian loadout attacks

`Varangian_Actions.blend` starts from `art/outfits/outfit_varangian.blend`:
fitted placeholder lamellar, helmet, and mail skirt remain. It adds a long
Danish axe and large round shield on the back, a sword with the shield held,
and a one-handed axe with the shield held. Named local frames are in
`attachment_frames_varangian.json`; the corrected B3 finger grip is copied in
`grip/`.

The three editable 12-phase actions are `Varangian_Danish_Axe_Chop`,
`Varangian_Sword_Shield_Thrust`, and `Varangian_One_Hand_Axe_Swing`. CC0
Quaternius `TreeChopping_Loop`, `OverhandThrow`, `Punch_Cross`, and `Melee_Hook`
were retargeted in world space with `anim_cookbook.retarget_action` and layered
onto the uniform-scale body. Each action has a phase-7 contact and a phase-12
return to guard. The Danish axe has a named second-hand grip 12 cm above the
right hand; this short spacing keeps both gloves on the haft through the chop.

The stock Swordsman carrier alternates only two melee blocks: slots 224–319
(15 table entries) and 320–415 (14 entries), each with 12 phases and three
40 Hz updates per entry. Its hit sound reaches phase 7 in both blocks. Each
Varangian loadout action can fill **both** carrier blocks for that permanent
loadout. The carrier cannot select among three equipment sets on its own;
per-unit loadout choice needs separate atlas or runtime selection. The review
videos show both native attack tables in sequence, twice, with stable gear.

Review files: `review/danish_axe_sheet.png` and
`danish_axe_game_timing_40fps.mp4`, `sword_shield_sheet.png` and
`sword_shield_game_timing_40fps.mp4`, and `one_hand_axe_sheet.png` and
`one_hand_axe_game_timing_40fps.mp4`. Each sheet shows game facings 1 and 3
at 57.37 px/m and a three-quarter view. `hand_grip_sheet.png` checks the new
two-hand axe grip. Technical measures are in `varangian_report.json`.

These are action placeholders for review. No sprites, team colour, or game
launch are part of this item.

## Downloaded gear (2026-09-27)

All the Varangian's gear now comes from downloaded models, prepared and checked in `gear/`
(provenance, licences and numbers in [`gear/NOTES.md`](gear/NOTES.md), credits in `CREDITS.md` at the
repository root):
- the one-handed axe is Sketchfab "axe" by Cyril43, CC BY 4.0;
- the Danish axe is Sketchfab "Axe" by Taylor, CC BY 4.0;
- the sword is CGTrader "High Quality Viking Sword", its licence and designer not yet confirmed;
- the round shield is CGTrader "Viking Shield" by IChikiBrikiI.

`Varangian_Core.blend` keeps the procedural props; the core scripts swap the models in when they render,
and strip them before any save.
- Every state of every loadout was re-rendered with them on 2026-09-27: walk, idle, celebrate, both melee
  blocks and the three deaths. The old gear stands beside the new in `review/*_gear_old_new_sheet.png`.
- The helmet and all the mail render as polished steel (metallic 0.9, roughness 0.3), set at render time for the
  reviews and the atlases alike; `review/helmet_steel_sheet.png` shows the helmet before and after. The reviews'
  Workbench has its specular highlight on, and every other material shows its own Cycles look.
- Sol's lamellar plates and shoulder guards are toned down at render time (metallic 0.6, roughness 0.5, half
  their colour in Cycles), so they no longer blow out into white blocks at game scale.
- The Danish loadout's back shield and axe fall along new paths in the deaths, and in the celebrate the shield
  swings out a degree over the arch, so they cross neither the body nor the arms
  (`varangian_deaths.DANISH_DROP`, `varangian_celebrate.clear_back_shield`, gear/NOTES.md).
- The armour (author, 2026-09-27): nordwar's "Viking lamellar armor" (Sketchfab, CC BY 4.0) without its helmet,
  and mayconcorreia67's "Medieval Helmet" (CGTrader, No AI), are fitted to him on all three loadouts
  (`gear/prepare_armour.py`, `gear/prepare_helmet.py`, `gear/armour.py`). He wears them over his own body: the
  helmet sits on his head, and his face, neck and hands show where they leave gaps. The Danish axe's grips are
  raised and its guard held like a polearm (`b3/var_danish_grips.py`, built in scratch). Both are shown in
  `review/armour_review_sheet.png`, which awaits the author's OK before any re-render wears them.
- For that re-render (gear/NOTES.md, "The re-render's inputs"): the atlas renderer wears the armour and helmet
  (`unit_varangian.ARMOUR`, the helmet's mail aventail on or off); the Danish grips live in the B3 builder; and the
  overhead blows' loaded poses hold the weapon with his right elbow out to his side, so his arms stay clear of
  his face in the armour's sleeves (`review/arm_clearance_sheet.png`, before and after).
- The in-game atlas renderer (`runtime/preview/tools/unit_varangian.py`, `Posing`) puts them on with
  `gear/gear_models.py`'s `wear_core_kit()`, and each rendered block's `frames.json` lists the prepared files it shows.

## Swordsman core states

`Varangian_Core.blend` and `data/walk.json` add the Swordsman walk for each
permanent loadout. The new gear meshes and phase-1 guard frames come from the
committed B3 attack data in `b3/data/`; in particular, the Danish axe is 1.38 m
long with the fists 0.23 m apart, and its 0.86 m shield rides on the back.
The sword and one-handed axe use their B3 forms with a 0.80 m held shield.
Walk actions have 16 phases, 16 halfway poses, eight facings and locked feet.
Each loadout has one `review/walk_<loadout>_sheet.png` and one
`review/walk_<loadout>_game_timing_40fps.mp4` at the carrier's inferred pace.

`data/idle.json` and the three `Varangian_Core_Idle_*` actions fill the
Swordsman's 24-phase, four-facing-pair idle block (slots 128-223). Each begins
and ends in its B3 attack guard, with a 3 mm body lift, less than a degree of
thorax breath and planted feet. The `review/idle_<loadout>_*` movies follow the
carrier's full table-0 sequence at 40 Hz, including its long holds.

`data/celebrate.json` and the three `Varangian_Core_Celebrate_*` actions fill
slots 448-511 with 16 phases in four facing pairs. The two-handed Danish axe,
sword, or one-handed axe rises from its B3 guard for a whole-body cheer, holds
briefly overhead, and returns to guard. The held shields stay forward, and the
Danish shield stays on the back. The phase-major slot mapping is
`448 + 4 * (phase - 1) + facing_pair`. Each
`review/celebrate_<loadout>_sheet.png` shows game facings 1 and 3 and a
three-quarter view; the matching `*_game_timing_40fps.mp4` plays two native
80-update cycles at 40 Hz. The carrier mapping and timing are inferred offline.

`data/deaths.json` adds all three Swordsman death blocks for each loadout:
A (slots 512-703), C (704-895), and arrow B (896-1087), each with 24 phases
and eight facings. A and B fall backward; C topples forward with the arms
kept close. The B3 weapon and shield meshes release and settle separately;
the Danish shield falls from the back. Arrow B has a 1 m shaft with a 44 mm
diameter. `review/deaths_<loadout>_sheet.png` combines key phases for all
three blocks at game facings 1 and 3 plus a three-quarter view. Its matching
`*_game_timing_40fps.mp4` runs all three carrier death sequences at 40 Hz,
including the long corpse holds. The cause mapping and timing were inferred
from static carrier analysis, without a game launch.
