# Border Rider — all-side attack and bow review, R48

Author request: “Can I see the attack animations and bow animations from all sides?”
This is a camera/composition review. No model, animation, material, sprite or
installed-game changes. The complete horse remains in frame.

## Eight-side overviews

| Action | Animated overview | Timing |
| --- | --- | --- |
| Latest low spear thrust, R47 | [All eight sides](low_thrust_all_sides.gif) | 2 seconds |
| Earlier upper spear cycle, R40 | [All eight sides](earlier_spear_cycle_all_sides.gif) | Original two-strike cycle, 1.8 seconds |
| Bow while stationary, R38 | [All eight sides](bow_standing_all_sides.gif) | Two 1.95-second shots |
| Bow while riding, R38 | [All eight sides](bow_moving_all_sides.gif) | Two 1.95-second shots, independent horse clock |

Each overview proceeds clockwise: front, front right, right, rear right, rear,
rear left, left, front left. The smaller overview is for comparison; open an
individual view below to see the original render resolution.

## Individual views

| View | Latest low thrust | Earlier spear cycle | Bow standing | Bow riding |
| --- | --- | --- | --- | --- |
| Front | [Open](low_thrust_side4.gif) | [Open](earlier_spear_cycle_side4.gif) | [Open](bow_standing_side4.gif) | [Open](bow_moving_side4.gif) |
| Front right | [Open](low_thrust_side3.gif) | [Open](earlier_spear_cycle_side3.gif) | [Open](bow_standing_side3.gif) | [Open](bow_moving_side3.gif) |
| Right | [Open](low_thrust_side2.gif) | [Open](earlier_spear_cycle_side2.gif) | [Open](bow_standing_side2.gif) | [Open](bow_moving_side2.gif) |
| Rear right | [Open](low_thrust_side1.gif) | [Open](earlier_spear_cycle_side1.gif) | [Open](bow_standing_side1.gif) | [Open](bow_moving_side1.gif) |
| Rear | [Open](low_thrust_side8.gif) | [Open](earlier_spear_cycle_side8.gif) | [Open](bow_standing_side8.gif) | [Open](bow_moving_side8.gif) |
| Rear left | [Open](low_thrust_side7.gif) | [Open](earlier_spear_cycle_side7.gif) | [Open](bow_standing_side7.gif) | [Open](bow_moving_side7.gif) |
| Left | [Open](low_thrust_side6.gif) | [Open](earlier_spear_cycle_side6.gif) | [Open](bow_standing_side6.gif) | [Open](bow_moving_side6.gif) |
| Front left | [Open](low_thrust_side5.gif) | [Open](earlier_spear_cycle_side5.gif) | [Open](bow_standing_side5.gif) | [Open](bow_moving_side5.gif) |

The bow views above have horse heading and shot direction aligned. To review the
rider turning independently of the horse, use the existing R38 previews below.
Each link shows eight aim directions for one horse heading. The underlying R38
notes distinguish attachment checks from unresolved bow and shield fitting.

| Horse heading | Standing: eight aims | Riding: eight aims |
| --- | --- | --- |
| Rear right | [Open](../shoot_anchor_r38/standing_horse1_eight_aims_r38.gif) | [Open](../shoot_anchor_r38/moving_horse1_eight_aims_r38.gif) |
| Right | [Open](../shoot_anchor_r38/standing_horse2_eight_aims_r38.gif) | [Open](../shoot_anchor_r38/moving_horse2_eight_aims_r38.gif) |
| Front right | [Open](../shoot_anchor_r38/standing_horse3_eight_aims_r38.gif) | [Open](../shoot_anchor_r38/moving_horse3_eight_aims_r38.gif) |
| Front | [Open](../shoot_anchor_r38/standing_horse4_eight_aims_r38.gif) | [Open](../shoot_anchor_r38/moving_horse4_eight_aims_r38.gif) |
| Front left | [Open](../shoot_anchor_r38/standing_horse5_eight_aims_r38.gif) | [Open](../shoot_anchor_r38/moving_horse5_eight_aims_r38.gif) |
| Left | [Open](../shoot_anchor_r38/standing_horse6_eight_aims_r38.gif) | [Open](../shoot_anchor_r38/moving_horse6_eight_aims_r38.gif) |
| Rear left | [Open](../shoot_anchor_r38/standing_horse7_eight_aims_r38.gif) | [Open](../shoot_anchor_r38/moving_horse7_eight_aims_r38.gif) |
| Rear | [Open](../shoot_anchor_r38/standing_horse8_eight_aims_r38.gif) | [Open](../shoot_anchor_r38/moving_horse8_eight_aims_r38.gif) |

## Preservation and check coverage

- R47: saved native scene SHA-256
  `57ab1a783d41278846de1b9c5559bd583fa47adc42004ded57e5842b8b870ec7`.
  Camera-only output, 25 actual samples per side (200 PNGs), 480 × 480.
  Its existing fresh-reopen checks cover 97 joint/grip/contact samples and 97
  aim/elbow samples on this exact scene. R48 checks the scene hash, action and
  PNG hashes; it does not repeat or expand the anatomical sampling.
- R40: all 18 original phases are reproduced at eight camera angles (144 PNGs),
  480 × 480. The existing recipe checks equipment, seat, fists and material
  preservation. Phase diagnostics and materials must match the original R40
  receipt exactly. This is the earlier two-strike cycle, including its old
  second strike; the latest low thrust is shown separately.
- R38: reused actual Cycles layers, 78 display samples per side, 432 × 432.
  Used layer files and source receipts are hashed and rechecked. The original
  anchor checks cover 131,072 upper/lower/facing combinations, with maximum
  rounding displacement 0.696 pixels at 432 pixels. This is an attachment
  diagnostic, not a new anatomical or bow-contact check.
- All new GIFs retain source timing, have no generated intermediate images,
  and are under 5 MB. Only overview grids may be reduced further for file size.
  Spear PNG alpha bounds must remain inside every edge of the render canvas.

Visual inspection and remaining limitations are recorded in `review_checks.json`.
Source receipts are `low_thrust_receipt.json`, `earlier_spear_receipt.json` and
`bows_media_receipt.json`/`spears_media_receipt.json`.

## Remaining work

Author review is pending. The earlier spear cycle retains R40 joint/cloth/contact
limitations and does not use the later R44 native right-arm controls. The bow
source hides its shield; shield fitting, arrow/string contacts and bow deformation
remain unfinished. None of these older limitations is corrected by changing the
camera.

Bow clips show two complete shots. The independent horse clock resets at the
3.9-second GIF boundary, matching R38; this is not the common gait/shot loop
period. This round contains no game installation or approval of any full action.

## Reproduce headlessly

Run from the repository root, with only one of these Blender commands at a time:

```powershell
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend art/border_rider/review/straight_jab_r47/_work/Border_Rider_Straight_Low_Second_Jab_R47.blend -Script art/border_rider/candidates/shared_mount/render_all_sides_r48.py -Tag br_all_sides_r48_low
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend -Script art/border_rider/candidates/shared_mount/render_all_sides_r48.py -ScriptArgs '--legacy' -Tag br_all_sides_r48_upper
```

With a Python runtime that provides Pillow:

```powershell
python art/border_rider/candidates/shared_mount/compose_all_sides_r48.py --bows-only
python art/border_rider/candidates/shared_mount/compose_all_sides_r48.py --spears-only
python art/border_rider/candidates/shared_mount/check_all_sides_r48.py
```

The R38 PNG cache and frozen source files must remain available. Raw R48 frames,
temporary inspection sheets and the reproduced legacy manifest stay ignored.
This process changes camera/composition only; it never saves over source scenes.
