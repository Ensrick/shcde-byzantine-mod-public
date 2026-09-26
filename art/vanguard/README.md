# Vanguard placeholder props and actions

`Vanguard_Actions.blend` starts from `art/outfits/outfit_vanguard.blend` on the uniform-scale body. It contains the teardrop kite shield on the left forearm, three bundled javelins in the shield hand, and a sword with the corrected Hoplite B3 power grip in the right. The throwing javelin transfers from the bundle to the right hand and leaves at phase 20. `attachment_frames_vanguard.json` keeps the two new body sockets local to this item; shared gear manifests remain read only.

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
