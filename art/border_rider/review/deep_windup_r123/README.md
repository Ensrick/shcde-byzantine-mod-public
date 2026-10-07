# Border Rider R123: deeper medium thrust

> REJECTED AND WITHDRAWN (2026-10-07): the author instructed undo and reread. Pre-R123 attacks are the current baseline; this folder is history only, excluded from export. See rejection.json. Generation-time notes below do not represent current approval.

**PROPOSED; complete action ready for author review. No sprites or installation.**

[Three-angle complete playback](windup_r123_bow_cased.mp4), 75 native frames at 30 fps, repeated three times. Weapon-side and rear-right cameras include the whole spear; the third view uses the sprite camera. [Weapon-side phases](windup_r123_right_weapon_side_cycle.jpg), [rear-right phases](windup_r123_rear_right_cycle.jpg) and [sprite-camera phases](windup_r123_game_cycle.jpg) span preparation, aiming, thrust, hold and complete recovery. Native scene geometry, no AI repainting or pose interpolation.

The right hand draws 14.7 cm farther back than R120, about 28 cm behind the waist at deepest preparation. Stroke increases from 65.4 to 80.1 cm. Shoulders turn back, the spear aligns before delivery, then the body drives it forward. Full action is 2.5 seconds, previously 2 seconds. Game attack cadence remains a separate integration decision.

## Source and protection

Current correction uses the complete protected R46 source scene and its Quaternius CC0 UAL1 Punch_Cross torso/recovery adaptation. This is a limited motion prior, not mounted cavalry mocap or anatomical ground truth. R120 provides the matched previous-medium measurements. Original cupped fist, model data, textures, arm guards, seat, legs and stationary horse are preserved. Native source body preparation is held through alignment so its forward drive starts with the delivery. No detached joints or stretched arm translations are introduced. The preparation shaft yaw is allowed to follow the shoulders; the actual delivery retains the original straightness threshold.

Fresh saved-file audit: 121 half-frame poses, 50 source mesh datasets and 65 used material networks preserved; 3,782 protected local-bone comparisons exact. Original fist error below 0.7 micrometres, palm/haft mount error below 0.2 micrometres. Maximum native arm speed 454.2 deg/s, unchanged fixture ceiling 700; this is a regression guard, not universal human ROM or a visual smoothness guarantee. Straight-delivery hand/tip deviation 3.83/3.77 cm against unchanged 7.5/8.5 cm thresholds.

Current Sentinel round shield and approved R122 saddle-mounted Mameluke case are included. Adding the case preserves 21 equipped display surfaces exactly through 76 samples. New case/bow/string have zero sampled surface crossings with visible equipment/body/cape. The original bow in hand is hidden only in this spear action.

Fresh cloth: 90 settling frames plus six 75-frame cycles, 541 raw poses. Existing R121 local input fit 7.91 cm (13 cm allowance), neckline 3.47 cm (5 cm allowance). Cycle 4 selected; explicit 3D adjacent-cycle loop fit 6.42 cm, seam/pins zero. Raw last-cycle armor contacts peak at 102 triangle pairs; fitted loop at 84. Armor contacts remain disclosed, while arm, horse, spear, quiver and shield samples are clear. Raw physics preserved. All cloth collider/material settings remain unchanged, wind/noise off.

## Reproduce headlessly

From repository root; scripts below are in art/border_rider/candidates/shared_mount/ unless otherwise noted. Blender 4.4 and private existing source scenes must be available. Use art/varangian/gear/run_blender.ps1; no desktop/game control.

1. Open review/body_jab_r46/_work/Border_Rider_Body_Second_Jab_R46.blend with build_deep_windup_r123.py --checks-only. Its frozen source hash is in build_receipt.json. Immutable output refuses an existing final scene.
2. Run verify_deep_windup_r123.py from a fresh Blender session. Mount the approved round shield with shield_swap_r117.py into a separate _Round_Shield.blend.
3. Run run_high_cape_r121.ps1 -Shot windup_shot -Folder cape_windup_r123 -Baked <new round shield scene> -SpearInHand -FitLimit 0.13. Existing host scratch/junction setup must be available. Pipeline captures, bakes, selects a loop, renders and independently reopens audits.
4. Run case_windup_r123.py with the private frozen Mameluke R40 donor path as script argument. It calls the unchanged R122 case recipe, verifies actual horse source phase and preserves the entire new motion/cloth. Donor hash is recorded; raw commercial bow stays private/ignored.
5. Run check_windup_case_r123.py with windup_r123. Run render_windup_r123.py with windup_r123,full, then compose_windup_r123.py with bundled Python/Pillow/imageio-ffmpeg. Wider final views are under _work/views_wide; earlier cropped inspection pixels remain _work/views.
6. Run compact_windup_r123.py last. It keeps complete motion proof hash-linked under ignored _work, normalizes own metadata paths and updates dependent receipt hashes; no scene/cache/pixels change.

Two rejected intermediate fits and their diagnostics remain ignored: original short timing exceeded the unchanged speed ceiling; first retimed mapping drove the donor body too early and failed straight delivery. The corrected mapping separates preparation/alignment/drive and seeds each full-chain solve from its prior frame. See changes.md and manifest.json.

## Next

Author review of this medium motion, then carry the approved deeper preparation into low R117, downward R118 and high R121, adapting target height within the original bounds. Other banks/source files remain untouched. Native melee pairing, hit phases, final equipped assembly, export and game QA are still pending. Bow-case death drop remains unreviewed separately.
