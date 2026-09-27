# Fire Siphoner placeholder

`Fire_Siphoner_Actions.blend` starts from the fitted brass-lamellar outfit on the uniform-scale body. The hand siphon is an editable low-poly brass chamber, long tube, flared nozzle, pump crossbar, and offset support rail. It is a schematic prop rather than a reconstruction of a historical mechanism. The right glove uses the corrected B3 power grip; the left glove wraps the side rail. Both hands stay seated on named sockets in `attachment_frames_fire_siphoner.json`, copied into this folder rather than altering the shared gear manifests.

| Action | CC0 body motion | Fire Thrower carrier | Review |
|---|---|---|---|
| `Fire_Siphoner_Rest` | UAL2 `Idle_Lantern_Loop` | Standing rest phases 16–40, slots 655–679, 4 updates per entry | `review/rest_sheet.png`, `review/rest_game_timing_40fps.mp4` |
| `Fire_Siphoner_Aim` | UAL1 `Idle_Loop` with a braced two-hand lift | Ranged phases 1–32, slots 384–639; phase 19 is the stock projectile release beat | `review/aim_sheet.png`, `review/aim_game_timing_40fps.mp4` |
| `Fire_Siphoner_Walk` | The base rig's upright, world-space retargeted walk, with planted feet and a steady two-hand carry | Walk phases 0–15 plus 16 halfway `x` poses, eight facings, slots 0–127 plus `x` | `review/walk_sheet.png`, `review/walk_game_timing_40fps.mp4` |
| `Fire_Siphoner_Alert` | A near-still ready stance with subtle breathing and left/right glances | Alert phases 1–16, slots 640–655, one front-facing block; phase 16 joins rest phase 16 exactly | `review/alert_sheet.png`, `review/alert_game_timing_40fps.mp4` |
| `Fire_Siphoner_Melee` | A two-handed sideways club with the siphon tube, torso windup, body drive, and planted recovery | Melee phases 1–32, slots 128–383 in eight facings; the hit sound is at phase 5, 3 updates per phase (4 when the same block attacks a building) | `review/melee_sheet.png`, `review/melee_game_timing_40fps.mp4` |
| `Fire_Siphoner_Death_Arrow`, `Fire_Siphoner_Death_Back`, `Fire_Siphoner_Death_Forward` | B3-based collapses with close-set arms, a separately falling siphon, blood, and a thick chest arrow in the first block | Three 24-phase, eight-facing blocks at slots 680–871, 872–1063, and 1064–1255; phases 1–23 advance at 3 updates each, phase 24 holds 180 updates | `review/deaths_sheet.png`, `review/deaths_game_timing_40fps.mp4` |

**Metal look (the author, 2026-09-27: every helmet looks metallic, brass keeping its colour).** `fs_look.py`, at
render time (the .blend is not edited): `metal_look()` makes the helmet polished brass (metallic 0.9, roughness
0.3) and the coat's plates and shoulder guards softer brass (0.6, 0.45, as Sol's lamellar is on every unit so it
cannot blow out into white blocks at the game scale), their colours kept, and `review_render(scene)` renders the
reviews as the in-game sprites are, Cycles with the sprite rig of `art/hoplite/sprites/` (Workbench shows no metal
as metal). `render_fire_siphoner.py`, `render_core.py` and `render_deaths.py` call both; an in-game atlas built
from this .blend calls `metal_look()` after opening it. Before and after, with the clipped pixels counted in the
8 facings: `review/helmet_look.png` (`look_helmet.py`, then `py -3 art/fire_siphoner/compose_look.py`).

The clips were retargeted in world space through `anim_cookbook.retarget_action`, then layered over the upright outfit stance. Both action loops move the body and keep the feet planted. The aim review MP4 uses the carrier's 7-update prepare, 2-update aiming, and 3-update recovery holds, including the long phase-32 hold. `review/hand_grip_sheet.png` checks the new two-hand grip. `fire_siphoner_report.json` records per-phase body, wrist, knuckle, and socket measurements.

The aim revision levels the nozzle at the phase-19 release beat: its measured elevation is +4.48 degrees, the tip is 1.125 m above the ground, and the foot spread opens from 0.212 m to 0.397 m. The pelvis moves slightly forward and down as the feet brace apart. The grip remains planted on both sockets; the aim loop moves 16 body bones and has a 1.91-degree closing seam.

Stock Fire Thrower logic launches one projectile at phase 19; the requested visual pose does not add a flame spray or change that logic. No team colours or sprites are authored here.

Build and review from the repository root, with one Blender process at a time:

```powershell
pwsh -File art/outfits/run_blender.ps1 -Blend art/outfits/outfit_fire_siphoner.blend -Script art/fire_siphoner/build_fire_siphoner.py -Tag fire_build
pwsh -File art/outfits/run_blender.ps1 -Blend art/fire_siphoner/Fire_Siphoner_Actions.blend -Script art/fire_siphoner/render_fire_siphoner.py -Tag fire_render
py -3 art/fire_siphoner/compose_fire_siphoner.py
```

To render only the corrected aim review, pass `-ScriptArgs '--aim-only'` to the render command before running the composer.

The core states append to this blend rather than rebuilding the approved rest and aim. From the repository root:

```powershell
pwsh -NoProfile -File art/fire_siphoner/run_blender.ps1 -Script art/fire_siphoner/build_walk.py -Tag fire_walk_build
pwsh -NoProfile -File art/fire_siphoner/run_blender.ps1 -Script art/fire_siphoner/render_core.py -Tag fire_walk_render -ScriptArgs walk
py -3 art/fire_siphoner/compose_core.py walk
```

The alert action is appended by `build_alert.py`; render and compose it with `-ScriptArgs alert` and `compose_core.py alert`. Its movie follows both parity-specific Fire Thrower alert tables, 288 and 124 updates at 40 fps.

The melee action is appended by `build_melee.py`; render and compose it with `-ScriptArgs melee` and `compose_core.py melee`. The two-pass movie follows the melee table at 3 updates per phase. The carrier also uses this action to strike buildings at 4 updates per phase.

The three deaths are appended by `build_deaths.py`, then reviewed with `render_deaths.py` and `compose_deaths.py`. The copied siphon follows the held grip through phase 4, falls to the ground by phase 12, and replaces the held prop for these review renders. The arrow is drawn at the Hoplite B2 size the author prefers, 14 mm thick with 0.58 m showing
(`fs_look.b2_arrow`, which `render_deaths.py` and an in-game atlas call; the arrow built into the .blend is 1 m
long and 44 mm thick). The one death MP4 plays all three exact 249-update carrier blocks at 40 fps.
