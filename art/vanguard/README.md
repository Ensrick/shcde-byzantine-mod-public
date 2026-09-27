# Vanguard placeholder props and actions

`Vanguard_Actions.blend` starts from `art/outfits/outfit_vanguard.blend` on the uniform-scale body. It contains the teardrop kite shield on the left forearm, three bundled javelins in the shield hand, and a sword with the corrected Hoplite B3 power grip in the right. The throwing javelin transfers from the bundle to the right hand and leaves at phase 20. `attachment_frames_vanguard.json` keeps the two new body sockets local to this item; shared gear manifests remain read only.

**The author's gear (2026-09-27, `gear/NOTES.md`):** the sulitsa (CGTrader "Javelin Medieval" by diolator) with a 31 mm leather grip binding, the "Magpie" sword (Sketchfab, by Tom McGrath), mypPi's "Kite Shield" (Sketchfab, CC BY 4.0) with its leather and wood in team colour, and the metal standard (the helmet polished steel, the lamellar toned down so it does not blow out; both Cycles' and Workbench's values). The downloads stay out of git: the `.blend` keeps Sol's procedural props, and `gear/use_gear.py`, run before a render script, puts all of it on for that run. It also moves the shield-hand spares to a new socket beyond the wrist (`gear/fit_bundle.py`: Sol's ran through the new curved board and the sleeve), rebuilds the throw so it starts from the idle's ready hold with the javelin in hand and returns to it (no draw from the shield hand), and gives the javelin-count kits (`gear/kits.py`: 3, 2 and 1 javelins and the sword at 0, the deaths in all four). Every committed review is rendered that way, with the shield in palette 1, and the in-game atlas renderer (`runtime/preview/tools/unit_vanguard.py`) puts the same gear on.

| Action | CC0 whole-body source | Carrier phases | Timing | Review |
|---|---|---|---|---|
| `Vanguard_Throw` | UAL2 `OverhandThrow` | Skirmisher throw 1–32, release at 20 | 3 updates/phase, 40 fps | `review/throw_sheet.png`, `review/throw_game_timing_40fps.mp4` |
| `Vanguard_Sword_Thrust` | UAL1 `Punch_Cross` | Skirmisher melee A 1–16, hit at 12 | 4 updates/phase, 40 fps | `review/sword_thrust_sheet.png`, `review/sword_thrust_game_timing_40fps.mp4` |
| `Vanguard_Sword_Swing` | UAL2 `Melee_Hook` chest with UAL1 `Punch_Cross` planted step | Skirmisher melee B 17–32, hit at 28 | 4 updates/phase, 40 fps | `review/sword_swing_sheet.png`, `review/sword_swing_game_timing_40fps.mp4` |

All source clips were retargeted in world space through `anim_cookbook.retarget_action`. The layered actions retain moving legs, torso, head, and arms. The sword uses a straight wrist and the grip socket seats the blade in the fist; its point-first hit is eased through the shoulder and elbow. `vanguard_report.json` records body motion and wrist/knuckle checks. The MP4s each play two carrier-timed cycles; the contact sheets show the game camera at facings 1 and 3 plus three-quarter key poses.

Build and review with `art/outfits/run_blender.ps1`, one Blender process at a time:

```powershell
pwsh -File art/outfits/run_blender.ps1 -Blend art/outfits/outfit_vanguard.blend -Script art/vanguard/build_vanguard.py -Tag vanguard_build
pwsh -File art/outfits/run_blender.ps1 -Blend art/vanguard/Vanguard_Actions.blend -Script art/vanguard/render_vanguard.py -Tag vanguard_render
py -3 art/vanguard/compose_vanguard.py
```

These are editable action and prop placeholders. No sprites or team colours are authored here.

## Second-list core states

`Vanguard_Actions.blend` also holds the Skirmisher carrier's two walk kits:

| Kit | Action | Skirmisher slots | Samples |
|---|---|---|---|
| Javelin in right hand, two spares in shield hand | `Vanguard_Walk_Javelin` plus `Vanguard_Walk_Javelin_Javelin_Path` | 0–127 and 0x–127x | 16 primary + 16 halfway poses |
| Sword in right hand, no javelins | `Vanguard_Walk_Sword` | 128–255 and 128x–255x | 16 primary + 16 halfway poses |

The walk uses the existing grounded `Byzantine_Walk_Carry` as a whole-body source. Both feet are locked to the moving ground, and the arms use a smooth closed loop with slight counter-sway. The javelin is held at the right shoulder with the B3 grip and a straight wrist; the shield stays on the forearm. For every block, the eight carrier facings are 0 right-back, 1 right, 2 right-front, 3 front, 4 left-front, 5 left, 6 left-back and 7 back. `walk_report.json` maps odd action frames to primary phases 0–15 and even frames to their `x` in-betweens. The review MP4 holds each primary for two updates and each `x` for one at 40 fps; actual display cadence of `x` frames still needs the carrier's live trace.

Build and review this item from the repository root, one Blender process at a time:

```powershell
pwsh -NoProfile -File art/vanguard/run_blender.ps1 -Script art/vanguard/build_movement.py -Tag walk_build -ScriptArgs walk
pwsh -NoProfile -File art/vanguard/run_blender.ps1 -Script art/vanguard/render_core.py -Tag walk_render -ScriptArgs walk
py -3 art/vanguard/compose_core.py walk
```

The ordinary move order uses the run blocks. `Vanguard_Run_Javelin` and its javelin path fill slots 256–383 plus 256x–383x; `Vanguard_Run_Sword` fills 384–511 plus 384x–511x. Each has 16 primary and 16 halfway poses in all eight facings. The default gait keeps the approved walk's grounded stride but lengthens the leg motion, leans the chest forward seven degrees, adds a restrained pelvis rise, and plays faster. This kept the kite shield carried close and both feet planted in turn. `run_report.json` has the phase map and measurements. The review MP4 uses one update for each primary and one for each `x` pose at 40 fps; the game run cadence needs a live trace.

```powershell
pwsh -NoProfile -File art/vanguard/run_blender.ps1 -Script art/vanguard/build_movement.py -Tag run_build -ScriptArgs run
pwsh -NoProfile -File art/vanguard/run_blender.ps1 -Script art/vanguard/render_core.py -Tag run_render -ScriptArgs run
py -3 art/vanguard/compose_core.py run
```

The carrier has two independent 16-phase standing loops in each kit. `Vanguard_Idle_Javelin` fills slots 984–1239 and `Vanguard_Idle_Sword` fills 1240–1495, with phases 1–16 as loop A (alert and celebration) and 17–32 as loop B (relaxed). Both remain on guard with very subtle whole-body breathing and fixed planted feet. The javelin path stays socketed to the right palm. Each phase lasts five game updates; each loop lasts two seconds at 40 fps. `idle_report.json` records the separate loop seams and foot checks. One review movie plays A and B once for each kit at carrier timing.

```powershell
pwsh -NoProfile -File art/vanguard/run_blender.ps1 -Script art/vanguard/build_idle.py -Tag idle_build
pwsh -NoProfile -File art/vanguard/run_blender.ps1 -Script art/vanguard/render_core.py -Tag idle_render -ScriptArgs idle
py -3 art/vanguard/compose_core.py idle
```

The committed walk, run, idle, throw, sword and death reviews (2026-09-27) were rendered with the author's gear in every kit: each render script run after `gear/use_gear.py` in the same Blender call, the sheets composed by `gear/compose_kits.py` (the commands are in `gear/NOTES.md`).

The three Skirmisher deaths occupy separate 24-phase, eight-facing blocks:

| Cause block | Action | Slots | Shown kit |
|---|---|---|---|
| Arrow, backward collapse | `Vanguard_Death_Arrow` | 1752–1943 | Right-hand javelin, two spares and kite shield |
| Other backward collapse | `Vanguard_Death_Back` | 1944–2135 | Sword and kite shield |
| Forward collapse | `Vanguard_Death_Forward` | 2172–2363 | Sword and kite shield |

The body falls adapt the approved Hoplite B3 death samples on the same uniform rig. Released arms settle nearer the torso, and the fitted Vanguard lamellar is lifted just enough to stay above ground. Root-parented copies of the Vanguard props fall free while the original action props remain untouched. The shield releases at phase 2, shield-hand spares at 3, and the right-hand weapon at 6; each settles over five phases. The arrow death has a 44 mm diameter, 1 m shaft anchored in the chest. A small blood pool appears from phase 22. `deaths_report.json` records the paths, gear clearance and grounding checks. The carrier shows phases 1–23 for three updates each and phase 24 for twelve updates, 81 updates per block; the combined review MP4 is 243 frames at 40 fps.

The carrier has one death image per cause rather than a copy of each death for both kits. The arrow block therefore shows the javelin kit and the two melee blocks show the sword kit; a kill in the other kit can switch equipment at the death state boundary until runtime logic supplies separate death art. That art now exists: with `gear/use_gear.py`, `gear/kits.py` builds the other guard of each death and every kit's falling props, so each cause comes in the 3-, 2- and 1-javelin kits and the sword kit (`review/deaths_<kit>_sheet.png`).

```powershell
pwsh -NoProfile -File art/vanguard/run_blender.ps1 -Script art/vanguard/build_deaths.py -Tag deaths_build
pwsh -NoProfile -File art/vanguard/run_blender.ps1 -Script art/vanguard/render_core.py -Tag deaths_render -ScriptArgs deaths
py -3 art/vanguard/compose_core.py deaths
```
