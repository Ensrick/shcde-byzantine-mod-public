# Shared motions (hoplite-actions)

<!-- HOPLITE_R49_SCOPE_BEGIN -->
## Current ownership and equipment verdict (2026-10-09)

The author limits this chat to the Hoplite. Vanguard and Sentinel have their
own agents. Their R48 demonstrations confirmed motion reuse, but the author
reports that their shields float. **Those equipment fits are not approved.**
Use the approved R47 body/shovel/dirt importer; fit receiving kit in its owner's
chat. Collision-free triangles and a rigid bone mount do not prove a close,
attached-looking fit. The Hoplite model/motion stay unchanged in its R49 closer
side/rear review: `../hoplite/review/back_shield_r49/manifest.json`.

<!-- HOPLITE_R49_SCOPE_END -->

<!-- HOPLITE_R48_APPROVED_DIG_BEGIN -->
## Current approved digging (2026-10-09, R47 approval / R48 equipped sharing)

**Use `banks/dig_r47_approved.json` with `apply_dense_human_dig.py`.** The
author approved the complete 3.2s loaded dig/toss/recovery. Approval is pinned
in `../hoplite/actions/dig_equipped_shared_r48/R47_AUTHOR_APPROVAL.json`.
Historical R47 pending metadata is superseded by this verdict; older R4/R5/R13
entries below are historical/quarantined, not current transfer instructions.
Cheer remains its separate unchanged catalog entry.

The dense importer preserves all65 original body bones/fingers and coordinated
shovel/dirt. It requires matching native rests, hierarchy, inheritance and root
placement; it rejects incompatible rigs rather than re-solving the grips.
Always specify the actual visible deforming rig. Vanguard uses
`Vanguard_R73_Original_Motion_Review_Rig` (66bones including its original helper),
not its hidden70-bone reference. Sentinel uses `Shared_Humanoid_CC0_Rig`.

```powershell
& 'C:/Program Files/Blender Foundation/Blender 4.4/blender.exe' --factory-startup -b RECEIVER.blend -t 2 --python-exit-code 1 -P art/shared_motions/apply_dense_human_dig.py -- --bank art/shared_motions/banks/dig_r47_approved.json --rig ACTUAL_RIG --out NEW_DIR/dig_body_props.blend --report NEW_DIR/transfer.json
```

This command transfers body/shovel/dirt only; fit each receiving unit's own
equipment in that isolated copy. No ground is needed; active weapon may be
hidden according to the unit's digging convention. Do not rewrite the approved
arm path to fit a shield. `../hoplite/actions/dig_equipped_shared_r48/README.md`
and `build_receivers.py` provide completed Vanguard/Sentinel fittings and
per-unit render/mask recipes. Final Vanguard trial2 and Sentinel trial3 pass
769 saved body/prop/mount samples and9 actual kit/body surface samples each;
four-cardinal keys and full three-view/game loops are in their R48 `out/`.
Their equipped appearance and export/install approval remain separate. This
handoff does not modify either receiver chat's authority or deploy the game.
The Hoplite's R48 equipped scene retains its exact approved body/grips/timing,
shows the smooth Chi-Rho shield on the back, removes ground and hides spear.

<!-- HOPLITE_R48_APPROVED_DIG_END -->

## Current digging and cheer handoff (2026-10-03)

Start with [HUMAN_MOTION_HANDOFF.md](HUMAN_MOTION_HANDOFF.md) and
[catalog.json](catalog.json). They identify the exact installed B4 dig, unchanged
B3 cheer, and current R4 dig/fill with lower grips and right wrist/forearm fitting,
awaiting author review. R1's floating shield fit is rejected; R2 arm fitting is
superseded; R3 wrist is author-rejected. R4 preserves the corrected knee, core/legs and R2 back-shield mount.
`banks/` holds reusable body phases, evaluated pose matrices, the original human
rest rig, provenance and separate equipment tracks. `apply_human_phase_bank.py`
has been tested on the Vanguard's current guarded rig in isolated scene copies.

The `sm_dig.py` / `data/dig_sentinel.json` B3 recipes below are **historical**.
They are not the current Hoplite dig authority. Do not use them to rediscover or
replace the current motion. Source phase JSONs, body clips, native playback
tables and unit equipment fitting have separate responsibilities.

Motions built once on the shared body and rendered for each unit in its own kit: the Vanguard on the
Skirmisher carrier and the Sentinel on the Archer carrier (art/NIGHT_SHIFT.md, third task). Sol's
outfits and props are only read: a render opens `art/outfits/outfit_<unit>.blend` without saving it
and copies the props from `art/vanguard/Vanguard_Actions.blend` or `art/sentinel/Sentinel_Actions.blend`.

| File | What |
|---|---|
| `sm_common.py` | Output paths, the units, the kit stowed for climbing and digging, the gear that comes off in a fall, the guide ladder |
| `sm_ladder.py` | Ladder climb (up and down) and the fall off a ladder |
| `sm_dig.py` | Dig and fill moat, recycled from the Hoplite B3 dig |
| `sm_sheet.py` | Review sheet composer (system Python with Pillow) |
| `data/ladder.json` | The climb (12 phases) and the fall (8 phases), shared by both units |
| `data/dig_sentinel.json` | The Sentinel's 16-phase dig (the Vanguard's is the Hoplite B3 dig as saved) |
| `review/<motion>_<unit>_sheet.png`, `review/<motion>_<unit>_game_timing_40fps.mp4` | Review output per motion and unit |

Run from the repository root (Blender 4.4, headless):

```
blender --background -t 2 --factory-startup --python-exit-code 1 art/outfits/outfit_vanguard.blend --python art/shared_motions/sm_ladder.py -- vanguard
py -3 art/shared_motions/sm_sheet.py ladder_vanguard
```

The same with `sentinel`, and with `sm_dig.py` / `dig_<unit>`. Add `build` to rebuild the motion's data,
`quick` for the checks only.

## Ladder climb and fall

- **Carrier:** climbing (state 104) uses slots 888-983 in both carriers, 12 phases x 8 facings, 8 updates a
  phase, one cycle per rung; up plays 1-12, down 12-1. The game draws the ladder and raises the figure
  15 height units a rung, so one cycle climbs one rung (0.30 m here) and phase 12 leads into phase 1 a
  rung higher. The unit faces the ladder, which stands against a wall (CARRIER_ARCHER.md: "a unit that
  climbed facing the wall falls towards the viewer").
- **Fall export:** the fall (state 112) is shown turned by 4 facings. Frames rendered for a climber
  facing f go in facing (f + 4) mod 8's slots: Skirmisher 2364-2427 (each 8-slot group in facing order
  4,5,6,7,0,1,2,3), Archer 984 + 8 x (phase - 1) + (facing + 4) mod 8.
- **Climb:** each limb moves one rung per cycle, the diagonal pairs together (right hand and left foot
  in 2-4, left hand and right foot in 7-9, pushes in 5-6 and 10-12). The balls of the feet stand on the
  rungs and the heel lifts before a foot leaves its rung; the knees bend toward the ladder, a little
  turned out, and the hips stay in close, pulling back only as a knee passes a rung. Hands in the Hoplite
  B3 power grip; each hand's turn on its rung is smoothed round the loop so the elbows do not swing.
- **Fall:** 1-3 off the ladder backwards, blended from climb phase 1 into the Hoplite B3 backward death's
  landing, then that death's settling. The gear on his back comes off in one piece (the shield with what
  is strapped over it; for the Sentinel the quiver too, which would be under him) and lands face up
  beside him. Each unit's render rests phases 4-8 on the ground for its own outfit.
- **Kit:** the Vanguard's kite shield on his back with the three javelins strapped over it and the
  sheathed sword over them, hilt at his left shoulder; for the climb the gear sits 62 mm closer to his
  back than standing, its top turned 2 deg in, since the climb leans his chest in and lifts his arms.
  Since 2026-09-27 these are the author's models (`art/vanguard/gear/NOTES.md`: the sulitsa, the Magpie
  in a scabbard cut to its blade, mypPi's kite shield in team colour without its arm straps, the steel
  helmet; `VANGUARD_GEAR=procedural` renders Sol's props), and the ladder comes in his javelin-count
  kits: `-- vanguard` (three javelins) renders `ladder_vanguard`, `-- vanguard javelin2`, `javelin1` and
  `sword` render `ladder_vanguard_<kit>` with two (the outer ones), one (the middle) and none. His reviews
  render with Workbench's specular highlight on (`sm_common.review_specular`), which is what shows the
  metal there, as the Varangian's do.
  In his look 2 (`vanguard_gear.LOOK`, the default; the lead, 2026-09-27) he wears the war helmet and look
  2's colours, and the sword hangs sheathed from his belt at his left hip (`scabbard.py`, as in his own
  states), not over the gear on his back. In the fall it stays on him: `scabbard.follow` rests it on the
  ground as he lies, and `sm_ladder.BELT_TURN` turns it about its mouth off his coat as he folds (3-7),
  where the hilt met the coat, while `BELT_ARM` lifts his left arm a little off it (3-6), where it came
  down over hilt and scabbard at the landing. The atlas renderer poses these through `sm_ladder.ground_fit`
  and `land_gear` (runtime/preview/tools/unit_shared_motions.py), so it gets them too.
  The Sentinel's round shield rests on its grip boss (the steel cylinder on its back): 50 mm further out
  and 0.10 m to his left of Sol's place, top turned 6 deg out, with the bow flat across it; the quiver
  at his right hip, 50 mm back and 60 mm out from Sol's place, clear of the lifted thigh and the
  shield's rim. No hand axe: Sol's Sentinel shows it only in melee.
- **The Sentinel's gear (2026-09-27, sentinel-bow):** `_stow` hands his stowed kit to
  `art/sentinel/gear/sentinel_gear.dress_stowed`, so the slung bow and its string are the author's recurve bow,
  the quiver holds three of its arrows, and the helmet renders as steel (`art/sentinel/gear/NOTES.md`).
  `SENTINEL_GEAR=procedural` keeps Sol's props.
- The guide ladder in the renders is for review only.
- Sol's `art/sentinel/` already has a Sentinel ladder fall (1f416f0, released bow); the one here is the
  shared fall rendered in the Sentinel's kit.

## Dig and fill moat

- **Vanguard:** the Skirmisher's dig and fill (slots 768-887, 15 phases, delay 3, dig 1-15, fill 15-1,
  the sound at phase 6) use the Pikeman's tables, the ones the Hoplite B3 dig was made for, so its 15
  phases (`art/hoplite/actions/b3/dig.json`) are used as saved, with its shovel and soil. The shovel is
  in place of his javelins and sword, which are not shown (the author on the Hoplite dig: "they just
  appear to have a shovel instead of a weapon"). His kite shield is on his back 0.30 m lower than for
  the ladder (there its top stood out past his head as he bent over) and 30 mm further out than the
  ladder's place, clear of his bent back in every phase.
- **Sentinel:** the Archer's dig (slots 1048-1175, 16 phases, delay 3, dig 1-16, fill 16-1, the sound at
  phase 6 digging and 11 filling; the native frames show 1 stand, 2-10 dig, 11-13 lift, 14-15 throw
  with the clods in 15, 16 back to standing, the bow slung on the back) has one phase more and its own
  timing, so the B3 keys are moved to those phases (`KEY_MAP` in `sm_dig.py`) and the loop is solved
  again with the B3 tools at 16 phases (`data/dig_sentinel.json`). The shovel is in his hands; the bow
  stays slung across the shield on his back as the native frames show; the back gear sits 10 mm
  further out than for the ladder and the quiver at Sol's place with its foot swung 14 deg out about
  its mouth, clear of him bent over. The return from the throw to standing is one phase (15 to 16), the
  largest move of the loop (19.4 game px).
- As in the Hoplite B3 dig, the shaft presses into his left sleeve by the wrist in most phases, and the
  wrists bend up to 43 deg (right, under the shaft) and 24-26 deg (left); both are inherited.

Current Hoplite dig review: `catalog.json` -> `dig_r4` / `banks/dig_r4.json`.
R3 right wrist was rejected by the author; R4 has full close and equipped review,
with author approval pending. Use separate equipment fitting on receiving models.
