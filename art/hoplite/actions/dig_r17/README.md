# R17 digging start pose - 2026-10-05

> Superseded by [R18](../dig_r18/README.md) (stance, shove and lift). The saved R17 still used an earlier
> version of the sleeve join; the repaired model and dig branch now use the final one (`sleeve_join_r1`).

State: **PROPOSED**, one static starting pose. No author verdict, no motion, no sprites, nothing installed.

Author, 2026-10-05, on R16: "The right arm's elbow needs to point up higher, the left arms elbow is
pointing in toward the chest too much. The hand's grip is correctly oriented on the shovel for both
hands, but the body, arms, and stance will need tweaking." Also the sleeve gap, repaired in
[`../../sleeve_join_r1/`](../../sleeve_join_r1/README.md) and included in this scene.

## What changed

| Measure (R16 -> R17) | R16 | R17 |
|---|---|---|
| Right elbow height vs right shoulder | -12.7 cm | -2.4 cm (10.3 cm higher) |
| Left elbow vs left shoulder line, sideways | 5.6 cm inside (across the chest) | 0.5 cm outside (beside the body) |
| Torso lean | 42.6 deg | 46.6 deg |
| Head | - | R16 world direction kept (1.4 deg off, 0.5 deg roll) |

- **Locked:** each hand's full matrix relative to the shovel, i.e. the R14/R16 grasp position along the
  shaft and its roll around it (max error 2.1e-6). Original fists, frozen R13 profile/limits, R14
  contact calibration.
- **Moved:** pelvis (-3.2/-6.0/-2.7 deg, 6 cm lower), spine (-2.3/+0.6/-9.2 deg per bone), both
  clavicles, neck, legs. Feet moved at most 5.5 cm. Shovel pitch 50.4 -> 51.9 deg, heading 5 deg
  closer to straight ahead, blade still on the ground about 10 cm further forward.

## How

`fit_pose.py` searches body, clavicles, feet and shovel placement around R16. Each arm is solved by
the R11 native solver with the hand rotation fixed to shovel x grasp, and its anatomical validity
mask unchanged (plus the R16 canonical proximal branch and R14 head clearance). Score: right elbow
height plus left elbow outward, minus distance from R16 and a stoop penalty above 48 deg lean. The
neck and head are refit to keep R16's world head direction: aiming at the blade made him stare at
his feet, and an unaimed head tilted 20-30 deg once the torso side-bent. Earlier candidates (seeds
1701-1723) leaned 50-55 deg and read as hunched; kept under `out/search/`.

## Gates (all pass)

`render_still.py` (apply, gate, save, render) then `verify_still.py` (freshly reopened file):

- Frozen profile and skins; the padded sleeves must equal the frozen sleeve join prints.
- Native anatomy (`guard_r13`): elbow/knee hinges, wrist ellipse, total forearm roll, lean, head.
- Blender vs numerical FK: max 6.8e-7.
- Actual contacts: channel error 0.0003 / 0.0006 mm; palm facing 0.855 (left, up) / 0.986 (right, down);
  29-point shaft clearance.
- Both grasps relative to the shovel within 2.1e-6; elbows clear of the head.
- Distal arm/hand/sleeve vs cuirass: 1934 verts / 2520 faces per side, 0 crossings.
- Sleeve coverage (R17 pose): 0 open rays per arm; see the sleeve join README.

Views opened and inspected: front, right, oblique, left, full (`out/r17_*.png`, comparisons
`out/r17_vs_r16_*.png`).

## Limits

- One pose. The stroke (insert, lift, throw, recover) is not authored; next in small chunks.
- The shovel is the R13 review shovel; its look is not approved.
- Builds on untracked R11/R13/R14/R16 inputs from the earlier dig session (profile, guard, solver,
  calibration, R16 scene). Their hashes are in `DIG_CURRENT.json`.

## Reproduce (from `art/hoplite/actions/dig_r17`)

```powershell
& 'C:\Program Files\Blender Foundation\Blender 4.4\4.4\python\bin\python.exe' fit_pose.py 1734 8000   # writes pose_seed1734.json + expected_fk_seed1734.json
.\run_blender.ps1 -Script render_still.py -Blend ..\..\sleeve_join_r1\out\r16_sleeve_join.blend -Log out\render_r17.log -ScriptArgs pose.json,expected_fk.json,out,r17,save
.\run_blender.ps1 -Script verify_still.py -Blend out\hoplite_dig_start_r17.blend -Log out\verify_r17.log
```

`pose.json` / `expected_fk.json` are copies of the seed 1734 outputs (8000 iterations, score 0.1101);
all seed outputs were moved to `out/search/`.
