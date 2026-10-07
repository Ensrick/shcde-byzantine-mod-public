# R124: straight rearward medium-thrust preparation

**PROPOSED; author review pending. No sprites or installation.** The four R122
equipped attack inputs remain the current baseline. R123 remains rejected.

Author asks for the right hand to pull behind the waist, a little shoulder turn,
then a strong thrust. This candidate revises one complete medium action first;
low, downward and high attacks remain queued for the same correction after review.

## Review

- `rear_draw_r124_before_after.mp4`: identical camera/light, complete original and
  candidate preparation, delivery and recovery; native 30 fps, repeated three times.
- `rear_draw_r124_bow_cased.mp4`: complete weapon side, rear quarter and game views.
- `rear_draw_r124_*_comparison.jpg`: preparation, delivery and recovery phase sheets.
- `arm_proof.jpg`: front, front-quarter and unobstructed shoulder-to-hand phases.
  Only that last diagnostic hides the cloak and three shield parts; the production
  scene retains them. Keyed visibility is removed on disposable copies so rendering
  cannot silently restore the supposedly hidden shield.

Opened phase sheets and native critical frames were inspected, including the elbow,
grip, cape, case and return. The hand draws farther rearward without an outward
spear sweep. Recorded video decoding checks cover every frame; static inspection
does not claim real-time playback or author approval.

## What changed and what is preserved

The actual hand draw is 5.35 cm farther rearward than R120. At preparation it lies
18.66 cm behind the preserved `spine_01` waist origin; that landmark is a measurement,
not proof of the author's intended visual depth. Actual forward stroke is 70.04 cm
versus 65.36 cm before. Native timing stays 49 frames at 24 fps, a two-second loop.
Preparation/extension use the existing connected three-spine overlay, with an extra
6 degrees of windup turn and 8 degrees of rearward lean compared with R120.

The original fist, palm socket, shaft mounting, native constraints, seat, legs,
horse, mesh/UV/weights and assigned shader networks are preserved. R122's actual
Mameluke bow case, cased native bow and saddle suspension still follow the horse,
not the rider. A new cape simulation follows the changed shoulder motion.

## Checked coverage and limits

- Fresh saved native rig: 97 half-frame samples; 50 meshes and 65 used shader
  networks preserved; 3,038 protected bone/frame comparisons, zero basis drift.
- Fixed hinge, unchanged original fist (maximum local numerical difference
  0.000000697 m), no limb translation/stretch, original native constraints enabled.
- Shaft yaw remains below 0.407 degrees for the entire action; pitch from
  -0.689 to +0.280 degrees. Hand/tip stroke deviations: 4.58/4.77 cm.
- Sampled shaft/wrist/visible outfit/horse checks pass; minimum palm-down and
  elbow guides stay enforced. Maximum sampled arm rotation speed 548.6 degrees/s
  versus 537.9 before; the 700-degree/s fixture is not a clinical limit or a quality
  certificate. Loop closure is zero. Maximum spine overlay is 9.71 degrees per joint.
- Fresh 451-frame native cape bake, wind/noise off. The selected display loop is
  a 3D smoothstep blend of adjacent simulated cycles, not exact raw simulation.
  Maximum adjustment is 16.42 cm; neckline pins unchanged. All sampled arms, horse,
  spear, quiver and shield contacts clear; **up to 278 cape/armor triangle pairs
  remain**. The reviewed folds hide some intersections, but this is an unresolved
  cape-clearance limitation, not a collision-free claim.
- Fresh cased-bow check: 61 integer review poses; no reported triangle crossings
  against the equipped visible target surfaces. Intentional case enclosure and
  saddle suspension are excluded. Surface intersections do not test all containment.

## Local fitter finding

The R47 search box for shoulder rotation was narrower than the installed R44
native guard. R124 reads the installed shoulder bounds from the original protected
setup; it does **not** widen or disable a saved constraint. Conservative R47 wrist
and forearm search limits, the original palm socket, outward-elbow guides and
fixed hinge remain. This is an action-specific fitting choice, not new universal
human limits. Isolated trials that could not reach a target are retained privately
under `_work`; they are not motion approvals. No clavicle correction or finger
deformation is incorporated. Do not reuse R123's sideways sweep/alignment approach.

## Reproduction

Run from repository root using the existing headless wrapper. Protected source is
R46 (`b400632c…`), with the retained Quaternius CC0 UAL1 `Punch_Cross` body prior;
this is an adaptation, not mounted combat mocap. Exact inputs and recipe hashes
are in the build, saved-motion, capture, cloth, case and media receipts.

```powershell
$run = 'art/varangian/gear/run_blender.ps1'
$scripts = 'art/border_rider/candidates/shared_mount'
$review = 'art/border_rider/review/rear_draw_r124'
& $run -Script "$scripts/build_rear_draw_r124.py" -Blend art/border_rider/review/body_jab_r46/_work/Border_Rider_Body_Second_Jab_R46.blend -Tag r124_build -ScriptArgs --checks-only
& $run -Script "$scripts/verify_rear_draw_r124.py" -Tag r124_verify
& $run -Script "$scripts/shield_swap_r117.py" -Blend "$review/_work/Border_Rider_Straight_Rear_Draw_R124.blend" -Tag r124_shield -ScriptArgs "$review/_work/Border_Rider_Rear_Draw_R124_Round_Shield.blend"
& "$scripts/run_high_cape_r121.ps1" -Shot rear_shot -Folder cape_rear_draw_r124 -Baked "$review/_work/Border_Rider_Rear_Draw_R124_Round_Shield.blend" -SpearInHand -FitLimit 0.13
# Donor is the already licensed private R40 Mameluke scene; supply its local path.
& $run -Script "$scripts/case_rear_draw_r124.py" -Tag r124_case -ScriptArgs "$Donor,rear_draw_r124"
& $run -Script "$scripts/check_rear_draw_case_r124.py" -Tag r124_case_check -ScriptArgs rear_draw_r124
& $run -Script "$scripts/render_rear_draw_r124.py" -Tag r124_render -ScriptArgs 'rear_draw_r124,full'
& $run -Script "$scripts/compare_rear_draw_r124.py" -Tag r124_comparison
& $run -Script "$scripts/proof_rear_draw_r124.py" -Tag r124_proof
python "$scripts/compose_rear_draw_r124.py"
python "$scripts/compose_comparison_r124.py"
# Normalize receipt paths only after all jobs; preserve scene/cache/pixel bytes.
python "$scripts/compact_rear_draw_r124.py"
```

Private native scenes/caches stay in ignored `_work`, including the licensed bow.
Rendered review media are shareable outputs; this round adds no new asset licence.
